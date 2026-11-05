# Results

> **CHANNEL AUDIT — 2026-10-23: corrected labels below.**
> The raw HEMIT RGB TIFF has **ch2=DAPI (blue), ch0=panCK (red), ch1=CD3
> (green)**. The legacy 512 model is the **real DAPI** model; the 1024 `ch0`
> forward/reverse models and R-006 are **panCK**. The 256 H5 was rebuilt on
> `ch2`; a corrected 1024 DAPI baseline now exists but is undertrained (see
> below). See
> [`CHANNEL_AUDIT.md`](CHANNEL_AUDIT.md). Do not use R-006 as DAPI.

## TL;DR

- The only near-paper-quality **H&E → DAPI** baseline is the legacy 512px
  200-epoch model (`ch2`); it is internal, non-paper protocol, and its
  provenance is verified (H5 target + HF SHA match). The corrected 1024 `ch2`
  baseline is valid but undertrained.
- The 1024 `ch0` forward/reverse run and R-006 are the **panCK ablation**. They
  are engineering baselines, not DAPI. Legacy `he2dapi` epoch199/200 are DAPI.
- The 256 H5 was rebuilt on `mihc[...,2]` on 2026-10-23 and verified; the
  loader ignores the stale 1024 `dapi` cache.
- A corrected 1024 `ch2` baseline now exists in both directions (2026-10-23),
  but it is **undertrained and not release quality**; the legacy 512 model
  remains the best forward DAPI checkpoint.
- R-007 (unpaired CycleGAN `ch2` 256) completed 12:13 UTC but is **invalid for
  selection**: the eval omitted FID/LPIPS and used a Tanh/[0,1] mismatch. The
  paired U-Net remains the reverse default; see `selection_reverse.md`.
- Paper targets are listed below for orientation; they are **not** results from
  this repository.
- Quick UAT on 2026-11-03 used external/schematic examples, not HEMIT: forward
  remains the limiting direction and needs object-aware improvement. See
  [`MODEL_IMPROVEMENT_WORKPLAN.md`](MODEL_IMPROVEMENT_WORKPLAN.md). This UAT is
  usability evidence, not a quantitative result or test945 access.

## Why the old metrics are invalid for DAPI

HEMIT label TIFFs are ordered:

```
ch0 = panCK (red)
ch1 = CD3   (green)
ch2 = DAPI  (blue)
```

The legacy 512 builder stored `mihc[..., 2]`, so that model learned H&E → DAPI.
The later 1024/256 builders stored `ch0`, so those models and R-006 learned
H&E → panCK. The legacy 512 checkpoint/metrics are therefore the real DAPI
baseline; the 1024 `ch0` metrics are the panCK ablation.

The correction is implemented in:

- `scripts/data/pack_hemit.py` (legacy 512 builder; `ch2`)
- `scripts/data/pack_hemit_1024.py` (`DAPI_CHANNEL = 2`)
- `scripts/data/crop_hemit_h5.py` (256 rebuild from `mihc[...,2]`)
- `src/models/datasets.py` (loader prefers `mihc[...,2]`)
- `tests/test_hemit_channels.py` (regression tests)

The 1024 `ch0` metrics remain only as an engineering ablation. They must not be
reported as DAPI performance.

## Paper reference (HEMIT, DAPI column)

From the HEMIT paper (Bian et al., 2024):

| Model | SSIM | Pearson | PSNR (dB) |
|---|---:|---:|---:|
| U-Net | 0.791 | 0.659 | 27.929 |
| Pix2Pix U-Net | 0.775 | 0.652 | 27.691 |
| Dual-branch | **0.815** | **0.716** | **28.610** |

Protocol notes from the paper/reference implementation:

- 1024 × 1024 patches.
- Adam, `lr=3e-5`, 50 epochs then linear decay (100 epochs total).
- `λ_L1=30`.
- Batch size 2 on a 16 GB V100.
- No random flips.
- InstanceNorm in the official dual-branch implementation.

## This repository

| Run | Target | Status | Metrics |
|---|---|---|---|
| Legacy CPU, 200 epochs, 512px | DAPI (`ch2`) | Real DAPI baseline | Full 630 val / 945 test: SSIM 0.739 / 0.789, Pearson 0.507 / 0.878, PSNR 29.23 / 30.65 dB |
| 1024px U-Net, `ch0` | panCK (`ch0`) | panCK ablation; not DAPI | Full 630 val / 945 test: SSIM 0.670 / 0.725, Pearson 0.255 / 0.611, PSNR 28.77 / 26.60 dB, Dice 0.104 / 0.449 |
| Corrected dual-branch | DAPI (`ch2`) | Not implemented | — |
| Reverse 1024, `ch0` | H&E from panCK | panCK→H&E ablation; not DAPI | 20 epochs @512 + 2×500 @1024; full 630/945 eval; not released |

## M2 manifest-pinned val630 validation (2026-11-02)

Both deployed artifacts were evaluated sequentially on CPU at their manifest
`patch_size=512`, using all 630 validation rows and 10,000 source-prefix cluster
bootstrap resamples (seed 20261102). Each JSONL has 630 rows across 10 source
prefixes. **These are source-prefix CIs, not patient-level CIs.** Test945 was not
read. Summaries: `docs/m2_{he2dapi,dapi2he}_val630.json`; per-image metrics:
`docs/m2_{he2dapi,dapi2he}_val630_per_image.jsonl`.

