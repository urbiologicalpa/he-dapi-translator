# Evidence gaps — S6-005 (2026-12-10)

Task: **S6-005 (data-engineer)**
Date: 2026-12-10 UTC
Repo HEAD: `5fa292fae0a8f64edcac970d50143d1c5fd53b03` (`5fa292f`)
Scope: read-only audit. No inference, model load, GPU, Kaggle, network, `test945`,
data/log/checkpoint edit, claim wording change, promotion, or commit/push.
This document adds no claim status and upgrades nothing.

Inputs read:

| Input | SHA-256 |
|---|---|
| `docs/research/s4/docs/CLAIMS_SYNC_20261210.md` (full file) | `69d8f6918b8f71610e6d3399b4ccec3a956f0255da6779a6f4fb005d99b1d2c5` |
| `docs/CLAIMS.md` | `0c5eec202421606e2a18365191e1d4294b3222c58dc012f19cc1f30a6bfb0cb6` |
| `docs/PLAN.md` §5 | `b28e8c551f7b6e7074abced3d24bb0f1e3910a29223c9731147a661dd31ffa4b` |
| `docs/research/control_matrix/gate_v2.txt` | `a51cb0232a11f9c9e7815b348071bcf7c98f52ff46d7700f07d3d13592fe7e7f` |
| `docs/research/CONTROL_MATRIX.md` | `5f29d4e82a06d9694ae6720b1bece3f1ad84b7bc61397577391e7a76486cfba3` |

The sync report recorded C1 as **PARTIAL**; this audit confirms the underlying
evidence and identifies exactly what would move C1, and the other five PARTIAL
claims, toward SUPPORTED. No row is upgraded, downgraded, or reworded.

## 1. C1 — exact artifact required

C1 requires **both directions to pass gate v2** plus a **release memo**
(`docs/CLAIMS.md` line 15). "Pass gate v2" is the pre-registered rule in
`docs/research/control_matrix/gate_v2.txt`
(`a51cb0232a11f9c9e7815b348071bcf7c98f52ff46d7700f07d3d13592fe7e7f`):
`micro_F1 >= 1.25 x legacy_registered_F1`, `density_r >= 0.90`,
`count_error <= 0.30`, `split <= legacy split`, `merge <= legacy merge`,
`mean_p99 <= 80`, no blank regression, on registered val1024 / 63 patches /
StarDist `2D_versatile_fluo`.

| Direction | Existing gate-v2 evidence | Result | Pass artifact exists? |
|---|---|---|---|
| Forward H&E→DAPI | `docs/research/CONTROL_MATRIX.md` (`5f29d4e8…cfba3`): legacy e200 0.2605, F1 e12 0.3011, Stage 2.5b e17 0.1863 vs target 0.3256; density/count/split/merge also fail | **FAIL** for every arm | **No** |
| Forward (closest arm) | `docs/research/M1_SOFTPRIOR_RESULT.md` (`a4657d52…367f7`): corrected full-field e1 F1 0.3587, density 0.9161 pass; count 0.3695, split 0.0714, merge 0.0665 fail | **FAIL** (not all thresholds) | **No** |
| Reverse DAPI→H&E | `docs/research/s4/reverse/r1b/r1b_20261207.json` (`71451147…eefaf8`): measurement only, no quality verdict; `docs/research/s4/reverse/r3a/R3A_RESULT.md` (`fdd8dbc3…caab3f`) / `r3a_20261208.json` (`42a63438…2457b`): `CACHE_INCOMPLETE` / `DO_NOT_PROMOTE` | **NO PASS / DO_NOT_PROMOTE** | **No** |
| Reverse ONNX (product) | `docs/research/s4/product/onnx/P0_2_RESULT.md` (`e0496981…60cbf3`), `dapi2he/result.json` (`b6926d7e…e0556`): parity `allclose=false` | **FAIL** (engineering, not gate v2) | **No** |

The reverse selected checkpoint exists and is hashed
(`resources/models/checkpoints/dapi2he/generator_epoch20.pt`,
`8d275c83bef894f431ade2c149dc43473c6dd9d2548c2eb4b1268a7f7dff802c`), but it has
no gate-v2 pass result.

