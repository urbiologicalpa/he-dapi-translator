# Legacy baseline technical report — S3-027

Date: 2026-11-30 UTC  
Status: **INTERNAL RESEARCH BASELINE — NON-PROMOTED — NON-CLINICAL — NOT A RELEASE**  
Scope: final facts-only package for the legacy e200 control/default branch after
D-A stopped for a pre-registered resource limit. This document records existing
artifacts; it does not create a result, change a gate, or authorize new work.

## 1. Package decision

- **Legacy e200 remains the control/default research artifact.** “Default” means
  the manifest-resolved comparison reference, not gate-v2 compliance, promotion,
  or release approval [MF, MC, DEC].
- **M1, M2-CAL, M2b-SEP, and M2c-COUNT remain `DO_NOT_PROMOTE`.** None has a
  recorded epoch passing every gate-v2 threshold [A1–A4].
- **H-B is a confirmed target/eval mismatch and H-C is a confirmed
  objective/wiring defect.** These findings do not show that correcting either
  defect would pass F1, count, split, and merge jointly [TA, CA, DEC].
- **D-C is retained only as a correctness repair:** the focused verification
  passed 16 tests. It is not model-efficacy evidence or retraining authorization
  [DC].
- **D-A is `INCONCLUSIVE — technical/resource stop`.** It produced no aggregate
  result and neither supports nor refutes H-A. It is not a scientific negative
  [DA, ADJ].
- The deterministic non-oracle decoder-screen branch is **not opened**, and no
  decoder or GPU arm is authorized by this package [DA, ADJ].
- `test945` remains sealed. H1, H4, and H5 remain pending; no claim status is
  upgraded [TASKS, CLAIMS].

## 2. Pinned control/default identity

| Field | Pinned value | Evidence |
|---|---|---|
| Model ID | `he2dapi-unet-legacy512-epoch200` | [MF, MC] |
| Direction / revision | H&E RGB → DAPI grayscale / `epoch200` | [MF, MC] |
| Architecture | U-Net, 3→1, `ngf=64`; PatchGAN discriminator | [MF, MC] |
| Training/input resolution | 512 px / 512 px | [MF, MC] |
| Input contract | RGB uint8, `/127.5 − 1` | [MF, MC] |
| DAPI channel contract | `mihc[...,2]` (DAPI blue channel) | [M0, MC] |
| Manifest default container | `resources/models/checkpoints/he2dapi/generator_last.pt` | [MF] |
| Manifest container SHA-256 | `849697d73e9315a558d5963d1fa256e79fdaeefd1eb541017a1f196596f8891a` | [MF, MC] |
| Registered-val object-metrics container | `resources/models/checkpoints/he2dapi/checkpoint_epoch200.pt` | [M0] |
| Object-metrics container SHA-256 | `6789d7d244cc6ac93dffd98a30ed2c17498aa7ee6081560dedac5173b44042aa` | [M0] |

The two checkpoint paths name distinct serialized containers. The object metrics
below are pinned specifically to `checkpoint_epoch200.pt`; the manifest default
SHA is not substituted for the evaluated checkpoint SHA [M0, MC].

## 3. Matched registered-validation protocol and metrics

The matched control measurement uses registered val1024, 63 patches selected
with `--num 630 --sample-stride 10 --patch-size 1024`, and StarDist
`2D_versatile_fluo` with one-to-one Hungarian matching at IoU ≥ 0.5 [M0]. The
input data are `data/processed/hemit_val_registered_1024.h5`, SHA-256
`2f339c4cf2d17d3bd349492acd6bbd719a353a293191f15e93cd341cf762443a` [M0].

Every value in this table is from the immutable control-matrix artifact [M0]:

| Quantity | Legacy e200 measured |
|---|---:|
| Micro F1 | 0.2605 |
| Location F1 (reported; not a gate-v2 item) | 0.3660 |
| Mean count error | 0.2951 |
| Count-density Pearson r | 0.7905 |
| Mean split rate | 0.0640 |
| Mean merge rate | 0.0627 |
| Mean predicted p99 | 40.78 |

Gate-v2 requires candidate micro F1 ≥ 0.3256, density r ≥ 0.90, count error
≤ 0.30, split ≤ 0.0640, merge ≤ 0.0627, mean p99 ≤ 80, and no blank regression
[GT]. Legacy therefore misses the recorded micro-F1 and density thresholds. Its
split and merge values define the comparison baselines; they are not independent
evidence that legacy satisfies the complete candidate gate [GT, MC]. The frozen
gate-v2 semantic identifier is
`15497d67aaf61d6e96f301cb27592eaf9af519fb897cbf087fb9052662ba2702` [DEC, GT].

These are **proxy validation measurements only**. They are not patient-level,
reader-reference, external-cohort, or release results [M0, MC, CLAIMS].

## 4. Candidate-arm disposition

