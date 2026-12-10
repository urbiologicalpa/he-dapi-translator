# S3-030 — Bidirectional product, same-SHA, and UAT audit

Date: 2026-12-05 UTC  
Task: `S3-030` under `docs/program/SPRINT-04_PLAN.md`  
Machine-readable matrix: [`BIDIRECTIONAL_PRODUCT_MATRIX.json`](BIDIRECTIONAL_PRODUCT_MATRIX.json)  
Status: **AUDIT ONLY — NO SOURCE CHANGE — NO DEPLOY — NON-CLINICAL**

## 1. Verdict

**Overall same-SHA verdict: FAIL.** This is a per-direction requirement, not a
request for forward and reverse to share weights. The local FastAPI/eval path
verifies the correct, distinct forward and reverse artifacts. That assurance does
not extend across UI, packages, Docker images, HF, or ONNX.

**Both-direction product verdict: FAIL as a releasable product; PARTIAL as a local
research patch demo.** A real reverse checkpoint exists and the local API resolves
it correctly. The reverse artifact is missing from `he-dapi`/napari/HF resolution,
the recorded published PyPI package is stale, selected-artifact ONNX parity is
absent, persistent output provenance and OOD/abstention are absent, and there is
no validated WSI product or real SVS/OME-TIFF UAT.

The scientific release status is independently unchanged: the selected models are
research controls/defaults, not promoted release candidates. H1/H4/H5 remain
pending. This audit supplies no efficacy claim, promotion, production approval,
or test945 evidence.

### What is already correct

- `resources/models/manifest.json` has independent forward and reverse entries,
  and both local files exist with exactly their declared SHA-256 values.
- FastAPI verifies the selected file before `/translate`; it reports the actual
  model ID/SHA in response headers and returns 503 for an unavailable model.
- Forward and reverse preprocessing in the PyTorch API path matches the manifest:
  RGB `/127.5 - 1` forward; grayscale or RGB blue-channel DAPI `/255 * 2 - 1`
  reverse.
- `/translate/wsi` returns **501**, rather than pretending to process a slide.
- React displays `SYNTHETIC` and not-for-diagnosis text; the built frontend says
  whole-slide inference is unavailable.
- One in-domain 512 px input/output pair per direction has matching recorded
  model, input, and output hashes.
- Production declares a `production` GitHub Environment, and repository policy
  requires a human to approve it. No environment approval was simulated here.

## 2. Scope and method

Read-only inspection covered the direction router, model manifest and files,
FastAPI `/models`, `/translate`, `/translate/wsi`, React source/dist, both Python
packages and local wheels, Docker/Compose, HF references, ONNX export/runtime and
benchmark records, synthetic labels, uncertainty/OOD/abstention, resource guards,
patch/WSI evidence, and staging/production workflows.

Constraints observed: no source edits; no network; no full test suite; no real or
synthetic model/checkpoint/ONNX load or inference; no GPU/Kaggle/test945/deploy/
git command. Writes were confined to `docs/research/s4/product/`. Remote PyPI,
GHCR, HF, and GitHub Environment settings were **not** re-queried, so recorded
remote state is labeled as such rather than presented as a fresh remote check.

Source snapshot read without a git command: `.git/refs/heads/main` =
`cb984f3d8b2d6b840067c86edf0453ac24d42fc8`. Cleanliness was not asserted.
MemAvailable was 1248 MB before focused checks and 1083 MB afterward; SwapFree
was 1904/1899 MB. Checks stayed lightweight.

## 3. Canonical artifact identity

Manifest: `resources/models/manifest.json`, SHA-256
`3649bab71a45cfc77ff3e9a7bdd146eeeda69365c7f00620d097b6246be9727f`.

| Direction | Artifact each manifest-aware local surface should load | Expected SHA-256 | Observed | Result |
|---|---|---|---|---|
| H&E→DAPI | `resources/models/checkpoints/he2dapi/generator_last.pt`; `he2dapi-unet-legacy512-epoch200` | `849697d73e9315a558d5963d1fa256e79fdaeefd1eb541017a1f196596f8891a` | identical | **PASS** |
| DAPI→H&E-like | `resources/models/checkpoints/dapi2he/generator_epoch20.pt`; `dapi2he-unet-stage25b-epoch20` | `8d275c83bef894f431ade2c149dc43473c6dd9d2548c2eb4b1268a7f7dff802c` | identical | **PASS** |

