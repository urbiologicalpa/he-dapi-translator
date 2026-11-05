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
from fastapi.responses import StreamingResponse
from PIL import Image

app = FastAPI(title="H&E <-> DAPI Translator", version="0.1.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

ROOT = Path(__file__).resolve().parents[2]
MANIFEST_PATH = Path(os.environ.get("HE_DAPI_MANIFEST", ROOT / "resources/models/manifest.json"))
MAX_UPLOAD_BYTES = int(os.environ.get("HE_DAPI_MAX_UPLOAD_BYTES", 64 * 1024 * 1024))
MAX_PIXELS = int(os.environ.get("HE_DAPI_MAX_PIXELS", 16_000_000))
DIRECTIONS = ("he2dapi", "dapi2he")
_INFERENCE_LOCK = asyncio.Semaphore(int(os.environ.get("HE_DAPI_WORKERS", "1")))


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
        raise HTTPException(503, f"model manifest unavailable: {exc}") from exc


def _model_info(direction: str) -> dict:
    manifest = _manifest()
    spec = manifest.get("models", {}).get(direction)
    if not spec:
        return {"direction": direction, "ready": False, "error": "not in manifest"}
    path = Path(spec["checkpoint"])
    if not path.is_absolute():
        path = ROOT / path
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


def _require_model(direction: str) -> dict:
    info = _model_info(direction)
    if not info.get("ready"):
        raise HTTPException(503, f"{direction} model unavailable: {info.get('error')}")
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
            raise HTTPException(413, f"File exceeds {MAX_UPLOAD_BYTES // (1024 * 1024)}MB limit")
        chunks.append(chunk)
    if total == 0:
        raise HTTPException(400, "Empty file")
    return b"".join(chunks)


def _decode_image(data: bytes) -> np.ndarray:
    try:
        with Image.open(io.BytesIO(data)) as probe:
            width, height = probe.size
            if width * height > MAX_PIXELS:
                raise HTTPException(
                    413, f"Image has {width * height} pixels; limit is {MAX_PIXELS}"
                )
            probe.verify()
        with Image.open(io.BytesIO(data)) as img:
            return np.array(img.convert("RGB"))
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(400, f"Invalid image: {exc}") from exc


@app.get("/health")
def health():
    infos = {direction: _model_info(direction) for direction in DIRECTIONS}
    ready = all(info.get("ready") for info in infos.values())
    return {
        "status": "ok" if ready else "degraded",
        "ready": ready,
        "models": {
            direction: {
                "model_id": info.get("model_id"),
                "revision": info.get("revision"),
                "ready": info.get("ready", False),
                "sha256": info.get("sha256"),
                "error": info.get("error"),
            }
            for direction, info in infos.items()
        },
    }


@app.get("/models")
def list_models():
    manifest = _manifest()
    return {
        "schema_version": manifest.get("schema_version"),
        "manifest": str(MANIFEST_PATH),
        "models": {direction: _model_info(direction) for direction in DIRECTIONS},
    }


@app.post("/translate")
async def translate(file: UploadFile = File(...), direction: str = "he2dapi"):
    if direction not in (*DIRECTIONS, "auto"):
        raise HTTPException(400, "direction must be he2dapi, dapi2he, or auto")
    try:
        from src.utils.resource_monitor import get_ram_state

        ram = get_ram_state()
        if ram["used_pct"] > 85 or ram["avail_mb"] < 400:
            raise HTTPException(
                429,
                f"Server low RAM ({ram['used_pct']:.0f}%, avail {ram['avail_mb']:.0f}MB), retry later",
            )
    except HTTPException:
        raise
    except Exception:
        pass

    data = await _read_upload(file)
    tile = await asyncio.to_thread(_decode_image, data)
    del data
    gc.collect()

    from src.models.infer import resolve_direction

    try:
        direction = resolve_direction(direction, tile)
    except Exception as exc:
        raise HTTPException(400, f"direction routing failed: {exc}") from exc
    info = _require_model(direction)

    try:
        async with _INFERENCE_LOCK:
            result = await asyncio.to_thread(_run_inference, tile, direction, info["checkpoint"])
    except RuntimeError as exc:
        raise HTTPException(500, str(exc)) from exc

    buf = io.BytesIO()
    Image.fromarray(result).save(buf, format="PNG")
    buf.seek(0)
    del tile, result
    gc.collect()
    headers = {
        "X-Direction": direction,
        "X-Model-Id": str(info["model_id"]),
        "X-Model-SHA256": str(info["sha256"]),
        "X-Warning": "SYNTHETIC - not for diagnosis",
    }
    return StreamingResponse(buf, media_type="image/png", headers=headers)


@app.post("/translate/wsi")
async def translate_wsi(file: UploadFile = File(...), direction: str = "he2dapi"):
    raise HTTPException(
        501,
        "Whole-slide inference is not implemented. Use /translate with a patch "
        "(PNG/JPEG/TIFF, max 16MP); WSI requires a separately resourced worker.",
    )


_FRONTEND_DIST = Path(__file__).resolve().parents[1] / "frontend" / "dist"
if _FRONTEND_DIST.exists():
    from fastapi.staticfiles import StaticFiles

    app.mount("/", StaticFiles(directory=str(_FRONTEND_DIST), html=True), name="frontend")
