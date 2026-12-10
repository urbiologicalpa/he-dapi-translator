# S3-046 / P0-4b — fail-closed structural QC

Date: 2026-12-08 UTC  
Status: **LOCAL STRUCTURAL QC PASS; STATISTICAL OOD UNSET/DRAFT; NO MODEL-QUALITY CLAIM**

## 1. Fixed scope

- Preserve both selected checkpoint SHAs, exact local artifact verification, and
  forward/reverse preprocessing. Manifest SHA-256 remains
  `3649bab71a45cfc77ff3e9a7bdd146eeeda69365c7f00620d097b6246be9727f`.
- Auto-route only structurally exact grayscale DAPI. Chromatic input, including
  the demonstrated blue-only pseudocolor-DAPI case, requires explicit direction.
- Reject corrupt, empty, exact-uniform/blank, and architecturally unusable tiny
  inputs before model access, inference, watermarking, or provenance creation.
- Preserve the 64 MB upload and 16 MP decode guards. The 16-pixel minimum edge is
  an architectural U-Net structural guard, not an OOD/statistical threshold.
- Return machine-readable error codes and no generated pixels on abstention.
  Successful outputs alone retain all P0-4a watermark/metadata/header behavior.
- Missing/mismatched selected artifacts make `/health` and `/models` return
  diagnostic HTTP 503. `/translate` returns typed 503 `MODEL_UNAVAILABLE`.
- Add no statistical OOD, uncertainty, calibration, or model-quality threshold.
  No model/checkpoint load, real inference, network, GPU/Kaggle, test945, publish,
  deploy, production, shared-ledger, or git action.

Code-bundle SHA-256 for the six changed source/test files in §6:
`5c050889112850373f6e2e9c10639dc776748b1fc71737395202e317f0c3f9a1`.
The bundle uses sorted `relative_path + NUL + file_bytes + NUL` records.

## 2. Behavior implemented

- New `src/backend/direction.py` is the conservative FastAPI resolver. Exact 2-D,
  singleton-channel, or replicated-RGB grayscale routes to `dapi2he`; any
  chromatic auto input raises `DIRECTION_AMBIGUOUS` with explicit choices.
- The legacy chroma heuristic remains byte-identical in `src/models/infer.py` for
  frozen R2 provenance, but is not used by FastAPI auto-routing. Its SHA-256 is
  still `937b673602c3b061caa27ad473536194bf68b31be0eb62c305b611e802b9acb0`.
- Decode-time structural validation rejects uniform black, white, or any other
  constant image as `BLANK_INPUT`; empty/corrupt data and patches below 16x16
  have distinct client errors. Validation precedes direction/model resolution.
- API errors use `detail.code`, `detail.message`, and `detail.abstain=true` where
  applicable. Codes include `DIRECTION_AMBIGUOUS`, `BLANK_INPUT`, `EMPTY_UPLOAD`,
  `INVALID_IMAGE`, `PATCH_TOO_SMALL`, `INVALID_DIRECTION`, `UPLOAD_TOO_LARGE`,
  `IMAGE_PIXELS_EXCEEDED`, `MODEL_UNAVAILABLE`, and `MODEL_NOT_READY`.
- React reads structured `detail.message`/`detail.code`, so abstentions remain
  understandable instead of displaying an object-coercion error.
- Degraded health/model responses retain per-direction ready flags, model IDs,
  expected/actual SHAs, and failure reasons with top-level `MODEL_NOT_READY`.
  Ready health retains its original dictionary/default-200 behavior.

## 3. Behavior matrix

| Input / probe | Direction | Result | Pixels/watermark |
|---|---|---|---|
| Auto, exact nonblank grayscale/replicated RGB | `dapi2he` | Allowed to exact artifact/preprocessing path | Only after successful inference/provenance |
| Auto, nonblank blue-only pseudocolor DAPI | Ambiguous | HTTP 400 `DIRECTION_AMBIGUOUS`; explicit `dapi2he` required | **None; model and watermark calls blocked** |
| Auto, other chromatic/H&E-like input | Ambiguous | HTTP 400 `DIRECTION_AMBIGUOUS`; explicit direction required | **None** |
| Explicit direction, valid structural fixture | Both | Exact model identity/preprocessing; success headers and embedded P0-4a provenance verified | Watermarked PNG on success only |
| Uniform black/white/constant image | Both explicit | HTTP 400 `BLANK_INPUT` | **None; model access blocked** |
| Empty upload / non-image bytes | Either | HTTP 400 `EMPTY_UPLOAD` / `INVALID_IMAGE` | **None** |
| Nonblank patch below 16x16 | Either | HTTP 400 `PATCH_TOO_SMALL` | **None** |
| Oversize upload / >16 MP image | Either | Existing 413 guards retained, now typed | **None** |
| Missing/mismatched selected artifact | Either degraded | `/health` and `/models` HTTP 503 `MODEL_NOT_READY`; translate 503 `MODEL_UNAVAILABLE` | **None** |
| Both artifacts ready | Both | `/health` default 200 with `ready=true` | n/a |
| Valid-but-OOD/nonblank input | Either | **No statistical verdict implemented** | Explicit-direction inference is not an OOD pass or quality claim |

