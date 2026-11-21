# Bidirectional Virtual Staining of H&E and DAPI: An Evidence-Gated Study with Negative Results and a Research-Use Toolkit

**Authors:** B. K.¹ (author details to be completed before submission)

**Affiliation:** ¹Independent research. Correspondence: to be completed.

**Date:** 13 November 2026

**Status:** Preprint. Not peer reviewed. Research use only; not a diagnostic device.

---

## Abstract

Virtual staining can synthesize one microscopy modality from another, but a credible bidirectional system requires independent, object-level validation of each direction. We report an evidence-gated engineering study on the public HEMIT cohort (5,292 aligned H&E–multiplex immunofluorescence pairs; 3,717/630/945 split). We first corrected a channel-provenance error: the legacy 512-pixel H&E→DAPI model is the genuine DAPI model, whereas several 1024-pixel runs had been trained on panCK and are ablations, not DAPI results. We then built a reproducible object-aware evaluator using independent StarDist detectors, grouped source-prefix bootstrap intervals, and pre-registered gates. The legacy H&E→DAPI model reaches SSIM 0.739/0.789 and PSNR 29.23/30.65 dB on the 630/945 splits, but only micro object F1 0.1328 on a 63-patch source-stratified 1024-pixel validation protocol. Forward improvements failed. H&E-nuclei prior distillation reached micro F1 0.1396 (+5.1% relative, target +25%) while worsening count calibration; adding instance supervision reduced merges (0.122→0.073) but caused over-splitting and count error 0.42–0.50. A 16-epoch cosine schedule that changed only training length peaked at epoch 12 with micro F1 0.1550 (+16.7%), passing the count guard (0.271) but failing density (r=0.872) and split/merge non-inferiority (0.097/0.092); epoch 16 regressed to 0.1496. In the reverse direction, a 4-epoch DAPI→H&E-like fine-tune reached nuclear location F1 0.5878–0.5952. Adding aligned panCK gave no measurable gain over a mismatched-channel sham (0.5952 vs 0.5912; confidence intervals overlap), establishing DAPI-only as the information ceiling for the measured gate. On a second paired cohort (maxpmx, 4,192 H&E–DAPI pairs), the legacy model drops to micro object F1 0.048 and the HEMIT-tuned F1 checkpoint to 0.026 under the screening proxy, indicating substantial domain shift and task-specific overfitting; that cohort is used only as an out-of-distribution screen because its packed split is not source-disjoint. No model in this study was selected or tuned on the 945-patch test split. We document and package the evaluation protocol, negative results, failure atlases, and a research-use toolkit, and argue that object-level gates and explicit negative results are necessary for progress in bidirectional virtual staining.

**Keywords:** virtual staining; H&E; DAPI; immunofluorescence; image-to-image translation; nuclei detection; evaluation; negative results; reproducibility

---

## 1. Introduction

Computational virtual staining aims to replace or supplement chemical staining with learned image translation. A system that maps hematoxylin and eosin (H&E) to DAPI and DAPI to H&E-like morphology would let researchers move between nuclear and tissue-level views without a second physical section. HEMIT provides spatially aligned H&E and multiplex immunofluorescence (panCK, CD3, DAPI) patches for this problem (Bian et al., 2024).

The two directions are not symmetric. H&E→DAPI can be assessed quantitatively because real DAPI is available: the question is whether the generated DAPI preserves nuclei and their locations. DAPI→H&E is harder to score because “H&E-like” appearance has no unique ground truth; nuclear preservation, saturation, and hallucination must be measured separately, and the output must not be described as recovered H&E.

This paper reports what we built and what failed. Our contributions are:

1. **Provenance correction.** We show that HEMIT channel order is `ch0=panCK`, `ch1=CD3`, `ch2=DAPI`, and that the legacy 512 model is the real DAPI baseline. Several 1024 runs previously described as DAPI were panCK ablations; we reclassify them.
2. **Object-aware evaluation.** We pair independent StarDist detectors with Hungarian matching, 10-pixel location matching, split/merge rates, count calibration, saturation/blank statistics, and grouped source-prefix bootstrap intervals. Pixel metrics are secondary.
3. **Pre-registered gates.** Forward and reverse experiments are judged against gates fixed before launch, including a +25% relative object-F1 target and non-inferiority guards.
4. **Negative results.** H&E-nuclei prior distillation, instance supervision, their combination, and panCK conditioning do not produce a release-quality model. We quantify the failure modes rather than hiding them in pixel averages.
5. **A research-use toolkit.** The repository contains the data pipeline, training/evaluation code, manifests, failure atlases, and a Docker/FastAPI/UI surface suitable for non-diagnostic research use.

We do not claim clinical utility, a recovered-H&E product, or a bidirectional release. No model in this study was selected on the 945-patch test split.

---

## 2. Related Work

HEMIT (Bian et al., 2024) introduced aligned same-section H&E and multiplex immunofluorescence patches and reported a dual-branch CNN/Swin model with SSIM 0.815, Pearson 0.716, and PSNR 28.610 dB in its DAPI column. Those are external reference numbers, not results from this work; our protocol and compute differ. The HEMIT benchmark is forward-only and does not establish a reverse direction.

Paired image translation is commonly implemented with U-Net (Ronneberger et al., 2015) or pix2pix-style conditional GANs (Isola et al., 2017). Unpaired translation with CycleGAN (Zhu et al., 2017) is attractive when aligned pairs are scarce, but it provides no direct pixel correspondence and complicates object-level validation. We therefore retain a paired U-Net baseline and treat an unpaired comparison as a separate, lower-priority branch.

Nuclei detection with StarDist (Schmidt et al., 2018) provides an independent, pretrained object detector. Using it identically on real and generated images reduces dependence on a hand-tuned threshold, although detector bias remains a limitation. Structural similarity (Wang et al., 2004) and perceptual metrics are reported only as diagnostics.

---

## 3. Data and Channel Provenance

### 3.1 Cohort and splits

HEMIT contains 5,292 aligned H&E–mIF patch pairs at 1024×1024 pixels from 10 source groups. We use the official split of 3,717 training, 630 validation, and 945 test patches. The test split is reserved and was not read in any experiment reported here.

**Table 1. Data splits and use.**

| Split | Patches | Use in this paper |
|---|---:|---|
| Train | 3,717 | Model fitting and training-only auxiliary targets |
| Validation | 630 | Pixel validation, object evaluation (63-patch stride-10 subset) |
| Test | 945 | **Reserved**; not used for model selection in this study |

The source-stratified validation subset evaluates every 10th patch (63 patches) and covers all 10 sources. Bootstrap resampling is clustered by source prefix; these prefixes are not verified patient identifiers, so intervals are a lower bound on patient-level uncertainty.

**Second paired cohort (external screen only).** `maxpmx/dataset_dapi-he` contributes 4,192 paired H&E–DAPI patches at 512×512 under Apache-2.0. Its packed split is random rather than source-disjoint, and only eight filename prefixes carry multiple patches; 2,470 of 2,478 prefixes are singletons. It is therefore not used for training or model selection. We report a zero-shot out-of-distribution (OOD) screen to quantify domain shift, and treat it as a warning signal rather than an external-validation benchmark.

### 3.2 Channel audit

The raw HEMIT RGB TIFF stores `ch0=panCK` (red), `ch1=CD3` (green), and `ch2=DAPI` (blue). The legacy 512-pixel H5 builder stored `mihc[...,2]`, so the legacy model is the real H&E→DAPI baseline. Several later 1024-pixel builders stored `mihc[...,0]`; those runs, and the associated public artifacts, are panCK ablations and must not be reported as DAPI performance.

**Table 2. Channel provenance and consequences.**

| Artifact family | Stored target | Interpretation |
|---|---|---|
| Legacy 512 (`he2dapi`, epoch 200) | `mihc[...,2]` | Genuine H&E→DAPI baseline |
| 1024 `ch0` forward/reverse runs | `mihc[...,0]` | panCK ablation; not DAPI |
| Corrected 256 H5 | rebuilt on `mihc[...,2]` | Valid DAPI-derived small-scale data |
| R1 reverse conditioning | DAPI + `mihc[...,0]` panCK; sham = index+1 | Information-ceiling test |