| Direction / artifact | Metric | Mean | 95% source-prefix CI |
|---|---|---:|---:|
| H&E→DAPI, legacy epoch200 | L1 ↓ | 0.02523 | 0.02382–0.02670 |
| | PSNR dB | 29.23 | 28.90–29.54 |
| | SSIM | 0.7389 | 0.7261–0.7510 |
| | Pearson | 0.5072 | 0.4611–0.5553 |
| | pixel Dice @0.1 | 0.1526 | 0.1395–0.1674 |
| DAPI→H&E-like, Stage2.5b epoch20 | L1 ↓ | 0.10536 | 0.09677–0.11371 |
| | PSNR dB | 17.60 | 16.93–18.31 |
| | SSIM | 0.4672 | 0.4278–0.5078 |
| | Pearson | 0.6906 | 0.6463–0.7356 |

The forward aggregates reproduce the historical val630 baseline. Reverse val50
and val630 are different subsets and must not be compared as if identical. The
full-set reverse SSIM remains weak; retain the experimental **H&E-like
visualization** label and do not promote it. Pixel Dice is not object-level
nuclear utility. M2 still requires object-level forward evaluation, blinded
reverse hallucination review, and representative patch UAT before test945 or a
release decision.

## M2 object-level nuclei proxy + blinded GT review (2026-11-02)

Added by **DeepSeek** because the completed val630 pixel metrics did not answer
whether translated DAPI preserves nuclei, and no ground-truth review artifact
existed. This is a **proxy**, not a validated pathology detector or AR-09
clinical evidence. The frozen Otsu+watershed segmenter is applied identically to
real and predicted DAPI; objects are matched one-to-one by Hungarian assignment
at IoU >= 0.5. Scope is val630 only; test945 was not read.

| Metric | Mean | 95% source-prefix CI |
|---|---:|---:|
| Object precision | 0.0646 | 0.0501–0.0791 |
| Object recall | 0.0640 | 0.0512–0.0767 |
| Object F1 | 0.0636 | 0.0499–0.0772 |
| Count absolute error | 30.47 | 24.35–37.70 |
| Count relative error | 0.1967 | 0.1310–0.2756 |

Micro object F1 is 0.0615. Mean GT count is 226.1 vs predicted 214.0 (total
142,455 vs 134,797), and per-image count-density Pearson is **0.929**. Thus
cell-density patterns are preserved, but strict nucleus-level overlap is poor:
translated DAPI is blurred/expanded relative to real DAPI.

The object check also catches failures hidden by pixel means: 25/630 patches have
F1 0; seven predict <=2 objects despite 8–353 GT objects. Several of these have
high pixel SSIM (e.g. index 29: SSIM 0.9046, GT 7 vs pred 16), because blank or
near-blank predictions match a low-signal background. Pixel metrics alone are
therefore insufficient.

**Blinded GT review packs:** `docs/review_m2/{he2dapi,dapi2he}/` each contain 16
evenly sampled val cases, individual `cases/case_XX.png`, and a contact sheet
showing `Input | A | B`. A/B order is shuffled independently per case; the
separate `key.json` must not be opened before scoring. Real HEMIT DAPI/H&E is
ground truth; the other panel is synthetic. Pathologist scoring is still
required. Artifacts: `docs/m2_he2dapi_nuclear_object_val630.json` and
`_per_image.jsonl`.

## Quick patch UAT (2026-11-03)

**Added by DeepSeek because the user completed the representative patch UAT and
the result changes the model-improvement priority.** This was a quick visual
check through the production-built UI, not a protocol-controlled benchmark.
Outputs are `data/test/synthetic_he2dapi.png` and
`data/test/synthetic_dapi2he.png`.

- **Inputs:** `data/examples/he_example.png` is an external maxpmx H&E example,
  not HEMIT; `data/examples/dapi_example.png` is schematic/sparse with much
  higher contrast than HEMIT DAPI. Both are OOD relative to the training data.
- **User assessment:** DAPI→H&E is recognizable and promising but needs
  improvement; H&E→DAPI needs substantially more work.
- **Observed artifacts:** forward output is very dark/low-contrast with faint,
  blobby nuclei; reverse output is noisy and over-saturated with limited eosin
  and tissue architecture.
- **Measured ranges (8-bit):** synthetic forward mean 4.30 / p99 25 versus HEMIT
  DAPI example mean 13.36 / p99 37; synthetic reverse mean 133.53 / p99 249
  versus input DAPI mean 24.79. These support the usability concern but are not
  DAPI accuracy measurements because no aligned ground truth exists for the
  external inputs.
- **Validity:** not test945, not FID/LPIPS, not a pathologist score, and not a
  model promotion. The known val630 object F1 of 0.0636 independently shows a
  genuine nucleus-instance problem, so the forward concern is not only OOD input.

The improvement plan is
[`MODEL_IMPROVEMENT_WORKPLAN.md`](MODEL_IMPROVEMENT_WORKPLAN.md). Its first
phase repairs UAT inputs/display, RGB-DAPI preprocessing, evaluator calibration,
true-SSIM/schedule correctness, and checkpoint ranking before any new GPU spend.

## Legacy 512 DAPI re-verification (2026-10-23)

Checkpoint `resources/models/checkpoints/he2dapi/checkpoint_epoch200.pt`
(SHA-256 `6789d7d244cc6ac93dffd98a30ed2c17498aa7ee6081560dedac5173b44042aa`)
was re-evaluated with the corrected loader (which reads `mihc[...,2]`) on the
legacy 512 val H5, 50 center crops:

| n | FID ↓ | LPIPS ↓ | PSNR | SSIM | Pearson | L1 |
|---:|---:|---:|---:|---:|---:|---:|
| 50 | 146.27 | 0.2468 | 29.52 | 0.7662 | 0.5323 | 0.0221 |

This strongly supports the audit: the legacy 512 model predicts nuclei/DAPI,
not panCK. The full 630/945 numbers in the table above came from the same
`ch2` target.

Artifact provenance also verified: `hemit_{train,val}_512.h5["dapi"]` is
exactly equal to `mihc[...,2]` (array-equal), and the public HF generator
`he2dapi_unet_epoch169.pt` (SHA-256 `c87751…e2afdc`) has 46/46 tensors exactly
equal to local `checkpoint_epoch169.pt["G"]`. Re-run full splits before release.

## Corrected 1024 `ch2` baseline — both directions (2026-10-23)

Run: `bikasash/he-dapi-paired-ch2-1024-both`, Kaggle T4, 14 epochs at 512 on
the 1024 H5 (8,000 MB train, centered to 512) followed by 2 × 500 steps at
1024, forward then reverse. Code dataset `bikasash/he-dapi-code-dapi-1024`
updated 04:53 UTC; loader target verified as `mihc[...,2]` (MAE 0.0, corr 1.0).
Kernel COMPLETE at 08:55 UTC, both directions exit 0. No full-split claim yet;
all numbers are the first 50 validation crops at the listed resolution.

| Run | px | FID ↓ | LPIPS ↓ | PSNR | SSIM | Pearson | L1 ↓ | Dice |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Legacy 512 DAPI (200 ep) | 512 | **146.27** | **0.2468** | **29.52** | 0.7662 | 0.5323 | **0.0221** | — |
| Forward ch2 pretrain | 512 | 184.73 | 0.4044 | 27.54 | 0.7431 | 0.2877 | 0.0296 | 0.0381 |
| Forward ch2 fine-tune | 1024 | 215.38 | 0.3899 | 27.91 | **0.7733** | **0.5515** | 0.0250 | 0.0828 |
| Reverse ch2 pretrain | 512 | 372.22 | 0.5908 | 15.13 | 0.4619 | 0.6448 | 0.1613 | — |
| Reverse ch2 fine-tune | 1024 | **282.92** | **0.5317** | **15.42** | **0.4891** | **0.6644** | **0.1505** | — |

Checkpoints:
`resources/models/checkpoints/he2dapi_ch2_1024/checkpoint_last.pt`
(SHA-256 `78b15ef5…52ebd5`) and
`resources/models/checkpoints/dapi2he_ch2_1024/checkpoint_last.pt`
(SHA-256 `5f930960…a870f98`). JSON:
`docs/metrics_ch2_1024_forward_val50.json`,
`docs/metrics_ch2_1024_reverse_val50.json`, and the two `*_pretrain512_*` files.

Interpretation: the corrected forward model is **not better than legacy 512**
on FID/LPIPS/PSNR/L1 and has only 500 native-resolution fine-tune steps; the
reverse model is an improvement over the invalid panCK reverse baseline on every
reported metric but remains visibly weak (SSIM 0.489, PSNR 15.42). Neither is
release quality. Training caveats: DISTS was disabled by a `use_dists` logic
bug, pretrain ran at 512 on a 1024 file, and there was no val-based checkpoint
selection.

## First 1024 baseline (panCK target — invalid for DAPI)

Run: Kaggle T4, 20 epochs at 512 (3,717 pairs) then 2×500 steps at 1024.
Checkpoint: `resources/models/checkpoints/he2dapi_dapi_1024/checkpoint_last.pt`
(SHA-256 `871560a1…b4103d`). Target: panCK `ch0` — **not DAPI**. No Macenko.

| Split | n | SSIM | Pearson | PSNR | Dice |
|---|---:|---:|---:|---:|---:|
| val | 630 | 0.670 | 0.255 | 28.77 | 0.104 |
| test | 945 | 0.725 | 0.611 | 26.60 | 0.449 |

## First reverse DAPI → H&E baseline

Run: Kaggle T4, 20 epochs at 512 then 2×500 steps at 1024, using the same
paired HEMIT data and budget as forward. Checkpoint:
`resources/models/checkpoints/dapi2he_1024/checkpoint_last.pt`
(SHA-256 `dbe6ebde…f634d`). Output is RGB H&E.

| Split | n | SSIM | Pearson | PSNR | L1 |
|---|---:|---:|---:|---:|---:|
| val | 630 | 0.437 | 0.521 | 15.18 | 0.1449 |
| test | 945 | 0.593 | 0.576 | 15.79 | 0.1270 |

This is **not release quality**. The low SSIM/PSNR indicates blur and/or color
mismatch, and only 1,000 steps were run at 1024. Dice is intentionally `null`
for RGB H&E. The next pass inspects qualitative grids, then tests longer 1024
fine-tuning plus perceptual/color losses before comparing against unpaired
CycleGAN/CUT.

FID + LPIPS (50 val crops, 512px, Inception pool3 / AlexNet):

| Run | Target | val FID ↓ | val LPIPS ↓ | PSNR | SSIM |
|---|---|---:|---:|---:|---:|
| Forward 1024 baseline | panCK ch0 (invalid for DAPI) | 77.14 | 0.1407 | 33.88 | 0.728 |
| Reverse 1024 baseline | H&E from panCK ch0 (invalid for DAPI) | 313.18 | 0.6051 | 13.25 | 0.496 |

