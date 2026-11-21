# maxpmx paired H&E–DAPI audit — 2026-11-13

## What it is

`maxpmx/dataset_dapi-he` is a second public paired H&E–DAPI cohort on Hugging
Face (Apache-2.0, 4,192 pairs, 512×512 RGB H&E + grayscale DAPI). It is not
HEMIT: the tissue, staining, scanner, and patch construction differ. It was
downloaded during the initial MVP and packed as
`data/processed/maxpmx_{train,val,test,512}.h5` with a random 80/10/10 split
(3,353/419/420).

## What is usable

- **Paired target:** both `he` and `dapi` are present; no channel inference is
  needed.
- **Size:** 4,192 pairs, enough for an external OOD screen or a future
  multi-source arm.
- **License:** Apache-2.0; usable with attribution.
- **Provenance limitation:** most filenames are single IDs. Grouping by the
  prefix before the first underscore gives 2,478 groups, but 2,470 are
  singleton groups; only 8 slides contribute multiple patches (largest: 1,830
  with 583, 1,996 with 275, 382 with 234). The existing H5 split is random, so
  patches from those 8 slides can appear in train, val, and test. It is **not**
  a clean source-disjoint benchmark as packed.
- **Pairing quality:** visual spot checks show aligned adipose/tissue fields,
  but some pairs are low-quality or clearly discordant (e.g. `1443_19_9`,
  `1830_27_6`). A StarDist H&E/DAPI spot check also shows detector-domain
  mismatch (H&E detector undercounts on many maxpmx fields). Do not train on
  the full cohort without a registration/quality filter and a grouped split.

## Zero-shot OOD screen (legacy forward, no training)

Checkpoint: `resources/models/checkpoints/he2dapi/generator_last.pt` (legacy
512, real DAPI). Data: 419 maxpmx validation patches at 512. Detector:
Otsu/watershed proxy (not the primary StarDist gate). Artifact:
`docs/maxpmx/legacy_forward_val_otsu.json`.

| Metric | HEMIT legacy e200 | maxpmx zero-shot |
|---|---:|---:|
| Micro object F1 | 0.1328 | **0.0478** |
| Mean location F1 (10 px) | 0.2710 | **0.1925** |
| Mean count error | 0.268 | **2.378** |
| Split rate | 0.0737 | 0.0134 |
| Merge rate | 0.0759 | 0.0258 |
| Mean predicted p99 | 40.8 | **16.7** |
| Blank rate | 0.0 | 0.0 |
| GT / predicted mean count | — | 201.6 / 152.2 |

Interpretation: the HEMIT-trained forward model does not transfer zero-shot to
maxpmx. Predictions are dark (p99 16.7) and object overlap collapses. This is
a **domain-shift signal**, not proof that maxpmx is unusable: the pairing/split
QC above is still required. It also means adding maxpmx to training is a new
experiment, not a free data increase.

## Other collected sources

| Source | Content | Best use |
|---|---|---|
| `codex_virtualhe_repo` / `codex_512.h5` | 35 paired H&E/DAPI-like patches | tiny external spot-check only |
| `mhist_512.h5` | 3,152 H&E-only patches (HP/SSA) | H&E encoder/segmentation robustness, not paired target |
| `bci_her2match` | H&E + IHC (HER2) pairs | stain-transfer/encoder research; IHC is not DAPI |
| `autofluor_transplant` | H&E + multi-channel fluorescence examples/code | methods/architecture reference; not a paired DAPI benchmark |
| `monuseg_256.h5` | DAPI-only nuclei/masks (37 patches) | detector/nuclei prior sanity checks, not translation |

No other local source provides a large, clean, paired H&E–DAPI training cohort.
They should not be mixed into the DAPI target without an explicit domain and
label audit.

## Decision

1. Use maxpmx as an **external OOD screen** now (zero GPU).
2. Do not train on maxpmx until a source-grouped split, registration/quality
   filter, and manual review subset exist.
3. The next GPU experiment is the HEMIT-only F1 schedule-length test; external
   maxpmx evaluation is reported alongside it, not used for model selection.

## 2026-11-13 — F1 e12 OOD check

- Checkpoint: `f1_schedule16_512/checkpoint_epoch12.pt` (best HEMIT F1 0.1550).
- 419 maxpmx val patches, same Otsu proxy; result
  `docs/maxpmx/f1_e12_forward_val_otsu.json`.
- Micro F1 **0.0256**, location F1 0.2004, count error **0.989**,
  split/merge 0.0087/0.0220, mean p99 19.3, blank 0, predicted mean count
  113.8 (GT 201.6).
- The HEMIT gain does **not** transfer: both strict F1 and predicted count fall
  relative to legacy (0.0478 / 152.2). Treat as HEMIT-specific overfitting;
  maxpmx remains OOD-screen only, not a training or promotion set.
