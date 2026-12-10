# S3-045 / P0-4a — persistent output provenance

Date: 2026-12-05 UTC  
Status: **LOCAL API/UI/PACKAGE PROVENANCE PASS; UNPUBLISHED; NO MODEL-QUALITY CLAIM**

## 1. Fixed scope

- Preserve forward checkpoint SHA-256
  `849697d73e9315a558d5963d1fa256e79fdaeefd1eb541017a1f196596f8891a`,
  reverse checkpoint SHA-256
  `8d275c83bef894f431ade2c149dc43473c6dd9d2548c2eb4b1268a7f7dff802c`,
  the model manifest, and direction-specific preprocessing.
- Put the visible label `SYNTHETIC — RESEARCH USE ONLY` in generated pixels, not
  only in page text. Reverse is always `synthetic H&E-like visualization`.
- Embed one schema-v1 JSON record where PNG/TIFF metadata is supported: actual
  model ID, exact model SHA-256, actual direction, preprocessing, UTC timestamp,
  input SHA-256, and final output SHA-256.
- Hash scope is explicit in every record: SHA-256 of contiguous uint8 pixels;
  output pixels include the watermark. These are not container-byte hashes.
- Use response identity in FastAPI/React; download the original API response,
  not the auto-window preview or a raw unmarked image.
- Use the same `he_dapi_release.provenance` implementation in API and package.
  No model/checkpoint load, inference, network, GPU/Kaggle, test945, publish,
  deploy, production action, shared ledger, or git operation.

Config SHA-256 (`resources/models/manifest.json`, unchanged):
`3649bab71a45cfc77ff3e9a7bdd146eeeda69365c7f00620d097b6246be9727f`.  
Code-bundle SHA-256:
`647acbe943fdead0b227e79ac34e0afb8fe295652098a11ebb06a2c6f8fc4529`.
The bundle covers the 17 changed source/test/package files in §7, in sorted-path
order as `relative_path + NUL + file_bytes + NUL`.

## 2. Implementation

- `he_dapi_release/provenance.py` canonicalizes direction-specific input pixels,
  watermarks output without changing shape/dtype, computes pixel hashes, emits
  UTC provenance, and validates identity and output hash again at encoding.
- PNG uses the `he_dapi_provenance` text key plus `Description`. TIFF uses the
  standard `ImageDescription` tag 270. TIFF JSON is ASCII-escaped so the exact
  Unicode label round-trips after `json.loads`. Other package output extensions
  fail closed instead of silently emitting an unannotated file.
- FastAPI returns watermarked PNG bytes and `X-Direction`, `X-Model-Id`,
  `X-Model-SHA256`, `X-Input-SHA256`, `X-Output-SHA256`, and `X-Generated-UTC`.
  These headers are CORS-exposed. Identity/preprocessing mismatch or encoding
  failure returns no generated output.
- `load_generator` attaches verified identity after the existing exact-SHA load.
  Package translation requires that identity before inference; an arbitrary
  injected model or direction mismatch fails before the model is called.
- `translate_with_provenance` returns `(watermarked_array, metadata_dict)`;
  `translate` returns the same watermarked pixels; `translate_to_file` embeds
  the record in PNG/TIFF. napari inherits the watermarked pixels from `he-dapi`.
- React requires all response provenance headers, stores the actual response
  direction rather than the requested direction, displays actual model ID/full
  SHA/direction/timestamp, and downloads the original response blob containing
  the watermark and metadata. The auto-window URL is display-only.
- Both packages are 0.1.4; napari requires `he-dapi>=0.1.4,<0.2`. napari reverse
  remains truthfully hidden under the P0-1 distribution blocker.

## 3. Surface matrix

| Surface | Forward | Reverse | Coverage / boundary |
|---|---|---|---|
| FastAPI `/translate` | **PASS** | **PASS** | Synthetic-array route tests read returned PNG bytes and verify visible changed pixels, embedded identity, actual auto-routed direction, UTC, and input/output hashes matching headers/pixels. |
| React source and built asset | **PASS static/build** | **PASS static/build** | Actual response headers are required and displayed; original provenance-bearing response is downloaded. No browser runtime was run. |
| `he-dapi` array output | **PASS** | **PASS** | Watermarked uint8 pixels plus matching dictionary from `translate_with_provenance`; plain arrays have no metadata container. |
| `he-dapi` PNG | **PASS** | **PASS** | Pixel watermark and embedded JSON verified after reopening file. |
| `he-dapi` TIFF | **PASS** | **PASS** | Pixel watermark and tag-270 JSON verified after reopening file. |
| napari | **PASS by delegation, no Qt runtime** | **HIDDEN** | Forward pixels inherit package watermark; napari has no metadata-bearing `ImageData` channel. Reverse remains unavailable as in P0-1. |
| Experimental CLI/ONNX/WSI | **NOT RELEASE-COVERED** | **NOT RELEASE-COVERED** | Not changed by this focused task; FastAPI WSI remains disabled. Their separate P0 contracts remain open. |

