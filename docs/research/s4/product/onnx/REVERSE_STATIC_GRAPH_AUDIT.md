# S3-040 — frozen reverse/forward ONNX static graph audit

Date: 2026-12-07 UTC  
Status: **STATIC AUDIT COMPLETE; ROOT CAUSE UNKNOWN; REVERSE P0-2 FAIL UNCHANGED**  
Evidence class: **ONNX protobuf/metadata + Python AST only**

## 1. Scope and decision

This audit parsed the two existing ONNX protobufs, their metadata and initializer
records, and the frozen Python source AST. It ran ONNX's static full checker, but
did **not** import or execute ONNX Runtime or PyTorch, construct a model, deserialize
a checkpoint, export a graph, or run inference. No tolerance, weight, checkpoint,
source, integration, ledger, LIVE_STATE, TRACKER, CLAIMS, or git change was made.
No network, GPU, Kaggle, or test945 access occurred.

**Decision:** no specific semantic graph defect or numerical root cause is proven.
The graph establishes which operators can produce the affected output coordinates,
but cannot identify the first runtime divergence or explain why only those points
cross the frozen tolerance. The original reverse result remains **FAIL**, audit-only,
with no integration or promotion authorization.

## 2. Artifact identity and static validation

| Input | SHA-256 / result |
|---|---|
| Reverse ONNX `dapi2he/selected_fp32.onnx` | `70450e01cbf413017d2230b405af2eff54a26cf7e76d6266505a69ed9fd1396b`; matches sidecar |
| Forward ONNX `he2dapi/selected_fp32.onnx` | `2b74f1d9aa4430b9cd23f5b5dad1aafdf9203e2da29b3f5f454e19a1e3406fd2`; matches sidecar |
| Reverse sidecar `dapi2he/result.json` | `b6926d7e800228fa3221841ef5d08d7f231f4b02d6a9b4c2ce125ddeadce0556` |
| Forward sidecar `he2dapi/result.json` | `b54a49151179898035ebc72cb60133f7b4766c96c32aa086500ee7cf1d14987b` |
| Prior diagnosis | `REVERSE_PARITY_DIAGNOSIS.md`, read as the frozen failure-localization record |
| Prior analysis | `REVERSE_PARITY_ANALYSIS.json`, SHA-256 `800c3fa62df1c24e0b6552645dd98c04fa164e6f9fcbd6e9eb388ec2bd992419` |
| Model source | `packages/he-dapi/src/he_dapi/model.py`, SHA-256 `05353a7753a090c8bdc02686774c810e67040df9802e4df41119551f75c506f4`; AST PASS |
| Export runner | `scripts/research/s4_p02_onnx.py`, SHA-256 `bb8f9d4632955cd0456a13752706ab43b85a42cc15e685c957c4fe62b2797ccb` |

Both models are IR 8, producer `pytorch 2.14.0`, default-domain opset 17, FP32,
with one static input/output and no external initializers. Both pass
`onnx.checker.check_model(..., full_check=True)`. Reverse is
`1×1×512×512 -> 1×3×512×512`; forward is `1×3×512×512 -> 1×1×512×512`.

## 3. Complete checked node inventory (recorded before interpretation)

The machine-readable artifact stores the complete 26-entry list for **each** graph,
including every node name, index, input, output, attribute, initializer shape/dtype,
and initializer raw-data SHA-256. The common checked sequence is:

| Index | ONNX node name | Operator | Structural role |
|---:|---|---|---|
| 0 | `/enc1/enc1.0/Conv` | Conv | 512→256, 4×4, stride 2, pad 1 |
| 1 | `/enc1/enc1.1/LeakyRelu` | LeakyRelu | `e1` |
| 2 | `/enc2/enc2.0/Conv` | Conv | 256→128; encoder BN folded into initializer |
| 3 | `/enc2/enc2.2/LeakyRelu` | LeakyRelu | `e2` |
| 4 | `/enc3/enc3.0/Conv` | Conv | 128→64; encoder BN folded into initializer |
| 5 | `/enc3/enc3.2/LeakyRelu` | LeakyRelu | `e3` |
| 6 | `/enc4/enc4.0/Conv` | Conv | 64→32; encoder BN folded into initializer |
| 7 | `/enc4/enc4.2/LeakyRelu` | LeakyRelu | `e4` |
| 8 | `/dec4/dec4.0/ConvTranspose` | ConvTranspose | 32→64, 4×4, stride 2, pad 1 |
| 9 | `/dec4/dec4.1/BatchNormalization` | BatchNormalization | eval mode, eps≈1e-5 |
| 10 | `/dec4/dec4.2/Relu` | Relu | `d4` |
| 11 | `/Concat` | Concat | channel axis 1: `[d4,e3]` |
| 12 | `/dec3/dec3.0/ConvTranspose` | ConvTranspose | 64→128, 4×4, stride 2, pad 1 |
| 13 | `/dec3/dec3.1/BatchNormalization` | BatchNormalization | eval mode, eps≈1e-5 |
| 14 | `/dec3/dec3.2/Relu` | Relu | `d3` |
| 15 | `/Concat_1` | Concat | channel axis 1: `[d3,e2]` |
| 16 | `/dec2/dec2.0/ConvTranspose` | ConvTranspose | 128→256, 4×4, stride 2, pad 1 |
| 17 | `/dec2/dec2.1/BatchNormalization` | BatchNormalization | eval mode, eps≈1e-5 |
| 18 | `/dec2/dec2.2/Relu` | Relu | `d2` |
| 19 | `/Concat_2` | Concat | channel axis 1: `[d2,e1]` |
| 20 | `/dec1/dec1.0/ConvTranspose` | ConvTranspose | 256→512; reverse produces all 3 output channels |
| 21 | `/dec1/dec1.1/Tanh` | Tanh | shared elementwise activation |
| 22 | `/Constant` | Constant | scalar 1 |
| 23 | `/Add` | Add | `Tanh + 1` |
| 24 | `/Constant_1` | Constant | scalar 2 |
| 25 | `/Div` | Div | graph `output = Add / 2` |

