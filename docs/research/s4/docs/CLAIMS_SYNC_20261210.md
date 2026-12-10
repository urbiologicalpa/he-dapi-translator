# Claims reconciliation — S5-003 (2026-12-10)

Task: **S5-003 (claims-docs-officer)**
Date: 2026-12-10 UTC
Git SHA at reconciliation: `456665afd66e8f786a7010881a171bbe2343974e`
Scope: documentation reconciliation only. No model load, inference, GPU, network,
data/log edit, publish, deploy, or commit. No claim was strengthened.

This report maps each claim-register row and each named S4 evidence item to the
committed artifact and its SHA-256, then classifies the row as **SUPPORTED**,
**PARTIAL**, or **NOT_ASSESSED**. For claim-register rows the status is the
existing `docs/CLAIMS.md` status. For S4 evidence rows **SUPPORTED** means the
recorded fact is backed by a hashed artifact; it does **not** upgrade any C claim
or move the claim ladder.

## 1. Canonical inputs read

| Document | SHA-256 |
|---|---|
| `docs/CLAIMS.md` | `0c5eec202421606e2a18365191e1d4294b3222c58dc012f19cc1f30a6bfb0cb6` |
| `docs/MODEL_CARD.md` | `df87f0fb8fc9df2465212dd34036311e1412be5984848de963014ead5a2d340f` |
| `docs/MODEL_CARD_LEGACY_ADDENDUM.md` | `679e226654cde5bd28f7acf88cd88568f1e08245f37cc34aba9c4e70a96879f1` |
| `docs/MODEL_CARD_LEGACY_DRAFT.md` | `28d5d38fdb46f9cb888dbe74612a58545d6e858e62ec5879f954f2411cab6f4e` |
| `docs/PLAN.md` (including §5 registry) | `5104c4cb9e6f32d185fbac5f0b093aacb7f785634f60b3e6eb37f0c741c36e41` |
| `docs/TRACKER.md` | `fa92c67eda38966d8d5b3e2ce0c0c96abf233ce982b4a1e902f641c016cadd19` |
| `docs/STAGE_3_BLUEPRINT.md` | `abaee5543451173822b0fe77bbe108f9662b87510ed787c04f21268878c6e819` |
| `docs/progress.json` | `b954b3cfd0ecf8ad29b29068cd8b242c951bd6c1bbeb6e6c51785ad509547980` |
| `docs/program/TASKS.json` (working tree) | `19f1d537a372c2f3922aeb62feb3fd35709f9f01dd8c4503aa2e2dacf3b34af3` |

`docs/program/TASKS.json` and `docs/program/BOARD.md` were already modified in
the working tree before this task; their hashes are snapshots, not committed
bindings.

## 2. Claim register C0–C6 reconciliation