The reverse FID/LPIPS are far worse than forward, consistent with the low
output contrast (fake std ≈ 0.09 vs real ≈ 0.18). JSON:
`docs/metrics_dapi_1024_baseline.json`, `docs/metrics_dapi2he_1024_baseline.json`.

## Forward quality pass (colour + gradient) — panCK `ch0`, negative result

Run: `bikasash/he-dapi-he2dapi-quality-1024`, 4 epochs at 1024 (batch 1,
grad-accum 8, lr 3e-5) seeded from the **panCK `ch0`** forward 1024 baseline
(JSON target `DAPI ch0`; not a ch2 DAPI experiment), adding `color_weight=5`,
`grad_weight=2` on top of the existing losses. 50 val crops:

| Checkpoint | px | FID ↓ | LPIPS ↓ | PSNR | SSIM | L1 ↓ |
|---|---:|---:|---:|---:|---:|---:|
| Forward 1024 baseline | 256 | **48.52** | **0.1145** | **36.66** | **0.7438** | **0.0198** |
| Forward quality 4-epoch | 256 | 74.66 | 0.1166 | 35.54 | 0.713 | 0.0234 |
| Forward 1024 baseline | 512 | 77.14 | 0.1407 | 33.88 | 0.728 | 0.0214 |
| Forward quality 4-epoch | 512 | 89.32 | 0.1412 | 32.49 | 0.664 | 0.0259 |

The colour/gradient pass did **not** improve DAPI translation and slightly
degraded every metric. The baseline remains the default forward checkpoint.
Likely causes: colour-statistic loss overfitting the training slides (the val
slide differs), no val-based checkpoint selection, and only 4 epochs at a
constant lr. Next: lower `color_weight`, select on val FID/SSIM, and/or move to
the dual-branch architecture. JSON: `docs/metrics_dapi_quality_1024_256.json`,
`docs/metrics_dapi_quality_1024.json`.

The reverse quality pass is also a negative result (same 4-epoch recipe, 50 val
crops at 512px):

| Checkpoint | FID ↓ | LPIPS ↓ | PSNR | SSIM | L1 ↓ |
|---|---:|---:|---:|---:|---:|
| Reverse 1024 baseline | **313.18** | 0.6051 | **13.25** | **0.496** | **0.2009** |
| Reverse quality 4-epoch | 334.85 | **0.5988** | 12.95 | 0.458 | 0.2053 |

Train losses fell monotonically (G 11.59 → 11.02) while val FID/PSNR/SSIM
worsened: the pass fit the training slides, not the held-out slide. Keep the
baseline reverse checkpoint as the comparison point for the CycleGAN run.
JSON: `docs/metrics_dapi2he_quality_1024.json`.

## Unpaired CycleGAN, external H&E domain (MHIST)

Run: `bikasash/he-dapi-cyclegan-dapi2he-1024`, 10 epochs at 256, batch 4,
grad-accum 2, ResNet-9 generators + PatchGAN discriminators. The H&E domain was
MHIST (3,152 patches), the DAPI domain HEMIT train. 50 HEMIT val crops at 256:

| Model | Target domain | FID ↓ | LPIPS ↓ | PSNR | SSIM | L1 ↓ |
|---|---|---:|---:|---:|---:|---:|
| Paired reverse baseline | HEMIT H&E | **342.98** | **0.5904** | **13.17** | **0.4941** | **0.2056** |
| CycleGAN (MHIST H&E) | MHIST H&E | 362.34 | 0.6999 | 10.76 | 0.2324 | 0.2488 |

The unpaired run is worse on every metric, but this comparison is confounded:
the generator learned MHIST H&E colour/texture while the FID reference is HEMIT
H&E. Alignment metrics (PSNR/SSIM) are meaningless for an unpaired model.
JSON: `docs/metrics_dapi2he_cyclegan_256.json`.

A second CycleGAN run with **HEMIT H&E as the unpaired domain** is launched
(`bikasash/he-dapi-cyclegan-hemit-dapi2he-1024`, `configs/cyclegan_hemit_dapi2he.yaml`)
so the paired-vs-unpaired comparison uses the same target distribution.

This is **not** paper-level: paper U-Net is SSIM 0.791 / Pearson 0.659.
The val/test gap is large and likely reflects slide/domain differences plus
limited fine-tuning. It is a plumbing baseline, not a claim of DAPI quality.

## Corrected ch2 paired reverse @256 (R-007 reference)

Checkpoint `resources/models/checkpoints/dapi2he_ch2_1024/checkpoint_last.pt`
(the corrected 1024 fine-tune) evaluated on the first 50 `hemit_val_256.h5`
crops at 256 px, 2026-10-23 09:59 UTC. This is the correct paired reference for
the unpaired R-007 comparison:

| Model | Target | FID ↓ | LPIPS ↓ | PSNR | SSIM | L1 ↓ |
|---|---|---:|---:|---:|---:|---:|
| Paired reverse ch2 1024 @256 | H&E | **285.29** | **0.5129** | **15.45** | **0.4772** | **0.1548** |

JSON: `docs/metrics_ch2_1024_reverse_256_val50.json`. The same checkpoint at
native **1024 px** gives FID 282.92 / LPIPS 0.5317 / SSIM 0.4891
(`docs/metrics_ch2_1024_reverse_val50.json`); always state the resolution.
The older `342.98 / 0.5904` reference is **ch0 panCK**; do not compare R-007
against it. R-007 reports 630 rows, but its FID/LPIPS use the first 50
(`eval_offline` default `metric_num=50`), matching this reference; verify
`metric_n=50` in its JSON.

