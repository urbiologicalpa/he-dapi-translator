# M2-CAL result — count calibration follow-up

Date: 2026-11-19 UTC
Kernel: `bikasash/he-dapi-m2cal-512` v1, 8/8 epochs, **3568 s = 0.99 T4h**
(≤2 cap). Checkpoints pulled to `/home/bikash/kaggle_m2cal_output` (832 MB).
Pre-registration: `docs/M2_LAUNCH.md`. Test945 untouched.

## Verdict

**DO_NOT_PROMOTE.** The M1 e1 seed evaluated correctly has count error 0.369
(967 vs 768 GT); within M2 the count loss lowers it to 0.338 by e5. But **no
epoch passes gate v2**: the best-count epoch (e5) misses F1 (0.311), and the
best-F1 epoch (e1) misses count (0.369), split (0.0714) and merge (0.0665).

## Evaluation protocol correction (important)

The earlier M1 "full-field prior sensitivity" used `--num 63` on rows 0..62 of
`hemit_val_registered_he_nuclei_1024_eval63.h5`. That file has only **63
populated rows at indices 0, 10, 20, …, 620**; rows 1..62 are zero. The first-63
run therefore fed blank priors for 56/63 patches and is **not** a valid
full-field result.

Correct protocol, used here and matching M0/M1's val1024 definition:

```bash
--h5 data/processed/hemit_val_registered_1024.h5 \
--num 630 --sample-stride 10 --patch-size 1024 --detector stardist
```

63 patches (indices 0,10,…,620), all priors populated, Bootstrap 2000. The
full-field prior is the primary deployment-representative input; the 512
center-prior (center-padded to 1024 by the evaluator) is the secondary
comparability view.

## Primary: full-field 1024 prior (63 patches, val1024)

Gate: F1 ≥0.3256, count ≤0.30, density ≥0.90, split ≤0.0640, merge ≤0.0627,
p99 ≤80, blank 0.

| ep | F1 | count | density | split | merge | p99 | pred/GT |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | **0.3587** | 0.3695 | 0.9161 | 0.0714 | 0.0665 | 47.63 | 967/768 |
| 2 | 0.3502 | 0.4498 | 0.9151 | 0.0726 | 0.0651 | 44.90 | 1022/768 |
| 3 | 0.3346 | 0.4042 | 0.9294 | 0.0689 | 0.0658 | 40.97 | 993/768 |
| 4 | 0.3390 | 0.4589 | 0.9252 | 0.0757 | 0.0646 | 40.22 | 1031/768 |
| 5 | 0.3107 | **0.3382** | 0.9322 | **0.0602** | **0.0606** | 39.29 | 944/768 |
| 6 | 0.3239 | 0.4126 | 0.9353 | 0.0715 | 0.0611 | 38.17 | 1001/768 |
| 7 | 0.3345 | 0.4958 | 0.9183 | 0.0794 | 0.0617 | 39.92 | 1056/768 |
| 8 | 0.3343 | 0.4890 | 0.9256 | 0.0816 | 0.0615 | 38.81 | 1055/768 |

All blank rates 0. No epoch passes every threshold. e5 is the only epoch with
count <0.35 and split/merge passing, but F1 0.311 <0.3256. e1 has the best F1
but fails count, split and merge.

## Secondary: 512 center prior (center-padded, val1024)

| ep | F1 | count | density | split | merge | p99 |
|---:|---:|---:|---:|---:|---:|---:|
| 1 | 0.3149 | 0.3660 | 0.7868 | 0.0681 | 0.0691 | 38.90 |
| 3 | 0.2855 | 0.3794 | 0.7584 | 0.0625 | 0.0639 | 34.81 |
| 5 | 0.2436 | 0.3559 | 0.6698 | 0.0513 | 0.0550 | 33.60 |

The center prior still fails F1/density on val1024; it confirms the earlier M1
center-prior result and is consistent with the full-field prior being the
stronger input.

## Interpretation

- The count loss works directionally: within M2, count error falls from 0.369
  (e1) to 0.338 (e5), and split from 0.0714 to 0.0602, but F1 falls from 0.359
  to 0.311 and count remains above 0.30. No epoch unites the two.
- The old M1 0.483/0.0789 "full-field" numbers came from the invalid first-63
  run and are superseded; do not use them as the M2 baseline.
- There is an F1/count trade-off across epochs: later epochs lower count but
  lose F1; no single checkpoint clears both.
- This is a **partial improvement, not a pass**. Do not tune
  `count_aux_weight` or pick e5 post hoc as a promotion; gate v2 is unchanged.

## Follow-up (CPU, exploratory)

A fixed generated-DAPI StarDist threshold was tested with GT frozen at the
default. e1 at prob 0.7 reaches F1 0.399 / count 0.202 / density 0.955 / split
0.036 but merge rises to 0.088; e5 at 0.5 passes count/split/merge but F1 is
0.316. NMS changes merge <0.01. No fixed operating point passes gate v2; merge
is not threshold-fixable. See `docs/research/M2_THRESHOLD_DIAGNOSIS.md`.

## Artifacts

- Checkpoints: `/home/bikash/kaggle_m2cal_output/checkpoints/he2dapi_m2cal_512/`
  (`checkpoint_epoch1..8.pt`; e3 SHA `fff26958…`)
- Metrics: `docs/research/m2/m2_e{1..8}_fullprior_val1024.json`,
  `docs/research/m2/m2_e{1,3,5}_centerprior_val1024.json`
- Kernel log: `/home/bikash/kaggle_m2cal_output/he-dapi-m2cal-512.log`
- Config SHA `edec75da…`; code bundle SHA `80a1396e…`; seed SHA `a6e1fc07…`
- Budget: 0.99 T4h used; Stage 3 total 3.07/9, remaining 5.93.
