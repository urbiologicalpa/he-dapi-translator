# Legacy control model-card addendum — S3-027

Date: 2026-11-30 UTC  
Addendum to: `docs/MODEL_CARD_LEGACY_DRAFT.md`, SHA-256
`c22add41006cd2b2ae0c51493fb6d13df83285f0c233df7197db49bd90aa4b19`  
Technical report: `docs/research/LEGACY_BASELINE_TECHNICAL_REPORT.md`, SHA-256
`fd0cc639d7a86028a6ef0efa3470c11b8809c2bd75cfb4db8aa42d031050ce6f` [RPT]  
Status: **INTERNAL — FACTS ONLY — NON-PROMOTED — NON-CLINICAL — NOT A RELEASE**

This dated addendum records the legacy-baseline branch outcome. It does not
replace the draft card or any immutable result, change a gate or claim, open a
decoder/GPU branch, or complete H5.

**Historical citation note (2026-12-10 UTC):** the `[MC]`, `[CLAIMS]`, and
`[TASKS]` SHA-256 pins in this dated 2026-11-30 addendum are historical snapshots
of the artifacts cited at authoring time; `docs/MODEL_CARD_LEGACY_DRAFT.md` has
since been superseded (see `docs/research/s4/docs/CLAIMS_SYNC_20261210.md`, F5).
No result, gate, or claim level is changed.

## 1. Control/default identity and status

The pinned baseline is **`he2dapi-unet-legacy512-epoch200`**, forward H&E RGB →
DAPI grayscale, U-Net 3→1 with `ngf=64`, at 512 px training/input resolution
[MF, MC]. “Control/default” denotes the manifest-resolved comparison reference;
it does not denote gate-v2 compliance, promotion, or release approval [MF, DEC].

- Manifest default:
  `resources/models/checkpoints/he2dapi/generator_last.pt`, SHA-256
  `849697d73e9315a558d5963d1fa256e79fdaeefd1eb541017a1f196596f8891a` [MF, MC].
- Exact registered-val object-metrics checkpoint:
  `resources/models/checkpoints/he2dapi/checkpoint_epoch200.pt`, SHA-256
  `6789d7d244cc6ac93dffd98a30ed2c17498aa7ee6081560dedac5173b44042aa` [M0].

The two serialized containers are named separately; neither file hash is
silently substituted for the other [M0, MC]. The baseline remains a synthetic
research output generator, not for patient care or pathology reporting [MC].

## 2. Matched registered-val measurements

The measurement uses registered val1024, 63 patches selected with
`--num 630 --sample-stride 10 --patch-size 1024`, StarDist
`2D_versatile_fluo`, and one-to-one Hungarian matching at IoU ≥ 0.5 [M0]. Data:
`data/processed/hemit_val_registered_1024.h5`, SHA-256
`2f339c4cf2d17d3bd349492acd6bbd719a353a293191f15e93cd341cf762443a` [M0].

All measurements below are from [M0]:

| Quantity | Legacy e200 |
|---|---:|
| Micro F1 | 0.2605 |
| Location F1 (not a gate-v2 item) | 0.3660 |
| Mean count error | 0.2951 |
| Count-density Pearson r | 0.7905 |
| Mean split rate | 0.0640 |
| Mean merge rate | 0.0627 |
| Mean predicted p99 | 40.78 |

The candidate gate uses micro F1 ≥ 0.3256, density r ≥ 0.90, count error ≤ 0.30,
split ≤ 0.0640, merge ≤ 0.0627, mean p99 ≤ 80, and no blank regression [GT].
Legacy misses micro F1 and density. Split and merge are legacy-relative comparison
baselines, not a complete candidate-gate pass [GT, MC].

StarDist remains a screening proxy, not a validated pathology reference; M0 is
labeled `PROXY_ONLY_NOT_ACCEPTED_AS_AR-09`. Its bootstrap source prefixes are not
verified patient IDs [M0]. These values are not patient-level, reader-reference,
external-cohort, `test945`, or release measurements [M0, MC, TASKS].

## 3. Model and investigation outcomes

| Item | Addendum outcome | Evidence |
|---|---|---|
| M1 soft prior | **`DO_NOT_PROMOTE`**; no candidate passes every gate-v2 threshold | [A1] |
| M2-CAL | **`DO_NOT_PROMOTE`**; no epoch passes every gate-v2 threshold | [A2] |
| M2b-SEP | **`DO_NOT_PROMOTE`**; no epoch passes every gate-v2 threshold | [A3] |
| M2c-COUNT | **`DO_NOT_PROMOTE`**; no epoch passes every gate-v2 threshold | [A4] |
| H-B target/eval mismatch | Confirmed; no joint gate crossing is established | [TA, DEC] |
| H-C objective/wiring defect | Confirmed; no gate crossing is established | [CA, DEC] |
| D-C wiring repair | Correctness only; 16 focused tests passed | [DC] |
| D-A oracle decode | **Technical/resource `INCONCLUSIVE`**; no aggregate result | [DA, ADJ] |

