# M1 soft-prior result — registered val1024 / StarDist

Date: 2026-11-18 (evaluation 12:06–15:28 UTC, local CPU)
Status: **COMPLETE — DO_NOT_PROMOTE**
Gate v2 SHA-256: `15497d67aaf61d6e96f301cb27592eaf9af519fb897cbf087fb9052662ba2702`
Target: micro F1 >= **0.3256** (1.25 x legacy registered 0.2605)
Verdict: **DO_NOT_PROMOTE** under both the as-built center prior and the
post-hoc full-field prior; see the sensitivity section for the latter.
Artifacts: `docs/research/m1/sp1_e{1..16}_object_val1024.json`,
`docs/research/m1/sp1_e{1..16}_object_val1024_per_image.jsonl`,
`logs/m1/sp1_e{1..16}_object.log`

## Run

- Kernel `bikasash/he-dapi-softprior-512` v1, T4, COMPLETE.
- 16/16 epochs; logs finished at stream time 7475 s = **2.08 T4h** (cap 3).
- Seed: legacy `checkpoint_epoch200.pt`, SHA
  `6789d7d244cc6ac93dffd98a30ed2c17498aa7ee6081560dedac5173b44042aa`.
- Config SHA `cd78afe83d5a637aa933f82310504d2d10e1e745ee85362e3327e77e6b102bb9`.
- Source: 4 channels (HE RGB + registered H&E-nuclei prior); D `in_ch 5`;
  `warm_start_not_exact_control`, prior filter zero-init.
- Best pixel checkpoint: e14, score 0.0502, L1 0.0159, SSIM 0.8629, n=63.
  Pixel ranking was **not** the model decision; all 16 were object re-ranked.

## Evaluator correction (transparency)

The 512 prior is a **center crop** of the 1024 field, not a downscale
(correlation 0.97 at offset 256,256; downscale correlation 0.36). The first
evaluation pass upscaled the prior 512->1024, which misaligned every nucleus;
those early numbers are superseded. `src/models/eval_nuclear.py` now
center-pads a smaller prior (zero outside) and was rerun for all 16 epochs.
Regression tests: `tests/test_eval_nuclear.py` 15 passed.

## Object re-rank (registered val1024, StarDist `2D_versatile_fluo`, 63 patches)

| ep | F1 | prec | rec | count | density | split | merge | p99 | blank |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | **0.3089** | 0.2763 | 0.3503 | 0.4340 | **0.7865** | 0.0730 | 0.0625 | 36.56 | 0 |
| 2 | 0.3052 | 0.2735 | 0.3453 | 0.4374 | 0.7712 | 0.0695 | 0.0644 | 39.40 | 0 |
| 3 | 0.2785 | 0.2492 | 0.3157 | 0.4613 | 0.7352 | 0.0675 | 0.0549 | 38.27 | 0 |
| 4 | 0.2888 | 0.2554 | 0.3321 | 0.4702 | 0.7610 | 0.0734 | 0.0572 | 39.24 | 0 |
| 5 | 0.2501 | 0.2251 | 0.2814 | 0.4681 | 0.6818 | 0.0619 | 0.0500 | 38.89 | 0 |
| 6 | 0.2690 | 0.2378 | 0.3098 | 0.4832 | 0.7315 | 0.0713 | 0.0539 | 39.70 | 0 |
| 7 | 0.2728 | 0.2350 | 0.3251 | 0.5770 | 0.6679 | 0.0699 | 0.0566 | 45.37 | 0 |
| 8 | 0.2834 | 0.2461 | 0.3341 | 0.5355 | 0.6993 | 0.0706 | 0.0584 | 42.11 | 0 |
| 9 | 0.2669 | 0.2307 | 0.3166 | 0.5549 | 0.7013 | 0.0657 | 0.0589 | 48.05 | 0 |
| 10 | 0.2722 | 0.2348 | 0.3237 | 0.5660 | 0.6684 | 0.0636 | 0.0624 | 44.89 | 0 |
| 11 | 0.2814 | 0.2440 | 0.3324 | 0.5368 | 0.6834 | 0.0675 | 0.0624 | 41.19 | 0 |
| 12 | 0.2714 | 0.2356 | 0.3200 | 0.5297 | 0.7147 | 0.0633 | 0.0623 | 46.97 | 0 |
| 13 | 0.2778 | 0.2412 | 0.3275 | 0.5385 | 0.6468 | 0.0634 | 0.0649 | 44.65 | 0 |
| 14 | 0.2758 | 0.2385 | 0.3271 | 0.5489 | 0.6592 | 0.0633 | 0.0655 | 42.71 | 0 |
| 15 | 0.2829 | 0.2470 | 0.3310 | 0.5003 | 0.7363 | 0.0676 | 0.0622 | 41.67 | 0 |
| 16 | 0.2788 | 0.2418 | 0.3290 | 0.5343 | 0.7001 | 0.0653 | 0.0624 | 41.43 | 0 |

