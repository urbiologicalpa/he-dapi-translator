# S3-037 / D-A-R preparation — separate-process frozen oracle diagnostic

Date: 2026-12-05 UTC  
Status: **PREPARED AND STATICALLY/SYNTHETICALLY VERIFIED; NOT EXECUTED**  
Protocol: `docs/research/s4/research/BIDIRECTIONAL_RESEARCH_PLAN.md` §4 and Appendix A.  
Original D-A science rule SHA-256: `88805b0e692092b25dc1d0ce2406b35a1b111450a61ad5c66d6f2abaf85ba2b6` (unchanged).  
D-A-R implementation rule SHA-256: `759b9daaa024c3d6a576e07dd382f63ce288fbd9f44bfb6e3bb268b9b8bc4d51` (verified from the canonical line).

## 1. Prepared implementation and immutable science

| Artifact | SHA-256 |
|---|---|
| `scripts/research/s4_dar.py` | `9254f84b7e60874a02d6d1c8c23bdef311aa5d88c8f8f3e88358a18d4173b8d5` |
| `scripts/research/s4_dar.sh` | `f6b4a52335b018dc2f6e0b3f2950009f800e51c98e836d0d3fb3d25326fe17d1` |

The frozen protocol remains registered val1024 rows `0,10,...,620` (`n=63`), M2-CAL e5 checkpoint SHA `0d0d5e81bb712bf3d9d07e9325a0680789916f6b5b75520e461bf3f63af4a82b`, H5 SHA `2f339c4cf2d17d3bd349492acd6bbd719a353a293191f15e93cd341cf762443a`, eval63 prior SHA `0f44524c74dbf88d5c0db65aab0d5285b05d1d21e9003f2cb0e6d33758d7b6eb`, StarDist `2D_versatile_fluo`, generated probability `0.5`, NMS `0.3`, frozen GT probability `0.479071463157368`, and Hungarian IoU `>=0.5`. No scientific option is exposed. Support still requires aggregate control parity **and both** oracle micro F1 `>=0.32558310827399956` and default-FN pre-NMS candidate recovery `>=0.5`; otherwise a scientifically complete parity-passing run is `SCREEN_FAIL`. Every technical/resource/parity stop is `INCONCLUSIVE`. This remains a diagnostic upper bound, not a gate result or deployable decoder.

For each row, three sequential process groups are used: generator-only (except reused row 0), detector-only, then decode/metrics-only. Each worker exits and is reaped before the next starts. Only the detector constructs StarDist/TensorFlow; only the generator loads the checkpoint; decode constructs neither. Atomic generated NPZ, atomic final row NPZ, and atomic per-row decode JSON are streamed to dated locations. The parent never accumulates image rows: final aggregates, per-source readouts, and 2,000 grouped bootstraps (seed `20261102`) use streamed sufficient statistics. Default raw/NMS labels, retained points, probabilities, and polygon coordinates must exactly match canonical `predict_instances` on every row. Aggregate default F1/precision/recall, count error, density r, split, and merge must match the frozen e5/p0.5 control within `1e-12` relative and absolute tolerance.

## 2. Original stopped artifacts and cache reuse

The stopped D-A files remain read-only inputs and are hash-checked before execution and again before any final result:

| Original artifact | SHA-256 |
|---|---|
| `scripts/research/s2_oracle_decode.py` | `d39b71fd5bc70c9c4170c9d34bef4b234f81ec5a52abaf76aa8fe46d9d46bed3` |
| `docs/research/s2_diag/eval/da/cache/row_000000.npz` | `29309a2ec6c21dc8c9327474c0714b918f4fb13887b29d1fdc38350012fcdcff` |
| `docs/research/s2_diag/eval/da/PREP.md` | `f31fa5ac9cfb3b9cc91673ba5bbcf5ff55518317f3d3b29e4e90115bb30d22b6` |
| `docs/research/s2_diag/eval/da/ORACLE_DECODE_RESULT.md` | `c40cf24e289dd040537b641f0f6213dcd76b5fdf6e95d5037ab27b2186f789a7` |
| `docs/research/s2_diag/eval/da/oracle_decode_20261130_per_image.jsonl.tmp` | `e5d4e3041da53faa40a9170ea4b34b9e6a40fde3f51b29d5bd170834bee02b8d` |
| `docs/research/s2_diag/eval/da/oracle_decode_20261130_gt_objects.jsonl.tmp` | `b869fa6a1124acfe8daf1d690c9e2513aca4789d5ac74d9d131cad489d0b4b36` |

**Reuse:** only original `row_000000.npz` is eligible. Preparation verified its file SHA, exact NPZ member set, and original science metadata without reading its image arrays. Execution additionally validates every array's shape, dtype/count, and content SHA before the detector reuses it. Row 0 skips generation but still runs isolated detector canonical-parity and isolated decode. Its original generated/GT/raw arrays and science metadata are retained in the new dated cache with added implementation SHA, implementation-rule SHA, origin, and source-cache SHA fields. The old `.tmp` JSONL traces are audit-only and are never aggregated. Any other old NPZ, foreign member, metadata/content mismatch, or changed stopped artifact is a technical stop.

