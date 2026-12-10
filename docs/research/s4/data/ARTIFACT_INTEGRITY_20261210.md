# Artifact integrity audit — 2026-12-10 (S5-006)

Status: **ARTIFACTS INTACT; REGISTRY/DOC PROVENANCE DRIFT FOUND; NO INFERENCE**
Auditor: data-engineer (read-only audit)
Repo HEAD: `456665a` (`chore(stage3): close S3-049 output-QC; prep S3-050 R3B; record sync blocker`)
Scope: committed checksums and committed/current evidence for R1-B, R3A, ONNX P0-2,
P0-4a, P0-4b, P0-4c, plus the `docs/PLAN.md` R-* run registry.
Non-actions: no model/checkpoint load, no image inference, no network, no GPU,
no Kaggle, no test945, no data/log edits, no commit, no GPU/push.

## 1. Method

- `sha256sum -c` was run from the directory that makes each sums file's relative
  paths resolve correctly: repo root for R1-B and R3A, `docs/research/s4/review/`
  for the review sums file.
- All digests were computed by streaming file bytes (no whole-file loads). The
  1.9 GiB R1-B prediction set and the 2.0 GiB `hemit_val_1024.h5` were read
  sequentially.
- Evidence pins embedded in `P0_4*.md` and `onnx/P0_2_RESULT.md` were recomputed
  against the current files. A pin is marked `OK` when it matches, `MISMATCH`
  when a later revision is not recorded in that same doc, `MISSING` when the
  historical file no longer exists, and `HISTORICAL` for a composite bundle whose
  component files were explicitly revised by a later P0-4 task.
- No artifact was written, renamed, or deleted by this audit.

## 2. Checksum-file verification (`sha256sum -c`)

| Artifact / sums file | Working dir | Entries | OK | FAILED | Exit | Verdict |
|---|---|---:|---:|---:|---:|---|
| `docs/research/s4/reverse/r1b/r1b_20261207.SHA256SUMS` | repo root | 649 | **649** | **0** | 0 | **PASS** |
| `docs/research/s4/reverse/r3a/r3a_20261208.SHA256SUMS` | repo root | 19 | **19** | **0** | 0 | **PASS** |
| `docs/research/s4/review/SHA256SUMS` | `docs/research/s4/review/` | 12 | **12** | **0** | 0 | **PASS** |
| **Total** | | **680** | **680** | **0** | | **PASS** |

Notes:

- R1-B has 649 lines but 648 unique paths: `identity_20261207.json` is listed
  twice (same expected digest). Both lines pass.
- R1-B includes all 630 `predictions_20261207/row_*.npy` files plus features,
  per-image JSONL, result/manifest/log/time files, and the runners.
- R3A includes the 2.0 GiB `data/processed/hemit_val_1024.h5`
  (`6039e5aa6073d905e0cb7c9fe5c106fae6c2c8f44662d8495828c93bba7066f4`),
  all P0.5/P0.6 cached inputs, the runner/launcher, `PREP.md`, and the R1-B
  run manifest used as a frozen input.
- Review sums includes the R4 documents, fixture manifest, two pack manifests,
  and four dry-run fixture files.

Sums-file identities (audited, not self-referential claims):

| Sums file | SHA-256 |
|---|---|
| `docs/research/s4/reverse/r1b/r1b_20261207.SHA256SUMS` | `32fdd79437a060e49da066a535345facc547c7feb33e68d4f3274e5da613cb89` |
| `docs/research/s4/reverse/r3a/r3a_20261208.SHA256SUMS` | `e0978fc087420cb6eeaeea489cb1d6fcad98d98aa683c060bbffdbb41d79151c` |
| `docs/research/s4/review/SHA256SUMS` | `601f408fbbb63d686717cd04394921211bbcfd56dac13b03f10bb14f6e97f31b` |

## 3. ONNX P0-2 evidence pins (P0_2_RESULT.md)

