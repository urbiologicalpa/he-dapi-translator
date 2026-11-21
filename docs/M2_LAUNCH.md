# M2-CAL launch contract — count calibration

Date: 2026-11-19 UTC
Status: **COMPLETE 2026-11-19 / GATE FAIL / DO_NOT_PROMOTE** — see `docs/research/M2_CAL_RESULT.md`
Kernel: `bikasash/he-dapi-m2cal-512` (private, T4, no internet)
Budget: ≤2 T4h; Stage 3 cap 9 T4h, used 2.08, remaining 6.92.

## Why this arm

M1 with the full-field 1024 prior already passes F1 (0.3480) and density
(0.9125) but over-predicts nuclei (count error 0.4830; 1047 vs 768 GT) and
splits (0.0789). The residual defect is calibration/split, not prior coverage.
M1 already contains centre/boundary supervision, so a second "centre/boundary"
arm would not be a new variable. M2-CAL therefore adds exactly one mechanism:
a differentiable foreground-mass loss on the generated DAPI.

## Fixed recipe (single change)

| Item | Value |
|------|-------|
| Source | M1 `task_config.yaml` recipe, 4ch prior input |
| Prior weight / instance weight | 10.0 / 5.0 (unchanged) |
| New loss | `ForegroundMassLoss` on `aux_targets["fg"]`, weight **2.0** |
| Seed | M1 full-field-prior best object e1, SHA `a6e1fc07…` (exact 4ch load) |
| Epochs / lr | 8 / 1e-5 cosine, batch 1, grad_accum 8 |
| Data | registered train 3591, val 630, test sealed |
| Config | `configs/hemit_dapi_m2cal_512.yaml`, SHA `edec75da…` |
| Code bundle | SHA `80a1396e…` (includes count loss + config) |
| Runner | SHA `a2f59c70…` |

`ForegroundMassLoss` compares the soft mask mass
`sigmoid((fake - 0.1)/0.05)` to the real-DAPI Otsu foreground mass, per patch,
and penalizes relative absolute error. It does not add parameters or change
inference.

## Gate v2 (unchanged thresholds)

Primary decision is on the **deployment-representative full-field 1024 prior**
for the 63 registered eval indices, StarDist `2D_versatile_fluo`, bootstrap
2000, no test945:

- micro F1 ≥ **0.3256**
- count error ≤ **0.30**
- density r ≥ **0.90**
- split ≤ **0.0640**, merge ≤ **0.0627**
- p99 ≤ **80**, no blank/saturation regression

Secondary, for M1 comparability only: the 512 center-crop prior. Both are
reported; the primary cannot be swapped after results are seen.

An epoch must pass **all** thresholds. `count <= 0.30` and `split <= 0.0640`
are the expected hard constraints. Report every checkpoint (8), not only the
pixel-best. Verdict is `PROMOTE_CANDIDATE` or `DO_NOT_PROMOTE`; no threshold
tuning, no seed shopping, no extension beyond e8 in this arm.

## Stop rules

- Stop after 8 epochs or 2 T4h, whichever first.
- If count loss diverges or generated DAPI collapses (blank/p99 fail), stop and
  record `DO_NOT_PROMOTE`.
- A positive result only authorizes M2b/M3 planning, not a public claim.

## Launch commands (executed; SAFE preflight 2026-11-19T05:20:31Z)

```bash
bash scripts/crash_guard.sh --preflight
KAGGLE_API_TOKEN="$(cat ~/.kaggle/api_token)" .venv/bin/kaggle datasets version \
  -p .tmp_kaggle_code_softprior -m "M2-CAL: foreground-mass calibration code"
KAGGLE_API_TOKEN="$(cat ~/.kaggle/api_token)" .venv/bin/kaggle datasets create \
  -p .tmp_kaggle_seed_m2cal
KAGGLE_API_TOKEN="$(cat ~/.kaggle/api_token)" .venv/bin/kaggle kernels push \
  -p .tmp_kaggle_kernel_m2cal
```

Attach: `bikasash/he-dapi-code-softprior`, `bikasash/hemit-dapi-registered-512`,
`bikasash/hemit-he-nuclei-registered-512`, `bikasash/he-dapi-m1-e1-seed`.

Monitor:

```bash
KAGGLE_API_TOKEN="$(cat ~/.kaggle/api_token)" .venv/bin/kaggle kernels status \
  bikasash/he-dapi-m2cal-512
KAGGLE_API_TOKEN="$(cat ~/.kaggle/api_token)" .venv/bin/kaggle kernels logs \
  -f bikasash/he-dapi-m2cal-512 | grep -E '\[Epoch|\[VAL\]|\[BEST\]|\[DONE\]|Error'
```

## Evaluation command (local CPU, eval env)

```bash
$HOME/.venvs/he-dapi-eval/bin/python -m src.models.eval_nuclear \
  --mode object --checkpoint <checkpoint.pt> \
  --h5 data/processed/hemit_val_registered_1024.h5 \
  --num 630 --sample-stride 10 --patch-size 1024 --detector stardist \
  --he-nuclei-h5 data/processed/hemit_val_registered_he_nuclei_1024_eval63.h5 \
  --bootstrap 2000 --allow-unmanifested \
  --out docs/research/m2/m2_e<N>_fullprior_val1024.json
```

**Correction:** the prior H5 is populated every 10th row, so use
`--num 630 --sample-stride 10 --patch-size 1024`; `--num 63` on rows 0..62 is
invalid (blank priors). Record full-field and 512-center results separately.
Do not use test945.