The correction is enforced in the data builders, loader precedence, and regression tests. The H5 files are authoritative; example-image fallbacks are treated as bugs for evaluation.

---

## 4. Methods

### 4.1 Models and training recipes

Both directions use a compact U-Net generator with `ngf=64` and a three-layer PatchGAN discriminator with `ndf=64`. The forward generator maps 3-channel H&E to 1-channel DAPI; the reverse generator maps 1-channel DAPI to 3-channel H&E-like output. Generators and discriminators are trained adversarially with pixel and structural losses.

The forward recipe uses L1 weight 25, SSIM weight 10, and GAN weight 1. The reverse recipe uses L1 weight 50, SSIM weight 10, and GAN weight 1. Fine-tunes use 512-pixel patches, batch size 1 with gradient accumulation 8, Adam (`lr=2e-5` forward, `3e-5` reverse), and four epochs from a declared seed checkpoint. Four epochs is a screening budget, not a converged schedule: it bounds each hypothesis to about one T4-hour and keeps the object gate comparable across recipes. A separate F1 study changed only the schedule (16 epochs, cosine decay from `2e-5` to zero) to test whether the four-epoch results were under-trained; it peaked at epoch 12 and is reported in §5.2. A local differentiable Gaussian-window SSIM is used and fails closed on invalid inputs. Checkpoints record seed, config hash, data identity, code revision, SSIM backend, and detector version.

**H&E-nuclei prior distillation (training only).** An independent StarDist `2D_versatile_he` detector is run on training H&E at a low probability threshold (0.05). Its binary masks supervise the generated DAPI through a Tversky term (`α=0.7`, `β=0.3`) plus background suppression. The prior is never used at inference, so the deployed model remains a 3-channel H&E→DAPI generator. Weight 5 (A2) and weight 20 (A2b) were tested.

**Instance supervision (training only).** A small auxiliary head consumes the generated DAPI and predicts foreground, centre, and boundary maps. Targets are computed from the real DAPI by distance-transform peaks and a one-pixel boundary ring; the loss combines BCE and soft Dice. The head is discarded at inference. Weight 5 was combined with prior weights 20 and 10 (A3).

**Channel conditioning (reverse only).** For R1, the reverse generator receives DAPI plus one extra channel read from `mihc[ch]`. The matched arm uses panCK (`ch0`); the sham arm reads panCK from the next index, giving a spatially mismatched control. A one-channel seed filter is expanded across the extra input channels for a fair initialization.

The two directions remain separate models; no shared bidirectional network is claimed.

### 4.2 Evaluation protocol

Evaluation is performed at 1024×1024 on the 63-patch source-stratified validation subset, with no test-split access.

- **Detectors.** StarDist `2D_versatile_fluo` segments DAPI; StarDist `2D_versatile_he` segments H&E-like images. Otsu/watershed is retained as a continuity proxy. Detector identity and thresholds are recorded.
- **Object metrics.** One-to-one Hungarian matching at IoU ≥ 0.5 gives precision, recall, and F1; strict micro F1 pools all objects. A 10-pixel centroid tolerance gives location precision/recall/F1, separating “right place” from “right shape.” We also report median centroid distance, split and merge rates, count absolute/relative error, and count-density Pearson correlation.
- **Rendering and failure metrics.** Blank-output rate, saturated-pixel fraction, black fraction, and a blank-input hallucination counterfactual are recorded. The counterfactual passes if a blank DAPI input produces at most one detected nucleus and a non-degenerate intensity range.
- **Uncertainty.** Grouped source-prefix bootstrap with 2,000 resamples; intervals are reported for primary metrics.
- **Gates.** Forward promotion requires a 25% relative object-F1 improvement over the matched control with a confidence interval excluding no improvement, count-density r ≥ 0.90, count error ≤ 0.30, split/merge not worse than the incumbent, hard Dice non-inferior, and no pixel/blank regression. Reverse promotion requires nuclear-location preservation, acceptable morphology review, and no increase in saturation, blank, or hallucination failures. FID/LPIPS are diagnostics only.

### 4.3 Robustness safeguards

