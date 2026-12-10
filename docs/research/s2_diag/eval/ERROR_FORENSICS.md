# S3-014 — Error forensics on existing M1/M2/M2b/M2c artifacts

Date: 2026-12-02. Scope: existing per-image JSONL and threshold-sweep JSON only.
No GPU, no Kaggle, no network, no checkpoint/model load, no StarDist rerun, no
test945, no threshold tuning, no promotion. Gate v2 is unchanged.

Protocol lock: registered `val`, `data/processed/hemit_val_registered_1024.h5`
SHA-256 `2f339c4cf2d17d3bd349492acd6bbd719a353a293191f15e93cd341cf762443a`,
63 patches at indices `0,10,...,620` (`--num 630 --sample-stride 10`), 1024 px,
StarDist `2D_versatile_fluo`, one-to-one Hungarian matching at IoU >= 0.5.
No registration state is mixed.

Machine-readable result: `docs/research/s2_diag/eval/error_forensics.json`
SHA-256 `a242953e305208515c83e8fd0ec36b6e4c8bb289143744d84c0dccb4c2d0e736`.
Reproducer: `scripts/research/s2_eval_forensics.py`
SHA-256 `2296aa8f07bc7e091516f47d0f1f8dd047b69af7bd99f5c25d72316bbd6d3821`.
The prior dated artifact `error_forensics_20261130.json`
(SHA-256 `92cb878fa684acf732e3c9a078723fc9a48c79b49907309be2e26037524f68f1`)
is retained read-only; this report recomputes from the raw per-image rows.

## Verdict

**DO_NOT_PROMOTE.** All four best epochs miss at least one frozen gate v2 item,
and zero of the ten existing threshold/NMS points passes all five recorded gate
metrics. The exact gate rule is: `micro_F1 >= 1.25 * legacy_registered_F1`;
`density_r >= 0.90`; `count_error <= 0.30`; `split <= legacy_registered_split`;
`merge <= legacy_registered_merge`; `mean_p99 <= 80`; no blank regression;
protocol = registered val1024 / StarDist `2D_versatile_fluo` / 63 patches /
`num=630`, `sample-stride=10`. Semantic gate-v2 SHA-256:
`15497d67aaf61d6e96f301cb27592eaf9af519fb897cbf087fb9052662ba2702`.
Computed legacy ceilings: F1 >= `0.325583`, split <= `0.063952`,
merge <= `0.062738`.

## 1. Recomputed metrics

Micro F1 is pooled TP/FP/FN. Location F1, count error, split, merge, p99 and
blank are per-image means, matching the source evaluator. Density r is Pearson
of predicted and GT counts across 63 images. Every value was recomputed from
per-image rows and reconciled to the stored aggregate (<1e-9 max absolute
difference; see JSON `protocol_validation`).

| arm | micro F1 | loc F1 | count err | density r | split | merge | p99 | blank | failed gate items |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| M1 e1 (center prior) | 0.3089 | 0.4254 | 0.4340 | 0.7865 | 0.0730 | 0.0625 | 36.56 | 0 | F1, density, count, split |
| M2 e1 (full prior) | **0.3587** | 0.5176 | 0.3695 | 0.9161 | 0.0714 | 0.0665 | 47.63 | 0 | count, split, merge |
| M2b e6 (full prior) | 0.3334 | 0.5037 | 0.3277 | 0.9242 | **0.0638** | 0.0662 | 45.97 | 0 | count, merge |
| M2c e4 (full prior) | 0.3494 | 0.5233 | 0.4192 | 0.9184 | 0.0724 | 0.0658 | 42.76 | 0 | count, split, merge |
| legacy e200 (control) | 0.2605 | 0.3660 | 0.2951 | 0.7905 | 0.0640 | 0.0627 | 40.78 | 0 | F1, density (control baseline) |
| F1 e12 (control) | 0.3011 | 0.4379 | 0.3164 | 0.8706 | 0.0776 | 0.0802 | 39.35 | 0 | F1, density, count, split, merge |
| Stage 2.5b e17 (control) | 0.1863 | 0.3005 | 0.4150 | 0.6113 | 0.0798 | 0.0695 | 28.65 | 0 | F1, density, count, split, merge |

The control matrix is complete (legacy e200, F1-e12, Stage 2.5b e17), so the
experimental comparison is made against a registered control state. M2 e1 has
the best experimental F1 but fails the count/split/merge triad. M2b e6 is the
only experimental arm whose split passes, but its count and merge miss. M2c e4
has the best location F1 but the worst count error.