| ID | Current wording (max) | Supporting evidence (path; SHA-256) | Status | Assessment |
|---|---|---|---|---|
| C0 | Research-use H&E↔DAPI patch workflow with explicit synthetic / no-medical-use labeling | `docs/MODEL_CARD.md`; `df87f0fb8fc9df2465212dd34036311e1412be5984848de963014ead5a2d340f`<br>`docs/MODEL_CARD_LEGACY_ADDENDUM.md`; `679e226654cde5bd28f7acf88cd88568f1e08245f37cc34aba9c4e70a96879f1`<br>`docs/MODEL_CARD_LEGACY_DRAFT.md`; `28d5d38fdb46f9cb888dbe74612a58545d6e858e62ec5879f954f2411cab6f4e` | **PARTIAL** | Unchanged. Workflow/package paths exist and labeling is explicit. The release memo is still missing, so PARTIAL is correct. |
| C1 | One bidirectional workflow with independent direction gates and labeled failures | `docs/STAGE_3_BLUEPRINT.md`; `abaee5543451173822b0fe77bbe108f9662b87510ed787c04f21268878c6e819`<br>`docs/research/s4/reverse/r1b/r1b_20261207.json`; `71451147b9e66e90e7a4149987dac3121955a70e9994c14b33f583f808eefaf8`<br>`docs/research/s4/reverse/r3a/R3A_RESULT.md`; `fdd8dbc3485d7235801001de9b15c78fcf3325d591df070fb25a31c79acaab3f`<br>`docs/research/s4/product/onnx/P0_2_RESULT.md`; `e04969815ba067857802351001b617ab0240f826e627a75be397654e6a60cbf3` | **PARTIAL** | Unchanged. Direction gates and failure labels exist. Reverse remains `DO_NOT_PROMOTE`, R3A is `CACHE_INCOMPLETE`, and reverse ONNX parity is FAIL, so both directions have not passed gate v2. |
| C2 | Registration-aware evaluation/repair changes the conclusions of paired virtual-staining benchmarks | `docs/research/DATA_VS_TRAINING_BOTTLENECK.md`; `9a864d3fc4320acc718590328d5fade1ba1f346395dfa5a69421e4a493480a59`<br>`docs/research/CONTROL_MATRIX.md`; `5f29d4e82a06d9694ae6720b1bece3f1ad84b7bc61397577391e7a76486cfba3`<br>`docs/research/control_matrix/legacy_e200_registered_val1024_stardist.json`; `a5b815cd8e02adcd269141c40254c2a70aeab00b11fe0edcf520d900147fe93a`<br>`docs/research/control_matrix/gate_v2.txt`; `a51cb0232a11f9c9e7815b348071bcf7c98f52ff46d7700f07d3d13592fe7e7f` | **SUPPORTED** | Unchanged. S4 evidence does not touch this row. Patient-level groups and the methods write-up are still listed as missing but were not required for the existing status. |
| C3 | Segmentation-before-staining soft prior + instance-aware decoupling improves object fidelity over a matched control | `docs/research/M1_SOFTPRIOR_RESULT.md`; `a4657d524b7e49e9b62b896488bc5a95614bd9a367c82ceb158ebb79838367f7`<br>`docs/research/M2_CAL_RESULT.md`; `5685c628dd03ca92f2a1c96467a91504c6aef5c0868c36d1e5284c893ccd23a3`<br>`docs/research/M2B_RESULT.md`; `c9d5ddf496f22e4bd7e452882bbb2ea28606b22f6335151a0b1431f38e8a16f5`<br>`docs/research/M2C_RESULT.md`; `64084ba40c3c4acd2893ef9b718c2d4f6546f635f7cd32cf8a678ad44509f057`<br>`docs/MODEL_CARD_LEGACY_ADDENDUM.md`; `679e226654cde5bd28f7acf88cd88568f1e08245f37cc34aba9c4e70a96879f1` | **PARTIAL** | Unchanged. Quoted M2-CAL values match the artifact (F1 0.3587, count 0.3695, density 0.9161, split 0.0714, merge 0.0665). No arm passes every gate-v2 threshold. |
| C4 | Fail-closed, multi-agent-assisted MRMC review harness with false-consensus controls | `docs/review_protocol/protocol.json`; `d89755038035ee5f91a2e4a0865b2a2012bf1f98c938671e55b4eb7209b8bdec`<br>`scripts/review/run_multiagent_review.py`; `2c69ac471a549c52f5d836a36aaf5b586d5b459ac5f14d557efddd44cfc89d61`<br>`tests/test_review_harness.py`; `a811463f4e6e6962776fb1f5c4743f4981422977b74dcbd98971720f16522465`<br>`docs/research/s4/review/R4_REMEDIATION.md`; `ffe140b77acead9afdc916f42f5038edac9f4077c1e44e55729479e4e011aa03` | **PARTIAL** | Unchanged. R4 remediation is local harness evidence. Protocol remains DRAFT; sign-offs, pilot, and agent calibration are still missing. |
| C5 | CPU-oriented, abstention-capable, resource-bounded deployment for research use | `docs/ARCHITECTURE_REVIEW.md`; `73b16e9112a450ff9377c746bc2331624d2aef47b699822c8d9101929dc9a5a7`<br>`docs/research/s4/product/P0_4A_PROVENANCE.md`; `25b3242d66980ce7a5ca6aa548f329b312e70974b2d581c6d493c2ebb7886631`<br>`docs/research/s4/product/P0_4B_STRUCTURAL_QC.md`; `877b4c0f6fbafa4f9075a5d5fbaf57c9190a8812ca8a74eb74bfad38bc4109f4`<br>`docs/research/s4/product/P0_4C_OUTPUT_QC.md`; `c0b643b2b556361c0ccab908d8e3c6080b885eb519bba2c473dd9a467794195f`<br>`docs/research/s4/product/P0_3_WSI_WORKER.md`; `04ce3dae5b594c26f6724d77aea44747d54c2edc22c66c84276a38e17bee0cec` | **PARTIAL** | Unchanged. P0-4a/b/c and P0-3 add local provenance/abstention/QC evidence, but there is no latency/abstention benchmark or final model card, so PARTIAL is correct. |
| C6 | Agent-operated R&D program with role agents, ledger, WIP limits, and human gates | `docs/program/README.md`; `1b400483bc629596d601dab72f49da5df0c8abd7a6bf28e41bcc032a449951a4`<br>`scripts/program/pm.py`; `ad18ecf408e71d6945304a0d46002a2b12a90e675473e79445a2298ad56ae5f3`<br>`tests/test_program_ledger.py`; `a39926e3cfb7626c64c1daa4131efb2772041cc658d7171afc062d2899ad3aeb` | **PARTIAL** | Unchanged. Sprint 05 is in progress; a full sprint with verified role handoffs and human-gate decisions is still missing. |

