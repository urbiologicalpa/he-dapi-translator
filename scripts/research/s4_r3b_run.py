#!/usr/bin/env python3
"""Authorized R3B end-to-end runner: perturb DAPI -> translate -> detect -> report.

This is the execution wrapper around the frozen primitives in ``s4_r3b.py``. It
does **not** change the D09 rule. It reads the frozen rule and P0.3 detector
settings, verifies every registered identity, requires an explicit frozen-rule
authorization hash, runs ``crash_guard --preflight`` immediately before launch,
and writes one immutable JSON report.

Safety contract:
- No network, GPU, Kaggle, or test945 access.
- The generator is SHA-verified by ``he_dapi.model.load_generator`` before load.
- H&E is generated with ``he_dapi.translate._translate_raw``, **not** the public
  ``translate`` / ``translate_with_provenance`` helpers. The public helpers add a
  provenance watermark; that watermark would contaminate the StarDist H&E
  detector metrics. ``_translate_raw`` returns unwatermarked pixels.
- ``_translate_raw`` returns float32 pixels in [0, 255]; this runner clips and
  casts to uint8 before hashing/detection, matching the selected-generator
  prediction convention used elsewhere in the repo.
- Images are streamed one row at a time. Only small metric dictionaries are
  accumulated; no image arrays are retained in the report.
- Output is created with an exclusive hard link, so an existing file is never
  overwritten.

Usage:
    # 1-row smoke, four arms, immutable smoke report
    PYTHONPATH=.:packages/he-dapi/src python scripts/research/s4_r3b_run.py \
        --smoke --authorize 892029cd9fbe8c47079d84133ec4f8c3e224d9308eb948e7851c7843b69176e5

    # full 63-row battery
    PYTHONPATH=.:packages/he-dapi/src python scripts/research/s4_r3b_run.py \
        --execute --authorize 892029cd9fbe8c47079d84133ec4f8c3e224d9308eb948e7851c7843b69176e5
"""
from __future__ import annotations

import argparse
import json
import os
import platform
import re
import resource
import subprocess
import sys
import time
from datetime import datetime, timezone
from importlib import metadata
from pathlib import Path

import numpy as np

from scripts.research import s4_r3b as r3b

# Set thread limits before TensorFlow/torch are imported anywhere in this process.
os.environ["TF_NUM_INTRAOP_THREADS"] = "1"
os.environ["TF_NUM_INTEROP_THREADS"] = "1"
os.environ["OMP_NUM_THREADS"] = "1"

ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = ROOT / "docs/research/s4/reverse/r3b"
FROZEN_RULE = OUT_DIR / "FROZEN_RULE_20261210.json"
AUTHORIZATION = OUT_DIR / "AUTHORIZATION_20261210.md"
SMOKE_OUT = OUT_DIR / "r3b_smoke_20261210.json"
PRIMARY_OUT = OUT_DIR / "r3b_20261210.json"

H5 = ROOT / "data/processed/hemit_val_512.h5"
CHECKPOINT = ROOT / "resources/models/checkpoints/dapi2he/generator_epoch20.pt"
P0_3_JSON = ROOT / "docs/p0_3_stardist_dapi2he_val63.json"
P0_3_PER_IMAGE = ROOT / "docs/p0_3_stardist_dapi2he_val63_per_image.jsonl"
RUNNER = Path(__file__).resolve()
S4_R3B = Path(r3b.__file__).resolve()

SCHEMA_VERSION = "r3b-run-v1"
EXPECTED_FROZEN_SHA256 = (
    "892029cd9fbe8c47079d84133ec4f8c3e224d9308eb948e7851c7843b69176e5"
)
EXPECTED_H5_SHA256 = (
    "b2b7a382890a66c5e85f5a012d50b02850af14e6ea77c21346e697259ba8d201"
)
EXPECTED_CHECKPOINT_SHA256 = (
    "8d275c83bef894f431ade2c149dc43473c6dd9d2548c2eb4b1268a7f7dff802c"
)

ARM_ORDER = ("blank", "deletion", "insertion", "shuffle")
TILE = 512
STRIDE = 256
# Process-abort guard only: StarDist's polygon clipper can abort the interpreter
# on a constant/near-constant image. This is not a detector threshold; it returns
# an empty label map for an input the detector cannot meaningfully segment.
DEGENERATE_STD_FLOOR = 1.0
SATURATED_FRACTION_FLOOR = 0.95