## 2. FP/FN composition

There are no per-object size/area, object-ID, or match-table fields in the
per-image JSONL. Size-stratified composition is therefore **UNKNOWN**. The
aggregate identity below is exact, not an estimate.

`FP - FN = pred_count - GT_count` under one-to-one matching.

| arm | FP | FN | net overcount (FP-FN) | net/FP | FN/FP | split_gt | split/FP (lower bound) | merge_pred | merge/FN (lower bound) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| M1 e1 | 44,391 | 31,427 | 12,964 | 0.292 | 0.708 | 3,622 | 0.082 | 4,058 | 0.129 |
| M2 e1 | 41,317 | 28,769 | 12,548 | 0.304 | 0.696 | 3,609 | 0.087 | 4,337 | 0.151 |
| M2b e6 | 41,095 | 30,478 | 10,617 | 0.258 | 0.742 | 3,191 | 0.078 | 4,157 | 0.136 |
| M2c e4 | 43,516 | 28,923 | 14,593 | 0.335 | 0.665 | 3,657 | 0.084 | 4,389 | 0.152 |

**Answer: not whole-nucleus-vs-fragment.** Net count bias (FP-FN) is only
25.8-33.5% of FP, so 66.5-74.2% of FP are the count counterpart of FN:
predictions that fail the IoU >= 0.5 match, not extra nuclei. Split-attributable
FP is at least `split_gt` (7.8-8.7% of FP); merge-attributable FN is at least
`merge_pred` (12.9-15.2% of FN). The exact split-vs-whole split and the object
size distribution are not identifiable from these aggregates.

Required evaluator fields to resolve this: `gt_object_id`, `pred_object_id`,
`gt_area_px`, `pred_area_px`, `match_status (TP/FP/FN)`,
`n_significant_preds_per_gt`, `n_significant_gts_per_pred`, `best_iou`,
`matched_gt_id`, `matched_pred_id`.

## 3. Error by GT-density bin

Fixed bins (GT objects per 1024 px field), not chosen from this run: `<400`,
`400-599`, `600-799`, `800-999`, `>=1000`; image counts 10, 7, 10, 24, 12.
Shown for M2b e6 (closest arm); the other arms show the same ordering.

| bin | n | GT share | micro F1 | count err | split rate | merge rate | split share | merge share | count-err share |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| <400 | 10 | 0.048 | 0.228 | 0.989 | 0.0534 | 0.0318 | 0.038 | 0.025 | 0.226 |
| 400-599 | 7 | 0.077 | 0.304 | 0.329 | 0.0621 | 0.0525 | 0.072 | 0.061 | 0.115 |
| 600-799 | 10 | 0.151 | 0.324 | 0.314 | 0.0645 | 0.0567 | 0.147 | 0.131 | 0.210 |
| 800-999 | 24 | 0.433 | 0.344 | 0.189 | 0.0651 | 0.0742 | 0.427 | 0.439 | 0.363 |
| >=1000 | 12 | 0.291 | 0.357 | 0.065 | 0.0701 | 0.0949 | 0.316 | 0.344 | 0.087 |

Across all four arms:

| arm | split in 800+ | merge in 800+ | abs count err in 800+ | abs count err in <400 | merge rate <400 | merge rate >=1000 |
|---|---:|---:|---:|---:|---:|---:|
| M1 e1 | 0.736 | 0.790 | 0.456 | 0.196 | 0.0250 | 0.0961 |
| M2 e1 | 0.745 | 0.789 | 0.472 | 0.195 | 0.0295 | 0.0984 |
| M2b e6 | 0.743 | 0.784 | 0.449 | 0.226 | 0.0318 | 0.0949 |
| M2c e4 | 0.745 | 0.786 | 0.497 | 0.181 | 0.0329 | 0.0957 |

Interpretation: split/merge absolute counts are dominated by the two highest
bins simply because they hold ~72% of GT objects. Merge is disproportionately
density-driven: its rate rises ~3x from `<400` to `>=1000` (0.025-0.033 to
0.095-0.098), while split rate rises only ~1.2-1.4x (0.053-0.064 to 0.070-0.083).
Relative count error is a low-density phenomenon (0.99 at `<400`), but absolute
count error is spread and is largest in `800-999` (0.36-0.50 of the total).
Micro F1 is lowest in the low-density bin and rises with density.

## 4. Per-source-group F1

Micro F1 pooled within each source-prefix group. Prefixes are not verified
patient IDs. Top-2 groups contribute only 26.9-29.5% of FP+FN in every experimental
arm; errors are diffuse, not focal.

