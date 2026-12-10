import asyncio
import gc
import hashlib
import io
import json
import os
from functools import lru_cache
from pathlib import Path

import numpy as np
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse
from PIL import Image
from he_dapi_release import checkpoint_path, selected_spec, sha256_file
from he_dapi_release.provenance import (
    OutputQCError,
    abstention_record,
    add_provenance,
    encode_output,
)

app = FastAPI(title="H&E <-> DAPI Translator", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=[
        "X-Direction",
        "X-Model-Id",
        "X-Model-SHA256",
        "X-Input-SHA256",
        "X-Output-SHA256",
        "X-Generated-UTC",
        "X-Warning",
    ],
)

ROOT = Path(__file__).resolve().parents[2]
MANIFEST_PATH = Path(os.environ.get("HE_DAPI_MANIFEST", ROOT / "resources/models/manifest.json"))
MAX_UPLOAD_BYTES = int(os.environ.get("HE_DAPI_MAX_UPLOAD_BYTES", 64 * 1024 * 1024))
MAX_PIXELS = int(os.environ.get("HE_DAPI_MAX_PIXELS", 16_000_000))
DIRECTIONS = ("he2dapi", "dapi2he")
_INFERENCE_LOCK = asyncio.Semaphore(int(os.environ.get("HE_DAPI_WORKERS", "1")))
_WSI_WORKER = None


def _error(status_code: int, code: str, message: str, **details) -> HTTPException:
    """Typed non-pixel abstention with backward-compatible detail.code."""
    resolved = details.pop("resolved_direction", details.pop("direction", None))
    model_id = details.pop("model_id", None)
    expected_sha = details.pop("expected_sha256", None)
    actual_sha = details.pop("actual_sha256", details.pop("sha256", None))
    expected = details.pop("expected_model", None)
    actual = details.pop("actual_model", None)
    if expected is None and (model_id is not None or expected_sha is not None):
        expected = {"model_id": model_id, "model_sha256": expected_sha}
    if actual is None and actual_sha is not None:
        actual = {"model_id": model_id, "model_sha256": actual_sha}
    record = abstention_record(
        code,
        message,
        resolved_direction=resolved,
        expected_model=expected,
        actual_model=actual,
        unavailable_reason=details.pop("reason", None),
        **details,
    )
    if model_id is not None:
        record["model_id"] = model_id
    if expected_sha is not None:
        record["expected_sha256"] = expected_sha
    if actual_sha is not None:
        record["actual_sha256"] = actual_sha
    return HTTPException(status_code, detail=record)


@lru_cache(maxsize=8)
def _sha256(path: str, size: int, mtime_ns: int) -> str:
    del size, mtime_ns
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _manifest() -> dict:
    try:
        return json.loads(MANIFEST_PATH.read_text())
    except Exception as exc:
        raise _error(
            503, "MODEL_MANIFEST_UNAVAILABLE", f"model manifest unavailable: {exc}"
        ) from exc


def _model_info(direction: str) -> dict:
    manifest = _manifest()
    try:
        spec = selected_spec(manifest, direction)
    except ValueError as exc:
        return {"direction": direction, "ready": False, "error": str(exc)}
    path = checkpoint_path(spec, ROOT)
    info = {
        "direction": direction,
        "model_id": spec.get("model_id"),
        "revision": spec.get("revision"),
        "architecture": spec.get("architecture"),
        "patch_size": spec.get("patch_size"),
        "preprocessing": spec.get("preprocessing"),
        "target_channel": spec.get("target_channel"),
        "quality_status": spec.get("quality_status"),
        "checkpoint": str(path),
        "expected_sha256": spec.get("sha256"),
    }
    if not path.is_file():
        info.update(ready=False, error="checkpoint missing")
        return info
    st = path.stat()
    actual = _sha256(str(path), st.st_size, st.st_mtime_ns)
    info.update(sha256=actual, ready=actual == spec.get("sha256"))
    if not info["ready"]:
        info["error"] = "checkpoint SHA-256 mismatch"
    return info


def _require_model(direction: str, requested_direction: str | None = None) -> dict:
    info = _model_info(direction)
    if not info.get("ready"):
        raise _error(
            503,
            "MODEL_UNAVAILABLE",
            f"{direction} model unavailable: {info.get('error')}",
            requested_direction=requested_direction or direction,
            resolved_direction=direction,
            model_id=info.get("model_id"),
            expected_sha256=info.get("expected_sha256"),
            actual_sha256=info.get("sha256"),
            preprocessing=info.get("preprocessing"),
            reason=info.get("error"),
        )
    return info


