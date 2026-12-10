#!/usr/bin/env python3
"""Finalize the interrupted S3-037 run from existing artifacts only.

No numerical/scientific evaluation, NPZ array read, model import, or worker launch.
Creates only the absent dated result, markdown report, and SHA256SUMS.
"""
from __future__ import annotations

import hashlib
import json
import os
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "docs/research/s4/forward/dar"
RESULT = OUT / "oracle_decode_20261205.json"
REPORT = OUT / "DAR_RESULT.md"
SUMS = OUT / "oracle_decode_20261205.SHA256SUMS"
EVENTS = OUT / "execution_20261205.jsonl"
MANIFEST = OUT / "run_manifest_20261205.json"
PER_TMP = OUT / "oracle_decode_20261205_per_image.jsonl.tmp"
GT_TMP = OUT / "oracle_decode_20261205_gt_objects.jsonl.tmp"
SUPERVISOR_TIME = OUT / "supervisor_20261205.time"
ROW90_TIME = OUT / "processes_20261205/row_000090_detector.time"
ROW90_CACHE = OUT / "cache_20261205/row_000090.npz"
EXPECTED_INDICES = list(range(0, 90, 10))
ORIGINAL_HASHES = {
    "scripts/research/s2_oracle_decode.py": "d39b71fd5bc70c9c4170c9d34bef4b234f81ec5a52abaf76aa8fe46d9d46bed3",
    "docs/research/s2_diag/eval/da/cache/row_000000.npz": "29309a2ec6c21dc8c9327474c0714b918f4fb13887b29d1fdc38350012fcdcff",
    "docs/research/s2_diag/eval/da/PREP.md": "f31fa5ac9cfb3b9cc91673ba5bbcf5ff55518317f3d3b29e4e90115bb30d22b6",
    "docs/research/s2_diag/eval/da/ORACLE_DECODE_RESULT.md": "c40cf24e289dd040537b641f0f6213dcd76b5fdf6e95d5037ab27b2186f789a7",
    "docs/research/s2_diag/eval/da/oracle_decode_20261130_per_image.jsonl.tmp": "e5d4e3041da53faa40a9170ea4b34b9e6a40fde3f51b29d5bd170834bee02b8d",
    "docs/research/s2_diag/eval/da/oracle_decode_20261130_gt_objects.jsonl.tmp": "b869fa6a1124acfe8daf1d690c9e2513aca4789d5ac74d9d131cad489d0b4b36",
}


