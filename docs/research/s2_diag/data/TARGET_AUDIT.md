# S3-015 — training-target versus eval-GT audit (H-B)

**Verdict: H-B SUPPORTED for target/eval mismatch.** The mismatch is large,
systematic, and survives a same-image/same-scale control. This is not proof that
H-B is the sole cause of model failure.

**Rebuild-arm decision: no defensible directional prediction of a full gate-v2
crossing.** Eval-aligned targets should reduce excessive centre/separation
supervision (therefore count and split should move downward), but the effect on
merge and F1 is not determined by the available artifacts. Thus the test gives a
mechanistic direction, not the sprint-required all-gate prediction. No GPU arm is
launched or recommended by this audit alone.

## 1. Evidence and decisive design

Evidence is in `manifest.json`; its output SHA-256 and all other output hashes are
in `SHA256SUMS`. The audit recomputed the hashed current
`src/models/datasets.py:nuclei_aux_targets` (source SHA-256
`ef45fd72d4fc9eeac058fb5cfd1ca5aa3926d49d3620fca7191596877f4f052d`)
on:

- all **3,591** registered-train rows at 512×512; and
- the exact eval63 images (registered-val rows `0,10,...,620`) at 1024×1024.

Every DAPI read was `mihc[row,...,2]`; the cached `dapi` dataset was never read.
The eval comparison uses the existing M4 StarDist GT statistics, not a new model
run. M4 cached base counts equal the M2b-e6 per-image GT counts on **63/63** rows,
and repeated StarDist label hashes match on **63/63** rows. This controls for
train/val domain, crop, and pixel scale in the decisive comparison.

The target function was extracted by AST, so PyTorch and all model weights stayed
unloaded. Progress contains **3,654/3,654 unique rows** (3,591 train + 63 eval),
with no missing or duplicate keys. Eight rows (four train, four eval) were
independently recomputed after loading progress and matched every stored field
exactly (**8/8**).

## 2. Channel, threshold, scale, and interface definitions

| Item | Training auxiliary target | Eval GT |
|---|---|---|
| Channel/source | Real DAPI `mihc[...,2]` | Same real DAPI `mihc[...,2]` |
| Representation | Four maps: `fg`, `centre`, `boundary`, `separation` | One integer instance-label map; no auxiliary maps |
| Foreground | Per-patch Otsu on uint8/255, strict `>`, then 2×2 opening | StarDist `2D_versatile_fluo`, csbdeep normalize percentiles 1/99.8 |
| Centres/instances | EDT `peak_local_max(min_distance=3, threshold_abs=1.0, exclude_border=False)`; Gaussian sigma 2.5 px, radius 8 px | StarDist instances, probability threshold **0.479071463157368**, NMS **0.3**, 32 rays, grid 2×2, tiles 1×1 |
| Outer boundary | Inner 1-pixel morphological ring dilated once; nominally **3 px** across a straight outer edge with the default 4-connected structure | **UNKNOWN / no counterpart**: evaluator has no boundary-width target or parameter |
| Internal separation | Both sides of 4-neighbour watershed-label transitions, dilated once; nominally **4 px** across a straight internal interface | **UNKNOWN / no counterpart**: evaluator has no interface-width target or parameter |
| Spatial scale | Native-pixel 512 centre crop, no resize | Native-pixel 1024 full field, no resize |

The registration manifest values `scale=0.5` (512) and `scale=0.25` (1024) are
registration-measurement downsampling factors, not target resizing. The separate
H&E input prior is StarDist `2D_versatile_he` at probability threshold 0.05; it is
not eval GT and is not confused with it here.

Definition evidence: `src/models/datasets.py` SHA above;
`src/models/eval_nuclear.py` SHA-256
`4314a12f3f1e0d9b598e64691876b6f74200295578ea8538e8f46ddce95e3592`;
StarDist thresholds JSON SHA-256
`5cd6aac6e923f8659b63a9e297485920d45a59dad35371ddb8b6ae4be398d805`.