## 3. S4 evidence reconciliation

| ID | Recorded statement | Supporting evidence (path; SHA-256) | Status | Assessment |
|---|---|---|---|---|
| S4-01 | R1-B tensor identity is `EQUAL` (46/46 common tensors; 0 container-only, 0 selected-only) | `docs/research/s4/reverse/r1b/identity_20261207.json`; `c11e73866c5eadc25d3a3b53a278120f8e522e4cf035f20e792107adc77efce7`<br>`docs/research/s4/reverse/r1b/r1b_20261207.json`; `71451147b9e66e90e7a4149987dac3121955a70e9994c14b33f583f808eefaf8` | **SUPPORTED** | Exact identity evidence exists; `identity=EQUAL`, key counts 46/46. |
| S4-02 | R1-B complete val630 measurement: FID 177.873841, LPIPS 0.458424, `n=630`, stop reason NONE | `docs/research/s4/reverse/r1b/r1b_20261207.json`; `71451147b9e66e90e7a4149987dac3121955a70e9994c14b33f583f808eefaf8`<br>`docs/research/s4/reverse/r1b/fid_20261207.json`; `0c31de6345c44a1a3a40bcf307842e658266db6c7080b6c5836522d205fa069d`<br>`docs/research/s4/reverse/r1b/lpips_20261207.json`; `c68f013fc3490f3450768ac3c47e7b13799144de702c71ccc6ae150e71b87e2b` | **SUPPORTED** | Measurement-only evidence is complete; no threshold or checkpoint selection is claimed. |
| S4-03 | Reverse model quality or promotion follows from R1-B/R3A | none | **NOT_ASSESSED** | R1-B is explicitly measurement-only; R3A is `CACHE_INCOMPLETE`/`DO_NOT_PROMOTE`. No quality or promotion claim is supported. |
| S4-04 | R3A fixed cached audit: raw cache 0/63, status `CACHE_INCOMPLETE`, verdict `DO_NOT_PROMOTE` | `docs/research/s4/reverse/r3a/R3A_RESULT.md`; `fdd8dbc3485d7235801001de9b15c78fcf3325d591df070fb25a31c79acaab3f`<br>`docs/research/s4/reverse/r3a/r3a_20261208.json`; `42a634386340a1c0bc0b4b46ac135a980047eefeb2304e0fef9219253432457b` | **SUPPORTED** | The stated verdict and cache coverage match the immutable JSON and result document. |
| S4-05 | R3A image/hallucination population readouts | `docs/research/s4/reverse/r3a/R3A_RESULT.md` (section 5, `NOT_ASSESSABLE_CACHE_INCOMPLETE`) | **NOT_ASSESSED** | The artifact explicitly records the readouts as unavailable; four worst cases are localization only. |
| S4-06 | Forward ONNX parity PASS (`allclose=true`, max 5.364e-07, mean 5.458e-08) | `docs/research/s4/product/onnx/P0_2_RESULT.md`; `e04969815ba067857802351001b617ab0240f826e627a75be397654e6a60cbf3`<br>`docs/research/s4/product/onnx/he2dapi/result.json`; `b54a49151179898035ebc72cb60133f7b4766c96c32aa086500ee7cf1d14987b` | **SUPPORTED** | Engineering parity evidence only. |
| S4-07 | Reverse ONNX parity FAIL (`allclose=false`, max 8.047e-06, mean 4.488e-07); no retry or tolerance change | `docs/research/s4/product/onnx/P0_2_RESULT.md`; `e04969815ba067857802351001b617ab0240f826e627a75be397654e6a60cbf3`<br>`docs/research/s4/product/onnx/dapi2he/result.json`; `b6926d7e800228fa3221841ef5d08d7f231f4b02d6a9b4c2ce125ddeadce0556`<br>`docs/research/s4/product/onnx/REVERSE_PARITY_DIAGNOSIS.md`; `f3dcb1cae1b897f56980559c4d13daf3ab482327163219319015215516c1cd73` | **SUPPORTED** | FAIL is the recorded fact; reverse remains audit-only and non-integrated. |
| S4-08 | P0-4a persistent watermark + embedded provenance across local API/package/UI downloads | `docs/research/s4/product/P0_4A_PROVENANCE.md`; `25b3242d66980ce7a5ca6aa548f329b312e70974b2d581c6d493c2ebb7886631` | **SUPPORTED** | Local engineering evidence; packages remain unpublished and no model-quality claim is made. |
| S4-09 | P0-4b structural QC / fail-closed abstention; statistical OOD unset | `docs/research/s4/product/P0_4B_STRUCTURAL_QC.md`; `877b4c0f6fbafa4f9075a5d5fbaf57c9190a8812ca8a74eb74bfad38bc4109f4` | **SUPPORTED** | Local engineering evidence; no statistical/OOD threshold was invented. |
| S4-10 | P0-4c deterministic output QC + non-pixel abstention; S3-049 DONE (focused 64, full 241/1/4) | `docs/research/s4/product/P0_4C_OUTPUT_QC.md`; `c0b643b2b556361c0ccab908d8e3c6080b885eb519bba2c473dd9a467794195f` | **SUPPORTED** | Local deterministic tests only; no statistical threshold or model-quality claim. |
| S4-11 | S3-050 R3B preparation delivered: PREP, fail-closed skeleton, self-check PASS; no execution | `docs/research/s4/reverse/r3b/PREP.md`; `351cb1d5a541d8fe7da8be7d0120c7fda048dfd5c6482163b48140d35aa23cb2`<br>`scripts/research/s4_r3b.py`; `f9a979516b0c9020373044087f06896d7547233075cc1ae91cc4db6e5227a46c`<br>`docs/research/s4/reverse/r3b/self_check_20261210.log`; `ee034f9a7824ea9e2b2f82d3848cb4e4a8f6601a4d9564fbd6dd035b6ab7b239` | **SUPPORTED** | Preparation only; the self-check confirms 0 model loads and no inference. |
| S4-12 | S3-050 R3B paired counterfactual result or verdict | none | **NOT_ASSESSED** | Execution is not authorized; D01–D20 (including D09) remain unfrozen and no inference window exists. |

