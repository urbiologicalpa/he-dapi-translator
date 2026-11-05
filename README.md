# H&E ↔ DAPI Bidirectional Virtual Staining

> **CORRECTION 2026-10-23 — HEMIT channel audit.** The raw RGB TIFF has
> **`ch2=DAPI` (blue), `ch0=panCK` (red), `ch1=CD3` (green)**. The legacy 512
> public weights are therefore the **real H&E→DAPI** model; the 1024 `ch0`
> models and R-006 are panCK. ADR-014 is accepted, the 256 H5 has been rebuilt
> on `ch2`, and the loader now prefers `mihc[...,2]`. Corrected 1024 `ch2`
> forward and reverse baselines now exist, but they are undertrained and **not
> release quality**. The unpaired R-007 comparison was invalid for selection;
> the paired U-Net remains default. See
> [`docs/CHANNEL_AUDIT.md`](docs/CHANNEL_AUDIT.md) and [Results](#results).

[![guards](https://github.com/urbiologicalpa/he-dapi-translator/actions/workflows/ci.yml/badge.svg)](https://github.com/urbiologicalpa/he-dapi-translator/actions)
[![status](https://img.shields.io/badge/status-alpha-orange)](#status)
[![license](https://img.shields.io/badge/license-MIT-blue)](LICENSE)
[![python](https://img.shields.io/badge/python-3.10%2B-blue)](pyproject.toml)
[![PyPI](https://img.shields.io/pypi/v/he-dapi?label=pip%20install%20he-dapi)](https://pypi.org/project/he-dapi/)
[![research use only](https://img.shields.io/badge/use-research%20only-critical)](#limitations)

Product scaffold for a **bidirectional H&E ↔ DAPI virtual staining tool**: one
plugin/API/UI where a user can drop either modality and request the other on
whole pathology patches. Whole-slide inference is deferred.

**The bidirectional product is not available yet.** The best forward DAPI model
is the legacy 512px H&E→DAPI checkpoint; it is internal and not release quality.
A corrected 1024 `ch2` DAPI→H&E baseline now exists, but it is also undertrained
and not release quality. This repo does not claim a working bidirectional model
until both directions have trained, evaluated weights. The product thesis is
the unified workflow, not another one-way H&E → DAPI paper reproduction.

> **Important status (2026-10-23).** The earlier correction was backwards: the
> legacy 512 pipeline used **`ch2` = DAPI**, while the 1024 `ch0` pipeline
> trained **panCK**. The legacy 512 public checkpoint is therefore the real
> H&E→DAPI model (provenance verified: H5 `ch2` + HF SHA); the 1024 `ch0`
> checkpoints and R-006 are the panCK ablation. The 256 H5 has been rebuilt on
> `ch2`; corrected 1024 DAPI forward/reverse baselines now exist but are
> undertrained. R-007 (unpaired CycleGAN) is invalid for selection. See
> [Results](#results) and [`docs/MODEL_CARD.md`](docs/MODEL_CARD.md).

## Contents

- [Status](#status)
- [Why bidirectional](#why-bidirectional)
- [What is implemented](#what-is-implemented)
- [Data](#data)
- [Quick start](#quick-start)
- [Training](#training)
- [Inference](#inference)
- [Results](#results)
- [Repository layout](#repository-layout)
- [Roadmap](#roadmap)
- [Limitations](#limitations)
- [Citation](#citation)
- [License](#license)

## Status

| Area | State | Notes |
|---|---|---|
| Bidirectional plugin / one workflow | **Not available** | Direction router exists, but neither direction has release-quality weights; the product claim waits on those |
| H&E → DAPI (legacy 512) | **Real baseline / internal** | 200 epochs, full 630/945 eval; epoch200 now published to HF and pinned in API/package source; PyPI 0.1.2 republish pending |
| H&E → panCK ablation | **Complete / archived** | 1024 `ch0`; 20@512 + 1k@1024; full 630/945 eval; not DAPI |
| DAPI → H&E (corrected `ch2`) | **Valid baseline / not release quality** | `dapi2he_ch2_1024`; 256px val50 FID 285.29 / LPIPS 0.5129; 1024px FID 282.92 |
| Corrected 1024 DAPI forward | **Valid baseline / undertrained** | `he2dapi_ch2_1024`; 1024px val50 FID 215.38 / SSIM 0.7733; not release quality |
| Unpaired CycleGAN (R-007) | **Invalid for selection** | Completed 12:13 UTC; eval omitted FID/LPIPS and used a Tanh/[0,1] mismatch; paired U-Net remains default |
| Dual-branch Swin + FMF | **Not implemented** | `train_paired.py` currently builds the U-Net baseline |
| Data pipeline | **Implemented** | HEMIT 5,292 pairs; 256 H5 rebuilt on `dapi=mihc[...,2]`; loader prefers `mihc[...,2]` |
| Patch inference | **Implemented** | PyTorch + tiled 512px inference on CPU |
| WSI inference | **Not implemented (web)** | `/translate/wsi` returns 501; CLI streaming reader remains experimental and is not a product path |
| Backend / frontend | **Alpha** | FastAPI + React drag-and-drop UI; Docker staging build |
| PyPI packages | **Alpha** | `he-dapi` / `napari-he-dapi`; legacy 512 DAPI weights, HF SHA verified |

Hardware context:

- Local development/training box: **3.7 GB RAM, CPU only**.
- Corrected 1024px training target: **Kaggle Tesla T4 16 GB** (verified available).
- A full 1024px dual-branch model is not expected to fit comfortably for
  training on the 3.7 GB box; CPU deployment will use tiled inference and may
  require distillation/quantization.

## Why bidirectional

One-way H&E → DAPI is already published (HEMIT, mSIGHT, and related work). A
plain forward U-Net is a **baseline**, not the product differentiator. The gap is
a single tool that accepts either modality, routes to the right model, and
supports a bounded patch workflow with honest confidence/limitations; WSI is deferred.

That is the product thesis. The current repo is the first stage of it: fix the
data, establish a reproducible forward baseline, then train the reverse
direction, and only then expose both directions as one bidirectional plugin.

## What is implemented

### Models and losses

- **Implemented forward baseline:** a compact U-Net generator (3 → 1) with a
  PatchGAN discriminator, L1 + SSIM, optional DISTS, and a nuclei-Dice auxiliary
  loss. A corrected DAPI baseline is trained internally; it is the one-way
  baseline, not the bidirectional product.
- **Implemented reverse baseline:** the same U-Net with `--direction dapi2he`
  (1 → 3 channels), trained on the paired HEMIT data. The corrected `ch2`
  checkpoint exists but is undertrained.
- **Implemented unpaired baseline:** CycleGAN (`train_unpaired.py`, ResNet-9 +
  PatchGAN) on 256px H5. R-007 completed but is invalid for selection (no
  FID/LPIPS; Tanh/[0,1] mismatch); the paired U-Net remains default. CUT is not
  implemented.
- **Not implemented:** a unified bidirectional model, shared encoder/dual
  decoders, CUT, or release-quality reverse weights. A direction router exists.
- **Planned:** the HEMIT dual-branch generator (CNN-ResNet + Swin-T + feature-map
  fusion) and the full paper training protocol. The config name
  `hemit_dual_branch.yaml` is aspirational; the trainer currently selects the
  U-Net baseline.

### Data and inference

- Streaming HDF5 builders that avoid loading the full dataset into RAM.
- Correct HEMIT channel handling: **ch0 = panCK, ch1 = CD3, ch2 = DAPI**.
- Optional Macenko H&E normalization at pack time.
- 512px tiled patch inference with overlap averaging for larger still images.
- A CLI-only experimental WSI streaming path; the web/API WSI route is disabled.
- Resumable, atomic checkpoints for long CPU runs.
- FastAPI backend (`/health`, `/models`, `/translate`), SHA-verified model
  manifest, bounded patch uploads, React UI, and Docker staging build.
  `/translate/wsi` returns 501 until a real worker exists.

### Not implemented or not validated

- A unified bidirectional model or shared encoder/dual decoders.
- Release-quality DAPI or H&E weights (both are internal, undertrained).
- HEMIT dual-branch / Swin / FMF and CUT.
- Clinical or diagnostic validation of any kind.

## Data

The primary dataset is **HEMIT** (5,292 paired 1024×1024 patches):

| Split | Pairs |
|---|---:|
| Train | 3,717 |
| Val | 630 |
| Test | 945 |

| H&E input | DAPI (`ch2`) | panCK (`ch0`) |
|---|---|---|
| ![H&E](data/examples/hemit_he_example.png) | ![DAPI](data/examples/hemit_dapi_ch2_example.png) | ![panCK](data/examples/hemit_panck_ch0_example.png) |

Raw files live under `data/raw/hemit/extracted/{train,val,test}/{input,label}`.
HEMIT label TIFFs are 3-channel mIHC:

| Channel | Marker |
|---|---|
| `ch0` | **panCK** (red) |
| `ch1` | CD3 (green) |
| `ch2` | **DAPI** (blue) |

**Corrected data:** the 256px H5 files (`data/processed/hemit_*_256.h5`) were
rebuilt on 2026-10-23 with `dapi = mihc[...,2]` and `dapi_channel=2`. The 1024
H5 `dapi` cache is still `ch0`, but the loader deliberately reads
`mihc[...,2]` and ignores that cache. Do not use a `ch0` cache as DAPI.

Build the corrected native-resolution dataset:

```bash
uv run --extra data python -m scripts.data.pack_hemit_1024 \
  --splits train val test \
  --patch-size 1024 \
  --compression gzip --compression-level 4
```

This writes `data/processed/hemit_{train,val,test}_1024.h5` with `he`, `mihc`,
and `dapi` arrays plus metadata (`dapi_channel=2`, `channel_order`, Macenko
settings). See [`docs/DATA.md`](docs/DATA.md) for details and storage estimates.

Dataset license: **CC BY 4.0** (HEMIT). Code license: **MIT**. Attribution is
required when redistributing the dataset or derived weights.

## Quick start

### Local environment

```bash
git clone https://github.com/urbiologicalpa/he-dapi-translator.git
cd he-dapi-translator

python -m venv .venv
source .venv/bin/activate
pip install -e ".[lowram]"
```

For a CPU-only PyTorch install, follow the
[PyTorch selector](https://pytorch.org/get-started/locally/) or install the CPU
wheel first, then `pip install -e ".[lowram]"`.

### Run the tests

```bash
PYTHONPATH=. python -m pytest tests -q
```

The fast CI set covers channel order, dataset fallback behavior, resource
guards, imports, and a dummy inference smoke test. Heavy dummy-training tests
are marked `slow` and run manually or weekly.

### Backend + frontend

```bash
# backend (serves src/frontend/dist when built)
PYTHONPATH=. uvicorn src.backend.main:app --host 0.0.0.0 --port 8000

# frontend dev server (separate terminal)
cd src/frontend
npm install
npm run dev
```

Docker staging build:

```bash
docker build -t he-dapi-translator -f docker/Dockerfile .
```

### PyPI packages (alpha)

```bash
pip install he-dapi
he-dapi info
he-dapi translate -i he.png -o out.png -d he2dapi
```

> `he-dapi` 0.1.2 source resolves the legacy 512 epoch200 H&E→DAPI checkpoint,
> pinned by SHA-256. Epoch200 is published on HF and used by the API/Docker
> manifest; PyPI 0.1.2 is pending. It remains an internal research model, not a
> validated DAPI product.

## Training

### Legacy CPU baseline (real DAPI target)

```bash
PYTHONPATH=. python -m src.models.train_paired \
  --config configs/hemit_dual_branch.yaml \
  --resume auto --optimize-for lowram
```

This is the 512px, batch-2, grad-accum-4 legacy configuration. It reads
`mihc[...,2]` (DAPI) and produced the 200-epoch legacy DAPI checkpoint. The
1024 `ch0` U-Net run is the panCK ablation, not the DAPI experiment.

### Corrected `ch2` baselines (done, undertrained)

The corrected Kaggle run trained both directions on `mihc[...,2]` (DAPI):

- Forward `he2dapi_ch2_1024`: 1024px val50 FID 215.38, LPIPS 0.3899,
  PSNR 27.91, SSIM 0.7733, Pearson 0.5515.
- Reverse `dapi2he_ch2_1024`: 1024px val50 FID 282.92, LPIPS 0.5317,
  PSNR 15.42, SSIM 0.4891, Pearson 0.6644; at 256px FID 285.29, LPIPS 0.5129.
- Checkpoints: `resources/models/checkpoints/he2dapi_ch2_1024/` and
  `resources/models/checkpoints/dapi2he_ch2_1024/`.

Both are valid but undertrained and **not release quality**. The unpaired
CycleGAN R-007 was invalid for selection (no FID/LPIPS; Tanh/[0,1] mismatch),
so the paired U-Net remains default. Stage 2.5/2.5b quality runs and the Stage
2.5c soft-Dice probe are complete. The U-001 shared-trunk warm-start pilot was
also completed and rejected (forward Dice 0.0603, reverse SSIM 0.4478), so
separate directional models remain in use. See `docs/TRACKER.md` and
`docs/ARCHITECTURE_REVIEW.md` for current validation and product gates. Full
630/945 + CIs remain required before a release claim.

## Inference

Patch:

```bash
PYTHONPATH=. python src/models/infer.py \
  --input data/examples/he_example.png \
  --direction he2dapi \
  --checkpoint resources/models/checkpoints/he2dapi/generator_last.pt \
  --out /tmp/synthetic.png
```

WSI CLI (experimental, not exposed by the web API):

```bash
PYTHONPATH=. python src/models/infer.py \
  --input data/raw/wsi/CMU-1.svs \
  --direction he2dapi --wsi --stream \
  --out /tmp/wsi_synthetic.tiff
```

The current H&E→DAPI checkpoint is the legacy 512 model. The selected
DAPI→H&E Stage2.5b epoch20 checkpoint is
`resources/models/checkpoints/dapi2he/generator_epoch20.pt` and is resolved by
the API manifest, but it is undertrained, not release quality, and not yet in the
PyPI packages:

```bash
PYTHONPATH=. python src/models/infer.py \
  --input dapi.png --direction dapi2he \
  --checkpoint resources/models/checkpoints/dapi2he_ch2_1024/generator_last.pt \
  --out /tmp/synthetic_he.png
```

## Results

### DAPI target: legacy 512 baseline

The only full-split DAPI model is the legacy 512px 200-epoch run (`ch2`).
Full 630 val / 945 test:

| Split | n | SSIM | Pearson | PSNR (dB) |
|---|---:|---:|---:|---:|
| val | 630 | 0.739 | 0.507 | 29.23 |
| test | 945 | 0.789 | 0.878 | 30.65 |

This is non-paper protocol; provenance is verified (H5 target `mihc[...,2]` and
HF SHA match). Do not treat it as release quality.

Reference numbers from the HEMIT paper (DAPI column, for orientation only):

| Model | SSIM | Pearson | PSNR (dB) |
|---|---:|---:|---:|
| U-Net | 0.791 | 0.659 | 27.929 |
| Pix2Pix U-Net | 0.775 | 0.652 | 27.691 |
| Dual-branch (paper) | **0.815** | **0.716** | **28.610** |

These are paper results on HEMIT, not results from this repository. The
comparison protocol and table templates are in
[`docs/BENCHMARK.md`](docs/BENCHMARK.md).

### Corrected 1024 `ch2` baselines (50 val crops, undertrained)

| Direction | px | FID ↓ | LPIPS ↓ | PSNR | SSIM | Pearson | L1 ↓ |
|---|---:|---:|---:|---:|---:|---:|---:|
| H&E → DAPI (`he2dapi_ch2_1024`) | 1024 | 215.38 | 0.3899 | 27.91 | **0.7733** | 0.5515 | 0.0250 |
| DAPI → H&E (`dapi2he_ch2_1024`) | 1024 | **282.92** | **0.5317** | 15.42 | 0.4891 | **0.6644** | 0.1505 |
| DAPI → H&E, same checkpoint | 256 | 285.29 | 0.5129 | 15.45 | 0.4772 | 0.6286 | 0.1548 |

These are valid `ch2` baselines, but both directions remain undertrained and
**not release quality**. The unpaired R-007 CycleGAN was invalid for selection
(no FID/LPIPS; Tanh/[0,1] mismatch), so the paired U-Net remains default. Full
630/945 + CIs are still required before any v0.2.0 claim.

### panCK ablation (do not read as DAPI)

The 1024 `ch0` run optimized panCK. Its checkpoints and R-006 belong to this
ablation. Full 630 val / 945 test SSIM is 0.670 / 0.725 (forward) and
0.437 / 0.593 (reverse); those numbers are not DAPI quality. See
[`docs/RESULTS.md`](docs/RESULTS.md) and
[`docs/ABLATION_PANCK.md`](docs/ABLATION_PANCK.md).

## Repository layout

```
configs/                  training configs (CPU baseline + planned 1024 DAPI)
scripts/data/             dataset builders (HEMIT 512/1024, BCI, extraction)
scripts/kaggle/           Kaggle GPU training helper
src/models/               datasets, losses, trainers, inference, evaluation
src/utils/                resource monitor, tiling, WSI loader, stain norm, tracker
src/backend/              FastAPI inference server
src/frontend/             React drag-and-drop UI
packages/                 PyPI packages: he-dapi, napari-he-dapi
resources/                dataset scripts, model cards, papers, checkpoints
docs/                     data, model card, results, deployment, tracker
tests/                    channel, dataset, resource-guard, import, smoke tests
docker/                   multi-stage image + compose
```

Generated artifacts are git-ignored:

- `data/raw/`, `data/processed/`
- `resources/models/checkpoints/`
- `*.h5`, `*.pt`, `*.onnx`
- logs, profiles, and local tokens

## Roadmap

- [x] Stream HEMIT into resumable HDF5 without OOM on a 3.7 GB box.
- [x] Identify and fix the DAPI channel-order bug (`ch2`, not `ch0`).
- [x] Add channel-order regression tests and a corrected 1024px builder.
- [x] Confirm Kaggle T4 availability and the free GPU quota path.
- [x] Archive the panCK ablation and record full 630/945 benchmark numbers.
- [x] Build and verify 256px HEMIT HDF5 on `dapi=mihc[...,2]`.
- [x] Train a corrected U-Net H&E → DAPI baseline on `ch2` data (undertrained).
- [x] Run the full 630-image validation and 945-image held-out test evaluation.
- [ ] Implement/vendor the dual-branch Swin-T + FMF generator.
- [x] Train panCK → H&E `ch0` ablation; full 630/945 eval.
- [x] Run a DAPI → H&E comparison on the rebuilt `ch2` 256 H5; R-007 unpaired run was invalid for selection.
- [x] Add a direction router so one plugin/API accepts either modality.
- [x] Benchmark 512px tiled / ONNX/INT8 CPU inference (`docs/BENCHMARK.md`).
- [ ] Ship **bidirectional v1** only after both directions have trained, evaluated
      weights; until then this is a one-way research preview.
- [ ] Publish model cards with intended use, limits, and failure modes.

## Limitations

- **Not for clinical use.** Outputs are synthetic research images and have not
  been reviewed by pathologists or validated for diagnosis.
- **Not bidirectional yet.** The direction router exists, but neither model is
  release quality, so the product claim waits.
- **Public weights are the legacy 512 DAPI model.** The 1024 `ch0`
  checkpoints and R-006 are panCK and must not be presented as DAPI.
- **Reverse model is a baseline only.** DAPI → H&E is trained/evaluated but not release quality.
- **Architecture gap.** The config and README previously described a
  dual-branch Swin/FMF model that the trainer did not implement. The code now
  documents the U-Net baseline explicitly; the dual-branch is still planned.
- **Validation is full-split but not clinical.** The legacy baseline uses 630
  val / 945 test; the corrected `ch2` baselines have 50-crop selection metrics.
  The unpaired R-007 run was invalid for selection. There is no clinical
  validation.
- **CPU limits.** Full 1024px inference/training does not fit comfortably on
  3.7 GB RAM. Deployment will require tiled inference and likely quantization
  or distillation.
- **Dataset scope.** HEMIT is same-slide aligned mIHC data; performance on other
  scanners, stains, tissues, and misaligned sections is unknown.

## Citation

If you use the HEMIT dataset or the dual-branch method, cite the original work:

```bibtex
@inproceedings{bian2024hemit,
  title     = {HEMIT: H\&E to Multiplex-immunohistochemistry Image Translation
               with Dual-Branch Pix2pix Generator},
  author    = {Bian, Chang and others},
  booktitle = {MICCAI Workshop on Multiscale Multimodal Medical Imaging (MMMI)},
  year      = {2024},
  eprint    = {2403.18501},
  archivePrefix = {arXiv}
}
```

Dataset: [BianChang/HEMIT-DATASET](https://github.com/BianChang/HEMIT-DATASET)
(CC BY 4.0). Reference implementation:
[BianChang/Pix2pix_DualBranch](https://github.com/BianChang/Pix2pix_DualBranch)
(MIT).

If you use this software, cite it via [`CITATION.cff`](CITATION.cff).

## License

Code: **MIT** (see [`LICENSE`](LICENSE)). HEMIT data: **CC BY 4.0**. Model
weights derived from HEMIT inherit the dataset's attribution requirements.
Nothing in this repository is a medical device or a clinical decision support
system.

## Contributing

See [`CONTRIBUTING.md`](CONTRIBUTING.md) and [`CODE_OF_CONDUCT.md`](CODE_OF_CONDUCT.md).
Good first issues are labeled on GitHub. Please do not open PRs that present the
panCK/`ch0` ablation as a DAPI result.

## Author

**Bikash Kumar** ([@urbiologicalpa](https://github.com/urbiologicalpa)) —
Python / ML / computational biology. Open to collaboration on virtual staining,
digital pathology, and low-resource ML.