## R-007 — HEMIT 256px CycleGAN (`ch2`; invalid for selection)

Run: `bikasash/he-dapi-cyclegan-ch2-256-r-007` v1, 10 epochs, 929 steps/epoch,
batch 4 × accum 2, AMP, `hemit_{train,val}_256.h5` only (`HE: 0 files + H5`,
`synthetic=False`), `ch2` verified against `mihc[...,2]`; exit 0 at
2026-10-23 12:13 UTC. Checkpoint `cyclegan_G_last.pt` SHA-256
`815023a0…9e4857`.

| Model | Target | FID ↓ | LPIPS ↓ | PSNR | SSIM | L1 ↓ | Pearson |
|---|---|---:|---:|---:|---:|---:|---:|
| Paired reverse ch2 1024 @256 | H&E | **285.29** | **0.5129** | **15.45** | **0.4772** | **0.1548** | 0.6286 |
| CycleGAN R-007 @256 | H&E | **null** | **null** | 8.45† | 0.2215† | 0.3449† | -0.2984† |

†Invalid: the kernel eval omitted `--metrics fid,lpips`, and the generator's
Tanh output (`[-1,1]`) was compared directly with `[0,1]` targets. A 5-crop spot
check with correct denormalization gives PSNR 12.25 / SSIM 0.3698 / Pearson
-0.2975, still far below the paired reference. The 10-epoch run is also
undertrained. **R-007 is not a valid architecture verdict; paired U-Net remains
default.** See `docs/selection_reverse.md`.

Archived invalid JSON: `docs/metrics_cyclegan_ch2_256_r007_invalid.json`.
Code fixes after the run: `ResnetGenerator` now ends in `Sigmoid`; future kernel
evals pass `--metrics fid,lpips`. Legacy Tanh CycleGAN checkpoints are invalid
under the fixed code.

## R-006 — HEMIT 256px CycleGAN (panCK `ch0`; invalid for DAPI)

Run: `bikasash/he-dapi-cyclegan-hemit-dapi2he-256`, 10 epochs, 929
steps/epoch, batch 4 × accum 2, AMP, HEMIT `hemit_{train,val}_256.h5` only
(`HE: 0 files + H5`, `synthetic=False`), exit 0 at 2026-10-22 18:55 UTC.

Local 50-crop val evaluation (same first 50 crops as the paired baseline):

| Model | Target | FID ↓ | LPIPS ↓ | PSNR | SSIM | L1 ↓ | Pearson |
|---|---|---:|---:|---:|---:|---:|---:|
| Paired reverse 1024 @256 | H&E | 342.98 | 0.5904 | 13.17 | 0.4941 | 0.2056 | 0.4856 |
| CycleGAN HEMIT 256 | H&E | 367.97 | 0.5948 | 11.37 | 0.2216 | 0.2292 | 0.1596 |

**Both models were trained on `ch0`, which is panCK, not DAPI.** This table is
therefore a panCK→H&E comparison, not the reverse DAPI comparison. Do not use
it to select the DAPI architecture. The full 630-crop JSON (no FID/LPIPS) is
L1 0.2543, PSNR 10.61, SSIM 0.2051, Pearson 0.1537.

## Evaluation protocol

The baseline used the official split:

- Validation: 630 pairs.
- Test: 945 pairs.
- Report SSIM, Pearson correlation, PSNR, and nuclei Dice.
- Record the exact H5 file, checkpoint, normalization, and target channel in the
  metrics JSON.
- Keep per-image outputs or hashes so the numbers can be audited.

**Correction (2026-10-23):** the legacy 512 model is **DAPI (`ch2`)**, and the
1024 `ch0` model is the panCK ablation. The paragraphs above that say otherwise
are frozen pending the ADR-014 rewrite. The legacy 512 DAPI model's full-split
metrics are val SSIM 0.7389 / Pearson 0.5072 and test SSIM 0.7890 / Pearson
0.8781; these are the numbers closest to the paper's DAPI target. See
[`CHANNEL_AUDIT.md`](CHANNEL_AUDIT.md) and
[`ABLATION_PANCK.md`](ABLATION_PANCK.md) (the latter title is now misleading;
it documents the real DAPI run and will be renamed after approval).

## Stage 2.5b — long 1024 fine-tunes (2026-10-24)

Both runs: Kaggle T4, 20 epochs at 1024px, batch 1 × grad-accum 8, lr 3e-5,
fp32, no colour/gradient losses, real-SSIM validation (`L1 + 0.25*(1-SSIM)`).
Forward seeded from legacy 512 epoch 200; reverse seeded from the corrected
1024 reverse baseline. All numbers are the first 50 validation crops.

| Run | Best ep | FID ↓ | LPIPS ↓ | PSNR | SSIM | Pearson | L1 ↓ | Dice |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Legacy 512 DAPI | 200 | **146.27** | **0.2468** | **29.52** | 0.7662 | 0.5323 | **0.0221** | 0.1638 |
| Forward 1024 baseline | 2 | 215.38 | 0.3899 | 27.91 | 0.7733 | 0.5515 | 0.0250 | 0.0828 |
| **Forward 1024 Stage 2.5b** | **17** | 169.53 | 0.2706 | 28.86 | **0.7771** | **0.5851** | 0.0237 | **0.2018** |
| Reverse 1024 baseline | 2 | 282.92 | 0.5317 | 15.42 | 0.4891 | 0.6644 | 0.1505 | — |
| Reverse 1024 Stage 2.5 (colour/grad) | 4 | 284.27 | 0.5221 | 15.24 | 0.5024 | 0.6654 | 0.1520 | — |
| **Reverse 1024 Stage 2.5b** | **20** | **239.18** | **0.4875** | **15.84** | **0.5181** | **0.6919** | **0.1447** | — |
| Reverse 1024 Stage 2.5b ext | 22 | 250.35 | 0.4929 | **15.93** | 0.5082 | 0.6882 | **0.1393** | — |

