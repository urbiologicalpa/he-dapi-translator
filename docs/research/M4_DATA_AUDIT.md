# M4 data audit — label noise, source-stratified errors, registration provenance

Date: 2026-11-23 UTC
Task: **S3-011** (0 GPU)
Status: complete, CPU-only, reproducible
Scope: registered val1024 eval63 (63 patches), registered train512 provenance.
Gate v2 is **unchanged**. This is **not** a promotion, not a new gate, and
test945 was **not** read.

## Question

M1, M2-CAL and M2b-SEP all returned `DO_NOT_PROMOTE` on gate v2. The epoch
trend is non-monotone, so S3-008 ruled out M3 capacity and ordered this audit:
are the residual gate-v2 failures better explained by (i) label/registration
noise, (ii) detector-proxy noise, or (iii) model/mechanism; and is a targeted
M2c GPU arm justified?

## Method

- **Zero GPU, no Kaggle, no training, no network.** All inputs are existing
  eval rows and registered H5 artifacts. `data/` was read-only.
- **Detector (label-noise only):** StarDist `2D_versatile_fluo` 0.9.2 /
  csbdeep 0.8.2 / tensorflow-cpu 2.18.1, model defaults
  (`prob_thresh=0.479071`, `nms_thresh=0.3`), identical input path as the M2b
  evaluator (`raw uint8 mihc[...,2]`).
- **Determinism:** two independent segmentations of all 63 GT-DAPI patches.
- **Perturbation sensitivity:** full 3x3 grid of Gaussian blur
  (sigma 0/0.5/1.0) × gamma (0.9/1.0/1.1) on a deterministic 18-patch subset
  (one median-F1 patch per source group + worst/best M2b-e2 patches until 18).
  Transform order: gamma on [0,1], Gaussian blur, uint8 round/clip.
- **Detector disagreement:** the registered H&E-nuclei prior (binary mask,
  prob 0.05) vs StarDist on GT DAPI on the same 63 rows. Prior instances are
  unavailable, so prior count is connected components with area >= 20 px.
- **Source strata:** per-row join by `index` to
  `hemit_val_registered_1024.shifts.jsonl`; per-group pooled tp/fp/fn micro
  F1; source-group cluster bootstrap (2000 resamples, seed 20261123).
- **Correlations:** Pearson + Spearman with seeded 2000-permutation p-values;
  density partial correlation; group-level (n=10) checks.
- **Fixed seed:** 20261123. **Fixed `created_utc`:** 2026-11-23T06:15:00+00:00.

Commands (both reruns are resumable; StarDist results are cached):

```bash
bash scripts/research/run_m4_audit.sh \
  --created-utc 2026-11-23T06:15:00+00:00
```

The runner uses `~/.venvs/he-dapi-eval/bin/python` and writes a log under
`logs/research/`. The full StarDist cache is
`docs/research/m4/_label_noise_cache.json` (270 runs).

## 1. Registration provenance

Recomputed SHA-256 of source and output H5, row counts, shifts 1:1 alignment,
and prior alignment. **All checks pass; mismatch count 0.**

| split | source rows → out rows | dropped | out SHA-256 (recomputed = manifest) |
|---|---|---:|---|
| train512 | 3717 → 3591 | 126 (2 groups) | `f78d9a2f…c9bc61` |
| val1024 | 630 → 630 | 0 | `2f339c4c…62443a` |

Source SHA-256 also matches the manifests:
train `6ac3f697…8fe8c`, val `6039e5aa…066f4`. Shifts JSONL has exactly the H5
row count (3591 / 630), positions are contiguous 0..n-1, and each row maps to
a unique source index. Train source-index gaps are exactly the two dropped
groups: `[1638,1700]` and `[1827,1889]` (63 rows each); dropped groups
`[15379,58805]`, `[15769,56500]`.

| shift statistic | train512 | val1024 |
|---|---:|---:|
| shift magnitude median / p90 (px) | 0.20 / 12.35 | 7.61 / 12.89 |
| fraction shift > 2 px | 19.3% | **95.1%** |
| fraction shift > 5 px | 18.5% | **71.9%** |
| NCC zero median | 0.9169 | 0.4196 |
| NCC chosen median | 0.9129 | **0.6003** |
| fraction `ncc_chosen < 0.2` | 1.20% | 0.63% |
| chosen by patch / group | 666 / 2925 | 578 / 52 |
| chosen > zero NCC | 27.8% | 94.9% |

