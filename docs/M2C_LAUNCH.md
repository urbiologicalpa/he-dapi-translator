# M2c-COUNT launch contract — one-sided count-overprediction follow-up

Date: 2026-11-23 UTC
Task: **S3-013** (H7 approved 2026-11-23)
Status: **PRE-REGISTERED / NOT IMPLEMENTED / NOT LAUNCHED**
Parent: M2b-SEP epoch 6 (`docs/M2B_LAUNCH.md`, `docs/research/M2B_RESULT.md`)
Gate: **v2 unchanged** — SHA-256
`15497d67aaf61d6e96f301cb27592eaf9af519fb897cbf087fb9052662ba2702`
Budget: H7 ceiling **≤2.0 T4h** for this arm; Stage 3 used 3.82/9 T4h,
remaining 5.18. One paid run program-wide. No test945. No promotion.

## 0. Decision summary

| Decision | Value |
|---|---|
| Residual targeted | Persistent **count overprediction** (pred/gt ≈1.24), with the split/merge trade-off as the coupling to protect |
| Single change vs M2b | Replace the **symmetric** foreground-mass count loss with a **one-sided overprediction hinge**; same term, same weight 2.0, same threshold/temperature |
| Parent checkpoint | **M2b e6** `checkpoint_epoch6.pt`, SHA-256 `27a7bb5ebf33c91a532c293769cb68d4d22addf0827f19e9f84b09004e6c770e` |
| Planned budget | 4 epochs, ~0.5 T4h; hard stop 1.5 T4h; H7 ceiling 2.0 T4h |
| 0-GPU screen before GPU? | **YES** — weight-space interpolation of existing M2b checkpoints, no T4h, before any launch |
| GPU launch condition | M2c launches **only if the 0-GPU screen fails** |

This is not a new gate, not a promotion, and not a claim change. `maxpmx`
remains an OOD diagnostic only and is not used here.

## 1. Hypothesis

M2b established that the internal-separation target is functionally active (e2
merge 0.0625, p99 recovers) but no checkpoint unites merge with count/split.
M4 found the labels and registration clean and located the stable residual in
the model: persistent **count overprediction** (pred/gt ≈1.24), concentrated in
lower-density patches, with a non-monotone count/split/merge trade-off
(`docs/research/M4_DATA_AUDIT.md` §Interpretation 3–4).

The existing `ForegroundMassLoss` is symmetric: it penalises
`|pred_mass − gt_mass| / gt_mass`, so it spends gradient on underpredicted
patches as well as on the observed overprediction. M2-CAL showed that simply
strengthening the symmetric term lowers count but costs F1 (e5 count 0.3382,
F1 0.3107). M2c tests one narrower hypothesis:

> **A one-sided overprediction penalty, at the same weight, removes the
> overprediction bias without suppressing true nuclei, and therefore lowers
> count/FPs without the F1 loss seen with a stronger symmetric loss.**

Why this should not break the other gates:

- **F1 / recall:** no penalty is applied when `pred_mass < gt_mass`, so the
  loss does not push underpredicted low-density patches further down; recall is
  protected relative to a stronger symmetric loss.
- **Split:** the separation weight stays 1.0 and the separation target is
  unchanged; M2c does not push the split/merge axis harder. e6 split is 0.0638
  (gate 0.0640, margin 0.0002), so this is deliberate.
- **Merge:** reducing diffuse/spurious foreground is expected to reduce
  foreground bridging between adjacent nuclei. This is the least certain part
  of the hypothesis and is explicitly guarded in §4/§7.
- **Density / p99:** the input path, generator, detector and inference path are
  unchanged; only the train-time count penalty form changes.

This is a mechanism test, not a claim that the gate will pass.

## 2. Single change vs M2b

The experimental variable is **one functional change to one existing loss**.
The parent and the continuation schedule are pre-registered setup, not tuned
variables; they are fixed for every M2c epoch and for any repeat.

