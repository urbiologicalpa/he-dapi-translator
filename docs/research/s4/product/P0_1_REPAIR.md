# S3-034 / P0-1 — bidirectional distribution repair

Date: 2026-12-05 UTC  
Status: **LOCAL REPAIR PASS; REMOTE DISTRIBUTION NOT CLOSED; UNPUBLISHED**  
Machine-readable matrix: [`P0_1_REPAIR_MATRIX.json`](P0_1_REPAIR_MATRIX.json), SHA-256 `c91b944d554037eb5f4decb0e02f1a1fb21fbb603822b208ff36e5873a7b5421`.

## 1. Fixed scope and pre-registration

- Preserve the independent selected artifacts exactly: forward
  `849697d73e9315a558d5963d1fa256e79fdaeefd1eb541017a1f196596f8891a`
  and reverse
  `8d275c83bef894f431ade2c149dc43473c6dd9d2548c2eb4b1268a7f7dff802c`.
- Use one versioned selected-artifact contract for API and package resolution;
  local paths and manifest/Hub overrides may change location, never identity.
- Preserve grayscale DAPI and select RGB channel 2, normalized as
  `float32 / 255 * 2 - 1`; forward RGB remains `/ 127.5 - 1`.
- Add reverse patch/tiled output behavior, but no model-quality or release claim.
- Hide napari reverse while its default Hub artifact is unpublished and the
  widget has no local-artifact picker.
- Stop after focused no-model-load tests, offline package builds, and local
  built-wheel resolution/preprocessing UAT. No network, model/checkpoint load,
  inference, GPU/Kaggle, test945, PyPI/HF publication, deployment, production
  approval, shared ledger, or git action.

Config SHA-256 (`resources/models/manifest.json`, unchanged):
`3649bab71a45cfc77ff3e9a7bdd146eeeda69365c7f00620d097b6246be9727f`.  
Code-bundle SHA-256:
`8445d48687578ff4382ff471986dd72de284bd45d50df649eb6303f1d2ec6e67`.
The bundle hash covers the 17 changed source/test/package-metadata files in §7,
hashed in sorted-path order as `relative_path + NUL + file_bytes + NUL`.

## 2. Repair

- Added `he_dapi_release`, a schema-v1 resolver containing the canonical model
  IDs, independent SHAs, Hub filenames, manifest validation, path resolution,
  and streaming SHA implementation. FastAPI and `he-dapi` both consume it.
- A custom manifest with a changed model ID/SHA is not ready. Explicit local
  weights and mocked Hub downloads are always SHA-checked; a mismatch returns
  before `torch.load` or model construction.
- Added selected reverse support (`1 -> 3` U-Net, raw/`G`/`generator` state
  containers) and reserved Hub filename `dapi2he_unet_stage25b_epoch20.pt`.
  Reserving the filename is **not** an upload or availability claim.
- Added direction-aware path/PIL/array handling, NCHW preprocessing, padding,
  patch output conversion, RGB overlap averaging, and file output. Grayscale
  reverse input is never converted through luma; RGB uses channel 2.
- Bumped both packages to 0.1.3. napari requires `he-dapi>=0.1.3,<0.2`; its
  built widget choices are exactly `["he2dapi"]`. Programmatic/CLI reverse
  remains available through `he-dapi` with the exact local checkpoint.
- Root local-source wiring uses `packages/he-dapi`; the Dockerfile installs that
  local package so the backend has the shared resolver. No image was built or
  deployed in this task.

## 3. Same-SHA / UAT verdict by surface

| Surface | Forward | Reverse | Evidence/boundary |
|---|---|---|---|
| Local FastAPI | **PASS** | **PASS** | Current shared resolver returns ready/model ID/exact SHA for both; forged reverse manifest SHA fails closed. No inference. |
| `he-dapi` 0.1.3 source, exact local artifact | **PASS** | **PASS** | Exact selected local files resolve; wrong explicit/Hub artifacts fail before `torch.load`. |
| Built `he_dapi` 0.1.3 wheel, exact local artifact | **PASS** | **PASS** | Imported from wheel; both selected SHAs resolve and all frozen R2 tensor SHAs match. |
| napari 0.1.3 | **PASS source/built metadata** | **HIDDEN TRUTHFULLY** | Forward delegates to pinned compatible `he-dapi`; reverse choice is absent. No napari/Qt runtime. |
| HF distribution | Recorded forward pin unchanged; not remote-rechecked | **BLOCKED / UNPUBLISHED** | Reverse filename/SHA are wired locally; no reverse upload is claimed. |
| PyPI distribution | **BLOCKED / 0.1.3 UNPUBLISHED** | **BLOCKED / 0.1.3 UNPUBLISHED** | Local builds only; recorded remote state unchanged and not re-queried. |