| Arm | Recorded disposition | Artifact |
|---|---|---|
| M1 soft prior | **`DO_NOT_PROMOTE`**; no candidate passes every gate-v2 threshold | [A1] |
| M2-CAL count calibration | **`DO_NOT_PROMOTE`**; no epoch passes every gate-v2 threshold | [A2] |
| M2b-SEP internal separation | **`DO_NOT_PROMOTE`**; no epoch passes every gate-v2 threshold | [A3] |
| M2c-COUNT one-sided count | **`DO_NOT_PROMOTE`**; no epoch passes every gate-v2 threshold | [A4] |

Later code inspection established that the configured separation target was
dropped before the loss in the audited path [CA]. Consequently, historical arm
metrics are retained as immutable results, but they are not reinterpreted here
as evidence that the intended separation-target gradient was active. The D-C
repair does not retroactively change any arm result or verdict [CA, DC].

## 5. Confirmed target and wiring defects

### 5.1 H-B — target/eval mismatch

On the same 63 registered-val images, the audited current target construction
contains **88,842 centres**, versus **48,373 StarDist GT objects**, a target/GT
ratio of **1.836603** (rounded: **1.8366×**) [TA]. The mismatch is systematic in
the audit, but the audit does not establish that rebuilding targets would pass
F1, count, split, and merge jointly [TA, DEC].

### 5.2 H-C — objective/wiring defects

The pre-repair code audit confirms all of the following [CA]:

1. The dataset emits `separation`, but the training loop routed only `fg`,
   `centre`, and `boundary` into `aux_targets`; the configured separation term
   therefore received no separation target.
2. The count objective reduces soft foreground mass rather than measuring
   instance cardinality; an equal-mass synthetic split/merge perturbation left
   its loss unchanged.
3. The tested one-sided M2c missing-nucleus fixture produced zero loss and zero
   gradient, so that form was blind to the tested underprediction case.

The audit’s historical focused verification was
`PYTHONPATH=. .venv/bin/python -m pytest -q tests/test_s2_code_audit.py` =
**7 passed** [CA]. These synthetic findings establish implementation behavior,
not a gate crossing or a causal fraction of validation error [CA].

## 6. D-C correctness repair

D-C added only `"separation"` to the existing `aux_targets` key-routing tuple and
updated the focused synthetic wiring probes. No loss formula, weight, threshold,
checkpoint, or recipe default was changed [DC].

Exact verification command [DC]:

```bash
/usr/bin/time -v env PYTHONPATH=. .venv/bin/python -m pytest -q tests/test_s2_code_audit.py tests/test_instance_losses.py
```

Result: **16 passed, 1 pre-existing warning**; no full suite was run [DC]. The
repaired four-logit path receives the separation target and has finite positive
separation loss with finite nonzero fourth-logit gradient. The no-target control
remains three-logit with zero separation contribution and unchanged
instance/count controls [DC].

Changed-file identities recorded by D-C [DC]:

- `src/models/train_paired.py` SHA-256
  `3598b1ea68dca8b637a8377e528bca8e53aae3f3d3f917b7a7447b2fc0ed1f81`
- `tests/test_s2_code_audit.py` SHA-256
  `c138b45d984b4fa2a2f4addc806e80f0b8efe28cb9886ebf754a52ee6f6277c2`

This is correctness evidence only. It does not repair H-B, supply new validation
metrics, authorize retraining, or alter the `DO_NOT_PROMOTE` verdicts [DC, ADJ].

## 7. D-A oracle decode adjudication

The frozen D-A command was executed once under rule SHA-256
`88805b0e692092b25dc1d0ce2406b35a1b111450a61ad5c66d6f2abaf85ba2b6`, using
`scripts/research/s2_oracle_decode.py` SHA-256
`d39b71fd5bc70c9c4170c9d34bef4b234f81ec5a52abaf76aa8fe46d9d46bed3` [DA, ADJ].

| Execution fact | Recorded value | Evidence |
|---|---:|---|
| Registered rows completed before stop | 1/63 | [DA] |
| Peak RSS | 1285.9 MiB | [DA] |
| Frozen RSS hard stop | 1 GiB | [DA] |
| Elapsed wall time | 597.41 s | [DA] |
| Final aggregate result JSON | Not created | [DA] |

The executable stopped immediately after the row-0 atomic cache because peak RSS
exceeded the frozen limit [DA]. Aggregate control parity, 63-patch oracle
micro F1, default-FN pre-NMS recovery, bootstrap intervals, per-source readouts,
and the final support rule were not reached and are **N/A, not zero** [DA].

The incomplete row-0 traces are retained only for audit. **Row 0 is not a D-A
result; none of its values is used as a baseline metric, decision readout, or
aggregate estimate, and none is extrapolated** [DA, ADJ]. The outcome is a
technical/resource `INCONCLUSIVE`, not `SCREEN_FAIL`, not `SUPPORT`, and not
evidence for or against decoder-recoverable loss [DA, ADJ].

The support branch for a deterministic non-oracle decoder screen remains closed.
No altered-code retry, automatic resume, threshold/checkpoint change, decoder
branch, GPU arm, promotion, or release follows from this outcome [DA, ADJ].