| group | n | legacy | M1 e1 | M2 e1 | M2b e6 | M2c e4 |
|---|---:|---:|---:|---:|---:|---:|
| [12146,53552] | 7 | 0.1892 | 0.2131 | 0.2388 | 0.2277 | 0.2362 |
| [15379,50610] | 6 | 0.2401 | 0.3034 | 0.3641 | 0.3370 | 0.3516 |
| [15407,49420] | 6 | 0.2166 | 0.2853 | 0.3511 | 0.3275 | 0.3410 |
| [16374,46927] | 7 | 0.3180 | 0.3532 | 0.3735 | 0.3402 | 0.3660 |
| [16589,45753] | 6 | 0.3078 | 0.3666 | 0.4043 | 0.3800 | 0.4012 |
| [16770,48227] | 6 | 0.2586 | 0.3044 | 0.3511 | 0.3366 | 0.3453 |
| [17118,50662] | 7 | 0.1774 | 0.2327 | 0.2984 | 0.2693 | 0.2853 |
| [17177,49472] | 6 | 0.2801 | 0.3295 | 0.3940 | 0.3763 | 0.3808 |
| [17681,52463] | 6 | 0.2748 | 0.3299 | 0.3964 | 0.3688 | 0.3879 |
| [17780,53623] | 6 | 0.2739 | 0.3258 | 0.3886 | 0.3511 | 0.3715 |

Worst group is consistently `[12146,53552]` (0.21-0.24) and `[17118,50662]`
(0.23-0.30); best is `[16589,45753]` (0.37-0.40). The spread is not large enough
to explain the gate failure by one corrupt source.

## 5. Grouped bootstrap 95% CIs

2,000 resamples of the ten source-prefix groups (all images in a sampled group
stay together), percentile interval, seed `20261202`. Cells are
`estimate [low, high]`. These are cluster approximations, not paired arm
contrasts.

| arm | micro F1 | loc F1 | count err | density r | split | merge |
|---|---|---|---|---|---|---|
| M1 e1 | 0.3089 [0.2787, 0.3362] | 0.4254 [0.3838, 0.4648] | 0.4340 [0.2729, 0.6114] | 0.7865 [0.5129, 0.8913] | 0.0730 [0.0674, 0.0788] | 0.0625 [0.0518, 0.0753] |
| M2 e1 | 0.3587 [0.3285, 0.3836] | 0.5176 [0.4941, 0.5423] | 0.3695 [0.2295, 0.5199] | 0.9161 [0.8050, 0.9665] | 0.0714 [0.0654, 0.0776] | 0.0665 [0.0554, 0.0789] |
| M2b e6 | 0.3334 [0.3055, 0.3575] | 0.5037 [0.4842, 0.5233] | 0.3277 [0.1944, 0.4741] | 0.9242 [0.8283, 0.9674] | 0.0638 [0.0588, 0.0686] | 0.0662 [0.0563, 0.0770] |
| M2c e4 | 0.3494 [0.3201, 0.3744] | 0.5233 [0.4996, 0.5482] | 0.4192 [0.2786, 0.5722] | 0.9184 [0.8259, 0.9683] | 0.0724 [0.0664, 0.0787] | 0.0658 [0.0550, 0.0773] |

The count-error CIs are wide and overlap the 0.30 ceiling in every arm; the
split/merge CIs are narrow but straddle their ceilings for M2b e6 (split
[0.0588, 0.0686] vs 0.063952; merge [0.0563, 0.0770] vs 0.062738). The e6
near-miss should not be read as a stable distance from passing.

## 6. Split-vs-merge coupling

Per-image correlations across 63 images; permutation p from 2,000 seeded
permutations. `partial r` residualizes both rates linearly on GT count.

| arm | Pearson split~merge | p | Spearman | partial r given GT | both fail | split only | merge only | neither |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| M1 e1 | 0.342 | 0.0055 | 0.230 | 0.180 | 26 | 19 | 6 | 12 |
| M2 e1 | 0.466 | 0.0005 | 0.420 | 0.205 | 28 | 16 | 6 | 13 |
| M2b e6 | 0.521 | 0.0010 | 0.492 | 0.372 | 25 | 8 | 10 | 20 |
| M2c e4 | 0.370 | 0.0045 | 0.374 | 0.110 | 29 | 12 | 7 | 15 |