The planned reverse diagnostic, S4-12 / R3B, is **not produced**:
`docs/research/s4/reverse/r3b/PREP.md` (`351cb1d5…23cb2`) is preparation only,
execution is not authorized, D01–D20 (including D09) are not frozen, and the
proposed gate `docs/research/s4/research/REVERSE_QUALITY_QC_GATE_PROPOSAL.md`
(`e34105e1…6e835a`) is not owner-frozen. It would be a paired failure diagnostic,
not a gate-v2 pass.

**Artifact that would move C1:** two gate-v2 PASS artifacts (one per direction,
each tied to a promoted/qualified checkpoint and its hashed evaluation JSON) **plus**
an owner-signed release memo. None exists. Producing it requires new forward
training/evaluation, a reverse gate-v2 evaluation under an authorized inference
window, and H5 sign-off. It is **not** agent-closable at 0 GPU.

## 2. Gap table — all PARTIAL claims

| Claim | Gap to SUPPORTED | Existing in repo (path; SHA-256) | Producible? | Required action | Gate / authorization | 0-GPU agent? |
|---|---|---|---|---|---|---|
| **C0** | Owner-signed release memo | `docs/MODEL_CARD.md` `df87f0fb…2d340f`; `docs/MODEL_CARD_LEGACY_ADDENDUM.md` `28204206…42a2bf`; `docs/MODEL_CARD_LEGACY_DRAFT.md` `28d5d38f…6f4e` — no memo | **Producible** (write), but must be signed | Draft release memo; owner signs | **H5** (promotion/release) | Draft only; no |
| **C1** | Forward + reverse gate-v2 PASS artifacts and release memo | Failure/measurement evidence listed in §1; no pass artifact | **Must be produced** | New forward training/eval; authorized reverse eval; release memo | H5 + owner inference/spend authorization (D01–D20 freeze; D09 for R3B) | **No** |
| **C3** | One arm passing every gate-v2 threshold with matched-control support | `M1_SOFTPRIOR_RESULT.md` `a4657d52…367f7`; `M2_CAL_RESULT.md` `5685c628…d23a3`; `M2B_RESULT.md` `c9d5ddf4…a16f5`; `M2C_RESULT.md` `64084ba4…09f057`; all `DO_NOT_PROMOTE`/gate fail | **Must be produced** (no arm exists) | Train/evaluate a new arm against gate v2 with a matched control | Owner GPU spend + pre-registration; gate v2 unchanged | **No** |
| **C4** | Approved/frozen protocol, human sign-offs, pilot, agent calibration | `docs/review_protocol/protocol.json` `d8975503…b8bdec` (DRAFT; signoffs empty; pre-registration NOT_SUBMITTED); `scripts/review/run_multiagent_review.py` `2c69ac47…89d61`; `tests/test_review_harness.py` `a811463f…22465`; `docs/research/s4/review/R4_REMEDIATION.md` `ffe140b7…1aa03` | **Producible in part**; sign-offs/pilot need humans | Freeze protocol, obtain named pathologist/owner signatures, run pilot, calibrate agents | **H1** (protocol approval) + human sign-offs; ethics/DUA before enrollment | No |
| **C5** | CPU/ONNX latency + abstention benchmark; final model card | `docs/research/s4/product/P0_3_WSI_WORKER.md` `04ce3dae…e0cec`; `P0_4A_PROVENANCE.md` `25b3242d…86631`; `P0_4B_STRUCTURAL_QC.md` `877b4c0f…109f4`; `P0_4C_OUTPUT_QC.md` `c0b643b2…4195f`; `docs/ARCHITECTURE_REVIEW.md` `73b16e91…9a5a7`; V4 still MISSING in `REVERSE_EVIDENCE_GAPS_20261205.json` `ca28b597…a0d1` | **Benchmark producible on CPU**; final card needs owner | Run authorized CPU/ONNX latency/abstention benchmark; write final card | Owner-authorized CPU inference window (0 GPU) + **H5** for card/release | Benchmark yes under authorization; closure no |
| **C6** | One full sprint with verified role handoffs and human-gate decisions | `docs/program/README.md` `1b400483…951a4`; `scripts/program/pm.py` `ad18ecf4…ae5f3`; `tests/test_program_ledger.py` `a39926e3…d3aeb`; Sprint 06 is open | **Producible over a sprint**; gate decisions need owner | Complete one sprint; record role handoffs and human-gate decisions | Human-gate decisions (**H1/H4/H5** as applicable) | Ledger/handoffs yes; closure no |

