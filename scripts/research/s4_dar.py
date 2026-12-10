#!/usr/bin/env python3
"""S3-037 / D-A-R: frozen-science, process-isolated oracle decode.

Preparation modes never load a model or a registered image patch.  Execution is
available only through --execute after the separate owner/host gate.  Generator,
StarDist detector, and oracle decode workers are sequential short-lived
processes; no scientific threshold, checkpoint, split, or retry option exists.
"""
from __future__ import annotations

import argparse
import ast
import hashlib
import importlib.util
import json
import math
import os
import resource
import signal
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path

# These must be set before any numerical package is imported by a worker.
for _name in (
    "OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS",
    "NUMEXPR_NUM_THREADS", "VECLIB_MAXIMUM_THREADS",
    "TF_NUM_INTRAOP_THREADS", "TF_NUM_INTEROP_THREADS",
):
    os.environ[_name] = "1"
os.environ["CUDA_VISIBLE_DEVICES"] = ""
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
os.environ["HF_HUB_OFFLINE"] = "1"
os.environ["TRANSFORMERS_OFFLINE"] = "1"

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = Path(__file__).resolve()
LAUNCHER = ROOT / "scripts/research/s4_dar.sh"
OUT_DIR = ROOT / "docs/research/s4/forward/dar"
DATE = "20261205"
RESULT_PATH = OUT_DIR / f"oracle_decode_{DATE}.json"
PER_IMAGE_PATH = OUT_DIR / f"oracle_decode_{DATE}_per_image.jsonl"
GT_OBJECTS_PATH = OUT_DIR / f"oracle_decode_{DATE}_gt_objects.jsonl"
SUMS_PATH = OUT_DIR / f"oracle_decode_{DATE}.SHA256SUMS"
MANIFEST_PATH = OUT_DIR / f"run_manifest_{DATE}.json"
EVENT_LOG_PATH = OUT_DIR / f"execution_{DATE}.jsonl"
CACHE_DIR = OUT_DIR / f"cache_{DATE}"
GENERATED_DIR = OUT_DIR / f"generated_{DATE}"
ROW_RESULTS_DIR = OUT_DIR / f"row_results_{DATE}"
PROCESSES_DIR = OUT_DIR / f"processes_{DATE}"
SUPERVISOR_TIME_PATH = OUT_DIR / f"supervisor_{DATE}.time"

CHECKPOINT = Path("/home/bikash/kaggle_m2cal_output/checkpoints/he2dapi_m2cal_512/checkpoint_epoch5.pt")
H5 = ROOT / "data/processed/hemit_val_registered_1024.h5"
PRIOR_H5 = ROOT / "data/processed/hemit_val_registered_he_nuclei_1024_eval63.h5"
THRESHOLD_CONTROL = ROOT / "docs/research/m2/threshold_diagnosis.json"
DEFAULT_CONTROL = ROOT / "docs/research/m2/m2_e5_fullprior_val1024.json"
DEFAULT_PER_IMAGE = ROOT / "docs/research/m2/m2_e5_fullprior_val1024_per_image.jsonl"
EVALUATOR = ROOT / "src/models/eval_nuclear.py"
EVAL_OFFLINE = ROOT / "src/models/eval_offline.py"
TRAIN_PAIRED = ROOT / "src/models/train_paired.py"
PLAN = ROOT / "docs/research/s4/research/BIDIRECTIONAL_RESEARCH_PLAN.md"
ORIGINAL_SCRIPT = ROOT / "scripts/research/s2_oracle_decode.py"
ORIGINAL_OUT = ROOT / "docs/research/s2_diag/eval/da"
ORIGINAL_CACHE_DIR = ORIGINAL_OUT / "cache"
ORIGINAL_ROW0 = ORIGINAL_CACHE_DIR / "row_000000.npz"
STARDIST_DIR = Path("/home/bikash/.keras/models/StarDist2D/2D_versatile_fluo/2D_versatile_fluo")
PROVENANCE_ROOT = ROOT / "data/raw/hemit/extracted"

INDICES = tuple(range(0, 630, 10))
IOU_THRESHOLD = 0.5
SUPPORT_F1 = 0.32558310827399956
BOOTSTRAP = 2000
BOOTSTRAP_SEED = 20261102
RSS_TARGET_MIB = 768.0
RSS_HARD_MIB = 1024.0
ROW_TIMEOUT_SECONDS = 20 * 60
WALL_TIMEOUT_SECONDS = 12 * 60 * 60
POLL_SECONDS = 1.0

SCIENCE_RULE = (
    "S3-017-D-A-v1|fixed_checkpoint=M2-CAL-e5|split=registered-val1024|"
    "rows=0,10,...,620|n=63|GT=StarDist-2D_versatile_fluo-default-frozen|"
    "generated_prob_thresh=0.5|control=default-StarDist-NMS-on-identical-raw-candidates|"
    "one_change=GT-assisted-pre-NMS-oracle-selection|matching=Hungarian-IoU>=0.5|"
    "support=oracle_micro_F1>=0.32558310827399956_AND_default_FN_with_preNMS_match_fraction>=0.5|"
    "budget=0_T4h|RSS_target<=768MiB|RSS_hard_stop=1GiB|"
    "stop=first_complete_result_or_technical_resource_stop|"
    "forbid=threshold_grid,checkpoint_shopping,seed_shopping,test945"
)
SCIENCE_RULE_SHA256 = "88805b0e692092b25dc1d0ce2406b35a1b111450a61ad5c66d6f2abaf85ba2b6"
IMPLEMENTATION_RULE = (
    "S3-032-D-A-R-v1|science_rule_sha256=88805b0e692092b25dc1d0ce2406b35a1b111450a61ad5c66d6f2abaf85ba2b6|"
    "checkpoint_sha256=0d0d5e81bb712bf3d9d07e9325a0680789916f6b5b75520e461bf3f63af4a82b|"
    "h5_sha256=2f339c4cf2d17d3bd349492acd6bbd719a353a293191f15e93cd341cf762443a|"
    "prior_sha256=0f44524c74dbf88d5c0db65aab0d5285b05d1d21e9003f2cb0e6d33758d7b6eb|"
    "rows=0,10,...,620|n=63|generated_prob=0.5|nms=0.3|matching=Hungarian-IoU>=0.5|"
    "change=sequential_process_isolation_streaming_and_supervision_only|"
    "reuse=validated_row_000000_npz_sha256_29309a2ec6c21dc8c9327474c0714b918f4fb13887b29d1fdc38350012fcdcff_only|"
    "control=per_row_prediction_GT_raw_NMS_and_aggregate_metric_parity|support=original_D-A_only|"
    "models_never_coresident|RSS_target<=768MiB|RSS_hard_stop=1GiB_job_tree|wall_stop=12h|"
    "row_timeout=20min|budget=0_T4h|stop=first_complete_result_or_any_parity_resource_technical_stop|test945=sealed"
)
IMPLEMENTATION_RULE_SHA256 = "759b9daaa024c3d6a576e07dd382f63ce288fbd9f44bfb6e3bb268b9b8bc4d51"
ORIGINAL_ROW0_SHA256 = "29309a2ec6c21dc8c9327474c0714b918f4fb13887b29d1fdc38350012fcdcff"
ORIGINAL_SCRIPT_SHA256 = "d39b71fd5bc70c9c4170c9d34bef4b234f81ec5a52abaf76aa8fe46d9d46bed3"

EXPECTED_HASHES = {
    CHECKPOINT: "0d0d5e81bb712bf3d9d07e9325a0680789916f6b5b75520e461bf3f63af4a82b",
    H5: "2f339c4cf2d17d3bd349492acd6bbd719a353a293191f15e93cd341cf762443a",
    PRIOR_H5: "0f44524c74dbf88d5c0db65aab0d5285b05d1d21e9003f2cb0e6d33758d7b6eb",
    THRESHOLD_CONTROL: "145c11ae2b4075073dc6963b9bfc6dc1fc61d06a3ea406d82a8da70a7fbabe29",
    DEFAULT_CONTROL: "66b40ed26c4fc104055ea0553656960a2259713e702718e2387f76cfc08a0871",
    DEFAULT_PER_IMAGE: "57f9ddeb3855ecd8340f0bf33cdd3cf92a2d29bc80d6c72707fc5d4fec40714e",
    EVALUATOR: "4314a12f3f1e0d9b598e64691876b6f74200295578ea8538e8f46ddce95e3592",
    EVAL_OFFLINE: "860133f90a08aea91a8b2b3177fb24c8238bfcd0ef99161a3631cc7f4117b3d2",
    TRAIN_PAIRED: "3598b1ea68dca8b637a8377e528bca8e53aae3f3d3f917b7a7447b2fc0ed1f81",
    PLAN: "86708eea894f538c7da83966b503a8d3fdcc152043cfc98204c524afa28a49f2",
}
STOPPED_ARTIFACT_HASHES = {
    ORIGINAL_SCRIPT: ORIGINAL_SCRIPT_SHA256,
    ORIGINAL_ROW0: ORIGINAL_ROW0_SHA256,
    ORIGINAL_OUT / "PREP.md": "f31fa5ac9cfb3b9cc91673ba5bbcf5ff55518317f3d3b29e4e90115bb30d22b6",
    ORIGINAL_OUT / "ORACLE_DECODE_RESULT.md": "c40cf24e289dd040537b641f0f6213dcd76b5fdf6e95d5037ab27b2186f789a7",
    ORIGINAL_OUT / "oracle_decode_20261130_per_image.jsonl.tmp": "e5d4e3041da53faa40a9170ea4b34b9e6a40fde3f51b29d5bd170834bee02b8d",
    ORIGINAL_OUT / "oracle_decode_20261130_gt_objects.jsonl.tmp": "b869fa6a1124acfe8daf1d690c9e2513aca4789d5ac74d9d131cad489d0b4b36",
}


