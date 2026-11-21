# F1 launch contract — forward schedule-length test

Date: 2026-11-13. Research use only; no test945; no production action.
Status: **COMPLETE 2026-11-13 10:10 UTC — DO_NOT_PROMOTE.** Preflight passed
at 07:02 UTC and the kernel ran to completion. Best epoch 12: micro F1 0.1550,
count 0.271, density 0.872, split/merge 0.097/0.092; fails F1 ≥0.166, density,
and split/merge guards. Results `docs/f1_schedule16/results.json`; OOD check
`docs/maxpmx/f1_e12_forward_val_otsu.json`.

## Why this experiment

The 4-epoch fine-tunes were a screening budget, not a claim that four epochs is
enough. A3 (prior weight 10 + instance weight 5, constant LR 2e-5) peaked at
epoch 1 (micro F1 0.1396) and degraded through epoch 4
(0.1240/0.1239/0.1313). Schedule length and learning-rate decay were therefore
confounded with the recipe. F1 changes **only** the schedule:

- same data, augmentation, losses, weights, seed, and legacy epoch-200 init;
- prior weight 10, instance weight 5 (best A3 arm);
- **16 epochs**, cosine decay from 2e-5 to 0;
- checkpoint every epoch; object-evaluate e1, e2, e4, e8, e12, e16.

This tests whether the 4-epoch result was under-training or whether the recipe
(and the merge/shape failure) is the limiting factor. It is not a blind
"train longer" extension: every epoch is subject to the same gate.

## Recipe

- Config: `configs/hemit_dapi_f1_schedule16_512.yaml`
- Runner: `scripts/kaggle/train_f1_schedule16_512.py`
- Kernel: `bikasash/he-dapi-f1-schedule16-512` (private, T4, internet off)
- Code dataset: `bikasash/he-dapi-code-f1` (uploaded, ready 2026-11-13 ~06:52 UTC)
- Attach: `bikasash/hemit-dapi-1024-ch0-macenko`,
  `bikasash/hemit-he-nuclei-512`, `bikasash/he-dapi-he2dapi-legacy512-seed`
- Output: `/kaggle/working/checkpoints/he2dapi_f1_schedule16_512`
- Local pull: `/home/bikash/kaggle_out_f1/checkpoints/`

## Pre-registered gate (val63/1024, StarDist fluo, bootstrap 2000)

Compared with legacy e200 (micro F1 0.1328, location F1 0.2710, count error
0.268, density r 0.787, split 0.0737, merge 0.0759, p99 40.8):

- micro F1 >= **0.166** (25% relative) with grouped CI excluding no gain;
- count error <= 0.30 and density r >= 0.90;
- split/merge not worse than legacy;
- mean predicted p99 <= **80** (no A2b-style saturation);
- no blank-output increase; hard Dice not >0.02 below legacy.
Any epoch that misses is `DO_NOT_PROMOTE`. The best epoch is reported even if
the gate fails.

## Budget and stop

- 16 epochs x ~7.5 min/epoch on T4 ≈ **2 T4h**; cap 3 T4h.
- Stop on OOM/NaN, or if object F1 has not improved over legacy by e8 and the
  losses are flat; do not launch a longer run without a new contract.
- One GPU job at a time.

## Evaluation

1. Pull checkpoints after preflight SAFE.
2. `bash scripts/eval_f1_schedule16.sh` on HEMIT val63/1024.
3. `scripts/eval_maxpmx_external.py` on maxpmx val for the best 2 epochs
   (OOD screen, not model selection).
4. Record `docs/f1_schedule16/results.json`, update `LIVE_STATE.md`,
   `TRACKER.md`, `progress.json`, and the preprint.

## Resume

Rerun the same kernel with `F1_EPOCHS=16`; checkpoint dir persists only if the
Kaggle output is re-attached. `resume: auto` is set in the config.