def _infer_tile(tile: np.ndarray, direction: str, checkpoint: str) -> np.ndarray:
    from src.models.infer import run_torch_model

    try:
        return run_torch_model(tile, direction, checkpoint=checkpoint)
    except Exception as exc:
        raise RuntimeError(f"inference failed: {exc}") from exc


def _run_inference(tile: np.ndarray, direction: str, checkpoint: str) -> np.ndarray:
    if max(tile.shape[:2]) <= 1024:
        return _infer_tile(tile, direction, checkpoint)
    from src.utils.tiling import TiledInference

    tiler = TiledInference(tile_size=512, stride=256)

    def fn(t):
        result = _infer_tile(t, direction, checkpoint)
        return result[..., None] if result.ndim == 2 else result

    result = tiler.infer_image(tile, fn)
    if direction == "he2dapi" and result.ndim == 3 and result.shape[2] == 1:
        result = result[..., 0]
    return result


async def _read_upload(file: UploadFile) -> bytes:
    chunks = []
    total = 0
    while True:
        chunk = await file.read(1 << 20)
        if not chunk:
            break
        total += len(chunk)
        if total > MAX_UPLOAD_BYTES:
            raise _error(
                413,
                "UPLOAD_TOO_LARGE",
                f"File exceeds {MAX_UPLOAD_BYTES // (1024 * 1024)}MB limit",
            )
        chunks.append(chunk)
    if total == 0:
        raise _error(400, "EMPTY_UPLOAD", "Empty file")
    return b"".join(chunks)


def _decode_image(data: bytes) -> np.ndarray:
    try:
        with Image.open(io.BytesIO(data)) as probe:
            width, height = probe.size
            if width * height > MAX_PIXELS:
                raise _error(
                    413,
                    "IMAGE_PIXELS_EXCEEDED",
                    f"Image has {width * height} pixels; limit is {MAX_PIXELS}",
                )
            probe.verify()
        with Image.open(io.BytesIO(data)) as img:
            tile = np.array(img.convert("RGB"))
            _validate_image(tile)
            return tile
    except HTTPException:
        raise
    except Exception as exc:
        raise _error(400, "INVALID_IMAGE", f"Invalid image: {exc}") from exc


def _validate_image(tile: np.ndarray) -> None:
    """Reject exact structural failures before routing, inference, or watermarking."""
    if tile.ndim != 3 or tile.shape[2] != 3 or tile.size == 0:
        raise _error(400, "STRUCTURALLY_UNUSABLE_INPUT", "Expected nonempty RGB pixels")
    height, width = tile.shape[:2]
    if height < 16 or width < 16:
        raise _error(
            400,
            "PATCH_TOO_SMALL",
            "Patch height and width must both be at least 16 pixels",
        )
    if np.ptp(tile) == 0:
        raise _error(
            400,
            "BLANK_INPUT",
            "Uniform/blank input has no usable spatial content",
        )


def _readiness_response(payload: dict):
    if payload["ready"]:
        return payload
    payload["error"] = abstention_record(
        "MODEL_NOT_READY",
        "one or more selected artifacts are missing or mismatched",
        input_unavailable_reason="health/readiness has no image input",
    )
    return JSONResponse(status_code=503, content=payload)


@app.get("/health")
def health():
    infos = {direction: _model_info(direction) for direction in DIRECTIONS}
    ready = all(info.get("ready") for info in infos.values())
    payload = {
        "status": "ok" if ready else "degraded",
        "ready": ready,
        "models": {
            direction: {
                "model_id": info.get("model_id"),
                "revision": info.get("revision"),
                "ready": info.get("ready", False),
                "expected_sha256": info.get("expected_sha256"),
                "sha256": info.get("sha256"),
                "error": info.get("error"),
            }
            for direction, info in infos.items()
        },
    }
    return _readiness_response(payload)


@app.get("/models")
def list_models():
    manifest = _manifest()
    infos = {direction: _model_info(direction) for direction in DIRECTIONS}
    ready = all(info.get("ready") for info in infos.values())
    payload = {
        "schema_version": manifest.get("schema_version"),
        "manifest": str(MANIFEST_PATH),
        "status": "ok" if ready else "degraded",
        "ready": ready,
        "models": infos,
    }
    return _readiness_response(payload)