No output is described as recovered H&E. Watermarking intentionally changes the
public product pixels; model inference and any scientific metrics occur before
this presentation layer. Raw unwatermarked predictions are not returned by the
repaired public API/package file paths.

## 4. Focused source tests

```bash
/usr/bin/time -v env PYTHONDONTWRITEBYTECODE=1 PYTHONHASHSEED=0 \
  CUDA_VISIBLE_DEVICES= OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 \
  PYTHONPATH=.:packages/he-dapi/src:packages/napari-he-dapi/src \
  TMPDIR=/tmp/opencode .venv/bin/python -m pytest -q -p no:cacheprovider \
  tests/test_output_provenance.py tests/test_release_manifest.py \
  tests/test_reverse_preprocessing_parity.py tests/test_direction_router.py \
  tests/test_infer_direction.py packages/he-dapi/tests/test_he_dapi.py \
  packages/napari-he-dapi/tests/test_manifest.py \
  -k 'not real_manifest_artifacts and not reverse_infer_uses_unet_checkpoint and not unified_checkpoint_routes_both_directions and not build_model_forward and not translate_synthetic and not widget_importable'
```

Result: exit `0`; **47 passed, 7 deselected, 4 warnings in 8.12 s**. Measured
wall 10.35 s; maximum RSS **345,592 KiB (337.49 MiB)**, below 512 MiB. The four
warnings are the existing FastAPI/Python 3.14 deprecation. Deselection excludes
real/synthetic checkpoint/model-load inference and optional napari import. New
inference doubles are tensor stubs over synthetic arrays only; no checkpoint or
model was loaded.

Coverage includes both directions, PNG and TIFF metadata, watermark pixels,
canonical input/final-output hashes, actual-vs-requested API direction, response
headers, React source/built asset, missing identity, direction mismatch, wrong
SHA, tampered metadata, unsupported output extension, existing artifact pins,
and unchanged R2 preprocessing parity.

## 5. Builds and built-wheel verification

```bash
/usr/bin/time -v env NODE_OPTIONS=--max-old-space-size=384 \
  npm --prefix src/frontend run build
/usr/bin/time -v uv build --offline packages/he-dapi
/usr/bin/time -v uv build --offline packages/napari-he-dapi
```

- React/Vite: exit `0`; 21 modules; built in 1.51 s; measured wall 4.82 s;
  maximum RSS 141,656 KiB. Served asset is `index-BpKwziyF.js`.
- `he-dapi`: exit `0`; wheel + sdist; wall 1.64 s; max RSS 34,392 KiB.
- napari: exit `0`; wheel + sdist; wall 1.74 s; max RSS 34,340 KiB.

The complete 12-test provenance file was then run with the new wheel first on
`PYTHONPATH`; import was confirmed from `he_dapi-0.1.4-py3-none-any.whl`.
Result: exit `0`; **12 passed, 4 warnings in 1.45 s**; measured wall 6.93 s;
maximum RSS 291,420 KiB. napari wheel metadata and forward-only choices were
also checked: `Requires-Dist: he-dapi<0.2,>=0.1.4`, verdict `PASS`.

## 6. Local unpublished artifacts

| Artifact | SHA-256 |
|---|---|
| `packages/he-dapi/dist/he_dapi-0.1.4-py3-none-any.whl` | `c41e57a52cf719a4c2903f921f25cdc217e012e1851fb9281dda28a671379b27` |
| `packages/he-dapi/dist/he_dapi-0.1.4.tar.gz` | `5bfeba12b9b1af0e3a22f17b4909e1520948cf085fbec3745a61124bc95cbd8a` |
| `packages/napari-he-dapi/dist/napari_he_dapi-0.1.4-py3-none-any.whl` | `c7cca176901121c1cf84f89de9b46291826e3fb4a825a4d46fe77c06af9662b1` |
| `packages/napari-he-dapi/dist/napari_he_dapi-0.1.4.tar.gz` | `521c7bb55ca4d8af7743fb5f389e6d837dbf8a929e655ee32dd716222cc5bb73` |
| `src/frontend/dist/index.html` | `0a057d616e844dc44ff208501dcd8ef54ab952764d6b2457f9d6e8e478d08687` |
| `src/frontend/dist/assets/index-BpKwziyF.js` | `1818467892585c20a744066a6b355401541db97401dad2fd616afb76dc4312a2` |
| `src/frontend/dist/assets/index-DTvcXFcH.css` | `88a21f92d47b170c029faf944d0074bc290545c0660f12b16baa4de767ed624a` |