This sequence agrees with the source AST: four encoder stages, four transposed-
convolution decoder stages, three axis-1 skip concatenations, `Tanh`, then
`(d1 + 1) / 2`. The P0-2 runner directly calls `model(example)`; product
`_infer_patch` reflect padding, cropping, clamping, tiling, and averaging are not
part of the compared path.

## 4. Forward/reverse comparison

The complete forward and reverse node topology, node names, tensor wiring,
operator attributes, and scalar constants are **identical**. Both have 26 nodes and
28 initializers. Operator counts are identical: 4 Conv, 4 ConvTranspose,
4 LeakyRelu, 3 explicit BatchNormalization, 3 Relu, 3 Concat, 1 Tanh, 1 Add,
1 Div, and 2 Constant.

All 28 initializer payloads differ between directions. Only three initializer
shapes differ, exactly at direction-dependent I/O widths:

- `enc1.0.weight`: forward `[64,3,4,4]`, reverse `[64,1,4,4]`;
- `dec1.0.weight`: forward `[128,1,4,4]`, reverse `[128,3,4,4]`;
- `dec1.0.bias`: forward `[1]`, reverse `[3]`.

Thus the passing forward graph is a useful structural control, but **not** a causal
control: checkpoint, fixture, and I/O widths all differ. Identical graph skeletons
cannot explain the reverse-only numerical event by themselves.

## 5. Final channel 1 and failing coordinates

### Supported graph trace

Zero-based final **channel 1** is the second output channel of node 20,
`/dec1/dec1.0/ConvTranspose`. Its reverse weight has shape `[128,3,4,4]` and its
bias has shape `[3]`; the node consumes all 128 channels of `[d2,e1]`. Nodes
21/23/25 then apply shared elementwise `Tanh`, `Add(1)`, and `Div(2)`. There is no
channel-specific final branch, Slice, Gather, reorder, resize, or post-processing
node. Consequently, static structure does not provide a channel-1-only operator
after node 20; it also does not prove node 20 is defective.

For node 20, `kernel=4`, `stride=2`, `pad=1`, `dilation=1`, and default
`output_padding=0`. Along either spatial axis:

`output_coordinate = 2 * dec1_input_coordinate - 1 + kernel_index`, with
`kernel_index ∈ {0,1,2,3}`.

The failing rows are even, so their only final-deconvolution dependencies are:

| Final y | `(kernel_index, dec1 input y)` pairs |
|---:|---|
| 504 | `(1,252)`, `(3,251)` |
| 506 | `(1,253)`, `(3,252)` |

All recorded failing x values are also even; for an even x, the analogous pairs
are `(1,x/2)` and `(3,x/2-1)`. The observed 8/16-pixel x periods correspond to
4/8 positions at the dec1 input lattice. This is **geometric compatibility only**:
the protobuf contains no runtime kernel-tiling or vectorization decision and does
not explain the periodic tolerance crossings.

All Conv/ConvTranspose nodes use symmetric `pads=[1,1,1,1]`. The reverse graph has
zero `Pad`, `Resize`, `Upsample`, `Slice`, `Transpose`, `Reshape`, `Cast`, `Gather`,
`Scatter`, `SpaceToDepth`, or `DepthToSpace` nodes. Upsampling is exclusively
ConvTranspose; skip joins are exclusively axis-1 Concat. No one-sided border
rewrite is visible in the checked graph.

### Export rewrites

The runner fixed `do_constant_folding=True`, `dynamo=False`, and
`external_data=False`. Encoder Conv+BN pairs are folded into Conv initializers,
whereas decoder BN nodes 9/13/17 remain explicit with `training_mode=0` and
`epsilon=9.999999747378752e-06`. These are supported structural observations.
Whether folding, retained BN evaluation, ConvTranspose accumulation, Tanh
approximation, or backend implementation differences contribute numerically is
**UNKNOWN** without intermediate runtime evidence.