def sha(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(8 * 1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def record(path: Path) -> dict:
    return {"path": str(path.relative_to(ROOT)), "sha256": sha(path)}


def records(directory: str, pattern: str) -> list[dict]:
    return [record(path) for path in sorted((OUT / directory).glob(pattern)) if path.is_file()]


def atomic_write(path: Path, payload: bytes) -> None:
    if path.exists():
        raise RuntimeError(f"refusing overwrite: {path}")
    temp = path.with_name(path.name + ".recovery.tmp")
    with temp.open("xb") as handle:
        handle.write(payload)
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(temp, path)


def main() -> None:
    for path in (RESULT, REPORT, SUMS):
        if path.exists():
            raise RuntimeError(f"finalization output already exists: {path}")
    for path in (OUT / "oracle_decode_20261205_per_image.jsonl", OUT / "oracle_decode_20261205_gt_objects.jsonl"):
        if path.exists():
            raise RuntimeError(f"unexpected promoted partial JSONL: {path}")

    events = [json.loads(line) for line in EVENTS.read_text().splitlines() if line.strip()]
    completed = [event for event in events if event["event"] == "row_complete"]
    if [event["index"] for event in completed] != EXPECTED_INDICES:
        raise RuntimeError("completed event rows are not exactly 0..80")
    per_rows = [json.loads(line) for line in PER_TMP.read_text().splitlines() if line.strip()]
    if [row["index"] for row in per_rows] != EXPECTED_INDICES:
        raise RuntimeError("staging per-image rows are not exactly 0..80")
    row_result_paths = sorted((OUT / "row_results_20261205").glob("row_*.json"))
    if [json.loads(path.read_text())["per_image"]["index"] for path in row_result_paths] != EXPECTED_INDICES:
        raise RuntimeError("row-result files are not exactly 0..80")
    if len(list((OUT / "cache_20261205").glob("row_*.npz"))) != 10:
        raise RuntimeError("expected nine completed caches plus row-90 audit cache")
    if len(list((OUT / "generated_20261205").glob("row_*.npz"))) != 9:
        raise RuntimeError("expected generated caches for rows 10..90")
    if not ROW90_CACHE.is_file() or not ROW90_TIME.is_file():
        raise RuntimeError("row-90 detector evidence is incomplete")
    if (OUT / "row_results_20261205/row_000090.json").exists():
        raise RuntimeError("row 90 unexpectedly has a decode result")
    if (OUT / "processes_20261205/row_000090_decode.log").exists():
        raise RuntimeError("row 90 unexpectedly has decode evidence")
    if SUPERVISOR_TIME.stat().st_size != 0:
        raise RuntimeError("supervisor time was expected to be empty")

    row90_time = ROW90_TIME.read_text()
    if "Exit status: 0" not in row90_time:
        raise RuntimeError("row-90 detector did not establish exit status 0")
    if any(event.get("event") == "process_exit" and "row_000090_detector.time" in str(event) for event in events):
        raise RuntimeError("parent unexpectedly logged row-90 detector exit")
    if any(event["event"] in {"technical_stop", "process_stop"} for event in events):
        raise RuntimeError("a stop cause already exists; manual UNKNOWN finalization is inappropriate")

    original_verification = {}
    for relative, expected in ORIGINAL_HASHES.items():
        actual = sha(ROOT / relative)
        if actual != expected:
            raise RuntimeError(f"original artifact changed: {relative}")
        original_verification[relative] = {"expected_sha256": expected, "actual_sha256": actual, "pass": True}

    manifest = json.loads(MANIFEST.read_text())
    peak = max(event.get("peak_rss_mib", 0.0) for event in events)
    worker_peak = max(event.get("worker_peak_rss_mib", 0.0) for event in events)
    max_row = max(event["row_seconds"] for event in completed)
    last = events[-1]
    row90_max_kib = float(next(line.rsplit(" ", 1)[1] for line in row90_time.splitlines() if "Maximum resident set size" in line))
    finalized = datetime.now(timezone.utc).isoformat()
    na_readouts = {
        "micro_F1": "N/A", "location_F1": "N/A", "count_error": "N/A",
        "density_r": "N/A", "split": "N/A", "merge": "N/A", "mean_p99": "N/A",
        "blank_rate": "N/A", "per_source_group": "N/A", "grouped_bootstrap_CIs": "N/A",
    }
    result = {
        "task": "S3-037 / D-A-R",
        "status": "INCONCLUSIVE",
        "technical_stop": True,
        "stop_code": "INTERRUPTED_UNKNOWN",
        "stop_reason": "Invocation interruption cause UNKNOWN: artifacts establish no stop event, supervisor exit status, RSS/row/wall kill, or parent row-90 detector process_exit record.",
        "diagnostic_only": True,
        "gate_result": None,
        "interpretation": "Interrupted technical run; not SUPPORT, not SCREEN_FAIL, and no aggregate scientific evidence. Partial rows must not be extrapolated.",
        "science_rule_sha256": manifest["science_rule_sha256"],
        "implementation_rule": manifest["implementation_rule"],
        "implementation_rule_sha256": manifest["implementation_rule_sha256"],
        "implementation_sha256": manifest["implementation_sha256"],
        "completed_rows": 9,
        "completed_indices": EXPECTED_INDICES,
        "required_rows": 63,
        "last_row_complete": completed[-1],
        "last_event": last,
        "process_state": {
            "active_s4_dar_process_at_finalization": False,
            "row90_detector_time_exit_status": 0,
            "row90_detector_parent_process_exit_recorded": False,
            "row90_cache_present_audit_only": True,
            "row90_decode_started": False,
            "row90_counted_complete": False,
            "final_per_image_jsonl": "absent; nine-row .tmp preserved audit-only",
            "final_gt_objects_jsonl": "absent; partial .tmp preserved audit-only",
            "supervisor_time": "empty; external exit status/runtime UNKNOWN",
            "supervisor_time_sha256_sidecar": "absent",
        },
        "aggregate_control_parity": {
            "status": "N/A", "pass": None,
            "reason": "Only 9/63 rows completed; aggregate control reproduction was not computed.",
            "completed_row_raw_direct_parity_flags": True,
        },
        "default": na_readouts,
        "oracle": {**na_readouts, "default_FN_pre_NMS_candidate_recovery": "N/A"},
        "support_rule": {
            "status": "N/A", "oracle_micro_F1_threshold": 0.32558310827399956,
            "default_FN_pre_nms_match_fraction_threshold": 0.5,
            "both_and_aggregate_control_parity_required": True,
        },
        "resource": {
            "cpu_only": True, "gpu_t4h": 0,
            "recorded_trace_seconds": last["elapsed_seconds"],
            "recorded_trace_note": "Through last JSONL event only; actual interruption/exit runtime UNKNOWN.",
            "job_tree_peak_rss_mib": peak,
            "worker_peak_rss_mib": worker_peak,
            "rss_target_mib": 768.0, "rss_hard_stop_mib": 1024.0,
            "recorded_peak_within_hard_limit": peak <= 1024.0,
            "max_completed_row_seconds": max_row,
            "completed_rows_within_20min": max_row <= 1200,
            "row90_detector_worker_peak_rss_mib": row90_max_kib / 1024.0,
            "row90_detector_wall_seconds": 30.40,
            "wall_timeout_seconds": 43200, "row_timeout_seconds": 1200,
            "stop_event_recorded": False,
        },
        "original_artifact_verification": original_verification,
        "input_sha256": manifest["hashes"],
        "artifacts": {
            "manifest": record(MANIFEST), "execution_log": record(EVENTS),
            "staging_per_image": {**record(PER_TMP), "audit_only": True, "rows": 9},
            "staging_gt_objects": {**record(GT_TMP), "audit_only": True},
            "supervisor_time": {**record(SUPERVISOR_TIME), "empty": True},
            "row90_detector_time": record(ROW90_TIME),
            "row90_detector_log": record(OUT / "processes_20261205/row_000090_detector.log"),
            "cache": records("cache_20261205", "row_*.npz"),
            "generated_cache": records("generated_20261205", "row_*.npz"),
            "row_results": records("row_results_20261205", "row_*.json"),
            "process_logs": records("processes_20261205", "*"),
        },
        "finalization": {
            "finalized_utc": finalized,
            "method": "offline artifact inspection and hashing only; no model/detector/decode/scientific computation",
            "recovery_script": str(Path(__file__).resolve().relative_to(ROOT)),
            "recovery_script_sha256": sha(Path(__file__).resolve()),
            "existing_artifacts_modified": [],
            "execution_log_finalization_event_appended": False,
        },
        "evaluated": None,
        "test945": "not_read",
        "resume": "forbidden; preserve stopped run; no altered retry or second scientific run",
        "next_branch": "H-A unresolved; D-A-R implementation branch closed. Independent reverse R1 may proceed only under its own pre-registered sequential owner/host gate.",
    }
    result_bytes = (json.dumps(result, indent=2, allow_nan=False) + "\n").encode()
    result_sha = hashlib.sha256(result_bytes).hexdigest()

    report = f"""# S3-037 / D-A-R result — INCONCLUSIVE (interrupted technical stop)

Finalized: {finalized}  
Decision: **INCONCLUSIVE — interruption cause UNKNOWN; not SUPPORT and not SCREEN_FAIL**  
Completed: **9/63 rows** (`0,10,...,80`); no partial-row metric is extrapolated.

## Stop and process evidence

- Last completed event: row 80 at `2026-12-07T13:16:20.941242+00:00` (`execution_20261205.jsonl` line 526).
- Last JSONL event: `rss_target_exceeded` at `2026-12-07T13:16:55.267321+00:00`, elapsed `2633.914493753022 s`, RSS `802.40234375 MiB` (line 538). This is a target warning, not a hard stop.
- Row 90 detector later produced an atomic cache and GNU-time `Exit status: 0` (30.40 s, maximum RSS `{row90_max_kib / 1024.0:.6f} MiB`), but the parent never logged its `process_exit`; no row-90 decode or row-result exists. Row 90 is therefore **audit-only, not completed**.
- No `technical_stop`, `process_stop`, RSS kill, row timeout, wall timeout, or parent interruption record exists. External supervisor time is empty, so exit status, signal, and true total runtime are **UNKNOWN**. The cause is not inferred.
- Final per-image/GT JSONL and launcher sidecar are absent. The nine-row per-image and partial GT `.tmp` files remain unchanged and audit-only. Existing execution/resource logs were not appended or edited during finalization.

## Scientific readouts

Aggregate control parity: **N/A** (9/63; never aggregated). Oracle micro F1: **N/A**. Default-FN pre-NMS recovery: **N/A**. Default/oracle micro and location F1, count error, density r, split, merge, mean p99, blank rate, per-source-group results, and grouped bootstrap CIs: **N/A**. The support rule was not evaluated. Completed-row parity flags and partial values are not substitutes for these missing aggregate readouts.

## Resource trace

Recorded trace through the last JSONL event: **{last['elapsed_seconds']:.6f} s**; actual exit runtime **UNKNOWN**. Recorded job-tree peak: **{peak:.6f} MiB** (<1024 MiB hard stop); maximum recorded worker peak: **{worker_peak:.6f} MiB**. Longest completed row: **{max_row:.6f} s** (<1200 s). These observations do not establish why interruption occurred.

## Original-artifact verification

All six pinned original D-A artifacts match their frozen SHA-256 values; none was modified:

| Artifact | SHA-256 |
|---|---|
"""
    for relative, expected in ORIGINAL_HASHES.items():
        report += f"| `{relative}` | `{expected}` |\n"
    report += f"""
## Immutable result and audit inventory

- Result: `docs/research/s4/forward/dar/oracle_decode_20261205.json` SHA-256 `{result_sha}`.
- Execution trace: `docs/research/s4/forward/dar/execution_20261205.jsonl` SHA-256 `{sha(EVENTS)}`.
- Nine-row audit trace: `docs/research/s4/forward/dar/oracle_decode_20261205_per_image.jsonl.tmp` SHA-256 `{sha(PER_TMP)}`.
- Partial GT audit trace: `docs/research/s4/forward/dar/oracle_decode_20261205_gt_objects.jsonl.tmp` SHA-256 `{sha(GT_TMP)}`.
- Empty supervisor time: `docs/research/s4/forward/dar/supervisor_20261205.time` SHA-256 `{sha(SUPERVISOR_TIME)}`.
- Row-90 detector time: `docs/research/s4/forward/dar/processes_20261205/row_000090_detector.time` SHA-256 `{sha(ROW90_TIME)}`; cache SHA-256 `{sha(ROW90_CACHE)}` (audit-only).
- The result JSON inventories every cache, generated cache, row result, process log, staging file, manifest, and input hash. `docs/research/s4/forward/dar/oracle_decode_20261205.SHA256SUMS` records every run output/audit artifact, this report, recovery code, and original stopped artifacts.

No resume, overwrite, altered retry, second scientific run, model/detector/decode invocation, GPU/Kaggle/network/test945 access, shared-ledger edit, or git action occurred. H-A remains unresolved and this D-A-R implementation branch is closed. Independent reverse R1 is eligible only under its own pre-registered sequential owner approval, LIVE_STATE command, fresh SAFE host review, and no-heavy-job requirement; it was not launched here.
"""
    atomic_write(RESULT, result_bytes)
    atomic_write(REPORT, report.encode())

    paths = [path for path in OUT.rglob("*") if path.is_file() and path != SUMS and not path.name.endswith(".recovery.tmp")]
    paths.extend(ROOT / relative for relative in ORIGINAL_HASHES)
    paths.extend([
        ROOT / "scripts/research/s4_dar.py", ROOT / "scripts/research/s4_dar.sh",
        ROOT / "scripts/research/s4_dar_finalize_interrupted.py",
    ])
    unique = sorted(set(paths), key=lambda path: str(path.relative_to(ROOT)))
    sums = "".join(f"{sha(path)}  {path.relative_to(ROOT)}\n" for path in unique).encode()
    atomic_write(SUMS, sums)
    print(json.dumps({
        "status": "INCONCLUSIVE", "completed_rows": 9,
        "result": str(RESULT), "result_sha256": result_sha,
        "report": str(REPORT), "report_sha256": sha(REPORT),
        "sums": str(SUMS), "sums_sha256": sha(SUMS),
        "recorded_peak_rss_mib": peak, "recorded_trace_seconds": last["elapsed_seconds"],
    }, indent=2))


if __name__ == "__main__":
    main()
