# S3-038 / reverse R1 — selected-generator provenance preparation

Date: 2026-12-07 UTC  
Status: **PREPARED AND STATICALLY/SYNTHETICALLY VERIFIED; NOT EXECUTED**  
Protocol: `docs/research/s4/research/BIDIRECTIONAL_RESEARCH_PLAN.md` §3.1 and Appendix A.  
Science rule SHA-256: `4c4505fbe7c3f2039bb5eb0547fc7f14d1399b3bfb898879ef4d2d32c423033c` (canonical line checked verbatim).

## 1. Frozen implementation and scientific identity

| Artifact | SHA-256 |
|---|---|
| `scripts/research/s4_r1.py` | `aeef02febaa93a8bdd53e4ad270878eb2c011a7f24c71bdc520f17d16c033715` |
| `scripts/research/s4_r1.sh` | `7c12f6c4dc20e2114c0a6a9b3ce99f89e9075ea2e56cd39308728c5aac10d9cb` |
| `resources/models/checkpoints/dapi2he/generator_epoch20.pt` | `8d275c83bef894f431ade2c149dc43473c6dd9d2548c2eb4b1268a7f7dff802c` |
| `/home/bikash/kaggle_out_stage25b_reverse/checkpoints/dapi2he_quality/checkpoint_best.pt` | `652438e1906a61994c1af8db5e8f0932b91184f2722deacdf1c751fd360fd108` |
| `data/processed/hemit_val_512.h5` | `b2b7a382890a66c5e85f5a012d50b02850af14e6ea77c21346e697259ba8d201` |
| `resources/models/manifest.json` | `3649bab71a45cfc77ff3e9a7bdd146eeeda69365c7f00620d097b6246be9727f` |
| `packages/he-dapi/src/he_dapi/model.py` | `05353a7753a090c8bdc02686774c810e67040df9802e4df41119551f75c506f4` |
| `src/models/eval_offline.py` (frozen metric formula provenance) | `860133f90a08aea91a8b2b3177fb24c8238bfcd0ef99161a3631cc7f4117b3d2` |

The launcher refuses a changed runner, any existing output, or any retry/resume. The
Python supervisor independently rechecks the rule, interpreter, dependencies,
manifest, all input/source SHAs, and host memory. Scientific input SHAs are checked
again before the final result. Existing result JSON is never edited.

### Identity phase

The isolated identity worker deserializes only the two exact-SHA local checkpoint
files on CPU. It extracts `G`, `generator`, or the selected direct state dict as
applicable, then compares the **exact key sets** and every common tensor's **shape,
dtype, and `torch.equal` value**. Per-tensor contiguous CPU C-order SHA-256 values
and all mismatching keys are reported. Identity is only `EQUAL`, `NOT_EQUAL`, or
`TECHNICAL_UNKNOWN`; byte inequality is not tensor inequality and no weight is
repaired. `EQUAL`/`NOT_EQUAL` is a completed identity measurement, not a quality
pass. A technical identity failure stops the run before selected-generator
inference.

### Direct selected-generator perceptual phases

Only the selected generator is used for predictions; the full training container
is never used for inference. Exactly rows `0..629` (`n=630`) of the pinned
unregistered val512 H5 are processed in order. Both `he` and `mihc` must have shape
`(630,512,512,3)` and dtype `uint8`.

- Input: `mihc[...,2]` -> NCHW float32 `/255*2-1`; grayscale/blue-channel manifest
  contract, with no luma conversion, crop, resize, augmentation, or prior channel.
- Real target: exactly the frozen dataset/eval operation, H&E uint8 -> float32 CHW
  `/127.5-1`, then `(x+1)/2`.
- Raw float32 CHW predictions are saved one row at a time and hashed; predictions
  are never accumulated in RAM. Approximately 1.85 GiB of prediction NPY data is
  expected, not a measured resource result.
- FID is the frozen `eval_offline` implementation: torchvision InceptionV3
  ImageNet pool3 (2048-d, `fc=Identity`), 299×299 bilinear
  `align_corners=False`, `[0,1] -> [-1,1]`, and SciPy
  `sqrtm(sigma_real @ sigma_fake)`. Real/fake features stream per row into compact
  630×2048 arrays and per-row hashes.
- LPIPS is `lpips==0.1.4`, AlexNet ImageNet trunk, version 0.1 linear weights,
  `spatial=False`, inputs `[0,1] -> [-1,1]`, `normalize=False`; the result is the
  unrounded mean of all 630 finite per-image values.
- The final merger requires 630 aligned prediction, feature, and LPIPS records,
  finite numeric FID/LPIPS, and no null/`UNKNOWN` perceptual value. Otherwise the
  sole result is `INCONCLUSIVE`. A complete result remains measurement-only: no
  quality-pass threshold, checkpoint selection, promotion, val50 transfer, or
  cross-registration comparison is defined.

## 2. Offline metric feasibility and frozen runtime

Working directory: `/home/bikash/he-dapi-translator`.  
Interpreter: `/home/bikash/he-dapi-translator/.venv/bin/python`, Python **3.14.4**.