class TechnicalStop(RuntimeError):
    """A fail-closed technical outcome, never a scientific SCREEN_FAIL."""

    def __init__(self, message: str, code: str = "TECHNICAL_STOP"):
        super().__init__(message)
        self.code = code


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(8 * 1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def sha256_array(array) -> str:
    import numpy as np
    return hashlib.sha256(np.ascontiguousarray(array).tobytes()).hexdigest()


def sha256_arrays(arrays) -> str:
    import numpy as np
    digest = hashlib.sha256()
    for array in arrays:
        arr = np.ascontiguousarray(array)
        digest.update(json.dumps({"shape": arr.shape, "dtype": arr.dtype.str}, sort_keys=True).encode())
        digest.update(arr.tobytes())
    return digest.hexdigest()


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def atomic_json(path: Path, value) -> None:
    temp = path.with_name(path.name + ".tmp")
    with temp.open("x", encoding="utf-8") as handle:
        json.dump(value, handle, indent=2, allow_nan=False)
        handle.write("\n")
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(temp, path)


def atomic_npz(path: Path, arrays: dict) -> None:
    import numpy as np
    temp = path.with_name(path.name + ".tmp")
    with temp.open("xb") as handle:
        np.savez_compressed(handle, **arrays)
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(temp, path)


def require_absent(paths) -> None:
    existing = [str(path) for path in paths if Path(path).exists()]
    if existing:
        raise TechnicalStop(f"refusing overwrite/resume; dated output exists: {existing[0]}", "OUTPUT_EXISTS")


def implementation_sha256() -> str:
    return sha256_file(SCRIPT)


def science_metadata(index: int, expected: dict, implementation_sha: str) -> dict:
    return {
        "cache_schema": "S3-037-D-A-R-row-v1",
        "index": index,
        "rule_sha256": SCIENCE_RULE_SHA256,
        "implementation_rule_sha256": IMPLEMENTATION_RULE_SHA256,
        "script_sha256": ORIGINAL_SCRIPT_SHA256,
        "implementation_sha256": implementation_sha,
        "checkpoint_sha256": EXPECTED_HASHES[CHECKPOINT],
        "h5_sha256": EXPECTED_HASHES[H5],
        "prior_sha256": EXPECTED_HASHES[PRIOR_H5],
        "generated_sha256": expected["prediction_sha256"],
        "generated_prob_thresh": 0.5,
        "nms_thresh": 0.3,
    }


def load_npz(path: Path, names: tuple[str, ...]) -> tuple[dict, dict]:
    import numpy as np
    arrays = {}
    with np.load(path, allow_pickle=False) as cached:
        if set(cached.files) != {"metadata_json", *names}:
            raise TechnicalStop(f"foreign or malformed NPZ members: {path}", "CACHE_MISMATCH")
        metadata = json.loads(cached["metadata_json"].item())
        for name in names:
            arrays[name] = cached[name]
    return metadata, arrays


def validate_original_row0(deep: bool, expected: dict) -> dict:
    if sha256_file(ORIGINAL_ROW0) != ORIGINAL_ROW0_SHA256:
        raise TechnicalStop("original row-0 NPZ file SHA mismatch", "CACHE_MISMATCH")
    names = ("generated", "gt_labels", "raw_points", "raw_prob", "raw_dist")
    # np.load is lazy: shallow verification reads only the small metadata member.
    if not deep:
        import numpy as np
        with np.load(ORIGINAL_ROW0, allow_pickle=False) as cached:
            if set(cached.files) != {"metadata_json", *names}:
                raise TechnicalStop("original row-0 NPZ members differ", "CACHE_MISMATCH")
            metadata = json.loads(cached["metadata_json"].item())
        arrays = None
    else:
        metadata, arrays = load_npz(ORIGINAL_ROW0, names)
    required = science_metadata(0, expected, "unused")
    for key in (
        "index", "rule_sha256", "script_sha256", "checkpoint_sha256", "h5_sha256",
        "prior_sha256", "generated_sha256", "generated_prob_thresh", "nms_thresh",
    ):
        if metadata.get(key) != required[key]:
            raise TechnicalStop(f"original row-0 metadata mismatch: {key}", "CACHE_MISMATCH")
    if arrays is not None:
        generated = arrays["generated"]
        gt_labels = arrays["gt_labels"]
        points, prob, dist = arrays["raw_points"], arrays["raw_prob"], arrays["raw_dist"]
        if generated.shape != (1024, 1024) or generated.dtype.name != "uint8":
            raise TechnicalStop("original row-0 generated array malformed", "CACHE_MISMATCH")
        if gt_labels.shape != generated.shape or int(gt_labels.max()) != expected["gt_count"]:
            raise TechnicalStop("original row-0 GT array/count malformed", "CACHE_MISMATCH")
        if points.shape != (len(prob), 2) or dist.shape != (len(prob), 32):
            raise TechnicalStop("original row-0 raw arrays malformed", "CACHE_MISMATCH")
        if sha256_array(generated) != expected["prediction_sha256"]:
            raise TechnicalStop("original row-0 generated content SHA mismatch", "CACHE_MISMATCH")
        if metadata.get("raw_arrays_sha256") != sha256_arrays((points, prob, dist)):
            raise TechnicalStop("original row-0 raw content SHA mismatch", "CACHE_MISMATCH")
        if metadata.get("gt_labels_sha256") != sha256_array(gt_labels):
            raise TechnicalStop("original row-0 GT content SHA mismatch", "CACHE_MISMATCH")
    return metadata


def verify_provenance(expected_rows: dict) -> None:
    input_dir = PROVENANCE_ROOT / "val/input"
    label_dir = PROVENANCE_ROOT / "val/label"
    files = sorted(input_dir.glob("*.tif"))
    if len(files) < 630:
        raise TechnicalStop("fewer than 630 val provenance inputs", "PROTOCOL_MISMATCH")
    for index in INDICES:
        path = files[index]
        if not (label_dir / path.name).is_file() or "_patch_" not in path.name:
            raise TechnicalStop(f"invalid paired provenance at row {index}", "PROTOCOL_MISMATCH")
        expected = expected_rows[index]
        if path.name != expected["source_file"] or path.name.split("_patch_", 1)[0] != expected["group_id"]:
            raise TechnicalStop(f"provenance/control mismatch at row {index}", "PROTOCOL_MISMATCH")


def verify_inputs(deep_cache: bool = False) -> dict:
    if hashlib.sha256(SCIENCE_RULE.encode()).hexdigest() != SCIENCE_RULE_SHA256:
        raise TechnicalStop("original D-A science rule hash mismatch", "PROTOCOL_MISMATCH")
    if hashlib.sha256(IMPLEMENTATION_RULE.encode()).hexdigest() != IMPLEMENTATION_RULE_SHA256:
        raise TechnicalStop("D-A-R implementation rule hash mismatch", "PROTOCOL_MISMATCH")
    hashes = {}
    for path, expected in {**EXPECTED_HASHES, **STOPPED_ARTIFACT_HASHES}.items():
        if not path.is_file():
            raise TechnicalStop(f"missing pinned input: {path}", "INPUT_MISSING")
        actual = sha256_file(path)
        if actual != expected:
            raise TechnicalStop(f"pinned input hash mismatch: {path}: {actual}", "INPUT_MISMATCH")
        hashes[str(path)] = actual

    threshold = read_json(THRESHOLD_CONTROL)
    protocol = threshold["protocol"]
    if (protocol["h5"], protocol["num"], protocol["stride"], protocol["patch_size"]) != (
        "data/processed/hemit_val_registered_1024.h5", 630, 10, 1024
    ):
        raise TechnicalStop("threshold-control protocol mismatch", "PROTOCOL_MISMATCH")
    expected_control = threshold["checkpoints"]["checkpoint_epoch5.pt"]["0.5"]
    default = read_json(DEFAULT_CONTROL)
    if (default["n"], default["requested_num"], default["sample_stride"]) != (63, 630, 10):
        raise TechnicalStop("default-control sampling mismatch", "PROTOCOL_MISMATCH")
    if default["checkpoint"] != str(CHECKPOINT) or default["h5_sha256"] != EXPECTED_HASHES[H5]:
        raise TechnicalStop("default-control identity mismatch", "PROTOCOL_MISMATCH")
    if default["detector"]["parameters"]["model"] != "2D_versatile_fluo":
        raise TechnicalStop("default-control detector mismatch", "PROTOCOL_MISMATCH")

    expected_rows = {}
    with DEFAULT_PER_IMAGE.open(encoding="utf-8") as handle:
        for line in handle:
            row = json.loads(line)
            expected_rows[row["index"]] = row
    if tuple(sorted(expected_rows)) != INDICES:
        raise TechnicalStop("default per-image rows are not registered val63", "PROTOCOL_MISMATCH")
    verify_provenance(expected_rows)

    thresholds_path = STARDIST_DIR / "thresholds.json"
    if not thresholds_path.is_file():
        raise TechnicalStop("local StarDist thresholds unavailable; network fallback forbidden", "INPUT_MISSING")
    thresholds = read_json(thresholds_path)
    if thresholds != {"prob": 0.479071463157368, "nms": 0.3}:
        raise TechnicalStop("frozen GT detector defaults differ", "PROTOCOL_MISMATCH")
    for name in ("config.json", "weights_best.h5", "thresholds.json"):
        path = STARDIST_DIR / name
        if not path.is_file():
            raise TechnicalStop(f"missing local StarDist resource: {path}", "INPUT_MISSING")
        hashes[str(path)] = sha256_file(path)

    import h5py
    with h5py.File(H5, "r") as h5, h5py.File(PRIOR_H5, "r") as prior:
        if h5["he"].shape[0] < 630 or h5["mihc"].shape[0] < 630 or prior["he_nuclei"].shape[0] != 630:
            raise TechnicalStop("registered input/prior row mismatch", "PROTOCOL_MISMATCH")

    old_rows = tuple(path.name for path in ORIGINAL_CACHE_DIR.glob("row_*.npz"))
    if old_rows != ("row_000000.npz",):
        raise TechnicalStop(f"only original row_000000.npz is eligible; found {old_rows}", "CACHE_MISMATCH")
    original_metadata = validate_original_row0(deep_cache, expected_rows[0])
    hashes[str(SCRIPT)] = implementation_sha256()
    if LAUNCHER.is_file():
        hashes[str(LAUNCHER)] = sha256_file(LAUNCHER)
    return {
        "task": "S3-037 / D-A-R",
        "created_utc": utc_now(),
        "science_rule": SCIENCE_RULE,
        "science_rule_sha256": SCIENCE_RULE_SHA256,
        "implementation_rule": IMPLEMENTATION_RULE,
        "implementation_rule_sha256": IMPLEMENTATION_RULE_SHA256,
        "implementation_sha256": implementation_sha256(),
        "indices": list(INDICES),
        "hashes": hashes,
        "expected_control": expected_control,
        "expected_rows": {str(index): expected_rows[index] for index in INDICES},
        "gt_defaults": thresholds,
        "original_row0_metadata": original_metadata,
        "original_row0_deep_validated": deep_cache,
        "test945": "not_read",
    }


def meminfo_mib() -> dict:
    values = {}
    for line in Path("/proc/meminfo").read_text().splitlines():
        key, value = line.split(":", 1)
        if key in {"MemAvailable", "SwapFree"}:
            values[key] = int(value.strip().split()[0]) / 1024.0
    return values


def check_host() -> None:
    mem = meminfo_mib()
    if mem.get("MemAvailable", 0) < 800 or mem.get("SwapFree", 0) < 300:
        raise TechnicalStop(f"host envelope failed: {mem}", "HOST_RESOURCE_STOP")
    # Refuse concurrent scientific/model-load jobs; shells containing command
    # text are ignored, as are this process and its GNU-time/Python ancestors.
    ancestors = set()
    pid = os.getpid()
    while pid > 1 and pid not in ancestors:
        ancestors.add(pid)
        try:
            raw = Path(f"/proc/{pid}/stat").read_text()
            pid = int(raw[raw.rfind(")") + 2:].split()[1])
        except (FileNotFoundError, IndexError, ValueError):
            break
    for entry in Path("/proc").iterdir():
        if not entry.name.isdigit() or int(entry.name) in ancestors:
            continue
        try:
            executable = (entry / "exe").resolve().name
            if not executable.startswith("python"):
                continue
            args = (entry / "cmdline").read_bytes().split(b"\0")
        except (FileNotFoundError, ProcessLookupError, PermissionError):
            continue
        heavy = False
        for arg in args:
            name = arg.decode(errors="replace")
            if name.endswith("train_paired.py"):
                heavy = True
            if name.endswith("s4_p02_onnx.py") and (b"--execute" in args or b"--worker" in args):
                heavy = True
            if name.endswith("s4_dar.py") and (b"--execute" in args or b"--worker" in args):
                heavy = True
        if heavy:
            raise TechnicalStop(f"another heavy model job is active at PID {entry.name}", "CONCURRENT_JOB_STOP")


def proc_table() -> dict[int, dict]:
    table = {}
    for entry in Path("/proc").iterdir():
        if not entry.name.isdigit():
            continue
        try:
            raw = (entry / "stat").read_text()
            tail = raw[raw.rfind(")") + 2:].split()
            pid = int(entry.name)
            table[pid] = {
                "ppid": int(tail[1]), "pgid": int(tail[2]),
                "rss_pages": int(tail[21]),
            }
        except (FileNotFoundError, ProcessLookupError, IndexError, ValueError):
            continue
    if os.getpid() not in table:
        raise TechnicalStop("cannot bound job tree: /proc/self/stat unavailable", "SUPERVISOR_FAILURE")
    return table


def job_tree_rss_mib(active_pid: int | None = None) -> float:
    table = proc_table()
    children = {}
    for pid, record in table.items():
        children.setdefault(record["ppid"], []).append(pid)
    included = set()

    def add_tree(pid: int) -> None:
        if pid in included:
            return
        included.add(pid)
        for child in children.get(pid, []):
            add_tree(child)

    add_tree(os.getpid())
    parent = os.getppid()
    try:
        if parent in table and Path(f"/proc/{parent}/exe").resolve() == Path("/usr/bin/time"):
            included.add(parent)
    except (FileNotFoundError, ProcessLookupError):
        pass
    if active_pid is not None:
        if active_pid not in table:
            raise TechnicalStop("active worker disappeared during RSS poll", "SUPERVISOR_FAILURE")
        add_tree(active_pid)
        pgid = table[active_pid]["pgid"]
        included.update(pid for pid, record in table.items() if record["pgid"] == pgid)
    pages = sum(table[pid]["rss_pages"] for pid in included if pid in table)
    return pages * os.sysconf("SC_PAGE_SIZE") / (1024 ** 2)


class Supervisor:
    def __init__(self, event_path: Path | None = None, rss_limit_mib: float = RSS_HARD_MIB,
                 wall_seconds: float = WALL_TIMEOUT_SECONDS, poll_seconds: float = POLL_SECONDS):
        self.started = time.monotonic()
        self.event_path = event_path
        self.rss_limit_mib = rss_limit_mib
        self.wall_seconds = wall_seconds
        self.poll_seconds = poll_seconds
        self.peak_rss_mib = 0.0
        self.last_resource_log = 0.0

    def elapsed(self) -> float:
        return time.monotonic() - self.started

    def log(self, event: str, **fields) -> None:
        if self.event_path is None:
            return
        record = {"time_utc": utc_now(), "elapsed_seconds": self.elapsed(), "event": event, **fields}
        with self.event_path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(record, allow_nan=False) + "\n")
            handle.flush()

    def poll_rss(self, active_pid: int | None = None) -> float:
        rss = job_tree_rss_mib(active_pid)
        self.peak_rss_mib = max(self.peak_rss_mib, rss)
        now = time.monotonic()
        if self.event_path is not None and now - self.last_resource_log >= 60:
            self.log("resource", job_tree_rss_mib=rss, peak_rss_mib=self.peak_rss_mib)
            self.last_resource_log = now
        if rss > RSS_TARGET_MIB and self.event_path is not None:
            self.log("rss_target_exceeded", job_tree_rss_mib=rss)
        return rss

    def check_limits(self) -> None:
        if self.elapsed() > self.wall_seconds:
            raise TechnicalStop("12-hour wall cap exceeded", "WALL_TIMEOUT")
        rss = self.poll_rss()
        own_peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0
        self.peak_rss_mib = max(self.peak_rss_mib, own_peak)
        if self.peak_rss_mib > self.rss_limit_mib:
            raise TechnicalStop(f"job-tree RSS exceeded {self.rss_limit_mib} MiB", "RSS_STOP")

    @staticmethod
    def _kill_worker_tree(proc: subprocess.Popen, wrapped_by_time: bool) -> None:
        try:
            table = proc_table()
        except TechnicalStop:
            table = {}
        children = {}
        for pid, record in table.items():
            children.setdefault(record["ppid"], []).append(pid)
        victims = set()

        def add_tree(pid: int) -> None:
            if pid in victims:
                return
            victims.add(pid)
            for child in children.get(pid, []):
                add_tree(child)

        add_tree(proc.pid)
        if proc.pid in table:
            pgid = table[proc.pid]["pgid"]
            victims.update(pid for pid, rec in table.items() if rec["pgid"] == pgid)
        if wrapped_by_time:
            victims.discard(proc.pid)  # leave GNU time alive to reap and write -v
        victims.discard(os.getpid())
        for pid in sorted(victims, reverse=True):
            try:
                os.kill(pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            proc.wait()

    def run_supervised(self, command: list[str], timeout_seconds: float,
                       stdout_path: Path, time_path: Path | None = None) -> dict:
        if timeout_seconds <= 0:
            raise TechnicalStop("row budget exhausted before worker launch", "ROW_TIMEOUT")
        actual = list(command)
        if time_path is not None:
            actual = ["/usr/bin/time", "-v", "-o", str(time_path), *actual]
        started = time.monotonic()
        self.log("process_start", command=actual, stdout=str(stdout_path))
        with stdout_path.open("xb") as output:
            proc = subprocess.Popen(
                actual, cwd=ROOT, stdout=output, stderr=subprocess.STDOUT,
                env=os.environ.copy(), start_new_session=True,
            )
            stop = None
            while True:
                try:
                    rss = self.poll_rss(proc.pid)
                except TechnicalStop:
                    if proc.poll() is not None:
                        break
                    raise
                if rss > self.rss_limit_mib:
                    stop = TechnicalStop(f"job-tree RSS {rss:.1f} MiB exceeds hard stop", "RSS_STOP")
                elif self.elapsed() > self.wall_seconds:
                    stop = TechnicalStop("12-hour wall cap exceeded", "WALL_TIMEOUT")
                elif time.monotonic() - started > timeout_seconds:
                    stop = TechnicalStop("20-minute row budget exceeded", "ROW_TIMEOUT")
                if stop is not None:
                    self._kill_worker_tree(proc, time_path is not None)
                    self.log("process_stop", reason=stop.code, peak_rss_mib=self.peak_rss_mib)
                    raise stop
                if proc.poll() is not None:
                    break
                time.sleep(self.poll_seconds)
            return_code = proc.wait()
        duration = time.monotonic() - started
        worker_peak_mib = None
        if time_path is not None:
            if not time_path.is_file():
                raise TechnicalStop("GNU time resource record missing", "SUPERVISOR_FAILURE")
            for line in time_path.read_text(encoding="utf-8").splitlines():
                if "Maximum resident set size (kbytes):" in line:
                    worker_peak_mib = float(line.rsplit(" ", 1)[1]) / 1024.0
                    break
            if worker_peak_mib is None:
                raise TechnicalStop("GNU time maximum RSS field missing", "SUPERVISOR_FAILURE")
            # Include the lightweight live parent in addition to the worker's
            # independently measured lifetime peak, not just the 1 s samples.
            tree_peak = worker_peak_mib + job_tree_rss_mib()
            self.peak_rss_mib = max(self.peak_rss_mib, tree_peak)
        self.log("process_exit", return_code=return_code, duration_seconds=duration,
                 worker_peak_rss_mib=worker_peak_mib, peak_rss_mib=self.peak_rss_mib)
        if return_code != 0:
            raise TechnicalStop(f"worker exit {return_code}; see {stdout_path}", "WORKER_FAILURE")
        if self.peak_rss_mib > self.rss_limit_mib:
            raise TechnicalStop("GNU time/job-tree peak RSS exceeds hard stop", "RSS_STOP")
        return {"duration_seconds": duration, "return_code": return_code,
                "worker_peak_rss_mib": worker_peak_mib,
                "job_tree_peak_rss_mib": self.peak_rss_mib}


def load_worker_manifest() -> dict:
    manifest = read_json(MANIFEST_PATH)
    if manifest["implementation_sha256"] != implementation_sha256():
        raise TechnicalStop("worker/implementation SHA mismatch", "INPUT_MISMATCH")
    if manifest["science_rule_sha256"] != SCIENCE_RULE_SHA256 or manifest["implementation_rule_sha256"] != IMPLEMENTATION_RULE_SHA256:
        raise TechnicalStop("worker rule identity mismatch", "PROTOCOL_MISMATCH")
    return manifest


def worker_generator(index: int) -> None:
    # This worker deliberately has no StarDist/TensorFlow import or model.
    import h5py
    import numpy as np
    import torch
    from src.models.eval_nuclear import _predict
    from src.models.eval_offline import _load_generator

    manifest = load_worker_manifest()
    expected = manifest["expected_rows"][str(index)]
    if index == 0:
        raise TechnicalStop("row 0 must reuse the original cache; generator forbidden", "CACHE_MISMATCH")
    output = GENERATED_DIR / f"row_{index:06d}.npz"
    require_absent((output,))
    torch.set_num_threads(1)
    torch.set_num_interop_threads(1)
    generator, is_unified, checkpoint_data, _ = _load_generator(str(CHECKPOINT), "he2dapi", 64)
    del checkpoint_data
    with h5py.File(H5, "r") as h5, h5py.File(PRIOR_H5, "r") as prior:
        he = h5["he"][index]
        dapi = h5["mihc"][index, ..., 2]
        prior_array = prior["he_nuclei"][index]
        generated = _predict(he, dapi, "he2dapi", generator, is_unified, source_extra=[prior_array])
    if generated.shape != (1024, 1024) or generated.dtype != np.uint8:
        raise TechnicalStop(f"generated shape/dtype mismatch at row {index}", "MALFORMED_ARRAY")
    if sha256_array(generated) != expected["prediction_sha256"]:
        raise TechnicalStop(f"generated-image control hash mismatch at row {index}", "CONTROL_PARITY")
    metadata = science_metadata(index, expected, manifest["implementation_sha256"])
    metadata["cache_schema"] = "S3-037-D-A-R-generated-v1"
    atomic_npz(output, {"metadata_json": np.array(json.dumps(metadata, sort_keys=True)), "generated": generated})


def validate_generated_cache(index: int, expected: dict, implementation_sha: str) -> tuple[dict, object]:
    path = GENERATED_DIR / f"row_{index:06d}.npz"
    metadata, arrays = load_npz(path, ("generated",))
    generated = arrays["generated"]
    required = science_metadata(index, expected, implementation_sha)
    required["cache_schema"] = "S3-037-D-A-R-generated-v1"
    if metadata != required:
        raise TechnicalStop(f"generated-cache identity mismatch at row {index}", "CACHE_MISMATCH")
    if generated.shape != (1024, 1024) or generated.dtype.name != "uint8" or sha256_array(generated) != expected["prediction_sha256"]:
        raise TechnicalStop(f"generated-cache content mismatch at row {index}", "CACHE_MISMATCH")
    return metadata, generated


def worker_detector(index: int) -> None:
    # This worker deliberately has no generator/checkpoint/torch import or model.
    import numpy as np
    import tensorflow as tf
    from csbdeep.utils import normalize
    from stardist.geometry.geom2d import dist_to_coord, polygons_to_label
    from stardist.models import StarDist2D
    from stardist.nms import non_maximum_suppression_sparse

    manifest = load_worker_manifest()
    expected = manifest["expected_rows"][str(index)]
    implementation_sha = manifest["implementation_sha256"]
    output = CACHE_DIR / f"row_{index:06d}.npz"
    require_absent((output,))
    tf.config.threading.set_intra_op_parallelism_threads(1)
    tf.config.threading.set_inter_op_parallelism_threads(1)
    tf.config.set_visible_devices([], "GPU")
    model = StarDist2D(None, name=STARDIST_DIR.name, basedir=str(STARDIST_DIR.parent))
    if float(model.thresholds.prob) != manifest["gt_defaults"]["prob"] or float(model.thresholds.nms) != 0.3:
        raise TechnicalStop("loaded StarDist thresholds differ from frozen GT defaults", "PROTOCOL_MISMATCH")

    reused = index == 0
    if reused:
        original_metadata, arrays = validate_original_and_load(expected)
        generated = arrays["generated"]
        gt_labels = arrays["gt_labels"]
        points, prob, dist = arrays["raw_points"], arrays["raw_prob"], arrays["raw_dist"]
        raw_sha = original_metadata["raw_arrays_sha256"]
        gt_sha = original_metadata["gt_labels_sha256"]
        source_sha = ORIGINAL_ROW0_SHA256
    else:
        _, generated = validate_generated_cache(index, expected, implementation_sha)
        import h5py
        with h5py.File(H5, "r") as h5:
            dapi = h5["mihc"][index, ..., 2]
        if float(np.std(dapi.astype(np.float32))) < 1.0:
            raise TechnicalStop(f"unexpected degenerate real DAPI at row {index}", "MALFORMED_ARRAY")
        gt_labels, _ = model.predict_instances(
            normalize(dapi.astype(np.float32), 1, 99.8), n_tiles=(1, 1), show_tile_progress=False
        )
        gt_labels = gt_labels.astype(np.int32)
        prob, dist, points = model.predict_sparse(
            normalize(generated.astype(np.float32), 1, 99.8), prob_thresh=0.5,
            n_tiles=(1, 1), show_tile_progress=False,
        )
        raw_sha = sha256_arrays((points, prob, dist))
        gt_sha = sha256_array(gt_labels)
        source_sha = ""

    if generated.shape != (1024, 1024) or gt_labels.shape != generated.shape:
        raise TechnicalStop(f"image/label shape mismatch at row {index}", "MALFORMED_ARRAY")
    if int(gt_labels.max()) != expected["gt_count"]:
        raise TechnicalStop(f"GT control count mismatch at row {index}", "CONTROL_PARITY")
    if points.shape != (len(prob), 2) or dist.shape != (len(prob), 32):
        raise TechnicalStop(f"raw-candidate shape mismatch at row {index}", "MALFORMED_ARRAY")
    nms_points, nms_prob, nms_dist, _ = non_maximum_suppression_sparse(
        dist, prob, points, nms_thresh=0.3, verbose=False
    )
    default_labels = polygons_to_label(nms_dist, nms_points, shape=generated.shape, prob=nms_prob).astype(np.int32)
    nms_coord = dist_to_coord(nms_dist, nms_points)
    direct_labels, direct = model.predict_instances(
        normalize(generated.astype(np.float32), 1, 99.8), prob_thresh=0.5, nms_thresh=0.3,
        n_tiles=(1, 1), show_tile_progress=False,
    )
    parity = (
        np.array_equal(default_labels, direct_labels)
        and np.array_equal(nms_points, direct["points"])
        and np.array_equal(nms_prob, direct["prob"])
        and np.array_equal(nms_coord, direct["coord"])
    )
    if not parity:
        raise TechnicalStop(f"raw/default canonical parity failed at row {index}", "CONTROL_PARITY")

    metadata = science_metadata(index, expected, implementation_sha)
    metadata.update({
        "raw_arrays_sha256": raw_sha,
        "gt_labels_sha256": gt_sha,
        "default_labels_sha256": sha256_array(default_labels),
        "nms_arrays_sha256": sha256_arrays((nms_points, nms_prob, nms_dist, nms_coord)),
        "control_raw_direct_parity": True,
        "cache_origin": "original_row_000000" if reused else "regenerated_same_invocation",
        "source_cache_sha256": source_sha,
    })
    atomic_npz(output, {
        "metadata_json": np.array(json.dumps(metadata, sort_keys=True)),
        "generated": generated, "gt_labels": gt_labels,
        "raw_points": points, "raw_prob": prob, "raw_dist": dist,
        "default_labels": default_labels.astype(np.int32),
        "nms_points": nms_points, "nms_prob": nms_prob,
        "nms_dist": nms_dist, "nms_coord": nms_coord,
    })


def validate_original_and_load(expected: dict) -> tuple[dict, dict]:
    validate_original_row0(True, expected)
    return load_npz(ORIGINAL_ROW0, ("generated", "gt_labels", "raw_points", "raw_prob", "raw_dist"))


def load_validated_row_cache(index: int, expected: dict, implementation_sha: str) -> tuple[dict, dict, str]:
    import numpy as np
    path = CACHE_DIR / f"row_{index:06d}.npz"
    names = (
        "generated", "gt_labels", "raw_points", "raw_prob", "raw_dist", "default_labels",
        "nms_points", "nms_prob", "nms_dist", "nms_coord",
    )
    metadata, arrays = load_npz(path, names)
    required = science_metadata(index, expected, implementation_sha)
    for key, value in required.items():
        if metadata.get(key) != value:
            raise TechnicalStop(f"row-cache identity mismatch {key} at row {index}", "CACHE_MISMATCH")
    expected_origin = "original_row_000000" if index == 0 else "regenerated_same_invocation"
    if metadata.get("cache_origin") != expected_origin or metadata.get("control_raw_direct_parity") is not True:
        raise TechnicalStop(f"row-cache origin/parity mismatch at row {index}", "CACHE_MISMATCH")
    if metadata.get("source_cache_sha256") != (ORIGINAL_ROW0_SHA256 if index == 0 else ""):
        raise TechnicalStop(f"row-cache source identity mismatch at row {index}", "CACHE_MISMATCH")
    generated, gt_labels = arrays["generated"], arrays["gt_labels"]
    points, prob, dist = arrays["raw_points"], arrays["raw_prob"], arrays["raw_dist"]
    default_labels = arrays["default_labels"]
    nms_arrays = tuple(arrays[name] for name in ("nms_points", "nms_prob", "nms_dist", "nms_coord"))
    if generated.shape != (1024, 1024) or generated.dtype.name != "uint8":
        raise TechnicalStop(f"cached generated array malformed at row {index}", "MALFORMED_ARRAY")
    if gt_labels.shape != generated.shape or default_labels.shape != generated.shape:
        raise TechnicalStop(f"cached label shape malformed at row {index}", "MALFORMED_ARRAY")
    if not np.issubdtype(gt_labels.dtype, np.integer) or not np.issubdtype(default_labels.dtype, np.integer):
        raise TechnicalStop(f"cached label dtype malformed at row {index}", "MALFORMED_ARRAY")
    if int(gt_labels.max()) != expected["gt_count"] or points.shape != (len(prob), 2) or dist.shape != (len(prob), 32):
        raise TechnicalStop(f"cached count/raw shape malformed at row {index}", "MALFORMED_ARRAY")
    nms_points, nms_prob, nms_dist, nms_coord = nms_arrays
    retained = len(nms_points)
    if (
        nms_points.shape != (retained, 2) or nms_prob.shape != (retained,)
        or nms_dist.shape != (retained, 32) or nms_coord.shape != (retained, 2, 32)
        or int(default_labels.max()) != retained
    ):
        raise TechnicalStop(f"cached NMS array shape/count malformed at row {index}", "MALFORMED_ARRAY")
    if any(not np.isfinite(array).all() for array in (prob, dist, nms_prob, nms_dist, nms_coord)):
        raise TechnicalStop(f"cached non-finite candidate array at row {index}", "MALFORMED_ARRAY")
    content_checks = (
        (sha256_array(generated), expected["prediction_sha256"]),
        (sha256_array(gt_labels), metadata.get("gt_labels_sha256")),
        (sha256_arrays((points, prob, dist)), metadata.get("raw_arrays_sha256")),
        (sha256_array(default_labels), metadata.get("default_labels_sha256")),
        (sha256_arrays(nms_arrays), metadata.get("nms_arrays_sha256")),
    )
    if any(actual != wanted for actual, wanted in content_checks):
        raise TechnicalStop(f"cached array content hash mismatch at row {index}", "CACHE_MISMATCH")
    return metadata, arrays, sha256_file(path)


def object_iou(gt, pred):
    import numpy as np
    gt_count, pred_count = int(gt.max()), int(pred.max())
    if not gt_count or not pred_count:
        return np.zeros((gt_count, pred_count), dtype=np.float64)
    stride = pred_count + 1
    gt_area = np.bincount(gt.ravel(), minlength=gt_count + 1)
    pred_area = np.bincount(pred.ravel(), minlength=pred_count + 1)
    pairs = gt.ravel().astype(np.int64) * stride + pred.ravel().astype(np.int64)
    overlap = np.bincount(pairs, minlength=(gt_count + 1) * stride).reshape(gt_count + 1, stride)[1:, 1:]
    union = gt_area[1:, None] + pred_area[None, 1:] - overlap
    return np.divide(overlap, union, out=np.zeros_like(overlap, dtype=np.float64), where=union > 0)


def accepted_assignment(iou):
    import numpy as np
    from scipy.optimize import linear_sum_assignment
    if iou.shape[0] == 0 or iou.shape[1] == 0:
        empty = np.zeros(0, dtype=np.int64)
        return empty, empty, empty
    gt_idx, pred_idx = linear_sum_assignment(-iou)
    keep = iou[gt_idx, pred_idx] >= IOU_THRESHOLD
    return gt_idx[keep], pred_idx[keep], iou[gt_idx[keep], pred_idx[keep]]


def raw_candidate_iou(gt, points, dist):
    import numpy as np
    from skimage.draw import polygon
    from stardist.geometry.geom2d import dist_to_coord
    gt_count = int(gt.max())
    gt_area = np.bincount(gt.ravel(), minlength=gt_count + 1)[1:]
    coord = dist_to_coord(dist, points)
    iou = np.zeros((gt_count, len(points)), dtype=np.float32)
    areas = np.zeros(len(points), dtype=np.int64)
    matches = [[] for _ in range(gt_count)]
    for candidate, (cy, cx) in enumerate(coord):
        rr, cc = polygon(cy, cx, shape=gt.shape)
        areas[candidate] = len(rr)
        if not len(rr):
            continue
        overlap = np.bincount(gt[rr, cc], minlength=gt_count + 1)[1:]
        union = gt_area + areas[candidate] - overlap
        values = np.divide(overlap, union, out=np.zeros(gt_count, dtype=np.float64), where=union > 0)
        iou[:, candidate] = values
        for gt_idx in np.flatnonzero(values >= IOU_THRESHOLD):
            matches[int(gt_idx)].append(candidate)
    return iou, areas, matches


def areas(labels) -> object:
    import numpy as np
    count = int(labels.max())
    return np.bincount(labels.ravel(), minlength=count + 1)[1:].astype(np.int64)


def worker_decode(index: int) -> None:
    # This worker loads no generator, checkpoint, TensorFlow, or StarDist model.
    import numpy as np
    from stardist.geometry.geom2d import polygons_to_label
    from src.models.eval_nuclear import _match_centroids, _match_objects

    manifest = load_worker_manifest()
    expected = manifest["expected_rows"][str(index)]
    metadata, arrays, cache_sha = load_validated_row_cache(index, expected, manifest["implementation_sha256"])
    generated, gt_labels = arrays["generated"], arrays["gt_labels"]
    points, prob, dist = arrays["raw_points"], arrays["raw_prob"], arrays["raw_dist"]
    default_labels = arrays["default_labels"]
    nms_points = arrays["nms_points"]
    iou, candidate_areas, candidate_matches = raw_candidate_iou(gt_labels, points, dist)
    raw_gt, raw_pred, _ = accepted_assignment(iou)
    selected = np.asarray(raw_pred, dtype=np.int64)
    oracle_labels = polygons_to_label(dist[selected], points[selected], shape=generated.shape, prob=prob[selected])
    default_match = _match_objects(gt_labels, default_labels)
    oracle_match = _match_objects(gt_labels, oracle_labels)
    default_location = _match_centroids(gt_labels, default_labels, 10.0)
    oracle_location = _match_centroids(gt_labels, oracle_labels, 10.0)
    default_gt, default_pred, default_match_iou = accepted_assignment(object_iou(gt_labels, default_labels))
    oracle_gt, oracle_pred, oracle_match_iou = accepted_assignment(object_iou(gt_labels, oracle_labels))
    default_map = {int(g): (int(p), float(v)) for g, p, v in zip(default_gt, default_pred, default_match_iou)}
    oracle_map = {int(g): (int(p), float(v)) for g, p, v in zip(oracle_gt, oracle_pred, oracle_match_iou)}
    raw_map = {int(g): int(p) for g, p in zip(raw_gt, raw_pred)}
    gt_areas, default_areas, oracle_areas = areas(gt_labels), areas(default_labels), areas(oracle_labels)
    default_fn = set(range(int(gt_labels.max()))) - set(default_map)
    recovered = sum(bool(candidate_matches[g]) for g in default_fn)
    row = {
        "index": index, "source_file": expected["source_file"], "group_id": expected["group_id"],
        "cache_reused": index == 0, "cache_sha256": cache_sha,
        "cache_origin": metadata["cache_origin"],
        "generated_sha256": expected["prediction_sha256"],
        "raw_arrays_sha256": metadata["raw_arrays_sha256"],
        "gt_labels_sha256": metadata["gt_labels_sha256"],
        "raw_candidate_count": len(points), "default_nms_retained_count": len(nms_points),
        "oracle_selected_candidate_count": len(selected), "gt_count": int(gt_labels.max()),
        "default_fn_with_pre_nms_match": recovered,
        "default_fn_without_pre_nms_match": len(default_fn) - recovered,
        "pred_p99": float(np.percentile(generated.astype(np.float32), 99)),
        "pred_max": float(generated.max()), "blank_output": bool(float(generated.max()) < 2.0),
        "control_raw_direct_parity": True,
        "gt_instance_areas": gt_areas.tolist(), "default_instance_areas": default_areas.tolist(),
        "oracle_instance_areas": oracle_areas.tolist(),
    }
    for key in ("pred_p99", "pred_max", "blank_output"):
        if row[key] != expected[key]:
            raise TechnicalStop(f"generated-image {key} control mismatch at row {index}", "CONTROL_PARITY")
    for arm, matched, location in (("default", default_match, default_location), ("oracle", oracle_match, oracle_location)):
        for key in ("pred_count", "tp", "fp", "fn", "F1", "split_rate", "merge_rate"):
            row[f"{arm}_{key}"] = matched[key]
        row[f"{arm}_location_F1"] = location["location_F1"]
    records = []
    for gt_idx in range(int(gt_labels.max())):
        matches = [
            {
                "raw_candidate": candidate + 1, "probability": float(prob[candidate]),
                "iou": float(iou[gt_idx, candidate]), "candidate_area_px": int(candidate_areas[candidate]),
                "oracle_selected": raw_map.get(gt_idx) == candidate,
            }
            for candidate in candidate_matches[gt_idx]
        ]
        default_pair, oracle_pair = default_map.get(gt_idx), oracle_map.get(gt_idx)
        records.append({
            "index": index, "group_id": row["group_id"], "gt_label": gt_idx + 1,
            "gt_area_px": int(gt_areas[gt_idx]), "default_fn": gt_idx in default_fn,
            "default_match": None if default_pair is None else {
                "pred_label": default_pair[0] + 1, "iou": default_pair[1],
                "pred_area_px": int(default_areas[default_pair[0]]),
            },
            "default_fn_with_pre_nms_candidate": gt_idx in default_fn and bool(matches),
            "pre_nms_candidate_count_iou_ge_0_5": len(matches), "pre_nms_matches": matches,
            "oracle_selected_raw_candidate": None if gt_idx not in raw_map else raw_map[gt_idx] + 1,
            "oracle_match": None if oracle_pair is None else {
                "pred_label": oracle_pair[0] + 1, "iou": oracle_pair[1],
                "pred_area_px": int(oracle_areas[oracle_pair[0]]),
            },
        })
    output = ROW_RESULTS_DIR / f"row_{index:06d}.json"
    require_absent((output,))
    atomic_json(output, {
        "implementation_sha256": manifest["implementation_sha256"],
        "per_image": row, "gt_objects": records,
    })


class StreamStats:
    """Sufficient statistics only; per-image rows are never accumulated."""

    def __init__(self):
        self.n = 0
        self.p99_sum = 0.0
        self.blank_sum = 0.0
        self.arms = {arm: {
            "gt": 0.0, "pred": 0.0, "gt2": 0.0, "pred2": 0.0, "cross": 0.0,
            "tp": 0, "fp": 0, "fn": 0, "f1": 0.0, "location": 0.0,
            "count_error": 0.0, "split": 0.0, "merge": 0.0, "recovered": 0,
        } for arm in ("default", "oracle")}

    def update(self, row: dict) -> None:
        self.n += 1
        self.p99_sum += row["pred_p99"]
        self.blank_sum += float(row["blank_output"])
        gt = row["gt_count"]
        for arm, values in self.arms.items():
            pred = row[f"{arm}_pred_count"]
            values["gt"] += gt
            values["pred"] += pred
            values["gt2"] += gt * gt
            values["pred2"] += pred * pred
            values["cross"] += gt * pred
            for key in ("tp", "fp", "fn"):
                values[key] += row[f"{arm}_{key}"]
            values["f1"] += row[f"{arm}_F1"]
            values["location"] += row[f"{arm}_location_F1"]
            values["count_error"] += abs(pred - gt) / gt
            values["split"] += row[f"{arm}_split_rate"]
            values["merge"] += row[f"{arm}_merge_rate"]
            if arm == "default":
                values["recovered"] += row["default_fn_with_pre_nms_match"]

    def merge(self, other: "StreamStats") -> None:
        self.n += other.n
        self.p99_sum += other.p99_sum
        self.blank_sum += other.blank_sum
        for arm, values in self.arms.items():
            for key, value in other.arms[arm].items():
                values[key] += value

    def summary(self, arm: str) -> dict:
        import numpy as np
        values = self.arms[arm]
        tp, fp, fn = values["tp"], values["fp"], values["fn"]
        precision = tp / (tp + fp) if tp + fp else None
        recall = tp / (tp + fn) if tp + fn else None
        micro_f1 = 2 * precision * recall / (precision + recall) if precision and recall else None
        gt_var = max(0.0, values["gt2"] - values["gt"] * values["gt"] / self.n)
        pred_var = max(0.0, values["pred2"] - values["pred"] * values["pred"] / self.n)
        density = None
        if gt_var > 0 and pred_var > 0:
            density = (values["cross"] - values["gt"] * values["pred"] / self.n) / math.sqrt(gt_var * pred_var)
            density = float(np.clip(density, -1.0, 1.0))
        out = {
            "total_gt_objects": int(values["gt"]), "total_pred_objects": int(values["pred"]),
            "tp": tp, "fp": fp, "fn": fn,
            "micro_precision": precision, "micro_recall": recall, "micro_F1": micro_f1,
            "mean_F1": values["f1"] / self.n, "mean_location_F1": values["location"] / self.n,
            "mean_count_error": values["count_error"] / self.n, "count_density_pearson": density,
            "mean_split_rate": values["split"] / self.n, "mean_merge_rate": values["merge"] / self.n,
            "mean_pred_p99": self.p99_sum / self.n, "blank_output_rate": self.blank_sum / self.n,
        }
        if arm == "default":
            out["default_fn_with_pre_nms_candidate"] = values["recovered"]
            out["default_fn_with_pre_nms_candidate_fraction"] = values["recovered"] / fn if fn else None
        return out


def iter_per_image(path: Path):
    with path.open(encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, 1):
            if not line.strip():
                raise TechnicalStop(f"blank per-image JSONL line {line_number}", "MALFORMED_RESULT")
            row = json.loads(line)
            if row["index"] != INDICES[line_number - 1]:
                raise TechnicalStop(f"per-image row order mismatch at line {line_number}", "MALFORMED_RESULT")
            yield row


def collect_stats(path: Path) -> tuple[StreamStats, dict[str, StreamStats], int]:
    total, groups, count = StreamStats(), {}, 0
    for row in iter_per_image(path):
        total.update(row)
        groups.setdefault(row["group_id"], StreamStats()).update(row)
        count += 1
    return total, groups, count


def grouped_bootstrap(groups: dict[str, StreamStats], resamples: int = BOOTSTRAP,
                      seed: int = BOOTSTRAP_SEED) -> dict:
    import numpy as np
    names = (
        "micro_F1", "mean_location_F1", "mean_count_error", "count_density_pearson",
        "mean_split_rate", "mean_merge_rate", "mean_pred_p99", "blank_output_rate",
        "default_fn_with_pre_nms_candidate_fraction",
    )
    group_stats = [groups[name] for name in sorted(groups)]
    samples = {(arm, name): [] for arm in ("default", "oracle") for name in names}
    rng = np.random.default_rng(seed)
    for _ in range(resamples):
        chosen = rng.integers(0, len(group_stats), len(group_stats))
        selected = StreamStats()
        for group_index in chosen:
            selected.merge(group_stats[int(group_index)])
        for arm in ("default", "oracle"):
            summary = selected.summary(arm)
            for name in names:
                value = summary.get(name)
                if value is not None and math.isfinite(value):
                    samples[(arm, name)].append(value)
    return {
        "method": "source-group cluster bootstrap percentile 95% CI",
        "resamples": resamples, "seed": seed,
        "intervals": {
            f"{arm}.{name}": [float(np.percentile(values, 2.5)), float(np.percentile(values, 97.5))]
            for (arm, name), values in samples.items() if values
        },
    }


def output_artifacts(include_staging: bool = True) -> list[Path]:
    paths = [SCRIPT, LAUNCHER, MANIFEST_PATH, EVENT_LOG_PATH, PER_IMAGE_PATH, GT_OBJECTS_PATH]
    if include_staging:
        paths.extend([
            PER_IMAGE_PATH.with_name(PER_IMAGE_PATH.name + ".tmp"),
            GT_OBJECTS_PATH.with_name(GT_OBJECTS_PATH.name + ".tmp"),
        ])
    for directory, pattern in (
        (CACHE_DIR, "row_*.npz"), (GENERATED_DIR, "row_*.npz"),
        (ROW_RESULTS_DIR, "row_*.json"), (PROCESSES_DIR, "*"),
    ):
        if directory.is_dir():
            paths.extend(sorted(path for path in directory.glob(pattern) if path.is_file()))
    return [path for path in paths if path.is_file()]


def write_sums() -> None:
    paths = [RESULT_PATH, *output_artifacts()]
    lines = [f"{sha256_file(path)}  {path.relative_to(ROOT)}" for path in paths]
    temp = SUMS_PATH.with_name(SUMS_PATH.name + ".tmp")
    temp.write_text("\n".join(lines) + "\n", encoding="utf-8")
    os.replace(temp, SUMS_PATH)


def cache_inventory() -> list[dict]:
    records = []
    if CACHE_DIR.is_dir():
        for path in sorted(CACHE_DIR.glob("row_*.npz")):
            records.append({"path": str(path.relative_to(ROOT)), "sha256": sha256_file(path)})
    return records


def process_inventory() -> list[dict]:
    records = []
    if PROCESSES_DIR.is_dir():
        for path in sorted(PROCESSES_DIR.glob("*")):
            if path.is_file():
                records.append({"path": str(path.relative_to(ROOT)), "sha256": sha256_file(path)})
    return records


def technical_stop(supervisor: Supervisor, exc: BaseException) -> int:
    if RESULT_PATH.exists():
        print(f"[STOP] {exc}; existing result preserved: {RESULT_PATH}", file=sys.stderr)
        return 2
    supervisor.log("technical_stop", code=getattr(exc, "code", "UNEXPECTED_EXCEPTION"), message=str(exc))
    completed = 0
    staging = PER_IMAGE_PATH.with_name(PER_IMAGE_PATH.name + ".tmp")
    if staging.is_file():
        try:
            with staging.open(encoding="utf-8") as handle:
                completed = sum(1 for line in handle if line.strip())
        except OSError:
            completed = -1
    manifest = read_json(MANIFEST_PATH) if MANIFEST_PATH.is_file() else None
    result = {
        "task": "S3-037 / D-A-R", "status": "INCONCLUSIVE", "technical_stop": True,
        "stop_code": getattr(exc, "code", "UNEXPECTED_EXCEPTION"), "stop_reason": str(exc),
        "diagnostic_only": True, "gate_result": None,
        "interpretation": "Technical/resource/parity stop; not SUPPORT, not SCREEN_FAIL, and not model evidence.",
        "science_rule_sha256": SCIENCE_RULE_SHA256,
        "implementation_rule": IMPLEMENTATION_RULE,
        "implementation_rule_sha256": IMPLEMENTATION_RULE_SHA256,
        "implementation_sha256": implementation_sha256(),
        "completed_rows": completed, "required_rows": 63,
        "input_sha256": None if manifest is None else manifest["hashes"],
        "resource": {
            "cpu_only": True, "gpu_t4h": 0, "rss_target_mib": RSS_TARGET_MIB,
            "rss_hard_stop_mib": RSS_HARD_MIB, "job_tree_peak_rss_mib": supervisor.peak_rss_mib,
            "runtime_seconds": supervisor.elapsed(), "row_timeout_seconds": ROW_TIMEOUT_SECONDS,
            "wall_timeout_seconds": WALL_TIMEOUT_SECONDS,
        },
        "artifacts": {
            "cache": cache_inventory(), "process_logs": process_inventory(),
            "staging_per_image": None if not staging.is_file() else {
                "path": str(staging.relative_to(ROOT)), "sha256": sha256_file(staging), "audit_only": True,
            },
        },
        "evaluated": utc_now(), "test945": "not_read", "resume": "forbidden; preserve this stopped run",
    }
    atomic_json(RESULT_PATH, result)
    write_sums()
    print(json.dumps({"status": "INCONCLUSIVE", "stop_code": result["stop_code"],
                      "result": str(RESULT_PATH), "sha256": sha256_file(RESULT_PATH)}, indent=2))
    return 2


def execute() -> int:
    run_paths = (
        RESULT_PATH, PER_IMAGE_PATH, GT_OBJECTS_PATH, SUMS_PATH, MANIFEST_PATH, EVENT_LOG_PATH,
        CACHE_DIR, GENERATED_DIR, ROW_RESULTS_DIR, PROCESSES_DIR,
    )
    require_absent(run_paths)
    supervisor = Supervisor(event_path=EVENT_LOG_PATH)
    try:
        check_host()
        for directory in (CACHE_DIR, GENERATED_DIR, ROW_RESULTS_DIR, PROCESSES_DIR):
            directory.mkdir(parents=True, exist_ok=False)
        EVENT_LOG_PATH.touch(exist_ok=False)
        supervisor.log("execution_start", implementation_sha256=implementation_sha256())
        verified = verify_inputs(deep_cache=True)
        atomic_json(MANIFEST_PATH, verified)
        supervisor.check_limits()
        per_temp = PER_IMAGE_PATH.with_name(PER_IMAGE_PATH.name + ".tmp")
        gt_temp = GT_OBJECTS_PATH.with_name(GT_OBJECTS_PATH.name + ".tmp")
        with per_temp.open("x", encoding="utf-8") as per_sink, gt_temp.open("x", encoding="utf-8") as gt_sink:
            for position, index in enumerate(INDICES, 1):
                check_host()
                supervisor.check_limits()
                row_started = time.monotonic()
                if index != 0:
                    supervisor.run_supervised(
                        [sys.executable, str(SCRIPT), "--worker", "generator", "--row", str(index)],
                        ROW_TIMEOUT_SECONDS, PROCESSES_DIR / f"row_{index:06d}_generator.log",
                        PROCESSES_DIR / f"row_{index:06d}_generator.time",
                    )
                remaining = ROW_TIMEOUT_SECONDS - (time.monotonic() - row_started)
                supervisor.run_supervised(
                    [sys.executable, str(SCRIPT), "--worker", "detector", "--row", str(index)],
                    remaining, PROCESSES_DIR / f"row_{index:06d}_detector.log",
                    PROCESSES_DIR / f"row_{index:06d}_detector.time",
                )
                remaining = ROW_TIMEOUT_SECONDS - (time.monotonic() - row_started)
                supervisor.run_supervised(
                    [sys.executable, str(SCRIPT), "--worker", "decode", "--row", str(index)],
                    remaining, PROCESSES_DIR / f"row_{index:06d}_decode.log",
                    PROCESSES_DIR / f"row_{index:06d}_decode.time",
                )
                bundle_path = ROW_RESULTS_DIR / f"row_{index:06d}.json"
                bundle = read_json(bundle_path)
                if bundle["implementation_sha256"] != implementation_sha256() or bundle["per_image"]["index"] != index:
                    raise TechnicalStop(f"row-result identity mismatch at row {index}", "MALFORMED_RESULT")
                per_sink.write(json.dumps(bundle["per_image"], allow_nan=False) + "\n")
                per_sink.flush()
                for record in bundle["gt_objects"]:
                    if record["index"] != index:
                        raise TechnicalStop(f"GT-object row mismatch at row {index}", "MALFORMED_RESULT")
                    gt_sink.write(json.dumps(record, allow_nan=False) + "\n")
                gt_sink.flush()
                row_seconds = time.monotonic() - row_started
                if row_seconds > ROW_TIMEOUT_SECONDS:
                    raise TechnicalStop(f"row {index} exceeded 20 minutes", "ROW_TIMEOUT")
                supervisor.log("row_complete", index=index, position=position, row_seconds=row_seconds,
                               cache_reused=index == 0)
                print(f"[D-A-R] {position}/63 row={index} seconds={row_seconds:.1f} reused={index == 0}", flush=True)
                supervisor.check_limits()

        total, groups, count = collect_stats(per_temp)
        if count != 63 or total.n != 63:
            raise TechnicalStop(f"incomplete diagnostic: {count}/63", "INCOMPLETE_RESULT")
        default_summary, oracle_summary = total.summary("default"), total.summary("oracle")
        control_keys = {
            "micro_f1": "micro_F1", "micro_precision": "micro_precision", "micro_recall": "micro_recall",
            "mean_count_error": "mean_count_error", "density_r": "count_density_pearson",
            "mean_split_rate": "mean_split_rate", "mean_merge_rate": "mean_merge_rate",
        }
        control_checks = {}
        for old_key, new_key in control_keys.items():
            expected_value = verified["expected_control"][old_key]
            actual_value = default_summary[new_key]
            control_checks[old_key] = {
                "expected": expected_value, "actual": actual_value, "delta": actual_value - expected_value,
                "pass": math.isclose(actual_value, expected_value, rel_tol=1e-12, abs_tol=1e-12),
            }
        control_pass = all(item["pass"] for item in control_checks.values())
        f1_pass = oracle_summary["micro_F1"] is not None and oracle_summary["micro_F1"] >= SUPPORT_F1
        recovery = default_summary["default_fn_with_pre_nms_candidate_fraction"]
        recovery_pass = recovery is not None and recovery >= 0.5
        decision = "INCONCLUSIVE" if not control_pass else (
            "SUPPORT_DECODER_RECOVERABLE_LOSS" if f1_pass and recovery_pass else "SCREEN_FAIL"
        )
        os.replace(per_temp, PER_IMAGE_PATH)
        os.replace(gt_temp, GT_OBJECTS_PATH)
        # Re-hash all pinned inputs and stopped artifacts before the immutable result.
        for path, expected in {**EXPECTED_HASHES, **STOPPED_ARTIFACT_HASHES}.items():
            if sha256_file(path) != expected:
                raise TechnicalStop(f"input/stopped artifact changed during run: {path}", "INPUT_MISMATCH")
        supervisor.check_limits()
        by_source = [
            {"group_id": group, "n": groups[group].n,
             "default": groups[group].summary("default"), "oracle": groups[group].summary("oracle")}
            for group in sorted(groups)
        ]
        bootstrap_result = grouped_bootstrap(groups)
        supervisor.check_limits()
        result = {
            "task": "S3-037 / D-A-R", "status": decision,
            "technical_stop": not control_pass, "diagnostic_only": True, "gate_result": None,
            "interpretation": "GT-assisted upper bound only; never a gate result, selected checkpoint, or deployable decoder.",
            "science_rule": SCIENCE_RULE, "science_rule_sha256": SCIENCE_RULE_SHA256,
            "implementation_rule": IMPLEMENTATION_RULE, "implementation_rule_sha256": IMPLEMENTATION_RULE_SHA256,
            "implementation_sha256": implementation_sha256(),
            "protocol": {
                "split": "registered val1024", "indices": list(INDICES), "n": 63,
                "detector": "StarDist 2D_versatile_fluo", "gt_prob_thresh": verified["gt_defaults"]["prob"],
                "generated_prob_thresh": 0.5, "nms_thresh": 0.3,
                "matching": "one-to-one Hungarian assignment, IoU >= 0.5",
                "oracle_selection": "Hungarian GT/raw-candidate IoU assignment; retain accepted raw candidates; standard StarDist polygon rendering; final Hungarian rescoring",
                "control": "default sparse StarDist NMS on identical raw arrays, with per-row direct predict_instances parity",
                "bootstrap": {"groups": "source", "resamples": BOOTSTRAP, "seed": BOOTSTRAP_SEED},
                "processes": "generator -> detector -> decode; sequential process groups; no model co-residency",
            },
            "input_sha256": verified["hashes"], "control_parity": {"pass": control_pass, "checks": control_checks},
            "default": default_summary, "oracle": oracle_summary, "by_source": by_source,
            "grouped_bootstrap": bootstrap_result,
            "support_rule": {
                "oracle_micro_F1_threshold": SUPPORT_F1, "oracle_micro_F1_pass": f1_pass,
                "default_FN_pre_nms_match_fraction_threshold": 0.5,
                "default_FN_pre_nms_match_fraction_pass": recovery_pass, "both_required": True,
                "aggregate_control_parity_required": True,
            },
            "artifacts": {
                "manifest": {"path": str(MANIFEST_PATH.relative_to(ROOT)), "sha256": sha256_file(MANIFEST_PATH)},
                "per_image": {"path": str(PER_IMAGE_PATH.relative_to(ROOT)), "sha256": sha256_file(PER_IMAGE_PATH)},
                "gt_objects": {"path": str(GT_OBJECTS_PATH.relative_to(ROOT)), "sha256": sha256_file(GT_OBJECTS_PATH)},
                "execution_log": {"path": str(EVENT_LOG_PATH.relative_to(ROOT)), "sha256": sha256_file(EVENT_LOG_PATH)},
                "cache": cache_inventory(), "process_logs": process_inventory(),
            },
            "resource": {
                "cpu_only": True, "gpu_t4h": 0, "rss_target_mib": RSS_TARGET_MIB,
                "rss_hard_stop_mib": RSS_HARD_MIB, "job_tree_peak_rss_mib": supervisor.peak_rss_mib,
                "runtime_seconds": supervisor.elapsed(), "row_timeout_seconds": ROW_TIMEOUT_SECONDS,
                "wall_timeout_seconds": WALL_TIMEOUT_SECONDS, "poll_seconds": POLL_SECONDS,
            },
            "evaluated": utc_now(), "test945": "not_read", "resume": "not applicable; first fixed result complete",
        }
        atomic_json(RESULT_PATH, result)
        write_sums()
        print(json.dumps({"status": decision, "result": str(RESULT_PATH),
                          "sha256": sha256_file(RESULT_PATH)}, indent=2))
        return 0 if control_pass else 2
    except BaseException as exc:
        if isinstance(exc, (KeyboardInterrupt, SystemExit)):
            exc = TechnicalStop(f"interrupted: {type(exc).__name__}", "INTERRUPTED")
        if not isinstance(exc, TechnicalStop):
            exc = TechnicalStop(f"{type(exc).__name__}: {exc}", "UNEXPECTED_EXCEPTION")
        return technical_stop(supervisor, exc)


def self_test() -> None:
    """Static/unit/synthetic checks only: no registered patch or model load."""
    import numpy as np
    checks = 0
    assert hashlib.sha256(SCIENCE_RULE.encode()).hexdigest() == SCIENCE_RULE_SHA256
    assert hashlib.sha256(IMPLEMENTATION_RULE.encode()).hexdigest() == IMPLEMENTATION_RULE_SHA256
    checks += 1
    spec = importlib.util.spec_from_file_location("frozen_da", ORIGINAL_SCRIPT)
    frozen = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(frozen)
    assert frozen.RULE == SCIENCE_RULE and frozen.RULE_SHA256 == SCIENCE_RULE_SHA256
    assert sha256_file(ORIGINAL_SCRIPT) == ORIGINAL_SCRIPT_SHA256
    checks += 1

    source = SCRIPT.read_text(encoding="utf-8")
    tree = ast.parse(source)
    functions = {node.name: ast.get_source_segment(source, node) for node in tree.body if isinstance(node, ast.FunctionDef)}
    assert "StarDist2D" not in functions["worker_generator"] and "_load_generator" not in functions["worker_detector"]
    assert "StarDist2D" not in functions["worker_decode"] and "_load_generator" not in functions["worker_decode"]
    assert ("hemit" + "_test") not in source
    checks += 1

    with tempfile.TemporaryDirectory(prefix="s4_dar_selftest_") as temp_name:
        temp = Path(temp_name)
        cache = temp / "tiny.npz"
        array = np.arange(12, dtype=np.uint8).reshape(3, 4)
        atomic_npz(cache, {"metadata_json": np.array(json.dumps({"tiny": True})), "generated": array})
        metadata, arrays = load_npz(cache, ("generated",))
        assert metadata == {"tiny": True} and np.array_equal(arrays["generated"], array)
        assert sha256_array(array) == sha256_array(array.copy())
        checks += 1
        require_absent((temp / "absent",))
        cache.touch(exist_ok=True)
        try:
            require_absent((cache,))
            raise AssertionError("overwrite/no-resume guard did not fire")
        except TechnicalStop as exc:
            assert exc.code == "OUTPUT_EXISTS"
        checks += 1

        supervisor = Supervisor(rss_limit_mib=1024, wall_seconds=10, poll_seconds=0.05)
        record = supervisor.run_supervised(
            [sys.executable, "-c", "print('synthetic-ok')"], 5,
            temp / "ok.log", temp / "ok.time",
        )
        assert record["return_code"] == 0 and (temp / "ok.time").is_file()
        checks += 1
        for mode, rss_limit, wall, timeout, expected_code in (
            ("row", 1024, 30, 0.2, "ROW_TIMEOUT"),
            ("wall", 1024, 0.15, 5, "WALL_TIMEOUT"),
            ("rss", 0.01, 30, 5, "RSS_STOP"),
        ):
            watcher = Supervisor(rss_limit_mib=rss_limit, wall_seconds=wall, poll_seconds=0.05)
            try:
                watcher.run_supervised(
                    [sys.executable, "-c", "import subprocess,time; subprocess.Popen(['sleep','30']); time.sleep(30)"],
                    timeout, temp / f"{mode}.log",
                )
                raise AssertionError(f"{mode} supervisor stop did not fire")
            except TechnicalStop as exc:
                assert exc.code == expected_code, (mode, exc.code)
            checks += 1

    rows = []
    for index in range(9):
        row = {
            "index": index, "group_id": f"g{index % 3}", "gt_count": 10 + index,
            "pred_p99": 40.0 + index, "blank_output": False,
            "default_fn_with_pre_nms_match": index % 2,
        }
        for arm, offset in (("default", 2), ("oracle", -1)):
            pred = 11 + index + offset
            tp = max(1, 8 + index // 2 + offset)
            tp = min(tp, row["gt_count"], pred)
            row[f"{arm}_pred_count"] = pred
            row[f"{arm}_tp"] = tp
            row[f"{arm}_fp"] = pred - tp
            row[f"{arm}_fn"] = row["gt_count"] - tp
            precision, recall = tp / pred, tp / row["gt_count"]
            row[f"{arm}_F1"] = 2 * precision * recall / (precision + recall)
            row[f"{arm}_location_F1"] = 0.2 + index / 100 + offset / 1000
            row[f"{arm}_split_rate"] = index / 100
            row[f"{arm}_merge_rate"] = index / 200
        rows.append(row)
    total, groups, count = StreamStats(), {}, 0
    for row in rows:
        total.update(row)
        groups.setdefault(row["group_id"], StreamStats()).update(row)
        count += 1
    for arm in ("default", "oracle"):
        expected = frozen.summarize(rows, arm)
        actual = total.summary(arm)
        for key, value in expected.items():
            if isinstance(value, float):
                assert math.isclose(actual[key], value, rel_tol=1e-12, abs_tol=1e-12), (arm, key)
            else:
                assert actual[key] == value
    assert count == 9
    checks += 1
    frozen.BOOTSTRAP = 40
    expected_boot = frozen.grouped_bootstrap(rows)
    actual_boot = grouped_bootstrap(groups, resamples=40)
    assert expected_boot["intervals"].keys() == actual_boot["intervals"].keys()
    for key, values in expected_boot["intervals"].items():
        assert np.allclose(values, actual_boot["intervals"][key], rtol=1e-10, atol=1e-10), key
    checks += 1
    print(json.dumps({"status": "SELF_TEST_PASS", "checks": checks,
                      "registered_patches_loaded": 0, "models_loaded": 0}, indent=2))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--verify-only", action="store_true", help="hash inputs and shallow cache metadata; no patch/model load")
    mode.add_argument("--self-test", action="store_true", help="static/unit/synthetic checks; no patch/model load")
    mode.add_argument("--execute", action="store_true", help="gated single fixed 63-row execution; no resume")
    mode.add_argument("--worker", choices=("generator", "detector", "decode"), help=argparse.SUPPRESS)
    parser.add_argument("--row", type=int, help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.self_test:
        self_test()
        return 0
    if args.worker:
        if args.row not in INDICES:
            raise TechnicalStop("worker row is outside frozen val63", "PROTOCOL_MISMATCH")
        {"generator": worker_generator, "detector": worker_detector, "decode": worker_decode}[args.worker](args.row)
        return 0
    if args.row is not None:
        raise TechnicalStop("--row is internal to workers", "PROTOCOL_MISMATCH")
    if args.verify_only:
        verified = verify_inputs(deep_cache=False)
        print(json.dumps({
            "status": "INPUT_HASHES_VERIFIED_SHALLOW_NO_PATCH_OR_MODEL_LOAD",
            "implementation_sha256": verified["implementation_sha256"],
            "rows": verified["indices"], "original_cache": "row_000000.npz only; file/metadata verified",
            "original_cache_deep_validated": False, "stopped_artifacts_verified": True,
            "execution_outputs_absent": not any(path.exists() for path in (
                RESULT_PATH, PER_IMAGE_PATH, GT_OBJECTS_PATH, SUMS_PATH, MANIFEST_PATH,
                CACHE_DIR, GENERATED_DIR, ROW_RESULTS_DIR, PROCESSES_DIR,
            )),
        }, indent=2))
        return 0
    return execute()


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except TechnicalStop as exc:
        print(f"[INCONCLUSIVE: {exc.code}] {exc}", file=sys.stderr)
        raise SystemExit(2)
