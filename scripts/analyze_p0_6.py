"""P0.6 failure map: stratify P0.5 per-image rows and build a small atlas.

Read-only analysis of val outputs. It never reads the test split.
"""
from __future__ import annotations

import argparse
import json
from collections import defaultdict
from pathlib import Path

import h5py
import numpy as np
from PIL import Image, ImageDraw
from skimage.filters import threshold_otsu

from src.models.eval_nuclear import (
    _as_display_rgb,
    _overlay_labels,
    _predict,
    segment_nuclei_he,
    segment_nuclei_stardist,
)
from src.models.eval_offline import _load_generator


def _load_rows(path: str) -> list[dict]:
    return [json.loads(line) for line in Path(path).read_text().splitlines() if line]


def _quartile(values: list[float]) -> tuple[float, float]:
    arr = np.asarray(values, dtype=np.float64)
    return float(np.percentile(arr, 25)), float(np.percentile(arr, 75))


def _label(value: float, lo: float, hi: float) -> str:
    if value <= lo:
        return "low"
    if value >= hi:
        return "high"
    return "mid"


def _aggregate(rows: list[dict], metrics: tuple[str, ...]) -> dict:
    out = {"n": len(rows)}
    for name in metrics:
        vals = [
            float(row[name]) for row in rows
            if row.get(name) is not None and np.isfinite(row[name])
        ]
        out[name] = float(np.mean(vals)) if vals else None
    return out


def _strata(rows: list[dict], key: str, metrics: tuple[str, ...]) -> dict:
    grouped: dict[str, list[dict]] = defaultdict(list)
    for row in rows:
        grouped[str(row[key])].append(row)
    return {name: _aggregate(group, metrics) for name, group in sorted(grouped.items())}


def _quantile_strata(rows: list[dict], field: str, metrics: tuple[str, ...]) -> dict:
    values = [float(row[field]) for row in rows if row.get(field) is not None]
    lo, hi = _quartile(values)
    grouped: dict[str, list[dict]] = {"low": [], "mid": [], "high": []}
    for row in rows:
        value = row.get(field)
        if value is None:
            continue
        grouped[_label(float(value), lo, hi)].append(row)
    return {
        "quartile_25": lo,
        "quartile_75": hi,
        "bins": {
            name: _aggregate(group, metrics)
            for name, group in grouped.items() if group
        },
    }


def _enrich(rows: list[dict], h5_path: str, direction: str) -> None:
    with h5py.File(h5_path, "r") as handle:
        for row in rows:
            index = int(row["index"])
            he = handle["he"][index]
            dapi = handle["mihc"][index, ..., 2]
            row["he_mean"] = float(np.mean(he))
            row["he_p95"] = float(np.percentile(he, 95))
            flat = dapi.astype(np.float32)
            if flat.size and float(flat.max()) > float(flat.min()):
                mask = flat > threshold_otsu(flat)
                fraction = float(np.mean(mask))
            else:
                fraction = 0.0
            row["dapi_foreground_fraction"] = fraction
            count = (
                row.get("gt_count")
                if direction == "he2dapi" else row.get("input_nuclei_count")
            )
            row["nucleus_area_proxy_px"] = (
                fraction * flat.size / count if count else None
            )


def _flags(direction: str, row: dict) -> dict:
    if direction == "he2dapi":
        return {
            "dark_output": bool(row["blank_output"] or row["pred_p99"] < 10),
            "registration_shift": bool(row["registration_flag"]),
            "blurred_or_merged": bool(row["merge_rate"] >= 0.15),
            "background_invention": bool(
                row.get("count_ratio") is not None
                and row.get("count_ratio") >= 1.5
                and row.get("gt_count", 0) <= 200
            ),
        }
    return {
        "nuclear_displacement": bool(
            row.get("median_centroid_distance_px") is not None
            and row["median_centroid_distance_px"] > 5
        ),
        "saturated_output": bool(row.get("saturated_fraction", 0) >= 0.01),
        "blank_output": bool(row.get("blank_output")),
        "possible_tissue_invention": bool(
            row.get("gt_he_location_F1") is not None
            and row["gt_he_location_F1"] < 0.3
        ),
    }


