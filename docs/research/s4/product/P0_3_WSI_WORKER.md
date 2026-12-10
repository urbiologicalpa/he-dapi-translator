# S3-047 / P0-3 — bounded, resumable WSI worker foundation

Date: 2026-12-08 UTC  
Status: **SYNTHETIC WORKER/CONTRACT PASS; WSI DISABLED BY DEFAULT; REAL-WSI VALIDATION NOT PERFORMED**

## 1. Scope and identity

- Preserve the selected forward/reverse artifacts and preprocessing. Manifest
  SHA-256 remains `3649bab71a45cfc77ff3e9a7bdd146eeeda69365c7f00620d097b6246be9727f`;
  checkpoint SHAs remain `849697d7…f8891a` and `8d275c83…f802c` in full in the
  manifest. `src/models/infer.py` remains frozen at
  `937b673602c3b061caa27ad473536194bf68b31be0eb62c305b611e802b9acb0`.
- Add a fail-closed background job foundation, not a claim of SVS/OME-TIFF
  support, WSI quality, throughput, or latency.
- No real slide/OME-TIFF inference, model/checkpoint load, network, GPU/Kaggle,
  test945, publish, deploy, production, shared-ledger, or git action.

Three-file code-bundle SHA-256:
`b17843dff449193eb10380bad147885fd59580f825bc1d996de212e47e39b16a`.
The bundle uses sorted `relative_path + NUL + file_bytes + NUL` records.

## 2. Implemented controls

### Disabled/opt-in API

All WSI routes return truthful HTTP 501 `WSI_DISABLED` unless
`HE_DAPI_WSI_ENABLED=1` is explicitly set. No directory/job is created by the
disabled route. Enablement is configuration-only and no production enablement
was performed. With explicit opt-in:

- `POST /translate/wsi` accepts an explicit direction and bounded PNG fixture,
  verifies the selected model, and returns 202 plus a persistent UUID job ID.
- `GET /wsi/jobs/{id}`, `POST /wsi/jobs/{id}/resume`, and
  `POST /wsi/jobs/{id}/cancel` expose persistent lifecycle state.
- `GET /wsi/jobs/{id}/download` serves only completed PNG output after checking
  its final file SHA; response headers reuse the embedded P0-4a identity.
- SVS, TIFF/OME-TIFF, and other containers fail closed
  `REAL_WSI_LOADER_UNAVAILABLE`; there is no full-frame or zero-fill fallback.

### Persistent jobs and checkpoints

Each job has `input.npy`, `status.json`, `checkpoint.json`, per-tile `.npy`
files, and final `output.png` under the configured job root. JSON, input, tile,
and output writes use temporary files, flush/fsync, and atomic `os.replace`.

The checkpoint binds input hash/shape, direction, exact model ID/SHA/
preprocessing, tile positions/size/stride, next tile, per-tile SHAs, and original
wall deadline. Resume verifies the input and every cached tile before reuse;
tampering stops before inference. Completed output has a separate file SHA and
is not downloadable while queued/running/failed/canceled.

Cancellation is persistent (`cancel_requested` -> `canceled`) and removes
partial tile/output scratch; canceled jobs cannot resume. Generic/tile failures
remove temporary/partial output but retain verified tile caches for explicit
resume. Success removes tile scratch after final status/provenance is committed.

### Bounds and tiling

Default disabled-worker limits, configurable only when explicitly enabled:

| Control | Default |
|---|---|
| Input bytes / decoded pixels | 64 MiB / 16 MP |
| Final output bytes | 128 MiB |
| Tile-cache scratch bytes | 512 MiB |
| Estimated merge working set | 128 MiB |
| Worker concurrency / queued jobs | 1 / 2 per manager instance |
| Per-job wall deadline | 3600 s, fixed at submission and retained on resume |

Submission estimates output, tile-cache, merge, and free-disk requirements before
starting a job. Excess pixel/output/scratch/merge/input limits, full queue, and
insufficient free disk fail closed. Encoded output is checked again before write.
The wall deadline is checked while queued, before every tile, and before merge.

The worker reuses the existing padded tile extraction and uses uniform overlap
averaging. It verifies complete coverage independently, rejects invalid tile
shape/dtype instead of resizing, and crops ragged edges back to the exact input
shape. Tiny 3x5, 17x19, and 33x35 fixtures demonstrate full coverage and exact
seam-free inversion; worker fixtures are 32x48 with ragged 16-pixel tiles.

Final forward output is HxW DAPI and reverse is HxWx3 H&E-like visualization.
Both use the selected identity and P0-4a UTC/input/output provenance plus visible
`SYNTHETIC — RESEARCH USE ONLY` pixels in the final PNG.

## 3. Behavior matrix

