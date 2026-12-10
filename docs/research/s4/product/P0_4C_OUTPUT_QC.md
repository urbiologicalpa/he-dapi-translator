# S3-049 / P0-4c — deterministic output QC and non-pixel abstention provenance

Date: 2026-12-10 UTC
Status: **LOCAL DETERMINISTIC OUTPUT-QC PASS; NO STATISTICAL/OOD THRESHOLD; NO MODEL-QUALITY CLAIM**
Code base: local commit `520f4c5` (working tree contains no edits to the files below).

## 1. Scope

This closes the P0-4c gate for synthetic output handling across the FastAPI backend,
the `he-dapi` package, and the WSI worker:

- Reject constant, non-finite, wrong-shape, wrong-dtype, and out-of-range generated
  outputs before the watermark mutates pixels and before any output image is returned,
  written, or made downloadable.
- Return/emit typed non-pixel abstention records carrying output identity, QC schema,
  and the canonical input hash.
- Preserve the P0-4a success provenance (watermark, embedded JSON, response headers).
- Add **no** statistical, OOD, uncertainty, calibration, or model-quality threshold.

No model/checkpoint was loaded, no real inference, GPU, Kaggle, network, publish,
deploy, or git action occurred.

## 2. Exact deterministic checks

The shared validator is `canonical_output()` in
`packages/he-dapi/src/he_dapi_release/provenance.py`; every surface calls it through
`add_provenance()`.

Checks, in order, on the **pre-watermark raw output**:

1. `direction` must be one of `he2dapi`, `dapi2he`.
2. Shape: `he2dapi` is `HxW` or `HxWx1`; `dapi2he` is `HxWx3`. Anything else,
   including empty arrays, is `OUTPUT_INVALID`.
3. Dtype must be integer or floating. Strings/objects/bool are `OUTPUT_INVALID`.
4. Every pixel must be finite; `NaN`/`+/-inf` is `OUTPUT_INVALID`.
5. All pixels must lie in `[0, 255]`; outside is `OUTPUT_INVALID`.
6. `np.ptp(arr) == 0` (exact uniform / all-black / all-white) is `OUTPUT_QC_FAIL`.
7. Singleton channel is squeezed, then cast to contiguous `uint8`; if the cast makes
   the image exact-uniform, it is `OUTPUT_QC_FAIL` again (e.g. float `0.5` → `0`).
8. Model identity and preprocessing must equal the selected artifact manifest entry;
   mismatch is `OUTPUT_INVALID`.
9. On success only, the watermark is applied and success provenance is built.

These are deterministic byte/array predicates. There is no learned, percentile,
histogram, distance, entropy, confidence, or OOD cut.

## 3. Abstention / typed-error behavior

`abstention_record()` emits one schema
(`qc_schema_version = "he-dapi-output-qc-v1"`) on every output abstention:

- `status="ABSTAINED"`, `reason`, `code`, `message`, `abstain=true`,
  `timestamp_utc` (Z-suffixed ISO-8601)
- `requested_direction`, `resolved_direction`
- `expected_model={model_id, model_sha256}`, `actual_model`, `unavailable_reason`
- `preprocessing`
- `qc_rule_sha256=None`, `qc_rule_status="UNFROZEN_DRAFT_NO_STATISTICAL_THRESHOLDS"`
- `input_sha256` (canonical direction-specific uint8 pixels) or
  `input_unavailable_reason` when hashing is impossible
- `output_sha256=None`, `output_pixels_returned=false`
- `research_use_limitation`, `escalation_route`

Surface behavior:

| Surface | Condition | Result |
|---|---|---|
| API `/translate` | `OutputQCError` | HTTP 422 with the record as `detail`; no image bytes |
| API `/translate` | typed structural/readiness error | HTTP 400/503 with `detail.code`, `detail.abstain`, identity fields where available (P0-4b) |
| Package `translate_with_provenance` / `translate` | `OutputQCError` | raises; returns no pixels |
| Package `translate_to_file` | `OutputQCError` / output-surface `ValueError` | removes target, writes only `<out>.abstention.json`, re-raises `OutputQCError` |
| WSI merge (constant/QC) | `OutputQCError` | `state="abstained"`, `status="ABSTAINED"`, `output_sha256=None`, `output_pixels_returned=false`, `abstention.json`; `output.png`/tiles removed |
| WSI tile (non-finite / wrong shape/dtype) | `WSIError("OUTPUT_INVALID")` | `state="failed"`, `status="ABSTAINED"`, typed `abstention.json`; invalid tile is never written and no `output.png` is produced. Valid cached tiles may remain for the documented resume path |

The constant-output tests forbid the watermark from running, confirming QC precedes
any pixel mutation. Package tests assert no `.png` is left behind. WSI tests assert
no `output.png` and no invalid pixels are exposed.

## 4. Provenance retained on success

Success (`add_provenance` → `encode_output`) keeps:

`label`, `output_kind`, `model_id`, `model_sha256`, `direction`, `preprocessing`,
`generated_utc`, `input_sha256`, `output_sha256`, `hash_scope`, `input_shape`,
`output_shape`, `schema_version`.

