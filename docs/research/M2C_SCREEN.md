# M2c 0-GPU screen — weight-space interpolation (S3-013, §6)

Date: 2026-11-25 UTC
Protocol: registered `val1024`, StarDist `2D_versatile_fluo`, 63 patches
(`--num 630 --sample-stride 10`), bootstrap 2000 grouped by source prefix.
CPU only; no GPU, no Kaggle, no network, no test945. Gate v2 unchanged:
SHA-256 `15497d67aaf61d6e96f301cb27592eaf9af519fb897cbf087fb9052662ba2702`.

## Method

- Inputs: M2b-SEP e2 `c987602f…e7d67bd`, e6 `27a7bb5e…e6c770e` (both verified
  before use).
- Blend rule: only the 46-key `G` state dict. Floating tensors are averaged
  elementwise in float64 and cast back to the e6 dtype; integer buffers
  (`num_batches_tracked`) are copied from e6. Saved as a bare state dict.
- Primary (decision-bearing): `G = 0.5·G_e2 + 0.5·G_e6`.
- Descriptive only: alpha 0.25 / 0.75 weight on e6, and the uniform mean of
  e2..e6. All ran because control+primary took 25.7 min of the 90-min cap.

## Control reproduction

Raw e6 was re-evaluated with the identical evaluator and protocol, then
compared with `docs/research/m2b/m2b_e6_fullprior_val1024.json`
(SHA-256 `c47611c08cf73bfde762bce04a0457f6cbb0ab03ac2c319b6354fb03a744dfc0`).
Required tolerance 1e-9.

| aggregate key | fresh | stored | delta |
|---|---:|---:|---:|
| micro_F1 | 0.33335506645678675 | same | 0.0 |
| mean_count_error | 0.3277098212664572 | same | 0.0 |
| count_density_pearson | 0.9242414853936115 | same | 0.0 |
| mean_split_rate | 0.0637505431930005 | same | 0.0 |
| mean_merge_rate | 0.06621814181164645 | same | 0.0 |
| mean_pred_p99 | 45.96825396825397 | same | 0.0 |
| blank_output_rate | 0.0 | same | 0.0 |

**Control: PASS** (all deltas 0.0, within 1e-9). Total pred objects 58990,
total GT 48373 and total `merge_pred` 4157 also match exactly.

## Primary result vs gate v2

Micro F1 is the aggregate (pooled TP/FP/FN); location F1 is the mean per-image
Hungarian/IoU-0.5 score. Grouped CIs are source-prefix percentile bootstrap
(10 groups, 2000 resamples).

| item | primary alpha=0.5 | gate v2 | pass |
|---|---:|---:|---|
| micro F1 | 0.335257 | >=0.3256 | PASS |
| mean location F1 | 0.512787 | (reported) | — |
| mean count error | 0.347155 | <=0.30 | **FAIL** |
| density r | 0.925906 | >=0.90 | PASS |
| mean split rate | 0.069884 | <=0.0640 | **FAIL** |
| mean merge rate | 0.064746 | <=0.0627 | **FAIL** |
| merge_pred total / pred count | 4116 / 59920 | (coupling diagnostic) | — |
| mean pred p99 | 50.778 | <=80 | PASS |
| blank output rate | 0.0 | ==0 | PASS |

Grouped bootstrap 95% CI (mean metrics): F1 [0.2889, 0.3526], location F1
[0.4886, 0.5359], count error [0.2067, 0.5062], split [0.0635, 0.0768],
merge [0.0546, 0.0760]. The count and split gate failures are inside the
uncertainty band; the decision still uses the point estimate, as pre-registered.

Per-source-group mean F1 (primary): 0.2228, 0.2565, 0.3328, 0.3409, 0.3815,
0.3181, 0.2733, 0.3755, 0.3739, 0.3554 across the 10 source prefixes. No
single group drives the failure; the same low-F1 groups are low under the e6
control.

### Merge denominator coupling

`merge_rate = merge_pred / pred_count`. The blend reduced absolute `merge_pred`
from 4157 (e6) to 4116, but raised `pred_count` from 58990 to 59920, so the
mean merge rate fell only 0.066218 -> 0.064746 and remains above 0.0627. The
merge failure is not an artifact of a shrinking denominator; count also
worsened (0.3277 -> 0.3472), so this blend does not buy the M2c target.

