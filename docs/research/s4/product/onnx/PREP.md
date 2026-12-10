# S3-036 / P0-2 — selected-artifact ONNX preparation

Date: 2026-12-05 UTC  
Status: **PREPARED, NOT EXECUTED — no checkpoint/ONNX load, export, or inference**

## 1. Frozen scope and identity

Only the two independent selected generators and the two existing in-domain HEMIT
UAT inputs below are eligible. File SHA-256 values were checked statically; file
bytes were not deserialized as checkpoints/models.

| Direction | Model ID | Exact source checkpoint / SHA-256 | Representative 512px fixture / file SHA-256 |
|---|---|---|---|
| H&E→DAPI (`he2dapi`) | `he2dapi-unet-legacy512-epoch200` | `resources/models/checkpoints/he2dapi/generator_last.pt` / `849697d73e9315a558d5963d1fa256e79fdaeefd1eb541017a1f196596f8891a` | `data/examples/hemit_he_example.png`, RGB 512×512 / `323efebd0a2f66dcd44f812b9d55b466ccf4caa6ce4c0b298e9183db661c7528` |
| DAPI→H&E-like (`dapi2he`) | `dapi2he-unet-stage25b-epoch20` | `resources/models/checkpoints/dapi2he/generator_epoch20.pt` / `8d275c83bef894f431ade2c149dc43473c6dd9d2548c2eb4b1268a7f7dff802c` | `data/examples/hemit_dapi_ch2_example.png`, grayscale 512×512 / `af0feb349fb43641b35a70c8f6220cccad37e8bcd4c3a4a193d69707f6991d7f` |

Every historical panCK benchmark, model, ONNX file, external-data file, and result
is excluded. The script neither reads nor writes them. No maxpmx, test945,
detector, prior channel, training, checkpoint selection, quantization, publication,
deployment, or promotion is in scope.

- Selected config/manifest SHA-256:
  `3649bab71a45cfc77ff3e9a7bdd146eeeda69365c7f00620d097b6246be9727f`.
- Inherited P0-1 code-bundle SHA-256:
  `8445d48687578ff4382ff471986dd72de284bd45d50df649eb6303f1d2ec6e67`.
- New runner: `scripts/research/s4_p02_onnx.py`, SHA-256
  `bb8f9d4632955cd0456a13752706ab43b85a42cc15e685c957c4fe62b2797ccb`.
- P0-2 execution-bundle SHA-256:
  `7a2df8e46d8e38ce6a26f909a97a2f76ddbc62da9d8a8a650ff51ea888b9d8d1`;
  this hashes the runner plus the three runtime modules and manifest below in
  sorted-path order as `relative_path + NUL + file_bytes + NUL`.
- Runtime identity is pinned in the runner to `he_dapi.model` SHA
  `05353a7753a090c8bdc02686774c810e67040df9802e4df41119551f75c506f4`,
  `he_dapi.translate` SHA
  `2d7bb614e5474b9026c2066f3adee08711e270bdd87e332fc23132edd2a7871a`,
  and `he_dapi_release` SHA
  `3df585e480d27a81179562f3bbe74d6da9409128db3231c391fb35769a478128`.
- `result.json` is the mandatory source-checkpoint/ONNX SHA binding sidecar: it
  records both SHAs, model ID/direction, source/config code SHAs, fixture and
  tensor SHAs, static shapes, opset, FP32 contract, and output-array SHAs. An ONNX
  file without its matching completed sidecar is ineligible for any later use.

## 2. Pre-registered execution and parity contract

Frozen rule SHA-256:
`2da8aaab3057ec3dad0ee3edc1a7b463713a314a475fb2ebd8206b517e5932a8`.
The canonical rule line is stored verbatim as `RULE` in the runner and checked at
startup. The acceptance criteria below were fixed before any selected-artifact
ONNX result existed:

1. Export separately per direction, in separate Python processes, static
   1×C×512×512 input, FP32 weights/input/output, ONNX opset 17, names
   `input`/`output`, no external data, CPU only. Forward is C=3→1; reverse C=1→3.
   The exact selected state dict loads strictly with no expansion, dropping,
   warm-start substitution, or weight modification.
2. Use the exact package preprocessing used by P0-1:
   - forward: RGB uint8, NCHW float32, `/127.5 - 1`;
   - reverse: preserve grayscale, or select RGB channel 2 (never luma), NCHW
     float32, `/255 * 2 - 1`. No detector or added inference prior is used.
3. On the real reverse 512px fixture, derived replicated-RGB, blue-only-RGB, and
   luma-discordant-RGB encodings must produce bitwise-identical manifest tensors;
   a Rec.601-luma negative control must differ. These are preprocessing checks,
   not extra model-quality fixtures.
4. Compare raw FP32 PyTorch and ONNX Runtime outputs on the one pinned real
   fixture per direction. Require identical shape and `float32` dtype, all values
   finite, `np.allclose(rtol=1e-5, atol=1e-6, equal_nan=False)`, maximum absolute
   difference **<=1e-5**, and mean absolute difference **<=1e-6**. All conditions
   are mandatory. Quantized uint8 differences are diagnostic only, not a gate.
5. Measure each backend with one warmup followed by three timed runs; retain all
   raw millisecond samples and mean/median/min/max. No latency improvement or
   absolute latency pass threshold is claimed.