All 20 file/checkpoint/manifest/runner/fixture pins match. **20 OK / 0 FAILED.**

| Artifact | Expected SHA-256 | Observed | Verdict |
|---|---|---|---|
| `docs/research/s4/product/onnx/he2dapi/selected_fp32.onnx` | `2b74f1d9aa4430b9cd23f5b5dad1aafdf9203e2da29b3f5f454e19a1e3406fd2` | same | **OK** |
| `docs/research/s4/product/onnx/he2dapi/result.json` | `b54a49151179898035ebc72cb60133f7b4766c96c32aa086500ee7cf1d14987b` | same | **OK** |
| `docs/research/s4/product/onnx/he2dapi/fixture_input_fp32.npy` | `ec285830eb5d7402d8f281c099e4f5f5bb20765bc5ed0b4bbc743305abf5ce78` | same | **OK** |
| `docs/research/s4/product/onnx/he2dapi/pytorch_output_fp32.npy` | `22ab324a5311e57ccd0d89316943a9178ee57d1dad956d2b9fc58ee5c4bd0161` | same | **OK** |
| `docs/research/s4/product/onnx/he2dapi/onnx_output_fp32.npy` | `70a727a12ee3da9f4e21c6367ba53b08dabafeff8c6535c2891010a1d1740ce5` | same | **OK** |
| `docs/research/s4/product/onnx/he2dapi/execution.log` | `14249986f3e38577a17b3db73181dee8cbfbcbfd00590b944094234f0b00a0b3` | same | **OK** |
| `docs/research/s4/product/onnx/he2dapi/time.txt` | `ac046fce0c5f20fe777ad1ad5503753fd9a912f4a4183065e1ecb952bcff617d` | same | **OK** |
| `docs/research/s4/product/onnx/dapi2he/selected_fp32.onnx` | `70450e01cbf413017d2230b405af2eff54a26cf7e76d6266505a69ed9fd1396b` | same | **OK** |
| `docs/research/s4/product/onnx/dapi2he/result.json` | `b6926d7e800228fa3221841ef5d08d7f231f4b02d6a9b4c2ce125ddeadce0556` | same | **OK** |
| `docs/research/s4/product/onnx/dapi2he/fixture_input_fp32.npy` | `633c0b1dfcb5573f8e48fb630bffee2f88a9b2551a4da6c6fe4dd6346e9a1f3e` | same | **OK** |
| `docs/research/s4/product/onnx/dapi2he/pytorch_output_fp32.npy` | `9e683be5e069ec8109e3d34e1c2863744cf16bd921d01d48e6339cf956c4dbdc` | same | **OK** |
| `docs/research/s4/product/onnx/dapi2he/onnx_output_fp32.npy` | `812aaed6dcfa2e5bf4b7687f50565fbbbe7ea327e831bd914c14955a50d722cf` | same | **OK** |
| `docs/research/s4/product/onnx/dapi2he/execution.log` | `9724181136e1c8577ec1a67f2f2845839e01da4d64546568f3c204f13b1cfc08` | same | **OK** |
| `docs/research/s4/product/onnx/dapi2he/time.txt` | `fba2663a3a72aace9f89370f1924a8c440e5ba9374e9e4cd4c73c50fc7025114` | same | **OK** |
| `resources/models/checkpoints/he2dapi/generator_last.pt` | `849697d73e9315a558d5963d1fa256e79fdaeefd1eb541017a1f196596f8891a` | same | **OK** |
| `resources/models/checkpoints/dapi2he/generator_epoch20.pt` | `8d275c83bef894f431ade2c149dc43473c6dd9d2548c2eb4b1268a7f7dff802c` | same | **OK** |
| `resources/models/manifest.json` | `3649bab71a45cfc77ff3e9a7bdd146eeeda69365c7f00620d097b6246be9727f` | same | **OK** |
| `scripts/research/s4_p02_onnx.py` | `bb8f9d4632955cd0456a13752706ab43b85a42cc15e685c957c4fe62b2797ccb` | same | **OK** |
| `data/examples/hemit_he_example.png` | `323efebd0a2f66dcd44f812b9d55b466ccf4caa6ce4c0b298e9183db661c7528` | same | **OK** |
| `data/examples/hemit_dapi_ch2_example.png` | `af0feb349fb43641b35a70c8f6220cccad37e8bcd4c3a4a193d69707f6991d7f` | same | **OK** |

