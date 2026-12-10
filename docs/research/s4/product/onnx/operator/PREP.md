# S3-041 — instrumented reverse ONNX operator diagnostic preparation

Date: 2026-12-07 UTC  
Status: **PREPARED / STATIC + SYNTHETIC CHECKS PASS; NOT EXECUTED**  
Authorization: **owner approved one execution; PM exact-command run record and fresh host clearance still required**

## 1. Frozen purpose and non-goals

This is one diagnostic to identify the **first frozen-contract divergence** between
PyTorch and ONNX on the original reverse fixture. It is not a P0-2 retry, a new
parity attempt, a tolerance study, or a model-quality experiment. The original
reverse **FAIL remains unchanged** regardless of this diagnostic's result.

No checkpoint/weight edit, checkpoint selection, graph rewrite, tolerance change,
integration, promotion, network, GPU, Kaggle, test945, publication, or deployment
is permitted. No export retry is allowed as a pass attempt.

Frozen implementation:

| Item | SHA-256 |
|---|---|
| `scripts/research/s4_s041_onnx_operator.py` | `af467ffd5037478392db6f1fd8a0ec9c7686f24758faddb6b3623992f546e463` |
| `scripts/research/s4_s041_static_check.py` | `a48427aa237e816f63098004196f0e0fa5b7528d917afae1f2520a8a37855620` |
| Canonical `RULE` in the diagnostic runner | `cb5e6189f75714571fca982f34a9f19b9e4ed5ba547cf5ce67d9ae43cd89fba9` |
| Original P0-2 runner, unchanged | `bb8f9d4632955cd0456a13752706ab43b85a42cc15e685c957c4fe62b2797ccb` |
| `he_dapi/model.py`, unchanged | `05353a7753a090c8bdc02686774c810e67040df9802e4df41119551f75c506f4` |
| `he_dapi/translate.py`, unchanged | `2d7bb614e5474b9026c2066f3adee08711e270bdd87e332fc23132edd2a7871a` |

## 2. Exact model, fixture, original-event identity

- Model: `dapi2he-unet-stage25b-epoch20`, strict loading through the pinned
  `load_generator(..., ngf=64)` path. No expansion, dropping, warm start, or weight
  modification.
- Checkpoint: `resources/models/checkpoints/dapi2he/generator_epoch20.pt`, SHA-256
  `8d275c83bef894f431ade2c149dc43473c6dd9d2548c2eb4b1268a7f7dff802c`.
- Only fixture: `data/examples/hemit_dapi_ch2_example.png`, SHA-256
  `af0feb349fb43641b35a70c8f6220cccad37e8bcd4c3a4a193d69707f6991d7f`.
- Preprocessing is the unchanged package `preprocess(..., "dapi2he")`: preserve
  grayscale or select RGB channel 2, NCHW FP32, `/255*2-1`; static
  `1×1×512×512`. No detector, prior channel, luma substitution, or extra fixture.
- Required normalized tensor SHA-256:
  `e6604fd0b7f1ecdfa89d455de9a9dfbf4ec5685b715828af4cbf9e0a2a7ef3e7`.
  The new input must also be bitwise identical to original
  `dapi2he/fixture_input_fp32.npy`, file SHA-256
  `633c0b1dfcb5573f8e48fb630bffee2f88a9b2551a4da6c6fe4dd6346e9a1f3e`.
- Original ONNX: `dapi2he/selected_fp32.onnx`, SHA-256
  `70450e01cbf413017d2230b405af2eff54a26cf7e76d6266505a69ed9fd1396b`.
- Original final outputs used only for diagnostic-validity reproduction:
  - PyTorch NPY SHA-256 `9e683be5e069ec8109e3d34e1c2863744cf16bd921d01d48e6339cf956c4dbdc`;
  - ONNX NPY SHA-256 `812aaed6dcfa2e5bf4b7687f50565fbbbe7ea327e831bd914c14955a50d722cf`.
- Original result binding: `dapi2he/result.json`, SHA-256
  `b6926d7e800228fa3221841ef5d08d7f231f4b02d6a9b4c2ce125ddeadce0556`.

Every original artifact is read-only. All required file identities are checked by
the runner before checkpoint deserialization.

## 3. Instrumentation and exact topological mapping

A diagnostic-only `InstrumentedUNet` references the original modules under their
original names and performs the same operations in the same order. It returns one
tuple in ONNX topological node order. There are no hooks, dispatch rewrites,
additional scientific operations, or post-export protobuf edits.

The export exposes every non-Constant graph node output: **0–21, 23, and 25**
(24 tensors). Scalar Constant nodes **22 and 24** are covered by exact graph-byte
provenance rather than runtime output requests. The hashed runner's
`NODE_MAPPINGS` is the canonical exact node/tensor/shape/PyTorch-capture mapping.
In particular:

| ONNX node | PyTorch capture | Required existing ONNX tensor |
|---:|---|---|
| 0,1 | `enc1[0]`, `enc1[1]` | `/enc1/enc1.0/Conv_output_0`, `/enc1/enc1.1/LeakyRelu_output_0` |
| 2,3 | unfused `enc2[1](enc2[0])`, then `enc2[2]` | `/enc2/enc2.0/Conv_output_0`, `/enc2/enc2.2/LeakyRelu_output_0` |
| 4,5 | unfused `enc3[1](enc3[0])`, then `enc3[2]` | `/enc3/enc3.0/Conv_output_0`, `/enc3/enc3.2/LeakyRelu_output_0` |
| 6,7 | unfused `enc4[1](enc4[0])`, then `enc4[2]` | `/enc4/enc4.0/Conv_output_0`, `/enc4/enc4.2/LeakyRelu_output_0` |
| 8–10 | `dec4[0]`, `dec4[1]`, `dec4[2]` | existing dec4 ConvTranspose/BN/Relu outputs |
| 11 | `cat(d4,e3)` | `/Concat_output_0` |
| 12–14 | `dec3[0]`, `dec3[1]`, `dec3[2]` | existing dec3 ConvTranspose/BN/Relu outputs |
| 15 | `cat(d3,e2)` | `/Concat_1_output_0` |
| 16–18 | `dec2[0]`, `dec2[1]`, `dec2[2]` | existing dec2 ConvTranspose/BN/Relu outputs |
| 19 | `cat(d2,e1)` | `/Concat_2_output_0` |
| **20** | **`dec1[0]`** | **`/dec1/dec1.0/ConvTranspose_output_0`** |
| **21** | **`dec1[1]`** | **`/dec1/dec1.1/Tanh_output_0`** |
| **23** | **`n021 + 1`** | **`/Add_output_0`** |
| **25** | **`n023 / 2`** | **`output`** |

Encoder nodes 2/4/6 are exported fused Conv+BN operators. Their eligible PyTorch
counterpart is therefore the explicit unfused Conv-then-BN result, not Conv alone.
This mapping is fixed before execution and cannot be reinterpreted afterward.

## 4. Export and graph-provenance gate

Exactly one instrumented export is attempted with FP32, opset 17, static input,
`input_names=["input"]`, `output_names=None`, `dynamic_axes=None`,
`do_constant_folding=True`, `dynamo=False`, and `external_data=False`. Leaving
output names unset preserves the existing internal tensor debug names; no name is
repaired after export.

Before any ONNX Runtime session, the new protobuf must satisfy **all** checks:

1. exactly the original 26 NodeProto serialized records in the same order;
2. exactly the original 28 initializer serialized records, including weights,
   biases, BN statistics, and scalar constants;
3. identical original graph input and original `output` ValueInfo;
4. output-name set exactly equal to the 24 predeclared tensors, including `output`;
5. opset 17, static full checker PASS, and no external initializer data.

Any missing output, renamed edge, added/deleted/reordered operator, changed
attribute, changed initializer, or ambiguous capture makes the run **INCONCLUSIVE**.
There is no graph edit or second export to make the provenance check pass.

## 5. Hashing, comparison, and FIRST-divergence rule

One explicit PyTorch capture forward is followed by the single export and one
ONNX Runtime `session.run` for all 24 declared outputs. There are no warmup or
timed repetitions. Each backend's every intermediate array is saved as FP32 NPY
and hashed over contiguous raw array bytes using SHA-256.

Comparisons are evaluated only in ascending ONNX node order. Every node requires:

- identical shape and `float32` dtype, with all values finite in both backends;
- `np.allclose(pytorch, onnx, rtol=1e-5, atol=1e-6, equal_nan=False)`;
- maximum absolute difference `<=1e-5`; and
- mean absolute difference `<=1e-6`.

**Primary FIRST divergence** is the lowest-index mapped node failing any of those
mandatory conditions. Its node index, operator output tensor, PyTorch capture,
both SHA-256 values, allclose result, and max/mean are recorded. The first
bitwise-different node and raw-array hashes are also recorded as secondary
observations; a bitwise difference inside tolerance is not promoted to primary
divergence. Constants 22/24 remain static byte-identity checks.

For localization of the **original** event, both new ordinary final outputs must
be bitwise identical to their corresponding saved original NPY outputs. PyTorch
mismatch stops before export; ONNX mismatch makes the run INCONCLUSIVE even if
intermediate comparisons were produced. This reproducibility requirement is a
diagnostic-validity gate, not a changed parity tolerance.

