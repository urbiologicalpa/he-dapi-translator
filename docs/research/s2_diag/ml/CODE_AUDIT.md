# S3-016 code and training-signal audit

Date: 2026-11-30  
Scope: paired H&E→DAPI M1/M2-family objectives, object decoder, EMA, and resume.
No real checkpoint, test945, GPU, Kaggle, or network was used.

## Verdict

**H-C is SUPPORTED as an objective/wiring defect, but is not proven to be the
sole cause of the observed gate failures.** The separation target is constructed
and then dropped before `InstanceNucleiLoss`; therefore the configured M2b/M2c
separation mechanism contributes no separation-target gradient. Independently,
the count objective measures soft foreground mass, not instance cardinality,
and is invariant to an equal-mass split/merge perturbation. The one-sided M2c
form gives zero loss and zero gradient for the tested missing-nucleus case.
These findings are established by source inspection and the seven focused tests
below. They do not establish a gate crossing.

**H-A remains UNRESOLVED.** Object evaluation decodes quantized generator DAPI,
not the train-only centre/separation maps. These synthetic objective probes
cannot show whether raw generator maps contain nuclei that StarDist discards;
the planned fixed-patch oracle decode is still required.

**No new objective has a directional gate prediction from this audit.** Repairing
the dropped target has a narrow mechanistic prediction (the existing interface
loss becomes active), not a validated count/split/merge gate prediction. No new
loss is proposed or pre-registered here.

## Audit basis and immutable identities

Citations below use these abbreviations; every cited source claim is tied to the
corresponding SHA-256.

| ID | File | SHA-256 |
|---|---|---|
| TP | `src/models/train_paired.py` | `8e7b81fcf5aea4e94a00782b94dc8f2f4134ef6bd113c453c64d7f77778dbe74` |
| LO | `src/models/losses.py` | `ece6bd83ce074a240e251b484af3882b8319158cf7a43c0fe0984eeb2b11a832` |
| DS | `src/models/datasets.py` | `ef45fd72d4fc9eeac058fb5cfd1ca5aa3926d49d3620fca7191596877f4f052d` |
| EN | `src/models/eval_nuclear.py` | `4314a12f3f1e0d9b598e64691876b6f74200295578ea8538e8f46ddce95e3592` |
| EO | `src/models/eval_offline.py` | `860133f90a08aea91a8b2b3177fb24c8238bfcd0ef99161a3631cc7f4117b3d2` |
| IN | `src/models/infer.py` | `937b673602c3b061caa27ad473536194bf68b31be0eb62c305b611e802b9acb0` |
| CAL | `configs/hemit_dapi_m2cal_512.yaml` | `edec75da7e86f408f4fdf5eaf80271f2ef4e9dc4fc051eb589f6bcd0059734c7` |
| SEP | `configs/hemit_dapi_m2b_sep_512.yaml` | `b4e79ae2ddf7cc6c5eb5e220c960473a6454175e362b66adea863cf7129dc6e8` |
| COUNT | `configs/hemit_dapi_m2c_count_512.yaml` | `19ad137b3f486d9ecd4c890dce249639a9f27d0c6a69a0b02fcfe1c832998a0b` |
| T | `tests/test_s2_code_audit.py` | `8344c19c60541a2c0b823b2fb916f19099959613769be3930ffe518483c39ab1` |

## 1. Count and auxiliary-loss wiring

### 1.1 Confirmed: separation targets never reach the loss

1. With `aux_separation`, the dataset creates and emits a `separation` tensor
   (`DS:479-490,515-516`). The target is an internal watershed interface, not an
   outer contour (`DS:49-53,112-129`).
2. The training loop copies only `fg`, `centre`, and `boundary` into
   `aux_targets` (`TP:221-225`). It nevertheless extracts the fourth head logit
   and passes it to the loss (`TP:287-294`).
3. `InstanceNucleiLoss` adds the separation term only when both the logit and
   `aux["separation"]` exist (`LO:239-245`). The missing dictionary key therefore
   disables the term without an error.
4. M2b explicitly enables `aux_separation` and instance loss (`SEP:32-36,58`),
   and M2c carries the same settings (`COUNT:33-37,59`). The default separation
   weight is 1.0 (`LO:198-206`; `TP:680-685`). Thus the intended M2b/M2c
   interface term is inactive in this code path; foreground, centre, boundary,
   count, and prior terms are not all claimed inactive.

