#!/usr/bin/env python3
"""Build a translation-registered HEMIT H5.

The H&E input is kept unchanged.  The mIHC label (all three channels) and the
derived DAPI channel are shifted so DAPI aligns to H&E.  Shifts are estimated
per source group with phase correlation on a small sample, then applied as one
rigid translation per group.  Groups that cannot be aligned (post-shift NCC
below ``--min-post-ncc``) fail closed unless explicitly dropped.

This is a translation-only repair.  It does not model rotation, scale, or tissue
deformation.  Run ``scripts/research/audit_registration.py`` first and keep its
artifact as the pre-repair evidence.

Examples:
  python -m scripts.data.register_hemit_h5 --split val --patch-size 1024
  python -m scripts.data.register_hemit_h5 --split train --patch-size 512 \
    --drop-groups '[15769,56500]' '[15379,58805]'
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path

import h5py
import numpy as np
from scipy import ndimage as ndi
from skimage.color import rgb2hed

from src.research.registration import (
    estimate_translation,
    normalize_for_correlation,
    registration_row,
)


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _ncc(a: np.ndarray, b: np.ndarray) -> float:
    a = np.asarray(a, dtype=np.float64)
    b = np.asarray(b, dtype=np.float64)
    a = a - a.mean()
    b = b - b.mean()
    den = float(np.sqrt((a * a).sum()) * np.sqrt((b * b).sum()))
    if not np.isfinite(den) or den < 1e-12:
        return 0.0
    return float((a * b).sum() / den)


def _group_id(name: str) -> str:
    match = re.match(r"(\[[^\]]+\])", name)
    if match:
        return match.group(1)
    if "_patch_" in name:
        return name.split("_patch_", 1)[0]
    return name


def _files(provenance_root: Path, split: str) -> list[Path]:
    files = sorted((provenance_root / split / "input").glob("*.tif"))
    if not files:
        raise FileNotFoundError(f"no TIFFs under {provenance_root / split / 'input'}")
    return files


def _shift_mixture(mihc: np.ndarray, shift: np.ndarray) -> np.ndarray:
    """Shift every mIHC channel by the same translation."""
    out = np.empty_like(mihc)
    for channel in range(mihc.shape[-1]):
        out[..., channel] = ndi.shift(
            mihc[..., channel].astype(np.float32),
            shift,
            order=1,
            mode="constant",
            cval=0,
        ).clip(0, 255).astype(mihc.dtype)
    return out


def _post_shift_ncc(
    he: np.ndarray, mihc: np.ndarray, shift: np.ndarray, scale: float
) -> float:
    hematoxylin = rgb2hed(he.astype(np.float32) / 255.0)[..., 0]
    dapi = mihc[..., 2].astype(np.float32) / 255.0
    if scale != 1.0:
        hematoxylin = ndi.zoom(hematoxylin, scale, order=1)
        dapi = ndi.zoom(dapi, scale, order=1)
    aligned = ndi.shift(dapi, shift * scale, order=1, mode="constant", cval=0)
    return _ncc(
        normalize_for_correlation(hematoxylin),
        normalize_for_correlation(aligned),
    )


def _select_shift(
    group_shift: np.ndarray,
    patch_shift: np.ndarray,
    ncc_zero: float,
    ncc_patch: float,
    *,
    min_patch_gain: float,
    max_patch_shift: float,
) -> tuple[np.ndarray, str]:
    if (
        ncc_patch - ncc_zero >= min_patch_gain
        and float(np.linalg.norm(patch_shift)) <= max_patch_shift
    ):
        return patch_shift, "patch"
    return group_shift, "group"


def _group_plan(
    handle: h5py.File,
    files: list[Path],
    group_indices: dict[str, list[int]],
    *,
    sample_per_group: int,
    scale: float,
) -> dict[str, dict]:
    plan = {}
    for group, indices in sorted(group_indices.items()):
        sample = indices[:sample_per_group]
        shifts = []
        for index in sample:
            he = handle["he"][index]
            dapi = handle["mihc"][index, ..., 2]
            hematoxylin = rgb2hed(he.astype(np.float32) / 255.0)[..., 0]
            shifts.append(
                estimate_translation(
                    hematoxylin,
                    dapi.astype(np.float32) / 255.0,
                    scale=scale,
                )
            )
        shifts_array = np.asarray(shifts, dtype=float)
        group_shift = np.median(shifts_array, axis=0)
        post = [
            _post_shift_ncc(
                handle["he"][index],
                handle["mihc"][index],
                group_shift,
                scale,
            )
            for index in sample
        ]
        plan[group] = {
            "n_patches": len(indices),
            "n_sampled": len(sample),
            "shift_dy_dx": [float(v) for v in group_shift],
            "shift_magnitude_px": float(np.linalg.norm(group_shift)),
            "sample_shift_median_px": float(
                np.median(np.linalg.norm(shifts_array, axis=1))
            ),
            "sample_shift_std_px": [
                float(v) for v in shifts_array.std(axis=0)
            ],
            "post_shift_ncc_median": float(np.median(post)),
            "post_shift_ncc_min": float(np.min(post)),
        }
    return plan


def build(
    *,
    src: Path,
    out: Path,
    split: str,
    provenance_root: Path,
    patch_size: int,
    drop_groups: set[str],
    sample_per_group: int,
    min_post_ncc: float,
    shift_mode: str,
    min_patch_gain: float,
    max_patch_shift: float,
    overwrite: bool,
    limit: int | None,
    compression: str,
    compression_level: int,
    dry_run: bool,
) -> dict:
    files = _files(provenance_root, split)
    with h5py.File(src, "r") as handle:
        n = int(handle["he"].shape[0])
        if len(files) != n:
            raise ValueError(
                f"{src} has {n} rows but provenance has {len(files)} files"
            )
        group_indices: dict[str, list[int]] = {}
        for index, path in enumerate(files):
            group_indices.setdefault(_group_id(path.name), []).append(index)
        missing = drop_groups - set(group_indices)
        if missing:
            raise ValueError(f"drop groups not found: {sorted(missing)}")
        scale = 0.5 if patch_size <= 512 else 0.25
        plan = _group_plan(
            handle,
            files,
            {g: idx for g, idx in group_indices.items() if g not in drop_groups},
            sample_per_group=sample_per_group,
            scale=scale,
        )
        bad = {
            group: row
            for group, row in plan.items()
            if row["post_shift_ncc_median"] < min_post_ncc
        }
        if bad:
            raise SystemExit(
                "groups below post-shift NCC threshold "
                f"{min_post_ncc}: {json.dumps(bad, indent=2)}"
            )
        selected = [
            index
            for group, indices in sorted(group_indices.items())
            if group not in drop_groups
            for index in indices
        ]
        if limit:
            selected = selected[:limit]
        manifest = {
            "created_utc": datetime.now(timezone.utc).isoformat(),
            "split": split,
            "patch_size": patch_size,
            "source_h5": str(src),
            "source_h5_sha256": _sha256(src),
            "out_h5": str(out),
            "drop_groups": sorted(drop_groups),
            "sample_per_group": sample_per_group,
            "min_post_ncc": min_post_ncc,
            "shift_mode": shift_mode,
            "min_patch_gain": min_patch_gain,
            "max_patch_shift": max_patch_shift,
            "scale": scale,
            "n_source": n,
            "n_selected": len(selected),
            "dropped_patches": sum(
                len(group_indices[g]) for g in drop_groups
            ),
            "groups": plan,
        }
        if dry_run:
            manifest["dry_run"] = True
            manifest["out_h5_sha256"] = None
            return manifest

        if out.exists() and not overwrite:
            raise SystemExit(f"{out} exists; pass --overwrite")
        out.parent.mkdir(parents=True, exist_ok=True)
        tmp = out.with_name(out.name + ".tmp")
        opts = {"compression": compression}
        if compression == "gzip":
            opts["compression_opts"] = compression_level
        shifts_path = out.with_name(out.stem + ".shifts.jsonl")
        shift_rows = []
        patch_chosen = 0
        with h5py.File(tmp, "w") as dst, shifts_path.open("w") as shift_sink:
            dst.create_dataset(
                "he", (len(selected), patch_size, patch_size, 3), dtype="uint8",
                chunks=(1, patch_size, patch_size, 3), **opts,
            )
            dst.create_dataset(
                "mihc", (len(selected), patch_size, patch_size, 3), dtype="uint8",
                chunks=(1, patch_size, patch_size, 3), **opts,
            )
            dst.create_dataset(
                "dapi", (len(selected), patch_size, patch_size), dtype="uint8",
                chunks=(1, patch_size, patch_size), **opts,
            )
            for position, index in enumerate(selected):
                group = _group_id(files[index].name)
                group_shift = np.asarray(plan[group]["shift_dy_dx"], dtype=float)
                he = handle["he"][index]
                mihc_in = handle["mihc"][index]
                chosen = group_shift
                chosen_by = "group"
                ncc_zero = None
                ncc_patch = None
                patch_shift = None
                if shift_mode == "per_patch":
                    measured = registration_row(he, mihc_in[..., 2], scale=scale)
                    patch_shift = np.asarray(measured["shift_dy_dx"], dtype=float)
                    ncc_zero = float(
                        _post_shift_ncc(he, mihc_in, np.zeros(2), scale)
                    )
                    ncc_patch = float(
                        _post_shift_ncc(he, mihc_in, patch_shift, scale)
                    )
                    chosen, chosen_by = _select_shift(
                        group_shift,
                        patch_shift,
                        ncc_zero,
                        ncc_patch,
                        min_patch_gain=min_patch_gain,
                        max_patch_shift=max_patch_shift,
                    )
                    if chosen_by == "patch":
                        patch_chosen += 1
                ncc_chosen = _post_shift_ncc(he, mihc_in, chosen, scale)
                row = {
                    "position": position,
                    "source_index": index,
                    "source_file": files[index].name,
                    "group_id": group,
                    "chosen_shift_dy_dx": [float(v) for v in chosen],
                    "chosen_by": chosen_by,
                    "group_shift_dy_dx": [float(v) for v in group_shift],
                    "patch_shift_dy_dx": (
                        [float(v) for v in patch_shift]
                        if patch_shift is not None else None
                    ),
                    "shift_magnitude_px": float(np.linalg.norm(chosen)),
                    "ncc_zero": ncc_zero,
                    "ncc_patch": ncc_patch,
                    "ncc_chosen": float(ncc_chosen),
                }
                shift_rows.append(row)
                shift_sink.write(json.dumps(row) + "\n")
                mihc = _shift_mixture(mihc_in, chosen)
                dst["he"][position] = he
                dst["mihc"][position] = mihc
                dst["dapi"][position] = mihc[..., 2]
                if (position + 1) % 100 == 0 or position + 1 == len(selected):
                    dst.flush()
                    print(
                        f"[REGISTER] {split}/{patch_size} "
                        f"{position + 1}/{len(selected)}",
                        flush=True,
                    )
            ncc_values = np.asarray([row["ncc_chosen"] for row in shift_rows])
            mags = np.asarray([row["shift_magnitude_px"] for row in shift_rows])
            manifest["patch_shifts_jsonl"] = str(shifts_path)
            manifest["patch_shift_stats"] = {
                "n": len(shift_rows),
                "chosen_by_patch": patch_chosen,
                "chosen_by_group": len(shift_rows) - patch_chosen,
                "chosen_shift_median_px": float(np.median(mags)),
                "ncc_chosen_median": float(np.median(ncc_values)),
                "ncc_chosen_min": float(np.min(ncc_values)),
                "ncc_chosen_frac_lt_0.2": float((ncc_values < 0.2).mean()),
            }
            dst.attrs["patch_size"] = patch_size
            dst.attrs["num_pairs"] = len(selected)
            dst.attrs["source"] = "HEMIT"
            dst.attrs["channel_order"] = "panCK,CD3,DAPI"
            dst.attrs["dapi_channel"] = 2
            dst.attrs["registration"] = f"{shift_mode}_phase_correlation"
            dst.attrs["registration_source_h5"] = str(src)
            dst.attrs["registration_source_sha256"] = manifest["source_h5_sha256"]
            dst.attrs["registration_drop_groups"] = json.dumps(sorted(drop_groups))
            dst.attrs["registration_group_shifts"] = json.dumps(plan)
            dst.attrs["registration_min_post_ncc"] = min_post_ncc
            dst.attrs["registration_min_patch_gain"] = min_patch_gain
            dst.attrs["registration_max_patch_shift"] = max_patch_shift
            dst.attrs["registration_shifts_jsonl"] = str(shifts_path)
        tmp.replace(out)
        manifest["out_h5_sha256"] = _sha256(out)
        return manifest


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--split", choices=["train", "val", "test"], required=True)
    ap.add_argument("--patch-size", type=int, choices=[256, 512, 1024], default=512)
    ap.add_argument("--src", default=None)
    ap.add_argument("--out", default=None)
    ap.add_argument("--provenance-root", default="data/raw/hemit/extracted")
    ap.add_argument("--drop-groups", nargs="*", default=[])
    ap.add_argument("--sample-per-group", type=int, default=10)
    ap.add_argument("--min-post-ncc", type=float, default=0.2)
    ap.add_argument("--shift-mode", choices=["group", "per_patch"], default="per_patch")
    ap.add_argument("--min-patch-gain", type=float, default=0.02)
    ap.add_argument("--max-patch-shift", type=float, default=64.0)
    ap.add_argument("--limit", type=int, default=None)
    ap.add_argument("--overwrite", action="store_true")
    ap.add_argument("--compression", choices=["lzf", "gzip"], default="gzip")
    ap.add_argument("--compression-level", type=int, default=4)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument(
        "--manifest",
        default=None,
        help="default: docs/research/registration_manifests/"
             "hemit_<split>_registered_<patch>.json",
    )
    args = ap.parse_args()

    src = Path(
        args.src or f"data/processed/hemit_{args.split}_{args.patch_size}.h5"
    )
    out = Path(
        args.out
        or f"data/processed/hemit_{args.split}_registered_{args.patch_size}.h5"
    )
    manifest_path = Path(
        args.manifest
        or "docs/research/registration_manifests/"
           f"hemit_{args.split}_registered_{args.patch_size}.json"
    )
    manifest = build(
        src=src,
        out=out,
        split=args.split,
        provenance_root=Path(args.provenance_root),
        patch_size=args.patch_size,
        drop_groups=set(args.drop_groups),
        sample_per_group=args.sample_per_group,
        min_post_ncc=args.min_post_ncc,
        shift_mode=args.shift_mode,
        min_patch_gain=args.min_patch_gain,
        max_patch_shift=args.max_patch_shift,
        overwrite=args.overwrite,
        limit=args.limit,
        compression=args.compression,
        compression_level=args.compression_level,
        dry_run=args.dry_run,
    )
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n")
    print(json.dumps(
        {
            "split": manifest["split"],
            "patch_size": manifest["patch_size"],
            "n_source": manifest["n_source"],
            "n_selected": manifest["n_selected"],
            "dropped_patches": manifest["dropped_patches"],
            "out_h5": manifest["out_h5"],
            "out_h5_sha256": manifest["out_h5_sha256"],
            "groups_below_ncc": [
                g for g, row in manifest["groups"].items()
                if row["post_shift_ncc_median"] < manifest["min_post_ncc"]
            ],
        },
        indent=2,
    ))
    print(f"[MANIFEST] {manifest_path}")


if __name__ == "__main__":
    main()
