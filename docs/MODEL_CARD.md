# Model card — H&E ↔ DAPI virtual staining

## Current release status

**Alpha research software. Not for clinical use.**

> **CHANNEL CORRECTION 2026-10-23.** The raw HEMIT RGB TIFF stores
> **`ch2=DAPI` (blue), `ch0=panCK` (red), `ch1=CD3` (green)**. The legacy 512
> H&E→DAPI checkpoint is therefore the real DAPI model; the 1024 `ch0` models
> and R-006 are the panCK ablation. ADR-014 is accepted, the 256 H5 has been
> rebuilt on `ch2`, and the loader prefers `mihc[...,2]`. Corrected 1024 `ch2`
> baselines now exist in both directions (2026-10-23), but they are undertrained
> and **not release quality**. The legacy 512 model remains the best forward
> DAPI checkpoint. See [`CHANNEL_AUDIT.md`](CHANNEL_AUDIT.md) and
> [`RESULTS.md`](RESULTS.md).

| Item | Value |
|---|---|
| Product target | Bidirectional H&E ↔ DAPI in one plugin/API |
| Current release | One-way H&E→DAPI only; not a bidirectional product |
| Task (intended) | H&E RGB → DAPI grayscale |
| Real DAPI weights | Legacy 512 H&E→DAPI (`ch2`); local + HF SHA verified 2026-10-23 |
| 1024 `ch0` internal run | H&E → panCK (ablation; invalid for DAPI) |
| Corrected 1024 `ch2` forward | `resources/models/checkpoints/he2dapi_ch2_1024/` — valid but undertrained |
| Corrected 1024 `ch2` reverse | `resources/models/checkpoints/dapi2he_ch2_1024/` — first valid DAPI→H&E, not release quality |
| Selected reverse candidate | Stage2.5b epoch20 at `resources/models/checkpoints/dapi2he/generator_epoch20.pt`, resolved by `resources/models/manifest.json` |
| Reverse architecture | Paired U-Net selected; R-007 CycleGAN invalid for selection (no FID/LPIPS; Tanh/[0,1] mismatch) |
| Generator | U-Net, 3 → 1, `ngf=64` |
| Discriminator | PatchGAN |
| Losses | GAN + L1 + SSIM + optional DISTS + nuclei Dice |
| Training data | HEMIT, 5,292 pairs (3,717 / 630 / 945) |
| Native resolution | 1024 × 1024 |
| Legacy training resolution | 512 px |
| 1024 ablation resolution | 512 px pretrain + 1024 px fine-tune |
| Framework | PyTorch |
| Public weights | `he2dapi_unet_epoch200.pt` (HF, published 2026-10-28), SHA-256 `849697d7…f8891a`; epoch169 remains available as `he2dapi_unet_epoch169.pt` |
| Internal panCK ablation | `resources/models/checkpoints/he2dapi_dapi_1024/checkpoint_last.pt` — **panCK, not DAPI** |
| Package weights | `he-dapi`/`napari-he-dapi` 0.1.2 source pins epoch200 SHA and verifies Hub downloads; PyPI 0.1.2 publish pending (PyPI 0.1.1 still epoch169) |

## Intended use

- Research on virtual staining, image-to-image translation, and digital
  pathology.
- Pipeline and deployment experiments on low-resource hardware.
- Reproducibility studies using HEMIT.

## Out-of-scope use

- Clinical diagnosis, treatment selection, or pathology reporting.
- Replacing real DAPI/IF staining in a regulated workflow.
- Claims that the 1024 `ch0` checkpoint produces DAPI. It produces panCK.
- Use on modalities, scanners, tissues, or stain protocols not represented in
  HEMIT without separate validation.

## Training data and labels

HEMIT provides same-slide aligned H&E and mIHC patches. Raw label channels:

| Channel | Marker |
|---|---|
| 0 | panCK (red) |
| 1 | CD3 (green) |
| 2 | DAPI (blue) |

The corrected builder stores all three channels and extracts DAPI from `ch2`.
The 256px H5 was rebuilt on 2026-10-23 with `dapi_channel=2`; the 1024 H5
`dapi` cache is stale (`ch0`) and is intentionally ignored by the loader in
favour of `mihc[...,2]`. See [`DATA.md`](DATA.md) and
[`CHANNEL_AUDIT.md`](CHANNEL_AUDIT.md). Dataset license: CC BY 4.0.

## Metrics

### Real DAPI baseline — legacy 512px, 200 epochs

Target `ch2`, full splits, local CPU. Non-paper protocol; target and artifact
provenance verified 2026-10-23 (HF SHA `c87751…e2afdc`).