StarDist's C++ polygon clipper can abort the process on flat or saturated images instead of raising a Python exception. We added fail-safe segmentation wrappers: a degenerate image (standard deviation below 1.0, or H&E saturation above 95%) returns an empty label map. This prevents an evaluator crash from being mistaken for a model result. Evaluation also fails closed on missing channels or manifest mismatches unless explicitly overridden.

---

## 5. Results

### 5.1 Baseline verification and evaluator calibration

The legacy 512-pixel H&E→DAPI model was re-verified with the corrected loader. On the full 630/945 splits it reaches SSIM 0.739/0.789, Pearson 0.507/0.878, and PSNR 29.23/30.65 dB. On 50 validation crops at 512 pixels it reaches FID 146.27, LPIPS 0.2468, PSNR 29.52 dB, SSIM 0.7662, Pearson 0.5323, and L1 0.0221. The 1024-pixel panCK ablation is weaker and is not a DAPI result.

**Table 3. Reference baselines.**

| Model | Target | Val SSIM | Test SSIM | Val PSNR | Test PSNR |
|---|---|---:|---:|---:|---:|
| Legacy 512 U-Net, epoch 200 | DAPI | 0.739 | 0.789 | 29.23 | 30.65 |
| 1024 U-Net, `ch0` | panCK | 0.670 | 0.725 | 28.77 | 26.60 |
| Reverse 1024, `ch0` | H&E-like from panCK | 0.437 | 0.593 | 15.18 | 15.79 |

Detector calibration on real validation DAPI showed that Otsu and StarDist agree closely: count Pearson 0.940, mean 10-pixel location F1 0.733, and mean counts 199.7 vs 200.2. The forward object-F1 failure is therefore a genuine model localization/shape failure, not merely an evaluator ceiling.

![Figure 1. Forward failure atlas. The panels separate low-density over-prediction and dense-field merge failures. These are screening examples on validation data, not clinical evidence.](figures/fig1_forward_failure_atlas.png)

**Figure 1.** Forward H&E→DAPI failure atlas on source-stratified validation patches. Errors concentrate in low-density/low-H&E-intensity fields (over-prediction) and dense fields (merged nuclei).

### 5.2 Forward experiments

All forward experiments start from the legacy epoch-200 generator and are judged on the same 63-patch protocol. No model is selected on the test split, and the new experiments do not read it.

**Table 4. Forward object-aware results (val63/1024).** Best epoch per arm shown; legacy is the incumbent and control.

| Experiment | Epoch | Micro F1 | Loc F1 | Count err | Density r | Split | Merge | Verdict |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| Legacy e200 | 200 | 0.1328 | 0.271 | 0.268 | 0.787 | 0.074 | 0.076 | Incumbent |
| Tranche A control | 3 | 0.1225 | 0.261 | 0.303 | 0.713 | — | — | Reject |
| Tranche A instance | 4 | 0.1333 | 0.280 | 0.401 | 0.720 | — | — | Reject |
| A2 prior weight 5 | 3 | 0.1390 | 0.277 | 0.280 | 0.777 | 0.078 | 0.092 | Reject |
| A2b prior weight 20 | 4 | 0.1251 | 0.365 | 0.237 | 0.913 | 0.027 | 0.122 | Reject |
| A3 prior 20 + instance 5 | 1 | 0.1022 | 0.342 | 0.198 | 0.893 | 0.028 | 0.096 | Reject |
| A3 prior 10 + instance 5 | 1 | 0.1396 | 0.302 | 0.424 | 0.749 | 0.093 | 0.073 | Reject |
| F1 cosine, 16 epochs | 12 | **0.1550** | 0.312 | 0.271 | 0.872 | 0.097 | 0.092 | Reject |

The 25% relative target is micro F1 0.166. The best strict object result is the F1 epoch-12 checkpoint at 0.1550 (+16.7%); its grouped bootstrap F1 is 0.1446 (95% CI 0.0945–0.2038), overlapping the legacy interval (0.0744–0.1764). It passes the count guard (0.271) and p99 (39.3) but fails density r ≥0.90 (0.872) and split/merge non-inferiority (0.097/0.092 versus 0.074/0.076). No arm meets the gate.