- **API**: PNG embeds this JSON under `he_dapi_provenance`; response headers expose
  `X-Direction`, `X-Model-Id`, `X-Model-SHA256`, `X-Input-SHA256`,
  `X-Output-SHA256`, `X-Generated-UTC`.
- **Package**: PNG `tEXt`/`iTXt` and TIFF tag 270/305 embed the same JSON;
  `translate_with_provenance()` returns `(pixels, provenance)`.
- **WSI**: `checkpoint.json`/status store the provenance and `output_file_sha256`;
  `/wsi/jobs/{id}/download` re-verifies the file hash and returns the same provenance
  as headers (`X-Direction`, `X-Model-Id`, `X-Model-SHA256`, `X-Input-SHA256`,
  `X-Output-SHA256`, `X-Generated-UTC`) plus the synthetic warning.

Identity and preprocessing mismatches are rejected before inference (package) or at
output validation (API/WSI), so unverified model objects cannot produce provenance.

## 5. No statistical/OOD threshold

No statistical threshold, OOD score, uncertainty estimate, calibration cut, or
model-quality verdict is introduced. The record explicitly carries
`qc_rule_sha256=None` and `qc_rule_status="UNFROZEN_DRAFT_NO_STATISTICAL_THRESHOLDS"`.
Exact-uniform and range/finite/shape checks are deterministic structural predicates,
not distributional tests. Passing them is not an OOD or quality claim.

## 6. Verification

Command (repo venv, address-space cap):

```bash
HE_DAPI_TEST_MEM_MB=3000 bash scripts/run_tests.sh -q \
  tests/test_output_qc.py tests/test_structural_qc.py \
  tests/test_output_provenance.py tests/test_wsi_worker.py
```

Result: **64 passed, 8 warnings in 4.93 s**. Per file: `test_output_qc.py` 21,
`test_structural_qc.py` 14, `test_output_provenance.py` 12, `test_wsi_worker.py` 17.
Measured max RSS **300,076 KiB (~293 MiB)**; wall 7.06 s.

Full fast suite:

```bash
HE_DAPI_TEST_MEM_MB=3000 bash scripts/run_tests.sh -q
```

Result: **241 passed, 1 skipped, 4 deselected, 9 warnings in 16.25 s**.
The 8 focused warnings are the existing FastAPI/Python 3.14 deprecation warnings.
All inference was replaced by synthetic stubs; no checkpoint was loaded.

## 7. Key file SHA-256

| File | SHA-256 |
|---|---|
| `src/backend/main.py` | `52532635757e6fb444364b4dd661ec0bdcd7d92070468f7c0c3d4f9022e4fe76` |
| `src/backend/wsi_worker.py` | `98c74be49d7aa614db81ace5bceae13aa77960a5b55a6ef6001f3bea756e0c49` |
| `packages/he-dapi/src/he_dapi/translate.py` | `937e02e79ab7a9d6496513e20a282828cae1b9e5dcf7f9b23906f2cd7ac38941` |
| `packages/he-dapi/src/he_dapi/model.py` | `4f25ef8202973c88450c27ed749ff4b8fa0ac28be0e9f0295f44c8592783ef03` |
| `packages/he-dapi/src/he_dapi/cli.py` | `a9e1510fcc4a6f59af1b1f36c56c661e81a4326a6d82f8dd138f3031772d743b` |
| `packages/he-dapi/src/he_dapi_release/provenance.py` | `0113529879a1a60476893e569e3b8845c812b457d4391ebc53cc44d57bce2a2a` |
| `tests/test_output_qc.py` | `e1b2553c05e294b0b1053918ee23b1b8521cbf84964b1d69d59603093d890c47` |
| `tests/test_structural_qc.py` | `75d5019435aa9faefde6f9a772f9c1a19a890da68d0f06c5bdee3f2a2df23073` |
| `tests/test_output_provenance.py` | `731d4f491868e6a92ba374f7d3312ed5083b2d18eaf3f5492b3610320bfbf309` |
| `tests/test_wsi_worker.py` | `e969175fd65da3de0bd4a83548e2e750c329748ee8c97d35b493c2da76355f4d` |

Code-bundle SHA-256 (sorted `relative_path + NUL + bytes + NUL`):
`e4a2f1d90b7c93da725d0b103c78a99cbb1bbf7134cc29d6b244b4f1a0e0c01f`.

## 8. Remaining gaps (bounded, non-blocking)

- `qc_rule_sha256` is intentionally `None`; no frozen QC rule manifest exists yet.
  This is deliberate for P0-4c, which forbids inventing thresholds.
- P0-4c covers **output** abstention records. Input-side structural errors
  (`BLANK_INPUT`, `EMPTY_UPLOAD`, `INVALID_IMAGE`, `PATCH_TOO_SMALL`,
  `DIRECTION_AMBIGUOUS`) are P0-4b and may carry `input_unavailable_reason` instead
  of an input hash; they are not output-QC records.
- WSI non-`OutputQCError` failures retain the checkpoint and already-valid cached
  tiles so the documented `resume()` path works. The invalid tile itself is never
  persisted and no downloadable output exists. This is scratch retention, not
  released pixels.
- Verification is local CPU with synthetic stubs only; no real checkpoint,
  end-to-end model quality, or statistical-OOD evidence is claimed.