Val is a high-shift split: 95% of patches move >2 px and 72% >5 px. Per-patch
selection improves NCC for 94.9% of val patches (median +0.162); only 0.63%
of chosen registrations are below NCC 0.2. Registration is therefore
internally consistent, but val1024 is a genuinely harder registration regime
than train512.

**eval63 prior alignment:** the prior H5 has 630 rows on the 1024 grid; all
630 rows are present and the 63 evaluated rows `0,10,…,620` are populated,
all other rows are empty. SHA-256 `0f44524c…7b6eb` matches its manifest;
source SHA-256 equals the registered val H5 (`2f339c4c…`). The full 630-row
val prior on disk is 512×512 (`b918c705…`), so row space matches 1:1 but the
pixel grid is not directly hash-comparable across scales. No prior
misalignment or row-count mismatch was found.

## 2. Label noise (StarDist on GT DAPI)

### Determinism

| check | result |
|---|---|
| same input twice, counts | **63/63 identical** |
| same input twice, label SHA-256 | **63/63 identical** |
| max count delta | 0 |

The evaluator is deterministic on this CPU/TF stack.

### Perturbation sensitivity (18 stratified patches, 9 conditions)

| sigma | gamma | mean count | mean \|Δ\| | max \|Δ\| | mean \|Δ\|/gt | max \|Δ\|/gt |
|---:|---:|---:|---:|---:|---:|---:|
| 0.0 | 0.9 | 575.9 | 11.5 | 42 | 0.0247 | 0.1167 |
| 0.0 | 1.0 | 573.7 | 0 | 0 | 0 | 0 |
| 0.0 | 1.1 | 556.9 | 17.4 | 42 | 0.0507 | 0.2500 |
| 0.5 | 0.9 | 577.2 | 12.9 | 40 | 0.0267 | 0.1111 |
| 0.5 | 1.0 | 575.0 | 3.4 | 24 | 0.0070 | 0.0357 |
| 0.5 | 1.1 | 558.9 | 16.1 | 42 | 0.0474 | 0.2321 |
| 1.0 | 0.9 | 568.0 | 17.3 | 71 | 0.0322 | 0.1111 |
| 1.0 | 1.0 | 569.2 | 8.4 | 44 | 0.0185 | 0.0893 |
| 1.0 | 1.1 | 555.8 | 17.9 | 47 | 0.0473 | 0.2500 |

Per-patch coefficient of variation across the 9 conditions: **mean 3.31%,
median 2.56%, max 12.37%**. Mean condition-level normalized count noise is
**0.0283**, i.e. **9.4% of the 0.30 gate budget**. The global worst case
(0.25, 83% of the budget) occurs only for the strongest gamma 1.1 shift on a
very low-count patch (gt=56), where relative error is intrinsically unstable.
Across ordinary blur/gamma perturbations the detector is stable.

### GT-DAPI detector vs H&E-nuclei prior

| quantity | value |
|---|---:|
| GT StarDist count mean | 767.8 |
| prior connected-component count mean (area ≥20) | 422.6 |
| prior / GT count ratio | 0.60 |
| count Pearson / Spearman | 0.817 / 0.733 |
| mask Dice / IoU (mean) | 0.658 / 0.494 |
| GT / prior foreground fraction | 0.356 / 0.303 |
| mean \|count difference\| / GT | 0.434 |

The H&E prior captures tissue density (count r≈0.73–0.82) but is a **coarse
binary mask**, not an instance detector: touching nuclei merge, so its
connected-component count undercounts by ~40%. That is real proxy noise for
prior-supervised training, but its direction is **undercounting**, whereas the
M2b model **overpredicts** (pred/gt ≈1.24). The prior cannot explain the sign
of the residual count error.

## 3. Source-stratified errors

Gate v2: micro F1 ≥0.3256, count_error ≤0.30, split ≤0.0640, merge ≤0.0627,
p99 ≤80, blank 0. All numbers below are the existing eval rows, re-stratified;
gate v2 is unchanged.