## Descriptive blends (not decision-bearing)

| blend | micro F1 | loc F1 | count err | density r | split | merge | merge_pred / pred | p99 | blank |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| alpha 0.25 | 0.337702 | 0.517098 | 0.346258 | 0.927029 | 0.071114 | 0.063166 | 4050 / 59965 | 53.587 | 0 |
| alpha 0.75 | 0.335273 | 0.509740 | 0.338424 | 0.923159 | 0.066395 | 0.065879 | 4148 / 59527 | 48.270 | 0 |
| uniform e2..e6 | 0.347806 | 0.518492 | 0.390212 | 0.917133 | 0.071714 | 0.066583 | 4345 / 61700 | 46.762 | 0 |

None passes all thresholds. alpha 0.25 has the closest merge (0.063166, still
above 0.0627) but fails count and split; alpha 0.75 is closest on count/split
but still fails both and merge. The uniform mean improves F1 but worsens count.

## Verdict

**SCREEN_FAIL.** Gate rule (unchanged): `micro_F1 >= 0.3256`, `mean_count_error
<= 0.30`, `count_density_pearson >= 0.90`, `mean_split_rate <= 0.0640`,
`mean_merge_rate <= 0.0627`, `mean_pred_p99 <= 80`, `blank_output_rate == 0`;
all must pass. The primary alpha=0.5 blend passes F1 (0.335257), density
(0.925906), p99 (50.778) and blank (0), but fails count (0.347155 > 0.30),
split (0.069884 > 0.0640) and merge (0.064746 > 0.0627). Control reproduced
the stored e6 result exactly, so the evaluator is reconciled. Gate v2 SHA-256
`15497d67aaf61d6e96f301cb27592eaf9af519fb897cbf087fb9052662ba2702`.

**Next action:** log `SCREEN_FAIL`. GPU M2c is authorized by H7 (≤2.0 T4h) but
is **not launched by this screen**; the launch decision remains with the human
owner / PM. The result is evidence that the e2/e6 count-split-merge trade-off
is not a simple weight-space interpolation artifact.

## Artifacts

| artifact | SHA-256 |
|---|---|
| `docs/research/m2c/artifacts_sha256_20261125T141004Z.json` (all metric artifacts + scripts + log) | `07b63c0bbd21eae9abc631e91f8349713010531f5b43ccab2acc66a56f9fe038` |
| `docs/research/m2c/screen_result.json` | `c294106dac142413f7ef297bbbec5dfdcacf7f5856a40797c43d1163d6dcf683` |
| `docs/research/m2c/control_match.json` | `05db6b485dbb032889fd98cdfe213915469b9fc0d34a8a853fe3884ad3c65806` |
| `docs/research/m2c/screen_e6_control_fullprior_val1024.json` | `c71c0bb3fe24050abd2ea4fec455fd9e14112df87ba286e712bc981636eb443d` |
| `docs/research/m2c/screen_alpha050_fullprior_val1024.json` | `e149b706628ae265f0200f71e44409009165dbed4be5a734ad22bc74266bdc13` |
| `docs/research/m2c/screen_a025_fullprior_val1024.json` | `0d7d833a061878bc02ee31f976225f60eb63220d66a1651c7768b55c6a19fc5f` |
| `docs/research/m2c/screen_a075_fullprior_val1024.json` | `e636d023614d06280ff6b12e3b489881cd180a0f58457f8487cc135e7da72c3e` |
| `docs/research/m2c/screen_uniform_fullprior_val1024.json` | `58eb09c39979f591cce8c7f0fcc49f3d671fbec5dea34f21f0183f74d54485b8` |
| `docs/research/m2c/checkpoints/g_e2e6_a050.pt` | `6fc53c33bec2c2ef52a62bc267046c8f6b065731cd2522930d93f0dcbf59131a` |

Wall time: 3832 s (63.87 min) total; control+primary 1542 s (25.70 min),
within the 90-min cap. Runner log:
`logs/research/m2c_screen_20261125T130612Z.log`.
