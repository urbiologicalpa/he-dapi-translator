#!/usr/bin/env python3
"""Precompute H&E StarDist nuclei masks as a training prior.

The forward generator over-predicts nuclei in lower-density patches.  The H&E
input contains a stronger nuclei prior: StarDist 2D_versatile_he at a low
threshold gives val63 micro F1 ~0.20 and count-density r ~0.97 on real DAPI.
This script distills that prior into a compact H5 so the next fine-tune can use
it as an auxiliary target without running StarDist in the training loop.

Output patch equals the training center crop (default 512), matching
``PairedHEMITDataset``.  Supports resuming after a StarDist/ClipperLib abort.
``--verify-only`` checks an existing output without importing StarDist.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import h5py
import numpy as np

DETECTOR = "stardist_2D_versatile_he"


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _scan_masks(dataset) -> tuple[int, list[int]]:
    non_empty = 0
    empty: list[int] = []
    for index in range(int(dataset.shape[0])):
        if bool(np.any(dataset[index])):
            non_empty += 1
        else:
            empty.append(index)
    return non_empty, empty


def verify_prior(
    src: Path | None,
    out: Path,
    patch: int,
    expected_rows: int | None = None,
) -> dict:
    out = Path(out)
    if not out.exists():
        raise ValueError(f"missing output H5: {out}")
    if expected_rows is not None and int(expected_rows) <= 0:
        raise ValueError(f"expected rows must be positive, got {expected_rows}")
    with h5py.File(out, "r") as dst:
        if "he_nuclei" not in dst:
            raise ValueError(f"{out} lacks 'he_nuclei'")
        dataset = dst["he_nuclei"]
        if dataset.ndim != 3 or tuple(dataset.shape[1:]) != (patch, patch):
            raise ValueError(
                f"output shape {tuple(dataset.shape)} does not match "
                f"(rows, {patch}, {patch})"
            )
        rows = int(dataset.shape[0])
        if rows == 0:
            raise ValueError(f"{out} has zero rows")
        if expected_rows is not None and rows != int(expected_rows):
            raise ValueError(f"expected {expected_rows} rows, found {rows}")
        source_rows = None
        if src is not None:
            src = Path(src)
            if not src.exists():
                raise ValueError(f"missing source H5: {src}")
            with h5py.File(src, "r") as source:
                if "he" not in source:
                    raise ValueError(f"{src} lacks 'he'")
                source_rows = int(source["he"].shape[0])
            if rows != source_rows:
                raise ValueError(
                    f"row mismatch: source {source_rows}, output {rows}"
                )
        non_empty, empty = _scan_masks(dataset)
    if non_empty == 0:
        raise ValueError(f"{out} has no non-empty masks")
    return {
        "source_rows": source_rows,
        "actual_rows": rows,
        "patch": int(patch),
        "non_empty": non_empty,
        "non_empty_rate": non_empty / rows,
        "empty_indices": empty,
    }


def _write_manifest(path: Path | None, payload: dict) -> None:
    if path is None:
        return
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2) + "\n")


def _command() -> str:
    return " ".join([sys.executable, *sys.argv])


def build(args: argparse.Namespace) -> dict:
    src = Path(args.src)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    failed: list[int] = []
    with h5py.File(src, "r") as handle:
        if "he" not in handle:
            raise SystemExit(f"{src} lacks 'he'")
        n = int(handle["he"].shape[0])
        if args.expected_rows is not None and n != args.expected_rows:
            raise SystemExit(
                f"expected {args.expected_rows} source rows, found {n}"
            )
        end = min(n, args.end) if args.end is not None else n
        mode = "r+" if out.exists() else "w"
        with h5py.File(out, mode) as dst:
            if "he_nuclei" not in dst:
                dst.create_dataset(
                    "he_nuclei", (n, args.patch, args.patch), dtype="uint8",
                    chunks=(1, args.patch, args.patch),
                    compression=args.compression, compression_opts=4,
                )
            else:
                shape = tuple(dst["he_nuclei"].shape)
                if shape != (n, args.patch, args.patch):
                    raise SystemExit(
                        f"existing output shape {shape} incompatible with "
                        f"{(n, args.patch, args.patch)}; remove {out} to rebuild"
                    )
            from src.models.eval_nuclear import safe_segment_nuclei_he

            for i in range(args.start, end):
                if i in args.skip:
                    print(f"[SKIP] {i}", flush=True)
                    continue
                he = handle["he"][i]
                h, w = he.shape[:2]
                y0, x0 = (h - args.patch) // 2, (w - args.patch) // 2
                crop = he[y0:y0 + args.patch, x0:x0 + args.patch]
                try:
                    labels = safe_segment_nuclei_he(crop, prob_thresh=args.prob_thresh)
                    mask = (labels > 0).astype(np.uint8) * 255
                except Exception as exc:
                    failed.append(i)
                    print(f"[FAIL] {i}: {exc}", flush=True)
                    mask = np.zeros((args.patch, args.patch), dtype=np.uint8)
                dst["he_nuclei"][i] = mask
                dst.flush()
                out.with_suffix(".progress").write_text(str(i))
                if (i + 1) % 50 == 0 or i + 1 == end:
                    print(f"[MASKS] {i + 1}/{n}", flush=True)
            dst.attrs["source"] = str(src)
            dst.attrs["patch"] = args.patch
            dst.attrs["prob_thresh"] = args.prob_thresh
            dst.attrs["detector"] = DETECTOR
            non_empty, empty = _scan_masks(dst["he_nuclei"])
    payload = {
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "command": _command(),
        "source_path": str(src),
        "source_sha256": _sha256(src),
        "output_path": str(out),
        "output_sha256": _sha256(out),
        "expected_rows": args.expected_rows,
        "source_rows": n,
        "actual_rows": n,
        "patch": args.patch,
        "prob_thresh": args.prob_thresh,
        "detector": DETECTOR,
        "non_empty": non_empty,
        "non_empty_rate": non_empty / n,
        "failed_indices": sorted(failed),
        "empty_indices": empty,
    }
    _write_manifest(args.manifest_out, payload)
    return payload


def verify(args: argparse.Namespace) -> dict:
    try:
        stats = verify_prior(
            Path(args.src), Path(args.out), args.patch, args.expected_rows
        )
    except ValueError as exc:
        print(f"[VERIFY-FAIL] {exc}", file=sys.stderr, flush=True)
        raise SystemExit(1)
    payload = {
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "mode": "verify-only",
        "command": _command(),
        "source_path": str(Path(args.src)),
        "source_sha256": _sha256(Path(args.src)),
        "output_path": str(Path(args.out)),
        "output_sha256": _sha256(Path(args.out)),
        "expected_rows": args.expected_rows,
        **stats,
        "patch": args.patch,
        "prob_thresh": args.prob_thresh,
        "detector": DETECTOR,
    }
    print(json.dumps(payload, indent=2), flush=True)
    print(f"[VERIFY-OK] {args.out}", flush=True)
    return payload


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--src", default="data/processed/hemit_train_1024.h5")
    ap.add_argument("--out", default="data/processed/hemit_train_he_nuclei_512.h5")
    ap.add_argument("--patch", type=int, default=512)
    ap.add_argument("--prob-thresh", type=float, default=0.05)
    ap.add_argument("--start", type=int, default=0)
    ap.add_argument("--end", type=int, default=None)
    ap.add_argument("--skip", type=int, nargs="*", default=[])
    ap.add_argument("--compression", default="gzip")
    ap.add_argument("--expected-rows", type=int, default=None)
    ap.add_argument("--manifest-out", default=None)
    ap.add_argument("--verify-only", action="store_true")
    args = ap.parse_args()

    if args.verify_only:
        verify(args)
        return
    payload = build(args)
    print(json.dumps(
        {
            "source": payload["source_path"],
            "output": payload["output_path"],
            "actual_rows": payload["actual_rows"],
            "non_empty_rate": payload["non_empty_rate"],
            "failed_indices": payload["failed_indices"],
            "output_sha256": payload["output_sha256"],
        },
        indent=2,
    ))
    print(f"[OK] {args.out} [{args.start}:{args.end or payload['actual_rows']}]",
          flush=True)


if __name__ == "__main__":
    main()