Net: **no PARTIAL claim is agent-closable to SUPPORTED at 0 GPU.** The only
0-GPU-producible sub-artifacts are C5's CPU benchmark (under an explicit
authorization window), C6's sprint/handoff logs, and unsigned drafts for C0/C4.

## 3. Run-registry pass — `docs/PLAN.md` §5, R-013…R-018

Method: for every named path, check existence and `sha256sum`; for unnamed
references, resolve to the artifact and hash it; for the two rule digests, confirm
the digest is embedded in the cited immutable JSON and the PREP text (they are
content-addressed rule strings, not standalone files). Registry lines 365–370
were read only; `docs/PLAN.md` was not edited.

| Row | Cited artifacts checked | Verdict |
|---|---|---|
| R-013 | `r1b_20261207.json` `71451147…eefaf8`; `identity_20261207.json` `c11e7386…efce7`; `features_20261207.npz` `667a7665…8677`; `data/processed/hemit_val_512.h5` `b2b7a382…d201`; `scripts/research/s4_r1b.py` `1eeea8a1…7f9b`; implementation-rule digest `1f90cd30…fafd` embedded in `r1b_20261207.json`/`PREP.md` | **PASS** — all present, hashes match |
| R-014 | `r3a_20261208.json` `42a63438…2457b`; `R3A_RESULT.md` `fdd8dbc3…caab3f`; `data/processed/hemit_val_1024.h5` `6039e5aa…66f4`; rule digest `e4513993…5a68` embedded in `r3a_20261208.json`/`run_manifest`/`PREP.md` | **PASS** — all present, hashes match |
| R-015 | `P0_2_RESULT.md` `e0496981…60cbf3`; forward ONNX `he2dapi/selected_fp32.onnx` `2b74f1d9…6fd2`; `he2dapi/result.json` `b54a4915…987b`; reverse ONNX `dapi2he/selected_fp32.onnx` `70450e01…396b`; `dapi2he/result.json` `b6926d7e…e0556`; `resources/models/manifest.json` `3649bab7…727f`; `scripts/research/s4_p02_onnx.py` `bb8f9d46…7ccb` | **PASS** — all present, hashes match |
| R-016 | `P0_4A_PROVENANCE.md` `25b3242d…86631`; `packages/he-dapi/dist/he_dapi-0.1.4-py3-none-any.whl` `c41e57a5…9b27`; `packages/napari-he-dapi/dist/napari_he_dapi-0.1.4-py3-none-any.whl` `c7cca176…2b1` | **PASS** — all present, hashes match |
| R-017 | `P0_4B_STRUCTURAL_QC.md` `877b4c0f…109f4` | **PASS** — present, hash matches |
| R-018 | `P0_4C_OUTPUT_QC.md` `c0b643b2…4195f`; local commit `520f4c5` | **PASS** — present, hash matches |

- **Missing files:** none among R-013…R-018.
- **Hash mismatches:** none among R-013…R-018.
- **Duplicates:** none. R-001…R-011 and R-013…R-018 each appear once; no R-012 row
  exists in §5 by design. `docs/program/KAGGLE_BUDGET.md` line 22 records R-012
  once (M2c-COUNT), consistent with the §5 cross-reference note.
- **Resolved unnamed references:** R-013 "implementation rule" and R-014 "rule" are
  embedded content digests, not standalone files, so they cannot be re-hashed as a
  file; the identical digests are present in the cited artifacts. R-015 "forward/
  reverse ONNX" and "result" resolve to the `he2dapi/` and `dapi2he/` files above.
  R-016 "he-dapi wheel"/"napari wheel" resolve to the `0.1.4` wheels above.

### Adjacent citation-currency finding (not a R-013…R-018 mismatch)

`docs/CLAIMS.md` line 24 pins `docs/MODEL_CARD_LEGACY_ADDENDUM.md` at
`679e2266…a96879f1`, but the current addendum hashes to
`28204206bfdeca325f5585f7a43ec5d9da99536a858749643f7921659d42a2bf` (a 2026-12-10
F5 historical-citation note was added under commit `e24a9f7`). The other four
hashes in that dated block still match. This is a **stale pin in `CLAIMS.md`'s
2026-11-30 dated-evidence block**, not a PLAN §5 registry error; it is flagged
only and was not edited. `CLAIMS_SYNC_20261210.md` §1 recorded `679e…` correctly
for its own baseline (`456665a`) and is likewise stale at HEAD for this one file.

