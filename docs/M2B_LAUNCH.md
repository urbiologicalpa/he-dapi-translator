# M2b-SEP launch contract — internal-instance separation

Date: 2026-11-20 UTC
Status: **PRE-REGISTERED / IMPLEMENTED / CPU-SMOKED / NOT LAUNCHED**
Parent: M2-CAL (`docs/M2_LAUNCH.md`, `docs/research/M2_CAL_RESULT.md`)
Gate: v2 SHA-256 `15497d67…` — unchanged
Budget: ≤1.5 T4h; Stage 3 used 3.07, remaining 5.93 T4h.

## Why this arm

M2-CAL's global foreground-mass loss moved count in the right direction
(e5 count 0.3382) but F1 fell to 0.3107; e1 remains the best F1 checkpoint
(0.3587) and fails count 0.3695 / split 0.0714 / merge 0.0665. The CPU
threshold diagnosis showed merge is not fixable by a fixed StarDist operating
point: e1 at prob 0.7 improves F1/count/split but merge rises to 0.0884.

The existing M1 auxiliary `boundary` target is the **outer contour** of the
foreground (`fg & ~eroded`), not the interface between two touching nuclei.
M2b therefore adds one mechanism: a fourth train-only auxiliary channel and
loss for **internal watershed separation** between adjacent DAPI instances.
The shipped generator/inference path is unchanged.

## Single change vs M2-CAL

| Item | M2-CAL | M2b-SEP |
|---|---|---|
| Seed | M1/M2 e1, SHA `a6e1fc07…` | same |
| 4ch prior input / prior10 / instance5 | unchanged | unchanged |
| Count loss | `ForegroundMassLoss`, weight 2.0 | unchanged |
| Instance targets | fg / centre / outer boundary | + **internal separation** |
| Aux head | 3 channels | **4 channels** (train-only) |
| Instance boundary weight | 0.5 | 0.5 |
| New separation weight | — | **1.0** |
| Epochs / lr | 8 / 1e-5 cosine | **6 / 5e-6 cosine** |
| Batch / accum | 1 / 8 | 1 / 8 |
| Config | `configs/hemit_dapi_m2cal_512.yaml` | `configs/hemit_dapi_m2b_sep_512.yaml`, SHA `b4e79ae2…` |
| Runner | `scripts/kaggle/train_m2cal_512.py` | `scripts/kaggle/train_m2b_sep_512.py`, SHA `de695b72…` |
| Code bundle | M2 bundle | rebuilt `/tmp/opencode/m2b_code/code_bundle.zip`, SHA `99c37ef6…`, 67 entries |
| Checkpoint dir | `he2dapi_m2cal_512` | `he2dapi_m2b_sep_512` |

No threshold, detector, gate, data split, augmentation, or inference change.

## Target / loss specification

`nuclei_aux_targets(..., return_separation=True)` now optionally returns a
fourth float32 target:

1. Threshold DAPI with Otsu, open, compute the Euclidean distance transform.
2. Detect centre peaks with `peak_local_max` (existing `peak_min_distance`).
3. Watershed `-distance` with those peaks as markers, masked to foreground.
4. Mark horizontal/vertical neighbours with different non-zero labels.
5. Dilate the internal interface by 1 px, intersect with foreground.

This marks only **interfaces between two nuclei**, not the outer contour. On a
real registered train patch: fg 9,738 px, outer boundary 7,860 px, internal
separation 2,581 px, so the target is non-trivial and distinct.

`AuxNucleiHead(separation=True)` emits a fourth logit. `InstanceNucleiLoss`
adds `BCE + soft Dice` on that channel with `instance_separation_weight`
(default 1.0). The head remains train-only and is discarded at inference.

## Gate v2 (unchanged)

Primary: full-field 1024 prior on the 63 registered eval indices, StarDist
`2D_versatile_fluo`, bootstrap 2000, no test945.

- micro F1 ≥ **0.3256**
- count error ≤ **0.30**
- density r ≥ **0.90**
- split ≤ **0.0640**, merge ≤ **0.0627**
- p99 ≤ **80**, no blank/saturation regression

An epoch must pass **all** thresholds. Primary target is merge ≤0.0627; report
all 6 checkpoints, not only the pixel-best. Verdict is `PROMOTE_CANDIDATE` or
`DO_NOT_PROMOTE`. No threshold tuning, seed shopping, or extension beyond e6.

Secondary comparability: the 512 center-crop prior, reported separately. The
primary cannot be swapped after results are seen.

## Stop rules

- Stop after 6 epochs or 1.5 T4h, whichever first.
- Stop if generated DAPI collapses (blank/p99 fail), separation loss diverges,
  or NaN appears.
- A positive result authorizes a separate confirmation/next arm, not a public
  claim or promotion; H5 remains a human gate.
- A negative result does **not** authorize adding micro-sam in the same arm.

## Verification completed before launch

- `configs/hemit_dapi_m2b_sep_512.yaml` SHA `b4e79ae2…`.
- Focused tests: 6 passed (`tests/test_instance_losses.py`).
- Full fast suite: **146 passed, 1 skipped, 4 deselected**.
- Real-data CPU smoke: 1 step, exact 4ch seed load, aux head
  `foreground/centre/boundary/separation`, finite losses
  (`instance 2.3282`, `count 0.0853`), val L1 0.0166 / SSIM 0.8486.
- Smoke checkpoint `/tmp/opencode/m2b_smoke` is evidence only, **not a result**.

## Pre-launch checklist (not yet executed)

1. Code bundle rebuilt locally at `/tmp/opencode/m2b_code/code_bundle.zip`, SHA
   `99c37ef605e29edb2a1ecbb3061a91feaa1329f7d76e76dd9c7198b56db3d721`
   (67 entries; includes `configs/hemit_dapi_m2b_sep_512.yaml`).
2. Stage the bundle in a versioned Kaggle dataset dir and upload as a new
   version of `bikasash/he-dapi-code-softprior`.
3. Keep the seed dataset `bikasash/he-dapi-m1-e1-seed`; verify SHA
   `a6e1fc074a2ef7d5f405a5637634e9f57f9a7317c41f397a19480de7ec7bd2f3`.
4. Use `scripts/kaggle/train_m2b_sep_512.py` (SHA `de695b72…`) and metadata
   `scripts/kaggle/he-dapi-m2b-sep-512.metadata.json`.
5. Run `bash scripts/crash_guard.sh --preflight`; require `SAFE`.
6. Push one T4 kernel, no internet, 6 epochs, cap 1.5 T4h; monitor filtered log.
7. Pull only after COMPLETE; evaluate all 6 checkpoints on the corrected
   val1024/stride-10 protocol.

## Evaluation command

```bash
$HOME/.venvs/he-dapi-eval/bin/python -m src.models.eval_nuclear \
  --mode object --checkpoint <checkpoint.pt> \
  --h5 data/processed/hemit_val_registered_1024.h5 \
  --num 630 --sample-stride 10 --patch-size 1024 --detector stardist \
  --he-nuclei-h5 data/processed/hemit_val_registered_he_nuclei_1024_eval63.h5 \
  --bootstrap 2000 --allow-unmanifested \
  --out docs/research/m2b/m2b_e<N>_fullprior_val1024.json
```

Use `data/processed/hemit_val_registered_he_nuclei_512.h5` only for the
secondary center-prior comparability run. Do not use test945.