## 4. Counts

| Set | SUPPORTED | PARTIAL | NOT_ASSESSED |
|---|---:|---:|---:|
| Claim register C0–C6 (7 rows) | 1 | 6 | 0 |
| S4 evidence rows S4-01…S4-12 (12 rows) | 9 | 0 | 3 |
| **Combined (19 rows)** | **10** | **6** | **3** |

The single SUPPORTED claim-register row is C2. The six PARTIAL rows are C0, C1,
C3, C4, C5, C6. No claim-register row is NOT_ASSESSED.

## 5. Mismatches, stale statements, and proposed wording

No row in `docs/CLAIMS.md` was found to be overclaimed against its cited
artifact. The following mismatches are documentation-currency or wording issues;
each is flagged for the owner/H5 and **none was applied**.

| ID | Finding | Severity | Proposed action (owner/H5) |
|---|---|---|---|
| F1 | `docs/MODEL_CARD.md` line 25 uses an ordinal-priority construction for the corrected reverse checkpoint. It is a priority claim and does not follow from C1, which remains PARTIAL. | Overclaim risk | Reword to an age-neutral description, e.g. “an early valid DAPI→H&E checkpoint, not release quality.” Do not edit without owner sign-off. |
| F2 | `docs/MODEL_CARD.md` line 20 says the release is one-way and “not a bidirectional product.” S3-034 records a local both-direction product path; public reverse remains unavailable and `DO_NOT_PROMOTE`. | Stale | Owner-verified wording: “Public release remains forward-only; a local bidirectional path exists, but reverse is unpublished and `DO_NOT_PROMOTE`.” |
| F3 | `docs/MODEL_CARD.md` lines 38 and 88 describe a `0.1.2` publish pending and `0.1.1` as epoch169. P0-4a records local `0.1.4` packages (unpublished); the published baseline is `0.1.1`. | Stale | Replace with an owner-verified release table (PyPI version, local package version, HF artifact SHA); do not infer the table here. |
| F4 | `docs/MODEL_CARD.md` has no dated S4 status for R1-B, R3A, reverse ONNX FAIL, or P0-4a/b/c. | Missing, not overclaim | Add a dated addendum that states: R1-B measurement-only; R3A `CACHE_INCOMPLETE`/`DO_NOT_PROMOTE`; reverse ONNX FAIL; P0-4 local QC only. |
| F5 | `docs/MODEL_CARD_LEGACY_ADDENDUM.md` cites `MODEL_CARD_LEGACY_DRAFT.md` SHA-256 `c22add…`, but the current draft is `28d5d38f…`. The draft itself records that it supersedes `c22add…` and changes no result/gate/claim. The addendum also cites older `CLAIMS.md` (`df771f1d…`) and `TASKS.json` (`93908a75…`). | Stale snapshot | Leave the dated addendum immutable. Record the supersession in a new dated note or in the next `CLAIMS.md` evidence block; do not rewrite history. |
| F6 | `docs/CLAIMS.md` dated-evidence block is dated 2026-11-30 and does not reference any S4 artifact. All five hashes in that block still match their files. | Stale coverage | Optional: add a new “Dated evidence for the 2026-12-10 sync” block with the S4 paths/hashes in §3. No status change. Flag for owner. |
| F7 | `docs/progress.json` top-level `status` string ends with `S3_039_R1B_RUNNING_PID_140760`, although its own `updated`/notes field records R1-B COMPLETE and R3A complete. S3-042/S3-045…S3-050 are absent from that string. | Stale/inconsistent machine status | Program manager to regenerate the status string from `TASKS.json`; this report does not edit data or machine state. |
| F8 | `docs/TRACKER.md` cites local commit `520f4c5` and “main is 3 commits ahead”; HEAD is now `456665a` (which closes S3-049 and preps S3-050). | Minor stale | Update after the owner resolves the push blocker; do not rewrite prior entries. |

