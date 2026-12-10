# S3-023 / D-A oracle decode result — INCONCLUSIVE (resource stop)

Date: 2026-11-30 UTC  
Decision: **INCONCLUSIVE — RSS hard stop; not SCREEN_FAIL and not SUPPORT**  
Progress: **1/63 registered rows completed; no aggregate result was produced**  
Oracle status: diagnostic only; no gate result, checkpoint selection, promotion, or deployable decoder.

## Exact command

```bash
PYTHONPATH=. PYTHONDONTWRITEBYTECODE=1 CUDA_VISIBLE_DEVICES="" OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 TF_NUM_INTRAOP_THREADS=1 TF_NUM_INTEROP_THREADS=1 /usr/bin/time -v /home/bikash/.venvs/he-dapi-eval/bin/python scripts/research/s2_oracle_decode.py --execute
```

The approved command was executed once with the documented script SHA-256 `d39b71fd5bc70c9c4170c9d34bef4b234f81ec5a52abaf76aa8fe46d9d46bed3`. No scientific parameter, threshold, checkpoint, cache rule, or input was changed. There was no second run, GPU, Kaggle, network, `test945`, shared-ledger edit, or git operation.

## Stop, runtime, and resources

- Row 0 completed and its atomic cache was written. Immediately afterward, the executable's resource check stopped the run: current RSS **868.0 MiB**, peak RSS **1285.9 MiB**, exceeding the frozen **1 GiB** hard stop.
- `/usr/bin/time -v` independently reported maximum RSS **1,316,780 kB** (approximately **1285.9 MiB**), elapsed wall time **9:57.41** (**597.41 s**), exit status **2**, and **0 swaps**.
- This is a technical/resource stop under the pre-registered rule. It is not evidence for or against decoder-recoverable loss.

## Control parity and readout availability

Row 0 passed generated-image and GT-count control checks, and its raw-candidate/default-NMS decode matched the separate canonical `predict_instances` call for labels, retained points, probabilities, and polygon coordinates. **Aggregate control parity was not reached**, so reproduction of the frozen e5/p0.5 control metrics is `UNKNOWN`.

No final immutable result JSON exists. Consequently, the 63-patch oracle micro F1, default-FN pre-NMS recovery fraction, grouped bootstrap CIs, per-source readouts, and final support-rule evaluation are all **N/A**, not zero.

The incomplete row-0 JSONL trace is retained unchanged for audit only and is not a D-A result: 11,587 raw candidates; default 680 predictions / 86 TP / 594 FP / 274 FN; oracle 107 predictions / 107 TP / 0 FP / 253 FN; 22 of 274 default FN GT objects had a pre-NMS candidate at IoU `>=0.5`. Row-0-only F1 values (default `0.16538461538461535`, oracle `0.45824411134903636`) and recovery fraction (`0.08029197080291971`) must not be extrapolated or used for the decision.

## Artifacts and SHA-256

| Artifact | SHA-256 / status |
|---|---|
| `scripts/research/s2_oracle_decode.py` | `d39b71fd5bc70c9c4170c9d34bef4b234f81ec5a52abaf76aa8fe46d9d46bed3` |
| `docs/research/s2_diag/eval/da/PREP.md` | `f31fa5ac9cfb3b9cc91673ba5bbcf5ff55518317f3d3b29e4e90115bb30d22b6` |
| `docs/research/s2_diag/eval/da/cache/row_000000.npz` | `29309a2ec6c21dc8c9327474c0714b918f4fb13887b29d1fdc38350012fcdcff` |
| `docs/research/s2_diag/eval/da/oracle_decode_20261130_per_image.jsonl.tmp` | `e5d4e3041da53faa40a9170ea4b34b9e6a40fde3f51b29d5bd170834bee02b8d` |
| `docs/research/s2_diag/eval/da/oracle_decode_20261130_gt_objects.jsonl.tmp` | `b869fa6a1124acfe8daf1d690c9e2513aca4789d5ac74d9d131cad489d0b4b36` |
| `docs/research/s2_diag/eval/da/oracle_decode_20261130.json` | **NOT CREATED — technical stop before aggregation** |
| `docs/research/s2_diag/eval/da/oracle_decode_20261130.SHA256SUMS` | **NOT CREATED — technical stop before aggregation** |

The NPZ is a validated atomic row cache. The two `.tmp` JSONL files are incomplete one-row traces, not immutable final results; they were not renamed, edited, or promoted to result artifacts.

## Next branch

Stop and adjudicate as **INCONCLUSIVE / technical resource stop**. The support branch for a deterministic non-oracle decoder screen is not opened, and the incomplete result cannot be labeled `SCREEN_FAIL`. Do not alter thresholds, checkpoint, code, cache semantics, or the frozen rule to force completion. Any future technical/resource resume requires explicit program direction, the identical approved command, and reuse only of validated atomic caches; no automatic resume was attempted here.