## 8. Limitations and bounded use

1. **Proxy reference.** StarDist is an independent pretrained fluorescence
   nuclei detector, but it is not a validated pathology reference and the M0
   artifact is explicitly `PROXY_ONLY_NOT_ACCEPTED_AS_AR-09` [M0].
2. **Grouping.** M0 bootstrap groups are source prefixes, not verified patient
   IDs; patient-level intervals are not established [M0].
3. **Registration regime.** The registered-data audit records shifts greater
   than 2 px in 95.1% of patches and greater than 5 px in 71.9% [M4]. These are
   data-audit facts, not estimates of model-error causation.
4. **Scope.** External-cohort performance, reader-reference performance, and
   release utility are not established by the cited artifacts [MC, CLAIMS].
   Outputs remain synthetic research outputs and are not for patient care or
   pathology reporting [MC].
5. **Sealed evaluation.** No `test945` measurement is included or authorized;
   H4 remains pending [TASKS].
6. **Human review and release.** H1 protocol approval and H5
   promotion/public-claim/release approval remain pending [TASKS]. C0, C1, and
   C3 remain `PARTIAL`; S3-027 makes no claim-register change [CLAIMS].

## 9. Evidence registry

Hashes below identify the artifacts cited by the bracketed keys. Result JSON was
read only and was not modified.

| Key | Artifact | SHA-256 |
|---|---|---|
| MF | `resources/models/manifest.json` | `3649bab71a45cfc77ff3e9a7bdd146eeeda69365c7f00620d097b6246be9727f` |
| M0 | `docs/research/control_matrix/legacy_e200_registered_val1024_stardist.json` | `a5b815cd8e02adcd269141c40254c2a70aeab00b11fe0edcf520d900147fe93a` |
| GT | `docs/research/control_matrix/gate_v2.txt` | `a51cb0232a11f9c9e7815b348071bcf7c98f52ff46d7700f07d3d13592fe7e7f` |
| A1 | `docs/research/M1_SOFTPRIOR_RESULT.md` | `a4657d524b7e49e9b62b896488bc5a95614bd9a367c82ceb158ebb79838367f7` |
| A2 | `docs/research/M2_CAL_RESULT.md` | `5685c628dd03ca92f2a1c96467a91504c6aef5c0868c36d1e5284c893ccd23a3` |
| A3 | `docs/research/M2B_RESULT.md` | `c9d5ddf496f22e4bd7e452882bbb2ea28606b22f6335151a0b1431f38e8a16f5` |
| A4 | `docs/research/M2C_RESULT.md` | `64084ba40c3c4acd2893ef9b718c2d4f6546f635f7cd32cf8a678ad44509f057` |
| TA | `docs/research/s2_diag/data/TARGET_AUDIT.md` | `70db10c4452bb3c2f8faa5000c497a36901fc759a3c6caedb32718f785383cfc` |
| CA | `docs/research/s2_diag/ml/CODE_AUDIT.md` | `f031729770834a5410e7992ddc11e1bf1ed051b4b6768cd9578032b02b857e0d` |
| DC | `docs/research/s2_diag/ml/DC_WIRING_REPAIR.md` | `b2c509f384e1cff5bc29aec1a0a02c16db2fda092af89d4593d5be5948cfc5fd` |
| DA | `docs/research/s2_diag/eval/da/ORACLE_DECODE_RESULT.md` | `c40cf24e289dd040537b641f0f6213dcd76b5fdf6e95d5037ab27b2186f789a7` |
| ADJ | `docs/research/S3_DA_ADJUDICATION.md` | `116212413c2f4b8c427d31ebd543f576e118b2a6cfb24e670bfc39f7b50ddf54` |
| DEC | `docs/research/S2_DECISION.md` | `07575581c805171831c71436aeccef76b817501e4a9d2e5c0df4bd842c83140d` |
| M4 | `docs/research/M4_DATA_AUDIT.md` | `aa4c015f9b925cd7aa84477945f4bbd759a0dafed0b874599dcb4ef3df38bbad` |
| MC | `docs/MODEL_CARD_LEGACY_DRAFT.md` | `c22add41006cd2b2ae0c51493fb6d13df83285f0c233df7197db49bd90aa4b19` |
| TASKS | `docs/program/TASKS.json` | `93908a75dbe8bb59f854beca735ffc18d013454ef261604f47440bd22f1bbb42` |
| CLAIMS | `docs/CLAIMS.md` | `df771f1d5d968dc009b8d2bfd4a29e3f03de773c28d0861e057c4416ac11487d` |

## 10. Final bounded statement

**Legacy e200 remains the pinned control/default research baseline. M1, M2-CAL,
M2b-SEP, and M2c-COUNT remain `DO_NOT_PROMOTE`. D-C establishes code correctness
only. D-A is technically inconclusive and yields no aggregate result. No decoder
or GPU branch is opened; `test945` remains sealed; H1/H4/H5 remain pending; no
promotion, claim upgrade, or release is recorded.**