Static import/version checks passed for torch **2.14.0+cpu**, torchvision
**0.29.0+cpu**, lpips **0.1.4**, NumPy **2.5.3**, SciPy **1.18.1**, and h5py
**3.16.0**. All metric weights are already local and SHA-pinned; the runner uses
explicit local-file constructors, never a download fallback:

| Weight | Path | SHA-256 |
|---|---|---|
| InceptionV3 | `/home/bikash/.cache/torch/hub/checkpoints/inception_v3_google-0cc3c7bd.pth` | `0cc3c7bd75056d25e46cba549dc184522069b81e9787eff6df84f397bd52a5ef` |
| AlexNet | `/home/bikash/.cache/torch/hub/checkpoints/alexnet-owt-7be5be79.pth` | `7be5be791159472b1fbf3c69796f7cb30dca7ad8466c2df70058c37116cdee02` |
| LPIPS v0.1 Alex linear | `.venv/lib/python3.14/site-packages/lpips/weights/v0.1/alex.pth` | `df73285e35b22355a2df87cdb6b70b343713b667eddbda73e1977e0c860835c0` |

Thus **offline FID/LPIPS construction is feasible without network access**.
Actual model construction, numerical execution, runtime, disk consumption, and RSS
remain unmeasured until the authorized run; no timing or memory success is claimed.

## 3. Exact later execution command

The owner has approved one later <=12 h CPU execution. Immediately before launch,
the authorized run owner must record this exact command/interpreter/output contract
in `docs/LIVE_STATE.md`, confirm no other heavy job, and obtain a fresh SAFE
`bash scripts/crash_guard.sh --preflight`. The launcher also runs that preflight and
aborts on a non-SAFE exit. MemAvailable must be >=800 MiB and SwapFree >=300 MiB.

```bash
bash scripts/research/s4_r1.sh --execute
```

The launcher executes exactly one supervisor under GNU time and an external `12h`
timeout, with CPU-only/offline/one-thread environment variables. No network, GPU,
Kaggle, training, package installation, test945, shared-source, ledger, claim, or
git action is part of the command.

## 4. Resource supervision and one fixed stop

Sequence is four sequential, reaped process groups: **identity -> predict -> FID ->
LPIPS**. Generator, Inception, and Alex/LPIPS weights are never co-resident. The
lightweight parent samples its complete job-tree RSS every 250 ms and combines GNU
time worker maximum RSS with live parent RSS after each worker. Hard cap is
**<=1024 MiB job-tree RSS**. Internal stop is 11 h 59 min to permit finalization;
the external hard wall cap is 12 h.

Stop after the first complete fixed result or on any hash/manifest/dependency/H5/
row/prediction/feature/merge/output-exists/worker error, unresolved identity,
non-finite or missing metric, host-resource risk, RSS breach, or wall timeout.
There is **no resume, overwrite, altered retry, second scientific run, threshold
tuning, or checkpoint shopping**. Partial artifacts are audit-only and the result
is `INCONCLUSIVE` when finalization is possible.

## 5. Immutable output paths

All outputs are new files/directories under `docs/research/s4/reverse/r1/`:

- `r1_20261207.json`: complete numeric result or fixed `INCONCLUSIVE` technical stop.
- `identity_20261207.json`: exact identity and per-tensor comparison.
- `predictions_20261207/row_000000.npy` through `row_000629.npy`: streamed raw predictions.
- `features_20261207.npz`: row indices plus real/fake 630×2048 float32 features.
- `r1_20261207_per_image.jsonl`: aligned row, input/real/prediction/feature hashes and LPIPS.
- `identity_20261207.log/.time`, `predict_20261207.json/.log/.time`,
  `fid_20261207.json/.log/.time`, and `lpips_20261207.json/.log/.time`.
- `run_manifest_20261207.json`, `work_20261207/` streaming records,
  `execution_20261207.log`, and `supervisor_20261207.time`.
- `r1_20261207.SHA256SUMS`: hashes for result/metric artifacts, all prediction NPYs,
  phase summaries/logs/times, manifest, and code. External execution log and
  supervisor time receive separate `.sha256` sidecars after process exit.

Every atomic writer refuses an existing destination. Temporary files are never a
resumable result.

## 6. Preparation checks completed

1. Python AST syntax parse and `bash -n scripts/research/s4_r1.sh`: **PASS**.
2. `--self-test`: **PASS** for canonical rule SHA, exact synthetic identity
   EQUAL/NOT_EQUAL behavior, manifest/eval preprocessing, synthetic FID, hashes,
   and frozen caps. It reported `checkpoint_loads=0 metric_model_loads=0
   registered_rows_read=0`.
3. `--verify-only`: **PASS** for every input/source/weight SHA, exact dependency
   versions, manifest contract, H5 shapes/dtypes/n=630 metadata, and absent output
   targets. It did not deserialize a checkpoint/metric model or read an image row.

**Readiness:** prepared for host-safety review, not executed. Remaining launch
blockers are the authorized PM `docs/LIVE_STATE.md` entry, a fresh SAFE host
preflight, and confirmation that no heavy job is active. No R1 inference, scientific
result, quality verdict, or checkpoint decision was produced during preparation.
