# S3-038 / reverse R1-B — directory-initialization-only technical contract

Date: 2026-12-07 UTC  
Status: **PREPARED AND SYNTHETICALLY VERIFIED; NOT EXECUTED; FRESH OWNER APPROVAL REQUIRED**

## 1. Separation from closed R1

Original R1 is closed as **INCONCLUSIVE — technical stop** in
`docs/research/s4/reverse/r1/R1_RESULT.md`. Its identity result is `EQUAL`, but its
predict worker exited 1 because `work_20261207/` was absent when the prediction-record
JSONL was opened. No R1 FID/LPIPS or per-630 result exists. R1 consumed its one
owner-approved execution window and cannot be resumed, overwritten, or retried.

R1-B is a **new, distinct implementation-only contract**, not an R1 resume or amended
result. **R1-B execution requires fresh owner approval because the original R1 window
has already been consumed.** Preparation grants no execution authorization.

## 2. Frozen science and sole implementation change

Science rule SHA-256 remains exactly:
`4c4505fbe7c3f2039bb5eb0547fc7f14d1399b3bfb898879ef4d2d32c423033c`.

The R1-B implementation rule is:

```text
S3-038-R1-B-IMPLEMENTATION-v1|science_rule_sha256=4c4505fbe7c3f2039bb5eb0547fc7f14d1399b3bfb898879ef4d2d32c423033c|change=create_and_validate_work_20261207_before_any_worker_plus_synthetic_regression_only|science_inputs_metrics_caps_unchanged|execution_requires_fresh_owner_approval|resume=forbidden
```

Implementation-rule SHA-256:
`1f90cd30d1a3c5c7c47807f3ebcedc86f4bb0d0e385e4c1468227140d568fafd`.

The new supervisor imports the unchanged frozen scientific implementation
`scripts/research/s4_r1.py`, SHA-256
`aeef02febaa93a8bdd53e4ad270878eb2c011a7f24c71bdc520f17d16c033715`, and verifies
that hash at startup. The **sole behavioral repair** is:
`work_20261207/` is created with `exist_ok=False` and validated by the new supervisor
after absent-output/manifest checks but **before the identity, predict, FID, or LPIPS
worker starts**. Each internal worker also requires that directory to exist. The
original predict worker's creation of `predictions_20261207/` is unchanged. A synthetic
regression proves that the prediction-record JSONL can then be opened and that repeat
work-directory creation is refused.

All scientific functions and settings are inherited unchanged: exact generator
state-dict comparison; selected-generator-only inference; pinned val512 H5 rows
`0..629`; manifest preprocessing; streamed predictions/features/hashes; frozen FID
and LPIPS implementations; complete `n=630` no-null perceptual gate; identity labels;
and technical-stop semantics. There is no new quality threshold, checkpoint choice,
metric change, seed change, or protocol change. Original R1 artifacts are neither
read as resumable predictions nor modified.

### New implementation artifacts

| Artifact | SHA-256 |
|---|---|
| `scripts/research/s4_r1b.py` | `1eeea8a122abaead76adf861aed7ebab63aa5dbe48d085a1d08943d10e6f7f9b` |
| `scripts/research/s4_r1b.sh` | `23b1ab7d9539f134cef128a048963d3630e400fdcf5e07ffa19e729da6fb4bfa` |
| Frozen scientific dependency `scripts/research/s4_r1.py` | `aeef02febaa93a8bdd53e4ad270878eb2c011a7f24c71bdc520f17d16c033715` |

All R1 input/source/metric-weight SHAs and interpreter/dependency versions remain as
registered in `docs/research/s4/reverse/r1/PREP.md` §1–2. Static verification rechecked
those values without deserializing any checkpoint or metric model.

## 3. Execution authorization and exact later command

Before any execution, all of the following are mandatory:

1. **Fresh explicit owner approval for R1-B**; the consumed R1 approval is insufficient.
2. A new authorized `docs/LIVE_STATE.md` entry with this exact command, interpreter,
   outputs, and one-window/no-resume rule.
3. Confirmation that no heavy job is active and a fresh SAFE
   `bash scripts/crash_guard.sh --preflight`; the launcher repeats this preflight.
4. MemAvailable >=800 MiB, SwapFree >=300 MiB, unchanged code/input SHAs, and every
   R1-B output target absent.

Working directory: `/home/bikash/he-dapi-translator`.  
Interpreter: `/home/bikash/he-dapi-translator/.venv/bin/python`, Python 3.14.4.

```bash
bash scripts/research/s4_r1b.sh --execute
```

The launcher uses the same CPU-only/offline/one-thread environment and external 12 h
timeout as R1. No network, GPU, Kaggle, training, test945, ledger, claim, shared-source,
or git action is included.

## 4. Resource caps and fixed stop

Hard job-tree RSS remains **<=1024 MiB**. Internal stop remains 11 h 59 min and the
external hard wall cap remains **<=12 h**. Phase order remains identity -> predict ->
FID -> LPIPS, with sequential reaped process groups and generator/Inception/Alex-LPIPS
weights never co-resident. Actual R1-B runtime/RSS is unmeasured; original R1 identity
RSS is not a resource-pass guarantee for R1-B.

Stop after the first complete fixed R1-B result or any implementation/hash/directory/
host/worker/row/prediction/feature/metric/merge/resource/wall failure. Missing or
non-finite FID/LPIPS or incomplete `n=630` remains `INCONCLUSIVE`. **No resume,
overwrite, altered retry, second R1-B scientific run, threshold tuning, or checkpoint
shopping.** Partial artifacts are audit-only.

## 5. New immutable outputs

Every output is under the separate `docs/research/s4/reverse/r1b/` directory and must
be absent before launch:

- `r1b_20261207.json`, `identity_20261207.json`, and `run_manifest_20261207.json`.
- `predictions_20261207/row_000000.npy` through `row_000629.npy` only if all rows run.
- `features_20261207.npz` and `r1b_20261207_per_image.jsonl` only after their complete phases/merge.
- `work_20261207/` and its streaming prediction/feature/LPIPS records.
- `identity_20261207.log/.time`, `predict_20261207.json/.log/.time`,
  `fid_20261207.json/.log/.time`, and `lpips_20261207.json/.log/.time`.
- `execution_20261207.log`, `supervisor_20261207.time`, and their `.sha256` sidecars.
- `r1b_20261207.SHA256SUMS` covering result/metric artifacts, predictions, phase
  summaries/logs/times, manifest, and new/frozen code identities.

Atomic writers refuse existing destinations. These paths never alias the original R1
result, identity, logs, work records, predictions, features, or checksum files.

## 6. Preparation-only verification

- Python AST parse and `bash -n scripts/research/s4_r1b.sh`: **PASS**.
- Frozen R1 synthetic self-test: **PASS** (rule, identity, preprocessing, FID, hashes,
  caps), with zero checkpoint/metric-model loads and zero registered-row reads.
- New R1-B synthetic regression: **PASS**; WORK existed before a synthetic
  `prediction_records.jsonl` open, the record round-tripped, and repeat directory
  creation raised `FileExistsError`. Temporary files were confined to `/tmp/opencode`.
- `--verify-only`: **PASS** for both rule hashes, unchanged frozen scientific runner,
  all input/source/weight SHAs, dependency versions, H5 metadata, and absent R1-B
  outputs. It deliberately did not create WORK or deserialize any model.

**Readiness:** technically prepared only. Execution remains blocked pending fresh
owner approval, a new LIVE_STATE/host clearance, and SAFE preflight. No R1-B model
load, registered inference, scientific result, or quality decision was performed.