The P0-2 execution composite bundle (`7a2df8e4…d8d1`) hashes component runtime
modules (`he_dapi.model`, `he_dapi.translate`, `he_dapi_release`) that were revised
by P0-4a/P0-4c. It is a historical task-time bundle, not a current-file pin.

## 4. P0-4a provenance evidence pins (P0_4A_PROVENANCE.md)

Current-file result: **18 OK / 8 MISMATCH / 1 MISSING** of 27 file pins.

| Artifact | Expected SHA-256 | Observed | Verdict |
|---|---|---|---|
| `resources/models/checkpoints/he2dapi/generator_last.pt` | `849697d73e9315a558d5963d1fa256e79fdaeefd1eb541017a1f196596f8891a` | same | **OK** |
| `resources/models/checkpoints/dapi2he/generator_epoch20.pt` | `8d275c83bef894f431ade2c149dc43473c6dd9d2548c2eb4b1268a7f7dff802c` | same | **OK** |
| `resources/models/manifest.json` | `3649bab71a45cfc77ff3e9a7bdd146eeeda69365c7f00620d097b6246be9727f` | same | **OK** |
| `packages/he-dapi/dist/he_dapi-0.1.4-py3-none-any.whl` | `c41e57a52cf719a4c2903f921f25cdc217e012e1851fb9281dda28a671379b27` | same | **OK** |
| `packages/he-dapi/dist/he_dapi-0.1.4.tar.gz` | `5bfeba12b9b1af0e3a22f17b4909e1520948cf085fbec3745a61124bc95cbd8a` | same | **OK** |
| `packages/napari-he-dapi/dist/napari_he_dapi-0.1.4-py3-none-any.whl` | `c7cca176901121c1cf84f89de9b46291826e3fb4a825a4d46fe77c06af9662b1` | same | **OK** |
| `packages/napari-he-dapi/dist/napari_he_dapi-0.1.4.tar.gz` | `521c7bb55ca4d8af7743fb5f389e6d837dbf8a929e655ee32dd716222cc5bb73` | same | **OK** |
| `src/frontend/dist/index.html` | `0a057d616e844dc44ff208501dcd8ef54ab952764d6b2457f9d6e8e478d08687` | `bceb539783bae56b21f1431e609371c36059f0c9c19959ab524dd090e41c4cb8` | **MISMATCH** (superseded by P0-4b) |
| `src/frontend/dist/assets/index-BpKwziyF.js` | `1818467892585c20a744066a6b355401541db97401dad2fd616afb76dc4312a2` | `MISSING` | **MISSING** (replaced by P0-4b `index-BROezonw.js`) |
| `src/frontend/dist/assets/index-DTvcXFcH.css` | `88a21f92d47b170c029faf944d0074bc290545c0660f12b16baa4de767ed624a` | same | **OK** |
| `packages/he-dapi/src/he_dapi_release/__init__.py` | `7b4ca4848ab1cacb04c55a382c027c03dae3521b289b177e72c21b8d4f33c74c` | same | **OK** |
| `packages/he-dapi/src/he_dapi_release/provenance.py` | `901a8c997e1fc3b4dcdd466a8f54ad0f666dbc0d20aeb4f2d214c1c95f6543e8` | `0113529879a1a60476893e569e3b8845c812b457d4391ebc53cc44d57bce2a2a` | **MISMATCH** (superseded by P0-4c) |
| `packages/he-dapi/src/he_dapi/model.py` | `4f25ef8202973c88450c27ed749ff4b8fa0ac28be0e9f0295f44c8592783ef03` | same | **OK** |
| `packages/he-dapi/src/he_dapi/translate.py` | `7f0ba895b3d5f99d9546279feff96d3af67e20c3f3d482d225cfb2e8748a8888` | `937e02e79ab7a9d6496513e20a282828cae1b9e5dcf7f9b23906f2cd7ac38941` | **MISMATCH** (superseded by P0-4c) |
| `packages/he-dapi/src/he_dapi/__init__.py` | `88430a5e4813f04a75f6bb0ecce1c758cac23ba9071b115d45ecaecb00585411` | same | **OK** |
| `packages/he-dapi/pyproject.toml` | `4d2280f6b5f5ab156e27d0cb601221225615288ff2a3722a8bf9d5db632fd357` | same | **OK** |
| `packages/he-dapi/README.md` | `329c6f668f44310b15ab25f7e902e2b941042a85f94f62d3d8227356a77b54b0` | `ff4f63d6c81a3c994de1f8bbae55cf6ff022122702aa22be32b953667d6cbacc` | **MISMATCH (unreconciled)** |
| `packages/he-dapi/tests/test_he_dapi.py` | `1af7ca853914070afbb8a6abbf2a78bf4e49d47e52f4c525f5d09f47cfdbff45` | `2673d989a1c35d79c68d2025f6e90e8f23e1a04d41dffecb5580674f988b278b` | **MISMATCH (unreconciled)** |
| `src/backend/main.py` | `5a6596f3f2a1fa842b48116de1da275fff3bf8c01cd4a013f512bef8f89d74e2` | `52532635757e6fb444364b4dd661ec0bdcd7d92070468f7c0c3d4f9022e4fe76` | **MISMATCH** (superseded by P0-4c) |
| `src/frontend/src/App.jsx` | `355e3e7a357fdb55431095aba066a59ae43cc932dfdc816b3598767ae66a5a5c` | `a5151e60073b40b82d94a3e8515dc7d469174347cc60353ed555ce3c97c2e1f7` | **MISMATCH** (superseded by P0-4b) |
| `packages/napari-he-dapi/src/napari_he_dapi/__init__.py` | `dba18b110b9e51fe34748e3542038ad37041fe018810a5a8a33a3382271cd663` | same | **OK** |
| `packages/napari-he-dapi/pyproject.toml` | `5cdf240ed6ec4cd9642d87f69c296746ba9c31ddcf3a0b339559a828827aefa1` | same | **OK** |
| `packages/napari-he-dapi/README.md` | `45cfe8ce153945f39d2fb58f3a6ed4b62c4803a941d6f919ef0f5928ecb8d9d7` | same | **OK** |
| `packages/napari-he-dapi/tests/test_manifest.py` | `5c3c0d664e774ebb2479ad597929daa5450960f7529eda551c6731f72a415c87` | same | **OK** |
| `pyproject.toml` | `c176b9aa369a9079a0a144af538065bf0b30a70d9304d034a2765440c0feadce` | same | **OK** |
| `tests/test_infer_direction.py` | `bb330505e0e5cf81cb84a1df50509e3dc184f44df70771baad1761bd87cf4397` | same | **OK** |
| `tests/test_output_provenance.py` | `5034780d2fa88f0bf5049023e6a1856b4242edb57a417e67e2f9059742dae408` | `731d4f491868e6a92ba374f7d3312ed5083b2d18eaf3f5492b3610320bfbf309` | **MISMATCH** (superseded by P0-4c) |
| Code bundle (17 files) | `647acbe943fdead0b227e79ac34e0afb8fe295652098a11ebb06a2c6f8fc4529` | `13fabef4e1c274f3871a271311e5002c8944f1306d0d906eeb6e7f1dab1ca20f` (current 17-file set) | **HISTORICAL / SUPERSEDED** |

