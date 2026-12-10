# S3-037 / D-A-R result — INCONCLUSIVE (interrupted technical stop)

Finalized: 2026-12-07T13:25:04.345881+00:00  
Decision: **INCONCLUSIVE — interruption cause UNKNOWN; not SUPPORT and not SCREEN_FAIL**  
Completed: **9/63 rows** (`0,10,...,80`); no partial-row metric is extrapolated.

## Stop and process evidence

- Last completed event: row 80 at `2026-12-07T13:16:20.941242+00:00` (`execution_20261205.jsonl` line 526).
- Last JSONL event: `rss_target_exceeded` at `2026-12-07T13:16:55.267321+00:00`, elapsed `2633.914493753022 s`, RSS `802.40234375 MiB` (line 538). This is a target warning, not a hard stop.
- Row 90 detector later produced an atomic cache and GNU-time `Exit status: 0` (30.40 s, maximum RSS `902.867188 MiB`), but the parent never logged its `process_exit`; no row-90 decode or row-result exists. Row 90 is therefore **audit-only, not completed**.
- No `technical_stop`, `process_stop`, RSS kill, row timeout, wall timeout, or parent interruption record exists. External supervisor time is empty, so exit status, signal, and true total runtime are **UNKNOWN**. The cause is not inferred.
- Final per-image/GT JSONL and launcher sidecar are absent. The nine-row per-image and partial GT `.tmp` files remain unchanged and audit-only. Existing execution/resource logs were not appended or edited during finalization.

## Scientific readouts

Aggregate control parity: **N/A** (9/63; never aggregated). Oracle micro F1: **N/A**. Default-FN pre-NMS recovery: **N/A**. Default/oracle micro and location F1, count error, density r, split, merge, mean p99, blank rate, per-source-group results, and grouped bootstrap CIs: **N/A**. The support rule was not evaluated. Completed-row parity flags and partial values are not substitutes for these missing aggregate readouts.

## Resource trace

Recorded trace through the last JSONL event: **2633.914494 s**; actual exit runtime **UNKNOWN**. Recorded job-tree peak: **978.101562 MiB** (<1024 MiB hard stop); maximum recorded worker peak: **924.003906 MiB**. Longest completed row: **997.598993 s** (<1200 s). These observations do not establish why interruption occurred.

## Original-artifact verification

All six pinned original D-A artifacts match their frozen SHA-256 values; none was modified:

| Artifact | SHA-256 |
|---|---|
| `scripts/research/s2_oracle_decode.py` | `d39b71fd5bc70c9c4170c9d34bef4b234f81ec5a52abaf76aa8fe46d9d46bed3` |
| `docs/research/s2_diag/eval/da/cache/row_000000.npz` | `29309a2ec6c21dc8c9327474c0714b918f4fb13887b29d1fdc38350012fcdcff` |
| `docs/research/s2_diag/eval/da/PREP.md` | `f31fa5ac9cfb3b9cc91673ba5bbcf5ff55518317f3d3b29e4e90115bb30d22b6` |
| `docs/research/s2_diag/eval/da/ORACLE_DECODE_RESULT.md` | `c40cf24e289dd040537b641f0f6213dcd76b5fdf6e95d5037ab27b2186f789a7` |
| `docs/research/s2_diag/eval/da/oracle_decode_20261130_per_image.jsonl.tmp` | `e5d4e3041da53faa40a9170ea4b34b9e6a40fde3f51b29d5bd170834bee02b8d` |
| `docs/research/s2_diag/eval/da/oracle_decode_20261130_gt_objects.jsonl.tmp` | `b869fa6a1124acfe8daf1d690c9e2513aca4789d5ac74d9d131cad489d0b4b36` |

## Immutable result and audit inventory

- Result: `docs/research/s4/forward/dar/oracle_decode_20261205.json` SHA-256 `004da7c1b06459e61d15020544e971071c2792116256036b349da0f11b3191d4`.
- Execution trace: `docs/research/s4/forward/dar/execution_20261205.jsonl` SHA-256 `3c22d458b6ef7d9441ffa654988b1ef9ef205c509f156a1583915b059318f1a9`.
- Nine-row audit trace: `docs/research/s4/forward/dar/oracle_decode_20261205_per_image.jsonl.tmp` SHA-256 `1c98ef9ce3ac66e0c654fdcfb7f283d2e807d28cb2df8ed474e618aeb490751b`.
- Partial GT audit trace: `docs/research/s4/forward/dar/oracle_decode_20261205_gt_objects.jsonl.tmp` SHA-256 `d5ee050bb87d4bc295a964a9361f883f52c3fb3fcbeb0d411706b63b27116ad7`.
- Empty supervisor time: `docs/research/s4/forward/dar/supervisor_20261205.time` SHA-256 `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`.
- Row-90 detector time: `docs/research/s4/forward/dar/processes_20261205/row_000090_detector.time` SHA-256 `20ef23a0a87d54affd4bbb5eda52cfa4200d4d706467aa2774e70ca23cfe4654`; cache SHA-256 `336c59d49dd0404702b52075909181398940fbaaafa0bc0ae4c55166847e05f5` (audit-only).
- The result JSON inventories every cache, generated cache, row result, process log, staging file, manifest, and input hash. `docs/research/s4/forward/dar/oracle_decode_20261205.SHA256SUMS` records every run output/audit artifact, this report, recovery code, and original stopped artifacts.

No resume, overwrite, altered retry, second scientific run, model/detector/decode invocation, GPU/Kaggle/network/test945 access, shared-ledger edit, or git action occurred. H-A remains unresolved and this D-A-R implementation branch is closed. Independent reverse R1 is eligible only under its own pre-registered sequential owner approval, LIVE_STATE command, fresh SAFE host review, and no-heavy-job requirement; it was not launched here.