REQUIRED_TOP_LEVEL_KEYS = (
    "schema_version",
    "timestamp_utc",
    "mode",
    "rows",
    "arms",
    "frozen_rule_sha256",
    "checkpoint",
    "authorization",
    "h5",
    "p0_3",
    "code_bundle",
    "git_revision",
    "env",
    "preflight",
    "detector_settings",
    "records",
    "summary_by_arm",
    "resources",
    "assumptions",
)
REQUIRED_RECORD_KEYS = (
    "row",
    "group_id",
    "arm",
    "eligible",
    "status",
    "input_dapi_sha256",
    "output_he_sha256",
    "perturb",
    "counts",
    "location",
    "count_metrics",
    "intensity",
    "mask_metrics",
    "wall_seconds",
    "ru_maxrss_kib",
)


class GateError(RuntimeError):
    """A hard pre-execution gate failed; the run must not start."""


def sha256_file(path: Path) -> str:
    return r3b.sha256_file(Path(path))


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _rel(path: Path) -> str:
    try:
        return str(Path(path).resolve().relative_to(ROOT))
    except ValueError:
        return str(path)


def _git_revision() -> str | None:
    """Best-effort local git revision; never contacts a network."""
    try:
        proc = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
    except Exception:
        return None
    value = proc.stdout.strip()
    return value if proc.returncode == 0 and value else None


def _env_versions() -> dict:
    versions = {
        "python": platform.python_version(),
        "numpy": np.__version__,
    }
    for name in ("torch", "tensorflow", "tensorflow-cpu", "stardist", "csbdeep", "h5py"):
        try:
            versions[name] = metadata.version(name)
        except metadata.PackageNotFoundError:
            versions[name] = "not-installed"
    return versions


def verify_authorization(authorize: str | None) -> dict:
    """Require the exact frozen-rule SHA-256 and the dated authorization file."""
    if authorize is None:
        raise GateError(
            "--authorize 892029cd9fbe8c47079d84133ec4f8c3e224d9308eb948e7851c7843b69176e5 "
            "is required for both --smoke and --execute"
        )
    if authorize != EXPECTED_FROZEN_SHA256:
        raise GateError(
            f"authorization hash mismatch: {authorize!r} != {EXPECTED_FROZEN_SHA256}"
        )
    if not AUTHORIZATION.is_file():
        raise GateError(f"missing authorization record: {AUTHORIZATION}")
    text = AUTHORIZATION.read_text(encoding="utf-8")
    if EXPECTED_FROZEN_SHA256 not in text:
        raise GateError("authorization record does not name the frozen-rule SHA-256")
    return {"path": _rel(AUTHORIZATION), "sha256": sha256_file(AUTHORIZATION)}


def verify_frozen_gate() -> tuple[dict, dict, str]:
    """Verify the frozen JSON hash and return rule + frozen parameters."""
    actual = r3b.verify_frozen_rule(FROZEN_RULE)
    if actual != EXPECTED_FROZEN_SHA256:
        raise GateError(f"frozen rule sha mismatch: {actual}")
    rule = r3b.load_frozen_rule(FROZEN_RULE)
    params = r3b.frozen_parameters(rule)
    if tuple(params["indices"]) != tuple(rule["rows"]["indices"]):
        raise GateError("frozen row indices disagree with the frozen parameters")
    return rule, params, actual


def run_preflight() -> dict:
    """Run the host safety gate. Any non-SAFE result is a hard refusal."""
    command = ["bash", "scripts/crash_guard.sh", "--preflight"]
    try:
        proc = subprocess.run(
            command,
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=60,
            check=False,
        )
    except Exception as exc:  # pragma: no cover - environment failure path
        return {
            "command": command,
            "returncode": None,
            "safe": False,
            "result": "ERROR",
            "stdout": "",
            "stderr": str(exc),
        }
    stdout = proc.stdout or ""
    safe = proc.returncode == 0 and "RESULT: SAFE" in stdout
    result = "SAFE" if safe else ("BLOCKED" if proc.returncode == 2 else "ERROR")
    return {
        "command": command,
        "returncode": proc.returncode,
        "safe": safe,
        "result": result,
        "stdout": stdout,
        "stderr": proc.stderr or "",
    }