Schedule length is a real but insufficient lever. Holding the A3 prior-10+instance recipe fixed and changing only the schedule gives micro F1 0.1400, 0.1269, 0.1319, 0.1371, 0.1550, and 0.1496 at epochs 1, 2, 4, 8, 12, and 16. The trajectory is non-monotonic and the best checkpoint is late (epoch 12), so the four-epoch screens were under-trained for strict object F1. At epoch 12 the count error improves to 0.271 and p99 stays at 39.3, but splits and merges rise, and epoch 16 regresses. Longer training therefore does not close the gap and shifts errors toward object separation rather than count.

Two mechanisms are visible in the shorter runs. A2b's stronger prior improves localization (location F1 0.271→0.365), count error (0.268→0.237), and density correlation (0.787→0.913), while reducing splits (0.074→0.027); however, merges rise (0.076→0.122) and strict IoU F1 does not improve. Adding instance supervision to the prior cuts merges (0.122→0.073) but raises splits to 0.093–0.108 and count error to 0.42–0.50. The prior weight 20 plus instance also destabilizes appearance: predicted DAPI becomes near-white (mean p99 253.6; pixel validation L1 0.1597, SSIM 0.5688, PSNR 12.24), so that arm was stopped after epoch 1.

![Figure 2. Reverse failure atlas. Synthetic H&E-like nuclei are often under-detected; a saturated white-field artifact was manually flagged for review.](figures/fig2_reverse_failure_atlas.png)

**Figure 2.** Reverse DAPI→H&E-like failure atlas. Location is precise when a nucleus is found, but recall is low; saturated fields and under-detection are the dominant failure modes.

### 5.3 External-cohort OOD screen

The legacy forward model and the F1 epoch-12 checkpoint were also run, without maxpmx fine-tuning, on 419 maxpmx validation patches at 512 pixels. Because the maxpmx target is a grayscale DAPI image, the same object protocol applies, but the Otsu/watershed proxy is used as a cheap screening detector rather than the primary StarDist gate. This is not a model-selection result.

**Table 5. External OOD screen (maxpmx val, Otsu proxy).**

| Metric | HEMIT legacy e200 | maxpmx legacy | maxpmx F1 e12 |
|---|---:|---:|---:|
| Micro object F1 | 0.1328 | **0.0478** | **0.0256** |
| Mean location F1 (10 px) | 0.2710 | **0.1925** | 0.2004 |
| Mean count error | 0.268 | **2.378** | **0.989** |
| Split / merge rate | 0.074 / 0.076 | 0.013 / 0.026 | 0.009 / 0.022 |
| Mean predicted p99 | 40.8 | **16.7** | 19.3 |
| Blank-output rate | 0.000 | 0.000 | 0.000 |
| GT / predicted mean count | — | 201.6 / 152.2 | 201.6 / 113.8 |

Both models predict a dark DAPI channel and object overlap collapses. The F1 checkpoint improves HEMIT object F1 but falls further on maxpmx (0.0478→0.0256) and predicts fewer nuclei (152.2→113.8), consistent with HEMIT-specific overfitting rather than a general improvement. This is a clear domain-shift signal, but it is not proof that maxpmx is unusable: some pairs are visually discordant, and the packed split leaks patches from the eight multi-patch slides. The result therefore motivates a source-grouped, quality-filtered external benchmark before any multi-source training claim.

### 5.4 Reverse experiments and the information ceiling

The selected reverse seed is Stage 2.5b epoch 20. On the reverse protocol it reaches nuclear location F1 0.5196, precision 0.9920, recall 0.3584, median centroid distance 1.50 pixels, GT-H&E location F1 0.5716, and 7/7 blank-input counterfactuals. Recall, not precision, is the limiting factor.

R1 tested whether additional immunohistochemistry helps. Three matched 4-epoch fine-tunes were trained from the reverse seed: DAPI only (control), DAPI + aligned panCK, and DAPI + panCK from the next index (sham). If panCK carried usable morphological information, the aligned arm should separate from the mismatched sham.

**Table 6. Reverse information-ceiling results (val63/1024).**

