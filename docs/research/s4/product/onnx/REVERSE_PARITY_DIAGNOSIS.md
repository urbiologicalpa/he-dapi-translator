# S3-036 — reverse ONNX numerical parity diagnosis

Date: 2026-12-07 UTC  
Status: **DIAGNOSIS COMPLETE FROM SAVED ARTIFACTS; REVERSE REMAINS FAIL**  
Evidence class: **artifact/engineering only; root cause not established**

## 1. Scope and frozen comparison

This diagnosis used only `PREP.md`, `P0_2_RESULT.md`, the two direction
`result.json` files, and the saved forward/reverse fixture/input and raw FP32
output NPY files. The original runner was read only to confirm the argument
order of `np.allclose(pytorch_output, onnx_output)`. No model, checkpoint, or
ONNX file was deserialized; no export, inference, network, GPU, Kaggle, test945,
integration, tolerance change, ledger edit, or git action occurred.

The frozen mandatory gate remains:

- identical shape and `float32` dtype, all values finite;
- `np.allclose(rtol=1e-5, atol=1e-6, equal_nan=False)`;
- maximum absolute difference `<=1e-5`; and
- mean absolute difference `<=1e-6`.

For each element, with PyTorch as the first and ONNX as the second argument,
NumPy implements the elementwise criterion as

`|PyTorch-ONNX| <= 1e-6 + 1e-5*|ONNX|`.

The exact NumPy `isclose` mask and an independent float64 evaluation of that
formula both identify the same 27 reverse failures. The saved NPY SHA-256
values match both sidecars, and recomputed allclose/max/mean values reproduce
the recorded results. No alternative tolerance was evaluated.

## 2. Exact failure count, values, and channels

Reverse output shape is `1×3×512×512` (786,432 elements), with both outputs
finite and `float32`.

| Channel | PyTorch range | ONNX range | Max absolute delta | Mean absolute delta | Failing elements |
|---|---|---|---:|---:|---:|
| 0 | 0.2784488797..0.9847033620 | 0.2784487307..0.9847037792 | 3.7550926208e-6 | 3.5566006318e-7 | 0 / 262,144 |
| 1 | 0.1388736069..0.9489096999 | 0.1388737261..0.9489110112 | 8.0466270447e-6 | 5.3119231325e-7 | **27 / 262,144 (0.0102996826%)** |
| 2 | 0.2780423164..0.9334874153 | 0.2780421674..0.9334883690 | 5.0067901611e-6 | 4.5960064199e-7 | 0 / 262,144 |
| All | 0.1388736069..0.9847033620 | 0.1388737261..0.9847037792 | 8.0466270447e-6 | 4.4881767280e-7 | **27 / 786,432 (0.00343322754%)** |

Thus the failure fraction is `3.4332275390625e-05` as a fraction, or
**0.0034332275390625%**. All 27 are in channel 1 and all have
`PyTorch < ONNX`. Their absolute deltas span 6.1392784119e-6..8.0466270447e-6
(mean 7.3357864662e-6). At those points, ONNX values span
0.5102489591..0.6419680119 and PyTorch values span
0.5102426410..0.6419605017. These are not near-zero tolerance artifacts.

The largest absolute delta is at zero-based `[batch,channel,y,x] =
[0,1,506,70]`: PyTorch 0.5432693362, ONNX 0.5432773829, absolute delta
8.0466270447e-6, allowed tolerance 6.4327738285e-6, excess
1.6138532162e-6, and delta/tolerance 1.2508798318. This maximum point is
itself an allclose failure.

For context, 748,241/786,432 reverse elements (95.1437632%) are not bitwise
equal, but almost all remain inside allclose. At the 27 failures, the final
output differences are 103..135 float32 ULPs (median 126), so they are not a
single final-operation rounding difference; accumulated backend numerical
differences remain possible. ULP size is output-value-dependent and is not a
stand-alone parity gate.

## 3. Exact spatial distribution

Using zero-based NCHW coordinates, the complete failure set is exactly:

- channel 1, `y=504`, `x=70+16k` for integer `k=0..6`: 7 elements;
- channel 1, `y=506`, `x=54+8k` for integer `k=0..19`: 20 elements.

There are no failures in batch 0 outside those coordinates. The JSON artifact
also stores all 27 explicit indices. The failures occupy 27 distinct pixels
(27/262,144 = 0.0102996826%), two rows and 20 columns; no pixel fails in more
than one channel. Their inclusive bounding box is `y=504..506`, `x=54..206`,
only 7 and 5 pixels from the bottom edge on the two failing rows. In the
bottom 64-pixel row band, the four occupied 64×64 tiles from left to right
contain 2, 12, 11, and 2 failures; all other tiles contain zero.

This is structured localization, not spatially diffuse threshold noise. For
channel 1, the bottom 16 rows have mean absolute delta 1.4412034943e-6 versus
5.0183711386e-7 above them (about 2.87×). Rows 504 and 506 have mean absolute
deltas 2.0478037186e-6 and 1.9877916202e-6 and contain all 27 failures.

All failure locations have the same saved normalized input value,
-0.9764705896. The input is exactly periodic over the tested local horizontal
shifts in this region; PyTorch and ONNX channel-1 outputs have identical exact
horizontal-periodicity fractions. These observations describe fixture/content
and output symmetry; they do not identify an operator or prove a kernel cause.

## 4. Tolerance components and summary masking

At the 27 failures:

| Quantity | Minimum | Median | Maximum |
|---|---:|---:|---:|
| `rtol*|ONNX|` | 5.1024895906e-6 | 5.5120050907e-6 | 6.4196801186e-6 |
| Total allowed `atol + rtol*|ONNX|` | 6.1024895906e-6 | 6.5120050907e-6 | 7.4196801186e-6 |
| Delta minus allowed | 2.5143861771e-8 | 9.1807448864e-7 | 1.6138532162e-6 |
| Delta / allowed | 1.0041124155 | 1.1472575201 | 1.2508798318 |

The fixed `atol=1e-6` supplies 13.47767..16.38675% of the allowed tolerance;
the relative component supplies 83.61325..86.52233%. Every failure exceeds
both the absolute component alone and the relative component alone. This is a
narrow elementwise miss (one point only 0.411% above allowance; worst 25.088%
above), but **no tolerance relaxation is justified or applied**.

The passing max/mean summaries do mask the local elementwise failure:

- reverse max 8.0466270447e-6 `<1e-5` and mean 4.4881767280e-7 `<1e-6`, yet
  allclose is false at 27 elements;
- max/mean is 17.9284986583, showing localized magnitudes hidden by the mean;
- the largest allclose-passing delta is 7.4505805969e-6, greater than the
  smallest failing delta 6.1392784119e-6; and
- 62 allclose-passing elements have absolute delta greater than the smallest
  failure because their output-dependent allowance is larger.

Therefore absolute max or mean alone cannot reproduce or replace the frozen
allclose criterion. The recorded 92 one-level uint8 differences are likewise
diagnostic only and do not subsume the 27 FP32 failures.

## 5. Forward passing control

Forward has shape `1×1×512×512`, finite `float32` outputs, and **0/262,144
(0%) allclose failures**. Its maximum absolute delta is 5.3644180298e-7 and
mean is 5.4579118114e-8. Its largest delta/allowed ratio is 0.3691679085,
whereas reverse reaches 1.2508798318. Reverse maximum and mean absolute deltas
are respectively 15.0× and 8.2232488965× forward.

Forward PyTorch/ONNX ranges are 0.0005512536..0.1582551003 and
0.0005512536..0.1582550704. It uses a different checkpoint, input fixture, and
output channel count. It is therefore a passing backend-parity control, not an
experiment isolating direction, architecture, preprocessing, or export as the
cause.

## 6. What the evidence supports — and what remains UNKNOWN

