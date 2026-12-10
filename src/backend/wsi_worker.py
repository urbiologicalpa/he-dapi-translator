"""Disabled-by-default, bounded and resumable synthetic-tile WSI job worker.

Only numpy arrays and small PNG fixtures are accepted. Real SVS/OME-TIFF loading
requires a separately resourced worker and remains explicitly unavailable.
"""
from __future__ import annotations

import io
import json
import os
import shutil
import threading
import time
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
from PIL import Image
from he_dapi_release import MODEL_IDS, PREPROCESSING, WEIGHT_SHA256, sha256_file
from he_dapi_release.provenance import (
    OutputQCError,
    abstention_record,
    add_provenance,
    canonical_input,
    encode_output,
    sha256_pixels,
    write_abstention,
)

from src.utils.tiling import TiledInference, _pad_to_tile, _tile_starts


class WSIError(RuntimeError):
    def __init__(self, code: str, message: str, retryable: bool = False):
        super().__init__(message)
        self.code = code
        self.retryable = retryable


class WSICancelled(WSIError):
    def __init__(self):
        super().__init__("WSI_CANCELLED", "job cancellation requested")


@dataclass(frozen=True)
class WSILimits:
    max_input_bytes: int = 64 * 1024 * 1024
    max_pixels: int = 16_000_000
    max_output_bytes: int = 128 * 1024 * 1024
    max_scratch_bytes: int = 512 * 1024 * 1024
    max_merge_bytes: int = 128 * 1024 * 1024
    max_workers: int = 1
    max_queue: int = 2
    wall_seconds: float = 3600.0
    tile_size: int = 512
    stride: int = 256


def _utc() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def _atomic_json(path: Path, payload: dict) -> None:
    temporary = path.with_name(path.name + ".tmp")
    with temporary.open("w", encoding="utf-8") as handle:
        json.dump(payload, handle, sort_keys=True)
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(temporary, path)


def _atomic_bytes(path: Path, payload: bytes) -> None:
    temporary = path.with_name(path.name + ".tmp")
    with temporary.open("wb") as handle:
        handle.write(payload)
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(temporary, path)


def _atomic_array(path: Path, array: np.ndarray) -> None:
    temporary = path.with_name(path.name + ".tmp")
    with temporary.open("wb") as handle:
        np.save(handle, array, allow_pickle=False)
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(temporary, path)