The prior frontend bundle was replaced by the Vite build. Package artifacts and
frontend files are local only; nothing was uploaded or deployed.

## 7. Changed source/test/package files and SHA-256

| File | SHA-256 |
|---|---|
| `packages/he-dapi/src/he_dapi_release/__init__.py` | `7b4ca4848ab1cacb04c55a382c027c03dae3521b289b177e72c21b8d4f33c74c` |
| `packages/he-dapi/src/he_dapi_release/provenance.py` | `901a8c997e1fc3b4dcdd466a8f54ad0f666dbc0d20aeb4f2d214c1c95f6543e8` |
| `packages/he-dapi/src/he_dapi/model.py` | `4f25ef8202973c88450c27ed749ff4b8fa0ac28be0e9f0295f44c8592783ef03` |
| `packages/he-dapi/src/he_dapi/translate.py` | `7f0ba895b3d5f99d9546279feff96d3af67e20c3f3d482d225cfb2e8748a8888` |
| `packages/he-dapi/src/he_dapi/__init__.py` | `88430a5e4813f04a75f6bb0ecce1c758cac23ba9071b115d45ecaecb00585411` |
| `packages/he-dapi/pyproject.toml` | `4d2280f6b5f5ab156e27d0cb601221225615288ff2a3722a8bf9d5db632fd357` |
| `packages/he-dapi/README.md` | `329c6f668f44310b15ab25f7e902e2b941042a85f94f62d3d8227356a77b54b0` |
| `packages/he-dapi/tests/test_he_dapi.py` | `1af7ca853914070afbb8a6abbf2a78bf4e49d47e52f4c525f5d09f47cfdbff45` |
| `src/backend/main.py` | `5a6596f3f2a1fa842b48116de1da275fff3bf8c01cd4a013f512bef8f89d74e2` |
| `src/frontend/src/App.jsx` | `355e3e7a357fdb55431095aba066a59ae43cc932dfdc816b3598767ae66a5a5c` |
| `packages/napari-he-dapi/src/napari_he_dapi/__init__.py` | `dba18b110b9e51fe34748e3542038ad37041fe018810a5a8a33a3382271cd663` |
| `packages/napari-he-dapi/pyproject.toml` | `5cdf240ed6ec4cd9642d87f69c296746ba9c31ddcf3a0b339559a828827aefa1` |
| `packages/napari-he-dapi/README.md` | `45cfe8ce153945f39d2fb58f3a6ed4b62c4803a941d6f919ef0f5928ecb8d9d7` |
| `packages/napari-he-dapi/tests/test_manifest.py` | `5c3c0d664e774ebb2479ad597929daa5450960f7529eda551c6731f72a415c87` |
| `pyproject.toml` | `c176b9aa369a9079a0a144af538065bf0b30a70d9304d034a2765440c0feadce` |
| `tests/test_infer_direction.py` | `bb330505e0e5cf81cb84a1df50509e3dc184f44df70771baad1761bd87cf4397` |
| `tests/test_output_provenance.py` | `5034780d2fa88f0bf5049023e6a1856b4242edb57a417e67e2f9059742dae408` |

## 8. Remaining blockers

1. No real checkpoint/model inference, browser interaction, napari/Qt runtime,
   Docker/container run, remote HF/PyPI check, or real patch UAT was authorized.
   The evidence is synthetic-fixture and built-artifact verification only.
2. Both 0.1.4 package distributions remain local and unpublished. Reverse HF
   upload and napari reverse availability remain blocked under P0-1.
3. Plain numpy/napari arrays cannot carry embedded file metadata; use the
   accompanying dictionary or PNG/TIFF for machine-readable provenance.
4. Experimental CLI/ONNX/WSI outputs are not release-covered by this repair;
   their separate identity/resource contracts remain open. API WSI stays 501.
5. Model quality, OOD/abstention, ONNX parity, staging/production, H1/H4/H5,
   and test945 gates are unchanged. No publication, deployment, production,
   promotion, shared-ledger, or git action occurred.