All P0-4a package distributions and the selected checkpoints/manifest are intact.
The missing frontend JS is an intentionally replaced historical build (P0-4b §5
records the rebuild). Except for `packages/he-dapi/README.md` and
`packages/he-dapi/tests/test_he_dapi.py`, every changed pin is superseded by a
later P0-4b/P0-4c pin in this repo. Those two files have no later recorded pin.

## 5. P0-4b structural-QC evidence pins (P0_4B_STRUCTURAL_QC.md)

Current-file result: **7 OK / 3 MISMATCH** of 10 file pins.

| Artifact | Expected SHA-256 | Observed | Verdict |
|---|---|---|---|
| `src/frontend/dist/index.html` | `bceb539783bae56b21f1431e609371c36059f0c9c19959ab524dd090e41c4cb8` | same | **OK** |
| `src/frontend/dist/assets/index-BROezonw.js` | `37c2daa0f2dec29e987551c19f0cb102c840b266d0ffbeaf27846150db9c2be2` | same | **OK** |
| `src/frontend/dist/assets/index-DTvcXFcH.css` | `88a21f92d47b170c029faf944d0074bc290545c0660f12b16baa4de767ed624a` | same | **OK** |
| `src/backend/main.py` | `b2d52a60a28299e798c894e0d27bbf2b8fde05b532b5bd52b9086e955d19e899` | `52532635757e6fb444364b4dd661ec0bdcd7d92070468f7c0c3d4f9022e4fe76` | **MISMATCH** (superseded by P0-4c) |
| `src/backend/direction.py` | `e9ab8464de61c671f1b24f8a83fdadb8b8e91f1167f9bd5cb017b38240e78eb0` | same | **OK** |
| `src/frontend/src/App.jsx` | `a5151e60073b40b82d94a3e8515dc7d469174347cc60353ed555ce3c97c2e1f7` | same | **OK** |
| `tests/test_structural_qc.py` | `2ecda00f6d3e5c1de84d6c7a4f231d6433589ae550529f0012b385d322af5ee7` | `75d5019435aa9faefde6f9a772f9c1a19a890da68d0f06c5bdee3f2a2df23073` | **MISMATCH** (superseded by P0-4c) |
| `tests/test_direction_router.py` | `864f5d57a6c6c4c22d1817d99834c34569a80490344ccfdfa9aa8486514c37dc` | same | **OK** |
| `tests/test_output_provenance.py` | `9d61d4c955a6e927050de03c6a248282fea2259d62b05524fc4c9746ed7cc263` | `731d4f491868e6a92ba374f7d3312ed5083b2d18eaf3f5492b3610320bfbf309` | **MISMATCH** (superseded by P0-4c) |
| `src/models/infer.py` | `937b673602c3b061caa27ad473536194bf68b31be0eb62c305b611e802b9acb0` | same | **OK** |
| Code bundle (6 files) | `5c050889112850373f6e2e9c10639dc776748b1fc71737395202e317f0c3f9a1` | `8029df57237b9032d0e6da3117674f2f264fa6dfc7691512fbfaf4a9d9431a5e` (current 6-file set) | **HISTORICAL / SUPERSEDED** |