### Proposed `CLAIMS.md` additions (not applied)

If the owner wants the register to cite current S4 evidence without changing any
status, append a dated block such as:

```text
### Dated evidence for the 2026-12-10 sync

- docs/research/s4/reverse/r1b/r1b_20261207.json — SHA-256 71451147…eefaf8
  (R1-B measurement only; identity EQUAL; no threshold or promotion).
- docs/research/s4/reverse/r3a/R3A_RESULT.md — SHA-256 fdd8dbc3…caab3f
  (CACHE_INCOMPLETE; DO_NOT_PROMOTE; image/human readouts not assessable).
- docs/research/s4/product/onnx/P0_2_RESULT.md — SHA-256 e0496981…60cbf3
  (forward parity PASS; reverse parity FAIL; audit-only).
- docs/research/s4/product/P0_4A_PROVENANCE.md — SHA-256 25b3242d…886631.
- docs/research/s4/product/P0_4B_STRUCTURAL_QC.md — SHA-256 877b4c0f…109f4.
- docs/research/s4/product/P0_4C_OUTPUT_QC.md — SHA-256 c0b643b2…94195f.
- docs/research/s4/reverse/r3b/PREP.md — SHA-256 351cb1d5…23cb2
  (preparation only; execution not authorized).
```

This block would be evidence-currency only. It must not change any C status.

## 6. C0–C6 and L0–L3 confirmation

- **C0–C6 are unchanged.** One row is SUPPORTED (C2); six rows are PARTIAL
  (C0, C1, C3, C4, C5, C6); none was upgraded or downgraded.