**Supported observations.** The outputs have identical shape/dtype, finite
values, nearly identical ranges, and only small absolute numerical deviations.
The reverse failure is sparse, channel-1-specific, one-sided, and strongly
localized to regular positions near the bottom. Backend numerical kernel or
accumulation-order differences with structured local amplification are
**compatible** with these observations. There is no positive evidence of a
gross shape/layout permutation or a large preprocessing mismatch.

**Preprocessing checks.** The saved reverse input is finite `float32`, shape
`1×1×512×512`, range -0.9843137264..-0.5215686560, with 60 unique values, and
round-trips exactly onto the frozen uint8 `/255*2-1` normalization grid. The
sidecar records identical normalized tensor SHA for replicated RGB, blue-only
RGB, and channel-2 selection of luma-discordant RGB, with Rec.601 luma detected
as a negative control. The same normalized fixture was used by both backends.
The NPY alone cannot independently prove source-image channel selection; that
part relies on the hashed sidecar/runner evidence.

**UNKNOWN / not proven.** Final arrays cannot identify the first divergent
operator or distinguish ordinary kernel/accumulation-order differences from a
subtle exported-graph semantic defect. The regular 8/16-pixel pattern and
103..135-ULP one-sided failures mean that an unstructured “random roundoff”
explanation would overstate the evidence. A specific export defect is not
demonstrated either. Accordingly, the exact root cause is **UNKNOWN**; static
graph review and, only if needed, intermediate localization are required.

Reverse P0-2 remains **FAIL** and audit-only. This diagnosis does not authorize
reverse integration, promotion, a new parity claim, or tolerance changes.

## 7. Proposed minimal NEXT pre-registration (not executed)

### Stage A — static diagnostic first

Perform one read-only static comparison of the existing reverse ONNX graph
(SHA-256 `70450e01cbf413017d2230b405af2eff54a26cf7e76d6266505a69ed9fd1396b`)
against the frozen model source and export contract. Parse graph metadata only;
do not create a runtime session or run inference. Check operator sequence,
tensor layout/reshapes/transposes, output activation, and unexpected casts or
constant folding. Record the complete checked node list before interpretation.
Original ONNX/checkpoint/NPY/result artifacts remain unchanged. If this finds a
specific semantic mismatch, stop and report it; do not silently repair or
promote. If it is inconclusive, Stage B is the only authorized new export/run.

### Stage B — only if Stage A is inconclusive: one instrumented diagnostic

Pre-declare canonical PyTorch module-hook outputs and their exact ONNX tensor
mapping before execution; if a mapping cannot be made exactly, that branch is
INCONCLUSIVE rather than reinterpreted. Export once with corresponding
intermediate outputs and run the paired CPU comparison once to locate the first
divergent operation. This is a new diagnostic artifact, not a replacement or a
P0-2 retry.

Frozen before any Stage-B result:

- **Checkpoint/model:** `dapi2he-unet-stage25b-epoch20`,
  `resources/models/checkpoints/dapi2he/generator_epoch20.pt`, SHA-256
  `8d275c83bef894f431ade2c149dc43473c6dd9d2548c2eb4b1268a7f7dff802c`;
  strict load, no checkpoint/weight change.
- **Only fixture:** `data/examples/hemit_dapi_ch2_example.png`, SHA-256
  `af0feb349fb43641b35a70c8f6220cccad37e8bcd4c3a4a193d69707f6991d7f`;
  grayscale/channel-2 `/255*2-1`, static `1×1×512×512` FP32. Normalized tensor
  SHA-256 `e6604fd0b7f1ecdfa89d455de9a9dfbf4ec5685b715828af4cbf9e0a2a7ef3e7`;
  saved input NPY SHA-256
  `633c0b1dfcb5573f8e48fb630bffee2f88a9b2551a4da6c6fe4dd6346e9a1f3e`.
  No detector, prior channel, or additional quality fixture.
- **Export/runtime:** FP32, opset 17, `input`/`output`, `dynamo=False`,
  `external_data=False`, CPUExecutionProvider, one thread, no external data;
  Python 3.14.4, torch 2.14.0+cpu, ONNX 1.23.2, ONNX Runtime 1.31.0,
  NumPy 2.5.3. Preserve runner SHA
  `bb8f9d4632955cd0456a13752706ab43b85a42cc15e685c957c4fe62b2797ccb`
  and model-source SHA
  `05353a7753a090c8bdc02686774c810e67040df9802e4df41119551f75c506f4`.