class WSIWorker:
    """Single-job-root worker with persistent status and atomic tile checkpoints."""

    def __init__(self, root: str | Path, limits: WSILimits | None = None):
        self.root = Path(root)
        self.jobs = self.root / "jobs"
        self.jobs.mkdir(parents=True, exist_ok=True)
        self.limits = limits or WSILimits()
        if self.limits.max_workers < 1 or self.limits.max_queue < self.limits.max_workers:
            raise ValueError("max_queue must be >= max_workers >= 1")
        self._semaphore = threading.BoundedSemaphore(self.limits.max_workers)
        self._lock = threading.Lock()
        self._threads: dict[str, threading.Thread] = {}
        self._events: dict[str, threading.Event] = {}

    def _paths(self, job_id: str) -> dict[str, Path]:
        if len(job_id) != 32 or any(c not in "0123456789abcdef" for c in job_id):
            raise WSIError("WSI_JOB_NOT_FOUND", "invalid persistent job ID")
        job = self.jobs / job_id
        return {
            "job": job,
            "input": job / "input.npy",
            "status": job / "status.json",
            "checkpoint": job / "checkpoint.json",
            "tiles": job / "tiles",
            "output": job / "output.png",
        }

    def get_status(self, job_id: str) -> dict:
        path = self._paths(job_id)["status"]
        if not path.is_file():
            raise WSIError("WSI_JOB_NOT_FOUND", f"job not found: {job_id}")
        return json.loads(path.read_text(encoding="utf-8"))

    def _set_status(self, job_id: str, **updates) -> dict:
        paths = self._paths(job_id)
        status = self.get_status(job_id)
        status.update(updates, updated_utc=_utc())
        _atomic_json(paths["status"], status)
        return status

    @staticmethod
    def _identity(direction: str, info: dict) -> dict:
        identity = {
            "direction": direction,
            "model_id": info.get("model_id"),
            "model_sha256": info.get("model_sha256", info.get("sha256")),
            "preprocessing": info.get("preprocessing"),
        }
        expected = (MODEL_IDS[direction], WEIGHT_SHA256[direction], PREPROCESSING[direction])
        actual = (identity["model_id"], identity["model_sha256"], identity["preprocessing"])
        if info.get("direction") != direction or actual != expected:
            raise WSIError(
                "WSI_MODEL_IDENTITY_MISMATCH",
                "job direction/model identity is not the selected artifact",
            )
        return identity

    def _validate_array(self, image: np.ndarray) -> np.ndarray:
        arr = np.asarray(image)
        if arr.dtype != np.uint8 or arr.size == 0:
            raise WSIError("WSI_INVALID_INPUT", "input must be nonempty uint8 pixels")
        if arr.ndim == 2:
            arr = np.stack([arr] * 3, axis=-1)
        elif arr.ndim == 3 and arr.shape[2] == 1:
            arr = np.repeat(arr, 3, axis=2)
        elif arr.ndim == 3 and arr.shape[2] >= 3:
            arr = arr[..., :3]
        else:
            raise WSIError("WSI_INVALID_INPUT", f"unsupported input shape: {arr.shape}")
        if arr.shape[0] * arr.shape[1] > self.limits.max_pixels:
            raise WSIError("WSI_PIXEL_LIMIT", "input exceeds configured pixel limit")
        if np.ptp(arr) == 0:
            raise WSIError("BLANK_INPUT", "uniform/blank input has no spatial content")
        return np.ascontiguousarray(arr)

    def _check_capacity(self) -> None:
        with self._lock:
            if len(self._threads) >= self.limits.max_queue:
                raise WSIError("WSI_QUEUE_FULL", "persistent job queue is full")

    def submit_array(self, image: np.ndarray, direction: str, model_info: dict, tile_fn) -> str:
        """Persist an array job and start background tiled processing."""
        if direction not in MODEL_IDS:
            raise WSIError("INVALID_DIRECTION", "explicit direction is required")
        self._check_capacity()
        arr = self._validate_array(image)
        identity = self._identity(direction, model_info)
        height, width = arr.shape[:2]
        channels = 1 if direction == "he2dapi" else 3
        xs = _tile_starts(width, self.limits.tile_size, self.limits.stride)
        ys = _tile_starts(height, self.limits.tile_size, self.limits.stride)
        positions = [(y, x) for y in ys for x in xs]
        tile_bytes = len(positions) * self.limits.tile_size**2 * channels
        output_bytes = height * width * channels
        merge_bytes = output_bytes * 4 + height * width * 8 + tile_bytes
        if output_bytes > self.limits.max_output_bytes:
            raise WSIError("WSI_OUTPUT_BUDGET_EXCEEDED", "estimated output exceeds budget")
        if tile_bytes > self.limits.max_scratch_bytes:
            raise WSIError("WSI_SCRATCH_BUDGET_EXCEEDED", "tile cache exceeds scratch budget")
        if merge_bytes > self.limits.max_merge_bytes:
            raise WSIError("WSI_MERGE_BUDGET_EXCEEDED", "merge working set exceeds budget")
        required = arr.nbytes + tile_bytes + output_bytes
        if required > shutil.disk_usage(self.root).free:
            raise WSIError("WSI_DISK_SPACE_EXCEEDED", "insufficient free disk for job")

        job_id = uuid.uuid4().hex
        paths = self._paths(job_id)
        paths["tiles"].mkdir(parents=True)
        _atomic_array(paths["input"], arr)
        checkpoint = {
            "schema_version": 1,
            "job_id": job_id,
            "direction": direction,
            "identity": identity,
            "input_sha256": sha256_file(paths["input"]),
            "input_shape": list(arr.shape),
            "positions": positions,
            "next_tile": 0,
            "tiles": [],
            "deadline_epoch": time.time() + self.limits.wall_seconds,
            "tile_size": self.limits.tile_size,
            "stride": self.limits.stride,
            "state": "queued",
        }
        _atomic_json(paths["checkpoint"], checkpoint)
        _atomic_json(
            paths["status"],
            {
                "schema_version": 1,
                "job_id": job_id,
                "state": "queued",
                "direction": direction,
                "model_id": identity["model_id"],
                "model_sha256": identity["model_sha256"],
                "completed_tiles": 0,
                "total_tiles": len(positions),
                "created_utc": _utc(),
                "updated_utc": _utc(),
                "error": None,
            },
        )
        self._start(job_id, tile_fn)
        return job_id

    def submit_png(self, payload: bytes, direction: str, model_info: dict, tile_fn) -> str:
        """Decode a bounded PNG fixture; real slide containers are not accepted."""
        if len(payload) > self.limits.max_input_bytes:
            raise WSIError("UPLOAD_TOO_LARGE", "input exceeds configured byte limit")
        if not payload:
            raise WSIError("EMPTY_UPLOAD", "empty input")
        try:
            with Image.open(io.BytesIO(payload)) as probe:
                if probe.format != "PNG":
                    raise WSIError(
                        "REAL_WSI_LOADER_UNAVAILABLE",
                        "only bounded PNG fixtures are supported; real SVS/OME-TIFF is unavailable",
                    )
                if probe.width * probe.height > self.limits.max_pixels:
                    raise WSIError("WSI_PIXEL_LIMIT", "input exceeds configured pixel limit")
                probe.verify()
            with Image.open(io.BytesIO(payload)) as image:
                arr = np.array(image.convert("RGB"))
        except WSIError:
            raise
        except Exception as exc:
            raise WSIError("INVALID_IMAGE", f"invalid PNG fixture: {exc}") from exc
        return self.submit_array(arr, direction, model_info, tile_fn)

    def _start(self, job_id: str, tile_fn) -> None:
        event = threading.Event()
        thread = threading.Thread(target=self._run_safe, args=(job_id, tile_fn, event))
        with self._lock:
            self._events[job_id] = event
            self._threads[job_id] = thread
        thread.start()

    def resume(self, job_id: str, tile_fn) -> dict:
        status = self.get_status(job_id)
        if status["state"] == "completed":
            return status
        if status["state"] in {"canceled", "cancel_requested"}:
            raise WSIError("WSI_CANCELLED", "canceled jobs cannot resume")
        if status["state"] == "abstained":
            raise WSIError("WSI_ABSTAINED", "abstained jobs require a new input job")
        with self._lock:
            if job_id in self._threads:
                raise WSIError("WSI_JOB_ACTIVE", "job is already active")
        self._check_capacity()
        self._set_status(job_id, state="queued", error=None)
        self._start(job_id, tile_fn)
        return self.get_status(job_id)

    def cancel(self, job_id: str) -> dict:
        status = self.get_status(job_id)
        if status["state"] == "completed":
            return status
        with self._lock:
            event = self._events.get(job_id)
            if event is None:
                self._cleanup(self._paths(job_id), cancel=True)
                return self._set_status(job_id, state="canceled")
            event.set()
        return self._set_status(job_id, state="cancel_requested")

    def wait(self, job_id: str, timeout: float = 10.0) -> dict:
        with self._lock:
            thread = self._threads.get(job_id)
        if thread is not None:
            thread.join(timeout)
        return self.get_status(job_id)

    @staticmethod
    def _cleanup(paths: dict[str, Path], cancel: bool = False) -> None:
        for path in paths["job"].rglob("*.tmp"):
            path.unlink(missing_ok=True)
        paths["output"].with_name("output.png.tmp").unlink(missing_ok=True)
        if cancel:
            paths["output"].unlink(missing_ok=True)
            if paths["tiles"].exists():
                shutil.rmtree(paths["tiles"])

    def _check_stop(self, checkpoint: dict, event: threading.Event) -> None:
        if event.is_set():
            raise WSICancelled()
        if time.time() >= checkpoint["deadline_epoch"]:
            raise WSIError("WSI_DEADLINE_EXCEEDED", "per-job wall deadline exceeded", True)

    def _audit(self, paths: dict[str, Path], checkpoint: dict | None, code: str, message: str) -> dict:
        checkpoint = checkpoint or {}
        direction = checkpoint.get("direction")
        identity = checkpoint.get("identity") or {}
        try:
            image = np.load(paths["input"], allow_pickle=False)
            input_sha256 = sha256_pixels(canonical_input(image, direction))
            unavailable = None
        except Exception as exc:
            input_sha256 = None
            unavailable = str(exc)
        actual = (
            {
                "model_id": identity.get("model_id"),
                "model_sha256": identity.get("model_sha256"),
            }
            if identity
            else None
        )
        record = abstention_record(
            code,
            message,
            resolved_direction=direction,
            actual_model=actual,
            preprocessing=identity.get("preprocessing"),
            input_sha256=input_sha256,
            input_unavailable_reason=unavailable,
        )
        write_abstention(paths["job"] / "abstention.json", record)
        return record

    def _run_safe(self, job_id: str, tile_fn, event: threading.Event) -> None:
        paths = self._paths(job_id)
        checkpoint = None
        try:
            checkpoint = json.loads(paths["checkpoint"].read_text(encoding="utf-8"))
            while not self._semaphore.acquire(timeout=0.05):
                self._check_stop(checkpoint, event)
            try:
                self._check_stop(checkpoint, event)
                self._set_status(job_id, state="running")
                self._run_job(job_id, tile_fn, event)
            finally:
                self._semaphore.release()
        except WSICancelled:
            self._cleanup(paths, cancel=True)
            record = self._audit(paths, checkpoint, "WSI_CANCELLED", "job cancellation requested")
            self._set_status(
                job_id,
                state="canceled",
                status="ABSTAINED",
                abstention=record,
                output_sha256=None,
                output_pixels_returned=False,
                error={"code": "WSI_CANCELLED"},
            )
        except OutputQCError as exc:
            self._cleanup(paths, cancel=True)
            write_abstention(paths["job"] / "abstention.json", exc.record)
            self._set_status(
                job_id,
                state="abstained",
                status="ABSTAINED",
                abstention=exc.record,
                output_sha256=None,
                output_pixels_returned=False,
                error={"code": exc.record["code"], "message": str(exc), "retryable": False},
            )
        except WSIError as exc:
            self._cleanup(paths)
            record = self._audit(paths, checkpoint, exc.code, str(exc))
            self._set_status(
                job_id,
                state="failed",
                status="ABSTAINED",
                abstention=record,
                output_sha256=None,
                output_pixels_returned=False,
                error={"code": exc.code, "message": str(exc), "retryable": exc.retryable},
            )
        except Exception as exc:
            self._cleanup(paths)
            record = self._audit(paths, checkpoint, "WSI_JOB_FAILED", str(exc))
            self._set_status(
                job_id,
                state="failed",
                status="ABSTAINED",
                abstention=record,
                output_sha256=None,
                output_pixels_returned=False,
                error={"code": "WSI_JOB_FAILED", "message": str(exc), "retryable": False},
            )
        finally:
            with self._lock:
                self._threads.pop(job_id, None)
                self._events.pop(job_id, None)

    def _run_job(self, job_id: str, tile_fn, event: threading.Event) -> None:
        paths = self._paths(job_id)
        checkpoint = json.loads(paths["checkpoint"].read_text(encoding="utf-8"))
        if sha256_file(paths["input"]) != checkpoint["input_sha256"]:
            raise WSIError("WSI_CHECKPOINT_INVALID", "input hash differs from checkpoint")
        image = np.load(paths["input"], allow_pickle=False)
        direction = checkpoint["direction"]
        identity = self._identity(direction, checkpoint["identity"])
        tile_size = checkpoint["tile_size"]
        tiler = TiledInference(tile_size, checkpoint["stride"], blend="uniform")
        coverage = np.zeros(image.shape[:2], dtype=np.uint32)
        for y, x in checkpoint["positions"]:
            y1, x1 = min(y + tile_size, image.shape[0]), min(x + tile_size, image.shape[1])
            coverage[y:y1, x:x1] += 1
        if not coverage.size or int(coverage.min()) < 1:
            raise WSIError("WSI_COVERAGE_INCOMPLETE", "tile contract leaves uncovered pixels")
        channels = 1 if direction == "he2dapi" else 3

        for index in range(checkpoint["next_tile"]):
            record = checkpoint["tiles"][index]
            tile_path = paths["tiles"] / f"{index:08d}.npy"
            if not tile_path.is_file() or sha256_file(tile_path) != record["sha256"]:
                raise WSIError("WSI_CHECKPOINT_INVALID", f"tile {index} failed resume verification")
        for index in range(checkpoint["next_tile"], len(checkpoint["positions"])):
            self._check_stop(checkpoint, event)
            y, x = checkpoint["positions"][index]
            tile = _pad_to_tile(image[y:y + tile_size, x:x + tile_size], tile_size)
            synthetic = np.asarray(tile_fn(tile))
            if direction == "he2dapi" and synthetic.ndim == 3 and synthetic.shape[2] == 1:
                synthetic = synthetic[..., 0]
            expected = (tile_size, tile_size) if channels == 1 else (tile_size, tile_size, 3)
            if synthetic.dtype != np.uint8 or synthetic.shape != expected:
                raise WSIError("OUTPUT_INVALID", f"tile {index} has invalid output shape/dtype")
            tile_path = paths["tiles"] / f"{index:08d}.npy"
            _atomic_array(tile_path, synthetic)
            checkpoint["tiles"].append({"index": index, "sha256": sha256_file(tile_path)})
            checkpoint["next_tile"] = index + 1
            _atomic_json(paths["checkpoint"], checkpoint)
            self._set_status(job_id, completed_tiles=index + 1)

        self._check_stop(checkpoint, event)
        tiles = []
        for index in range(len(checkpoint["positions"])):
            tile_path = paths["tiles"] / f"{index:08d}.npy"
            if sha256_file(tile_path) != checkpoint["tiles"][index]["sha256"]:
                raise WSIError("WSI_CHECKPOINT_INVALID", f"tile {index} changed before merge")
            tiles.append((checkpoint["positions"][index], np.load(tile_path, allow_pickle=False)))
        merged = tiler.merge_tiles(tiles, (*image.shape[:2], channels))
        raw = merged[..., 0] if channels == 1 else merged
        marked, provenance = add_provenance(image, raw, **identity)
        payload = encode_output(marked, provenance, "PNG")
        if len(payload) > self.limits.max_output_bytes:
            raise WSIError("WSI_OUTPUT_BUDGET_EXCEEDED", "encoded output exceeds budget")
        _atomic_bytes(paths["output"], payload)
        checkpoint["state"] = "completed"
        checkpoint["output_file_sha256"] = sha256_file(paths["output"])
        _atomic_json(paths["checkpoint"], checkpoint)
        self._set_status(
            job_id,
            state="completed",
            completed_tiles=len(tiles),
            output=str(paths["output"]),
            output_file_sha256=checkpoint["output_file_sha256"],
            provenance=provenance,
            error=None,
        )
        shutil.rmtree(paths["tiles"])