| Split | n | SSIM | Pearson | PSNR (dB) | FID ↓ | LPIPS ↓ | L1 ↓ |
|---|---:|---:|---:|---:|---:|---:|---:|
| val (full, epoch200) | 630 | 0.739 | 0.507 | 29.23 | — | — | 0.0252 |
| test (full, epoch200) | 945 | 0.789 | 0.878 | 30.65 | — | — | 0.0217 |
| val (first 50, epoch200) | 50 | 0.766 | 0.532 | 29.52 | **146.27** | **0.2468** | 0.0221 |
| val (first 50, epoch169 = HF) | 50 | 0.798 | 0.500 | 29.85 | 161.91 | 0.2745 | 0.0210 |

**Artifact alignment resolved 2026-10-28:** epoch200 is now published to HF
(commit `30f820b5…3dc57c`) with SHA-256 `849697d7…f8891a`. API/UI/Docker and
package source resolve epoch200; epoch169 remains as a historical alternative
(`docs/metrics_dapi_512_legacy_epoch169_val50.json`). PyPI 0.1.2 still needs to
be published before the installed-package path is aligned.

**Package smoke check (2026-10-28):** downloaded `he2dapi_unet_epoch200.pt`
from HF, verified SHA-256 `849697d7…f8891a`, loaded it through `he_dapi`
0.1.2 source, and ran a 96×128 CPU patch successfully. This verifies the
published artifact and download contract, not quality.

### Selected manifest artifacts — full val630 (2026-11-02)

DeepSeek updated this section after M2 completed, because the prior card still
described the full-set evaluation as pending. Both models were evaluated
val-only at 512px with 10,000 source-prefix cluster bootstrap resamples. These
are **not patient-level CIs**; test945 was not read.

| Direction | n | PSNR (dB) | SSIM | Pearson | L1 ↓ | pixel Dice |
|---|---:|---:|---:|---:|---:|---:|
| H&E→DAPI, legacy epoch200 | 630 | 29.23 | 0.7389 | 0.5072 | 0.02523 | 0.1526 |
| DAPI→H&E-like, Stage 2.5b epoch20 | 630 | 17.60 | 0.4672 | 0.6906 | 0.10536 | — |

Forward SSIM CI `0.7261–0.7510`; reverse SSIM CI `0.4278–0.5078`. Pixel Dice is
not object-level nuclear utility. Full details: `docs/RESULTS.md`,
`docs/m2_{he2dapi,dapi2he}_val630.json`.

**Selected reverse artifact (updated by DeepSeek 2026-11-02):** the manifest
now pins `resources/models/checkpoints/dapi2he/generator_epoch20.pt` (SHA-256
`8d275c83bef894f431ade2c149dc43473c6dd9d2548c2eb4b1268a7f7dff802c`), replacing
the older `dapi2he_ch2_1024/generator_last.pt` smoke reference. This is the
experimental Stage 2.5b perceptual default, not release quality.

### Corrected 1024 `ch2` baselines — 50 val crops (2026-10-23)

Kaggle T4, 14 epochs at 512 then 2 × 500 steps at 1024 per direction. Target
verified as `mihc[...,2]`. Not a full-split evaluation and not release quality.

| Direction | px | FID ↓ | LPIPS ↓ | PSNR | SSIM | Pearson | L1 ↓ |
|---|---:|---:|---:|---:|---:|---:|---:|
| H&E → DAPI (fine-tune) | 1024 | 215.38 | 0.3899 | 27.91 | 0.7733 | 0.5515 | 0.0250 |
| DAPI → H&E (fine-tune) | 1024 | 282.92 | 0.5317 | 15.42 | 0.4891 | 0.6644 | 0.1505 |
| H&E → DAPI (pretrain) | 512 | 184.73 | 0.4044 | 27.54 | 0.7431 | 0.2877 | 0.0296 |
| DAPI → H&E (pretrain) | 512 | 372.22 | 0.5908 | 15.13 | 0.4619 | 0.6448 | 0.1613 |

The forward model does not beat the 200-epoch legacy 512 model on
FID/LPIPS/PSNR/L1; the reverse model is weak (SSIM 0.489, PSNR 15.42) and shows
blur/contrast failure. Training caveats: only 500 fine-tune steps, 512px
pretrain on a 1024px file, DISTS disabled by a `use_dists` logic bug, and no
val-based checkpoint selection. JSON:
`docs/metrics_ch2_1024_{forward,reverse}_val50.json`.

### panCK ablation — 1024px `ch0` (not DAPI)

Target `ch0`/panCK, 20 epochs at 512 + 1,000 steps at 1024, full splits. This
is retained only as an engineering baseline (resumability, RAM behaviour, loss
stability, inference plumbing). Do not copy these numbers into a DAPI model
card.