| Arm | Location F1 | 95% CI | Precision | Recall | GT-H&E F1 | Saturated | Counterfactual |
|---|---:|---|---:|---:|---:|---:|---:|
| Stage 2.5b e20 (seed) | 0.5196 | — | 0.9920 | 0.3584 | 0.5716 | 0.0002 | 7/7 |
| Control (DAPI only) | 0.5878 | 0.564–0.611 | 0.988 | 0.422 | 0.606 | 0.0726 | 7/7 |
| Aligned panCK | **0.5952** | 0.572–0.620 | 0.986 | 0.430 | 0.612 | 0.0021 | 7/7 |
| Sham (index+1) | 0.5912 | 0.572–0.612 | 0.984 | 0.426 | 0.612 | 0.0085 | 7/7 |

Aligned panCK beats the sham by only 0.004, and all intervals overlap. A deliberately mismatched channel performs as well as the matched one. We therefore conclude that panCK provides no measurable information for this reverse gate; the gain over the seed (0.52→0.59) is attributable to four additional fine-tune epochs, since the DAPI-only control shows it too. The control arm also develops three of 63 patches with more than 50% saturated pixels, while both conditioned arms remain clean; because the sham is equally clean, this is training variance rather than channel information. Reverse remains a DAPI-conditioned H&E-like visualization, not recovered H&E.

### 5.5 Product surface and user-facing checks

The repository exposes FastAPI endpoints for health, model metadata, patch translation, and whole-slide translation; a React drag-and-drop UI; a Docker staging build; ONNX CPU benchmarks; and alpha Python/napari packages. A direction router exists, but neither direction has release-quality weights. In-domain and out-of-domain quick user checks were performed. The in-domain check produced forward mean 10.87/p99 28 and reverse mean 148.6/p99 242 on the manifest checkpoints. The out-of-domain check used external/schematic images and showed the forward output to be dark and blobby (mean 4.30/p99 25 versus a HEMIT DAPI example at 13.36/37) and the reverse output noisy and over-saturated. Those are usability observations, not accuracy measurements, because no aligned ground truth exists for the external inputs. A separate blinded review pack was assembled but pathologist scoring remains incomplete.

---

## 6. Discussion

**Pixel metrics hide object failure.** The legacy model has respectable SSIM and PSNR, yet its strict object F1 is 0.1328 and many patches have near-zero F1. High pixel agreement can coexist with blurred or shifted nuclei, especially on low-signal backgrounds. Object-aware gates change the conclusion from “promising” to “not yet useful for nuclear quantification.”

**Localization and shape are separable failure modes.** A2b demonstrates that a strong H&E-nuclei prior can move generated signal to the right places and calibrate counts without producing correct nuclei. The remaining error is IoU/shape: merges in dense fields and insufficient instance separation. Instance supervision attacks the merge symptom but creates over-splitting and count instability. The combination does not escape the trade-off. This suggests that the next step is not a larger backbone but an instance-consistent target and a registration/label audit: if the teacher masks merge nuclei, distillation will teach merging; if H&E and DAPI are locally misregistered, both pixel and object losses fight each other.

**The reverse direction has an information ceiling under the tested conditioning.** A matched immunohistochemistry channel does not beat a mismatched control. That is a strong negative result: improvements attributed to “more markers” would have been training noise. The reverse seed already localizes nuclei precisely when it finds them (median 1.5 pixels), but recall is about 0.36–0.43, so the priority is detection/recall and saturation control rather than adding channels.

**Pre-registration matters.** The forward target (micro F1 0.166) was fixed before each run. Without it, the A3 best arm (+5.1%) could be presented as an improvement. With it, the result is a clean failure that saves further GPU spend and directs effort to data/evaluation.

**Schedule length and data breadth are not free wins.** The four-epoch runs were screening budgets (about one T4-hour per arm), chosen so that each hypothesis could be rejected without exhausting GPU quota. A3's best epoch was the first, and its object F1 fell under constant learning rate, so schedule length and recipe were confounded. F1 changes only the schedule (16 epochs, cosine decay) and keeps the same gate. It reaches micro F1 0.1550 at epoch 12 (+16.7%), passes the count guard (0.271) and p99 (39.3), but fails density (0.872) and split/merge non-inferiority (0.097/0.092); epoch 16 regresses. The four-epoch screen was therefore under-trained for strict object F1, but simply training longer does not meet the gate. Separately, the maxpmx OOD screen shows a large drop (micro F1 0.048) for the same legacy model. Adding a second cohort to training is therefore a domain-adaptation experiment requiring source-grouped splits and pairing QC, not a simple data increase.