def check_preflight(preflight: dict) -> None:
    """Fail closed unless the preflight explicitly printed SAFE and exited 0."""
    if preflight.get("returncode") == 2:
        raise GateError("host preflight BLOCKED (crash_guard exit 2)")
    if not preflight.get("safe"):
        raise GateError("host preflight did not report 'RESULT: SAFE'")


def reject_forbidden_argv(argv: list[str]) -> None:
    """Reject sealed-data and preflight-bypass flags before parse/launch."""
    lowered = [str(value).lower() for value in argv]
    if any("test945" in value for value in lowered):
        raise GateError("test945 is sealed; refusing any argument containing 'test945'")
    if "--skip-preflight-check" in lowered:
        raise GateError("--skip-preflight-check is not allowed")


def resolve_rows(
    *,
    smoke: bool,
    row: int | None,
    indices: tuple[int, ...] | list[int],
) -> list[int]:
    """Smoke defaults to row 0; execute always uses the frozen 63-row set."""
    frozen = [int(index) for index in indices]
    if smoke:
        selected = 0 if row is None else int(row)
        if selected not in frozen:
            raise GateError(f"--row {selected} is not a frozen R3B row")
        return [selected]
    if row is not None:
        raise GateError("--row is only valid with --smoke")
    return frozen


def check_output_target(path: Path, *, mode: str) -> Path:
    """Refuse to overwrite any existing report; smoke may not target primary."""
    path = Path(path)
    if path.exists():
        raise GateError(f"refusing to overwrite existing output: {path}")
    if mode == "smoke" and path.resolve() == PRIMARY_OUT.resolve():
        raise GateError("smoke output may not target the primary full-battery output")
    return path