| Split | n | SSIM | Pearson | PSNR (dB) | Dice |
|---|---:|---:|---:|---:|---:|
| val | 630 | 0.670 | 0.255 | 28.77 | 0.104 |
| test | 945 | 0.725 | 0.611 | 26.60 | 0.449 |

### External reference (HEMIT paper, DAPI column — not this repository)

| Model | SSIM | Pearson | PSNR (dB) |
|---|---:|---:|---:|
| U-Net | 0.791 | 0.659 | 27.929 |
| Pix2Pix U-Net | 0.775 | 0.652 | 27.691 |
| Dual-branch | 0.815 | 0.716 | 28.610 |

## Limitations and failure modes

- **DAPI→H&E is not release quality.** The selected Stage 2.5b epoch20
  checkpoint scores val630 SSIM 0.4672 / PSNR 17.60, indicating blur and
  colour/contrast mismatch. The older panCK `ch0` reverse checkpoint is not
  DAPI→H&E.
- **Corrected 1024 DAPI is undertrained.** The `ch2` 1024 forward model has only
  500 native-resolution fine-tune steps and does not beat legacy 512 on
  FID/LPIPS/PSNR/L1. The selected legacy 512 forward has full val630 metrics;
  its test945 and the 1024 model's full-set evaluation remain pending.
- **Provenance.** Verified 2026-10-23: legacy 512 H5 `dapi` exactly equals
  `mihc[...,2]`. Epoch200 is now the canonical HF/API artifact and its SHA is
  pinned in both the backend manifest and package source; PyPI republish is
  pending.
- **Domain shift.** HEMIT is a specific same-slide mIHC dataset; generalization
  is unknown.
- **Object-level utility is not established.** The 2026-11-02 Otsu+watershed
  proxy found mean nuclei F1 0.0636 despite count-density r=0.929; translated
  DAPI preserves density but not nucleus boundaries. It is not a validated
  pathology detector or a clinical pass. Pathologist scoring of the blinded A/B
  review packs is still required.
- **Quick UAT is not a benchmark.** The 2026-11-03 UAT used external/schematic
  examples rather than HEMIT. It confirmed a usability concern—forward output was
  dark/blobby, reverse output noisy/over-saturated—but cannot quantify DAPI
  accuracy. The corrective plan is
  [`MODEL_IMPROVEMENT_WORKPLAN.md`](MODEL_IMPROVEMENT_WORKPLAN.md).
- **Training-loss caveat.** The local environment lacks `kornia`; the SSIM term
  falls back to an L1/cosine proxy, and the configured LR decay is not applied
  by the current trainer. Do not claim true-SSIM training or a decayed schedule
  until the Phase 0 correctness gate passes.
- **Alignment.** The paired setup assumes aligned H&E/mIHC patches. Misalignment
  is a known failure mode in virtual staining.
- **Resolution.** The legacy model is 512px; web WSI inference is disabled
  (501) pending a separately resourced worker.
- **Architecture.** The code currently uses a U-Net baseline, not the
  dual-branch Swin/FMF architecture described in the HEMIT paper.
- **DAPI dynamic range and input contract.** DAPI is sparse and low-contrast.
  Grayscale is preserved; RGB DAPI uses channel 2 (blue), matching HEMIT
  `mihc[...,2]`, not Rec.601 luma. A correctly dark raw output (val example:
  mean 6.17/255, p99 26) needs a display window; the UI preview uses 0.5–99.5
  percentiles while downloads remain raw. See `docs/p0_2_dapi_display.json`.
- **Stain variability.** Macenko normalization is optional and scanner/stain
  variation can change outputs.
- **Deployment.** Full 1024px inference is not expected to fit comfortably in
  3.7 GB RAM; tiled inference plus quantization/distillation may be required.

## Ethical and safety notes

Synthetic stains can look plausible while being biologically wrong. Do not use
them to make diagnostic or treatment decisions. Any downstream study should
include pathologist review, external validation, and explicit uncertainty
reporting. The software is provided under MIT without warranty.

## Planned corrected release

1. ~~Rebuild 256px HEMIT HDF5 with `dapi = mihc[...,2]`.~~ Done and verified.
2. Re-verify the legacy 512 DAPI checkpoint provenance and record channel/split.
3. ~~Train a 1024px DAPI model on `ch2` (paired U-Net first).~~ First pass done;
   longer fine-tune and dual-branch comparison still required.
4. ~~Train a valid DAPI→H&E model on `ch2`.~~ First valid checkpoint done;
   quality gate not passed.
5. Evaluate full validation and test splits with mean ± std / CIs.
6. Publish weights with a manifest stating target channel and split only after
   metrics are reproducible.
7. Update PyPI, Hugging Face, Docker, and the demo only after the DAPI metrics
   are reproducible.
