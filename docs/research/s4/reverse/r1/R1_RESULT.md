# S3-038 / reverse R1 — final result

Date: 2026-12-07 UTC  
Science rule SHA-256: `4c4505fbe7c3f2039bb5eb0547fc7f14d1399b3bfb898879ef4d2d32c423033c`  
Final verdict: **INCONCLUSIVE — technical stop; predict worker exit 1.**

## 1. Closed evidence and identity meaning

The original R1 execution is closed. Its immutable result is
`r1_20261207.json`, with `status=INCONCLUSIVE`, `identity=EQUAL`, and
`quality_assessment=NOT_ASSESSED_MEASUREMENT_ONLY`.

Identity completed successfully: the selected generator
`resources/models/checkpoints/dapi2he/generator_epoch20.pt` (SHA-256
`8d275c83bef894f431ade2c149dc43473c6dd9d2548c2eb4b1268a7f7dff802c`) and generator
state `G` in `/home/bikash/kaggle_out_stage25b_reverse/checkpoints/dapi2he_quality/checkpoint_best.pt`
(SHA-256 `652438e1906a61994c1af8db5e8f0932b91184f2722deacdf1c751fd360fd108`)
have exactly the same **46 keys**, with no selected-only or container-only keys.
Every common tensor has identical shape and dtype and passes exact `torch.equal`;
per-tensor hashes also match. `EQUAL` therefore resolves generator-weight identity
only. It does not require checkpoint-file byte equality, establish prediction or
preprocessing parity, transfer val50 results to val630, or establish model quality.

## 2. Technical root cause and incomplete perceptual evidence

The predict worker created `predictions_20261207/` and then attempted to open
`work_20261207/prediction_records.jsonl` with mode `x`. The supervisor had never
created `work_20261207/`, so Python raised `FileNotFoundError` and the worker exited
1 before entering the registered row loop. This is an implementation directory-
initialization defect, not a checkpoint mismatch, H5 data failure, metric failure,
resource stop, or scientific negative result.

The prediction directory is empty. No registered prediction or direct perceptual
metric completed. FID and LPIPS workers were never launched; there is no FID/LPIPS
value, feature NPZ, 630-row JSONL, or complete `n=630` result. Historical val50
numbers remain separate and cannot fill this gap. No quality inference, quality-pass
claim, checkpoint selection, promotion, or cross-registration comparison is made.

## 3. Resource trace

| Scope | Wall time | RSS trace | Outcome |
|---|---:|---:|---|
| Identity worker | 30.473 s | job-tree peak 374.500 MiB; GNU-time worker maximum 357100 KiB plus parent gives 374.500 MiB | exit 0 |
| Predict worker | 13.732 s | job-tree peak 328.035 MiB; GNU-time worker maximum 307032 KiB plus parent gives 325.605 MiB | exit 1 |
| External supervisor | 104.22 s | GNU-time maximum single-process RSS 357100 KiB = 348.730 MiB | exit 3 after fixed technical finalization |

The job-tree measurement can exceed the external single-process GNU-time maximum
because it includes the parent. No observed value breached the 1024 MiB cap and the
run ended far below the 12 h wall cap. The result began at
`2026-12-07T13:43:13.963946+00:00`; its technical finalization timestamp was
`2026-12-07T13:43:58.230491+00:00`. External supervisor time includes final hashing.
No FID/LPIPS resource measurement exists.

## 4. Immutable artifacts and verified SHA-256

`sha256sum -c r1_20261207.SHA256SUMS` passed every listed check, and both external
sidecar checks also passed on 2026-12-07. No result JSON or checksum file was edited
during closure.

| Artifact | SHA-256 |
|---|---|
| `r1_20261207.json` | `c30f67799900e77a260f9aea6a45fd65b478edb46fd221c5075f81d68b558277` |
| `identity_20261207.json` | `5946756e28aad08e16c3d0e9b582fb5fe0a4a19a9c3c11fe77b026d9b7f2f928` |
| `run_manifest_20261207.json` | `a1a4976c8915f42c0a314394b22f8c2ab406ab8b65079c72a1b4b9113ad01fb3` |
| `identity_20261207.log` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `identity_20261207.time` | `ede8ebe4d82c822df7d3e4c08aa4f976a957c777b6e808ed5e8355ee054f3552` |
| `predict_20261207.log` | `345bc8b5934cd8a424edf69b9ace8dff3c48aabc1db1af506ac29805ff2ece69` |
| `predict_20261207.time` | `dca676b01ff435b3c13f6b067c86f9032f0cfa754d533abd7222ea12c80e6acd` |
| `execution_20261207.log` | `e33be56dadf019c092f97ec6402737fd56f220b7b49a25bb1ad702dfd6ff8b04` |
| `supervisor_20261207.time` | `2a5ecd84451a89c6e22cc35b446fe673b91e50ea707809fa206ff4c74da4699b` |
| `r1_20261207.SHA256SUMS` | `5ddbe2796ab40f5d48d929e999cf1f914c7de6958a8b39c327ec18d2719ea71c` |
| `execution_20261207.log.sha256` | `c0d04d18329c9e4e7dda4037d826e9418a664888188e9b4b6dd90b007b6b6678` |
| `supervisor_20261207.time.sha256` | `5410949fd8785f043879e4702087ebc2a346d928ee97838fb16e3bcb226d357c` |
| `scripts/research/s4_r1.py` | `aeef02febaa93a8bdd53e4ad270878eb2c011a7f24c71bdc520f17d16c033715` |
| `scripts/research/s4_r1.sh` | `7c12f6c4dc20e2114c0a6a9b3ce99f89e9075ea2e56cd39308728c5aac10d9cb` |

## 5. No-resume rule and separate R1-B

R1 consumed its single owner-approved execution window. Its outputs, empty prediction
directory, logs, and technical-stop result are immutable audit artifacts. **No resume,
overwrite, altered retry, second R1 scientific run, threshold change, or checkpoint
substitution is permitted.**

The missing-directory correction belongs only to the distinct implementation contract
`docs/research/s4/reverse/r1b/PREP.md`, with new output paths and a synthetic regression
test. R1-B preserves the science rule, inputs, metrics, row set, and resource caps, but
**requires fresh owner approval before any execution** and a new host/LIVE_STATE launch
clearance. Preparing R1-B does not reopen or amend R1.