### M2b e2 (primary)

| group | n | micro F1 | mean count_err | split | merge | loc_F1 | p99 | shift px | NCC | share errors |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| [12146,53552] | 7 | 0.2296 | 0.4020 | 0.0632 | 0.0435 | 0.4821 | 55.9 | 7.33 | 0.531 | 0.085 |
| [15379,50610] | 6 | 0.3474 | 0.4129 | 0.0800 | 0.0553 | 0.4503 | 53.8 | 9.34 | 0.566 | 0.059 |
| [15407,49420] | 6 | 0.3320 | 0.4672 | 0.0721 | 0.0423 | 0.5386 | 57.3 | 6.05 | 0.587 | 0.099 |
| [16374,46927] | 7 | 0.3401 | 0.1285 | 0.0901 | 0.0893 | 0.5696 | 58.6 | 3.38 | 0.537 | 0.167 |
| [16589,45753] | 6 | 0.3908 | 0.6350 | 0.0584 | 0.0528 | 0.5580 | 59.8 | 12.56 | 0.585 | 0.085 |
| [16770,48227] | 6 | 0.3404 | 0.8056 | 0.0646 | 0.0457 | 0.5141 | 60.3 | 9.58 | 0.583 | 0.091 |
| [17118,50662] | 7 | 0.2696 | 0.2297 | 0.0854 | 0.0701 | 0.4830 | 54.7 | 5.30 | 0.590 | 0.132 |
| [17177,49472] | 6 | 0.3821 | 0.1496 | 0.0577 | 0.0668 | 0.5739 | 60.2 | 12.21 | 0.637 | 0.100 |
| [17681,52463] | 6 | 0.3745 | 0.1005 | 0.0834 | 0.0882 | 0.5136 | 54.3 | 8.44 | 0.648 | 0.106 |
| [17780,53623] | 6 | 0.3607 | 0.1414 | 0.0656 | 0.0689 | 0.5001 | 53.2 | 2.15 | 0.640 | 0.078 |

**e2 summary:** micro F1 0.3380; mean count_error 0.3428; split 0.0724; merge
0.0625; loc_F1 0.5180; p99 56.79. Bootstrap 95% CI (source clusters):
F1 [0.3058, 0.3630], count_error [0.2187, 0.4835], split [0.0656, 0.0794],
merge [0.0526, 0.0728], loc_F1 [0.4931, 0.5418].

Worst F1 groups: `[12146,53552]` 0.230, `[17118,50662]` 0.270,
`[15407,49420]` 0.332. Worst count_error groups: `[16770,48227]` 0.806,
`[16589,45753]` 0.635, `[15407,49420]` 0.467. Best F1 groups:
`[16589,45753]` 0.391, `[17177,49472]` 0.382, `[17681,52463]` 0.375.
Count_error is per-image relative error, so it is inflated by low-GT patches;
e.g. group 16770 has 4 dense patches near 0.3 and two low-GT patches at 1.7–1.9.

### e6 and legacy

e6 repeats the same source ranking: worst F1 `[12146,53552]` 0.228,
`[17118,50662]` 0.269, `[15407,49420]` 0.328; best `[16589,45753]` 0.380,
`[17177,49472]` 0.376, `[17681,52463]` 0.369. e6 micro F1 0.3334,
count_error 0.3277, split 0.0638, merge 0.0662, loc_F1 0.5037, p99 45.97;
CIs F1 [0.3022, 0.3568], count [0.2033, 0.4707], split [0.0592, 0.0686],
merge [0.0565, 0.0766]. Legacy e200: micro F1 0.2605, count_error 0.2951,
split 0.0640, merge 0.0627, loc_F1 0.3660, p99 40.78; CIs F1
[0.2252, 0.2876], count [0.2055, 0.3843]. Legacy worst F1 groups are the same
`[17118,50662]`, `[12146,53552]`, `[15407,49420]`.

