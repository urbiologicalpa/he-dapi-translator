#!/usr/bin/env python3
"""Audit H&E/DAPI registration in a paired HEMIT H5.

Writes a JSON summary plus a per-patch JSONL so every split decision can be
traced to measured shifts and NCC values.  No GPU, no training, no test945.

Examples:
  uv run python -m scripts.research.audit_registration --split val --num 120 --stride 5
  uv run python -m scripts.research.audit_registration --split train --num 300 --stride 12
"""
from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

from src.research.registration import (
    group_summary,
    h5_sha256,
    iter_h5_rows,
    summarize,
)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--h5", default=None, help="default: hemit_<split>_1024.h5")
    ap.add_argument("--split", choices=["train", "val", "test"], default="val")
    ap.add_argument("--provenance-root", default="data/raw/hemit/extracted")
    ap.add_argument("--num", type=int, default=120)
    ap.add_argument("--stride", type=int, default=5)
    ap.add_argument("--dapi-channel", type=int, default=2)
    ap.add_argument("--scale", type=float, default=0.5)
    ap.add_argument("--out", default=None)
    ap.add_argument("--jsonl", default=None)
    args = ap.parse_args()

    h5 = Path(args.h5 or f"data/processed/hemit_{args.split}_1024.h5")
    out = Path(
        args.out
        or f"docs/research/artifacts/registration_{args.split}_{args.num}_{args.stride}.json"
    )
    jsonl = Path(
        args.jsonl
        or f"docs/research/artifacts/registration_{args.split}_{args.num}_{args.stride}.jsonl"
    )
    rows = iter_h5_rows(
        h5,
        split=args.split,
        provenance_root=args.provenance_root,
        num=args.num,
        stride=args.stride,
        dapi_channel=args.dapi_channel,
        scale=args.scale,
    )
    result = {
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "h5": str(h5),
        "h5_sha256": h5_sha256(h5),
        "split": args.split,
        "num_requested": args.num,
        "stride": args.stride,
        "scale": args.scale,
        "dapi_channel": args.dapi_channel,
        "aggregate": summarize(rows),
        "groups": group_summary(rows),
        "rows": rows,
    }
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, indent=2) + "\n")
    jsonl.parent.mkdir(parents=True, exist_ok=True)
    with jsonl.open("w") as handle:
        for row in rows:
            handle.write(json.dumps(row) + "\n")
    print(json.dumps(result["aggregate"], indent=2))
    print(f"[SAVED] {out}")
    print(f"[SAVED] {jsonl}")


if __name__ == "__main__":
    main()