`DIVERGENCE_LOCALIZED` is emitted only when all identity/provenance/reproduction
checks pass and a primary first divergence exists. Missing mappings, ambiguous
provenance, technical failure, resource failure, or missing required output yields
**INCONCLUSIVE**. No `PASS` verdict exists in this diagnostic.

## 6. Fixed execution, resource, and stop contract

- One process, CPU only, one intra-op/inter-op/PyTorch thread, ORT sequential.
- Exact original runtime: Python 3.14.4, torch 2.14.0+cpu, ONNX 1.23.2,
  ONNX Runtime 1.31.0, NumPy 2.5.3. A version mismatch stops the run.
- At most one explicit PyTorch forward, one export, and one ORT run; **no resume,
  retry, exporter tuning, fixture shopping, or checkpoint shopping**.
- Hard **<=1024 MiB RSS**, with 250 ms watchdog and independent `/usr/bin/time -v`.
- Hard **<=55 min**, enforced by `timeout --signal=TERM --kill-after=30s 55m`.
- The 48 intermediate NPY files, new ONNX, input, and result are expected to need
  approximately 430 MiB of disk; host free-space clearance remains mandatory.
- Stop on any identity, preprocessing, output-collision, export, provenance,
  session, capture, comparison, reproduction, resource, or timeout failure.
  Partial outputs are audit-only and are not deleted, overwritten, or resumed.
- No other heavy job may be active. PM must run `bash scripts/crash_guard.sh
  --preflight`; exit 2/non-SAFE, MemAvailable <800 MB, SwapFree <300 MB, or C:
  free <8192 MB means do not launch.

## 7. Output paths

All paths are under `docs/research/s4/product/onnx/operator/`:

| Path | Content |
|---|---|
| `instrumented_fp32.onnx` | New 24-output diagnostic export; never a promoted artifact |
| `instrumented_fp32.onnx.partial` | Atomic in-progress export only; leftover on technical stop is audit-only |
| `fixture_input_fp32.npy` | Exact normalized diagnostic input |
| `pytorch/node_000.npy` … `node_025.npy` | 24 PyTorch tensors at declared nodes; 22/24 absent |
| `onnx/node_000.npy` … `node_025.npy` | 24 ONNX tensors at declared nodes; 22/24 absent |
| `result.json` | Identities, graph provenance, per-node hashes/comparisons, first divergence or INCONCLUSIVE, RSS |
| `execution.log` | Combined stdout/stderr final summary |
| `time.txt` | Independent wall/CPU/max-RSS record |

Before launch, every entry above except this `PREP.md` must be absent. The runner
also refuses unexpected pre-existing entries. Existing `execution.log` or
`time.txt` must not be overwritten.

## 8. PM gate and exact command

Working directory: `/home/bikash/he-dapi-translator`  
Interpreter: `.venv/bin/python` (Python 3.14.4)

Owner has approved execution, but **do not load the checkpoint or run inference
until PM records this exact command, output paths, runner SHA, and resume/stop rule
in the authorized run record**. PM must also confirm no other heavy job and obtain
a fresh SAFE preflight. Preparation did not execute the command below.

Optional preparation-only recheck (does not import Torch/ONNX Runtime or execute a
model):

```bash
env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=.:packages/he-dapi/src .venv/bin/python scripts/research/s4_s041_static_check.py
```

Exact execution command (run once only after the PM/host gates):

```bash
/usr/bin/time -v -o docs/research/s4/product/onnx/operator/time.txt timeout --signal=TERM --kill-after=30s 55m env PYTHONDONTWRITEBYTECODE=1 PYTHONHASHSEED=0 PYTHONPATH=.:packages/he-dapi/src CUDA_VISIBLE_DEVICES="" HF_HUB_OFFLINE=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 .venv/bin/python scripts/research/s4_s041_onnx_operator.py --execute > docs/research/s4/product/onnx/operator/execution.log 2>&1
```

Exit 0 means `DIVERGENCE_LOCALIZED`; exit 2 means `INCONCLUSIVE`; timeout,
watchdog, or shell failure is a technical INCONCLUSIVE stop. No second scientific
run is authorized by any outcome.

## 9. Preparation evidence

The static/synthetic checker completed with **PASS**: runner/rule/source/checkpoint/
fixture/original-artifact hashes, all 24 mappings, export kwargs, no post-export
graph edit, output absence, synthetic same/different/wrong-shape comparisons, and
topological first-divergence selection. External peak RSS was **38.81640625 MiB**.
No model/checkpoint deserialization, Torch or ONNX Runtime execution, export,
inference, or runtime output creation occurred during preparation.