## 3. Decisive same-image 1024 eval63 comparison

Source for every value: `manifest.json` →
`eval63_target_vs_cached_stardist_gt` (63 paired rows).

| Measure | Cached StarDist eval GT | Recomputed training target | Mismatch |
|---|---:|---:|---:|
| Total objects/centres | **48,373** | **88,842** | **+40,469; target/GT 1.836603 (+83.66%)** |
| Mean objects/centres per patch | 767.8254 | 1,410.1905 | +642.3651 signed |
| Median per-patch target/GT count ratio | 1.0 by definition | **1.739427** | +73.94% |
| Mean absolute relative count difference | 0 by definition | **0.742828** | 58/63 patches (92.06%) exceed 0.30 |
| Patches with more target centres | — | **62/63** | Systematic upward bias |
| Count Pearson / Spearman | — | **0.940896 / 0.911766** | Density ranks correlate; calibration still mismatched |
| Mean foreground fraction | **0.356233** | **0.307078** | **−0.049155 (−13.80%)**; target lower on 59/63 |
| Mean/median per-patch foreground target/GT ratio | 1.0 by definition | **0.834759 / 0.860304** | Less foreground despite more centres |
| Mean/median centres-per-foreground-area ratio | 1.0 by definition | **2.116438 / 1.907297** | Over-separation is not explained by extra foreground |
| Mean target boundary fraction | No eval counterpart | **0.122588** | Interface magnitude not directly comparable |
| Mean target separation fraction | No eval counterpart | **0.054875** | Interface magnitude not directly comparable |

Direct mask Dice/IoU and target-to-GT instance matching are **UNKNOWN**: M4
persisted GT counts, foreground statistics, and label hashes, but not GT label
maps; rerunning StarDist was prohibited. The count and foreground tests above are
nevertheless complete for all eval63 rows.

## 4. Full registered-train target statistics

Source: `manifest.json` → `training_target_summary` (**3,591/3,591 rows**).

- Centres: **1,209,327 total**, mean **336.7661**, median **301**, range
  **1–1,379** per 512 patch; mean density **1,284.66 centres/million px**.
  The same target algorithm on eval1024 gives 1,344.86/million px, so the
  excessive-centre mechanism is present at both crop sizes.
- Foreground connected components: mean **99.1671** per patch versus 336.7661
  centres (about **3.40 centres/component**).
- Mean foreground fraction **0.207681**; mean boundary fraction **0.103367**;
  mean separation fraction **0.042017**.
- Otsu threshold (0–1): mean **0.067017**, median **0.0625**, p90 **0.101363**,
  range **0.00002298–0.153554** (mean approximately 17.09/255).
- Non-empty rates: foreground **3591/3591 = 100%**, centre **100%**, boundary
  **100%**, separation **3588/3591 = 99.9165%**. On eval63 all four channels are
  non-empty on **63/63** patches.

## 5. Row alignment, provenance, and dropped rows

- Registered train source and recomputed target rows: **3591 = 3591**, contiguous
  indices 0–3590. Registered train H&E-prior H5 also has **3591** rows and matching
  512×512 spatial shape. Audit-dropped train rows: **0**.
- Registration provenance is **3717 → 3591**, with **126 rows** dropped in groups
  `[15379,58805]` and `[15769,56500]`. No unregistered train H5 was read.
- Registered val source has **630** rows; eval GT stats and recomputed targets
  cover exactly **63** stride-10 rows. Audit-dropped eval rows: **0**.
- The eval63 H&E-prior H5 is row-space aligned at **630×1024×1024**, with 63
  populated rows (non-empty rate **0.10**), as pre-registered; this is sparse eval
  coverage, not a row mismatch.
- Prior/source row and HxW assertions are fail-closed in `audit_targets.py`.
  Independent semantic row IDs are **UNKNOWN** because the H5 files do not carry
  them; alignment is established by index, shapes, manifests, and the 63-row
  cached-count/hash cross-check.