## 6. Supported findings versus UNKNOWN

**Supported:**

1. No structural source/graph mismatch was detected in the checked sequence,
   attributes, layout wiring, output scaling, or static shapes.
2. No explicit padding/crop/resize/cast/layout operator explains the localized
   pattern in the exported graph.
3. Node 20 is the final channel-producing operator; channel 1 then shares all
   remaining elementwise operations with channels 0 and 2.
4. Node 20 geometry maps the two failing rows to bottom decoder rows 251–253 and
   is compatible with the horizontal lattice, but is not causal proof.
5. Encoder BN folding and explicit decoder BN are the only evident export rewrite
   asymmetry of this kind; the same pattern occurs in the passing forward graph.

**UNKNOWN / not claimed:**

- the first divergent runtime operator or mapped boundary;
- why channel 1 alone fails and why the failures are one-sided;
- why exactly y=504/506 and the observed 8/16 x periods cross tolerance;
- ordinary kernel/accumulation differences versus a numerical export-semantic
  defect, or any interaction among them;
- any checkpoint, weight, preprocessing, channel-permutation, or graph root cause.

Static evidence is therefore insufficient for root-cause attribution.

## 7. Minimal instrumented diagnostic pre-registration — NOT APPROVED / NOT RUN

Because Stage A is inconclusive, only the following separate diagnostic is
proposed. **Fresh owner approval is required before checkpoint loading, export, or
any inference.** This is not a P0-2 retry and cannot replace its FAIL.

1. **Identity:** strict-load only
   `resources/models/checkpoints/dapi2he/generator_epoch20.pt`, SHA-256
   `8d275c83bef894f431ade2c149dc43473c6dd9d2548c2eb4b1268a7f7dff802c`.
   Use only `data/examples/hemit_dapi_ch2_example.png`, file SHA-256
   `af0feb349fb43641b35a70c8f6220cccad37e8bcd4c3a4a193d69707f6991d7f`,
   normalized tensor SHA-256
   `e6604fd0b7f1ecdfa89d455de9a9dfbf4ec5685b715828af4cbf9e0a2a7ef3e7`,
   and saved input NPY SHA-256
   `633c0b1dfcb5573f8e48fb630bffee2f88a9b2551a4da6c6fe4dd6346e9a1f3e`.
   Preprocessing remains grayscale/channel-2 `/255*2-1`; no detector, prior,
   extra fixture, weight change, or checkpoint shopping.
2. **One instrumented export/run:** FP32, opset 17, static `1×1×512×512`,
   `dynamo=False`, `external_data=False`, CPUExecutionProvider, sequential,
   one thread. Preserve every original artifact; use a new diagnostic runner whose
   SHA-256 is frozen before execution. At most one export and one paired CPU run;
   no altered retry, resume, exporter tuning, or fixture shopping.
3. **Predeclared mappings:** the JSON records exact PyTorch module-sequential,
   forward-pre-hook, dispatch, and final-output captures mapped to ONNX node/tensor
   names for nodes 1,3,5,7,8–21,23,25. Encoder Conv/BN are compared only at whole-
   sequential boundaries because folding eliminates separate ONNX BN outputs.
   A `TorchDispatchMode` must capture exactly one post-Tanh Add and one post-Add
   Div of shape `1×3×512×512`; otherwise that mapping is INCONCLUSIVE. No mapping
   may be changed after seeing results.
4. **Instrumented provenance:** retain the original 26-node backbone names,
   wiring, attributes, and initializer bytes, adding only declared outputs. For
   direct localization of the original event, new ordinary PyTorch and ONNX final
   outputs must be bitwise identical to their respective saved original NPY
   outputs. Otherwise stop **INCONCLUSIVE for original-event localization**. This
   is a diagnostic-validity check, not a tolerance change.
5. **Unchanged numerical contract:** every mapped comparison requires identical
   shape, FP32, finite values and
   `allclose(rtol=1e-5,atol=1e-6,equal_nan=False)`; retain max/mean with limits
   `1e-5`/`1e-6`. Report the first failing mapped boundary in topological order.
   Any ambiguity is INCONCLUSIVE. Even a PASS or a localized boundary does not
   alter the original verdict or authorize integration.

## 8. Audit resource record and outputs

Audit self peak RSS was **179.5234375 MiB**; independent `/usr/bin/time -v`
peak was below **180 MiB**, under the 512 MiB ceiling.

| New artifact | SHA-256 |
|---|---|
| `docs/research/s4/product/onnx/REVERSE_STATIC_GRAPH_AUDIT.json` | `80dea2786d604e9856ef5c1c4af92c14191b3dc915270e8581f782cc65cf7b96` |
| `docs/research/s4/product/onnx/REVERSE_STATIC_GRAPH_AUDIT.md` | report SHA-256 recorded in the task return |