Overall: **local API/package same-SHA repair PASS for both directions; all-surface
same-SHA remains NOT CLOSED because remote publication is blocked and napari
reverse is intentionally unavailable.** This is not a model-quality verdict.

The earlier one-case-per-direction real-artifact UAT remains
`docs/p0_1_in_domain_uat.json`, SHA-256
`8ff8371291c99a6566474342630f0f335417a6c2faad3961c31f6b26690198d7`.
This task did not rerun or extend it. New UAT covers built-package identity,
fail-closed resolution, preprocessing, and napari option consistency only.

## 4. Focused tests

```bash
/usr/bin/time -v env PYTHONDONTWRITEBYTECODE=1 PYTHONHASHSEED=0 \
  CUDA_VISIBLE_DEVICES= OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 \
  PYTHONPATH=.:packages/he-dapi/src:packages/napari-he-dapi/src \
  TMPDIR=/tmp/opencode .venv/bin/python -m pytest -q -p no:cacheprovider \
  tests/test_release_manifest.py tests/test_reverse_preprocessing_parity.py \
  tests/test_direction_router.py tests/test_infer_direction.py \
  packages/he-dapi/tests/test_he_dapi.py \
  packages/napari-he-dapi/tests/test_manifest.py \
  -k 'not real_manifest_artifacts and not reverse_infer_uses_unet_checkpoint and not unified_checkpoint_routes_both_directions and not build_model_forward and not translate_synthetic and not widget_importable'
```

Result: exit `0`; **35 passed, 7 deselected, 4 warnings in 6.80 s**. Measured
wall 9.46 s; maximum RSS **341,780 KiB (333.77 MiB)**. The four warnings are the
existing FastAPI/Python 3.14 `asyncio.iscoroutinefunction` deprecation.
Deselection excludes every real/synthetic checkpoint/model-load inference case
and the optional napari import case. No model or checkpoint was loaded.

Coverage includes both exact local artifacts, API/package manifest identity,
forged API manifest rejection, explicit local and Hub mismatch rejection before
`torch.load`, frozen R2 fixture tensor hashes and luma discordance, forward and
reverse output shapes/channels, tiled RGB averaging, and napari choice/dependency
consistency.

## 5. Offline builds and built-wheel UAT

```bash
/usr/bin/time -v uv build --offline packages/he-dapi
/usr/bin/time -v uv build --offline packages/napari-he-dapi
```

- `he-dapi`: exit `0`; wheel + sdist built; wall 3.47 s; max RSS 34,336 KiB.
- napari: exit `0`; wheel + sdist built; wall 2.28 s; max RSS 34,280 KiB.
- Built-wheel UAT: exit `0`, `verdict=PASS`; wall 4.17 s; max RSS 243,336 KiB.
  It imported `he_dapi` 0.1.3 directly from the new wheel, resolved both exact
  local artifacts, matched every frozen R2 tensor SHA, and inspected the napari
  wheel's forward-only choice plus `he-dapi<0.2,>=0.1.3` metadata. No network,
  model/checkpoint load, or inference occurred.

All measured jobs remained below 1 GiB RSS.

## 6. Built artifacts (local, unpublished)

| Artifact | SHA-256 |
|---|---|
| `packages/he-dapi/dist/he_dapi-0.1.3-py3-none-any.whl` | `4689a1830b5e39ac23fae606f4125b1ab0d3795197789edd1fc129e48360d5cb` |
| `packages/he-dapi/dist/he_dapi-0.1.3.tar.gz` | `8d965e6935a164778eff8bb153b7d59b8d2e582a5f974ab172a48dd633d674ea` |
| `packages/napari-he-dapi/dist/napari_he_dapi-0.1.3-py3-none-any.whl` | `bf0898c3790632a29bf52e2a9cb7ad5fc1ca80f1288b0a66572735b867fb0aa0` |
| `packages/napari-he-dapi/dist/napari_he_dapi-0.1.3.tar.gz` | `a53d390970688e0f72f320b27083db958d3fd4a6edd6d67f267669d3e8d391b0` |