@app.post("/translate")
async def translate(file: UploadFile = File(...), direction: str = "he2dapi"):
    requested_direction = direction
    if direction not in (*DIRECTIONS, "auto"):
        raise _error(
            400,
            "INVALID_DIRECTION",
            "direction must be he2dapi, dapi2he, or auto",
            requested_direction=requested_direction,
        )
    try:
        from src.utils.resource_monitor import get_ram_state

        ram = get_ram_state()
        if ram["used_pct"] > 85 or ram["avail_mb"] < 400:
            raise _error(
                429,
                "RESOURCE_BUSY",
                f"Server low RAM ({ram['used_pct']:.0f}%, avail {ram['avail_mb']}MB), retry later",
            )

    except HTTPException:
        raise
    except Exception:
        pass

    data = await _read_upload(file)
    tile = await asyncio.to_thread(_decode_image, data)
    del data
    gc.collect()

    from src.backend.direction import DirectionAmbiguityError, resolve_direction

    try:
        direction = resolve_direction(direction, tile)
    except DirectionAmbiguityError as exc:
        raise _error(
            400,
            "DIRECTION_AMBIGUOUS",
            str(exc),
            requested_direction=requested_direction,
        ) from exc
    except ValueError as exc:
        raise _error(
            400,
            "INVALID_DIRECTION",
            f"direction routing failed: {exc}",
            requested_direction=requested_direction,
        ) from exc
    info = _require_model(direction, requested_direction)

    try:
        async with _INFERENCE_LOCK:
            result = await asyncio.to_thread(_run_inference, tile, direction, info["checkpoint"])
    except RuntimeError as exc:
        raise _error(500, "INFERENCE_FAILED", str(exc)) from exc

    try:
        marked, provenance = add_provenance(
            tile,
            result,
            direction=direction,
            model_id=info["model_id"],
            model_sha256=info["sha256"],
            preprocessing=info["preprocessing"],
            requested_direction=requested_direction,
        )
        payload = encode_output(marked, provenance, "PNG")
    except OutputQCError as exc:
        raise HTTPException(422, detail=exc.record) from exc
    except (TypeError, ValueError) as exc:
        raise _error(500, "PROVENANCE_FAILED", f"output provenance failed: {exc}") from exc
    buf = io.BytesIO(payload)
    del tile, result, marked
    gc.collect()
    headers = {
        "X-Direction": direction,
        "X-Model-Id": str(info["model_id"]),
        "X-Model-SHA256": str(info["sha256"]),
        "X-Input-SHA256": provenance["input_sha256"],
        "X-Output-SHA256": provenance["output_sha256"],
        "X-Generated-UTC": provenance["generated_utc"],
        "X-Warning": "SYNTHETIC - RESEARCH USE ONLY",
    }
    return StreamingResponse(buf, media_type="image/png", headers=headers)


def _wsi_worker():
    global _WSI_WORKER
    if os.environ.get("HE_DAPI_WSI_ENABLED") != "1":
        raise _error(
            501,
            "WSI_DISABLED",
            "WSI jobs are disabled by default. Set HE_DAPI_WSI_ENABLED=1 only "
            "on an explicitly approved, separately resourced worker; real "
            "SVS/OME-TIFF inference and UAT remain unavailable.",
        )
    if _WSI_WORKER is None:
        from src.backend.wsi_worker import WSILimits, WSIWorker

        root = Path(os.environ.get("HE_DAPI_WSI_JOB_ROOT", ROOT / ".wsi_jobs"))
        limits = WSILimits(
            max_input_bytes=int(os.environ.get("HE_DAPI_WSI_MAX_INPUT_BYTES", 64 * 1024 * 1024)),
            max_pixels=int(os.environ.get("HE_DAPI_WSI_MAX_PIXELS", MAX_PIXELS)),
            max_output_bytes=int(os.environ.get("HE_DAPI_WSI_MAX_OUTPUT_BYTES", 128 * 1024 * 1024)),
            max_scratch_bytes=int(os.environ.get("HE_DAPI_WSI_MAX_SCRATCH_BYTES", 512 * 1024 * 1024)),
            max_merge_bytes=int(os.environ.get("HE_DAPI_WSI_MAX_MERGE_BYTES", 128 * 1024 * 1024)),
            max_workers=int(os.environ.get("HE_DAPI_WSI_MAX_WORKERS", "1")),
            max_queue=int(os.environ.get("HE_DAPI_WSI_MAX_QUEUE", "2")),
            wall_seconds=float(os.environ.get("HE_DAPI_WSI_WALL_SECONDS", "3600")),
        )
        _WSI_WORKER = WSIWorker(root, limits)
    return _WSI_WORKER