## 4. Full SHA-256 index

All hashes abbreviated in §1–§3, expanded (read-only `sha256sum`):

| Artifact | SHA-256 |
|---|---|
| `docs/MODEL_CARD.md` | `df87f0fb8fc9df2465212dd34036311e1412be5984848de963014ead5a2d340f` |
| `docs/MODEL_CARD_LEGACY_ADDENDUM.md` (current) | `28204206bfdeca325f5585f7a43ec5d9da99536a858749643f7921659d42a2bf` |
| `docs/MODEL_CARD_LEGACY_DRAFT.md` | `28d5d38fdb46f9cb888dbe74612a58545d6e858e62ec5879f954f2411cab6f4e` |
| `docs/research/M1_SOFTPRIOR_RESULT.md` | `a4657d524b7e49e9b62b896488bc5a95614bd9a367c82ceb158ebb79838367f7` |
| `docs/research/M2_CAL_RESULT.md` | `5685c628dd03ca92f2a1c96467a91504c6aef5c0868c36d1e5284c893ccd23a3` |
| `docs/research/M2B_RESULT.md` | `c9d5ddf496f22e4bd7e452882bbb2ea28606b22f6335151a0b1431f38e8a16f5` |
| `docs/research/M2C_RESULT.md` | `64084ba40c3c4acd2893ef9b718c2d4f6546f635f7cd32cf8a678ad44509f057` |
| `docs/review_protocol/protocol.json` | `d89755038035ee5f91a2e4a0865b2a2012bf1f98c938671e55b4eb7209b8bdec` |
| `scripts/review/run_multiagent_review.py` | `2c69ac471a549c52f5d836a36aaf5b586d5b459ac5f14d557efddd44cfc89d61` |
| `tests/test_review_harness.py` | `a811463f4e6e6962776fb1f5c4743f4981422977b74dcbd98971720f16522465` |
| `docs/research/s4/review/R4_REMEDIATION.md` | `ffe140b77acead9afdc916f42f5038edac9f4077c1e44e55729479e4e011aa03` |
| `docs/research/s4/product/P0_3_WSI_WORKER.md` | `04ce3dae5b594c26f6724d77aea44747d54c2edc22c66c84276a38e17bee0cec` |
| `docs/research/s4/product/P0_4A_PROVENANCE.md` | `25b3242d66980ce7a5ca6aa548f329b312e70974b2d581c6d493c2ebb7886631` |
| `docs/research/s4/product/P0_4B_STRUCTURAL_QC.md` | `877b4c0f6fbafa4f9075a5d5fbaf57c9190a8812ca8a74eb74bfad38bc4109f4` |
| `docs/research/s4/product/P0_4C_OUTPUT_QC.md` | `c0b643b2b556361c0ccab908d8e3c6080b885eb519bba2c473dd9a467794195f` |
| `docs/ARCHITECTURE_REVIEW.md` | `73b16e9112a450ff9377c746bc2331624d2aef47b699822c8d9101929dc9a5a7` |
| `docs/research/s4/reverse/REVERSE_EVIDENCE_GAPS_20261205.json` | `ca28b597b481b56b56e1b420d3c4de9fcb2d8afb3d7b507b402d59007aeca0d1` |
| `docs/program/README.md` | `1b400483bc629596d601dab72f49da5df0c8abd7a6bf28e41bcc032a449951a4` |
| `scripts/program/pm.py` | `ad18ecf408e71d6945304a0d46002a2b12a90e675473e79445a2298ad56ae5f3` |
| `tests/test_program_ledger.py` | `a39926e3cfb7626c64c1daa4131efb2772041cc658d7171afc062d2899ad3aeb` |
| `docs/research/s4/reverse/r1b/r1b_20261207.json` | `71451147b9e66e90e7a4149987dac3121955a70e9994c14b33f583f808eefaf8` |
| `docs/research/s4/reverse/r1b/identity_20261207.json` | `c11e73866c5eadc25d3a3b53a278120f8e522e4cf035f20e792107adc77efce7` |
| `docs/research/s4/reverse/r1b/features_20261207.npz` | `667a7665365276793d7ff66d90d66ba2254074cd30a2a77b9e0ae1502e428677` |
| `data/processed/hemit_val_512.h5` | `b2b7a382890a66c5e85f5a012d50b02850af14e6ea77c21346e697259ba8d201` |
| `scripts/research/s4_r1b.py` | `1eeea8a122abaead76adf861aed7ebab63aa5dbe48d085a1d08943d10e6f7f9b` |
| `docs/research/s4/reverse/r3a/r3a_20261208.json` | `42a634386340a1c0bc0b4b46ac135a980047eefeb2304e0fef9219253432457b` |
| `docs/research/s4/reverse/r3a/R3A_RESULT.md` | `fdd8dbc3485d7235801001de9b15c78fcf3325d591df070fb25a31c79acaab3f` |
| `data/processed/hemit_val_1024.h5` | `6039e5aa6073d905e0cb7c9fe5c106fae6c2c8f44662d8495828c93bba7066f4` |
| `docs/research/s4/product/onnx/P0_2_RESULT.md` | `e04969815ba067857802351001b617ab0240f826e627a75be397654e6a60cbf3` |
| `docs/research/s4/product/onnx/he2dapi/selected_fp32.onnx` | `2b74f1d9aa4430b9cd23f5b5dad1aafdf9203e2da29b3f5f454e19a1e3406fd2` |
| `docs/research/s4/product/onnx/he2dapi/result.json` | `b54a49151179898035ebc72cb60133f7b4766c96c32aa086500ee7cf1d14987b` |
| `docs/research/s4/product/onnx/dapi2he/selected_fp32.onnx` | `70450e01cbf413017d2230b405af2eff54a26cf7e76d6266505a69ed9fd1396b` |
| `docs/research/s4/product/onnx/dapi2he/result.json` | `b6926d7e800228fa3221841ef5d08d7f231f4b02d6a9b4c2ce125ddeadce0556` |
| `resources/models/manifest.json` | `3649bab71a45cfc77ff3e9a7bdd146eeeda69365c7f00620d097b6246be9727f` |
| `scripts/research/s4_p02_onnx.py` | `bb8f9d4632955cd0456a13752706ab43b85a42cc15e685c957c4fe62b2797ccb` |
| `packages/he-dapi/dist/he_dapi-0.1.4-py3-none-any.whl` | `c41e57a52cf719a4c2903f921f25cdc217e012e1851fb9281dda28a671379b27` |
| `packages/napari-he-dapi/dist/napari_he_dapi-0.1.4-py3-none-any.whl` | `c7cca176901121c1cf84f89de9b46291826e3fb4a825a4d46fe77c06af9662b1` |
| `docs/research/s4/reverse/r3b/PREP.md` | `351cb1d5a541d8fe7da8be7d0120c7fda048dfd5c6482163b48140d35aa23cb2` |
| `docs/research/s4/research/REVERSE_QUALITY_QC_GATE_PROPOSAL.md` | `e34105e1203a777f83baf315595b0767e67d93fb5cb7bdd4177c6c342b6e835a` |
| `resources/models/checkpoints/dapi2he/generator_epoch20.pt` | `8d275c83bef894f431ade2c149dc43473c6dd9d2548c2eb4b1268a7f7dff802c` |

Embedded rule digests (content-addressed, not standalone files):
`1f90cd30d1a3c5c7c47807f3ebcedc86f4bb0d0e385e4c1468227140d568fafd` (R-013
implementation rule) and
`e45139930b4e70efe2d775a0c5ebccdf0a7556ae1a80c5075cbed5f7be5e5a68` (R-014 rule).

## 5. Build/provenance

- Output: `docs/research/s4/docs/EVIDENCE_GAPS_20261210.md` (this file).
- Inputs and their SHA-256 are listed in §0/§1/§2.
- Verification command (read-only): `sha256sum <listed paths>` plus `git rev-parse HEAD`.
- Detector/model + version, threshold, patch size, non-empty rate, dropped rows:
  **N/A** — no data artifact, inference, or training was run; this is a hash-only
  documentation audit.
- Build is idempotent: re-running the listed `sha256sum` commands reproduces the
  same facts; the only written deliverable is this document.

Document SHA-256 (over all preceding lines; this line excluded): 941ff28a4756e3e861981bd244c72dd591141349aae4e295267a4c8aba384c9d