Interpretation:

- **Forward:** the long run improves **every** metric over the 1024 baseline
  (FID −45.85, LPIPS −0.1193, Dice +0.119) and beats legacy 512 on
  SSIM/Pearson/Dice, but **not** on FID/LPIPS/PSNR/L1. Caveat: legacy is 512,
  the new model is 1024; a fair 1024-vs-1024 legacy comparison is still needed.
  Legacy 512 remains the perceptual/FID default; the new 1024 model is the
  best high-resolution/nuclei option.
- **Reverse:** the clean long recipe improves **every** metric over both the
  1024 baseline and the Stage 2.5 colour/grad run. It is still far from the
  paper target (SSIM 0.785 / PSNR 28.3) and remains visibly weak.
- **Reverse extension (epochs 21-30):** diminishing returns. Epoch 22 improved
  the composite val score (0.2622), L1 (0.1393) and PSNR (15.93), but worsened
  FID (250.35 vs 239.18), LPIPS (0.4929 vs 0.4875), SSIM (0.5082 vs 0.5181)
  and Pearson (0.6882 vs 0.6919) vs epoch 20. Keep epoch 20 as the perceptual
  reverse default; epoch 22 is the L1/PSNR alternative. Stop extending reverse.
- Checkpoints: forward best SHA `3850b8ba…523f72`, reverse best SHA
  `652438e1…0fd108`; local JSONs
  `docs/metrics_stage25b_forward_best_val50_local.json` and
  `docs/metrics_stage25b_reverse_best_val50_local.json`.

### Fair 1024 comparison — legacy 512 checkpoint run at 1024 (2026-10-25)

The legacy 512 model is fully convolutional, so it can be evaluated on the same
1024 val crops. This removes the cross-resolution caveat:

| Forward model | px | FID ↓ | LPIPS ↓ | PSNR | SSIM | Pearson | L1 ↓ | Dice |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Legacy 512 @512 | 512 | 146.27 | **0.2468** | 29.52 | 0.7662 | 0.5323 | 0.0221 | 0.1638 |
| **Legacy 512 @1024** | **1024** | **129.99** | 0.2977 | 28.25 | 0.6562 | 0.5846 | 0.0289 | **0.4315** |
| Stage 2.5b 1024 | 1024 | 169.53 | 0.2706 | **28.86** | **0.7771** | **0.5851** | **0.0237** | 0.2018 |

At the same 1024 resolution, the legacy 512 checkpoint has the **best FID
(129.99)** and **best nuclei Dice (0.4315)**; the Stage 2.5b 1024 fine-tune
wins LPIPS/PSNR/SSIM/L1. The fine-tune traded nuclei accuracy and perceptual
texture for pixel fidelity. **Legacy 512 remains the forward DAPI default**;
the 1024 fine-tune is not a replacement. Next forward work must preserve Dice
(e.g. stronger nuclei loss, from-scratch 1024 training), not just L1/SSIM.
JSON: `docs/metrics_legacy512_at1024_val50_local.json`.

## Stage 2.5c — soft-Dice forward probe (2026-10-27)

Kaggle T4, 4 epochs at 1024, seed legacy epoch 200, soft-threshold nuclei Dice
weight 10. All four checkpoints were evaluated locally on the same first 50 val
crops with hard-threshold Dice; FID/LPIPS were not computed because no epoch met
the biological eligibility gate.

| Epoch | L1 ↓ | SSIM ↑ | PSNR ↑ | Pearson ↑ | Hard Dice ↑ | Selection |
|---:|---:|---:|---:|---:|---:|---|
| 1 | 0.0279 | 0.7439 | 28.49 | **0.5883** | **0.4242** | **biological-best trade-off** |
| 2 | 0.0261 | **0.7517** | 28.66 | 0.5814 | 0.3724 | composite-best (L1+SSIM) |
| 3 | 0.0260 | 0.7454 | 28.71 | 0.5807 | 0.3978 | — |
| 4 | **0.0259** | 0.7455 | **28.73** | 0.5866 | 0.4133 | — |
| Legacy @1024 | 0.0289 | 0.6562 | 28.25 | 0.5846 | **0.4315** | incumbent |
| Stage 2.5b @1024 | **0.0237** | **0.7771** | **28.86** | 0.5851 | 0.2018 | pixel-fidelity alternative |

**Decision: no extension, no promotion.** Soft Dice recovers most of the lost
thresholded Dice (0.2018→0.4242 at epoch 1), but no epoch reaches legacy 0.4315.
The L1+SSIM best-checkpoint rule misses the biological-best epoch, confirming
that checkpoint selection must include the intended biological utility. Pixel
metrics also regress from Stage 2.5b. Keep legacy as forward default.

Caveat: the subsequent code review found discriminator-gradient contamination in
the paired trainer (`src/models/train_paired.py:110-161`). These are useful
empirical results, not a clean optimizer/architecture ablation. Fix and test that
issue before any new paired run. JSONs: `docs/metrics_stage25c_epoch{1,2,3,4}_val50.json`.

## U-001 — shared-trunk warm-start pilot (2026-10-28)