**Negative results are part of the product.** A bidirectional claim requires both directions to pass independent gates. Reporting failed recipes, with artifacts, prevents the field from repeating them and makes later positive claims more credible.

---

## 7. Limitations and Responsible Use

- **One primary cohort; external screen only.** All model-selection results are on HEMIT. The maxpmx cohort provides a paired OOD screen, but its packed split is not source-disjoint and its pairing has not been manually validated, so generalization remains unproven.
- **Grouped uncertainty is approximate.** Source-prefix clusters are not verified patient identifiers; confidence intervals may be optimistic.
- **Detector dependence.** StarDist is an independent detector but has its own bias, especially on synthetic, low-contrast, or saturated images. Otsu agreement is supportive but not a substitute for pathologist review.
- **No completed pathology read.** Blinded review packs exist, but formal scoring is incomplete. Morphology claims remain provisional.
- **Fine-tune scale.** Most forward and reverse experiments use four epochs at 512 pixels from a seed; they are screening tests, not the full training budget of the original models. The 16-epoch F1 study is reported here and peaks at epoch 12; it still fails the object gate, so the scale limitation is not the only bottleneck.
- **No new test-split estimate.** No model in this study was selected or tuned on the 945-patch test split; reported legacy test numbers predate this reservation. Any future final test read must be a single, pre-registered decision.
- **Research use only.** Outputs are synthetic, must be watermarked, and must not be used for diagnosis, treatment decisions, or as a substitute for real stains. The reverse output is an H&E-like visualization, not recovered H&E.

---

## 8. Reproducibility and Artifacts

The repository records data provenance, checkpoint manifests with SHA-256, configuration hashes, seeds, detector versions, and per-image evaluation JSON. Training runs are executed on Kaggle T4 GPUs; local evaluation uses a pinned Python 3.11 CPU environment with StarDist/TensorFlow. The fast test suite reports 95 passed, 1 skipped, and 4 deselected after the robustness fixes.

Key artifacts include:

- `docs/LIVE_STATE.md` — chronological launch/exit record, commands, outputs, and stop reasons.
- `docs/TRANCHE_A3_LAUNCH.md` and earlier launch contracts — pre-registered hypotheses, gates, budgets.
- `docs/p0_3/`, `docs/p0_5/`, `docs/p0_6/` — evaluator calibration, checkpoint re-ranking, failure atlases.
- `docs/heprior/`, `docs/heprior20/`, `docs/tranche_a3/`, `docs/tranche_b_r1/`, `docs/maxpmx/` — per-epoch object JSON, results, and the external OOD screen.
- `configs/hemit_dapi_heprior_512.yaml`, `configs/hemit_dapi_heprior20_512.yaml`, `configs/hemit_dapi_prior_instance_512.yaml`, `configs/hemit_dapi_prior_instance10_512.yaml`, `configs/hemit_dapi_f1_schedule16_512.yaml`, `configs/hemit_dapi2he_r1_512.yaml` — recipes.
- `src/models/eval_nuclear.py`, `src/models/train_paired.py`, `src/models/datasets.py`, `src/models/losses.py` — evaluation/training implementation.

**Table 7. Experiment registry (abridged).**

| Date (2026) | Experiment | Direction | Outcome |
|---|---|---|---|
| 11-09 | Tranche A control vs instance | H&E→DAPI | Both reject; instance loses count calibration |
| 11-11 | A2 prior weight 5 | H&E→DAPI | Reject; prior loss rises |
| 11-11/12 | A2b prior weight 20 | H&E→DAPI | Localization/count improve, F1/merges fail |
| 11-12 | R1 control/panCK/sham | DAPI→H&E-like | No panCK information gain |
| 11-12 | A3 prior + instance | H&E→DAPI | Reject; merge/split trade-off |
| 11-13 | F1 16-epoch cosine schedule | H&E→DAPI | Reject; e12 F1 0.1550, density/split/merge fail |
| 11-13 | maxpmx zero-shot OOD screen | H&E→DAPI | Domain shift (legacy F1 0.048; F1-e12 0.026); not a gate |

