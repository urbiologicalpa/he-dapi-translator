#!/usr/bin/env python3
"""S3-013 M2c 0-GPU weight-space screen (CPU only).

Subcommands
-----------
blends
    Create weight-space interpolations of the M2b-SEP generator (`G`) state
    dicts.  Averaging is elementwise float64, cast back to the e6 tensor dtype.
    Integer buffers (e.g. ``num_batches_tracked``) are copied from e6.

check-control
    Compare a fresh raw-e6 evaluation against the stored M2b e6 JSON on the
    pre-registered aggregate keys.  Exact match to 1e-9 is required.

summarize
    Write ``screen_result.json`` from the control / primary / descriptive
    result JSONs plus artifact SHA-256s and the pre-registered gate v2.

No GPU, no network, no data/checkpoint mutation.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

import torch

REPO = Path(__file__).resolve().parents[2]

E2 = Path("/home/bikash/kaggle_m2b_output/checkpoints/he2dapi_m2b_sep_512/checkpoint_epoch2.pt")
E6 = Path("/home/bikash/kaggle_m2b_output/checkpoints/he2dapi_m2b_sep_512/checkpoint_epoch6.pt")
E2_SHA = "c987602fa22722c9aa1008b3d1eaca7da2117a60b59cac0326d6cde80e7d67bd"
E6_SHA = "27a7bb5ebf33c91a532c293769cb68d4d22addf0827f19e9f84b09004e6c770e"

CONTROL_KEYS = (
    "micro_F1",
    "mean_count_error",
    "count_density_pearson",
    "mean_split_rate",
    "mean_merge_rate",
    "mean_pred_p99",
    "blank_output_rate",
)
CONTROL_TOL = 1e-9

GATE = {
    "micro_F1": {"op": ">=", "threshold": 0.3256},
    "mean_count_error": {"op": "<=", "threshold": 0.30},
    "count_density_pearson": {"op": ">=", "threshold": 0.90},
    "mean_split_rate": {"op": "<=", "threshold": 0.0640},
    "mean_merge_rate": {"op": "<=", "threshold": 0.0627},
    "mean_pred_p99": {"op": "<=", "threshold": 80.0},
    "blank_output_rate": {"op": "==", "threshold": 0.0},
}


def sha256(path) -> str:
    path = Path(path)
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def load_g(path: Path) -> dict:
    ckpt = torch.load(path, map_location="cpu")
    state = ckpt.get("G", ckpt.get("generator", ckpt))
    if not isinstance(state, dict) or not state:
        raise ValueError(f"no generator state in {path}")
    return state


def blend(states: list[dict], weights: list[float], ref: dict) -> dict:
    """Weighted float64 mean of floating tensors; integer buffers from ref (e6)."""
    if len(states) != len(weights):
        raise ValueError("states/weights length mismatch")
    keys = set(states[0])
    for s in states[1:]:
        if set(s) != keys:
            raise ValueError("generator state keys differ between checkpoints")
    if set(ref) != keys:
        raise ValueError("reference (e6) state keys differ")
    out = {}
    for key in states[0]:
        tensors = [s[key] for s in states]
        if tensors[0].is_floating_point():
            acc = torch.zeros(tensors[0].shape, dtype=torch.float64)
            for t, w in zip(tensors, weights):
                acc.add_(t.to(torch.float64), alpha=w)
            out[key] = acc.to(dtype=tensors[0].dtype)
        else:
            # Integer/bool buffers never affect eval(); copy from e6 (ref).
            out[key] = ref[key].clone()
    return out


def write_blend(path: Path, state: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    torch.save(state, str(path))
    print(f"[BLEND] {path} sha256={sha256(path)}")


def cmd_blends(args: argparse.Namespace) -> int:
    e2_path = Path(args.e2)
    e6_path = Path(args.e6)
    if sha256(e2_path) != E2_SHA:
        raise SystemExit(f"e2 SHA mismatch: {sha256(e2_path)} != {E2_SHA}")
    if sha256(e6_path) != E6_SHA:
        raise SystemExit(f"e6 SHA mismatch: {sha256(e6_path)} != {E6_SHA}")
    e2 = load_g(e2_path)
    e6 = load_g(e6_path)
    out = Path(args.out_dir)

    # Primary, decision-bearing: alpha is the weight on e6.
    for alpha, name in ((0.5, "a050"), (0.25, "a025"), (0.75, "a075")):
        write_blend(out / f"g_e2e6_{name}.pt",
                    blend([e2, e6], [1.0 - alpha, alpha], e6))

    # Descriptive only: uniform mean of e2..e6 (e1 excluded: p99 127 outlier).
    dir_e = e6_path.parent
    paths = [dir_e / f"checkpoint_epoch{k}.pt" for k in range(2, 7)]
    for p in paths:
        if not p.is_file():
            raise SystemExit(f"missing uniform-mean input: {p}")
    states = [load_g(p) for p in paths]
    write_blend(out / "g_e2_e6_uniform_mean.pt",
                blend(states, [1.0 / len(states)] * len(states), states[-1]))
    return 0


def _aggregate(doc: dict) -> dict:
    return doc.get("aggregate", doc)


def _merge_pred_total(per_image_path: str | None) -> float | None:
    if not per_image_path or not Path(per_image_path).is_file():
        return None
    total = 0
    with Path(per_image_path).open() as fh:
        for line in fh:
            if line.strip():
                total += int(json.loads(line).get("merge_pred", 0))
    return float(total)


def cmd_check_control(args: argparse.Namespace) -> int:
    fresh = json.loads(Path(args.control).read_text())
    ref = json.loads(Path(args.reference).read_text())
    fa, ra = _aggregate(fresh), _aggregate(ref)
    deltas = {}
    passed = True
    for key in CONTROL_KEYS:
        fv = float(fa[key])
        rv = float(ra[key])
        d = fv - rv
        ok = abs(d) <= CONTROL_TOL
        passed = passed and ok
        deltas[key] = {"fresh": fv, "reference": rv, "delta": d, "within_1e-9": ok}

    extra = {}
    for key in ("total_pred_objects", "total_gt_objects", "mean_pred_count"):
        if key in fa and key in ra:
            extra[key] = {"fresh": fa[key], "reference": ra[key],
                          "delta": fa[key] - ra[key]}
    merge_fresh = _merge_pred_total(fresh.get("per_image_out"))
    merge_ref = _merge_pred_total(ref.get("per_image_out"))
    extra["merge_pred_total"] = {"fresh": merge_fresh, "reference": merge_ref,
                                 "delta": (None if merge_fresh is None or merge_ref is None
                                           else merge_fresh - merge_ref)}

    report = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "control_json": str(Path(args.control).resolve()),
        "control_sha256": sha256(Path(args.control)),
        "reference_json": str(Path(args.reference).resolve()),
        "reference_sha256": sha256(Path(args.reference)),
        "tolerance": CONTROL_TOL,
        "keys": list(CONTROL_KEYS),
        "deltas": deltas,
        "extra": extra,
        "match": passed,
    }
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report["deltas"], indent=2))
    print(f"[CONTROL] match={passed} -> {out}")
    return 0 if passed else 1


def _gate_row(agg: dict) -> dict:
    rows = {}
    all_pass = True
    for key, spec in GATE.items():
        value = float(agg[key])
        op = spec["op"]
        thr = float(spec["threshold"])
        if op == ">=":
            ok = value >= thr
        elif op == "<=":
            ok = value <= thr
        elif op == "==":
            ok = value == thr
        else:
            raise ValueError(op)
        all_pass = all_pass and ok
        rows[key] = {"value": value, "op": op, "threshold": thr, "pass": ok}
    return {"metrics": rows, "all_pass": all_pass}


def cmd_summarize(args: argparse.Namespace) -> int:
    def load(path: str) -> dict:
        return json.loads(Path(path).read_text())

    control = load(args.control)
    primary = load(args.primary)
    control_match = None
    if args.control_match and Path(args.control_match).is_file():
        control_match = load(args.control_match)

    primary_agg = _aggregate(primary)
    gate = _gate_row(primary_agg)
    passed = bool(gate["all_pass"])

    artifacts = {}
    paths = [args.control, args.primary]
    if args.control_match and Path(args.control_match).is_file():
        paths.append(args.control_match)
    paths.extend(args.descriptive or [])
    for p in paths:
        pp = Path(p)
        if pp.is_file():
            artifacts[str(pp)] = sha256(pp)
    for blend in (args.blend_dir and sorted(Path(args.blend_dir).glob("g_*.pt")) or []):
        artifacts[str(blend)] = sha256(blend)

    def extra_metrics(doc: dict) -> dict:
        agg = _aggregate(doc)
        return {
            "total_pred_objects": agg.get("total_pred_objects"),
            "mean_pred_count": agg.get("mean_pred_count"),
            "merge_pred_total": _merge_pred_total(doc.get("per_image_out")),
            "mean_location_F1": agg.get("mean_location_F1"),
            "mean_merge_rate": agg.get("mean_merge_rate"),
            "mean_split_rate": agg.get("mean_split_rate"),
        }

    result = {
        "task": "S3-013",
        "screen": "M2c 0-GPU weight-space interpolation",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "started_at": args.started_at,
        "finished_at": args.finished_at,
        "wall_seconds": args.wall_seconds,
        "wall_minutes": round(args.wall_seconds / 60.0, 2),
        "time_cap_minutes_control_primary": 90,
        "gate_version": "v2",
        "gate_sha256": "15497d67aaf61d6e96f301cb27592eaf9af519fb897cbf087fb9052662ba2702",
        "gate": gate,
        "inputs": {
            "e2": {"path": str(E2), "sha256": E2_SHA},
            "e6": {"path": str(E6), "sha256": E6_SHA},
        },
        "blend_rule": {
            "primary": "G = 0.5*G_e2 + 0.5*G_e6, elementwise float64 then cast to e6 dtype; integer buffers copied from e6; bare G state dict",
            "descriptive": "alpha=0.25/0.75 weight on e6; uniform mean of e2..e6; same dtype/buffer rule",
            "only_G": True,
        },
        "control_match": {
            "pass": None if control_match is None else control_match.get("match"),
            "report": str(Path(args.control_match).resolve()) if args.control_match else None,
            "deltas": None if control_match is None else control_match.get("deltas"),
            "reference": str(Path(args.reference).resolve()),
            "reference_sha256": sha256(Path(args.reference)),
        },
        "primary": {
            "path": str(Path(args.primary).resolve()),
            "sha256": sha256(Path(args.primary)),
            "metrics": {k: float(primary_agg[k]) for k in GATE},
            "detail": extra_metrics(primary),
        },
        "control": {
            "path": str(Path(args.control).resolve()),
            "sha256": sha256(Path(args.control)),
            "detail": extra_metrics(control),
        },
        "descriptive": [
            {"path": str(Path(p).resolve()), "sha256": sha256(Path(p)),
             "detail": extra_metrics(load(p))}
            for p in (args.descriptive or [])
        ],
        "verdict": "SCREEN_PASS" if passed and (control_match is None or control_match.get("match")) else "SCREEN_FAIL",
        "verdict_rule": "SCREEN_PASS iff control reproduces stored e6 exactly and primary alpha=0.5 passes every gate v2 threshold; else SCREEN_FAIL",
        "next_action": (
            "Log PROMOTE_CANDIDATE_SCREEN; independent confirmation required; do not launch GPU M2c."
            if passed else
            "GPU M2c is authorized by H7; do not launch it from this screen."
        ),
        "artifacts_sha256": artifacts,
    }
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps({"verdict": result["verdict"], "gate": gate["metrics"],
                      "out": str(out)}, indent=2))
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)

    b = sub.add_parser("blends")
    b.add_argument("--e2", default=str(E2))
    b.add_argument("--e6", default=str(E6))
    b.add_argument("--out-dir", default="docs/research/m2c/checkpoints")
    b.set_defaults(func=cmd_blends)

    c = sub.add_parser("check-control")
    c.add_argument("--control", required=True)
    c.add_argument("--reference", default="docs/research/m2b/m2b_e6_fullprior_val1024.json")
    c.add_argument("--out", default="docs/research/m2c/control_match.json")
    c.set_defaults(func=cmd_check_control)

    s = sub.add_parser("summarize")
    s.add_argument("--control", required=True)
    s.add_argument("--control-match", default="docs/research/m2c/control_match.json")
    s.add_argument("--reference", default="docs/research/m2b/m2b_e6_fullprior_val1024.json")
    s.add_argument("--primary", required=True)
    s.add_argument("--descriptive", nargs="*", default=[])
    s.add_argument("--blend-dir", default="docs/research/m2c/checkpoints")
    s.add_argument("--started-at", required=True)
    s.add_argument("--finished-at", required=True)
    s.add_argument("--wall-seconds", type=float, required=True)
    s.add_argument("--out", default="docs/research/m2c/screen_result.json")
    s.set_defaults(func=cmd_summarize)

    args = ap.parse_args()
    os.chdir(REPO)
    return int(args.func(args))


if __name__ == "__main__":
    sys.exit(main())