| Case | Result | Evidence |
|---|---|---|
| Default submit/status route | 501 `WSI_DISABLED` | No worker/job initialization |
| Explicitly enabled valid PNG | 202 job ID; background completion | Opt-in API test plus hash-checked download |
| SVS/TIFF/OME-TIFF input | 501/unavailable; no zero-fill | TIFF fixture rejection |
| Ragged/small/overlap tiles | Exact complete coverage; no seams in tested pure transforms | Three tiny shapes plus worker top-region comparisons |
| Resume after third-tile failure | First two verified tiles reused; remaining tiles processed | New worker instance completes; no duplicate cached calls |
| Tampered cached tile | `WSI_CHECKPOINT_INVALID`; inference not called | Hash mismatch test |
| Cancellation | Partial tiles removed; output absent; resume rejected | Blocking fixture released after cancel request |
| Full queue / expired deadline | `WSI_QUEUE_FULL` / `WSI_DEADLINE_EXCEEDED`; no final output | Failure-injection tests |
| Pixel/scratch/merge/output/free-disk guards | Typed failure before job creation or finalization | Parameterized budget tests |
| Wrong direction/model SHA | `WSI_MODEL_IDENTITY_MISMATCH` | No job execution |
| Successful final output | Selected identity/preprocessing, watermark, UTC and pixel hashes | Both directions; tile scratch removed |
| Real WSI quality/latency | **NOT TESTED / NOT CLAIMED** | No real slides, checkpoints, or models used |

## 4. Exact focused verification

```bash
/usr/bin/time -v env PYTHONDONTWRITEBYTECODE=1 PYTHONHASHSEED=0 \
  CUDA_VISIBLE_DEVICES= OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 \
  PYTHONPATH=.:packages/he-dapi/src:packages/napari-he-dapi/src \
  TMPDIR=/tmp/opencode .venv/bin/python -m pytest -q -p no:cacheprovider \
  tests/test_wsi_worker.py tests/test_structural_qc.py \
  tests/test_output_provenance.py tests/test_release_manifest.py \
  tests/test_reverse_preprocessing_parity.py tests/test_direction_router.py \
  tests/test_infer_direction.py packages/he-dapi/tests/test_he_dapi.py \
  packages/napari-he-dapi/tests/test_manifest.py \
  -k 'not real_manifest_artifacts and not reverse_infer_uses_unet_checkpoint and not unified_checkpoint_routes_both_directions and not build_model_forward and not translate_synthetic and not widget_importable'
```

Final result: exit `0`; **79 passed, 7 deselected, 8 warnings in 6.44 s**.
Measured wall 8.48 s; maximum RSS **351,124 KiB (342.89 MiB)**, below 512 MiB.
The standalone WSI file also passed **17 tests**. Warnings are the existing
FastAPI/Python 3.14 deprecation, repeated by WSI route registration. No slide,
model, or checkpoint was loaded; all tile functions are deterministic array
transforms or failure-injection stubs. No latency benchmark was performed.

## 5. Changed files and SHA-256

| File | SHA-256 |
|---|---|
| `src/backend/wsi_worker.py` | `7ddde58169f514d55ee68fa3835cdb30133bbef9cb94d511d73f678a1af8c1e8` |
| `src/backend/main.py` | `ada84b5a52a2db49661006bf373ff8c3f81c649719a29bc366bc18df1a39680d` |
| `tests/test_wsi_worker.py` | `e969175fd65da3de0bd4a83548e2e750c329748ee8c97d35b493c2da76355f4d` |

No frontend, package, manifest, checkpoint, production, or shared-ledger file
was changed by this task.

## 6. Separate real-WSI worker/UAT resource decision required

This host remains ineligible for real WSI. Before any real SVS/OME-TIFF job, the
owner must provision and approve a separately resourced worker and a fixed UAT
envelope. The following remain blockers, not implied by the synthetic pass:

1. Robust native-level SVS/OME-TIFF readers that error rather than zero-fill;
   exact input SHA/dimensions/levels/backend and bounded region reads.
2. Process isolation and hard wall/RSS enforcement. The current thread deadline
   is cooperative between tile calls and cannot kill an in-flight model call.
3. Cross-process scheduler leases/concurrency and recovery. Current queue and
   semaphore bounds are per manager instance; atomic files do not by themselves
   make multiple managers safe on one job root.
4. Streaming very-large merge/scratch/output implementation with measured disk
   budgets, pyramidal OME-TIFF/DZI output, and actual viewer tile requests. The
   current final artifact is bounded PNG and merge working sets are rejected
   above configured limits.
5. Both-direction, both-format UAT with native coverage/ragged/seam assertions,
   exact artifact/input/output/provenance SHAs, peak RSS, scratch/final disk,
   latency/throughput, deadline/cancel/failure injection, and rollback evidence.
6. Separate OOD/abstention, human, model-quality, staging/production, H1/H4/H5,
   and test945 decisions remain unchanged. No production enablement or real-WSI
   release claim is made.
