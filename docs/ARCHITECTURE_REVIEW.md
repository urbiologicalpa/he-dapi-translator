# Architecture & pathology product review — 2026-10-27

> **Status:** proposed architecture corrections and acceptance gates; not yet an
> accepted ADR or a clinical/pathologist sign-off.
> **Author:** OpenCode, repo-wide AI/product/pathology architecture review at the
> user's request. This was a static code/document audit; no source behavior or
> training run was changed by this review.
> **Current experiment:** Stage 2.5c and the U-001 warm-start pilot are both
> closed. U-001 was rejected after forward Dice collapsed and reverse quality
> regressed; this was a merged-initialization screen, not a from-scratch test.
> AR-01, AR-02, AR-04, and the patch half of AR-05 are fixed and tested.
> AR-03 is aligned in HF/API/UI/Docker and package source (epoch200, SHA-pinned);
> only the PyPI 0.1.2 republish remains. The cloud WSI worker is deferred. Research and the failure record are in
> [`MODEL_RESEARCH.md`](MODEL_RESEARCH.md).

## 1. Executive verdict

The **product thesis is sound**: one research-use workflow for H&E↔DAPI is more
valuable than another forward-only paper reproduction (`PLAN.md:29-56`). The
execution order has become misaligned: repeated model experiments are ahead of
optimizer correctness, biological validation, artifact consistency, and a
reliable patch/WSI workflow.

**Next stage:** a correctness and product-validation stage, not dual-branch/Swin,
diffusion, more reverse epochs, or another long L1/SSIM fine-tune.

Recommended product positioning:

- **H&E→DAPI:** experimental virtual nuclear-stain research tool.
- **DAPI→H&E:** experimental **DAPI-conditioned H&E-like visualization**, not
  recovered ground-truth H&E and not evidence of tumor/cytoplasmic morphology.
- **Initial release:** reliable patch workflow; WSI remains separately gated.
- **All outputs:** synthetic/research-use only, with model identity and persistent
  labeling. No diagnostic, stain-replacement, or quantitative-IF claim.

## 2. What is already strong

- The channel error was found and corrected with evidence and regression tests;
  `ch2=DAPI`, `ch0=panCK`, and the loader bypasses the stale 1024 `dapi` cache.
- Streaming H5 construction, atomic checkpoints, host preflight, Kaggle run
  records, and low-RAM tests fit the hardware reality.
- ADR-008 correctly requires model selection on validation data and one final
  test evaluation (`PLAN.md:276-283`).
- The repository has real forward/reverse baselines and measured CPU/ONNX patch
  benchmarks; INT8 was correctly rejected rather than assumed better
  (`BENCHMARK.md:52-73`).
- Separate direction-specific models are a valid control; a bijective model is
  not required. A single-artifact shared-trunk candidate (U-001) is worth one
  controlled efficiency/negative-transfer experiment, not assumed superior. See
  [`MODEL_RESEARCH.md`](MODEL_RESEARCH.md).

## 3. Release-blocking findings

