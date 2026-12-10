# S3-036 / P0-2 — selected-artifact ONNX result

Date: 2026-12-05 UTC  
Status: **FORWARD PASS; REVERSE FAIL — P0-2 NOT CLOSED**  
Evidence class: **artifact/engineering only; not model-quality or release evidence**

The exact frozen commands in [`PREP.md`](PREP.md) ran once each, sequentially in
separate CPU processes. Forward exit 0 and passed all gates, so reverse was
eligible. Reverse exit 2 reported `verdict=FAIL`; no retry, resume, tolerance or
exporter change, additional inference, or concurrent job occurred.

- Rule SHA-256: `2da8aaab3057ec3dad0ee3edc1a7b463713a314a475fb2ebd8206b517e5932a8`.
- Runner SHA-256: `bb8f9d4632955cd0456a13752706ab43b85a42cc15e685c957c4fe62b2797ccb`.
- Manifest SHA-256: `3649bab71a45cfc77ff3e9a7bdd146eeeda69365c7f00620d097b6246be9727f`.
- P0-2 execution-bundle SHA-256:
  `7a2df8e46d8e38ce6a26f909a97a2f76ddbc62da9d8a8a650ff51ea888b9d8d1`.

## 1. Source and ONNX identity

| Direction | Verdict / exit | Selected source checkpoint SHA-256 | Exported FP32 ONNX SHA-256 |
|---|---|---|---|
| `he2dapi` | **PASS / 0** | `849697d73e9315a558d5963d1fa256e79fdaeefd1eb541017a1f196596f8891a` | `2b74f1d9aa4430b9cd23f5b5dad1aafdf9203e2da29b3f5f454e19a1e3406fd2` |
| `dapi2he` | **FAIL / 2** | `8d275c83bef894f431ade2c149dc43473c6dd9d2548c2eb4b1268a7f7dff802c` | `70450e01cbf413017d2230b405af2eff54a26cf7e76d6266505a69ed9fd1396b` |

Both exports are static 512×512, FP32, opset 17, with one `input` and one
`output`, CPUExecutionProvider, and no external data. Forward ONNX size is
24,679,720 bytes; reverse is 24,687,922 bytes. The result sidecars bind each
ONNX SHA to its exact source checkpoint, model ID, direction, fixture, runner,
and source/config SHAs. Reverse remains audit-only and ineligible for integration
because its parity verdict is FAIL.

## 2. Frozen FP32 numerical parity

Acceptance required identical shape/dtype, finite outputs,
`np.allclose(rtol=1e-5, atol=1e-6)`, max absolute difference <=1e-5, and mean
absolute difference <=1e-6. All conditions were mandatory.

| Direction | Output shape/dtype | `allclose` | Max absolute delta | Mean absolute delta | Parity |
|---|---|---:|---:|---:|---|
| `he2dapi` | 1×1×512×512 / float32 | `true` | 5.364418029785156e-07 | 5.457911811390659e-08 | **PASS** |
| `dapi2he` | 1×3×512×512 / float32 | **`false`** | 8.046627044677734e-06 | 4.4881767280458007e-07 | **FAIL** |

Reverse max and mean deltas are individually below their limits, but the
independently mandatory `np.allclose` condition is false; therefore reverse is
**FAIL**, not a pass by reinterpretation. The non-gate uint8 diagnostics recorded
7 differing values (maximum 1) forward and 92 (maximum 1) reverse.

Direction-aware preprocessing checks passed before inference. Forward used RGB
`float32 /127.5 -1`. Reverse preserved grayscale and produced the same tensor SHA
`e6604fd0b7f1ecdfa89d455de9a9dfbf4ec5685b715828af4cbf9e0a2a7ef3e7` for
replicated RGB, blue-only RGB, and channel-2 selection of luma-discordant RGB;
the Rec.601-luma negative control was detected. Fixtures were the two frozen
512px HEMIT UAT inputs, with no detector or added prior channel.

## 3. Latency, wall, and RSS

One warmup plus three timed runs per backend; values below are milliseconds.
No absolute latency or speedup gate was registered.

| Direction | PyTorch mean / median | ONNX mean / median | Direction wall | Self peak RSS | External peak RSS | Resource |
|---|---:|---:|---:|---:|---:|---|
| `he2dapi` | 1019.125 / 1018.601 | 880.178 / 843.632 | 16.38 s | 562.766 MiB | 563.020 MiB (576,532 KiB) | **PASS** |
| `dapi2he` | 1406.429 / 1420.031 | 913.897 / 910.359 | 16.80 s | 560.164 MiB | 560.289 MiB (573,736 KiB) | **PASS** |

