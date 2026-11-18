# Data vs training bottleneck audit — 2026-11-14

**Question.** Is the forward H&E→DAPI model limited primarily by (a) data quality
and coverage, or (b) model/training capacity and objective?

> **Status note (2026-11-18):** the 0.13–0.155 vs 0.166 framing below predates M0.
> The matched control matrix (`docs/research/CONTROL_MATRIX.md`) sets legacy at
> 0.2605 on registered val and gate v2 at 0.3256. The registration finding stands.

**Short answer.** The first-order, actionable problem is **data registration and
label quality**, not data quantity. The validation split is systematically
misregistered; 12 of 59 training groups are misregistered and 2 are grossly
mispaired. Correcting only the validation translation raises object micro-F1 by
+43% at 512/Otsu and +81% at 1024/Otsu on the same checkpoint. A training/objective
gap also exists (train L1 keeps falling while val plateaus; published HEMIT U-Net
has higher DAPI Pearson), but it cannot be quantified until the data registration
is fixed and the evaluation is repeated.

**Decision.** Do **not** launch M1 (soft H&E-nuclei prior) yet. First repair the
paired data and re-run the existing checkpoints on registered validation. Then
decide whether M1/M2 is still needed. `test945` remains untouched.

---

## 1. Why this audit was run

The current story was internally consistent but not sufficient:

- Forward object F1 stalls at 0.13–0.155 against a 0.166 gate.
- Pixel SSIM/PSNR look reasonable while object F1 is low.
- Per-source F1 ranges from 0.038 to 0.296.
- The HEMIT dataset is published as **cellular-level aligned** and derived from
  the **same tissue section** (not consecutive sections), so a val split that is
  misaligned by ~8 px is anomalous and must be explained before more training.
- No training run can fix a validation target that is spatially wrong.

The audit therefore measured registration directly on raw TIFFs and H5 arrays,
then ran a paired correction experiment with the same checkpoint.

---

## 2. Method (zero-GPU, reproducible)

1. **Translation estimate.** Convert H&E to the hematoxylin channel, high-pass
   both H&E and DAPI, z-score, and estimate translation with phase correlation.
   Return the `(dy, dx)` shift to apply to DAPI to align it to H&E.
2. **Registration evidence.** Report shift magnitude, the fraction of patches
   above 2 px and 5 px, and normalized cross-correlation (NCC) before/after the
   shift. A real misregistration has a large shift **and** a large NCC gain.
3. **Raw validation.** Repeat on the original 1024 TIFF pairs, not only the H5,
   to distinguish a packer bug from a source-data problem.
4. **Group analysis.** HEMIT has 63 patches per source group; summarize by the
   filename prefix before `_patch_`.
5. **Paired model experiment.** Run the same `checkpoint_epoch12.pt` on the same
   patches twice: (a) GT DAPI as stored, (b) GT DAPI shifted by the independently
   estimated translation. The model prediction is not changed. This isolates the
   effect of GT misregistration on the object metric.
6. **Training dynamics.** Parse the existing 16-epoch log for train/val L1 and
   SSIM, and compare with the published HEMIT U-Net baseline.

Artifacts and hashes are in `docs/research/artifacts/`; the audit tool is
`src/research/registration.py` and `scripts/research/audit_registration.py`.

---

## 3. Evidence

### 3.1 Validation is systematically misregistered

| Measurement | Train | Val | Test |
|---|---:|---:|---:|
| Patches sampled | 120 | 120 | 60 raw |
| Median shift | **0.2 px** | **7.85 px** | **0.1 px** |
| 90th percentile shift | 12.7 px | 13.2 px | — |
| Fraction >2 px | 16.7% | **93.3%** | 1.7% |
| NCC at zero shift | **0.917** | **0.326** | **0.929** |
| NCC after estimated shift | 0.922 | **0.651** | 0.931 |
| Median NCC gain | 0.003 | **0.278** | 0.002 |
| Fraction with gain >0.02 | 15.8% | **97.5%** | — |

