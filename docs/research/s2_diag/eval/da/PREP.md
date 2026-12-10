# S3-023 / D-A preparation — frozen pre-NMS oracle diagnostic

Date: 2026-11-30 UTC  
Status: **PREPARED; full 63-patch diagnostic NOT executed**  
Implementation: `scripts/research/s2_oracle_decode.py`  
Protocol source: `docs/research/s2_diag/research/HYPOTHESIS_MATRIX.md` §5; rule SHA-256 `88805b0e692092b25dc1d0ce2406b35a1b111450a61ad5c66d6f2abaf85ba2b6`.

## Frozen scope and verified inputs

CPU only, registered val1024 rows `0,10,...,620` (63), StarDist `2D_versatile_fluo`, generated-DAPI probability `0.5`, NMS `0.3`, frozen GT defaults probability `0.479071463157368` and NMS `0.3`, Hungarian IoU `>=0.5`. No threshold, checkpoint, split, detector, or matching option is exposed. Oracle output is diagnostic only and never a gate result. `test945` is not read.

`--verify-only` completed without loading either model and verified:

| Input | SHA-256 |
|---|---|
| M2-CAL e5 checkpoint | `0d0d5e81bb712bf3d9d07e9325a0680789916f6b5b75520e461bf3f63af4a82b` |
| registered val1024 H5 | `2f339c4cf2d17d3bd349492acd6bbd719a353a293191f15e93cd341cf762443a` |
| registered eval63 H&E-prior H5 | `0f44524c74dbf88d5c0db65aab0d5285b05d1d21e9003f2cb0e6d33758d7b6eb` |
| `threshold_diagnosis.json` control | `145c11ae2b4075073dc6963b9bfc6dc1fc61d06a3ea406d82a8da70a7fbabe29` |
| `m2_e5_fullprior_val1024.json` control | `66b40ed26c4fc104055ea0553656960a2259713e702718e2387f76cfc08a0871` |
| frozen evaluator source | `4314a12f3f1e0d9b598e64691876b6f74200295578ea8538e8f46ddce95e3592` |

The default per-image control SHA-256 is `57f9ddeb3855ecd8340f0bf33cdd3cf92a2d29bc80d6c72707fc5d4fec40714e`. Local StarDist config/weights/thresholds were also found and hashed by the verifier; their hashes are recorded in the run JSON. The StarDist constructor uses this local directory directly, so no network fallback is permitted.

## Cache determination and regeneration requirement

No generated-image arrays or raw pre-NMS candidate arrays are cached in the repository, M2-CAL output directory, or `/tmp/opencode`; the new D-A cache contains **0 rows**. Existing per-image JSONL contains prediction SHA-256 values, not images, and existing result JSONs contain metrics only. Therefore the first full run must regenerate generated images and raw candidates from the pinned checkpoint/H5/prior.

Each row is cached as an atomic compressed NPZ containing generated uint8 DAPI, frozen GT labels, and raw candidate points/probabilities/distances. Cache metadata binds the row, rule, script, checkpoint, H5, prior, generated-image hash, raw-array hash, GT-label hash, probability, and NMS. A fully validated row cache may be reused; a missing row is regenerated only from the same pinned inputs. A malformed, partial, foreign, or hash-mismatched cache is a technical stop, never silently mixed with regenerated data. Cache and metric-artifact hashes are persisted.

## Exact full-run command (do not run during preparation)

```bash
PYTHONPATH=. PYTHONDONTWRITEBYTECODE=1 CUDA_VISIBLE_DEVICES="" OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 TF_NUM_INTRAOP_THREADS=1 TF_NUM_INTEROP_THREADS=1 /usr/bin/time -v /home/bikash/.venvs/he-dapi-eval/bin/python scripts/research/s2_oracle_decode.py --execute
```

Static syntax and `--help` checks passed. `--verify-only` reported `INPUT_HASHES_VERIFIED`, the exact 63 rows, and `cache_npz_rows: 0`. No model was loaded and no patch was run.

## Output paths (new files only)

- `docs/research/s2_diag/eval/da/oracle_decode_20261130.json` — decision, control parity, default/oracle aggregates, per-source-group readouts, grouped bootstrap CIs, input/resource/artifact hashes.
- `docs/research/s2_diag/eval/da/oracle_decode_20261130_per_image.jsonl` — raw/final counts, default and oracle TP/FP/FN, instance areas, prediction/raw/GT/cache hashes, p99 and blank readouts.
- `docs/research/s2_diag/eval/da/oracle_decode_20261130_gt_objects.jsonl` — every GT object's default/oracle match, FN status, area, and all pre-NMS candidate matches at IoU `>=0.5` with candidate probability/area/IoU/selection.
- `docs/research/s2_diag/eval/da/oracle_decode_20261130.SHA256SUMS` — result, per-image, GT-object, and script hashes.
- `docs/research/s2_diag/eval/da/cache/row_000000.npz` through `row_000620.npz` at stride 10 — validated generated/raw/GT arrays.

The script refuses to overwrite any final result artifact. Result JSONs remain immutable; any later correction requires a new dated file.

## Control-parity method

1. Regenerated generated-DAPI bytes must equal the pinned default-point per-image `prediction_sha256` on every row; frozen GT object counts must also match.
2. Default NMS is run on the exact raw arrays supplied to the oracle. A separate canonical `predict_instances(prob_thresh=0.5, nms_thresh=0.3)` call must reproduce labels, retained points, probabilities, and polygon coordinates exactly on every row.
3. Default micro F1/precision/recall, mean relative count error, density Pearson r, split, and merge must reproduce `threshold_diagnosis.json` e5/p0.5 within `1e-12` relative and absolute tolerance. Failure makes D-A `INCONCLUSIVE`.
4. The oracle performs Hungarian GT/raw-candidate assignment at IoU `>=0.5`, retains only accepted raw candidates, renders them with standard StarDist polygon rendering, and recomputes Hungarian final-instance metrics. It cannot introduce a candidate absent from the control raw set.
5. Readouts include micro and location F1, count error, density r, split, merge, mean p99, blank rate, per-source-group F1/readouts, and 2,000 source-group bootstrap CIs (seed `20261102`).

Support requires **both** oracle micro F1 `>=0.32558310827399956` **and** a default-FN pre-NMS candidate recovery fraction `>=0.5`. With control parity, otherwise the result is `SCREEN_FAIL`; technical/parity/resource failure is `INCONCLUSIVE`, not a scientific negative.

## Resources and stop conditions

- Owner-supplied preflight: SAFE, SwapFree 2048 MB, MemAvailable approximately 1350 MB. The executable rechecks MemAvailable `>=800 MB` and SwapFree `>=200 MB` before model load.
- Expected peak RSS: **UNKNOWN** without execution. Target `<=768 MiB`; hard stop `>1 GiB`, checked before load and after every row.
- Expected runtime: **UNKNOWN** without execution. No timing estimate is inferred from the aggregate-only control.
- Stop on any input/rule/protocol hash mismatch, missing local detector resource, network requirement, cache mismatch, generated/GT control mismatch, raw/default parity failure, invalid shapes/dtypes, incomplete 63 rows, existing final output, or unexpected exception.
- Stop at the RSS hard stop or other resource-limit risk. A resource/technical stop is `INCONCLUSIVE`; do not relabel it `SCREEN_FAIL`.
- Stop after the first complete fixed result or technical stop. No retries that alter scientific parameters, no threshold/NMS grid, checkpoint/seed shopping, training, GPU, Kaggle, network, `test945`, promotion, or git mutation.