def atomic_json_exclusive(path: Path, payload: dict) -> None:
    """Write one JSON file atomically and refuse to replace an existing file."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(f".{path.name}.tmp.{os.getpid()}")
    try:
        with temporary.open("x", encoding="utf-8") as handle:
            json.dump(
                payload,
                handle,
                indent=2,
                sort_keys=True,
                allow_nan=False,
            )
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        try:
            os.link(temporary, path)
        except FileExistsError as exc:
            raise GateError(f"refusing to overwrite existing output: {path}") from exc
    finally:
        temporary.unlink(missing_ok=True)
    if not path.is_file():
        raise RuntimeError(f"atomic output failed: {path}")


def _parse_normalization(text: str) -> tuple[float, float]:
    match = re.search(
        r"normalize\([^,]+,\s*([0-9]+(?:\.[0-9]+)?)\s*,\s*([0-9]+(?:\.[0-9]+)?)",
        str(text),
    )
    if match is None:
        raise GateError(f"cannot parse P0.3 normalization: {text!r}")
    return float(match.group(1)), float(match.group(2))


def _parse_threshold(value) -> float | None:
    if value is None:
        return None
    text = str(value).strip()
    if not text or "default" in text.lower():
        return None
    try:
        return float(text)
    except ValueError as exc:
        raise GateError(f"cannot parse P0.3 detector threshold: {value!r}") from exc


def _detector_config(kind: str, parameters: dict) -> dict:
    expected_model = {
        "dapi": "2D_versatile_fluo",
        "he": "2D_versatile_he",
    }[kind]
    model = parameters.get("model")
    if model != expected_model:
        raise GateError(
            f"P0.3 {kind} detector model changed: {model!r} != {expected_model!r}"
        )
    pmin, pmax = _parse_normalization(parameters.get("normalization"))
    if kind == "dapi":
        n_tiles = (1, 1)
        norm_axis = None
    else:
        # P0.3 fixes model/normalization for the H&E detector and leaves the
        # library thresholds at their defaults. StarDist needs one tiling entry
        # per image axis, so RGB H&E uses (1, 1, 1); normalization is per channel.
        n_tiles = (1, 1, 1)
        norm_axis = (0, 1)
    return {
        "kind": kind,
        "model": model,
        "normalization": parameters.get("normalization"),
        "pmin": pmin,
        "pmax": pmax,
        "norm_axis": norm_axis,
        "prob_thresh": _parse_threshold(parameters.get("prob_thresh")),
        "nms_thresh": _parse_threshold(parameters.get("nms_thresh")),
        "n_tiles": n_tiles,
    }


def load_detector_configs(path: Path = P0_3_JSON) -> dict:
    """Read the P0.3 detector settings verbatim and verify the file identity."""
    actual = sha256_file(path)
    expected = r3b.INPUT_SHA256["docs/p0_3_stardist_dapi2he_val63.json"]
    if actual != expected:
        raise GateError(f"P0.3 detector settings sha mismatch: {actual} != {expected}")
    with Path(path).open("r", encoding="utf-8") as handle:
        payload = json.load(handle)
    return {
        "input": _detector_config("dapi", payload["input_detector"]["parameters"]),
        "he": _detector_config("he", payload["he_detector"]["parameters"]),
        "source": _rel(path),
        "sha256": actual,
    }


def load_group_ids(path: Path = P0_3_PER_IMAGE) -> dict[int, str]:
    """Map frozen rows to the registered P0.3 source-prefix group ids."""
    actual = sha256_file(path)
    expected = r3b.INPUT_SHA256["docs/p0_3_stardist_dapi2he_val63_per_image.jsonl"]
    if actual != expected:
        raise GateError(f"P0.3 per-image sha mismatch: {actual} != {expected}")
    mapping: dict[int, str] = {}
    with Path(path).open("r", encoding="utf-8") as handle:
        for line in handle:
            if not line.strip():
                continue
            row = json.loads(line)
            group_id = row.get("group_id")
            if group_id:
                mapping[int(row["index"])] = str(group_id)
    missing = [index for index in range(0, 621, 10) if index not in mapping]
    if missing:
        raise GateError(f"P0.3 per-image lacks group ids for frozen rows: {missing}")
    return mapping


def load_he_detector_models(configs: dict) -> dict:
    """Load each needed cached StarDist model exactly once (no downloads)."""
    import tensorflow as tf

    tf.config.threading.set_intra_op_parallelism_threads(1)
    tf.config.threading.set_inter_op_parallelism_threads(1)
    try:
        tf.config.set_visible_devices([], "GPU")
    except Exception:  # pragma: no cover - CPU-only environment already
        pass

    from stardist.models import StarDist2D

    models = {}
    for kind in ("input", "he"):
        cfg = configs[kind]
        name = cfg["model"]
        basedir = Path.home() / ".keras/models/StarDist2D" / name
        if not (basedir / name).is_dir():
            raise GateError(
                f"StarDist model {name!r} is not cached at {basedir / name}; "
                "network download is forbidden"
            )
        models[kind] = StarDist2D(None, name=name, basedir=str(basedir))
    return models


def _predict_labels(model, config: dict, image: np.ndarray) -> np.ndarray:
    """Run the frozen detector call, with a process-abort guard only."""
    from csbdeep.utils import normalize

    array = np.asarray(image)
    if config["kind"] == "dapi":
        if array.ndim != 2:
            raise GateError(f"DAPI detector requires HxW, got {array.shape}")
        flat = array.astype(np.float32)
    else:
        if array.ndim != 3 or array.shape[2] < 3:
            raise GateError(f"H&E detector requires HxWxC, got {array.shape}")
        flat = array[..., :3].astype(np.float32)

    std = float(np.nanstd(flat))
    if not np.isfinite(std) or std < DEGENERATE_STD_FLOOR:
        return np.zeros(flat.shape[:2], dtype=np.int32)
    if config["kind"] == "he":
        saturated = float(np.mean(flat >= 255.0))
        if saturated > SATURATED_FRACTION_FLOOR:
            return np.zeros(flat.shape[:2], dtype=np.int32)

    if config["norm_axis"] is None:
        normalized = normalize(flat, config["pmin"], config["pmax"])
    else:
        normalized = normalize(
            flat, config["pmin"], config["pmax"], axis=config["norm_axis"]
        )
    if config["kind"] == "he":
        normalized = np.clip(normalized, 0.0, 1.0)

    kwargs = {"n_tiles": config["n_tiles"], "show_tile_progress": False}
    if config["prob_thresh"] is not None:
        kwargs["prob_thresh"] = config["prob_thresh"]
    if config["nms_thresh"] is not None:
        kwargs["nms_thresh"] = config["nms_thresh"]
    labels, _ = model.predict_instances(normalized, **kwargs)
    return labels.astype(np.int32)


def build_arm_inputs(
    dapi: np.ndarray,
    base_labels: np.ndarray,
    perturbed: dict,
) -> list[dict]:
    """Return the four independent arms in the frozen order.

    Reference-label choice for the paired location metrics:
    - blank: empty labels (no input object is present);
    - shuffle: the frozen ``np.roll`` applied to the original DAPI labels;
    - deletion/insertion: the primitive's edited label map, so the reference is
      the intended structural edit rather than a second noisy detector pass.
    The H&E detector is always run on the generated H&E output.
    """
    plans: list[dict] = []
    for arm in ARM_ORDER:
        if arm == "blank":
            plans.append(
                {
                    "arm": arm,
                    "eligible": True,
                    "reason": None,
                    "dapi": perturbed["blank"]["dapi"],
                    "input_labels": np.zeros_like(base_labels, dtype=np.int32),
                    "edited_mask": None,
                    "unchanged_mask": None,
                    "perturb": {
                        "dapi_sha256": perturbed["blank"].get("dapi_sha256"),
                        "all_zero": perturbed["blank"].get("all_zero"),
                    },
                }
            )
        elif arm == "shuffle":
            plans.append(
                {
                    "arm": arm,
                    "eligible": True,
                    "reason": None,
                    "dapi": perturbed["shuffle"]["dapi"],
                    "input_labels": np.roll(base_labels, shift=(257, 131), axis=(0, 1)),
                    "edited_mask": None,
                    "unchanged_mask": None,
                    "perturb": {
                        "dapi_sha256": perturbed["shuffle"].get("dapi_sha256"),
                        "shift": perturbed["shuffle"].get("shift"),
                        "spatial_axes": perturbed["shuffle"].get("spatial_axes"),
                    },
                }
            )
        else:
            entry = perturbed.get(arm) or {}
            eligible = bool(entry.get("eligible"))
            if not eligible:
                plans.append(
                    {
                        "arm": arm,
                        "eligible": False,
                        "reason": entry.get("reason", f"missing_{arm}_plan"),
                        "dapi": None,
                        "input_labels": None,
                        "edited_mask": None,
                        "unchanged_mask": None,
                        "perturb": {},
                    }
                )
                continue
            plans.append(
                {
                    "arm": arm,
                    "eligible": True,
                    "reason": None,
                    "dapi": entry["dapi"],
                    "input_labels": entry["labels"],
                    "edited_mask": entry.get("edited_mask"),
                    "unchanged_mask": entry.get("unchanged_mask"),
                    "perturb": {
                        key: value
                        for key, value in entry.items()
                        if key
                        in {
                            "dapi_sha256",
                            "mask_sha256",
                            "selected_labels",
                            "removed",
                            "referent_label",
                            "inserted_label",
                            "destination",
                            "inserted_centroid",
                            "border_touching",
                            "unchanged_usable",
                        }
                    },
                }
            )
    return plans


def _summary_row(group_id: str, metrics: dict) -> dict:
    location = metrics["location"]
    counts = metrics["counts"]
    intensity = metrics["intensity"]
    return {
        "group_id": group_id,
        "tp": location["tp"],
        "fp": location["fp"],
        "fn": location["fn"],
        "input_count": location["input_count"],
        "predicted_count": location["predicted_count"],
        "location_precision": location["location_precision"],
        "location_recall": location["location_recall"],
        "location_F1": location["location_F1"],
        "median_centroid_distance_px": location["median_centroid_distance_px"],
        "count_error": counts["count_error"],
        "p99": intensity["p99"],
        "blank_output": intensity["blank_output"],
        "split": metrics["split"],
        "merge": metrics["merge"],
    }


def _make_record(
    *,
    row: int,
    group_id: str,
    arm: str,
    eligible: bool,
    status: str,
    reason: str | None,
    input_dapi: np.ndarray | None,
    output_he: np.ndarray | None,
    metrics: dict | None,
    wall_seconds: float | None,
    perturb: dict | None = None,
) -> dict:
    record = {
        "row": int(row),
        "group_id": group_id,
        "arm": arm,
        "eligible": bool(eligible),
        "status": status,
        "reason": reason,
        "input_dapi_sha256": (
            r3b.sha256_array(input_dapi) if input_dapi is not None else None
        ),
        "output_he_sha256": (
            r3b.sha256_array(output_he) if output_he is not None else None
        ),
        "perturb": perturb or {},
        "counts": None,
        "location": None,
        "count_metrics": None,
        "intensity": None,
        "mask_metrics": None,
        "wall_seconds": wall_seconds,
        "ru_maxrss_kib": int(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss),
    }
    if metrics is not None:
        location = metrics["location"]
        record["counts"] = {
            "input": location["input_count"],
            "predicted": location["predicted_count"],
            "tp": location["tp"],
            "fp": location["fp"],
            "fn": location["fn"],
        }
        record["location"] = location
        record["count_metrics"] = metrics["counts"]
        record["intensity"] = metrics["intensity"]
        record["mask_metrics"] = metrics["masks"]
    return record


def _run_pipeline(
    *,
    rows: list[int],
    params: dict,
    group_ids: dict[int, str],
    detector_configs: dict,
) -> tuple[list[dict], dict, float]:
    """Stream rows; return records, per-arm summaries, and total wall seconds."""
    import h5py
    import torch
    from he_dapi.model import load_generator
    from he_dapi.translate import _translate_raw

    torch.set_num_threads(1)
    try:
        torch.set_num_interop_threads(1)
    except RuntimeError:
        pass

    if not CHECKPOINT.is_file():
        raise GateError(f"missing checkpoint: {CHECKPOINT}")
    checkpoint_sha = sha256_file(CHECKPOINT)
    if checkpoint_sha != EXPECTED_CHECKPOINT_SHA256:
        raise GateError(
            f"checkpoint sha mismatch: {checkpoint_sha} != {EXPECTED_CHECKPOINT_SHA256}"
        )
    if not H5.is_file():
        raise GateError(f"missing H5: {H5}")
    h5_sha = sha256_file(H5)
    if h5_sha != EXPECTED_H5_SHA256:
        raise GateError(f"H5 sha mismatch: {h5_sha} != {EXPECTED_H5_SHA256}")

    generator = load_generator("dapi2he", weights=CHECKPOINT, device="cpu")
    generator.eval()
    detector_models = load_he_detector_models(detector_configs)

    started = time.perf_counter()
    records: list[dict] = []
    summary_rows: dict[str, list[dict]] = {arm: [] for arm in ARM_ORDER}

    with h5py.File(H5, "r") as handle:
        for index in rows:
            row_started = time.perf_counter()
            dapi = np.asarray(handle["mihc"][index, ..., 2])
            base_labels = _predict_labels(
                detector_models["input"], detector_configs["input"], dapi
            )
            perturbed = r3b.perturb_row(dapi, base_labels, params)
            plans = build_arm_inputs(dapi, base_labels, perturbed)

            for plan in plans:
                arm = plan["arm"]
                if not plan["eligible"]:
                    records.append(
                        _make_record(
                            row=index,
                            group_id=group_ids[index],
                            arm=arm,
                            eligible=False,
                            status="INELIGIBLE",
                            reason=plan["reason"],
                            input_dapi=None,
                            output_he=None,
                            metrics=None,
                            wall_seconds=None,
                            perturb=plan["perturb"],
                        )
                    )
                    continue

                arm_started = time.perf_counter()
                with torch.no_grad():
                    raw_he, _raw_source, _raw_identity = _translate_raw(
                        plan["dapi"],
                        direction="dapi2he",
                        model=generator,
                        weights=CHECKPOINT,
                        device="cpu",
                        tile=TILE,
                        stride=STRIDE,
                    )
                output_he = np.clip(raw_he, 0, 255).astype(np.uint8)
                predicted_labels = _predict_labels(
                    detector_models["he"], detector_configs["he"], output_he
                )
                metrics = r3b.arm_metrics(
                    plan["input_labels"],
                    output_he,
                    predicted_labels,
                    edited_mask=plan["edited_mask"],
                    unchanged_mask=plan["unchanged_mask"],
                )
                wall_seconds = time.perf_counter() - arm_started
                records.append(
                    _make_record(
                        row=index,
                        group_id=group_ids[index],
                        arm=arm,
                        eligible=True,
                        status="OK",
                        reason=None,
                        input_dapi=plan["dapi"],
                        output_he=output_he,
                        metrics=metrics,
                        wall_seconds=wall_seconds,
                        perturb=plan["perturb"],
                    )
                )
                summary_rows[arm].append(_summary_row(group_ids[index], metrics))

            elapsed = time.perf_counter() - row_started
            print(
                f"[ROW {index}] arms={len(plans)} "
                f"base_nuclei={int(base_labels.max())} wall={elapsed:.2f}s",
                flush=True,
            )
            del dapi, base_labels, perturbed, plans

    summaries: dict[str, dict] = {}
    for arm in ARM_ORDER:
        arm_rows = summary_rows[arm]
        if arm_rows:
            summaries[arm] = r3b.summarize_arm(arm_rows)
        else:
            summaries[arm] = {
                "n": 0,
                "mode": "report_only",
                "note": "no eligible rows; no imputation",
            }
    return records, summaries, time.perf_counter() - started


def _metadata(
    *,
    mode: str,
    rows: list[int],
    frozen_sha: str,
    checkpoint_sha: str,
    authorization: dict,
    h5_sha: str,
    detector_configs: dict,
    preflight: dict,
    git_revision: str | None,
    env: dict,
) -> dict:
    return {
        "schema_version": SCHEMA_VERSION,
        "timestamp_utc": utc_now(),
        "mode": mode,
        "rows": rows,
        "arms": list(ARM_ORDER),
        "frozen_rule_sha256": frozen_sha,
        "checkpoint": {"path": _rel(CHECKPOINT), "sha256": checkpoint_sha},
        "authorization": authorization,
        "h5": {"path": _rel(H5), "sha256": h5_sha},
        "p0_3": {"path": _rel(P0_3_JSON), "sha256": detector_configs["sha256"]},
        "array_hash_method": "s4_r3b.sha256_array (shape+dtype+contiguous bytes)",
        "code_bundle": {
            "runner": {"path": _rel(RUNNER), "sha256": sha256_file(RUNNER)},
            "s4_r3b": {"path": _rel(S4_R3B), "sha256": sha256_file(S4_R3B)},
        },
        "git_revision": git_revision,
        "env": env,
        "preflight": preflight,
        "detector_settings": {
            "input": detector_configs["input"],
            "he": detector_configs["he"],
            "source": detector_configs["source"],
            "sha256": detector_configs["sha256"],
        },
        "assumptions": [
            "DAPI reference labels come from the frozen StarDist fluo settings on "
            "the original row DAPI; blank uses empty labels and shuffle uses the "
            "frozen np.roll of those labels.",
            "Deletion/insertion reference labels are the primitive edited label maps.",
            "H&E output is clipped and cast to uint8 before hashing/detection, "
            "matching the repo prediction convention; _translate_raw itself "
            "returns float32 in [0,255].",
            "P0.3 does not list H&E n_tiles/thresholds; StarDist defaults are used "
            "for prob/NMS, and RGB H&E uses n_tiles=(1,1,1) with per-channel 1-99.8 "
            "normalization.",
            "A std<1 process-abort guard returns empty labels for degenerate inputs; "
            "this is not a detector threshold.",
        ],
    }


def make_output_document(
    *,
    metadata: dict,
    records: list[dict],
    summary_by_arm: dict,
    total_wall_seconds: float,
) -> dict:
    """Assemble the immutable report without any image arrays."""
    payload = dict(metadata)
    payload["records"] = records
    payload["summary_by_arm"] = summary_by_arm
    payload["grouped_bootstrap_by_arm"] = {
        arm: summary.get("grouped_bootstrap")
        for arm, summary in summary_by_arm.items()
        if isinstance(summary, dict)
    }
    payload["resources"] = {
        "ru_maxrss_kib": int(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss),
        "wall_seconds": float(total_wall_seconds),
    }
    missing = [key for key in REQUIRED_TOP_LEVEL_KEYS if key not in payload]
    if missing:
        raise RuntimeError(f"internal schema error, missing keys: {missing}")
    return payload


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Authorized R3B reverse-diagnostic battery runner. Both modes require "
            "the frozen-rule authorization hash and a SAFE crash_guard preflight."
        )
    )
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--smoke", action="store_true", help="1-row smoke, four arms")
    mode.add_argument("--execute", action="store_true", help="full frozen 63-row battery")
    parser.add_argument("--row", type=int, default=None, help="smoke row (default 0)")
    parser.add_argument("--out", type=Path, default=None, help="output JSON path")
    parser.add_argument("--authorize", default=None, help="frozen-rule SHA-256")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="verify static gates and print the plan; no preflight/load/inference",
    )
    return parser


def _print_dry_run(
    *,
    mode: str,
    rows: list[int],
    out_path: Path,
    frozen_sha: str,
    detector_configs: dict,
    authorization: dict,
) -> None:
    print(
        json.dumps(
            {
                "dry_run": True,
                "mode": mode,
                "rows": rows,
                "arms": list(ARM_ORDER),
                "out": _rel(out_path),
                "frozen_rule_sha256": frozen_sha,
                "authorization": authorization,
                "checkpoint": _rel(CHECKPOINT),
                "h5": _rel(H5),
                "detector_settings": {
                    "input": detector_configs["input"],
                    "he": detector_configs["he"],
                    "source": detector_configs["source"],
                },
                "preflight": "SKIPPED_DRY_RUN",
                "note": "No model load, image inference, or output write.",
            },
            indent=2,
            sort_keys=True,
        )
    )


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    parser = _build_parser()
    try:
        args = parser.parse_args(argv)
    except SystemExit as exc:
        return int(exc.code)

    try:
        reject_forbidden_argv(argv)
        if not args.smoke and not args.execute:
            raise GateError("choose exactly one of --smoke or --execute")
        if args.execute and args.row is not None:
            raise GateError("--row is only valid with --smoke")

        mode = "smoke" if args.smoke else "execute"
        authorization = verify_authorization(args.authorize)
        rule, params, frozen_sha = verify_frozen_gate()
        rows = resolve_rows(smoke=args.smoke, row=args.row, indices=params["indices"])

        out_path = args.out or (SMOKE_OUT if args.smoke else PRIMARY_OUT)
        check_output_target(out_path, mode=mode)
        # The full-battery report is never clobbered, including by a smoke run.
        if PRIMARY_OUT.exists():
            raise GateError(f"primary output already exists: {PRIMARY_OUT}")

        detector_configs = load_detector_configs(P0_3_JSON)
        group_ids = load_group_ids(P0_3_PER_IMAGE)

        if args.dry_run:
            _print_dry_run(
                mode=mode,
                rows=rows,
                out_path=out_path,
                frozen_sha=frozen_sha,
                detector_configs=detector_configs,
                authorization=authorization,
            )
            return 0

        preflight = run_preflight()
        check_preflight(preflight)

        checkpoint_sha = sha256_file(CHECKPOINT)
        if checkpoint_sha != EXPECTED_CHECKPOINT_SHA256:
            raise GateError(
                f"checkpoint sha mismatch: {checkpoint_sha} != "
                f"{EXPECTED_CHECKPOINT_SHA256}"
            )
        if checkpoint_sha != rule.get("selected_generator_sha256"):
            raise GateError("checkpoint does not match the frozen selected generator")
        h5_sha = sha256_file(H5)
        if h5_sha != EXPECTED_H5_SHA256:
            raise GateError(f"H5 sha mismatch: {h5_sha} != {EXPECTED_H5_SHA256}")

        records, summaries, total_wall = _run_pipeline(
            rows=rows,
            params=params,
            group_ids=group_ids,
            detector_configs=detector_configs,
        )
        metadata = _metadata(
            mode=mode,
            rows=rows,
            frozen_sha=frozen_sha,
            checkpoint_sha=checkpoint_sha,
            authorization=authorization,
            h5_sha=h5_sha,
            detector_configs=detector_configs,
            preflight=preflight,
            git_revision=_git_revision(),
            env=_env_versions(),
        )
        payload = make_output_document(
            metadata=metadata,
            records=records,
            summary_by_arm=summaries,
            total_wall_seconds=total_wall,
        )
        atomic_json_exclusive(out_path, payload)
        print(
            f"[DONE] mode={mode} rows={len(rows)} records={len(records)} "
            f"out={out_path} wall={total_wall:.2f}s"
        )
        return 0
    except (GateError, r3b.FrozenViolation) as exc:
        print(f"REFUSED: {exc}", file=sys.stderr)
        return 3
    except KeyboardInterrupt:
        print("STOPPED: keyboard interrupt; no resume, partial output not written", file=sys.stderr)
        return 130
    except Exception as exc:  # pragma: no cover - technical-stop path
        if os.environ.get("R3B_TRACEBACK"):
            import traceback

            traceback.print_exc()
        print(f"TECHNICAL_STOP: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