- **Tolerances:** final shape/dtype/finite requirements and
  `allclose(rtol=1e-5,atol=1e-6,equal_nan=False)`, max `<=1e-5`, mean
  `<=1e-6` remain mandatory and unchanged. Compare each mapped intermediate
  with the same fixed allclose tolerance and retain max/mean as diagnostics;
  no relaxed intermediate or final threshold.
- **Execution/stop:** one static Stage A; at most one Stage-B export and one
  paired diagnostic run, no altered retry, resume, fixture shopping, exporter
  tuning, or checkpoint shopping. New outputs are audit-only. Even a passing
  diagnostic cannot retroactively change the original FAIL or authorize
  integration.

## 8. Artifact identity and resource record

### Inputs read

| Path | SHA-256 |
|---|---|
| `docs/research/s4/product/onnx/PREP.md` | `ff6e5ea92b27b3e283579e826212be56db2a97e5f1571564ff3c7afdf57af6d7` |
| `docs/research/s4/product/onnx/P0_2_RESULT.md` | `e04969815ba067857802351001b617ab0240f826e627a75be397654e6a60cbf3` |
| `docs/research/s4/product/onnx/he2dapi/result.json` | `b54a49151179898035ebc72cb60133f7b4766c96c32aa086500ee7cf1d14987b` |
| `docs/research/s4/product/onnx/dapi2he/result.json` | `b6926d7e800228fa3221841ef5d08d7f231f4b02d6a9b4c2ce125ddeadce0556` |
| `docs/research/s4/product/onnx/he2dapi/fixture_input_fp32.npy` | `ec285830eb5d7402d8f281c099e4f5f5bb20765bc5ed0b4bbc743305abf5ce78` |
| `docs/research/s4/product/onnx/he2dapi/pytorch_output_fp32.npy` | `22ab324a5311e57ccd0d89316943a9178ee57d1dad956d2b9fc58ee5c4bd0161` |
| `docs/research/s4/product/onnx/he2dapi/onnx_output_fp32.npy` | `70a727a12ee3da9f4e21c6367ba53b08dabafeff8c6535c2891010a1d1740ce5` |
| `docs/research/s4/product/onnx/dapi2he/fixture_input_fp32.npy` | `633c0b1dfcb5573f8e48fb630bffee2f88a9b2551a4da6c6fe4dd6346e9a1f3e` |
| `docs/research/s4/product/onnx/dapi2he/pytorch_output_fp32.npy` | `9e683be5e069ec8109e3d34e1c2863744cf16bd921d01d48e6339cf956c4dbdc` |
| `docs/research/s4/product/onnx/dapi2he/onnx_output_fp32.npy` | `812aaed6dcfa2e5bf4b7687f50565fbbbe7ea327e831bd914c14955a50d722cf` |
| `scripts/research/s4_p02_onnx.py` (argument-order inspection only) | `bb8f9d4632955cd0456a13752706ab43b85a42cc15e685c957c4fe62b2797ccb` |

### New diagnosis artifacts

| Path | SHA-256 |
|---|---|
| `docs/research/s4/product/onnx/analyze_reverse_parity.py` | `987d3c3dd46b78c240cec11a6a74aa38216fdf3bf510f9f1c806cb20d35f868a` |
| `docs/research/s4/product/onnx/REVERSE_PARITY_ANALYSIS.json` | `800c3fa62df1c24e0b6552645dd98c04fa164e6f9fcbd6e9eb388ec2bd992419` |
| `docs/research/s4/product/onnx/REVERSE_PARITY_DIAGNOSIS.md` | report SHA-256 recorded in the task return |

The final analysis process peak RSS was **121.92578125 MiB**, independently
confirmed by `/usr/bin/time -v` as 124,852 KiB, below 512 MiB.