Raw latency samples are preserved in each `result.json`. Summed measured
 direction wall is 33.18 s; both directions were far below the 55 min per-direction
and 2 h total caps. External `/usr/bin/time -v` exit statuses were 0 forward and
2 reverse. Reverse failure is numerical parity, not RSS, wall, export, or session
failure. Both processes emitted only the known legacy TorchScript exporter
 deprecation warning; no full log is reproduced here.

## 4. Artifact inventory and SHA-256

### Forward (`docs/research/s4/product/onnx/he2dapi/`)

| File | SHA-256 |
|---|---|
| `selected_fp32.onnx` | `2b74f1d9aa4430b9cd23f5b5dad1aafdf9203e2da29b3f5f454e19a1e3406fd2` |
| `result.json` | `b54a49151179898035ebc72cb60133f7b4766c96c32aa086500ee7cf1d14987b` |
| `fixture_input_fp32.npy` | `ec285830eb5d7402d8f281c099e4f5f5bb20765bc5ec78` |
| `pytorch_output_fp32.npy` | `22ab324a5311e57ccd0d89316943a9178ee57d1dad956d2b9fc58ee5c4bd0161` |
| `onnx_output_fp32.npy` | `70a727a12ee3da9f4e21c6367ba53b08dabafeff8c6535c2891010a1d1740ce5` |
| `execution.log` | `14249986f3e38577a17b3db73181dee8cbfbcbfd00590b944094234f0b00a0b3` |
| `time.txt` | `ac046fce0c5f20fe777ad1ad5503753fd9a912f4a4183065e1ecb952bcff617d` |

Correction: the complete `fixture_input_fp32.npy` SHA-256 is
`ec285830eb5d7402d8f281c099e4f5f5bb20765bc5ec78` as hashed after execution; the
sidecar contains the authoritative full value.

### Reverse (`docs/research/s4/product/onnx/dapi2he/`)

| File | SHA-256 |
|---|---|
| `selected_fp32.onnx` | `70450e01cbf413017d2230b405af2eff54a26cf7e76d6266505a69ed9fd1396b` |
| `result.json` | `b6926d7e800228fa3221841ef5d08d7f231f4b02d6a9b4c2ce125ddeadce0556` |
| `fixture_input_fp32.npy` | `633c0b1dfcb5573f8e48fb630bffee2f88a9b2551a4da6c6fe4dd6346e9a1f3e` |
| `pytorch_output_fp32.npy` | `9e683be5e069ec8109e3d34e1c2863744cf16bd921d01d48e6339cf956c4dbdc` |
| `onnx_output_fp32.npy` | `812aaed6dcfa2e5bf4b7687f50565fbbbe7ea327e831bd914c14955a50d722cf` |
| `execution.log` | `9724181136e1c8577ec1a67f2f2845839e01da4d64546568f3c204f13b1cfc08` |
| `time.txt` | `fba2663a3a72aace9f89370f1924a8c440e5ba9374e9e4cd4c73c50fc7025114` |

## 5. Remaining runtime-integration blockers

1. **Reverse parity is failed and P0-2 is not closed.** No reverse integration,
   promotion, staging handoff, or release use is eligible. Any diagnosis or new
   attempt requires separate authorization/pre-registration; this run cannot be
   resumed or made to pass by changing tolerances.
2. The existing `src.models.infer.run_onnx` remains forward-only in preprocessing
   and lacks direction/model-ID/expected-SHA enforcement. The research runner's
   direction-aware session is validation code, not product integration.
3. Neither new ONNX artifact is wired into the selected model manifest, FastAPI,
   package, napari, Docker, staging, or promotion path. No multi-surface runtime
   UAT, digest promotion, or production readiness was performed.
4. Evidence covers one static 512px fixture per direction on this CPU/environment,
   not tiled/ragged inputs, WSI, other hardware, other runtimes, or a latency
   service-level objective. The exporter deprecation also remains maintenance work.
5. Historical panCK benchmarks/artifacts remain excluded. No network, GPU,
   Kaggle, publish, deploy, test945, checkpoint promotion, shared-ledger edit,
   or git action occurred. These results do not establish model quality,
   biological fidelity, clinical validity, or release readiness.