The high-pass NCC audit at 512 and the independent hematoxylin-threshold audit
agree (val median 7.4 px; 94.2% >2 px), and the raw 1024 TIFF audit agrees
(val median 8.3 px; 90% >2 px). The result is not a 512-packer artifact.

Per-group val shifts from the raw 1024 pairs:

| Group | Median shift |
|---|---:|
| `[16374,46927]` | 1.52 px |
| `[17780,53623]` | 1.35 px |
| `[17118,50662]` | 5.88 px |
| `[12146,53552]` | 6.94 px |
| `[15407,49420]` | 7.22 px |
| `[16770,48227]` | 9.16 px |
| `[15379,50610]` | 9.48 px |
| `[17681,52463]` | 10.62 px |
| `[16589,45753]` | 11.93 px |
| `[17177,49472]` | 12.69 px |

The shift direction is consistent within each group (small angular spread), which
is what a per-slide export/registration offset looks like, not random estimator
failure.

### 3.2 Training data also contains misregistered and corrupt groups

A 300-patch random train sample (`stride` over the sorted H5 order):

- median shift 0.2 px, but **18.0% >2 px**, **17.3% >5 px**, **2.3% >20 px**.
- **12 of 59 groups** have a group-median shift >2 px.
- 2 groups are **grossly mispaired**, not correctable by translation:
  - `[15769,56500]`: median shift ~209 px, post-shift NCC 0.04.
  - `[15379,58805]`: median shift ~255 px, post-shift NCC -0.02.
- 10 groups are **translation-misregistered but recoverable**; post-shift NCC
  0.40–0.64, e.g. `[15769,55345]` 21.6 px, `[12152,57535]` 17.5 px,
  `[15955,51262]` 16.5 px, `[13215,61369]` 14.6 px.

This means roughly one fifth of the training patches inject spatially wrong
supervision. The two grossly mispaired groups are label noise, not a registration
offset.

### 3.3 Test is aligned

60 raw test pairs: median shift 0.1 px, only 1.7% >2 px, NCC 0.929 → 0.931.
The reserved `test945` is therefore a trustworthy held-out set; do not touch it
until the data repair and validation re-run are complete.

### 3.4 Correcting val registration materially changes object F1

Paired experiment with the same `checkpoint_epoch12.pt`; only GT DAPI is shifted:

| Protocol | Baseline F1 | Corrected F1 | Relative change |
|---|---:|---:|---:|
| 512, Otsu, 63 patches | 0.0479 | **0.0687** | **+43.5%** |
| 1024, Otsu, 32 patches | 0.1122 | **0.2031** | **+81.0%** |

At 1024/Otsu the corrected F1 crosses the 0.166 object gate on this subset
(0.2031), while the same checkpoint is below it without correction (0.1122).
The 1024 correction changes count error from 0.057 to 0.075 and split/merge from
0.094/0.096 to 0.098/0.101; the gain is selective to object matching, not a
generic metric inflation.

**Important caveat.** The reported `e12` result (0.155) uses the StarDist fluo
detector on 1024. The paired experiment uses Otsu because StarDist is not
installed in this local environment. Absolute Otsu and StarDist numbers are not
interchangeable. The valid evidence is the **paired delta on the same detector**;
the corrected StarDist gate must be re-run, not assumed.

### 3.4b Per-patch registration and the actual StarDist re-eval

Group-median shifts still left a per-patch residual (val 512 median 3.46 px;
1024 median 2.21 px), because patches vary within a group. The builder now
defaults to `--shift-mode per_patch`: it uses each patch's measured shift when
NCC gain is ≥0.02 and the shift is ≤64 px; otherwise it falls back to the group
median. Residual after correction is **0.20 px** median at both 512 and 1024
(4.8–7.1% of patches still >2 px, mostly blank/edge cases). The two corrupt
train groups were dropped (3717→3591 patches).