One generator (6,179,524 parameters) with a shared morphology trunk and
direction-specific stems, heads, and BatchNorm, initialized by merging the
legacy-200 forward teacher and the Stage2.5b-20 reverse teacher. T4, 512px, two
epochs, batch 2 × accumulation 4, lr 3e-5, GAN 1 / L1 100 / SSIM 10, no nuclei
term. The discriminator-gradient and accumulation-tail fixes were covered by
regression tests (61 passed, 1 skipped, 3 deselected).

| Model | Direction | L1 ↓ | SSIM ↑ | PSNR ↑ | Pearson ↑ | Dice ↑ |
|---|---|---:|---:|---:|---:|---:|
| Separate teacher | H&E→DAPI (512) | **0.0221** | **0.7662** | **29.52** | **0.5323** | **0.1638** |
| U-001 best ep1 | H&E→DAPI (512) | 0.0236 | 0.7560 | 28.89 | 0.4709 | **0.0603** |
| Separate teacher | DAPI→H&E (512) | **0.1451** | **0.5131** | **15.89** | **0.6505** | — |
| U-001 best ep1 | DAPI→H&E (512) | 0.1549 | 0.4478 | 15.29 | 0.6338 | — |

**Decision: reject this merged-initialization path; keep separate models.** The
forward Dice collapse (0.1638→0.0603) and reverse SSIM drop (0.5131→0.4478) fail
the pre-registered non-inferiority gates. Epoch 2 worsened forward Dice to
0.0388 and reverse SSIM to 0.4281. This is not a valid from-scratch test of
U-001: averaging independently trained trunks already damaged both directions
(initial forward Dice 0.2696, reverse SSIM 0.1255) and pixel-only adaptation
could not recover them. Do not spend FID/LPIPS or extend this run.

Checkpoint: `checkpoint_best.pt` SHA `231325f7…9b0e`. JSONs:
`docs/metrics_u001_best_he2dapi_512_val50.json`,
`docs/metrics_u001_best_dapi2he_512_val50.json`;
reverse teacher comparator:
`docs/metrics_stage25b_reverse_best_512_val50.json`.

## Phase 0 input/display correctness (2026-11-03, no GPU)

The quick UAT exposed a preprocessing/display confound independent of model
quality. Fixed in the working tree:

- **RGB DAPI now uses the blue channel**, matching HEMIT `mihc[...,2]`; the old
  Rec.601 luma conversion mapped pure blue 255 to ~29. Grayscale DAPI is passed
  through unchanged (`src/models/infer.py:to_dapi_uint8`).
- **Raw output is preserved.** The API still returns the raw DAPI PNG. The UI
  provides a 0.5–99.5 percentile preview with a raw toggle and always downloads
  the raw file, so a correctly sparse/dark DAPI is not mistaken for an empty
  output.
- **Parity evidence:** fast grayscale/RGB channel tests and a real H5 →
  grayscale PNG → backend decode → channel-extraction test pass; the targeted
  suite passed 11 tests (1 slow deselected) plus the real-artifact slow test.
  Frontend production build passed.
- **Normalization contract:** training uses raw RGB H&E `/127.5 - 1` and
  `mihc[...,2]` DAPI `/255 * 2 - 1`; no Macenko step is active in the paired
  configs. The manifest's stale reverse “luma” string was corrected to
  `mihc[...,2]`.
- **Same-patch evidence:** val `he[0]` + pinned epoch200 gives raw DAPI mean
  6.17/255, p99 26, max 43; the 0.5–99.5 preview window is levels 1–29.
  Artifacts: `data/test/p0_2_hemit_raw_dapi.png`,
  `data/test/p0_2_hemit_preview_dapi.png`, metadata
  `docs/p0_2_dapi_display.json`.

This does not change model quality and is not a new model result. It proves the
dark raw output is a display/normalization issue rather than an empty
prediction.

## Phase 0 independent nuclei evaluator (2026-11-04, no GPU)

Added an isolated Python 3.11 evaluation environment pinned by
`requirements-eval.txt` (`stardist 0.9.2`, `csbdeep 0.8.2`,
`tensorflow-cpu 2.18.1`, `torch 2.15.0+cpu`). The serving venv is unchanged.
`src/models/eval_nuclear.py` now supports Otsu or StarDist, source-stratified
sampling, split/merge, centroid error/shift, 10 px location F1, blank-output and
registration flags, plus reverse nuclear-location/saturation/hallucination
metrics.

Source-stratified val sample: every 10th patch, 63 patches, all 10 source
groups, no test945.

| Direction | Metric | Value (source-prefix 95% CI) |
|---|---|---|
| H&E→DAPI | IoU F1 | 0.0728 (0.0573–0.0893) |
| H&E→DAPI | 10 px location F1 | 0.2418 (0.2133–0.2721) |
| H&E→DAPI | count error | 26.2% (20.9–33.9%) |
| H&E→DAPI | count-density Pearson | 0.877 |
| H&E→DAPI | split / merge rate | 6.1% / 9.3% |
| H&E→DAPI | matched centroid error | 4.37 px |
| DAPI→H&E-like | location F1 | 0.4815 (0.4256–0.5355) |
| DAPI→H&E-like | location precision / recall | 0.962 / 0.329 |
| DAPI→H&E-like | median matched centroid distance | 1.64 px |
| DAPI→H&E-like | blank output / counterfactual pass | 0% / 7 of 7 |