Split and merge positively covary, but the association weakens after controlling
for GT density and is driven by dense images carrying both error types. Merge is
strongly density-driven (Pearson with GT count ~0.80); split is weakly so
(~0.30-0.44). **No image-level evidence supports "fix split -> fix merge."**
In fact 6-10 images per arm fail merge while split already passes, so split is
not a necessary cause of merge failure. Object-level causal lineage is
**UNKNOWN** because only `split_gt`/`merge_pred` object counts are stored.

## 7. Operating-point Pareto (`prob_thresh` / NMS)

The only existing sweeps are M2-CAL e1/e5. Ten points; `default` means the
numeric NMS is not stored. Flags are F1 / count / density / split / merge
(`Y` pass, `N` fail). p99 and blank are **UNKNOWN** for sweep points, so this is
not a complete gate evaluation.

| ckpt | prob | NMS | F1 | count | density | split | merge | flags | passed |
|---|---:|---|---:|---:|---:|---:|---:|---|---:|
| e1 | 0.30 | default | 0.3171 | 0.7439 | 0.8751 | 0.0866 | 0.0539 | NNNNY | 1/5 |
| e1 | 0.50 | default | 0.3641 | 0.3219 | 0.9195 | 0.0691 | 0.0686 | YNYNN | 2/5 |
| e1 | 0.70 | default | 0.3995 | 0.2016 | 0.9554 | 0.0364 | 0.0884 | YYYYN | 4/5 |
| e5 | 0.30 | default | 0.2683 | 0.7941 | 0.8997 | 0.0750 | 0.0477 | NNNNY | 1/5 |
| e5 | 0.50 | default | 0.3161 | 0.2841 | 0.9344 | 0.0576 | 0.0627 | NYYYY | 4/5 |
| e5 | 0.70 | default | 0.3457 | 0.2738 | 0.9421 | 0.0280 | 0.0834 | YYYYN | 4/5 |
| e1 | 0.65 | 0.5 | 0.3935 | 0.1584 | 0.9488 | 0.0526 | 0.0825 | YYYYN | 4/5 |
| e1 | 0.65 | 0.7 | 0.3903 | 0.1587 | 0.9484 | 0.0574 | 0.0811 | YYYYN | 4/5 |
| e1 | 0.70 | 0.5 | 0.3984 | 0.1932 | 0.9549 | 0.0409 | 0.0875 | YYYYN | 4/5 |
| e1 | 0.70 | 0.7 | 0.3965 | 0.1866 | 0.9550 | 0.0436 | 0.0867 | YYYYN | 4/5 |

**No single point passes all gate items.** M2 e5/p0.50/default is the only point
that passes count, split and merge together, but F1 is `0.3161 < 0.3256`. M2
e1/p0.70/default fixes count/split and reaches F1 `0.3995`, but merge rises to
`0.0884`. NMS 0.5->0.7 changes merge by <0.002 and cannot rescue it. The four-
objective front is all 10 points; the count-merge projection front is
e1/p0.30, e5/p0.30, e5/p0.50, e1/p0.65/NMS0.5, e1/p0.65/NMS0.7.

## 8. Best-epoch comparison: what changed and what did not

Deltas are `to - from`; for count/split/merge negative is better.

| transition | dF1 | d count | d density | d split | d merge | d p99 |
|---|---:|---:|---:|---:|---:|---:|
| M1 e1 -> M2 e1 | +0.0498 | -0.0646 | +0.1296 | -0.0015 | +0.0040 | +11.08 |
| M2 e1 -> M2b e6 | -0.0254 | -0.0418 | +0.0082 | -0.0077 | -0.0003 | -1.67 |
| M2b e6 -> M2c e4 | +0.0160 | +0.0915 | -0.0058 | +0.0087 | -0.0004 | -3.21 |
| M1 e1 -> M2c e4 | +0.0405 | -0.0149 | +0.1320 | -0.0006 | +0.0033 | +6.21 |

What changed:
- The full-field prior / count-loss arm (M2 e1) raised F1 and density sharply
  over the valid M1 e1 center-prior artifact, and lowered count error and split
  slightly; merge got slightly worse. This comparison is confounded by the
  center-prior vs full-field-prior input change, so it cannot isolate count loss.
- The separation target (M2b e6) lowered count error and split, and held merge
  flat, at the cost of F1. It is the only experimental arm whose split passes.
- The one-sided count loss (M2c e4) raised F1 relative to M2b e6 but made count
  and split worse. The count-loss form moved the metrics in the wrong direction
  for the gate.

What did not change:
- Merge stays at `0.0625-0.0665` in every arm; no default-operating-point arm
  reaches the `0.062738` merge ceiling except M2b e2 (not the best epoch) and
  the legacy control at the boundary.