| ID | Severity | Finding and evidence | Required correction |
|---|---|---|---|
| **AR-01** | Critical | **Generator backward contaminates D gradients.** `loss_D.backward()` is followed by `loss_G.backward()` through the same D without freezing D (`src/models/train_paired.py:110-161`). A later `optimD.step()` can include adversarial G gradients. Paired ablations are therefore not clean optimizer comparisons. | Freeze D parameters during G backward; add a regression proving G backward leaves every `D.grad` unchanged/zero. Fix before any new paired run. Existing checkpoints remain empirical artifacts, not proof of a clean loss/architecture comparison. |
| **AR-02** | Critical | **Inference fails open.** Missing weights can leave an initialized generator; exceptions fall back to inversion/colorization (`src/models/infer.py:88-153`). The backend has a second dummy fallback and reports both models healthy unconditionally (`src/backend/main.py:13-32`). | Missing/invalid artifacts must fail closed. Dummy transforms must be test-only and unreachable from product routes. Add per-direction readiness and return model ID + SHA with every result. |
| **AR-03** | Critical | **The selected model is not a single versioned product.** HF/packages used epoch169; API/Docker preferred epoch200 (`packages/he-dapi/src/he_dapi/model.py:14-20`; `src/backend/main.py:16-19,46-57`). The backend served the original reverse baseline rather than selected reverse epoch20 and reported patch256 for a 1024 artifact. | Introduce one checksummed model manifest: direction, architecture, SHA, revision, preprocessing, patch size, target channel, quality status. API, UI, Docker, HF, packages, and evaluation must resolve the same manifest. **Status 2026-10-28:** epoch200 published to HF; backend manifest + package source pin the SHA; UI/Docker use the manifest; PyPI 0.1.2 republish pending. |
| **AR-04** | Critical | **The web WSI claim is not implemented.** `/translate/wsi` calls the Pillow patch route (`src/backend/main.py:165-168`), large images can be silently downsampled, and the viewer is single-image OpenSeadragon rather than a pyramidal tile source. Tiling also omits the bottom-right edge tile when both dimensions need edge handling (`src/utils/tiling.py:46-61`). | Disable WSI claims until a real WSI route exists. Unify padded tile-coordinate generation, test arbitrary/ragged/small dimensions, and produce pyramidal OME-TIFF/DZI with a real tile viewer. |
| **AR-05** | High | **Uploads and WSI can exhaust the weak host.** The backend reads the full upload before its size check and decodes before effective pixel limits (`src/backend/main.py:60-95`). CPU inference blocks the async event loop. Three WSI scratch memmaps can require tens of GB (`src/utils/tiling.py:103-150`), dangerous for WSL disk. | Stream with hard byte/pixel limits, use one bounded inference worker, set timeouts/concurrency, preflight output/scratch storage, clean up atomically. Local mode is patch-only; real WSI belongs in a separately resourced cloud worker. |
| **AR-06** | High | **Patch counts are not sufficient validation units by themselves.** H5 rows lack source/slide/patient identifiers and evaluation emits aggregates only (`scripts/data/pack_hemit_1024.py:114-155`; `src/models/eval_offline.py:173-195`). HEMIT reports patient-separated splits, but our artifact cannot independently reproduce group CIs. Large legacy val/test differences warrant stratified analysis. | Recover source IDs and the highest available biological group; verify the reported group disjointness; save per-image metrics and grouped bootstrap CIs. If only patch IDs are recoverable, state that CIs are patch-level, not patient-level. |
| **AR-07** | High | **The Stage 2.5c gate is below the incumbent.** `Dice > 0.2018` can pass while legacy at the same 1024 resolution has hard Dice **0.4315**. Best-checkpoint selection still uses only L1+SSIM (`src/models/train_paired.py:221-262`). | Evaluate every probe epoch against legacy-at-1024. No extension unless hard Dice recovers to **≥0.4315** on the same subset with pre-registered non-inferiority on other metrics. Final selection needs object-level utility, not thresholded pixel Dice alone. |
| **AR-08** | High | **Reverse biological value is not yet established.** DAPI describes nuclei, not enough information to uniquely recover eosin, cytoplasmic, stromal, or tumor morphology. Current reverse quality is weak and the required blinded audit was not performed (`docs/selection_reverse.md:60-65`). | Keep reverse experimental. Define a real user task and run blinded pathology review plus hallucination counterfactuals. If it is not useful or is misleading, release forward-only rather than forcing a bidirectional claim. |
| **AR-09** | High | **Current “nuclei Dice” is not an object-level biological endpoint.** It thresholds pixels at 0.1; it does not measure detection, splitting/merging, counts, density, or morphology (`src/models/losses.py:71-95`). HEMIT channels are 8-bit pseudocolor composites, not quantitative fluorescence (`docs/DATA.md:32-46`). | Use a frozen independent nuclei detector for object F1, count error, density correlation, and failure strata. The historical `<10%` nuclei-count-error goal can be a research gate only after its protocol is defined. |
| **AR-10** | High | **Generalization and input QC are unvalidated.** Runtime dataset stain normalization is effectively not constructed despite configuration, the chroma router can misroute blue-pseudocolor DAPI, and uncertainty is a placeholder. | Add manual direction override and input QC. Validate external scanner/site/tissue cohorts before broader claims. Do not present placeholder uncertainty as confidence; either implement calibrated abstention or explicitly defer it. |
| **AR-11** | High | **Packages/UI/CI can claim capabilities that do not work.** CLI/napari offer reverse although package weights are absent; CI health checks do not prove real translation, and staging does not adequately test the built image. | Scope unavailable options off, add real forward/reverse artifact contract tests, test the exact container/wheels, and promote only an exact tested digest. |
| **AR-12** | Medium | **Documentation contradicts current truth.** `docs/DATA.md:86-110` still specifies `mihc[...,0]`, `dapi_channel=0`, and a ch0 assertion. README repeats that metadata (`README.md:160-171`) and says Stage 2.5 awaits an old quota reset. `PLAN.md` remains authoritative but stale at 2026-10-23. | Correct dangerous data examples immediately; mark WORKPLAN historical (already done), refresh PLAN/README/MODEL_CARD/BENCHMARK after the proposed decisions are accepted, and keep run history in LIVE_STATE. |

Additional non-blocking cleanup: the current SSIM training loss can silently use a
fallback backend, so its backend must be logged for reproducibility. FID/LPIPS on
50 crops are secondary diagnostics, not pathology-fidelity release endpoints.
The forward HEMIT paper targets must not be reused as reverse-quality targets.

## 4. Pathology-specific product gates

### Forward H&E→DAPI

Pixel SSIM/PSNR/L1 and FID/LPIPS are useful diagnostics, but the product question
is whether nuclear structures remain useful. Add:

1. Object detection F1 and nuclei count/density error from a frozen evaluator.
2. Failure analysis by tissue, nuclear density, blur, stain intensity, and
   registration quality.
3. Blank/removed-nucleus/shift/rotation counterfactuals to detect invented or
   missing content.