6. Hard resource envelope: **<=1024 MiB RSS**, **<=55 min per direction**, and
   **<=2 h from forward start through reverse exit**, including any gap. An
   in-process 250 ms RSS watchdog kills on cap breach; `/usr/bin/time -v` is the
   independent record. Expected runtime, export size, latency, and peak RSS are
   **UNKNOWN (unmeasured)**.

This validates artifact identity, preprocessing, numerical parity, and resource
behavior only. It is not model-quality, release, or clinical evidence. The legacy
forward-only `src.models.infer.run_onnx` is deliberately not used; product runtime
integration remains separate work.

## 3. Interpreter and launch gates

- Working directory: `/home/bikash/he-dapi-translator`.
- Interpreter: `.venv/bin/python`, Python **3.14.4**.
- Import-availability/static inspection only found: torch **2.14.0+cpu**, onnx
  **1.23.2**, onnxruntime **1.31.0**, numpy **2.5.3**, Pillow **12.3.0** (`PIL`
  available). The installed exporter statically exposes `dynamo` and
  `external_data`; the runner fixes them to `False`. Actual export compatibility
  and numerical parity remain **UNKNOWN until the approved execution**.
- Before either command: PM records the exact command/log/output paths in
  `docs/LIVE_STATE.md`, confirms no other heavy job, and runs
  `bash scripts/crash_guard.sh --preflight`. Exit 2, non-SAFE status,
  MemAvailable <800 MB, or SwapFree <300 MB means **do not launch**.
- Run forward first. Every model/result/array/log/time output must be absent
  before its command; shell redirection must not overwrite an earlier attempt.
  Start reverse only after forward exit 0, `verdict=PASS`, both internal and
  external RSS <=1024 MiB, and confirmation that the 2 h total cap still permits
  the full 55 min reverse allowance. Never run them concurrently. No network,
  package installation, GPU, Kaggle, or resume.

### Exact setup and preflight commands (not run during preparation)

```bash
mkdir -p docs/research/s4/product/onnx/he2dapi docs/research/s4/product/onnx/dapi2he
bash scripts/crash_guard.sh --preflight
```

### Exact forward command

```bash
/usr/bin/time -v -o docs/research/s4/product/onnx/he2dapi/time.txt timeout --signal=TERM --kill-after=30s 55m env PYTHONDONTWRITEBYTECODE=1 PYTHONHASHSEED=0 PYTHONPATH=.:packages/he-dapi/src CUDA_VISIBLE_DEVICES="" HF_HUB_OFFLINE=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 .venv/bin/python scripts/research/s4_p02_onnx.py --direction he2dapi --execute > docs/research/s4/product/onnx/he2dapi/execution.log 2>&1
```

### Exact reverse command (only after forward passes)

```bash
/usr/bin/time -v -o docs/research/s4/product/onnx/dapi2he/time.txt timeout --signal=TERM --kill-after=30s 55m env PYTHONDONTWRITEBYTECODE=1 PYTHONHASHSEED=0 PYTHONPATH=.:packages/he-dapi/src CUDA_VISIBLE_DEVICES="" HF_HUB_OFFLINE=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 .venv/bin/python scripts/research/s4_p02_onnx.py --direction dapi2he --execute > docs/research/s4/product/onnx/dapi2he/execution.log 2>&1
```

## 4. Outputs and stop conditions

For each `<direction>` (`he2dapi`, then `dapi2he`):

| Path | Content |
|---|---|
| `docs/research/s4/product/onnx/<direction>/selected_fp32.onnx` | Fixed-shape selected FP32 export; SHA recorded in sidecar |
| `docs/research/s4/product/onnx/<direction>/result.json` | Immutable verdict, source/ONNX binding, parity, latencies, self peak RSS, environment, artifact SHAs |
| `docs/research/s4/product/onnx/<direction>/fixture_input_fp32.npy` | Exact normalized model input |
| `docs/research/s4/product/onnx/<direction>/pytorch_output_fp32.npy` | Raw PyTorch FP32 fixture output |
| `docs/research/s4/product/onnx/<direction>/onnx_output_fp32.npy` | Raw ONNX Runtime FP32 fixture output |
| `docs/research/s4/product/onnx/<direction>/execution.log` | Combined stdout/stderr and final summary |
| `docs/research/s4/product/onnx/<direction>/time.txt` | Independent wall/CPU/max-RSS `/usr/bin/time -v` record |

**Stop on the first complete PASS result per direction or any failure.** Failure
includes a missing/mismatched rule, source, checkpoint, manifest or fixture hash;
existing output/resume attempt; export/session exception; external data; wrong
shape/dtype/provider; non-finite output; preprocessing or numerical parity
failure; nonzero/timeout/watchdog exit; RSS >1024 MiB; 55 min direction or 2 h
total wall breach; network/GPU requirement; or host-resource risk. Do not alter
tolerances, fixtures, exporter options, or checkpoints and do not retry in the
same execution window. A forward failure blocks reverse. Any partial/unbound ONNX
is audit-only. Even two PASS results authorize no publication, deployment,
promotion, test945 access, or model-quality claim.

## 5. Preparation checks completed

- Selected checkpoint, fixture, manifest, and runtime source SHAs match §1.
- Runner AST syntax parse: **PASS**. Required imports are locally available.
- No runner execution, checkpoint/ONNX deserialization, model construction,
  export, inference, package/network action, or output model/result creation was
  performed. Readiness is therefore **statically prepared; execution unmeasured
  and gated on PM/host clearance**.