Full StarDist `2D_versatile_fluo` re-eval on registered val 1024, same e12
checkpoint, 63 patches:

| Metric | Original val | Registered val | Gate |
|---|---:|---:|---:|
| micro F1 | 0.1550 | **0.3011** | ≥0.166 |
| density r | 0.8720 | 0.8706 | ≥0.90 |
| count error | 0.2706 | 0.3164 | ≤0.30 |
| split rate | 0.0969 | 0.0776 | ≤0.0737 |
| merge rate | 0.0922 | 0.0802 | ≤0.0759 |
| p99 | 39.35 | 39.35 | ≤80 |

F1 nearly doubles and split/merge improve, while density/count barely move and
remain just outside gate. This confirms registration as the dominant
first-order cause of the reported F1 failure. The remaining gap is object-level
(overprediction and boundary quality), not a pairing artifact. The result is
**proxy-only** (`PROXY_ONLY_NOT_ACCEPTED_AS_AR-09`); no promote and no test945.
Artifact: `docs/research/artifacts/e12_registered_val1024_stardist.json`.

### 3.5 Training dynamics show a real but secondary gap

From `logs/kaggle_f1_monitor.log` (16-epoch F1 schedule):

- Train L1: 0.0162 → 0.0127 (still falling).
- Val L1: 0.0273 → 0.0279; best 0.0259 at epoch 2.
- Val SSIM: best **0.7701 at epoch 5**, then 0.7425 at epoch 16.
- G loss: 22.45 → 16.72; D loss: 0.623 → 0.554.

Train reconstruction improves while validation stops improving after epoch 5:
a generalization gap. The pixel-selected best epoch (5) is also not the
object-selected best epoch (12), so the current selection rule is miscalibrated
for the object gate.

Published HEMIT U-Net baseline on the same dataset (DAPI branch):
SSIM **0.791**, Pearson **0.659**, PSNR **27.929 dB** (arXiv:2403.18501, Table 2).
Our Stage 2.5b forward best is in the same range but has lower Pearson
(SSIM 0.7771, Pearson 0.5851, PSNR 28.86, Dice 0.2018); the M2 val630 run reports
SSIM 0.7389 / Pearson 0.5072. This is consistent with an objective/architecture
gap, not with a lack of raw pairs.

### 3.6 Data coverage is slide-level, not patch-level

- Train: 3,717 patches / 59 groups.
- Val: 630 / 10 groups.
- Test: 945 / 15 groups.
- All groups disjoint; 63 patches per group.

The split is by source group, so val/test are unseen groups. Source effects are
expected; per-source F1 0.038–0.296 is a domain/biology signal. This is a real
coverage limitation, but it does not explain an 8 px global offset within a group.

### 3.7 Separate data hazard: the 1024 H5 `dapi` dataset is wrong

The 1024 H5 attrs say `dapi_channel=0` and its `dapi` dataset is near-empty
(mean ~0.0004, max 4 on the first train patch), while `mihc[...,2]` has the real
DAPI (mean ~7.8). The corrected loader reads `mihc[...,2]`, so training and the
reported object metrics are not affected. Any script that reads `f["dapi"]`
directly on the 1024 H5 is affected; `scripts/qualitative_reverse.py` does this.
This is a data-artifact hazard, not the main F1 bottleneck, but it must be fixed
or guarded before qualitative outputs are used in review.

---

## 4. Interpretation

### What is established

1. **Val registration is broken.** Multiple independent measurements on 512 H5,
   1024 H5, and raw 1024 TIFFs agree. The dataset is published as aligned, so the
   val split is anomalous.
2. **Train registration is partially broken.** ~18% of sampled patches and 12/59
   groups are misregistered; 2 groups are grossly mispaired.
3. **The reported val object metrics are confounded.** Correcting only translation
   raises F1 substantially on the same checkpoint. The current gate failure is
   not clean evidence of insufficient model capacity.
4. **A training/objective gap exists.** Train/val divergence and lower Pearson
   than the published U-Net baseline remain after accounting for data.