4. External-site/scanner evaluation and an explicit input-rejection policy.

### Reverse DAPI→H&E

The task is one-to-many. Good pixel metrics alone cannot establish biological
truth, and plausible H&E appearance can be dangerous. Require:

1. Nuclear-location preservation and registration-stratified evaluation.
2. A predefined hallucination taxonomy: invented glands/tumor-like structures,
   removed nuclei, altered density, cytoplasm/stroma invention, color collapse.
3. Blinded pathologist/lab-scientist review tied to a stated research use case.
4. Permanent “predicted H&E-like / synthetic / not diagnostic” labeling.

Until these gates pass, bidirectional means **two experimental research tools in
one workflow**, not a validated stain-replacement product.

## 5. Constraint-aware target architecture

### Training (Kaggle only)

- One time-boxed T4 experiment at a time; no local 4-network training.
- Frozen data/metric protocol and committed bundle SHA for every run.
- No new training until AR-01 is fixed and a validation question requires it.

### Shared model and inference core

- One lightweight inference implementation shared by API, CLI, and napari;
  remove duplicated architectures/tiling.
- Lazy-load and cache one verified model per direction; never reload weights for
  every tile. Do not import the training stack just to serve.
- Explicit preprocessing/postprocessing from the model manifest; manual direction
  override in addition to routing.
- ONNX FP32 is the current deployment candidate only after numerical parity is
  verified for the exact shipped checkpoint. Do not revive dynamic INT8 without
  new evidence.

### Patch product (first vertical slice)

- Local/CPU patch inference with a single bounded worker and measured RSS/latency.
- Verified artifacts, fail-closed readiness, hard upload/decompression limits,
  synthetic labeling, model SHA in output metadata, and real container tests.
- Forward is the stable preview; reverse is clearly marked experimental.

### WSI product (separate cloud worker)

- Background/resumable jobs, bounded concurrency, disk-budget preflight, secure
  temporary storage, no whole-image fallback reads, and no full RAM canvas.
- Correct padded tiling plus seam/coverage tests on tiny synthetic images locally.
- Pyramidal OME-TIFF/DZI output and tile-serving viewer; large-slide UAT runs on
  appropriately resourced cloud infrastructure, not the 3.7GB WSL host.

## 6. Recommended sequence and gates

| Stage | Work | Gate to proceed |
|---|---|---|
| **M0 — Close probe + correctness freeze** | Finish/evaluate Stage 2.5c; fix AR-01/02/04 tiling; add negative controls and artifact/gradient tests. No extension. | No random/dummy product output; D-gradient regression passes; ragged/small tile coverage passes; probe compared with legacy at 1024. |
| **M1 — Internal patch research MVP** | One model manifest; pin forward incumbent and reverse epoch20 candidate; shared cached inference; bounded API; truthful UI/package capabilities; synthetic labels. | Exact SHA across API/UI/package/Docker/eval; real both-direction artifact smoke tests; forward/reverse patch UAT; no unimplemented WSI claim. |
| **M2 — Validation before more GPU** | Full val630 with per-image provenance and CIs; object-level forward metrics; reverse hallucination review; small representative user UAT. | Pre-registered forward non-inferiority/utility gate passes; reverse has a useful, non-misleading use case. Otherwise retain legacy and/or ship forward-only. |
| **M3 — Research patch release** | Freeze selected models, evaluate test945 once, refresh model card/results, test exact image/wheels, rollback drill. | Full report and grouped/appropriately scoped CIs; same artifact digest everywhere; no P0/P1 engineering blockers. Only then consider v0.2.0. |
| **M4 — WSI engineering** | Real WSI reader/worker/pyramidal output/viewer, resource budgets, cloud UAT. | Real SVS + OME-TIFF UAT, complete coverage/no seams, documented max dimensions/RSS/disk/latency/failure rate. |
| **M5 — External validation / next model** | Independent cohorts and only then evidence-driven dual-branch or other architectures. | External and biological gates justify model complexity; T4 budget and CPU inference budget are approved in advance. |

## 7. GPU decision

**Do not spend GPU now on:** more reverse epochs, CycleGAN/CUT, dual-branch/Swin,
diffusion, DISTS/colour/gradient variants, or another L1/SSIM-only schedule.

Dual-branch/Swin should be reconsidered only if the frozen validation and user
UAT show that forward model quality—not data alignment, artifact reliability, or
workflow—is the limiting factor. It also needs a predefined biological improvement
threshold and a CPU-inference feasibility gate. The one exception proposed for a
small architecture screen is U-001, after correctness fixes: a shared-trunk,
two-direction efficiency hypothesis with a separate-U-Net control. It is not an
unbounded architecture program and must be abandoned on negative transfer.

## 8. Contribution / handoff record

This review adds a product/pathology architecture audit and the AR-01–AR-12 action
tracker. It does **not** change model weights, training code, or current run state.
`docs/TRACKER.md` links this review and `docs/progress.json` exposes it to future
AI sessions. Proposed items become accepted plan changes only after user decision.