All three mismatches are files later pinned to new values in P0-4c §7. No
unreconciled P0-4b file pin remains.

## 6. P0-4c output-QC evidence pins (P0_4C_OUTPUT_QC.md)

Current-file result: **10 OK / 0 FAILED**, and the 10-file code bundle reproduces
exactly. **P0-4c is integrity-clean.**

| Artifact | Expected SHA-256 | Observed | Verdict |
|---|---|---|---|
| `src/backend/main.py` | `52532635757e6fb444364b4dd661ec0bdcd7d92070468f7c0c3d4f9022e4fe76` | same | **OK** |
| `src/backend/wsi_worker.py` | `98c74be49d7aa614db81ace5bceae13aa77960a5b55a6ef6001f3bea756e0c49` | same | **OK** |
| `packages/he-dapi/src/he_dapi/translate.py` | `937e02e79ab7a9d6496513e20a282828cae1b9e5dcf7f9b23906f2cd7ac38941` | same | **OK** |
| `packages/he-dapi/src/he_dapi/model.py` | `4f25ef8202973c88450c27ed749ff4b8fa0ac28be0e9f0295f44c8592783ef03` | same | **OK** |
| `packages/he-dapi/src/he_dapi/cli.py` | `a9e1510fcc4a6f59af1b1f36c56c661e81a4326a6d82f8dd138f3031772d743b` | same | **OK** |
| `packages/he-dapi/src/he_dapi_release/provenance.py` | `0113529879a1a60476893e569e3b8845c812b457d4391ebc53cc44d57bce2a2a` | same | **OK** |
| `tests/test_output_qc.py` | `e1b2553c05e294b0b1053918ee23b1b8521cbf84964b1d69d59603093d890c47` | same | **OK** |
| `tests/test_structural_qc.py` | `75d5019435aa9faefde6f9a772f9c1a19a890da68d0f06c5bdee3f2a2df23073` | same | **OK** |
| `tests/test_output_provenance.py` | `731d4f491868e6a92ba374f7d3312ed5083b2d18eaf3f5492b3610320bfbf309` | same | **OK** |
| `tests/test_wsi_worker.py` | `e969175fd65da3de0bd4a83548e2e750c329748ee8c97d35b493c2da76355f4d` | same | **OK** |
| Code bundle (10 files) | `e4a2f1d90b7c93da725d0b103c78a99cbb1bbf7134cc29d6b244b4f1a0e0c01f` | `e4a2f1d90b7c93da725d0b103c78a99cbb1bbf7134cc29d6b244b4f1a0e0c01f` | **OK** |