### What is not established

- That the model passes the full object gate after data repair. Registered
  StarDist F1 is 0.301, but density (0.871), count error (0.316), split (0.0776)
  and merge (0.0802) still miss their thresholds narrowly. The remaining gap is
  object-level and may need model/objective work or detector review.
- That more data from more slides would not help. It might, but it is not the
  first-order defect; fixing the existing 20% bad pairs is cheaper and directly
  testable.
- That architecture changes (dual-branch, transformers) are required. The
  published U-Net baseline suggests a well-trained U-Net is competitive; the
  current gap may be objective/selection/regularization.

### Ranked bottleneck hypothesis

| Rank | Hypothesis | Evidence | Next test |
|---:|---|---|---|
| 1 | Val GT misregistration inflates object error | 7–8 px median, 93% >2 px, NCC 0.33→0.65, F1 +43%/+81% after correction; registered StarDist F1 0.155→0.301 | **Done**; remaining density/count/split/merge gap is small |
| 2 | Train label noise (18% patches, 2 corrupt groups) degrades learning | group medians 6–22 px; 2 groups 200+ px with no NCC gain | Train on registered/excluded pairs, same recipe |
| 3 | Objective/selection mismatch | pixel best e5 vs object best e12; train L1 falls, val plateaus | Re-evaluate selection on registered val; then M2 losses |
| 4 | Architecture capacity | published U-Net baseline higher Pearson; current model is plain U-Net | Only after 1–3; controlled architecture ablation |
| 5 | Raw data quantity / new slides | 59 train groups; source-stratified F1 range | Add slides only if 1–3 leave a source-coverage gap |

---

## 5. Recommended action (revised plan)

**Phase A — repair the paired data (CPU, no GPU).**

1. **Done.** Build registered train/val H5 with per-patch shifts (group-median
   fallback):
   - `hemit_val_registered_512.h5` sha256 `1718863e...`
   - `hemit_val_registered_1024.h5` sha256 `2f339c4c...`
   - `hemit_train_registered_512.h5` sha256 `f78d9a2f...` (3717→3591; dropped
     `[15769,56500]` and `[15379,58805]`).
   - Val residual is now 0.20 px median (was 3.46/2.21 px); every retained group
     passes post-shift NCC. Original H5s untouched.
2. **Done.** `test945` untouched; it is already aligned.

**Phase B — re-evaluate before retraining (CPU/GPU-light).**

3. **Done.** Same `checkpoint_epoch12.pt` on registered val 1024 with StarDist:
   micro F1 **0.3011** vs **0.1550** on original val (+94.3%). Stage 2.5b was
   worse (Otsu F1 0.1193 vs e12 0.2008).
4. Gate read: F1 and p99 pass; density 0.8706, count 0.3164, split 0.0776,
   merge 0.0802 narrowly fail. The gate failure was primarily measurement, not
   model capacity; the small residual is object-level.

**Phase C — only then choose the next model change.**

5. If residual is object separation/merge: M2 centre/boundary supervision.
6. If residual is nuclei recall/localization: M1 soft H&E-nuclei prior.
7. If residual is source-specific: target the failing source groups, not blindly
   more epochs.
8. Keep one Kaggle run at a time and manual production approval.

---

## 6. Limitations

- Translation-only estimator; it does not model rotation, scale, or deformation.
  Residual NCC after shift is 0.40–0.65, so some non-translation mismatch remains.
- Hematoxylin-channel proxy for H&E nuclei; it is robust enough to show a
  group-level offset but is not a pathologist annotation.
- The paired model experiment uses Otsu, not StarDist, because the local
  environment lacks `csbdeep`/`stardist`. The paired delta is valid; absolute
  gate values are not.
- The 512 H5 is a center crop, not a resize; shift pixels are comparable to 1024.
- Group IDs are filename coordinates, not verified patient IDs.
- No pathologist review was performed in this audit; biological utility remains
  unproven.