**Concentration is moderate, not focal.** Top-2 source groups contribute only
**29.8%** of e2 total errors (FP 28.5%, FN 31.6%), **29.5%** for e6, and
**27.9%** for legacy. The top-2 groups are `[16374,46927]` and
`[17118,50662]` for e2/e6, but 16374 is a dense group with *low* count_error
(0.13) and many objects, so error-count concentration partly reflects density.
No single corrupt source dominates the 63-patch set.

**All-epoch trend (context):** e1 count 0.163 but F1 0.289/p99 127; e2–e5
count 0.343→0.416 while F1 rises 0.338→0.352; e6 count 0.328, split 0.064,
merge 0.066. This is the non-monotone trade-off already reported in
`M2B_RESULT.md`, not a new finding.

## 4. Error correlations

Spearman ρ with seeded permutation p (2000). Registration variables are the
per-patch shifts JSONL; `ncc_chosen` is the NCC after the chosen shift.

| dataset | target | vs shift px | vs NCC chosen | vs gt_count | vs pred_p99 |
|---|---|---|---:|---:|---:|---:|
| M2b e2 | F1 | 0.114 (p 0.370) | **0.764 (p 0.0005)** | 0.445 (0.0005) | 0.210 (0.097) |
| M2b e2 | count_error | 0.167 (p 0.198) | −0.287 (0.021) | **−0.712 (0.0005)** | 0.317 (0.011) |
| M2b e6 | F1 | 0.114 (p 0.376) | **0.753 (p 0.0005)** | 0.469 (0.0005) | 0.133 (0.296) |
| M2b e6 | count_error | 0.173 (p 0.183) | −0.270 (0.030) | **−0.735 (0.0005)** | 0.354 (0.006) |
| legacy e200 | F1 | 0.034 (p 0.781) | **0.581 (p 0.0005)** | 0.511 (0.0005) | 0.423 (0.0005) |
| legacy e200 | count_error | **0.378 (p 0.0045)** | −0.055 (0.669) | −0.548 (0.0005) | 0.088 (0.495) |

Key nuance: **direct shift magnitude does not robustly predict per-image error
in M2b** (F1 ρ≈0.11, p≈0.37; count_error ρ≈0.17, p≈0.20). `ncc_chosen` does
predict F1 strongly, but it is a tissue/stain-correlation proxy, not a pure
registration metric; the density partial correlation barely changes it
(partial F1~NCC | gt_count = 0.779, p=0.0005) and NCC is only weakly related
to gt_count (ρ=0.171, p=0.180). Legacy is the exception: count_error rises
with shift (ρ=0.378, p=0.0045), and at source-group level shift vs count_error
is ρ=0.758 (p=0.018) for legacy vs ρ=0.515 (p=0.125) for e2.

High- vs low-shift split (e2, median 7.60 px): low-shift n=32, F1 0.3224,
count_error 0.2388, loc_F1 0.5172; high-shift n=31, F1 0.3249, count_error
**0.4501**, loc_F1 0.5189. The high-shift stratum has a much larger relative
count error but essentially the same F1/location F1, so this is a
metric-specific count-calibration signal, not a broad degradation.

## Interpretation

1. **Label/registration provenance is clean.** Registration hashes, row counts
   and shifts alignment all pass (mismatch count **0**); the eval63 prior is
   row-aligned and populated exactly at the 63 evaluated rows. StarDist on GT
   DAPI is deterministic (63/63 identical labels) and stable to ordinary
   blur/gamma perturbations (mean CV 3.3%, mean normalized count noise 0.028).
   There is no evidence of a corrupted label set or a mis-registered eval H5.
2. **Registration quality is a secondary modifier, not the primary cause.**
   Val1024 is a high-shift regime (median 7.6 px), and the high-shift half has
   count_error 0.45 vs 0.24, but direct shift magnitude does not predict M2b
   per-image error and F1/location F1 are unchanged. Legacy shows a stronger
   group-level shift–count relation. Registration should be adjusted for
   (stratify/robustness check), not treated as the explanation of the gate
   failure.
3. **Detector-proxy noise is real but directionally wrong.** The H&E prior mask
   overlaps GT-DAPI nuclei at Dice 0.66/IoU 0.49 and undercounts connected
   components by ~40%; it is a coarse density prior, not an instance label.
   Its bias is undercounting, while the model overpredicts (pred/gt≈1.24).
   StarDist evaluator noise is small. Detector-proxy noise cannot explain the
   residual count/F1 failure by itself.