### Confirmed defects

On the same 63 registered-val images, current targets contain **88,842 centres**
versus **48,373 StarDist GT objects**, ratio **1.836603** (**1.8366×** rounded)
[TA]. This supports H-B as a target/eval mismatch, not proof that target rebuilding
would pass F1, count, split, and merge jointly [TA, DEC].

Before D-C, the constructed `separation` target was dropped before the loss. The
count objective measured soft foreground mass and was invariant to the tested
equal-mass split/merge perturbation; the one-sided M2c fixture gave zero loss and
zero gradient for the tested missing nucleus [CA]. The audit’s historical command
`PYTHONPATH=. .venv/bin/python -m pytest -q tests/test_s2_code_audit.py` recorded
**7 passed** [CA].

### D-C correctness repair

D-C routed `separation` into `aux_targets` without changing a loss formula,
weight, threshold, checkpoint, or recipe default [DC]. Exact verification [DC]:

```bash
/usr/bin/time -v env PYTHONPATH=. .venv/bin/python -m pytest -q tests/test_s2_code_audit.py tests/test_instance_losses.py
```

Result: **16 passed, 1 pre-existing warning**; no full suite was run [DC]. This
establishes separation-wiring correctness only. It supplies no model-efficacy
result, new checkpoint, retraining authorization, or change to any arm verdict
[DC, ADJ].

### D-A technical stop

The frozen D-A command ran once under rule SHA-256
`88805b0e692092b25dc1d0ce2406b35a1b111450a61ad5c66d6f2abaf85ba2b6` [DA, ADJ].
It stopped after **1/63** rows at peak RSS **1285.9 MiB**, above the frozen
**1 GiB** hard stop, after **597.41 s** [DA]. No final result JSON or aggregate
was created; aggregate control parity and both decision readouts were not reached
[DA, ADJ].

This is a technical/resource `INCONCLUSIVE`, not a scientific negative, not
`SCREEN_FAIL`, and not `SUPPORT` [DA, ADJ]. Row 0 is audit-only, is not a result,
and supplies no value for this addendum; no row-0 quantity is extrapolated [DA].
The non-oracle decoder-screen branch remains closed, and no decoder/GPU arm is
authorized [DA, ADJ].

## 4. Sealed data, human gates, and claim boundary

- **`test945` remains sealed.** This addendum contains no `test945` measurement;
  H4 authorization for the single sealed read remains pending [TASKS].
- **H1 remains pending:** review-protocol approval by the human owner and human
  pathology lead [TASKS].
- **H4 remains pending:** authorization of the single sealed `test945` read
  [TASKS].
- **H5 remains pending:** model promotion, public claim, and release approval
  [TASKS].
- C0, C1, and C3 remain `PARTIAL`; this addendum makes no claim-register change
  [CLAIMS]. No promotion or release is implied by the words “baseline,”
  “control,” or “default.”

## 5. Evidence registry

| Key | Artifact | SHA-256 |
|---|---|---|
| RPT | `docs/research/LEGACY_BASELINE_TECHNICAL_REPORT.md` | `fd0cc639d7a86028a6ef0efa3470c11b8809c2bd75cfb4db8aa42d031050ce6f` |
| MF | `resources/models/manifest.json` | `3649bab71a45cfc77ff3e9a7bdd146eeeda69365c7f00620d097b6246be9727f` |
| MC | `docs/MODEL_CARD_LEGACY_DRAFT.md` | `c22add41006cd2b2ae0c51493fb6d13df83285f0c233df7197db49bd90aa4b19` |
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
| TASKS | `docs/program/TASKS.json` | `93908a75dbe8bb59f854beca735ffc18d013454ef261604f47440bd22f1bbb42` |
| CLAIMS | `docs/CLAIMS.md` | `df771f1d5d968dc009b8d2bfd4a29e3f03de773c28d0861e057c4416ac11487d` |

**Bounded addendum statement:** legacy e200 remains control/default;
M1/M2/M2b/M2c remain `DO_NOT_PROMOTE`; D-C is correctness-only; D-A is
technically inconclusive with no aggregate; `test945` is sealed; H1/H4/H5 are
pending; no decoder/GPU branch, promotion, claim upgrade, or release is opened.
