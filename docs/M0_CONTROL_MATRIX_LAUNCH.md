# M0 control matrix — pre-registration

Task: S1-002 (eval-auditor). Status: **PRE-REGISTERED, NOT EXECUTED**.
Created: 2026-11-17 UTC. Blueprint: `docs/STAGE_3_BLUEPRINT.md` §1.1.
Execution is blocked until the user explicitly approves a Kaggle CPU kernel push.
No GPU, no training, no Kaggle push, and no `test945` access are authorized here.

## Hypothesis

The +94.3% forward object-F1 gain attributed to data registration is currently
single-arm. Once legacy e200 and Stage 2.5b e17 are scored on the same
registered val 1024 + StarDist protocol as F1 e12, the legacy checkpoint will
serve as the true matched control. Prediction: F1 e12 remains materially above
legacy on registered val, while Stage 2.5b e17 does not exceed F1 e12. The
comparison tests whether the gain is data repair plus model schedule rather than
a detector or split artifact.

## One-variable comparison

Only the frozen generator checkpoint changes. Dataset file, split, patch
indices, detector, matching rule, bootstrap seed, image size, and generator
capacity are identical across the three arms.

## Exact protocol

- Dataset: `data/processed/hemit_val_registered_1024.h5`
- Local H5 SHA-256: `2f339c4cf2d17d3bd349492acd6bbd719a353a293191f15e93cd341cf762443a`
- Detector: StarDist `2D_versatile_fluo` (`--detector stardist`), identical
  detector on ground-truth and predicted DAPI
- Patches: `--num 630 --sample-stride 10` (63 patches, all 10 val source groups)
- Model input: `--patch-size 1024 --ngf 64`
- Uncertainty: `--bootstrap 2000`, source-prefix cluster bootstrap
- Mode: `--mode object`
- Manifest handling: `--allow-unmanifested`; record the actual checkpoint SHA-256

Command shape (run by `scripts/eval_control_matrix.sh`):

```bash
PYTHONPATH=. "$HOME/.venvs/he-dapi-eval/bin/python" -m src.models.eval_nuclear \
  --mode object \
  --checkpoint <CHECKPOINT> \
  --manifest resources/models/manifest.json \
  --h5 data/processed/hemit_val_registered_1024.h5 \
  --provenance-root data/raw/hemit/extracted \
  --num 630 --sample-stride 10 --patch-size 1024 --ngf 64 \
  --detector stardist --bootstrap 2000 --allow-unmanifested \
  --out docs/research/control_matrix/<ARM>_registered_val1024_stardist.json \
  --per-image-out docs/research/control_matrix/<ARM>_registered_val1024_stardist_per_image.jsonl
```

## Checkpoints (frozen)

| Arm | Role | Path | Expected SHA-256 |
|---|---|---|---|
| `legacy_e200` | legacy forward control | `resources/models/checkpoints/he2dapi/checkpoint_epoch200.pt` | `6789d7d244cc6ac93dffd98a30ed2c17498aa7ee6081560dedac5173b44042aa` |
| `f1_e12` | F1 schedule-16 best forward | `/home/bikash/kaggle_out_f1/checkpoints/he2dapi_f1_schedule16_512/checkpoint_epoch12.pt` | `5f416f6472690c5cd5f1433f02c92dc5fcfe3029de28af5fdf27cf86266af6dd` |
| `stage25b_e17` | Stage 2.5b best forward (file epoch 17) | `/home/bikash/kaggle_out_stage25b_forward/checkpoints/dapi_quality/checkpoint_best.pt` | `3850b8ba4f6543c3a2e76f125ca5f33164777edc31a6decbe6cee8c300523f72` |

The script skips a missing checkpoint with an explicit message and refuses to
run an arm whose SHA-256 differs from the registered value. It never writes a
placeholder result. Existing result JSONs are immutable and are never
overwritten.

## Gate V2 rule

Verbatim rule text:

```text
forward gate v2: micro_F1 >= 1.25 * legacy_registered_F1; density_r >= 0.90; count_error <= 0.30; split <= legacy_registered_split; merge <= legacy_registered_merge; mean_p99 <= 80; no blank regression; protocol = registered val1024, StarDist 2D_versatile_fluo, 63 patches, num=630 sample-stride=10
```

- Rule SHA-256: `15497d67aaf61d6e96f301cb27592eaf9af519fb897cbf087fb9052662ba2702`
- Hash convention: SHA-256 over the exact UTF-8 rule bytes above, **without a
  trailing newline**. The script re-derives this hash from its embedded rule and
  writes `docs/research/control_matrix/gate_v2.sha256`.
- `legacy_registered_F1`, `legacy_registered_split`, and
  `legacy_registered_merge` are the corresponding aggregate values from the
  `legacy_e200` arm on this exact protocol.
- `no blank regression` means the candidate blank-output rate must not exceed
  the legacy arm's blank-output rate on the same patches.

### Relationship to the old 0.166 threshold

The old absolute `micro_F1 >= 0.166` threshold is **superseded for model
comparison only**. It may still be cited as a historical absolute reference,
but it is not the promotion rule for this matrix. The control is
legacy-e200-on-registered-val, not the old misregistered-val 0.1328. This
prevents goalpost movement in either direction: before M0 the old threshold made
the F1 arm look closer to passing than a matched control supports, and after M0
the relative rule prevents a lower legacy baseline from being used to lower the
bar silently.

## Budget

- GPU T4 hours: **0**
- Compute: Kaggle CPU or local CPU only, StarDist `2D_versatile_fluo`
- Runs: one evaluation job containing the three frozen checkpoints; no
  concurrent kernels
- No training, no fine-tuning, no checkpoint selection from test data

## Stop rules

Stop and report without producing a result if any of the following occurs:

1. A checkpoint is missing.
2. A checkpoint SHA-256 differs from the value above.
3. StarDist or the eval venv is unavailable on the execution host.
4. The registered val H5 is missing, or its hash differs from the recorded
   execution-host hash without an explicit provenance note.
5. `test945` or any unregistered split is referenced.
6. The protocol would change after seeing any arm's result.
7. A result JSON already exists; treat it as immutable and do not overwrite it.
8. A candidate produces a blank-output rate worse than legacy, or non-finite
   metrics.
9. Any request to tune the gate, thresholds, patch list, detector, or bootstrap
   seed after results are visible.

## Sealed-test policy

`test945` remains sealed for this task and every downstream decision in Stage 3.
No test945 patch, aggregate, or per-image output may be read, scored, or used for
model selection. Unlock requires the blueprint's human-review path and explicit
user approval; this pre-registration does not authorize it.

## Reporting

- Outputs: `docs/research/control_matrix/` (three JSONs, three per-image JSONLs,
  `SUMMARY.txt`, `gate_v2.txt`, `gate_v2.sha256`)
- Logs: `logs/control_matrix/<arm>.log`
- Final summary path printed by the script: `docs/research/control_matrix/SUMMARY.txt`
- Report pooled metrics, per-source-group F1, and grouped bootstrap CIs; state
  explicitly that this is proxy evidence, not AR-09.
- Results, once written, are immutable; interpretation is appended elsewhere.
