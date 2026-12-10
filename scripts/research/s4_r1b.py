#!/usr/bin/env python3
"""S3-038/R1-B: directory-initialization-only implementation contract.

The frozen R1 module remains the single scientific implementation.  This distinct
supervisor rebinds only immutable output locations, creates WORK before any worker,
and adds a synthetic regression.  No scientific function, input, metric, or cap is
changed.  Preparation modes do not load checkpoints/models or registered rows.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile
import time

from scripts.research import s4_r1 as science

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "docs/research/s4/reverse/r1b"
DATE = science.DATE
SCIENCE_RUNNER = ROOT / "scripts/research/s4_r1.py"
SCIENCE_RUNNER_SHA256 = "aeef02febaa93a8bdd53e4ad270878eb2c011a7f24c71bdc520f17d16c033715"
IMPLEMENTATION_RULE = "S3-038-R1-B-IMPLEMENTATION-v1|science_rule_sha256=4c4505fbe7c3f2039bb5eb0547fc7f14d1399b3bfb898879ef4d2d32c423033c|change=create_and_validate_work_20261207_before_any_worker_plus_synthetic_regression_only|science_inputs_metrics_caps_unchanged|execution_requires_fresh_owner_approval|resume=forbidden"
IMPLEMENTATION_RULE_SHA256 = "1f90cd30d1a3c5c7c47807f3ebcedc86f4bb0d0e385e4c1468227140d568fafd"

# New immutable R1-B destinations; all scientific functions resolve these globals.
science.OUT = OUT
science.FINAL_RESULT = OUT / f"r1b_{DATE}.json"
science.IDENTITY_RESULT = OUT / f"identity_{DATE}.json"
science.FEATURES = OUT / f"features_{DATE}.npz"
science.PER_IMAGE = OUT / f"r1b_{DATE}_per_image.jsonl"
science.RUN_MANIFEST = OUT / f"run_manifest_{DATE}.json"
science.SHA_SUMS = OUT / f"r1b_{DATE}.SHA256SUMS"
science.PREDICTIONS = OUT / f"predictions_{DATE}"
science.WORK = OUT / f"work_{DATE}"
science.RUNNER = Path(__file__).resolve()
science.LAUNCHER = ROOT / "scripts/research/s4_r1b.sh"


def check_implementation() -> None:
    observed = hashlib.sha256(IMPLEMENTATION_RULE.encode("utf-8")).hexdigest()
    if observed != IMPLEMENTATION_RULE_SHA256:
        raise ValueError("R1-B implementation rule SHA mismatch")
    if science.sha256_file(SCIENCE_RUNNER) != SCIENCE_RUNNER_SHA256:
        raise ValueError("frozen R1 scientific runner changed")


def ensure_work_directory(work: Path) -> None:
    """The sole behavioral repair: create/validate WORK before any worker."""
    work.mkdir(parents=False, exist_ok=False)
    if not work.is_dir() or work.parent != OUT and work.parent.parent != Path("/tmp/opencode"):
        raise RuntimeError(f"invalid R1-B work directory: {work}")
    record = work / "prediction_records.jsonl"
    if record.parent != work:
        raise RuntimeError("prediction record escapes the validated work directory")


_scientific_atomic_json = science.atomic_json


def atomic_json_with_implementation_identity(path: Path, payload: dict) -> None:
    enriched = dict(payload)
    if "task" in enriched:
        enriched["task"] = str(enriched["task"]).replace("reverse-R1", "reverse-R1-B").replace("S3-038/R1", "S3-038/R1-B")
    enriched["implementation_rule_sha256"] = IMPLEMENTATION_RULE_SHA256
    enriched["implementation_change"] = "create_and_validate_work_directory_before_workers_only"
    enriched["science_rule_sha256"] = science.RULE_SHA256
    _scientific_atomic_json(path, enriched)


science.atomic_json = atomic_json_with_implementation_identity


def execute() -> int:
    check_implementation()
    science.assert_outputs_absent()
    science.host_gate()
    static = science.check_static_inputs()
    started = science.utcnow()
    deadline = time.monotonic() + science.INTERNAL_WALL_SECONDS
    science.atomic_json(science.RUN_MANIFEST, {
        "task": "S3-038/reverse-R1-B", "created_utc": started,
        "exact_command": "bash scripts/research/s4_r1b.sh --execute",
        "interpreter": str(ROOT / ".venv/bin/python"),
        "runner_sha256": science.sha256_file(science.RUNNER),
        "launcher_sha256": science.sha256_file(science.LAUNCHER),
        "scientific_runner": str(SCIENCE_RUNNER.relative_to(ROOT)),
        "scientific_runner_sha256": SCIENCE_RUNNER_SHA256,
        "implementation_rule": IMPLEMENTATION_RULE,
        "static_binding": static, "sequence": list(science.PHASES), "n": science.NROWS,
        "rss_limit_mib": science.RSS_LIMIT_MIB,
        "external_wall_cap_seconds": 12 * 3600,
        "internal_wall_stop_seconds": science.INTERNAL_WALL_SECONDS,
        "outputs": [str(path.relative_to(ROOT)) for path in science.output_paths()],
        "stop": "first complete fixed result or any technical/hash/resource/wall failure; no resume or altered retry",
        "network": False, "gpu": False, "kaggle": False, "test945": "SEALED_NOT_ACCESSED",
        "execution_authorization": "REQUIRES_FRESH_OWNER_APPROVAL_R1_WINDOW_CONSUMED",
    })
    resources = []
    try:
        # After the absent-output/manifest checks, but before identity/predict/FID/LPIPS.
        ensure_work_directory(science.WORK)
        for phase in science.PHASES:
            resources.append(science.run_phase(phase, deadline))
        observed = {str(path): science.sha256_file(path)
                    for path in (science.SELECTED, science.CONTAINER, science.H5)}
        expected = {str(science.SELECTED): science.SELECTED_SHA,
                    str(science.CONTAINER): science.CONTAINER_SHA,
                    str(science.H5): science.H5_SHA}
        if observed != expected:
            raise ValueError("scientific input changed during execution")
        identity = science.read_json(science.IDENTITY_RESULT)
        science.merge_complete(identity, resources, static, started)
        science.write_sha_sums()
        print(f"[R1-B COMPLETE] {science.FINAL_RESULT}", flush=True)
        return 0
    except Exception as exc:
        reason = str(exc)
        science.finalize_inconclusive(reason, resources, started)
        science.write_sha_sums()
        print(f"[R1-B INCONCLUSIVE] {reason}", file=sys.stderr, flush=True)
        return 3


def synthetic_regression() -> None:
    with tempfile.TemporaryDirectory(prefix="r1b_", dir="/tmp/opencode") as temporary:
        work = Path(temporary) / "work_20261207"
        ensure_work_directory(work)
        record = work / "prediction_records.jsonl"
        with record.open("x", encoding="utf-8") as handle:
            handle.write(json.dumps({"index": -1, "synthetic": True}) + "\n")
        assert science.read_jsonl(record) == [{"index": -1, "synthetic": True}]
        try:
            ensure_work_directory(work)
        except FileExistsError:
            pass
        else:
            raise AssertionError("work-directory creation permitted overwrite/resume")
    print("R1-B REGRESSION PASS: WORK exists before synthetic prediction-record open; repeat creation refused; checkpoint_loads=0 metric_model_loads=0 registered_rows_read=0")


def self_test() -> int:
    check_implementation()
    science.self_test()
    synthetic_regression()
    return 0


def verify_only() -> int:
    check_implementation()
    static = science.check_static_inputs()
    science.check_h5_metadata()
    science.assert_outputs_absent()
    print(json.dumps({
        "status": "R1-B_INPUT_HASHES_AND_H5_METADATA_VERIFIED_NO_MODEL_OR_ROW_LOAD",
        "science_rule_sha256": science.RULE_SHA256,
        "implementation_rule_sha256": IMPLEMENTATION_RULE_SHA256,
        "scientific_runner_sha256": SCIENCE_RUNNER_SHA256,
        "n": science.NROWS, "offline_weights": static["metric_weight_files"],
        "outputs_absent": True, "work_directory_created": False,
        "execution_requires_fresh_owner_approval": True,
    }, sort_keys=True))
    return 0


def main() -> int:
    parser = argparse.ArgumentParser()
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--self-test", action="store_true")
    group.add_argument("--verify-only", action="store_true")
    group.add_argument("--execute", action="store_true")
    group.add_argument("--worker", choices=science.PHASES)
    args = parser.parse_args()
    if args.self_test:
        return self_test()
    if args.verify_only:
        return verify_only()
    if args.execute:
        return execute()
    check_implementation()
    if os.environ.get("S4_R1_INTERNAL") != DATE or not science.WORK.is_dir():
        raise RuntimeError("R1-B workers require the validated directory and frozen supervisor")
    return {"identity": science.worker_identity, "predict": science.worker_predict,
            "fid": science.worker_fid, "lpips": science.worker_lpips}[args.worker]() or 0


if __name__ == "__main__":
    raise SystemExit(main())