- **The L0–L3 ladder is unchanged.** `docs/STAGE_3_BLUEPRINT.md` §1.4 keeps
  L0 (research tool) → L1 (internal technical report/benchmark after M0–M2
  gate v2) → L2 (workshop/journal after human pilot) → L3 (full MRMC).
  S4 evidence does not move the project up a rung: reverse remains
  `DO_NOT_PROMOTE`, R3A is `CACHE_INCOMPLETE`, reverse ONNX parity is FAIL,
  P0-4 evidence is local, and H1/H4/H5 remain pending.
- No tightening was required. No wording was strengthened.

## 7. Change statement

- `docs/CLAIMS.md` was **not** changed; SHA-256 remains
  `0c5eec202421606e2a18365191e1d4294b3222c58dc012f19cc1f30a6bfb0cb6`.
- `docs/MODEL_CARD.md` and `docs/MODEL_CARD_LEGACY_ADDENDUM.md` were **not**
  changed.
- No result JSON, data file, log, config, protocol status, secret, or commit was
  touched. This report is the only file created by this task.

## 8. Artifact hash index

Additional hashes used in this report:

| Artifact | SHA-256 |
|---|---|
| `docs/research/M2B_RESULT.md` | `c9d5ddf496f22e4bd7e452882bbb2ea28606b22f6335151a0b1431f38e8a16f5` |
| `docs/research/M2C_RESULT.md` | `64084ba40c3c4acd2893ef9b718c2d4f6546f635f7cd32cf8a678ad44509f057` |
| `docs/research/s2_diag/ml/DC_WIRING_REPAIR.md` | `b2c509f384e1cff5bc29aec1a0a02c16db2fda092af89d4593d5be5948cfc5fd` |
| `docs/research/s2_diag/eval/da/ORACLE_DECODE_RESULT.md` | `c40cf24e289dd040537b641f0f6213dcd76b5fdf6e95d5037ab27b2186f789a7` |
| `docs/research/S3_DA_ADJUDICATION.md` | `116212413c2f4b8c427d31ebd543f576e118b2a6cfb24e670bfc39f7b50ddf54` |
| `docs/research/LEGACY_BASELINE_TECHNICAL_REPORT.md` | `fd0cc639d7a86028a6ef0efa3470c11b8809c2bd75cfb4db8aa42d031050ce6f` |
| `resources/models/manifest.json` | `3649bab71a45cfc77ff3e9a7bdd146eeeda69365c7f00620d097b6246be9727f` |
| `docs/research/s4/reverse/r1b/r1b_20261207_per_image.jsonl` | `115dc3267eb45107aaf783b18e0689fb031ea4ebdc01f09db87907c64625ba2e` |
| `docs/research/s4/reverse/r3a/r3a_20261208.SHA256SUMS` | `e0978fc087420cb6eeaeea489cb1d6fcad98d98aa683c060bbffdbb41d79151c` |
| `docs/research/s4/product/onnx/REVERSE_STATIC_GRAPH_AUDIT.md` | `a77f3314484033b23264fe94203b0b2657dd50242ace0d27c8f4f47a3c320461` |
| `docs/research/s4/product/onnx/REVERSE_STATIC_GRAPH_AUDIT.json` | `80dea2786d604e9856ef5c1c4af92c14191b3dc915270e8581f782cc65cf7b96` |
| `docs/research/s4/product/onnx/operator/OPERATOR_RESULT.md` | `20ec878fece1079e796ccd85747e34b040e9f465b888b7ec4f15a2478a89dd3e` |
| `docs/research/s4/product/onnx/operator/result.json` | `fdb70c88ddc9412db50d307e0411c34475af7301ab94892472770094ef1643d2` |
| `docs/research/s4/reverse/r3b/r3b_20261210.SHA256SUMS` | `d76bb2509d977d28b2c0985c84a8b4c351ff43bdbe1dac5d5cf7e72ed8460596` |
| `docs/research/s4/reverse/r3a/PREP.md` | `25b8baa7d46f3d27a308e89fb462e86c367277d83553e11e2de759a1ab2485a7` |

`docs/research/s4/reverse/r1b/r1b_20261207.SHA256SUMS` verifies all 649 entries
(per `docs/LIVE_STATE.md` and `TASKS.json`); it is not re-run here to avoid
touching data/log state.

Document SHA-256 (over all preceding lines; this line excluded): d27ec99c03cf409479b93d824685e57085acf7ddba0b896852acffd6d0471f25