## 4. Exact focused verification

```bash
/usr/bin/time -v env PYTHONDONTWRITEBYTECODE=1 PYTHONHASHSEED=0 \
  CUDA_VISIBLE_DEVICES= OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 \
  PYTHONPATH=.:packages/he-dapi/src:packages/napari-he-dapi/src \
  TMPDIR=/tmp/opencode .venv/bin/python -m pytest -q -p no:cacheprovider \
  tests/test_structural_qc.py tests/test_output_provenance.py \
  tests/test_release_manifest.py tests/test_reverse_preprocessing_parity.py \
  tests/test_direction_router.py tests/test_infer_direction.py \
  packages/he-dapi/tests/test_he_dapi.py \
  packages/napari-he-dapi/tests/test_manifest.py \
  -k 'not real_manifest_artifacts and not reverse_infer_uses_unet_checkpoint and not unified_checkpoint_routes_both_directions and not build_model_forward and not translate_synthetic and not widget_importable'
```

Final result: exit `0`; **62 passed, 7 deselected, 4 warnings in 7.35 s**.
Measured wall 10.03 s; maximum RSS **351,156 KiB (342.93 MiB)**, below 512 MiB.
The four warnings are the existing FastAPI/Python 3.14 deprecation. All inference
was replaced by synthetic stubs; no model/checkpoint was loaded.

Tests cover the demonstrated pseudocolor misroute with model/watermark calls
forbidden, chromatic and grayscale auto behavior, explicit success in both
directions, zero/white uniform inputs, empty/corrupt/tiny inputs, missing and
mismatched readiness, typed translation unavailability, and successful P0-4a
identity/preprocessing/hash/watermark preservation. The frozen R2 source hash and
bitwise preprocessing matrix pass unchanged.

Frontend build:

```bash
/usr/bin/time -v env NODE_OPTIONS=--max-old-space-size=384 \
  npm --prefix src/frontend run build
```

Result: exit `0`; 21 modules, Vite build 365 ms, measured wall 1.42 s, maximum RSS
143,124 KiB. No browser or network was used.

## 5. Built frontend artifacts (local only)

| File | SHA-256 |
|---|---|
| `src/frontend/dist/index.html` | `bceb539783bae56b21f1431e609371c36059f0c9c19959ab524dd090e41c4cb8` |
| `src/frontend/dist/assets/index-BROezonw.js` | `37c2daa0f2dec29e987551c19f0cb102c840b266d0ffbeaf27846150db9c2be2` |
| `src/frontend/dist/assets/index-DTvcXFcH.css` | `88a21f92d47b170c029faf944d0074bc290545c0660f12b16baa4de767ed624a` |

## 6. Changed files and SHA-256

| File | SHA-256 |
|---|---|
| `src/backend/main.py` | `b2d52a60a28299e798c894e0d27bbf2b8fde05b532b5bd52b9086e955d19e899` |
| `src/backend/direction.py` | `e9ab8464de61c671f1b24f8a83fdadb8b8e91f1167f9bd5cb017b38240e78eb0` |
| `src/frontend/src/App.jsx` | `a5151e60073b40b82d94a3e8515dc7d469174347cc60353ed555ce3c97c2e1f7` |
| `tests/test_structural_qc.py` | `2ecda00f6d3e5c1de84d6c7a4f231d6433589ae550529f0012b385d322af5ee7` |
| `tests/test_direction_router.py` | `864f5d57a6c6c4c22d1817d99834c34569a80490344ccfdfa9aa8486514c37dc` |
| `tests/test_output_provenance.py` | `9d61d4c955a6e927050de03c6a248282fea2259d62b05524fc4c9746ed7cc263` |

The generated frontend files in §5 were rebuilt. No package/checkpoint/manifest
file changed. `src/models/infer.py` was intentionally preserved at its frozen R2
SHA shown in §2.

## 7. Remaining statistical-OOD and human decisions

1. Statistical OOD/QC thresholds, calibration split, valid-OOD false-accept and
   abstention criteria, schematic/maxpmx handling, and release acceptance remain
   **UNSET/DRAFT**. This task invents none and grants no auto-pass.
2. Explicit direction establishes artifact/preprocessing identity only; it does
   not establish input quality, diagnostic validity, external generalization, or
   hallucination safety. Human review and the existing H1/H4/H5 gates remain.
3. The legacy heuristic in `src/models/infer.py` is not the FastAPI resolver and
   remains only to preserve frozen source identity. Experimental non-API auto
   callers are not release-covered by this structural repair.
4. No real model/browser/container UAT, checkpoint inference, statistical-OOD
   execution, or remote publication occurred. OOD, WSI, ONNX, deployment,
   production, test945, and model-quality gates remain separately blocked.