The forward object-evaluation container is separately named
`resources/models/checkpoints/he2dapi/checkpoint_epoch200.pt`, SHA-256
`6789d7d244cc6ac93dffd98a30ed2c17498aa7ee6081560dedac5173b44042aa`.
It must not be silently confused with the generator-only container. The 46/46
tensor-equivalence statement is historical evidence in
`docs/MODEL_CARD_LEGACY_DRAFT.md` (current file SHA-256
`28d5d38fdb46f9cb888dbe74612a58545d6e858e62ec5879f954f2411cab6f4e`);
this audit did not reload tensors.

The older reverse `dapi2he_ch2_1024/generator_last.pt` has SHA-256
`1e9bbf2bb5a8bf8c224ab1eac539df13f19cfe2292dd2772423c5b6dd9689bc2`
and is **not** the selected manifest artifact. Thus “missing reverse” means
missing from package/HF distribution paths, **not** missing from the repository.

## 4. Surface audit

### 4.1 Router and FastAPI

Evidence: `src/backend/main.py` SHA-256
`d6f834a66c27fba18100890f3db9dcbaee0b77ec9acdb64a3aa568be7d2242a0`;
`src/models/infer.py` SHA-256
`937b673602c3b061caa27ad473536194bf68b31be0eb62c305b611e802b9acb0`.

| Surface | What actually loads / happens | Verdict |
|---|---|---|
| Auto router | Chroma chooses a direction, then the backend resolves that manifest entry. Explicit direction bypasses the heuristic. | **PARTIAL / P1.** A direct blue-only pseudocolor-DAPI probe returned `he2dapi`; there is no confidence, blank/OOD guard, or abstention. |
| `GET /models` | Reads the manifest, streams each selected file through SHA-256, and returns model ID, path, expected/actual SHA, and readiness. | **PASS locally for both.** Direct check returned both `ready=true` with exact SHAs. |
| `GET /health` | Same artifact checks; returns `ok/ready=true` only when both match. | **PASS for current local files, P1 deployment gap.** It still returns HTTP 200 when degraded, so `curl --fail` can treat a model-less container as healthy. |
| `POST /translate` forward | Verifies and loads the legacy generator; returns `X-Model-Id`, actual `X-Model-SHA256`, direction, and synthetic warning. | **PASS identity; P1 behavior gaps.** No input padding for small non-16-multiple dimensions and the checkpoint is reconstructed/reloaded per tile/call. |
| `POST /translate` reverse | Verifies and loads Stage2.5b epoch20; grayscale is preserved and RGB uses channel 2. | **PASS identity; P0 safety gaps.** No OOD/hallucination abstention or persistent output provenance. |
| `POST /translate/wsi` | Loads nothing; direct check returned HTTP 501 with a patch-only message. | **EXPECTED CLOSED, but WSI requirement FAIL / P0.** |

The 64 MB upload limit, 16 MP decode limit, RAM-based 429, and one-inference
semaphore are real. They are not a complete resource boundary: upload/decode work
is outside the inference semaphore, resource-probe exceptions fail open, request
timeouts and disk budgets are absent, and model reloading multiplies cost.

### 4.2 React UI

Evidence: `src/frontend/src/App.jsx` SHA-256
`5af9e6c785ec89f29e226961317eb0fb63efc832ed93070701805ac8b4a0d9fb`;
served bundle `src/frontend/dist/assets/index-Dr9XoD4-.js` SHA-256
`65dac8e1c343b9217fd83487a9a48a4c74979e3ca3da02229bc4e2b93acc5dad`.

The UI indirectly uses whatever the backing API verifies; it does not select a
checkpoint itself. The built bundle contains `whole-slide inference unavailable`
and `SYNTHETIC`, and does not contain `.svs`, `500 MB`, `Whole-slide view`,
`model_id`, `sha256`, or `X-Model-SHA256` strings.