4. **The stable residual is model/mechanism.** The same three source groups
   are worst across e2, e6 and legacy; errors are diffuse (top-2 groups ~30%);
   the count/split/merge trade-off persists across epochs and is the known
   overprediction-in-lower-density-patches mechanism. Gate margins are also
   within source-cluster sampling and perturbation uncertainty (e6 count gap
   +0.028 is ≈1× the mean perturbation noise; bootstrap CIs are wide and
   overlap the thresholds), so the e6 "near miss" should not be read as a
   precise, stable distance from passing.

### Recommendation on M2c

**A single targeted M2c GPU arm is justified — narrowly — but it must be a
count-calibration + separation change at the same capacity, not M3 capacity
and not another data rebuild.** M4 finds no label/registration corruption to
fix first; the residual is the model's persistent count overprediction and
split/merge trade-off, with registration as a secondary modifier. Pre-register
one mechanism change (count calibration plus the existing separation target),
use the same 63-patch registered val1024 protocol and gate v2 unchanged, and
set an early-stop if count, split and merge do not improve together. If a
0-GPU post-hoc count-calibration screen can be run first, it is the cheaper
pre-screen; it does not change the conclusion that labels/registration are
clean.

Explicitly: **gate v2 is unchanged; this is not a promotion; test945 was not
read.** No claim in `docs/CLAIMS.md` is changed by this audit.

## Artifacts

All under `docs/research/m4/` unless noted. Hashes are SHA-256.

| artifact | bytes | SHA-256 |
|---|---:|---|
| `registration_provenance.json` | 9102 | `3136cbb120c16e9072e1bb7ba4f441321b8eb1c669db48d9399c6f6d40052e20` |
| `label_noise.json` | 56372 | `8fb23d24b1138c7a7df6d9f7fcef4848338fe6adef52863671d1d90c79a16b89` |
| `source_stratified_errors.json` | 62145 | `0d8211c0d254939094a181c34b5ed1e7744377d1aabf8d9e3aeb9a397ae3599c` |
| `source_strata.csv` | 9531 | `20fc6d76fbc305f06332d1fa7954d0ee9864110638d2b7ab58c210c2384d406e` |
| `source_strata.md` | 3872 | `c639bb7e301a56d6b30beed6c2ce43a816e762014f6593a37882608fdd9281e3` |
| `error_correlations.json` | 20921 | `434042436b685b81a12bf87e26ca8c9e459ab1993ac125c05ca800da9abd4a29` |
| `_label_noise_cache.json` (build cache) | 68296 | `c5463b4097594dd161843b94fa8a97c6f6d67d04d30f3345849a8482b7275693` |
| `manifest.json` | — | see file (self-hash omitted) |

Script and runner:

| file | SHA-256 |
|---|---|
| `scripts/research/audit_m4_data.py` | `2d328cd5e9a164926fd264fed5cc620cdc5b92edffc19e95265b9a3743a5e864` |
| `scripts/research/run_m4_audit.sh` | `0b39a8c25293d8b612075624b84abde94764b5592f093c006bc9bc7037edab46` |

`manifest.json` records the input H5/shift/manifest/eval-row hashes, the
script/runner hashes, detector/version, thresholds, patch sizes, seeds,
non-empty rate (63/630), dropped rows (train 126; val 0), build command, and
`created_utc`. The build log is `logs/research/m4_audit_20261123T0730Z.log`.

## Limitations

- StarDist `2D_versatile_fluo` is an independent pretrained fluorescence
  proxy, not a pathology-validated detector; AR-09 remains unmet.
- Source prefixes are not verified patient IDs; the bootstrap clusters by
  source prefix.
- The H&E prior is a binary mask, so its count comparison uses connected
  components and cannot recover true instance counts.
- `count_error` is per-image relative error and is sensitive to low-GT
  patches; pooled object ratios and F1 are reported alongside it.
- Only 10 val source groups and 63 patches; clustered CIs are correspondingly
  wide and should be read as uncertainty, not as a new gate.