The focused wiring probe receives a four-logit head output but records exactly
`{fg, centre, boundary}` in the loss dictionary, confirming the static path
(`T:129-136`; final focused result: 7 passed).

### 1.2 Count loss is coupled unintentionally to the instance head

`aux_targets` is populated only inside `if aux_head is not None` (`TP:221-225`),
while count is computed only if `"fg" in aux_targets` (`TP:298-300`). A recipe
with positive `count_aux_weight` but no instance head silently reports zero count
loss, even though the count loss itself is constructed from config
(`TP:686-690,700-710`). The no-head probe confirms zero calls and zero logged
count loss (`T:139-143`).

**Scope limit:** CAL, SEP, and COUNT all set positive instance weight
(`CAL:56`; `SEP:58`; `COUNT:59`), and the with-head probe confirms count executes
(`T:129-134`). This no-head defect is therefore real but is **not** an
explanation for those three configured arms.

### 1.3 The existing terms have different semantics

- `NucleiDiceLoss` compares soft-threshold generated DAPI with a hard binary
  real-DAPI mask (`LO:116-140`); it is pixel overlap, not instance matching.
- `InstanceNucleiLoss` uses foreground/boundary BCE+Dice, sparse centre focal
  BCE, and optional separation BCE+Dice (`LO:190-246`). Centre and separation
  can encode instance topology when their targets are present.
- `ForegroundMassLoss` reduces prediction and target to their per-patch means
  before applying symmetric absolute error or an overprediction-only hinge
  (`LO:249-276`). No connected components, peaks, or detector operating point
  enter this calculation.
- The generator receives gradients through both the auxiliary head and direct
  mass/pixel terms in the combined generator loss (`TP:287-307`). The auxiliary
  head is train-only (`LO:164-187`).

## 2. Synthetic perturbation results

The fixtures use only 32×32 synthetic tensors. Split and merged predictions have
exactly the same foreground area and intensity but two versus one connected
components; extra and missing variants add or remove one object (`T:146-161`).
No trained model or checkpoint is involved.

| Probe | Observed response | Interpretation | Evidence |
|---|---|---|---|
| Symmetric count: equal-mass split→merge | Loss unchanged to `1e-12` | No topological sensitivity | `T:164-170` |
| Symmetric count: add/remove object | Loss increases for both fixture changes | Responds to mass/count change indirectly, not cardinality specifically | `T:164-172` |
| One-sided count: add object | Loss increases | Overprediction direction is penalized | `T:164-174` |
| One-sided count: remove object | Loss exactly zero; gradient exactly zero | No restoring signal for this underprediction | `T:164-184` |
| Centre objective: two peaks→one peak | Two-peak loss is lower | Existing centre term favors the split representation | `T:187-209` |
| Separation objective: interface present→absent | Interface-present loss is lower; merged-interface gradient is negative | Existing separation term has the intended local direction **when supplied its target** | `T:187-226` |
| Pixel Dice/L1: split prediction against binary merged target | Exact merged prediction has lower loss than split | Pixel agreement alone does not encode instance separation | `T:229-234` |

These are local mathematical characterizations, not estimates on validation
images. In particular, equal-mass invariance does not mean count loss causes
merges; it means count loss cannot discriminate those two states. Likewise, the
centre/separation results do not repair the dropped dictionary key identified
above.

## 3. Decoder and operating-point path (H-A)

1. Paired generation ends at a single tanh head mapped to `[0,1]`
   (`TP:107-134`). The auxiliary centre/boundary/separation head is separate and
   train-only (`LO:164-187`; `TP:287-294`).
2. Forward object evaluation optionally appends the precomputed H&E nuclei prior,
   runs only the generator, clips and casts its output to `uint8`
   (`EN:350-380,441-456`). It then applies the same selected segmenter to real
   and predicted DAPI (`EN:457-459`).
3. StarDist decoding uses `normalize(...,1,99.8)` followed by
   `predict_instances`; probability/NMS thresholds are model defaults unless
   explicitly supplied (`EN:158-179`). Near-flat predictions are converted to an
   empty label map without invoking StarDist (`EN:200-215`). Consequently the
   gate operating point is downstream of generator quantization and StarDist;
   raw auxiliary maps cannot be oracle-decoded by the current object evaluator.