- Registered train SHA-256
  `f78d9a2f2bd609980d6edc721c39d40c5e92bf5700f96da50ccae88223c9bc61`;
  registered val1024 SHA-256
  `2f339c4cf2d17d3bd349492acd6bbd719a353a293191f15e93cd341cf762443a`.
  All other input hashes are explicitly recorded in `manifest.json`.

## 6. Relation to the observed gates (context, not a causal effect estimate)

Existing read-only results show the same directional overcount:

- M2b-e6: 58,990 predicted versus 48,373 GT objects (total ratio **1.2195**),
  mean count error **0.327710**, split **0.063751**, merge **0.066218**, F1
  **0.319223** (`docs/research/m2b/m2b_e6_fullprior_val1024.json`, SHA-256
  `c47611c08cf73bfde762bce04a0457f6cbb0ab03ac2c319b6354fb03a744dfc0`).
- M2c-e4: 62,966 predicted objects (total ratio **1.3021**), count **0.419165**,
  split **0.072432**, merge **0.065779**, F1 **0.334148**
  (`docs/research/m2c/m2c_e4_fullprior_val1024.json`, SHA-256
  `afa7485a2413e25e5296da828641508683e0f1bf6b2ef0e74c1e78acfa511d97`).

Matching aggregate GT count to target count would require multiplying target
centres by **0.544483 (−45.55%)**. Mean target foreground would need to increase
by **16.01%** to equal mean GT foreground. This supports a rebuild hypothesis of
less overcount/split supervision and more foreground coverage. It does **not**
establish the resulting merge rate, IoU-F1, or a count≤0.30/split/merge triad
crossing; fewer centres can also increase merges. No causal fraction of the model
error is claimed.

## 7. UNKNOWNs / blockers

1. **Mask-level mismatch UNKNOWN:** cached GT instance-label arrays are absent;
   direct Dice/IoU, boundary localization, split/merge oracle matching, and eval
   interface width cannot be recomputed without a prohibited model run.
2. **Historical tensor byte identity UNKNOWN:** training targets are on-the-fly;
   this audit verifies the hashed current function and all source rows, not saved
   Kaggle batch tensors.
3. **Independent semantic row IDs UNKNOWN:** H5 provenance has indices/manifests,
   not separate immutable row identifiers.
4. These limitations block a full gate-crossing prediction, but not the H-B
   count/foreground verdict, which uses complete same-image eval63 statistics.

## 8. Exact build, resume, verification, and resource record

Primary build and idempotent resume command (same command; completed progress is
reused and the manifest is atomically replaced):

```bash
OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 /usr/bin/time -v /home/bikash/.venvs/he-dapi-eval/bin/python docs/research/s2_diag/data/audit_targets.py --out docs/research/s2_diag/data/manifest.json --progress docs/research/s2_diag/data/target_stats_progress.jsonl --created-utc 2026-11-30T00:00:00+00:00
```

Final result: exit **0**, 3,591 train + 63 eval rows, external peak RSS
**123,068 KiB = 120.18 MiB**, zero swaps, below the 768 MiB operating ceiling and
1 GiB hard stop. The independent 8-row exact-record check peaked at 188.71 MiB.
No GPU, Kaggle, network, test945, model load, shared-state write, or git operation
was used.

Output integrity command:

```bash
sha256sum docs/research/s2_diag/data/TARGET_AUDIT.md docs/research/s2_diag/data/manifest.json docs/research/s2_diag/data/audit_targets.py docs/research/s2_diag/data/target_stats_progress.jsonl docs/research/s2_diag/data/SHA256SUMS
```

`target_stats_progress.jsonl` is the resumable row cache. `manifest.json` records
all input SHA-256 values, detector/model versions, thresholds, patch sizes,
non-empty rates, dropped rows, build command, full eval63 paired statistics, and
output hashes. `SHA256SUMS` records final deliverable hashes.