| Item | M2b-SEP | M2c-COUNT | Changed? |
|---|---|---|---|
| Parent / warm start | M1 e1 seed (`a6e1fc07…`), fresh optimizer | **M2b e6** `checkpoint_epoch6.pt`, load G + D + aux_head + optimizers | setup (continuation) |
| Count loss form | symmetric `|pred_mass−gt_mass|/gt_mass` | **one-sided `max(0, pred_mass−gt_mass)/(gt_mass+eps)`** | **YES — the one change** |
| `count_aux_weight` | 2.0 | 2.0 | no |
| `nuclei_thresh` / `nuclei_temp` | 0.1 / 0.05 | 0.1 / 0.05 | no |
| Separation target / weight | internal watershed / 1.0 | internal watershed / 1.0 | no |
| Instance boundary weight | 0.5 | 0.5 | no |
| Aux head | 4-channel train-only | 4-channel train-only | no |
| 4ch prior input / prior10 / instance5 | unchanged | unchanged | no |
| Data, split, augmentation | unchanged | unchanged | no |
| Epochs / lr | 6 / 5e-6 cosine | **4 / 2e-6 cosine** | pre-registered continuation |
| Batch / grad accum | 1 / 8 (effective 8) | 1 / 8 (effective 8) | no |
| Seed | 42 | 42 | no |
| Detector / gate / eval protocol | gate v2 | gate v2, unchanged | no |

**Warm-start rationale.** e6 is the only M2b checkpoint that passes F1 (0.3334),
density (0.9242), split (0.0638) and p99 (45.97) and misses only the two M2c
targets: count +0.0277 and merge +0.0035. e2 passes merge but fails count by
+0.0428 and split by +0.0084; starting from e2 would put split at risk. e6 is
also at the end of the cosine schedule (lr→0), so a short low-lr continuation
is a small perturbation from the operating point that matters.

**Implementation requirement (launch precondition).** Warm-start must use
`--resume <e6> --resume-epoch 0`, which loads `G`, `D`, `aux_head` and
optimizers. `--init-from` loads only `G` and would reinitialize the separation
head; that would silently remove the M2b mechanism and make the arm
uninterpretable. The runner must assert that `aux_head` is loaded and that its
keys match the M2b 4-channel head before training.

**Code change.** Add a `mode` to `ForegroundMassLoss` (default `symmetric`, so
M2b/M2 reproduce bit-for-bit) with a new `one_sided` mode; select it with
`count_loss_mode: one_sided` in the config. No new head, no new loss term, no
weight change, no inference change.

## 3. Exact run configuration

| Field | Value |
|---|---|
| Config | `configs/hemit_dapi_m2c_count_512.yaml` (clone of M2b config; `count_loss_mode: one_sided`; `epochs: 4`; `lr: 0.000002`; `scheduler: cosine`; `scheduler_end_lr: 0.0`; `checkpoint_dir: resources/models/checkpoints/he2dapi_m2c_count_512`; `resume: null`) |
| Runner | `scripts/kaggle/train_m2c_count_512.py` (clone of M2b runner; explicit `--resume /kaggle/input/.../checkpoint_epoch6.pt --resume-epoch 0 --epochs 4`) |
| Metadata | `scripts/kaggle/he-dapi-m2c-count-512.metadata.json` |
| Kernel | `bikasash/he-dapi-m2c-count-512` (T4, no internet) |
| Checkpoint dir | `/kaggle/working/checkpoints/he2dapi_m2c_count_512` (local pull: `/home/bikash/kaggle_m2c_output/...`) |
| Data | `hemit_train_registered_512.h5`, `hemit_val_registered_512.h5`, `hemit_train_registered_he_nuclei_512.h5`, `hemit_val_registered_he_nuclei_512.h5` — unchanged |
| Batch / effective batch | 1 / 8 (grad accum 8) |
| Precision | fp32, `mixed_precision: false` |
| Seed | 42 (`seed_expand_init` irrelevant: exact 4ch load) |
| Augmentation | hflip 0.5, vflip 0.5, unchanged |
| Selection | `selection_top_k: 8`, `save_every: 1`; report all 4 checkpoints, not only pixel-best |
| Planned / hard / ceiling budget | ~0.5 / 1.5 / 2.0 T4h |

Primary evaluation command (identical to M2b, only the checkpoint and output
path change):

```bash
$HOME/.venvs/he-dapi-eval/bin/python -m src.models.eval_nuclear \
  --mode object --checkpoint <m2c_e{N}.pt> \
  --h5 data/processed/hemit_val_registered_1024.h5 \
  --num 630 --sample-stride 10 --patch-size 1024 --detector stardist \
  --he-nuclei-h5 data/processed/hemit_val_registered_he_nuclei_1024_eval63.h5 \
  --bootstrap 2000 --allow-unmanifested \
  --out docs/research/m2c/m2c_e{N}_fullprior_val1024.json
```

Do **not** use the 512 center prior as a substitute; it is secondary
comparability only. Do **not** read test945. Do **not** use maxpmx.

## 4. Gate v2 (unchanged) and stop rules

Primary: full-field 1024 prior on the 63 registered eval indices, StarDist
`2D_versatile_fluo`, bootstrap 2000, no test945. An epoch must pass **all**:

- micro F1 ≥ **0.3256**
- count error ≤ **0.30**
- density r ≥ **0.90**
- split ≤ **0.0640**, merge ≤ **0.0627**
- p99 ≤ **80**, blank/saturation regression **0**

Stop rules (all pre-registered, none negotiable after results):

1. Stop after 4 epochs or 1.5 T4h, whichever comes sooner; never exceed 2.0 T4h.
2. Stop immediately on NaN/Inf loss, blank generated DAPI (blank >0), p99 >80,
   or a val L1/SSIM collapse relative to the e6 parent.
3. Stop if count does not improve over e6 by e2 **and** is not improving at e3.
4. Stop if split or merge regresses beyond its gate at e2 and has not recovered
   by e3.
5. No threshold tuning, no detector change, no seed shopping, no epoch
   extension, no secondary-protocol swap, no post-hoc checkpoint cherry-pick.
6. Any checkpoint that passes all thresholds is reported; the earliest passing
   epoch is the candidate. No re-running with a different seed.

## 5. Decision rule

| Outcome | Rule |
|---|---|
| **PROMOTE_CANDIDATE** | At least one M2c checkpoint (e1–e4) passes **all** gate v2 thresholds on the primary protocol. The earliest passing epoch is the candidate; all 4 are reported. |
| **DO_NOT_PROMOTE** | No checkpoint passes all thresholds, or the run stops on a stop rule, or the warm-start/aux-head precondition fails. |

A `PROMOTE_CANDIDATE` **does not authorize**: promotion, a public or internal
performance claim, reading test945, changing gate v2, extending training,
seed shopping, adding micro-sam, or treating the result as external-cohort
generalization. It authorizes only a separate confirmation plan and the human
promotion gate (H5). A `DO_NOT_PROMOTE` does not authorize adding another
mechanism in the same arm; a no-op continuation control would be a separate
pre-registration requiring human approval.

## 6. Effectiveness screen — 0-GPU weight-space interpolation (run before GPU)

**Decision: YES, run the 0-GPU screen before spending any T4h.** It uses
existing M2b checkpoints, the frozen evaluator and the registered 63-patch
protocol; it directly tests whether the e2/e6 trade-off is a weight-space
interpolation artifact (a non-linear sweet spot could cancel e2/e6 errors
across different patches); and it can avoid the entire 1.5–2.0 T4h arm. M4
explicitly names this as the cheaper pre-screen. The screen is exploratory on
the same val63, so a pass is a **candidate for confirmation**, not a promotion.

### 6.1 Inputs and averaging rule

Checkpoints (verified: same 46 `G` keys, no shape mismatch):

| role | path | SHA-256 |
|---|---|---|
| e2 | `/home/bikash/kaggle_m2b_output/checkpoints/he2dapi_m2b_sep_512/checkpoint_epoch2.pt` | `c987602fa22722c9aa1008b3d1eaca7da2117a60b59cac0326d6cde80e7d67bd` |
| e6 | `.../checkpoint_epoch6.pt` | `27a7bb5ebf33c91a532c293769cb68d4d22addf0827f19e9f84b09004e6c770e` |

- Average only the `G` state dict; `D`, `aux_head` and optimizers are not used
  at inference and are not averaged.
- Elementwise mean, accumulated in float64, cast back to each tensor's original
  dtype. Integer buffers (e.g. `num_batches_tracked`) are copied from **e6**,
  not averaged; they do not affect `eval()` inference.
- Save a bare state dict (`torch.save(state, path)`); the evaluator's
  `_load_generator` accepts it with `--allow-unmanifested`.
- Blends (pre-registered):
  - **Primary, decision-bearing:** `alpha=0.5`, `G = 0.5·G_e2 + 0.5·G_e6`.
  - **Descriptive only:** `alpha=0.25` and `alpha=0.75` (weight on e6), and the
    uniform mean of e2..e6 (e1 excluded: p99 127 outlier).
- Script/runner: `scripts/research/make_m2c_screen.py` and
  `scripts/research/run_m2c_screen.sh` (CPU only; ml-engineer/eval-auditor).

### 6.2 Evaluation and controls

Use the exact primary command in §3, once per blend, with bootstrap 2000,
outputs under `docs/research/m2c/screen_<blend>_fullprior_val1024.json`.