4. Object evaluation can supply the precomputed prior (`EN:441-456`), matching
   the four-channel M1/M2-style model input. Generic torch inference instead
   constructs a three-channel H&E→DAPI generator and has no prior-input branch
   (`IN:152-161`). This is an inference-parity limitation, not evidence that the
   audited object evaluator omitted the prior.
5. The prior dependency is precomputed H&E StarDetect/StarDist data in these
   configurations (`SEP:37-39`; `COUNT:38-40`). Runtime detector cost for a new
   on-demand inference implementation is **UNKNOWN**: no detector was run and no
   implementation was added.

**H-A conclusion:** decoder loss remains plausible and untested here. A decisive
H-A test must compare fixed raw generator predictions with oracle/decode
variants; this audit provides no such result.

## 4. EMA

No EMA update, shadow generator, or EMA checkpoint state exists in the audited
paired path. Checkpoints save `G.state_dict()` directly (`TP:869-876`), best and
final exports also use the live generator directly (`TP:911-918,951-954`), and
inference/evaluation load `G`/`generator` directly (`IN:128-139`; `EO:104-138`).
Therefore an EMA/live-weight mismatch cannot explain the M1/M2-family decoder
results. This is an implementation-absence finding, not a claim that EMA would
be harmful.

## 5. Resume correctness

### What is preserved

Epoch, generator/discriminator weights, their Adam states, auxiliary head and
its optimizer, seed, config, config identity, and code revision are saved
(`TP:869-899`). Resume loads available G/D/head/optimizer states and normally
continues at `epoch+1` (`TP:786-817`). LR for G/D is recomputed deterministically
from epoch (`TP:77-104,840-845`), so no separate LR-scheduler state is needed for
those two optimizers.

### Defects and limits

- **Fail-open partial resume:** all loads share one broad `try`; any exception
  prints “starting from 0” (`TP:798-819`). Earlier successful assignments are
  not rolled back. A late head/optimizer incompatibility can therefore leave
  loaded weights or optimizer state combined with epoch 0 rather than failing
  closed.
- **Compatibility is not checked:** direction is checked when present, but the
  saved config SHA/code revision is not compared before loading
  (`TP:793-809,894-896`). `checkpoint_last.pt` is auto-resumed even without an
  explicit `--resume` (`TP:768-786`), increasing the cost of a stale or
  wrong-recipe checkpoint directory.
- **Auxiliary LR schedule is omitted:** resume resets only G/D optimizer LRs
  (`TP:810-813`), and each epoch schedules only G/D parameter groups
  (`TP:840-845`). `optimH` remains at its base/loaded LR rather than following
  the declared per-epoch cosine/linear schedule. This affects the aux pathway
  independently of the dropped separation target.
- **Not an exact stochastic resume:** checkpoints contain no Python/NumPy/Torch
  RNG states or DataLoader/sampler position (`TP:869-899`), while shuffling and
  augmentation remain active (`TP:585-610`). Epoch continuation is supported;
  bitwise equivalence to an uninterrupted run is not established.
- **Warm starts are explicit:** channel expansion is restricted to documented
  1→N replication or 3→4 zero/RGB-mean initialization, emits
  `warm_start_not_exact_control`, and can be rejected with `require_exact_seed`
  (`TP:713-765`). Unsupported mismatches fail instead of silently dropping or
  expanding arbitrary weights.

Resume defects are reproducibility/training-integrity risks; this audit does not
attribute a specific historical gate result to them without run-level evidence.

## 6. Verification and handoff

Exact required focused command:

```bash
PYTHONPATH=. .venv/bin/python -m pytest -q tests/test_s2_code_audit.py
```

Final result: **7 passed in 8.61s**. Immediately before that run, `free -m`
reported **MemAvailable 1209 MB**, above the 800 MB UNKNOWN threshold. A repeated
focused run under `/usr/bin/time -v` also passed all 7 tests and reported maximum
RSS **407436 KB** (about 398 MiB), below 1 GB. No full suite was run.

Test identity: `tests/test_s2_code_audit.py`, SHA-256
`8344c19c60541a2c0b823b2fb916f19099959613769be3930ffe518483c39ab1`.
The report SHA-256 is supplied with the task handoff rather than embedded in the
report itself.

Decision boundary: fix-forward work, an oracle decoder experiment, or any new
arm requires separate approval/pre-registration. This audit supplies no GPU
launch, checkpoint promotion, performance claim, or directional gate crossing.