**Verdict: PARTIAL / P1.** The UI reports only ready/unavailable, not the actual
model ID/SHA. It stores the requested direction instead of the response's
`X-Direction`, ignores model response headers, and offers a raw download without
persistent synthetic labeling. `src/frontend/README.md` SHA-256
`87827f2b8baaf6179420e4578268794509dc830135aab0c223d912877f8526d2`
still advertises removed SVS/500 MB/whole-slide viewer capabilities; the unused
`WsiViewer.jsx` is only a single-image OpenSeadragon wrapper, not WSI inference.

### 4.3 `he-dapi`, napari, PyPI, and HF

Evidence: `packages/he-dapi/src/he_dapi/model.py` SHA-256
`f6292cc28d1a20386bd4384283bc0d63f6af3a3794296d2ec9961a2f188079ab`;
`translate.py` SHA-256
`6c535f507868b376550db884921424deb73a11e4f0d6a4b3edc079ec06c12df7`;
napari `_widget.py` SHA-256
`2aa25cdff8d277b45a97652668c065a416a5d9f9b07f53470a9ae92821cb0e71`.

| Surface/direction | Actual resolution | Verdict |
|---|---|---|
| `he-dapi` 0.1.2 source, forward | HF `urbiologicalpa/he-dapi-translator/he2dapi_unet_epoch200.pt`; default downloads pinned to `849697d7…f8891a`. | **PASS source identity.** Explicit local `weights=` bypass SHA verification / P1. |
| `he-dapi` 0.1.2 source, reverse | None. `dapi2he` is absent from `WEIGHT_FILES` and `WEIGHT_SHA256`; `build_model` rejects it. CLI still lists the choice. Translation code is forward-only. | **FAIL / P0.** |
| napari forward | Delegates to whichever `he-dapi>=0.1.0` is installed. | **CONDITIONAL / P1.** Dependency permits stale artifact versions; no SHA is displayed. |
| napari reverse | Widget offers `dapi2he`, then `he-dapi` rejects it. | **FAIL / P0.** README admits unavailability, but runtime exposes a broken option. |
| Recorded published PyPI | `docs/MODEL_CARD.md` says 0.1.1 remains epoch169 and 0.1.2 publish is pending. Local 0.1.1 wheel inspection confirmed epoch169. | **FAIL stale / P0, not a fresh remote query.** |
| HF forward | Package and model card pin epoch200; recorded HF commit `30f820b58367a6eec1dcab1464bb106dac3dc57c`. | **PASS recorded identity; not remote-rechecked.** |
| HF reverse / Space | No reverse weight filename in package; `.github/workflows/cd-staging.yml:94-105` is a TODO, not a Space upload. | **FAIL or unverifiable / P0.** Historical static-Space prose has no auditable source/artifact pin in this repo. |

Local wheel identities:

- `he_dapi-0.1.1-py3-none-any.whl` SHA-256
  `edfd734ff4772d298d6179d78ff176dddb56770dd1b5da47d71719f55501a61d` —
  contains epoch169.
- `he_dapi-0.1.2-py3-none-any.whl` SHA-256
  `99f5ba85c44e6cf68848d7883083d31b1e8e89403776d5e79b948f18de303da9` —
  contains epoch200, still no usable reverse.
- `napari_he_dapi-0.1.2-py3-none-any.whl` SHA-256
  `7b632e607feb755f60fa36a9c0f2ed053bc26734ccedd8e924bc4f380610583a` —
  retains the reverse widget choice.

### 4.4 Docker and deployment references

Evidence: `docker/Dockerfile` SHA-256
`f5899d5458366e29504c2f76138076ba66b4792e63d716fc92b13686c33bed69`;
`.dockerignore` SHA-256
`5255955d3387c4da7aa281cd7186f411914491ccd8ff625fafd78d136fd59014`;
root `docker-compose.yml` SHA-256
`14b0f90b18ce117d63cae06c20225fff4714f665adab27bfdbd8a1c726c3954e`.

The image contains the manifest but intentionally excludes checkpoints. Root
Compose bind-mounts the local checkpoint directory read-only, so a container run
from this checkout **would conditionally resolve the same two local SHAs**. The
image alone is not ready, and no image/container was built or run in this audit.
`docker/docker-compose.yml` is a second, drifted configuration that mounts all of
`resources/models` read-write and sets an unused `MODEL_PATH`.

