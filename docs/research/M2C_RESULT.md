# M2c-COUNT result — one-sided count-overprediction follow-up

Date: 2026-11-26 UTC
Task: **S3-013** (H7 approved 2026-11-23)
Kernel: `bikasash/he-dapi-m2c-count-512` v1, 4/4 epochs, **1934 s = 0.54 T4h**
(cap 1.5; H7 ceiling 2.0). Parent: `bikasash/he-dapi-m2b-e6-seed`
(`checkpoint_epoch6.pt`, SHA-256 `27a7bb5e…`), resumed with G + D + 4-channel
`aux_head` + optimizers (`start_epoch 0`). Pre-registration:
`docs/M2C_LAUNCH.md`. Gate v2 unchanged
(`15497d67aaf61d6e96f301cb27592eaf9af519fb897cbf087fb9052662ba2702`).
Test945 untouched.

## Verdict

**DO_NOT_PROMOTE.** No M2c epoch passes all gate v2 thresholds. The one-sided
overprediction loss raised micro F1 above the gate for every epoch, but
**count error worsened** relative to the M2b e6 parent (0.328 → 0.395–0.419)
and split/merge remained above threshold. The pre-registered mechanism is
**not supported**.

## Primary: full-field 1024 prior (63 patches, val1024/stride 10)

Gate: F1 ≥0.3256, count ≤0.30, density ≥0.90, split ≤0.0640, merge ≤0.0627,
p99 ≤80, blank 0.

| ep | F1 | count | density | split | merge | p99 | blank | result |
|---:|---:|---:|---:|---:|---:|---:|---:|---|
| 1 | 0.3493 | 0.3960 | 0.9154 | 0.0702 | 0.0669 | 41.08 | 0 | fail count/split/merge |
| 2 | 0.3442 | 0.4098 | 0.9195 | 0.0709 | 0.0664 | 44.41 | 0 | fail count/split/merge |
| 3 | 0.3428 | 0.3955 | 0.9225 | 0.0709 | 0.0669 | 42.65 | 0 | fail count/split/merge |
| 4 | **0.3494** | 0.4192 | 0.9184 | 0.0724 | 0.0658 | 42.76 | 0 | fail count/split/merge |

Closest epoch: **e4** on F1 (0.3494) but its count is the worst (0.4192).
Count margin-to-gate is +0.0955 to +0.1192; split +0.0058 to +0.0084; merge
+0.0031 to +0.0042. Every epoch fails three thresholds simultaneously.

## Absolute object counts (denominator-coupling check)

`merge_rate = merge_pred / pred_count`, so a lower count can inflate the ratio.
The failure is not a denominator artifact: absolute merges and predicted
objects both rose relative to e6.

| run | pred_count | merge_pred | split_gt | micro F1 |
|---|---:|---:|---:|---:|
| M2b e6 (parent) | 58,990 | 4,157 | — | 0.3334 |
| M2c e1 | 61,908 | 4,402 | 3,523 | 0.3493 |
| M2c e2 | 62,504 | 4,387 | 3,551 | 0.3442 |
| M2c e3 | 61,856 | 4,368 | 3,534 | 0.3428 |
| M2c e4 | 62,966 | 4,389 | 3,657 | 0.3494 |

## Interpretation

- **F1 improved, count got worse.** Every M2c epoch exceeds the frozen F1 gate
  (0.3256), which M2b e6 did not do as comfortably; recall was protected as the
  memo predicted. But the count overprediction increased, consistent with
  pre-registered risk #6: removing the underprediction penalty lets the model
  overpredict more in low-density patches.
- **The mechanism is the wrong lever.** M4 already showed labels, registration
  and the StarDist evaluator are clean; the residual is a model-side count
  bias. Changing the count-loss *form* at fixed weight/capacity did not remove
  it. Absolute merges also rose, so the split/merge coupling was not improved.
- **No extension.** The stop rules forbid extending or tuning the same arm.
  More epochs at this lr would not change the mechanism conclusion.

## Decision

- M2c = **DO_NOT_PROMOTE**; gate v2 unchanged; no test945; no promotion.
- The Stage 3 GPU budget is now **4.36/9 T4h** (4.64 T4h remaining; 0.54
  spent on this run).
- Do not launch another mechanism automatically. The next step is a human
  decision (H5 / stop-and-report) or a new pre-registration, not a schedule,
  seed, or threshold change. maxpmx remains OOD-diagnostic only.

## Artifacts (SHA-256)

- `docs/research/m2c/m2c_e{1..4}_fullprior_val1024.json` and
  `*_per_image.jsonl`.
- `docs/research/M2C_SCREEN.md` (0-GPU screen, SCREEN_FAIL).
- Pre-registration `docs/M2C_LAUNCH.md`.
- Code: `configs/hemit_dapi_m2c_count_512.yaml` `19ad137b…`;
  `scripts/kaggle/train_m2c_count_512.py` `db96eb5c…`;
  `src/models/losses.py` one-sided mode (default symmetric).
- Checkpoints pulled to
  `/home/bikash/kaggle_m2c_output/checkpoints/he2dapi_m2c_count_512/`.
- Kernel log: `logs/kaggle_m2c_monitor.log`; eval logs `logs/m2c_eval/`.