Code and derived artifacts are maintained in the project repository. HEMIT data must be obtained under its own license; no patient-identifiable data are included.

---

## 9. Conclusion

We built and stress-tested a bidirectional virtual-staining workflow under pre-registered object-level gates. The legacy H&E→DAPI model remains the strongest available checkpoint but fails a nuclei-utility gate; prior distillation and instance supervision do not close the gap. In the reverse direction, a DAPI-conditioned model improves with fine-tuning but plateaus; adding panCK provides no measurable gain over a mismatched control. No model in this study was selected on the test split, and no release-quality bidirectional model is claimed. The main product of this phase is a reproducible, honest evaluation framework and a clear map of failure modes: nuclear shape/instance separation and count calibration for forward translation, and recall/saturation for reverse translation. Those are the targets for the next experiments.

---

## References

Bian, C., et al. (2024). HEMIT: H&E-to-multiplex-immunofluorescence translation for virtual staining. MICCAI 2024 Workshop; arXiv:2403.18501.

Isola, P., Zhu, J.-Y., Zhou, T., and Efros, A. A. (2017). Image-to-image translation with conditional adversarial networks. CVPR.

Ronneberger, O., Fischer, P., and Brox, T. (2015). U-Net: Convolutional networks for biomedical image segmentation. MICCAI.

Schmidt, U., Weigert, M., Broaddus, C., and Myers, G. (2018). Cell detection with star-convex polygons. MICCAI.

Wang, Z., Bovik, A. C., Sheikh, H. R., and Simoncelli, E. P. (2004). Image quality assessment: from error visibility to structural similarity. IEEE Transactions on Image Processing.

Zhu, J.-Y., Park, T., Isola, P., and Efros, A. A. (2017). Unpaired image-to-image translation using cycle-consistent adversarial networks. ICCV.

---

## Appendix A. Metric definitions

- **Micro object F1.** Pool true positives, false positives, and false negatives across patches after one-to-one Hungarian matching at IoU ≥ 0.5, then compute F1.
- **Location F1.** The same matching but with a 10-pixel centroid distance tolerance; separates localization from shape.
- **Split / merge rates.** Fraction of ground-truth objects matched to multiple predictions, and of predictions matched to multiple ground truths.
- **Count error.** Mean absolute count difference divided by ground-truth count.
- **Density correlation.** Pearson correlation of per-patch predicted and ground-truth object counts.
- **Saturated fraction.** Fraction of pixels at or above the saturation threshold; a rendering failure indicator, not an aesthetic score.
- **Counterfactual pass.** A blank input may produce at most one nucleus and must not produce a degenerate flat intensity field.

## Appendix B. Forward gate calculation

The incumbent legacy micro F1 is 0.1328. A 25% relative improvement requires 0.1328 × 1.25 = **0.1660**. The best A3 arm reaches 0.1396 (+5.1%), and the F1 epoch-12 schedule arm reaches 0.1550 (+16.7%); both are below 0.1660. The F1 bootstrap F1 is 0.1446 (95% CI 0.0945–0.2038), which overlaps the legacy bootstrap interval 0.0744–0.1764. F1 passes the count guard (0.271) but fails the density guard (r=0.872) and split/merge non-inferiority, so the gate is not met even before pixel non-inferiority is considered.

## Appendix C. Reverse gate note

The reverse gate is deliberately not a single pixel score. Stage 2.5b e20 has high nuclear precision (0.992) but low recall (0.358), a 1.50-pixel median centroid distance, and passes 7/7 blank-input counterfactuals. R1 improves recall to 0.42–0.43 and location F1 to 0.588–0.595, but the aligned-panCK arm does not separate from the mismatched sham. Under the pre-registered information-ceiling logic, this supports a DAPI-only reverse model and does not justify an enhanced panCK mode.
