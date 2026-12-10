# S3-041 — reverse ONNX operator diagnostic result

Date: 2026-12-07 UTC  
Verdict: **INCONCLUSIVE — instrumented graph/name provenance gate failed before ONNX Runtime execution**  
Original P0-2 reverse verdict: **FAIL UNCHANGED**

## 1. Execution and first-divergence decision

The exact command in `PREP.md` was executed **once**, after PM documentation and
the reported SAFE preflight. It exited **2** by the pre-registered fail-closed
path. No second run, resume, graph repair, export-option change, checkpoint change,
fixture change, mapping change, tolerance change, or output overwrite occurred.

**First divergent node/operator: UNKNOWN.** No mapped allclose/max/mean comparison
was eligible or executed. Therefore:

- first contract divergence: **UNKNOWN / not available**;
- first bitwise backend difference: **UNKNOWN / not available**;
- per-node `allclose`, maximum absolute difference, and mean absolute difference:
  **N/A, not measured**;
- nodes 20 (`dec1.0/ConvTranspose`), 21 (`Tanh`), 23 (`Add`), and 25 (`Div`):
  **not localized by this run**.

This is a diagnostic instrumentation/provenance failure, not evidence that any
model operator passed or failed numerical parity.

## 2. Identity, graph provenance, and original-event reproduction

The checkpoint, fixture, original ONNX/result/NPY artifacts, source files, and
original runner all matched their frozen SHA-256 identities. The normalized input
file reproduced the original input NPY exactly, including file SHA-256
`633c0b1dfcb5573f8e48fb630bffee2f88a9b2551a4da6c6fe4dd6346e9a1f3e`.

| Check | Result |
|---|---|
| Same static input | **PASS** |
| Opset 17 / no external initializers | **PASS** |
| Same 28 serialized initializer protobufs | **PASS** |
| Instrumented node count / declared output count | 26 / 24, as expected numerically |
| Exact declared output-name set | **FAIL** |
| Original `output` ValueInfo preserved | **FAIL** |
| Same 26 serialized NodeProto records | **FAIL** |
| PyTorch final output bitwise identical to saved original | **PASS** (`true` in result; independently rechecked from NPY) |
| ONNX final output bitwise identical to saved original | **NOT EVALUATED** — no ORT session/run |
| Topological backend comparisons | **NOT EVALUATED** — provenance gate stopped first |

A read-only post-run protobuf inspection found that the legacy exporter assigned
new debug names such as `input.1`, `onnx::Tanh_70`, and final output `75`, rather
than preserving the frozen internal names and final `output`. This renamed node
outputs and downstream references; many module node names also differed. The
operator types and attributes remained aligned and all initializer protobufs were
unchanged, but the strict serialized-node/name contract failed as designed.

This explains the **technical gate failure only**. It does not explain the original
27 numerical failures and does not justify post-hoc remapping of these generated
names.

## 3. Per-node evidence and SHA-256

All 24 saved PyTorch arrays passed the runner's expected-shape, FP32, and finite
checks before export. The hashes below are SHA-256 over contiguous raw array bytes,
the same representation pre-registered for backend comparisons. There are no ONNX
intermediate NPY files because the run stopped before creating an ORT session.
Accordingly, every backend comparison is **N/A**, not zero and not PASS.