**Verdict: CONDITIONAL PASS for source wiring; published image NOT VERIFIED.**

### 4.5 ONNX

Evidence: `src/models/export_onnx.py` SHA-256
`2d9e737d5d6fe578580a5793248ff01287d3095d47d200ebef8c1239336e1aa7`;
`scripts/benchmark_infer.py` SHA-256
`81ee9e3629a2d105fc52149859b41b66eb724c169d7b82eda2df258d6ff034d9`;
`docs/benchmark_infer.json` SHA-256
`a657416115712862ecb9f249f31d694be786bd52287e347792ae6c101650e60e`.

The benchmark record names
`he2dapi_dapi_1024/checkpoint_last.pt` and
`dapi2he_1024/checkpoint_last.pt`. Those are the **panCK ch0** artifacts, not the
selected DAPI forward/reverse files. Consequently the recorded FP32 parity and
latency numbers cannot certify the selected artifacts. Existing ONNX files are
not in the model manifest and have no selected-source SHA binding:

- forward bench ONNX `9f77269f1386055adb61b089a4334a1d464245da20e2563e47b48043d7f9c5e7`;
  external data `4f416ad2ba311a4a69fda5e8f2f316070ffa3e1a32f6afc01b52f1c463462c2f`.
- reverse bench ONNX `1370396f1b40043eb2363fa7763840acfee7288077aea7d05953af67ee8110f1`;
  external data `fb24514cd69a2c643c5dc76d70714e696e7ea3914f85ef8e7057eab6b0921327`.

`export_onnx.py` defaults to the correct forward checkpoint but writes no source
SHA/provenance. `run_onnx` verifies only file existence, has no direction/model ID
or expected SHA, and always applies 3-channel H&E preprocessing. It therefore
cannot implement the selected reverse contract. `docs/BENCHMARK.md` SHA-256
`663e259422b0b71313ed3fba885c48151cacf040928599e4e884ad14998c52f8`
still says “ship ONNX FP32”; that is not an eligible release decision on this
evidence.

**Verdict: FAIL / P0 for both directions.** No ONNX model was loaded in this
audit.

### 4.6 Synthetic labels, uncertainty, OOD, and abstention

The UI badge/disclaimer, synthetic download filename, and API `X-Warning` are
useful but not a persistent watermark. Downloaded PNG bytes and package/napari
outputs do not carry a visible synthetic label or embedded model ID/SHA/direction
metadata. Reverse needs explicit **H&E-like visualization** labeling, not just a
filename.

`src/models/infer.py:271-272` contains only a comment for future MC-dropout
variance. There is no calibrated uncertainty, OOD rejection, schematic/blank
input guard, typed abstention, or product connection to the fail-closed human
review route. Existing maxpmx results are evaluation evidence, not runtime OOD
protection.

**Verdict: PARTIAL labeling / P0; MISSING uncertainty-OOD-abstention / P0.**

### 4.7 Resource guards and WSI implementation risk

Patch tiling has ragged/small-image tests and a 512 MB merge guard. Streaming
merge uses float32 canvas and weight memmaps plus a uint8 final memmap: before
compression that is approximately **9 bytes/pixel forward** and **17 bytes/pixel
reverse**, with no disk preflight. At 40k×40k, reverse scratch can approach
27.2 GB. RAM claims therefore do not establish a safe total resource envelope.

`src/utils/wsi_loader.py` SHA-256
`413ef32003bf015ddb09c3ad91467cbc7f3ebe8b83353af388cd1e045a56a0fc`
can fall back to full-frame reads and, on region-read failure, return a zero
tile. `src/utils/tiling.py` SHA-256
`1b0f4fb87198b00c10ce97ec76b190e7922217b5cb82603eacd9cc7c46967677`
writes a single-level TIFF, not a validated pyramidal OME-TIFF/DZI product. The
CLI WSI path accepts caller-selected weights without manifest verification and
reloads the model per tile.

