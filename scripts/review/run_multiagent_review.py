"""CLI for the blinded pathologist multi-agent review harness.

Examples:
    python -m scripts.review.run_multiagent_review init --out docs/review_protocol
    python -m scripts.review.run_multiagent_review pack --manifest cases.jsonl \
        --out /tmp/review_pack --seed 20261114 --copy-files
    python -m scripts.review.run_multiagent_review dry-run \
        --protocol docs/review_protocol/protocol.json --pack /tmp/review_pack \
        --out /tmp/review_dryrun
    python -m scripts.review.run_multiagent_review analyze \
        --scores /tmp/review_pack/scoring_sheet.csv --key /tmp/review_pack/key.json \
        --out /tmp/review_stats.json --unblind --score-lock /tmp/score_lock.json \
        --human-unblind-attestation /tmp/human_unblind_attestation.json
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

from src.review import (
    ReviewOrchestrator,
    build_pack,
    draft_protocol,
    fleiss_kappa,
    icc_2_1,
    load_protocol,
    paired_reader_effect,
    verify_blinding,
)


def _print(payload) -> None:
    print(json.dumps(payload, indent=2, sort_keys=True))


def cmd_init(args: argparse.Namespace) -> int:
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    protocol_path = out / "protocol.json"
    if protocol_path.exists() and not args.force:
        _print({"status": "EXISTS", "path": str(protocol_path), "hint": "use --force to overwrite"})
        return 0
    protocol = draft_protocol(direction=args.direction, protocol_id=args.protocol_id)
    protocol_path.write_text(json.dumps(protocol, indent=2) + "\n")
    readme = out / "README.md"
    readme.write_text(
        "# Pathologist review protocol (DRAFT)\n\n"
        "This directory is fail-closed. The harness will not run a non-dry-run\n"
        "review until `protocol.json` is `APPROVED` and signed by the protocol\n"
        "owner and a human pathologist lead.\n\n"
        "Established-practice basis: MRMC reader design, CLAIM 2024, TRIPOD+AI,\n"
        "STARD-AI, Delphi where objective ground truth is unavailable, and\n"
        "hierarchical clustering of raters rather than simple majority vote.\n\n"
        "LLM agents are assistive only. They cannot sign off and are not the\n"
        "reference standard.\n\n"
        "Reader-facing files: `schedule.csv` (one image per row) and\n"
        "`scoring_sheet.csv`. `cases.csv` is the master A/B list; do not give it\n"
        "to readers. `key.json` is sealed until scores are locked.\n\n"
        "Next commands:\n\n"
        "```bash\n"
        "python -m scripts.review.run_multiagent_review pack --manifest cases.jsonl \\\n"
        "  --out /tmp/review_pack --seed 20261114 --copy-files\n"
        "python -m scripts.review.run_multiagent_review dry-run \\\n"
        "  --protocol " + str(protocol_path) + " --pack /tmp/review_pack \\\n"
        "  --out /tmp/review_dryrun\n"
        "```\n"
    )
    _print({"status": "DRAFT_CREATED", "protocol": str(protocol_path), "readme": str(readme)})
    return 0


def cmd_pack(args: argparse.Namespace) -> int:
    summary = build_pack(
        manifest=args.manifest,
        out_dir=args.out,
        seed=args.seed,
        direction=args.direction,
        copy_files=args.copy_files,
        n_readers=args.readers,
        washout_days=args.washout_days,
    )
    _print(summary)
    return 0


def cmd_verify(args: argparse.Namespace) -> int:
    _print(verify_blinding(args.pack))
    return 0


def cmd_dry_run(args: argparse.Namespace) -> int:
    protocol = load_protocol(args.protocol)
    orchestrator = ReviewOrchestrator(
        protocol=protocol,
        pack_dir=args.pack,
        out_dir=args.out,
        dry_run=True,
        max_cases=args.max_cases,
    )
    _print(orchestrator.run())
    return 0


def _read_csv(path: Path) -> list[dict]:
    with path.open(newline="") as handle:
        return list(csv.DictReader(handle))


def _numeric(value: str) -> float | None:
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _verify_score_lock(args: argparse.Namespace) -> list[dict]:
    if not args.score_lock or not args.human_unblind_attestation:
        raise ValueError("analysis requires --score-lock and --human-unblind-attestation")
    scores_path = Path(args.scores)
    lock_bytes = Path(args.score_lock).read_bytes()
    attestation_bytes = Path(args.human_unblind_attestation).read_bytes()
    scores_bytes = scores_path.read_bytes()
    scores_sha256 = hashlib.sha256(scores_bytes).hexdigest()
    score_lock_sha256 = hashlib.sha256(lock_bytes).hexdigest()
    lock = json.loads(lock_bytes)
    attestation = json.loads(attestation_bytes)
    if not isinstance(lock, dict) or not isinstance(attestation, dict):
        raise ValueError("score lock and human unblind attestation must be JSON objects")
    if lock.get("status") != "LOCKED" or lock.get("score_completeness_verified") is not True:
        raise ValueError("scores must be complete and LOCKED before analysis")
    locked_by = lock.get("locked_by")
    if not isinstance(locked_by, dict) or locked_by.get("attestor_type") != "human" or locked_by.get("authorized") is not True or not locked_by.get("id"):
        raise ValueError("score lock requires an authorized human lock record")
    if lock.get("scores_sha256") != scores_sha256:
        raise ValueError("score hash does not match the score lock")
    if attestation.get("attestor_type") != "human" or not attestation.get("attestor_id"):
        raise ValueError("unblind attestation must identify a human attestor")
    if attestation.get("authorized_to_unblind") is not True or attestation.get("unblind_attested") is not True:
        raise ValueError("explicit authorized-human unblind attestation is required")
    if attestation.get("scores_sha256") != scores_sha256 or attestation.get("score_lock_sha256") != score_lock_sha256:
        raise ValueError("human unblind attestation does not match the score and lock hashes")
    scores = _read_csv(scores_path)
    if not scores:
        raise ValueError("score completeness verification failed: no score rows")
    for index, row in enumerate(scores, start=1):
        if any(not str(row.get(field, "")).strip() for field in ("rater_id", "session", "case_uid", "slot", "action")):
            raise ValueError(f"score completeness verification failed at row {index}")
        if str(row.get("action", "")).strip().upper() != "ABSTAIN" and _numeric(row.get(args.column, "")) is None:
            raise ValueError(f"score completeness verification failed at row {index}: missing {args.column}")
    return scores


def cmd_analyze(args: argparse.Namespace) -> int:
    if not args.unblind:
        _print({"status": "REFUSED", "reason": "pass --unblind only after scores are locked"})
        return 2
    try:
        scores = _verify_score_lock(args)
    except (OSError, ValueError, csv.Error) as exc:
        _print({"status": "REFUSED", "reason": str(exc)})
        return 2
    key = json.loads(Path(args.key).read_text())
    labels = {
        case["case_uid"]: {"A": case["A"], "B": case["B"]}
        for case in key.get("cases", [])
    }
    if not labels:
        _print({"status": "ERROR", "reason": "key has no cases"})
        return 2

    column = args.column
    values: dict[str, dict[str, dict[str, float]]] = defaultdict(lambda: defaultdict(dict))
    actions: dict[str, dict[str, dict[str, str]]] = defaultdict(lambda: defaultdict(dict))
    missing = 0
    for row in scores:
        uid = row.get("case_uid", "")
        slot = row.get("slot", "")
        rater = row.get("rater_id", "")
        if uid not in labels or slot not in labels[uid] or not rater:
            missing += 1
            continue
        modality = labels[uid][slot]
        number = _numeric(row.get(column, ""))
        if number is not None:
            values[modality][rater][uid] = number
        action = str(row.get("action", "")).strip()
        if action:
            actions[modality][rater][uid] = action

    def matrix_for(modality: str) -> tuple[list[str], list[str], np.ndarray]:
        raters = sorted(values[modality])
        if not raters:
            return [], [], np.empty((0, 0))
        common = set(values[modality][raters[0]])
        for rater in raters[1:]:
            common &= set(values[modality][rater])
        uids = sorted(common)
        matrix = np.array([[values[modality][rater][uid] for uid in uids] for rater in raters])
        return raters, uids, matrix

    real_raters, real_uids, real_matrix = matrix_for("real")
    synth_raters, synth_uids, synth_matrix = matrix_for("synthetic")
    result: dict = {
        "column": column,
        "score_lock_verified": True,
        "human_unblind_attestation_verified": True,
        "scores_rows": len(scores),
        "unmatched_rows": missing,
        "real": {"raters": real_raters, "cases": len(real_uids)},
        "synthetic": {"raters": synth_raters, "cases": len(synth_uids)},
    }
    if real_matrix.shape[0] >= 2 and synth_matrix.shape[0] >= 2:
        result["icc_2_1"] = {
            "real": icc_2_1(real_matrix),
            "synthetic": icc_2_1(synth_matrix),
        }
    common_raters = sorted(set(real_raters) & set(synth_raters))
    common_uids = sorted(set(real_uids) & set(synth_uids))
    if len(common_raters) >= 2 and len(common_uids) >= 2:
        real_paired = np.array([[values["real"][r][u] for u in common_uids] for r in common_raters])
        synth_paired = np.array([[values["synthetic"][r][u] for u in common_uids] for r in common_raters])
        result["paired_reader_effect"] = paired_reader_effect(real_paired, synth_paired, n_boot=args.bootstrap)
    else:
        result["paired_reader_effect"] = {"status": "NOT_COMPUTABLE"}

    def kappa_for(modality: str) -> dict:
        raters = sorted(actions[modality])
        if len(raters) < 2:
            return {"status": "NOT_COMPUTABLE"}
        common = set(actions[modality][raters[0]])
        for rater in raters[1:]:
            common &= set(actions[modality][rater])
        uids = sorted(common)
        if not uids:
            return {"status": "NOT_COMPUTABLE"}
        categories = sorted({actions[modality][r][u] for r in raters for u in uids})
        codes = {value: i for i, value in enumerate(categories)}
        matrix = [[codes[actions[modality][r][u]] for r in raters] for u in uids]
        return {"raters": len(raters), "cases": len(uids), "categories": categories, "fleiss_kappa": fleiss_kappa(matrix)}
    result["action_agreement"] = {"real": kappa_for("real"), "synthetic": kappa_for("synthetic")}
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(json.dumps(result, indent=2) + "\n")
    _print(result)
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    init = sub.add_parser("init", help="write a DRAFT protocol and README")
    init.add_argument("--out", default="docs/review_protocol")
    init.add_argument("--direction", default="both", choices=["he2dapi", "dapi2he", "both", "bidirectional"])
    init.add_argument("--protocol-id", default=None)
    init.add_argument("--force", action="store_true")
    init.set_defaults(func=cmd_init)

    pack = sub.add_parser("pack", help="build a blinded randomized reader pack")
    pack.add_argument("--manifest", required=True)
    pack.add_argument("--out", required=True)
    pack.add_argument("--seed", type=int, required=True)
    pack.add_argument("--direction", default="he2dapi", choices=["he2dapi", "dapi2he", "both", "bidirectional"])
    pack.add_argument("--copy-files", action="store_true")
    pack.add_argument("--readers", type=int, default=3)
    pack.add_argument("--washout-days", type=int, default=21)
    pack.set_defaults(func=cmd_pack)

    verify = sub.add_parser("verify", help="re-run the blinding/leakage check")
    verify.add_argument("--pack", required=True)
    verify.set_defaults(func=cmd_verify)

    dry = sub.add_parser("dry-run", help="run the agent pipeline offline; no human labels")
    dry.add_argument("--protocol", required=True)
    dry.add_argument("--pack", required=True)
    dry.add_argument("--out", required=True)
    dry.add_argument("--max-cases", type=int, default=8)
    dry.set_defaults(func=cmd_dry_run)

    analyze = sub.add_parser("analyze", help="unblind and compute agreement/effect estimates")
    analyze.add_argument("--scores", required=True)
    analyze.add_argument("--key", required=True)
    analyze.add_argument("--out", required=True)
    analyze.add_argument("--column", default="nuclear_visibility_1to7")
    analyze.add_argument("--bootstrap", type=int, default=2000)
    analyze.add_argument("--unblind", action="store_true")
    analyze.add_argument("--score-lock", help="human-created lock manifest with completeness and score SHA-256")
    analyze.add_argument("--human-unblind-attestation", help="authorized-human attestation bound to score and lock SHA-256")
    analyze.set_defaults(func=cmd_analyze)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