| Node | Operator / capture | PyTorch raw-array SHA-256 | ONNX SHA / allclose / max / mean |
|---:|---|---|---|
| 0 | Conv / `enc1[0]` | `f92a536eb5641b345fa35fd27c8093ac4e78899c16ba57ae6d3194d56a059f80` | N/A — not run |
| 1 | LeakyRelu / `enc1[1]` | `3956fe2f09a2838102a912f81dbb10e8c40e2bcad8ed5c8ace12a17786221d18` | N/A — not run |
| 2 | fused Conv+BN counterpart / `enc2[1](enc2[0])` | `b162728845ddf82a679a0fc10a61b62c8bf7b22b3ee84ee46fb206e579bc4c2b` | N/A — not run |
| 3 | LeakyRelu / `enc2[2]` | `5ed4f7f1234afddbb277ad3d0997e2fb870f418eedbcdaecdcb825abff2cf80f` | N/A — not run |
| 4 | fused Conv+BN counterpart / `enc3[1](enc3[0])` | `dccbe7a551e53ca68977115f92cd6f4a275a30e75523a75d85972b6c46942163` | N/A — not run |
| 5 | LeakyRelu / `enc3[2]` | `18c5225bbe3a0146eaea40afa55f7acad39bdacc1596aa3b55e2524b53ed8539` | N/A — not run |
| 6 | fused Conv+BN counterpart / `enc4[1](enc4[0])` | `a8f9aba89479cf1bfe8fbc709ab7fad435f7b560ed322375aac5caf417c45ac8` | N/A — not run |
| 7 | LeakyRelu / `enc4[2]` | `8b00d6d51a1e96ec8c6e2bd0f6fd0c2d78c7055d8cdac9d0201e11db4a14fe2d` | N/A — not run |
| 8 | ConvTranspose / `dec4[0]` | `c896a7bb3caf35bbe47bdef7c2e348c1d99bd97c422572bb253f62c45c9be517` | N/A — not run |
| 9 | BatchNormalization / `dec4[1]` | `255e8b4aa019cad4bd2fb3eb41aba5384c938e28f5017a51887bbcb034c7ff6f` | N/A — not run |
| 10 | Relu / `dec4[2]` | `0ae1f069a6063e8a05842a5bc91e7da4a50c3b0c7221aeedf88080ceeb9a7f52` | N/A — not run |
| 11 | Concat / `cat(d4,e3)` | `0d1aa0f208306692f5a27d52922c851cfc004d4d3bba0128afee72568b4741db` | N/A — not run |
| 12 | ConvTranspose / `dec3[0]` | `45f92f1ad24c52257917b9e5581443fd2b2d90f9e02283a698bcfdb8ada8e760` | N/A — not run |
| 13 | BatchNormalization / `dec3[1]` | `0cd0f668352b00c5209c3e84ebc95e14cd11216bc4fa083b1f08cc3958161a17` | N/A — not run |
| 14 | Relu / `dec3[2]` | `13ad43dd35b737095081b903044465eab3936da491befbbb286547d939180b7a` | N/A — not run |
| 15 | Concat / `cat(d3,e2)` | `b31fd96ecb8965d15131be78ea6d9441d2a20554a78ce8f254d5e45d98633778` | N/A — not run |
| 16 | ConvTranspose / `dec2[0]` | `0bf91cd8a9ea8d1787d6091cc4a2ecd5dddffa93bcda656c86f5a6b42e57551d` | N/A — not run |
| 17 | BatchNormalization / `dec2[1]` | `fc133003665c127ebe9a3c692bd738b331d837ac3718ffcc0a490ceaafa0b85a` | N/A — not run |
| 18 | Relu / `dec2[2]` | `38d4fcb4a71746ba37abecc442514388727634b4c6c770ff95a5d1bf0f75db09` | N/A — not run |
| 19 | Concat / `cat(d2,e1)` | `480f09b876c834195580d284dcc06b7cc356ba1725bd423171f6fdf8e45ddc38` | N/A — not run |
| **20** | **ConvTranspose / `dec1[0]`** | `699a4d06cef03d03481cf967fd1b5c8759f79726fe0eeb3bbbf2e91d9896447a` | **N/A — not run** |
| **21** | **Tanh / `dec1[1]`** | `2fb58a7685cda726ef8f5d9158a8366d82ca7ab2f08fecb401c38888d87b2bc3` | **N/A — not run** |
| 22 | Constant scalar 1 | no runtime NPY | serialized graph/constant identity **PASS** |
| **23** | **Add / `n021 + 1`** | `778dba3e4744cfac09363302e53dd5d6b7315ce5cde59a1226988447c2856f28` | **N/A — not run** |
| 24 | Constant scalar 2 | no runtime NPY | serialized graph/constant identity **PASS** |
| **25** | **Div / `n023 / 2`** | `da533823130b049d384cf476a91256b70466a74e410601e92aef4697e6f04cf6` | **N/A — not run** |

Node 25's saved PyTorch NPY file SHA-256 is
`9e683be5e069ec8109e3d34e1c2863744cf16bd921d01d48e6339cf956c4dbdc`, exactly the
original P0-2 PyTorch output NPY SHA-256. This supports only PyTorch final-output
reproduction; it supplies no ONNX intermediate evidence.

## 4. Resources and immutable run artifacts

- Wall time: **58.02 seconds** (`0:58.02`), below 55 minutes.
- Self peak RSS: **657.8828125 MiB**.
- Independent `/usr/bin/time -v` maximum RSS: **673,672 KiB = 657.8828125 MiB**.
- Resource gate: **PASS** (<1024 MiB); process exit: **2 / INCONCLUSIVE**.

| Artifact | SHA-256 |
|---|---|
| `operator/result.json` | `fdb70c88ddc9412db50d307e0411c34475af7301ab94892472770094ef1643d2` |
| `operator/instrumented_fp32.onnx` | `0e4898c50e2d9b107b7802dbce3060ee8bfe764b94544c907211dca38b74afbf` |
| `operator/execution.log` | `28790e8c3b324586cd7cf8c52bb6874fe1fa63130ae591bac36c4359ef2c09d1` |
| `operator/time.txt` | `3d802d53a818436384be4ab504367fe8ca18169d853740237954c27398e766bc` |
| `operator/PREP.md` | `a623c834c71368bc4a5d674378325d6b81ec64bc85bb1dc3b157775e1355b6fd` |
| Diagnostic runner | `af467ffd5037478392db6f1fd8a0ec9c7686f24758faddb6b3623992f546e463` |

## 5. Original verdict and smallest justified next step

The original reverse P0-2 **FAIL is unchanged**. S3-041 provides no operator-level
numerical localization and no integration, promotion, publication, deployment, or
tolerance-change basis.

**Smallest justified next step: stop and preserve this INCONCLUSIVE record.** Do
not remap the generated tensor names post hoc, repair the exported graph, or rerun
S3-041. No model-engineering change is justified by this result. If another
instrumentation design is desired, it requires a separate static design review,
fresh pre-registration, and owner/PM approval; it cannot be treated as a resume or
retry of this run.
