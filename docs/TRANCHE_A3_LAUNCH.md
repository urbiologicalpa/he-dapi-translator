# Tranche A3 launch contract — joint H&E-prior + instance supervision

Date: 2026-11-12 (user-authorized R&D; goal is bidirectional, no time pressure).
Status: launch pending push; no production action; no test945.

## Evidence and hypothesis

- A2 (prior weight 5, dilation 5): best e3 micro F1 **0.1390**, count error
  0.2795, density r 0.777, split 0.078 / merge 0.092. Prior loss rose
  (0.7426→0.7586): weak distillation.
- A2b (prior weight 20, dilation 5): prior loss fell (0.3821→0.2486) and
  localization/count improved (loc F1 0.281→**0.381**, count error
  **0.251**, density r **0.935**), but micro F1 **0.1139–0.1251** and merge
  **0.112–0.122**; splits fell to 0.022–0.027. The model now puts signal at
  H&E nuclei and calibrates counts, but joins adjacent nuclei (IoU recall at
  0.5 is 0.100–0.112).
- Tranche A instance arm (instance aux weight 5, no H&E prior): micro F1
  **0.1333** (best instance), loc F1 0.2795, but count error 0.401 and density
  r 0.720. Boundary/instance supervision improved shape without count control.
- **Hypothesis:** the A2b failure is a merge/shape failure, not localization.
  Combining the A2b prior (count/localization) with the Tranche A instance head
  (foreground/centre/boundary) should recover IoU F1 while keeping count
  calibration and improving splits/merges.

## Arms (sequential; one kernel)

| arm | prior weight | instance weight | config | output |
|---|---:|---:|---|---|
| prior20 | 20 | 5 | `configs/hemit_dapi_prior_instance_512.yaml` | `/kaggle/working/checkpoints/he2dapi_prior_instance20_512` |
| prior10 | 10 | 5 | `configs/hemit_dapi_prior_instance10_512.yaml` | `/kaggle/working/checkpoints/he2dapi_prior_instance10_512` |

Both: 4 epochs, 512 px, batch 1 × grad-accum 8, ngf 64, lr 2e-5, seed 42,
seeded from the legacy epoch-200 generator (`--init-from`; fresh optimizer,
D, and aux head). Training-only targets: H&E StarDist prior H5
(`hemit_train_he_nuclei_512.h5`, prob 0.05) and DAPI-derived
foreground/centre/boundary. Inference remains 3-channel H&E → 1-channel DAPI.

## Pre-registered gate (val63/1024, StarDist fluo, bootstrap 2000)

Compared with legacy e200 (micro F1 0.1328, count error 0.268, density r 0.787):

- micro F1 ≥ **0.166** (25% relative), grouped CI excluding no improvement;
- count error ≤ 0.30 and density r ≥ 0.90;
- split/merge not worse than legacy (split 6.1% / merge 9.3%) and merge below
  A2b's 0.122;
- hard Dice no more than 0.02 below legacy; no blank-output increase;
- L1 no worse than +5%; true SSIM no more than 0.01 below legacy.

The prior is training-only and does not change inference; no gated-hybrid claim.
FID/LPIPS remain diagnostics.

## Budget, stop, resume

- Budget: 2 arms × 4 epochs ≈ 1 T4h; cap 4 T4h. One kernel, no concurrent run.
- Stop an arm on OOM/NaN, or if the instance loss does not fall after epoch 2;
  stop the recipe if neither arm shows object-location progress by e2.
- Resume: rerun the same kernel with `A3_ARMS` / `A3_EPOCHS`; per-epoch
  checkpoints persist in the output only if the output dataset is re-attached.
- Preflight: `bash scripts/crash_guard.sh --preflight` must be SAFE before push.

## Artifacts

- Code dataset: `bikasash/he-dapi-code-a3` (code bundle with the two configs,
  instance + prior loss support).
- Attach: `bikasash/hemit-dapi-1024-ch0-macenko`,
  `bikasash/hemit-he-nuclei-512`, `bikasash/he-dapi-he2dapi-legacy512-seed`.
- Kernel: `bikasash/he-dapi-tranche-a3-prior-instance-512`.
- Local results after pull: `docs/tranche_a3/` (per-epoch object JSON/jsonl,
  `results.json`). No test945.