## 7. Changed source/test/package files and SHA-256

| File | SHA-256 |
|---|---|
| `packages/he-dapi/src/he_dapi_release/__init__.py` | `3df585e480d27a81179562f3bbe74d6da9409128db3231c391fb35769a478128` |
| `packages/he-dapi/src/he_dapi/model.py` | `05353a7753a090c8bdc02686774c810e67040df9802e4df41119551f75c506f4` |
| `packages/he-dapi/src/he_dapi/translate.py` | `2d7bb614e5474b9026c2066f3adee08711e270bdd87e332fc23132edd2a7871a` |
| `packages/he-dapi/src/he_dapi/__init__.py` | `c374e5869fded470072c727f1de00d744d1c2fbac4ca04c9b0b0e576cf6a5d16` |
| `packages/he-dapi/src/he_dapi/cli.py` | `a9e1510fcc4a6f59af1b1f36c56c661e81a4326a6d82f8dd138f3031772d743b` |
| `packages/he-dapi/pyproject.toml` | `fddabfb94cba9f07db2592c5a2698ffad03a8e959439e5752649e27aa89e996d` |
| `packages/he-dapi/README.md` | `4d5513c3e395f7ff01676b5662acb4f8382265fc5b902ccfc5d3cbc3f1123c2c` |
| `packages/he-dapi/tests/test_he_dapi.py` | `b5156a4117032f60978bf913924cb54a1b4913bdc6837335a15b34bcc9b2a5ce` |
| `packages/napari-he-dapi/src/napari_he_dapi/_widget.py` | `1093a943a8f637749078a975a46d3ce4559ab4b648237193370a642b765ae78b` |
| `packages/napari-he-dapi/src/napari_he_dapi/__init__.py` | `605649d3ecd1e437a4c35a8384613a12c78b772a4014985605e8514e62d0dcb3` |
| `packages/napari-he-dapi/pyproject.toml` | `5140cbbe1d4ffd0a03fd53fed1218333014bfe0f8ea139e3496791ce3d7490f7` |
| `packages/napari-he-dapi/README.md` | `9592c6b91df2f00efd5809d30b805b59865bf0c536d80ca422e805cd9cc036b3` |
| `packages/napari-he-dapi/tests/test_manifest.py` | `2d4e4fac753e534ffc2cd42541ed2c02ed7c825a791c094703b06769f48b16a6` |
| `tests/test_release_manifest.py` | `826fd20d2a74b1a8df85ef7b0d3f464360f1541fb9c511dfd1121a61c953e8c4` |
| `src/backend/main.py` | `17e5be30f6151bdf80855dc606fd9c27be4a4962d09a0a6fdaf6db21d0e51637` |
| `pyproject.toml` | `d8882ffc032836a946493e5bc56f63a52226f502754a7343dcc2868eb02fffd1` |
| `docker/Dockerfile` | `77a781d187dbd8b2462f97ff684299b521647777e5ae7059c89b30ff60050b53` |

The four local distributions in §6 and the two new evidence files are also
changed/created outputs. The selected checkpoint files and model manifest were
not modified; their observed SHAs still exactly equal §1.

## 8. Remaining blockers and verification boundaries

1. **Reverse HF publication:** upload the exact selected generator under the
   reserved filename only with owner approval, then verify the remote SHA and
   default reverse resolution. Until then the blocker is explicit and napari
   reverse stays hidden. No network check was made here.
2. **PyPI publication:** both 0.1.3 wheels/sdists are local only. Publishing and
   updating the recorded stale PyPI state require approval; napari 0.1.3 cannot
   resolve its new minimum `he-dapi` from the recorded older remote package.
3. **Runtime acceptance:** no real checkpoint load/inference, napari/Qt runtime,
   browser, Docker build/run, or new patch-output UAT was authorized. Docker
   wiring is source-reviewed but not container-tested. Existing model-quality,
   ONNX, provenance/OOD, WSI, staging/production, H1/H4/H5, and test945 gates
   are unchanged and remain separately blocked.
4. No PyPI/HF upload, deployment, production change/approval, checkpoint
   promotion, shared ledger update, or git operation occurred.