## 7. Run-registry cross-check (`docs/PLAN.md` §5)

`docs/PLAN.md` §5 is committed. It contains **only R-001 through R-011**. There
is **no R-* entry** for R1-B, R3A, ONNX P0-2, or P0-4a/P0-4b/P0-4c; therefore
none of those target artifacts can be cross-checked from that registry. R-012
(M2c-COUNT) is recorded only in `docs/program/KAGGLE_BUDGET.md`, not in `PLAN.md`.

| Target | In `PLAN.md` registry? | Registry artifact ref | Result |
|---|---|---|---|
| R1-B | **No** | none | **MISSING REGISTRY ROW** |
| R3A | **No** | none | **MISSING REGISTRY ROW** |
| ONNX P0-2 | **No** | none | **MISSING REGISTRY ROW** |
| P0-4a | **No** | none | **MISSING REGISTRY ROW** |
| P0-4b | **No** | none | **MISSING REGISTRY ROW** |
| P0-4c | **No** | none | **MISSING REGISTRY ROW** |

The evidence hashes are instead recorded in `docs/program/TASKS.json`,
`docs/program/BOARD.md`, and `docs/LIVE_STATE.md`. Those pins were checked against
the current files and all match:

| Evidence file | Recorded SHA-256 | Observed | Verdict |
|---|---|---|---|
| `docs/research/s4/reverse/r1b/r1b_20261207.json` | `71451147b9e66e90e7a4149987dac3121955a70e9994c14b33f583f808eefaf8` | same | **OK** |
| `docs/research/s4/reverse/r3a/r3a_20261208.json` | `42a634386340a1c0bc0b4b46ac135a980047eefeb2304e0fef9219253432457b` | same | **OK** |
| `docs/research/s4/reverse/r3a/R3A_RESULT.md` | `fdd8dbc3485d7235801001de9b15c78fcf3325d591df070fb25a31c79acaab3f` | same | **OK** |
| `docs/research/s4/product/onnx/P0_2_RESULT.md` | `e04969815ba067857802351001b617ab0240f826e627a75be397654e6a60cbf3` | same | **OK** |
| `docs/research/s4/product/P0_4A_PROVENANCE.md` | `25b3242d66980ce7a5ca6aa548f329b312e70974b2d581c6d493c2ebb7886631` | same | **OK** |
| `docs/research/s4/product/P0_4B_STRUCTURAL_QC.md` | `877b4c0f6fbafa4f9075a5d5fbaf57c9190a8812ca8a74eb74bfad38bc4109f4` | same | **OK** |
| `docs/research/s4/product/P0_4C_OUTPUT_QC.md` | `c0b643b2b556361c0ccab908d8e3c6080b885eb519bba2c473dd9a467794195f` | same | **OK** |