def _pick_cases(rows: list[dict], direction: str) -> list[tuple[str, dict]]:
    if direction == "he2dapi":
        rules = [
            ("worst_count_error", "max", lambda r: r["count_error"] or 0),
            ("worst_merge", "max", lambda r: r["merge_rate"]),
            ("worst_F1", "min", lambda r: r["F1"]),
            ("darkest", "min", lambda r: r["pred_p99"]),
            ("largest_background_excess", "max", lambda r: r.get("count_ratio") or 0),
            ("worst_shift", "max", lambda r: r["median_centroid_shift_px"] or 0),
        ]
    else:
        rules = [
            ("worst_location_F1", "min", lambda r: r["location_F1"]),
            ("worst_centroid_distance", "max",
             lambda r: r.get("median_centroid_distance_px") or 0),
            ("most_saturated", "max", lambda r: r.get("saturated_fraction") or 0),
            ("worst_GT_HE_F1", "min", lambda r: r.get("gt_he_location_F1") or 1),
            ("lowest_recall", "min", lambda r: r["location_recall"]),
        ]
    chosen: dict[int, tuple[str, dict]] = {}
    for label, mode, key in rules:
        row = (max if mode == "max" else min)(rows, key=key)
        chosen.setdefault(int(row["index"]), (label, row))
    return list(chosen.values())


def _panel(rgb: np.ndarray, labels: np.ndarray, color, title: str,
           size: int) -> Image.Image:
    marked = _overlay_labels(rgb, labels, color)
    header = 46
    image = Image.fromarray(marked).resize((size, size), Image.Resampling.LANCZOS)
    canvas = Image.new("RGB", (size, size + header), (12, 12, 12))
    canvas.paste(image, (0, header))
    draw = ImageDraw.Draw(canvas)
    draw.text((6, 5), title, fill=(235, 235, 235))
    return canvas


def _case_image(paths: list[Image.Image], title: str) -> Image.Image:
    gutter = 8
    width = sum(p.width for p in paths) + gutter * (len(paths) + 1)
    height = max(p.height for p in paths) + 34 + gutter
    canvas = Image.new("RGB", (width, height), (12, 12, 12))
    draw = ImageDraw.Draw(canvas)
    draw.text((gutter, 9), title, fill=(255, 210, 80))
    x = gutter
    for panel in paths:
        canvas.paste(panel, (x, 30))
        x += panel.width + gutter
    return canvas


def _build_atlas(direction: str, rows: list[dict], checkpoint: str, h5_path: str,
                 out_dir: Path, size: int = 384) -> list[dict]:
    generator, is_unified, _, _ = _load_generator(checkpoint, direction, 64)
    cases = _pick_cases(rows, direction)
    case_rows: list[Image.Image] = []
    key = []
    with h5py.File(h5_path, "r") as handle:
        for case_number, (label, row) in enumerate(cases, start=1):
            index = int(row["index"])
            he = handle["he"][index]
            dapi = handle["mihc"][index, ..., 2]
            if direction == "he2dapi":
                pred = _predict(he, dapi, direction, generator, is_unified)
                gt_mask = segment_nuclei_stardist(dapi)
                pred_mask = segment_nuclei_stardist(pred)
                panels = [
                    _panel(_as_display_rgb(he, False), np.zeros(dapi.shape, np.int32),
                           (1, 1, 1), "H&E input", size),
                    _panel(_as_display_rgb(dapi, True), gt_mask,
                           (0, 1, 1), f"GT DAPI | count {row['gt_count']}", size),
                    _panel(_as_display_rgb(pred, True), pred_mask,
                           (1, 0.85, 0), f"Pred DAPI | count {row['pred_count']}", size),
                ]
            else:
                pred = _predict(he, dapi, direction, generator, is_unified)
                gt_mask = segment_nuclei_he(he)
                pred_mask = segment_nuclei_he(pred)
                panels = [
                    _panel(_as_display_rgb(dapi, True), np.zeros(dapi.shape, np.int32),
                           (1, 1, 1), "DAPI input", size),
                    _panel(_as_display_rgb(he, False), gt_mask,
                           (0, 1, 0.4), f"GT H&E | count {row['gt_he_nuclei_count']}", size),
                    _panel(_as_display_rgb(pred, False), pred_mask,
                           (1, 0.85, 0), f"Pred H&E | count {row['pred_he_nuclei_count']}", size),
                ]
            case_rows.append(_case_image(
                panels,
                f"Case {case_number:02d} | {label} | idx {index} | {row['group_id']}",
            ))
            key.append({
                "case": case_number,
                "label": label,
                "index": index,
                "source_file": row["source_file"],
                "group_id": row["group_id"],
                "metrics": {k: row.get(k) for k in (
                    "F1", "location_F1", "count_error", "merge_rate",
                    "pred_p99", "median_centroid_distance_px",
                    "saturated_fraction", "gt_he_location_F1",
                ) if k in row},
            })
            case_rows[-1].save(out_dir / f"{direction}_case_{case_number:02d}.png")
    gutter = 8
    width = max(row.width for row in case_rows) + gutter * 2
    height = sum(row.height for row in case_rows) + gutter * (len(case_rows) + 1)
    sheet = Image.new("RGB", (width, height), (12, 12, 12))
    y = gutter
    for row in case_rows:
        sheet.paste(row, (gutter, y))
        y += row.height + gutter
    sheet.save(out_dir / f"{direction}_atlas.png")
    return key