Best object candidate: **e1**, F1 0.3089, checkpoint SHA
`a6e1fc074a2ef7d5f405a5637634e9f57f9a7317c41f397a19480de7ec7bd2f3`,
result SHA `aa4d95519f7885b89027849b4572d05e90e1b0ea986185e7fc4415d6d919d104`.

## Gate v2 — best candidate e1

| Item | Target | e1 | Verdict |
|---|---:|---:|---|
| micro F1 | >=0.3256 | 0.3089 | FAIL |
| density r | >=0.90 | 0.7865 | FAIL |
| count error | <=0.30 | 0.4340 | FAIL |
| split | <=0.0640 | 0.0730 | FAIL |
| merge | <=0.0627 | 0.0625 | pass |
| mean p99 | <=80 | 36.56 | pass |
| blank regression | none | 0 | pass |

**No candidate passes.** All 16 epochs exceed the count-error ceiling
(best 0.4340) and fall below density r 0.90 (best 0.7865), so the gate cannot
be met by another checkpoint from this run. e1 also misses micro F1 and split.

## Interpretation

- M1 e1 is +18.6% micro F1 over legacy registered (0.2605), short of the
  pre-registered +25% bar.
- e1 is +2.6% over F1-e12 (0.3011) on the same protocol, but e12 remains worse
  on count/split/merge; neither is promotable.
- The object metric peaks at e1 and declines with later epochs while pixel
  SSIM rises, consistent with the prior channel improving appearance without
  improving nucleus instances. Mean predicted count at e1 is 974 vs 768 GT
  (+27%), i.e. the model over-segments/over-predicts.
- The registered prior build and 4-channel plumbing are valid; this result is
  a model/loss/selection failure, not a mask-alignment failure.
- 2.08 of 3 M1 T4h used. No new GPU run is authorized by this result.
- No test945 read, no promotion, no public claim.

## Follow-up (not launched)

- Diagnose prior-channel utilization (zero-init kernel norm, ablation e1 with
  prior zeroed, prior-only baseline).
- Address count calibration/over-prediction before another paid run; the
  count guardrail failed by a wide margin in every epoch.
- Any extension or new M1 arm needs a fresh user decision and budget entry.

## Full-field prior sensitivity (post-hoc, not a threshold change)

The 512 prior covers only the center of a 1024 field. To check whether the
center-only input caused the failure, a full-field prior was computed for the
63 evaluated val indices with the same frozen StarDist H&E detector at 1024
(`data/processed/hemit_val_registered_he_nuclei_1024_eval63.h5`, SHA
`0f44524c74dbf88d5c0db65aab0d5285b05d1d21e9003f2cb0e6d33758d7b6eb`;
manifest SHA `f29e796e8622c3a68960eba8dbae9d27a9dd06d8db87cc41a3fc78e085ce8b43`).
This is a sensitivity analysis, not a change to the pre-registered protocol.

| ep | F1 | count | density | split | merge | p99 |
|---|---:|---:|---:|---:|---:|---:|
| 1 | **0.3480** | 0.4830 | **0.9125** | 0.0789 | 0.0627 | 43.46 |
| 2 | 0.3399 | 0.5225 | 0.9120 | 0.0799 | 0.0617 | 44.43 |
| 3 | 0.3120 | 0.5581 | 0.9092 | 0.0774 | 0.0564 | 41.08 |
| 4 | 0.3154 | 0.5785 | 0.8941 | 0.0797 | 0.0558 | 41.14 |
| 5 | 0.2871 | 0.5233 | 0.8638 | 0.0670 | 0.0548 | 39.30 |
| 14 | 0.2778 | 0.5919 | 0.6836 | 0.0636 | 0.0637 | 40.49 |

Result SHA (e1): `b93ab8b5f130d9a01336a2fdf8edba1b55534fe3b107eda01223d882bcab563a`.

> **CORRECTION 2026-11-19:** the table above is **invalid** and must not be
> cited. It used `--num 63` on rows 0..62, but the prior H5 is populated only at
> indices 0,10,20,…,620; 56 of the 63 rows were blank. The correct val1024
> protocol is `--h5 hemit_val_registered_1024.h5 --num 630 --sample-stride 10
> --patch-size 1024`. Re-run on M2-CAL (same file, correct indices) gives
> M1-e1-seeded epoch 1 F1 **0.3587**, count **0.3695**, density **0.9161**,
> split **0.0714**, merge **0.0665**, p99 **47.63**; see
> `docs/research/M2_CAL_RESULT.md`. The M1 verdict (**DO_NOT_PROMOTE**) is
> unchanged because count/split/merge still fail.

**Corrected e1 (val1024, stride 10): F1 0.3587 and density 0.9161 pass, p99
and blank pass.** It fails **count error 0.3695 > 0.30**, **split 0.0714 >
0.0640**, and **merge 0.0665 > 0.0627**; mean predicted count is 967 vs 768 GT
(+26%). The M1 verdict is unchanged: **DO_NOT_PROMOTE**.

Interpretation: the full-field prior improves object F1 and density, but the
remaining defects are count calibration and split/merge. These are the targets
of M2-CAL; the old 0.483/0.0789 values came from the invalid first-63 run and
must not be cited.
