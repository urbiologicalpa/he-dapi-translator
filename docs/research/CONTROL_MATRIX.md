# M0 control matrix — registered val1024 / StarDist

Date: 2026-11-17 (results generated 14:10–14:40 UTC, local CPU)
Status: **COMPLETE**
Pre-registration: `docs/M0_CONTROL_MATRIX_LAUNCH.md`
Gate v2 SHA-256: `15497d67aaf61d6e96f301cb27592eaf9af519fb897cbf087fb9052662ba2702`
Script: `scripts/eval_control_matrix.sh`
Summary: `docs/research/control_matrix/SUMMARY.txt`
SHA-256: `f473dd0340b3514b7e790724a32e176c00d137b09aed9c19d03a57fb73e9a658`

## Protocol

- Data: `data/processed/hemit_val_registered_1024.h5`, 63 patches
  (`--num 630 --sample-stride 10`), SHA-256 `2f339c4cf2d17d3bd349492acd6bbd719a353a293191f15e93cd341cf762443a`.
- Detector: StarDist `2D_versatile_fluo` (stardist 0.9.2 / TF 2.18.1), identical
  on GT and prediction; one-to-one Hungarian matching, IoU >= 0.5.
- Bootstrap: 2000 resamples grouped by source prefix (10 groups; prefixes are not
  verified patient IDs).
- No GPU, no Kaggle, no test945.

## Results

| Model | micro F1 | F1 CI95 (grouped) | loc F1 | count err | density r | split | merge | p99 | blank |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|
| legacy e200 | 0.2605 | [0.2132, 0.2753] | 0.3660 | 0.2951 | 0.7905 | 0.0640 | 0.0627 | 40.78 | 0 |
| F1 e12 | **0.3011** | [0.2571, 0.3199] | **0.4379** | 0.3164 | **0.8706** | 0.0776 | 0.0802 | 39.35 | 0 |
| Stage 2.5b e17 | 0.1863 | [0.1558, 0.1988] | 0.3005 | 0.4150 | 0.6113 | 0.0798 | 0.0695 | 28.65 | 0 |

Artifact SHA-256:

- legacy `a5b815cd8e02adcd269141c40254c2a70aeab00b11fe0edcf520d900147fe93a`
- F1 e12 `a5e6a4b560ce0c8b7038b8a4a086c65c461d77d59b59feef312bb5304bde16c4`
- Stage 2.5b e17 `63a038b1327388c3678c9f86198fe43872d2e39f4ae9990b744e6ab6116efdda`

The local F1-e12 micro F1 **0.3011** matches the earlier Kaggle rebuild result,
so the Kaggle/local registered-H5 hash difference did not change the metric.

## Gate v2 (pre-registered, legacy e200 = control)

Rule: `micro_F1 >= 1.25 * legacy_registered_F1; density_r >= 0.90;
count_error <= 0.30; split <= legacy_registered_split; merge <=
legacy_registered_merge; mean_p99 <= 80; no blank regression`.

Computed absolute F1 target: **0.3256** (1.25 x 0.2605).

| Item | Target | legacy e200 | F1 e12 | Stage 2.5b e17 |
|---|---|---|---|---|
| micro F1 | >=0.3256 | 0.2605 FAIL (control) | 0.3011 **FAIL** | 0.1863 **FAIL** |
| density r | >=0.90 | 0.7905 FAIL | 0.8706 **FAIL** | 0.6113 **FAIL** |
| count err | <=0.30 | 0.2951 PASS | 0.3164 **FAIL** | 0.4150 **FAIL** |
| split | <=0.0640 | 0.0640 baseline | 0.0776 **FAIL** | 0.0798 **FAIL** |
| merge | <=0.0627 | 0.0627 baseline | 0.0802 **FAIL** | 0.0695 **FAIL** |
| p99 | <=80 | 40.78 PASS | 39.35 PASS | 28.65 PASS |
| blank | no regression | 0 PASS | 0 PASS | 0 PASS |

## Decision

- **F1 e12: DO_NOT_PROMOTE.** Misses F1 target, density, count, split, and merge.
- **Stage 2.5b e17: DO_NOT_PROMOTE.** Misses F1, density, count, split, merge.
- **Legacy e200 remains the control and default.** It is not gate v2 compliant
  (density 0.7905), but it is the reference for relative improvement.

## Corrected interpretation

The earlier "+94.3%" compares F1-e12 on registered val (0.3011) with F1-e12 on the
old misregistered val (0.1550). It is **not** a comparison against legacy. On the
matched registered protocol:

- F1-e12 vs legacy: F1 **+15.6%** (not +94%), location F1 +19.6%, density +10.1%
  relative (still below 0.90), but count error **+7.2% worse**, split **+21.4%
  worse**, merge **+27.9% worse**.
- Legacy also improves under registration; the earlier legacy number (0.1328)
  was measured on the misregistered split.
- The first-order defect was still data registration; the second-order gap is
  object separation (splits/merges) and count calibration, not raw F1.

This raises the M1 bar: it must beat legacy by **25% micro F1** on the matched
protocol, not merely beat 0.166. If M1 improves splits/merges but not F1, that is
partial evidence for M2 centre/boundary supervision, not a promotion.

## Caveats

- StarDist proxy is independent but not pathology-validated; it does not satisfy
  AR-09 and does not replace the human reader study.
- Source-prefix groups are not verified patient IDs; CIs are cluster-bootstrap
  approximations.
- `test945` remains sealed. No model was promoted.