- The two grossly mispaired train groups may be a data export/labeling error;
  they should be inspected, not silently shifted.

---

## 7. References

- Bian, Philips, Cootes, Fergie. **HEMIT: H&E to Multiplex-immunohistochemistry
  Image Translation with Dual-Branch Pix2pix Generator.** arXiv:2403.18501.
  https://arxiv.org/abs/2403.18501 — dataset is described as cellular-level
  aligned from the identical tissue section; Table 2 gives U-Net DAPI
  SSIM 0.791 / Pearson 0.659 / PSNR 27.929.
- HEMIT dataset repository: https://github.com/BianChang/HEMIT-DATASET —
  3,717/630/945 patches, 1024×1024, DAPI/panCK/CD3.
- Ma et al. **Generative AI for misalignment-resistant virtual staining.**
  Nature Communications (2026). https://www.nature.com/articles/s41467-026-71038-2
  — quantifies degradation under increasing misalignment; motivates explicit
  registration.
- Rivenson et al. **Emerging Advances to Transform Histopathology Using Virtual
  Staining.** BME Frontiers (2020). https://doi.org/10.34133/2020/9647163 —
  high-precision registration is required for paired virtual staining.
- Li et al. **Adaptive Supervised PatchNCE Loss for Learning H&E-to-IHC Stain
  Translation with Inconsistent Groundtruth Image Pairs.** arXiv:2303.06193.
  https://arxiv.org/abs/2303.06193 — imperfect pairs are the norm; noisy
  supervision must be handled explicitly.
- RegGAN: **Breaking the Dilemma of Medical Image-to-image Translation.**
  NeurIPS 2021. https://papers.neurips.cc/paper_files/paper/2021/file/0f2818101a7ac4b96ceeba38de4b934c-Paper.pdf
  — treats misaligned targets as noisy labels with a registration network.
- Gatenbee et al. **Virtual alignment of pathology image series for multi-gigapixel
  whole slide images.** Nature Communications (2023).
  https://www.nature.com/articles/s41467-023-40218-9 — registration reference
  selection and failure modes for pathology images.

---

## 8. Reproduction

```bash
# unit tests for the audit helpers
.venv/bin/python -m pytest tests/test_registration_audit.py -q

# val audit (writes JSON + JSONL)
.venv/bin/python -m scripts.research.audit_registration \
  --split val --num 120 --stride 5 \
  --out docs/research/artifacts/registration_val.json \
  --jsonl docs/research/artifacts/registration_val.jsonl

# raw-pair and train audits used the same estimator; artifacts:
#   docs/research/artifacts/audit_512_hed.json
#   docs/research/artifacts/audit_512_ncc.json
#   docs/research/artifacts/train_registration_300.json
#   docs/research/artifacts/train_bad_groups.json
#   docs/research/artifacts/paired_e12_512_otsu.json
#   docs/research/artifacts/paired_e12_1024_otsu.json
```

No GPU was used. No training was launched. `test945` was not read. No model was
promoted.

### 8.1 Registered-H5 rebuild and StarDist re-eval (added 2026-11-14 16:55)

```bash
# per-patch registration (writes <out>.shifts.jsonl + manifest)
.venv/bin/python -m scripts.data.register_hemit_h5 --split val --patch-size 1024 --overwrite
.venv/bin/python -m scripts.data.register_hemit_h5 --split train --patch-size 512 \
  --drop-groups '[15769,56500]' '[15379,58805]' --overwrite

# registered-val residual audit
.venv/bin/python -m scripts.research.audit_registration \
  --h5 data/processed/hemit_val_registered_1024.h5 --split val \
  --num 630 --stride 10 \
  --out docs/research/artifacts/registration_val_registered_1024_perpatch.json

# StarDist eval ran on Kaggle CPU (TF 2.22):
#   bikasash/he-dapi-eval-registered-val-e12
# result: docs/research/artifacts/e12_registered_val1024_stardist.json
```