- Count error never goes below `0.30` for an arm that also passes F1; the only
  sub-0.30 experimental epoch is M2b e1 (`0.1630`), which fails F1 and p99.
- No arm unites F1, count, split and merge. Every arm is `DO_NOT_PROMOTE`.

Caveat: M1 e1 uses the valid center-padded 512 prior. The M1 full-prior files
(`sp1_e{1..5,14}_fullprior_object_*`) are invalid because they used rows 0..62
instead of the stride-10 rows; 56 of 63 priors were blank. Corrected M1-e1-seeded
full-field behavior is only available through M2-CAL e1. The exclusion follows
`docs/research/m1/CORRECTION_FULLPRIOR.md`, not a post-result metric choice.

## 9. Hypothesis mapping (H-A..H-E)

| hypothesis | verdict from this task | confidence | evidence |
|---|---|---|---|
| H-A decoder / operating point | PARTIALLY_SUPPORTED | medium | Prob threshold strongly controls count/split/F1 (e1 p0.30->p0.70: count 0.744->0.202, split 0.0866->0.0364, F1 0.317->0.399) but merge worsens 0.0539->0.0884; NMS 0.5->0.7 changes merge <0.002. No point passes all. Raw-map oracle decode is UNKNOWN. |
| H-B target/eval mismatch | NOT_TESTED_HERE | unknown | S3-015 owns target-vs-eval-GT audit. This task reads per-image eval rows only; M4 found labels/registration clean. |
| H-C objective misalignment | NOT_SUFFICIENT | medium | M2c count-loss form raised F1 but count worsened 0.328->0.419 and split 0.0638->0.0724; M2/M2b changed count/split but not merge. Objective form is not the sole lever. |
| H-D representation / capacity | CONSISTENT_BUT_NOT_DECISIVE | medium | Merge rate rises ~3x from <400 to >=1000 GT objects and correlates r~0.80 with GT count; high-density bins carry ~73-79% of split/merge objects. No capacity/overfit test here; S3-016 owns it. |
| H-E train/eval domain gap | INCONCLUSIVE | low-medium | Errors are diffuse across 10 source groups (top-2 26.9-29.5% of FP+FN); density gradient is consistent with H-D or H-E but this task has no train/eval patch-statistic contrast. S3-015/016 must discriminate. |

The strongest mechanism statement supported here is a two-part residual:
(1) an operating-point / matching component that drives count and split and is
partly threshold-movable, and (2) a density-dependent instance-separation
component that drives merge and is not threshold-fixable. This rules out a
single global count-bias explanation and rules out "FPs are mostly split
fragments." It does not yet separate H-A from H-D/H-E.

## 10. UNKNOWNs

- Object-size/area distribution of FP and FN: no per-object area, object ID, or
  match table in the JSONL.
- Exact number of extra predictions per split GT and GT objects per merge pred:
  only `split_gt` / `merge_pred` object counts are stored.
- Object-level causal lineage between a split and a merge in the same image.
- p99 and blank rate for threshold/NMS sweep points (sweep JSONs do not store
  them).
- M1 e1 full-field-prior behavior (files invalid; corrected seed only via M2 e1).
- Raw probability/separation maps and oracle decode.
- Train-vs-eval patch-statistic contrast (H-E) and tiny-subset overfit (H-D):
  S3-015 / S3-016.

## 11. Reproduce and verify

```bash
# from /home/bikash/he-dapi-translator
PYTHONPATH=. .venv/bin/python scripts/research/s2_eval_forensics.py
```

Verification:

```bash
.venv/bin/python - <<'PY'
import json, hashlib, pathlib
p = pathlib.Path("docs/research/s2_diag/eval/error_forensics.json")
d = json.loads(p.read_text())
assert d["protocol_validation"]["all_ok"]
assert all(a["metrics"]["n"] == 63 for a in d["arms"].values())
assert d["operating_points"]["n_points"] == 10
assert d["operating_points"]["points_passing_all_available"] == 0
assert d["verdict"]["value"] == "DO_NOT_PROMOTE"
assert all(x["sha256"] for x in d["input_artifacts"] if x["exists"])
print("PASS", hashlib.sha256(p.read_bytes()).hexdigest())
PY
```

Result hash:
`a242953e305208515c83e8fd0ec36b6e4c8bb289143744d84c0dccb4c2d0e736`.
Script hash:
`2296aa8f07bc7e091516f47d0f1f8dd047b69af7bd99f5c25d72316bbd6d3821`.