Mandatory control before trusting any blend: re-evaluate the **raw e6
checkpoint** and require the resulting metrics to match the stored
`docs/research/m2b/m2b_e6_fullprior_val1024.json`
(SHA-256 `c47611c08cf73bfde762bce04a0457f6cbb0ab03ac2c319b6354fb03a744dfc0`)
exactly on counts/F1/split/merge. If the reproduction check fails, abort the
screen; do not launch M2c until the evaluator is reconciled.

### 6.3 Decision thresholds and GPU gate

| Screen outcome | Action |
|---|---|
| Primary blend passes **all** gate v2 thresholds | **SCREEN_PASS** — log `PROMOTE_CANDIDATE_SCREEN` (needs independent confirmation, human gate); **do not launch M2c** |
| Primary blend fails any threshold | **SCREEN_FAIL** — launch M2c per §2–§4 |
| A descriptive blend passes but the primary fails | Log as exploratory only; does not change the decision; may inform a future pre-registration |

Time cap: **90 min CPU wall** for the reproduction + all blends; abort if
exceeded. No GPU, no Kaggle, no network, no test945. If the screen passes, the
GPU arm is deferred, not permanently cancelled; confirmation is a human
decision.

## 7. Risks, confounds, and what would make the result uninterpretable

1. **Merge-rate denominator coupling.** `merge_rate = merge_pred / pred_count`.
   Reducing count shrinks the denominator and can raise merge_rate even if
   absolute merges fall. A count win can therefore look like a merge loss.
   Report `merge_pred` and `pred_count` alongside the ratio; a count improvement
   with a merge_rate regression is a **FAIL**, not a reinterpretation.
2. **Continued-training confound.** Warm-starting from e6 and continuing changes
   both the loss and the optimizer state. e6 is at cosine lr→0, so a short
   low-lr continuation should move little, but this is not a no-op control. If
   the result is ambiguous, a no-op continuation is a separate pre-registration.
3. **Lost separation head.** Using `--init-from` instead of `--resume` would
   reinitialize `aux_head`; the arm would then test "count loss without
   separation," not M2c. Assert the 4-channel aux head is loaded.
4. **Noise vs gate margin.** M4 measured mean normalized count noise 0.0283
   (≈9.4% of the 0.30 budget); e6's count gap is +0.0277, ≈1× that noise.
   A small M2c shift may be indistinguishable from perturbation noise. Report
   bootstrap CIs and per-source-group; a pass is a gate event, not evidence of
   a stable mechanism.
5. **Multiplicity / val selection.** Four epochs and several screen blends on
   the same 63 patches. Mitigation: pre-registered primary blend, earliest-
   passing-epoch rule, all checkpoints reported, no threshold/seed search.
6. **One-sided loss can increase underprediction.** Removing the underprediction
   penalty may lower recall/F1 in low-density patches. Stop if F1 <0.3256 or
   density <0.90 at e2.
7. **Correlated checkpoints.** e2 and e6 come from the same run; interpolation
   may not explore new error modes. A screen failure is evidence that the
   trade-off is not a simple weight-space artifact, not proof that no
   interpolation exists.
8. **Uninterpretable if any of:** warm-start does not load `aux_head`; the eval
   protocol changes (detector, crop, registration state, bootstrap seed); gate
   v2 changes; test945 is read; checkpoints come from a different run/config;
   more than one loss property changes (e.g. weight and form); the e6
   reproduction control fails; or the 1.5 T4h hard stop is exceeded.

## 8. Launch checklist (to be completed by ml-engineer; not yet executed)

1. Add `mode` to `ForegroundMassLoss` (default `symmetric`) + `one_sided`;
   unit test that `symmetric` reproduces current values and `one_sided` is 0
   when `pred_mass < gt_mass`.
2. Create `configs/hemit_dapi_m2c_count_512.yaml` and
   `scripts/kaggle/train_m2c_count_512.py`; record config SHA, runner SHA,
   code-bundle SHA, seed SHA, and the e6 parent SHA.
3. CPU smoke: 1 step, exact 4ch load, `aux_head` loaded from e6, finite
   `instance` and `count` losses; smoke checkpoint is evidence only.
4. Run the 0-GPU screen (§6) and record `SCREEN_PASS`/`SCREEN_FAIL`.
5. Only on `SCREEN_FAIL`: `bash scripts/crash_guard.sh --preflight` must return
   `SAFE`; push one T4 kernel, 4 epochs, no internet, hard stop 1.5 T4h.
6. Pull only after COMPLETE; evaluate all 4 checkpoints on the primary
   protocol; record verdict in `docs/research/M2C_RESULT.md`.

Explicitly: gate v2 is unchanged; this is not a promotion; test945 was not
read; no claim in `docs/CLAIMS.md` is changed by this memo.