**Verdict: patch guards PARTIAL / P1; CLI WSI UNVALIDATED-UNSAFE / P0.** Keeping
FastAPI WSI disabled is the correct current behavior.

## 5. UAT evidence and missing acceptance

### 5.1 Patch UAT — limited pass

Artifact: `docs/p0_1_in_domain_uat.json`, SHA-256
`8ff8371291c99a6566474342630f0f335417a6c2faad3961c31f6b26690198d7`.
The following recorded hashes were recomputed and match:

| Direction | Input SHA-256 | Output SHA-256 | Model SHA-256 |
|---|---|---|---|
| Forward | `323efebd0a2f66dcd44f812b9d55b466ccf4caa6ce4c0b298e9183db661c7528` | `d2a449345dad13ebdd34c5a6ea92e7dee96feaeb65792d17890f760c0303cf5a` | `849697d7…f8891a` |
| Reverse | `af0feb349fb43641b35a70c8f6220cccad37e8bcd4c3a4a193d69707f6991d7f` | `d56a645ddc8b5fb64aea25009a2db5b2fbe04327d3bd3e7c7c3eee5af256a42c` | `8d275c83…f802c` |

This proves one real artifact-level 512 px case per direction. It is not current
browser/container/PyPI acceptance, multi-source representative UAT, signed human
UAT, OOD/abstention coverage, or release-quality evidence. The historical quick
UI UAT used external/schematic OOD inputs and is usability evidence only.

### 5.2 Real SVS and OME-TIFF UAT — missing

A real input exists: `data/raw/wsi/CMU-1.svs`, 177,552,579 bytes, SHA-256
`00a3d54482cd707abf254fe69dccc8d06b8ff757a1663f1290c23418c480eb30`.
No hashed real-SVS output/UAT result with coverage, seam, RSS, disk, latency, or
failure evidence was found in docs or logs. The other WSI fixtures are synthetic
2048 px PNGs. No real OME-TIFF UAT input/output was identified.

Required future evidence for each direction and each real format:

1. Input/manifest/checkpoint SHAs, dimensions, levels, and backend/version.
2. Complete native-resolution coverage, ragged-edge and no-seam assertions.
3. Pyramidal OME-TIFF/DZI output and actual viewer tile requests.
4. Peak RSS, scratch/final disk, latency/throughput, timeout and failure injection.
5. Persistent synthetic/provenance labels and abstention behavior.
6. Execution on a separately resourced worker, not this 3.7 GB host.

### 5.3 Staging/production acceptance — placeholders and same-SHA defect

Evidence: staging workflow SHA-256
`11bd1d2d44178148992a1cc3d2b2a8879f8cee4f6ff24ba6119630e72e25c9ab`;
production workflow SHA-256
`5c69f74a3077a5ea92dccb1b1bd8f7fcd0a1dec0056074ef6d11e2c485cf25f1`.

The staging step named “Smoke /health + /models + dummy /translate” calls only
`/health` and `/models`; it does not translate. Both endpoints can return HTTP 200
with unavailable models. The UAT checklist is echoed text and HF sync is TODO.
None is executed acceptance evidence.

Production declares `environment: production` and policy requires manual approval,
but the workflow tries the tag-SHA image and then falls back to mutable
`:staging`, selecting a local image with `grep`. That does not prove same-SHA
promotion. Hosted post-deploy health is also a placeholder. Actual GitHub
required-reviewer configuration was not queried.

**Verdict: manual approval DECLARED, not remote-verified; staging UAT PLACEHOLDER;
production same-SHA enforcement FAIL / P0.** No deployment or promotion occurred.

## 6. Prioritized gaps and minimal implementation tasks

The commands below are **proposed verification commands for later implementation,
not commands executed by this audit**. Real model, container, and WSI runs need
resource clearance. Publishing, production, H1/H4/H5, and human-scored UAT remain
human-gated.

### P0 — release/product correctness blockers

#### P0-1: Close per-direction artifact identity across distribution surfaces

**Minimal task:** introduce one versioned release-manifest resolver shared by API
and packages; add reverse HF filename + `8d275c83…f802c`, direction-specific
preprocessing, independent evidence/gate status, and fail-closed override
semantics. Hide napari reverse until resolution succeeds. Build new packages, but
publish only with owner H5 approval.