def _report(direction: str, summary: dict) -> str:
    lines = [f"# P0.6 {direction} failure map", ""]
    lines.append("Val63 at 1024, no test945. Screening evidence only.")
    lines.append("")
    for name, block in summary["strata"].items():
        lines.append(f"## By {name}")
        lines.append("")
        if "bins" in block:
            lines.append(
                f"Quartile cutoffs: low <= {block['quartile_25']:.4g}, "
                f"high >= {block['quartile_75']:.4g}."
            )
            lines.append("")
            block = block["bins"]
        lines.append("| bin | n | " + " | ".join(summary["metrics"]) + " |")
        lines.append("|---|---|" + "---|" * len(summary["metrics"]))
        for bin_name, agg in block.items():
            vals = [f"{agg[m]:.4f}" if isinstance(agg.get(m), float) else "-"
                    for m in summary["metrics"]]
            lines.append(f"| {bin_name} | {agg['n']} | " + " | ".join(vals) + " |")
        lines.append("")
    lines.append("## Failure flags")
    lines.append("")
    for flag, count in summary["flags"].items():
        lines.append(f"- `{flag}`: {count}/{summary['n']}")
    lines.append("")
    lines.append("## Atlas cases")
    lines.append("")
    for case in summary["atlas"]:
        lines.append(f"- case {case['case']:02d}: `{case['label']}` idx {case['index']} "
                     f"{case['group_id']}")
    lines.append("")
    return "\n".join(lines)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--forward-jsonl",
                    default="docs/p0_5/forward_legacy_e200_1024_per_image.jsonl")
    ap.add_argument("--reverse-jsonl",
                    default="docs/p0_5/reverse_stage25b_e20_1024_per_image.jsonl")
    ap.add_argument("--forward-checkpoint",
                    default="resources/models/checkpoints/he2dapi/checkpoint_epoch200.pt")
    ap.add_argument("--reverse-checkpoint",
                    default="resources/models/checkpoints/dapi2he/generator_epoch20.pt")
    ap.add_argument("--h5", default="data/processed/hemit_val_1024.h5")
    ap.add_argument("--out-dir", default="docs/p0_6")
    args = ap.parse_args()

    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    payload = {}
    for direction, jsonl, checkpoint, metrics in (
        ("he2dapi", args.forward_jsonl, args.forward_checkpoint,
         ("F1", "location_F1", "count_error", "merge_rate", "pred_p99")),
        ("dapi2he", args.reverse_jsonl, args.reverse_checkpoint,
         ("location_F1", "median_centroid_distance_px",
          "gt_he_location_F1", "saturated_fraction")),
    ):
        rows = _load_rows(jsonl)
        _enrich(rows, args.h5, direction)
        flags: dict[str, int] = defaultdict(int)
        for row in rows:
            for name, hit in _flags(direction, row).items():
                flags[name] += int(hit)
        summary = {
            "n": len(rows),
            "phase": "P0.6",
            "direction": direction,
            "h5": args.h5,
            "jsonl": jsonl,
            "metrics": metrics,
            "strata": {
                "source": _strata(rows, "group_id", metrics),
                "density": _quantile_strata(rows, "gt_count", metrics),
                "he_intensity": _quantile_strata(rows, "he_mean", metrics),
                "nucleus_area_proxy": _quantile_strata(
                    rows, "nucleus_area_proxy_px", metrics
                ),
            },
            "flags": dict(flags),
            "atlas": _build_atlas(direction, rows, checkpoint, args.h5, out),
        }
        payload[direction] = summary
        (out / f"{direction}_failure_map.json").write_text(
            json.dumps(summary, indent=2) + "\n"
        )
        (out / f"{direction}_failure_map.md").write_text(
            _report(direction, summary) + "\n"
        )
        print(f"[{direction}] n={len(rows)} flags={dict(flags)}")
    (out / "index.json").write_text(json.dumps(payload, indent=2) + "\n")


if __name__ == "__main__":
    main()