def _wsi_http_error(exc) -> HTTPException:
    status = {
        "WSI_JOB_NOT_FOUND": 404,
        "WSI_JOB_ACTIVE": 409,
        "WSI_CANCELLED": 409,
        "WSI_QUEUE_FULL": 429,
        "WSI_OUTPUT_BUDGET_EXCEEDED": 413,
        "WSI_SCRATCH_BUDGET_EXCEEDED": 413,
        "WSI_MERGE_BUDGET_EXCEEDED": 413,
        "WSI_DISK_SPACE_EXCEEDED": 507,
        "WSI_PIXEL_LIMIT": 413,
        "UPLOAD_TOO_LARGE": 413,
        "WSI_MODEL_IDENTITY_MISMATCH": 503,
        "WSI_OUTPUT_INVALID": 503,
        "REAL_WSI_LOADER_UNAVAILABLE": 501,
    }.get(exc.code, 400)
    return _error(status, exc.code, str(exc))


def _wsi_tile_fn(info: dict):
    def run(tile):
        return _infer_tile(tile, info["direction"], info["checkpoint"])

    return run


@app.post("/translate/wsi")
async def translate_wsi(file: UploadFile = File(...), direction: str = "he2dapi"):
    worker = _wsi_worker()
    if direction not in DIRECTIONS:
        raise _error(400, "DIRECTION_AMBIGUOUS", "WSI requires explicit direction")
    info = _require_model(direction)
    data = await _read_upload(file)
    from src.backend.wsi_worker import WSIError

    try:
        job_id = worker.submit_png(data, direction, info, _wsi_tile_fn(info))
    except WSIError as exc:
        raise _wsi_http_error(exc) from exc
    return JSONResponse(
        status_code=202,
        content={"job_id": job_id, "state": "queued", "status_url": f"/wsi/jobs/{job_id}"},
    )


@app.get("/wsi/jobs/{job_id}")
def wsi_job_status(job_id: str):
    worker = _wsi_worker()
    from src.backend.wsi_worker import WSIError

    try:
        return worker.get_status(job_id)
    except WSIError as exc:
        raise _wsi_http_error(exc) from exc


@app.post("/wsi/jobs/{job_id}/resume")
def wsi_job_resume(job_id: str):
    worker = _wsi_worker()
    from src.backend.wsi_worker import WSIError

    try:
        status = worker.get_status(job_id)
        info = _require_model(status["direction"])
        if info["model_id"] != status["model_id"] or info["sha256"] != status["model_sha256"]:
            raise _error(503, "WSI_MODEL_IDENTITY_MISMATCH", "selected model changed since job creation")
        worker.resume(job_id, _wsi_tile_fn(info))
        return JSONResponse(status_code=202, content=worker.get_status(job_id))
    except WSIError as exc:
        raise _wsi_http_error(exc) from exc


@app.post("/wsi/jobs/{job_id}/cancel")
def wsi_job_cancel(job_id: str):
    worker = _wsi_worker()
    from src.backend.wsi_worker import WSIError

    try:
        return worker.cancel(job_id)
    except WSIError as exc:
        raise _wsi_http_error(exc) from exc


@app.get("/wsi/jobs/{job_id}/download")
def wsi_job_download(job_id: str):
    worker = _wsi_worker()
    from src.backend.wsi_worker import WSIError

    try:
        status = worker.get_status(job_id)
        if status["state"] != "completed":
            raise WSIError("WSI_JOB_NOT_COMPLETE", "output is available only after completion")
        output = Path(status["output"])
        if not output.is_file() or sha256_file(output) != status["output_file_sha256"]:
            raise WSIError("WSI_OUTPUT_INVALID", "final output failed hash verification")
        provenance = status["provenance"]
        headers = {
            "X-Direction": provenance["direction"],
            "X-Model-Id": provenance["model_id"],
            "X-Model-SHA256": provenance["model_sha256"],
            "X-Input-SHA256": provenance["input_sha256"],
            "X-Output-SHA256": provenance["output_sha256"],
            "X-Generated-UTC": provenance["generated_utc"],
            "X-Warning": "SYNTHETIC - RESEARCH USE ONLY",
        }
        return FileResponse(output, media_type="image/png", headers=headers)
    except WSIError as exc:
        raise _wsi_http_error(exc) from exc


_FRONTEND_DIST = Path(__file__).resolve().parents[1] / "frontend" / "dist"
if _FRONTEND_DIST.exists():
    from fastapi.staticfiles import StaticFiles

    app.mount("/", StaticFiles(directory=str(_FRONTEND_DIST), html=True), name="frontend")