```bash
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=.:packages/he-dapi/src:packages/napari-he-dapi/src \
  .venv/bin/python -m pytest -q -p no:cacheprovider \
  tests/test_release_manifest.py packages/he-dapi/tests packages/napari-he-dapi/tests \
  -k 'not widget_importable'
```

#### P0-2: Re-export and certify ONNX from the exact selected checkpoints

**Minimal task:** separate forward/reverse FP32 exports; record model ID, source
checkpoint SHA, ONNX SHA, direction and preprocessing in the manifest; implement
direction-aware ONNX runtime and fixed-input numerical parity. Exclude all old
panCK bench artifacts from releases.

```bash
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=. .venv/bin/python -m pytest -q -p no:cacheprovider \
  tests/test_onnx_artifact_identity.py
# After resource clearance, benchmark each exact manifest checkpoint with
# scripts/benchmark_infer.py --direction <direction> --checkpoint <manifest-path>.
```

#### P0-3: Keep WSI closed until a bounded worker and real-format UAT exist

**Minimal task:** manifest verification, bounded queue/deadlines/disk, robust
SVS/OME-TIFF reads that error instead of zero-filling, coverage/seam tests,
pyramidal output and viewer. Until then label CLI WSI experimental and fail
closed on loader errors. Real UAT belongs on a separately resourced worker.

```bash
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=. .venv/bin/python -m pytest -q -p no:cacheprovider \
  tests/test_wsi_contract.py tests/test_resource_guards.py \
  -k 'wsi or tiling_ragged_and_small_images'
# Future worker only:
/usr/bin/time -v env PYTHONPATH=. python scripts/uat_wsi.py \
  --svs data/raw/wsi/CMU-1.svs \
  --svs-sha256 00a3d54482cd707abf254fe69dccc8d06b8ff757a1663f1290c23418c480eb30 \
  --ome-tiff <REAL_OME_TIFF> --direction both \
  --out docs/research/s4/product/wsi_uat.json
```

#### P0-4a: Persist synthetic and artifact provenance in every output

**Minimal task:** add visible synthetic/H&E-like labeling plus embedded model
ID/SHA/direction/preprocessing metadata to API, download, package and napari
outputs; test the bytes, not only response headers or UI badges.

```bash
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=. .venv/bin/python -m pytest -q -p no:cacheprovider \
  tests/test_output_provenance.py
```

#### P0-4b: Implement explicit QC/OOD/abstention instead of placeholder confidence

**Minimal task:** pre-register direction-specific input QC and abstention behavior
using existing validation/OOD fixtures; return a typed abstention with no generated
pixels and route to human review. Do not call the MC-dropout comment uncertainty.

```bash
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=. .venv/bin/python -m pytest -q -p no:cacheprovider \
  tests/test_input_qc.py
PYTHONPATH=. python scripts/uat_patch.py --direction both \
  --cases <REGISTERED_UAT_CASES> --include-ood-abstention \
  --out docs/research/s4/product/patch_uat.json
```

Threshold/protocol selection belongs in S3-032/S3-033; human review remains H1.

#### P0-5: Make staging acceptance real and production promotion exactly same-SHA

**Minimal task:** remove mutable-staging fallback, require the exact GHCR SHA
image/digest, make readiness fail HTTP when either model is unavailable, execute
both-direction real artifact staging smoke with SHA/provenance assertions, and
implement hosted health/rollback checks. Preserve the manual production gate.

```bash
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=. .venv/bin/python -m pytest -q -p no:cacheprovider \
  tests/test_deploy_workflow.py tests/test_readiness.py
# No production command is authorized by this audit.
```

### P1 — correctness, safety, and acceptance depth

1. **P1-1 Router/preprocessing/model cache:** default to explicit direction; make
   auto advisory with QC/abstention; unify padding/tiling across API/package;
   cache verified models within a bounded memory budget.
   Verify with `tests/test_direction_router.py`,
   `tests/test_api_patch_shapes.py`, and `tests/test_inference_cache.py` using
   `PYTHONDONTWRITEBYTECODE=1 ... -p no:cacheprovider`.