## 8. Findings

1. **No checksum corruption.** All 680 rows in the three committed sums files
   verify; 0 failed. R1-B, R3A, and R4 evidence bytes are intact.
2. **No missing primary artifact.** R1-B (630 predictions + result/features),
   R3A (19 inputs/outputs), P0-2 ONNX (both directions and sidecars), and P0-4c
   are all present. The only missing file is the P0-4a historical
   `index-BpKwziyF.js`, which P0-4b explicitly replaced.
3. **P0-2 and P0-4c are fully reproducible.** All file pins match; the P0-4c
   composite bundle reproduces exactly.
4. **P0-4a/P0-4b contain historical pins.** Most mismatches are expected because
   P0-4b/P0-4c revised those files and recorded replacement pins. Two P0-4a
   pins (`packages/he-dapi/README.md`, `packages/he-dapi/tests/test_he_dapi.py`)
   are not reconciled to any later recorded hash. The P0-4a/P0-4b composite
   bundles do not reproduce from current files for the same reason.
5. **Run-registry drift.** `docs/PLAN.md` §5 has no R1-B, R3A, P0-2, or P0-4
   rows. The evidence is traceable through `TASKS.json`/`BOARD.md`/`LIVE_STATE.md`,
   and those pins match, but the canonical `PLAN.md` registry is incomplete.

## 9. Verdict

**Artifact integrity: PASS (680/680 checksums, 0 failed; all current P0-2 and
P0-4c targets match). Evidence/documentation integrity: CONDITIONALLY CLEAN.**
There is no evidence of artifact corruption or substitution. The committed
research evidence is not fully self-consistent because (a) the `docs/PLAN.md`
run registry omits all six target evidence groups and (b) two P0-4a source-file
pins have no later recorded replacement. No inference, model load, network
access, data/log edit, or commit was performed.

## 10. Audit manifest

| Field | Value |
|---|---|
| Task | S5-006 data-engineer integrity audit |
| Inputs | R1-B/R3A/review sums; `P0_2_RESULT.md`; `P0_4A/B/C` docs; `docs/PLAN.md` §5; `TASKS.json`/`BOARD.md` evidence pins |
| Source paths + SHA-256 | R1-B sums `32fdd794…3cb89`; R3A sums `e0978fc0…9151c`; review sums `601f408f…f31b`; R3A H5 `6039e5aa…066f4` (as pinned in R3A sums) |
| Output path | `docs/research/s4/data/ARTIFACT_INTEGRITY_20261210.md` |
| Output SHA-256 | reported in the S5-006 final answer after write |
| Tool/version | GNU `sha256sum` (coreutils), Python 3 stdlib `hashlib` streaming |
| Detector/model + version | **N/A — no model loaded** |
| Threshold | **N/A — no scoring threshold** |
| Patch size | **N/A — no patches/inference** |
| Non-empty rate | **N/A — no generated pixels** |
| Dropped rows | **0** (no rows dropped by this audit) |
| Build command | `sha256sum -c …` from repo root / review dir; Python streaming hash script in `/tmp/opencode` |
| Budget | 1.9 GiB + 2.0 GiB sequential reads; no whole-file allocation; <1 GiB resident |
| Mutations | None to artifacts/data/logs; this audit document is the only new file |
