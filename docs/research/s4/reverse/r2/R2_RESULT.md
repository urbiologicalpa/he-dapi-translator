# S3-035 / R2 — reverse preprocessing parity result

Date: 2026-12-05 UTC  
Verdict: **PASS — preprocessing correctness only; no model-quality claim**

## Frozen control

- Rule SHA-256: `7dbe63cbafc141cd0fce6073d71ce01fe567ae16acd65a268d52f906687f1f2c`.
- `src/models/infer.py::to_dapi_uint8` preserves grayscale and selects RGB channel
  2 (blue). The tested tensor transform is `float32(uint8) / 255 * 2 - 1`, NCHW.
- Selected model metadata: `dapi2he-unet-stage25b-epoch20`, revision `epoch20`,
  generator SHA-256 `8d275c83bef894f431ade2c149dc43473c6dd9d2548c2eb4b1268a7f7dff802c`.
  No checkpoint or model was loaded; detector: none.
- Acceptance threshold: exact tensor-byte, shape, dtype, and range parity for
  equivalent encodings; Rec.601 luma must differ from blue and produce a
  non-equal tensor on the discordant negative control.
- Fixture patch size: 2x4, with no resize/tiling. Nonempty grayscale rate:
  7/8 = 0.875. Dropped rows: 0. test945 remained sealed and was not accessed.

## Matrix result

| Fixture / comparison | Result |
|---|---|
| Grayscale vs replicated RGB | Bitwise tensor, shape, dtype, and range parity: PASS |
| Grayscale vs blue-only RGB | Bitwise tensor, shape, dtype, and range parity: PASS |
| Expected normalized grayscale tensor | Bitwise parity: PASS |
| Luma-discordant RGB via manifest channel 2 | Bitwise parity with grayscale: PASS |
| Luma-discordant negative control | Detected at 8/8 pixels; legacy-luma tensor is NOT equal: PASS |

All four manifest-preprocessed tensors have shape `[1,1,2,4]`, dtype `float32`,
finite range `[-1.0,1.0]`, and tensor-byte SHA-256
`925b6b6cfa44eda4a32b9d071ebed4e702e2aeb334edd145d22a1009caaa99fe`.
The discordant fixture retains the same blue pixels, so channel-2 parity is the
expected positive control. Its Rec.601 luma tensor has distinct SHA-256
`f41d0cb7b95d08fb696c0067e7ccefbf7a2af0f30601dd4f6477c6d14570477a`;
thus an incorrect luma conversion cannot silently compare equal.

## Exact execution

```bash
timeout 30m /usr/bin/time -v env PYTHONHASHSEED=0 CUDA_VISIBLE_DEVICES= OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 R2_MATRIX_OUT=docs/research/s4/reverse/r2/matrix.json .venv/bin/python -m pytest -q -s tests/test_reverse_preprocessing_parity.py
```

Result: exit `0`; **5 passed in 19.81s**. Measured wall time: 25.65 s.
Maximum RSS: 269,344 KiB (263.03125 MiB), below 512 MiB. No GPU, network,
Kaggle, training, model load, source change, or test945 access occurred.

## Source identity

| Source | SHA-256 |
|---|---|
| `src/models/infer.py` | `937b673602c3b061caa27ad473536194bf68b31be0eb62c305b611e802b9acb0` |
| `resources/models/manifest.json` | `3649bab71a45cfc77ff3e9a7bdd146eeeda69365c7f00620d097b6246be9727f` |
| `tests/test_reverse_preprocessing_parity.py` | `017bab62736a4abd36f0742da5510eacb2c209ef9f5a5e5706140b9b4d647767` |
| `docs/research/s4/research/BIDIRECTIONAL_RESEARCH_PLAN.md` | `86708eea894f538c7da83966b503a8d3fdcc152043cfc98204c524afa28a49f2` |
| `docs/research/s4/S4_EXECUTION_DECISION.md` | `dc517f77faf998511552af49e59cc5639798d3c311cb9314040dbbc1d57d2c40` |

## Output identity

| Output | SHA-256 |
|---|---|
| `docs/research/s4/reverse/r2/fixture_manifest.json` | `e2242e634d0a1ed2d588e83db679b60abcee14798a6ade33c8053f9900a1c23f` |
| `docs/research/s4/reverse/r2/matrix.json` | `92d499fef780b9f3f26e27a71ca234331a3b3873520156182f2d94a18cd45174` |
| `docs/research/s4/reverse/r2/execution.json` | `9781dcf7b36471311d6d6f2945b752d3c6725aaa7eda755e3b5ab5e418137e64` |

`SHA256SUMS` additionally binds this report and all other R2 artifacts. No
shared ledger, tracker, claim, live-state, source, or git state was modified.