2. **P1-2 Complete resource/failure controls:** bound upload/decode concurrency
   and memory, add deadlines and scratch/output disk checks, fail closed on
   production resource-probe errors, and test 413/429/503/timeout/disk-full.
   Verify with `tests/test_resource_guards.py` and
   `tests/test_api_failure_injection.py`.
3. **P1-3 Real multi-surface UAT:** show response model ID/SHA/direction and
   quality/abstention in UI, consume response headers, and run a frozen multi-case
   API/browser/package/napari matrix with ragged inputs, bad artifacts, OOD and
   provenance downloads. Verify `npm --prefix src/frontend run build`,
   `tests/test_ui_api_contract.py`, and a hashed `patch_surface_uat.json`.
   Human-scored UAT is not replaced by automation.

### P2 — drift and maintainability

**P2-1:** after behavior is fixed, align frontend README, model card, benchmark
and Compose files; remove/isolate dead WSI UI and label historical panCK ONNX
benchmarks invalid for selected-artifact decisions. Verify with a focused
`tests/test_product_docs_contract.py` and `docker compose config --quiet`.

## 7. Focused checks executed

Command (model-loading tests expressly deselected):

```bash
env PYTHONDONTWRITEBYTECODE=1 \
  PYTHONPATH=.:packages/he-dapi/src:packages/napari-he-dapi/src \
  TMPDIR=docs/research/s4/product/tmp \
  .venv/bin/python -m pytest -q -p no:cacheprovider \
  tests/test_direction_router.py tests/test_infer_direction.py \
  packages/he-dapi/tests/test_he_dapi.py packages/napari-he-dapi/tests/test_manifest.py \
  -k 'not real_manifest_artifacts and not reverse_infer_uses_unet_checkpoint and not unified_checkpoint_routes_both_directions and not build_model_forward and not translate_synthetic and not widget_importable'
```

Result: **15 passed, 7 deselected, 4 warnings in 6.11 s**. No model load or
inference occurred. Test identities:

- `tests/test_direction_router.py` SHA-256
  `d07f4c0faa3b35301383441898647a38e2d7adddf362fe6e256a039df867bf83`.
- `tests/test_infer_direction.py` SHA-256
  `3c947a25f554270bfc47327b6b40f89a76abe19f22f05da1fbd7e51239410b74`.
- `packages/he-dapi/tests/test_he_dapi.py` SHA-256
  `3db0481b5bd530bc0244eb3ef7020d2dc0be6574d8f36705518ff7735ae83c9f`.
- `packages/napari-he-dapi/tests/test_manifest.py` SHA-256
  `57a5b9b979801acdcde1bdc71b450cbe234d15d401b253cdfd558c3fcd1860b8`.

Additional direct, no-model-load checks:

- `/health` equivalent returned `status=ok`, `ready=true`; `/models` equivalent
  returned both exact expected/actual SHAs.
- `/translate/wsi` equivalent returned 501.
- Blue-pseudocolor DAPI auto-route probe returned `he2dapi`.
- Built frontend string checks matched the source behavior described above.
- Local wheel archive inspection confirmed epoch169 in 0.1.1 and epoch200 in
  0.1.2; napari still exposes reverse.

Not run: full suite, any model/checkpoint/ONNX load or inference, browser or
container execution, real WSI inference, network checks, GPU/Kaggle/test945,
deploy/promote, or git commands.

## 8. Next eligible jobs

- **S3-032:** start only after S3-029, S3-030, and S3-031 are all recorded done;
  use this matrix without changing scientific gates.
- **S3-033:** after S3-028..032, prioritize product correctness/security/UAT jobs
  P0-1, P0-2, and P0-5. P0-4b protocol/QC design and the P0-3 worker contract can
  proceed without executing WSI.
- **Not eligible from this audit:** real WSI UAT on this host, HF/PyPI publishing,
  production promotion/auto-approval, test945, H1 signatures/enrollment, H4/H5,
  GPU/Kaggle, or a new model arm.

The complete machine-readable surface rows, artifact identities, UAT limits,
task commands, and eligibility constraints are in
`BIDIRECTIONAL_PRODUCT_MATRIX.json`.