**Resume:** none. The launcher and executable refuse an existing final/staging result, manifest, event log, cache directory, process directory, or supervisor-time artifact. New caches are reusable only inside the single invocation that created them. An interrupted invocation ends with an immutable dated `INCONCLUSIVE` result when possible; its caches/traces are preserved for audit and cannot be resumed, mixed, renamed, or overwritten. There is no altered-parameter retry.

## 3. Exact later execution command (do not run during preparation)

After P0-2 has completed, the exact command/log/resource entry has been added to `docs/LIVE_STATE.md` by the authorized run owner, no other heavy job is active, and the operator is ready to honor the single <=12 h window, run exactly:

```bash
bash scripts/research/s4_dar.sh --execute
```

The launcher refuses prior outputs, runs `bash scripts/crash_guard.sh --preflight`, sets CPU-only/offline/one-thread environments, and invokes the pinned eval interpreter under `/usr/bin/time -v`. The Python parent independently requires MemAvailable `>=800 MiB`, SwapFree `>=300 MiB`, no concurrent Python training/P0-2/D-A-R execution, all pinned hashes, and local-only StarDist resources. No network fallback, GPU, Kaggle operation, training, `test945`, promotion, claim, ledger, shared-source, or git action is part of the command.

## 4. Resource supervision and fixed stop

- Hard job-tree RSS is `<=1024 MiB` (target `<=768 MiB`). The lightweight parent sums `/proc` RSS for itself, GNU time, the active worker, its process group, and descendants every 1 s. It kills the active worker tree above 1024 MiB while leaving GNU time to reap/report when possible. After every worker, GNU-time maximum RSS plus live parent RSS is also checked, closing the polling-gap failure mode.
- The complete generator/detector/decode row sequence has a `20 min` budget; the parent has a `12 h` total wall budget. Time and memory stops kill the active group, preserve logs/caches, and produce `INCONCLUSIVE`, never `SCREEN_FAIL`.
- Every worker has a dated stdout/stderr log and `/usr/bin/time -v` file. The parent writes an execution/resource JSONL and records job-tree peak and runtime. The external supervisor time log receives a separate dated SHA-256 sidecar.
- Stop after the first fixed 63-row result or on any hash/protocol/cache/control/parity/malformed-array/incomplete-row/output-exists/concurrent-job/worker exception, host-resource risk, row/wall timeout, or RSS stop. Existing result JSON is never edited. There is no resume, extension, sweep, checkpoint/seed shopping, or second scientific run.

## 5. New dated outputs only

All execution outputs are under `docs/research/s4/forward/dar/`:

- `oracle_decode_20261205.json`: fixed decision or technical stop, control parity, default/oracle micro and location F1, count error, density r, split, merge, mean p99, blank rate, per-source-group readouts, grouped bootstrap CIs, input/code/cache/process/resource hashes.
- `oracle_decode_20261205_per_image.jsonl` and `_gt_objects.jsonl`: atomically promoted only after all 63 rows; incomplete `.tmp` traces remain audit-only.
- `oracle_decode_20261205.SHA256SUMS`: result, JSONL, manifest, execution log, code, row results, caches, and per-process logs.
- `run_manifest_20261205.json`, `execution_20261205.jsonl`, `cache_20261205/`, `generated_20261205/`, `row_results_20261205/`, and `processes_20261205/`.
- `supervisor_20261205.time` and `supervisor_20261205.time.sha256` from the external launcher.

No original D-A result, cache, or stopped trace is an output target.

## 6. Verification completed and readiness

Completed without model loading or registered-patch array reads:

1. Python `compile(...)` syntax check: **PASS**; `bash -n scripts/research/s4_dar.sh`: **PASS**.
2. `PYTHONPATH=. PYTHONDONTWRITEBYTECODE=1 CUDA_VISIBLE_DEVICES="" OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 TF_NUM_INTRAOP_THREADS=1 TF_NUM_INTEROP_THREADS=1 /home/bikash/.venvs/he-dapi-eval/bin/python scripts/research/s4_dar.py --self-test`: **PASS, 11 checks**, with `registered_patches_loaded=0` and `models_loaded=0`. Coverage includes both canonical rule hashes, original-science identity, worker import isolation, sealed-test path exclusion, atomic synthetic NPZ, no-overwrite/no-resume, successful GNU-time supervision, synthetic grandchild row/wall/RSS kills, streamed aggregate parity, and grouped-bootstrap parity with the frozen implementation.
3. The same interpreter with `--verify-only`: **PASS** for all pinned input/stopped-artifact hashes, exact val63 rows, local detector resources, H5 shapes, provenance/control identity, and original row-0 file/metadata. Status was `INPUT_HASHES_VERIFIED_SHALLOW_NO_PATCH_OR_MODEL_LOAD`; deep array validation was deliberately deferred to execution. All execution outputs were absent.

**Readiness:** implementation preparation is ready for host-safety review. Execution remains blocked until P0-2 completes, the exact command and output/log paths are recorded in `docs/LIVE_STATE.md`, the launcher obtains a fresh `SAFE` preflight, and no other heavy job is active. The owner's later <=12 h CPU approval is recorded, but no full patch, model load, or 63-row diagnostic was executed by this preparation.