Interpretation: forward count density is broadly right, but nuclei are largely
mislocalized or wrongly shaped at the object level. Reverse finds a conservative
subset of nuclei with high precision and tight alignment but low recall; the
StarDist H&E detector visibly misses nuclei, so reverse recall is a lower bound.
Artifacts: `docs/p0_3_stardist_he2dapi_val63.json`,
`docs/p0_3_stardist_dapi2he_val63.json`, and
`docs/review_p0_3_detectors/contact_sheet.png` (manual scoring pending). This is
screening evidence, not AR-09/clinical validation.

## Phase 0 training-correctness repair (2026-11-04, no GPU)

- **True SSIM:** `SSIMLoss` is now a local differentiable Gaussian-window SSIM
  (window 11, sigma 1.5, data range 1.0) instead of the kornia-or-L1/cosine
  fallback. It matches `skimage` with Gaussian weights/sample-covariance off in
  tests and fails closed on shape, size, or non-finite input.
- **LR schedule:** `lr_for_epoch()` consumes `scheduler` from the training
  config (`none`, `linear_decay`, `cosine`). The actual per-epoch LR is applied
  to both optimizers, stored in the checkpoint, and written to
  `val_history.jsonl`. The dual-branch schedule now declares start/end 100/200;
  the quality config explicitly declares `scheduler: none`.
- **Selection:** validation writes `val_history.jsonl`; training writes
  `selection_shortlist.json` containing the top-k pixel-score candidates and
  status `PIXEL_SHORTLIST_NOT_FINAL`. Final selection still requires P0.3 object
  re-ranking; `checkpoint_best.pt` is not a release decision.
- **Provenance:** checkpoints now record seed, config SHA-256, data file
  identity/hash (or a documented size limit), git revision, SSIM backend, and
  detector version.
- **Smoke:** 20 steps/epoch, 2 epochs, 256 px, ngf 16, seed 7, CPU: exit 0, LR
  decayed `1e-4` to `0`, 2 val history rows, 2-candidate shortlist. Fast suite:
  87 passed, 1 skipped, 4 deselected.
- `--max-steps` smoke runs no longer create `logs/train_done.flag`, so partial
  runs cannot look complete to cron/keepalive.

## P0.5 — zero-GPU candidate re-rank (2026-11-04)

Val63 at native 1024, source-stratified, StarDist 2D_versatile_fluo/HE,
bootstrap 2000. The 512 protocol was not used for this comparison because
several 1024-trained candidates produced dim outputs that triggered a StarDist
Clipper abort; P0.3 512 numbers remain a separate baseline. Checkpoints not in
the manifest are recorded as `UNMANIFESTED_OR_MISMATCH`.

Forward (IoU micro F1 / location F1 / count error / density r):

| Candidate | micro F1 | location F1 | count err | density r |
|---|---:|---:|---:|---:|
| legacy e200 | **0.1328** | 0.2710 | **0.268** | **0.787** |
| legacy e169 | **0.1348** | 0.2767 | 0.428 | 0.655 |
| Stage2.5b best | 0.1018 | 0.2368 | 0.380 | 0.608 |
| Stage2.5c e1 | 0.1102 | 0.2872 | 0.400 | 0.754 |
| Stage2.5c e2 | 0.1072 | 0.2884 | 0.440 | 0.772 |
| Stage2.5c e3 | 0.1153 | **0.3147** | 0.511 | 0.775 |
| Stage2.5c e4 | 0.1159 | 0.3052 | 0.499 | 0.758 |

Reverse (location F1 / precision / recall / median centroid distance / GT-H&E F1
/ counterfactual):

| Candidate | loc F1 | prec | rec | cdist px | GT-H&E F1 | counterfactual |
|---|---:|---:|---:|---:|---:|---:|
| Stage2.5b e20 | **0.5196** | 0.9920 | **0.3584** | **1.50** | **0.5716** | **7/7** |
| Stage2.5 baseline | 0.2961 | 0.9963 | 0.1803 | 3.04 | 0.4768 | 1/7 |
| ch2-1024 | 0.2692 | 0.9944 | 0.1621 | 2.69 | 0.4250 | 0/7 |

**Decision:** keep legacy epoch200 forward and Stage2.5b epoch20 reverse. No
better existing artifact was recovered. Stage2.5c's location-F1 gain does not
compensate for its IoU/count regression. Artifacts: `docs/p0_5/`.

## P0.6 — bidirectional failure map (2026-11-04)

Script `scripts/analyze_p0_6.py`; outputs `docs/p0_6/`. In-domain val63 only;
OOD is not scored because the only external data is the non-HEMIT quick UAT.
Nucleus size is a DAPI-Otsu foreground/count proxy, not a measured area.

- Forward: 0 dark/blank, 0 registration, 0 merge flags at the 0.15 threshold,
  1 possible background-invention flag. F1/count error are worst in low-density
  patches (`0.081`/`0.511`) and low-H&E-intensity patches (`0.071`/`0.530`);
  high density raises F1 (`0.166`) but also merges (`0.101` merge rate). Atlas
  shows over-prediction in a sparse/stromal field and merged dense nuclei.
- Reverse: 0 displacement >5 px, 0 saturation >=1%, 0 blank, 0 GT-H&E-invention
  flags at the `<0.3` screen. Location F1 is worst with high density (`0.443`,
  cdist `1.75 px`) and low H&E intensity (`0.435`, cdist `1.83 px`). Atlas shows
  under-detected synthetic nuclei and a saturated white-field artifact for
  manual review.
- These are screening flags, not AR-09/clinical evidence. Manual atlas scoring
  remains the Phase 0 human gate.
