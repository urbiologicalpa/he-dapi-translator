# Tranche A launch contract — Arm A vs Arm B

**Status: COMPLETE 2026-11-09 14:06 UTC; GATE FAIL, DO_NOT_PROMOTE.**
Kernel v2 (user-authorized):
<https://www.kaggle.com/code/bikasash/he-dapi-tranche-a-instance-512>.
Both arms ran 4 epochs in ~54 min. Val63/1024 StarDist result:
legacy **0.1328** micro F1 / 0.268 count err / 0.787 density r;
control 0.1225 / 0.303 / 0.713; instance 0.1333 / 0.401 / 0.720.
Arm B beat control on F1 (+8.8% relative) but only +0.4% vs legacy (target
+25%) and failed the count guardrails. Bootstrap CIs overlap.
Artifacts: `docs/tranche_a/results.json` and per-candidate JSON/jsonl;
generators in `/home/bikash/kaggle_out_tranche_a/checkpoints/`.
**Do not relaunch this recipe unchanged; a different forward strategy or
data-side fix needs a user decision.**

## Question

Does training-only nucleus foreground + centre-heatmap + boundary supervision
(Arm B) improve DAPI nucleus-instance fidelity over a matched pixel/GAN recipe
(Arm A), starting from the legacy forward epoch200 generator?

- Arm A (`hemit_dapi_control_512.yaml`): L1 + SSIM + GAN + existing nuclei Dice,
  no instance targets.
- Arm B (`hemit_dapi_instance_512.yaml`): Arm A + `AuxNucleiHead` and
  `InstanceNucleiLoss` (fg/centre/boundary) with weight 5.0.
- Seed: `resources/models/checkpoints/he2dapi/generator_last.pt` (46/46 G
  tensors equal to `checkpoint_epoch200.pt`; manifest SHA `849697d7…`).
- No test945. Validation uses 50 fixed crops from `hemit_val_1024.h5`.

## Local readiness evidence (2026-11-09)

- Fast suite: `81 passed, 4 deselected` (includes 3 new instance tests).
- 2-epoch CPU smoke at 256px/ngf16: completed, `instance` loss logged
  (2.4578 → 2.4357), checkpoint includes `aux_head`, ONNX export OK.
- `--init-from` compatibility: 46/46 tensors load into `UNetGenerator(3,1,ngf=64)`.
- Preflight SAFE (C: ~31 GB free). Do **not** launch while any local training is
  running (`pgrep -f train_paired`).

## Artifacts

| Item | Path |
|---|---|
| Arm A config | `configs/hemit_dapi_control_512.yaml` |
| Arm B config | `configs/hemit_dapi_instance_512.yaml` |
| Kaggle runner | `scripts/kaggle/train_tranche_a.py` |
| Kernel metadata | `scripts/kaggle/he-dapi-tranche-a-instance-512.metadata.json` |
| Code changes | `src/models/{datasets,losses,train_paired}.py` |
| Seed dataset | `bikasash/he-dapi-he2dapi-legacy512-seed` |
| Data dataset | `bikasash/hemit-dapi-1024-ch0-macenko` (loader reads `mihc[...,2]`) |

## Build the code bundle (working tree; not a git archive)

```bash
cd /home/bikash/he-dapi-translator
rm -rf /tmp/he-dapi-tranche-a && mkdir -p /tmp/he-dapi-tranche-a
rsync -a --exclude data --exclude resources --exclude .git --exclude logs \
  --exclude .venv --exclude __pycache__ --exclude '*.pyc' \
  src configs scripts pyproject.toml README.md /tmp/he-dapi-tranche-a/
cd /tmp/he-dapi-tranche-a && zip -qr code_bundle.zip .
sha256sum code_bundle.zip
```

Upload that zip as a new private dataset version, e.g.
`bikasash/he-dapi-code-tranche-a`. Kernel metadata:

```json
{
  "id": "bikasash/he-dapi-tranche-a-instance-512",
  "title": "he-dapi tranche A instance 512",
  "code_file": "train_tranche_a.py",
  "language": "python",
  "kernel_type": "script",
  "is_private": true,
  "enable_gpu": true,
  "enable_tpu": false,
  "enable_internet": false,
  "dataset_sources": [
    "bikasash/he-dapi-code-tranche-a",
    "bikasash/hemit-dapi-1024-ch0-macenko",
    "bikasash/he-dapi-he2dapi-legacy512-seed"
  ],
  "kernel_sources": [],
  "competition_sources": [],
  "model_sources": [],
  "machine_shape": "NvidiaTeslaT4"
}
```

## Push (ONLY after approval)

```bash
KAGGLE_API_TOKEN="$(cat ~/.kaggle/api_token)" \
  .venv/bin/kaggle kernels push -p /home/bikash/kaggle_stage/tranche_a
```

Set `TRANCH_A_EPOCHS=4` (default) and `TRANCH_A_STAGE=both`. If quota is tight,
run `control` first, then `instance` in a second session; per-epoch checkpoints
are resumable.

## Budget and stop rules

- Expected: ~1.5–2.5 h per arm at 512px, batch 1 × grad-accum 8, ngf 64.
- Hard cap: **8 T4 hours total**. If arm A has not finished epoch 2 within 3 h,
  stop and reassess; do not extend epochs before seeing the object gate.
- Stop on OOM, NaN loss, or stalled `instance` loss (Arm B).
- Pull only after each arm writes `checkpoint_last.pt` and `generator_last.pt`.

## Gate (evaluated locally after pull)

Run the existing evaluator on val 630, ignoring test945:

- Primary: object micro F1 at 10 px must improve **≥25% relative** over the
  legacy forward reference (`0.1328` → target `≥0.166`).
- Guardrails: count Pearson `≥0.90` (legacy `0.787`); Dice non-inferior to
  legacy (`0.4315`); SSIM not worse than `0.7389` by more than 0.02.
- If Arm B beats Arm A on F1 but not on the guardrails, do not promote; report
  the trade-off and stop.
