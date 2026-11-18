# Model improvement R&D and workplan — 2026-11-03 (bidirectional reframe 2026-11-04)

> **Status:** ACTIVE Phase 0. No training is launched by this document.
> **Owner/author:** DeepSeek additions are explicitly labeled below. Existing
> evidence and decisions from prior runs are retained.
> **Scope:** optimize a **bidirectional research model system**: nucleus-faithful
> H&E→DAPI and DAPI-conditioned H&E-like visualization, each with independent
> quality gates. Two direction-specific generators are acceptable; a shared
> network is an efficiency hypothesis, not the USP by itself.
> **Constraints:** Kaggle T4 only; 3.7GB CPU inference; quota currently
> exhausted; HEMIT is the only aligned H&E/mIHC cohort; test945 remains reserved.

## 0. Decision in one paragraph

**The USP is bidirectional virtual staining as one validated workflow, delivered
by two direction-specific generators.** H&E→DAPI is the quantitative anchor;
DAPI→H&E is a first-class product direction but must remain labeled **H&E-like
visualization**, not recovered H&E. Do not run another blind fine-tune. Finish
the no-GPU correctness/evaluation stage first, then run a capped forward
experiment and a capped reverse information/rendering experiment. Keep separate
generators now: the merged shared-trunk pilot was rejected, while a future
shared bidirectional architecture is only worth testing after both directions
have independent quality gates.

**DeepSeek — 2026-11-04:** The prior plan made reverse “assistive” and deferred
it behind forward robustness. That undersold the actual product thesis: the model
itself is the differentiator because it supports both directions. The corrected
position is **bidirectional workflow + independent directional gates**, not one
shared network and not a “first bidirectional” claim. Reverse is now a required
release pillar, but a failed reverse gate blocks the bidirectional claim rather
than being hidden by forward progress.

### Current stage (2026-11-09)

- **Program stage:** Phase 0 — automated items complete; **human sign-off pending;
  no GPU work active**.
- **P0.1:** complete (2026-11-09). In-domain HEMIT UAT ran both manifest
  checkpoints with file/model SHA verification, preprocessing, and output stats:
  `hemit_he_example.png` → `data/test/p0_1_hemit_he2dapi.png` (forward, mean
  10.87/p99 28), `hemit_dapi_ch2_example.png` →
  `data/test/p0_1_hemit_dapi2he.png` (reverse, mean 148.6/p99 242). Record:
  `docs/p0_1_in_domain_uat.json`. OOD quick UAT remains separate; not test945.
- **P0.2:** complete. Blue-channel DAPI, grayscale parity, raw-vs-window display,
  manifest normalization, same-patch artifact, tests, and frontend build.
- **P0.3:** implemented. StarDist evaluator, split/merge/centroid/location
  metrics, reverse metrics, source-stratified val63 baseline, and detector review
  sheet are done; manual detector scoring is pending.
- **P0.4:** complete for `train_paired.py`. True local SSIM, scheduler,
  provenance, val history, and two-stage shortlist selection are implemented and
  CPU-smoked.
- **P0.5–P0.6:** complete (2026-11-04, no GPU). No legacy candidate beats the
  current defaults at the common 1024 val63 protocol. Failure map and atlas are
  in `docs/p0_6/`. Manual detector scoring remains the Phase 0 human gate.
- **Tranche A result (2026-11-09):** **FAILED the gate; do not promote.**
  Arm A/control and Arm B/instance both ran 4 epochs (kernel v2, ~54 min) from
  the legacy e200 generator. Val63/1024 StarDist: legacy e200 micro F1 0.1328 /
  count err 0.268 / density r 0.787; control 0.1225 / 0.303 / 0.713; instance
  0.1333 / 0.401 / 0.720. Arm B beat control on F1 (+8.8% relative) but only
  +0.4% vs legacy (target +25%) and failed the count guardrails (r < 0.90;
  count error worse). Bootstrap CIs overlap. Artifacts `docs/tranche_a/`.
  Stop GPU spend; a different forward strategy or data-side fix is needed
  before another paid run. Arms remain implemented
  (`PairedHEMITDataset` aux targets, `AuxNucleiHead`, `InstanceNucleiLoss`,
  `--init-from`); tests `81 passed, 4 deselected`.
- **Tranche A2 H&E-nuclei prior (2026-11-11): FAILED the gate; do not promote.**
  Independent StarDist H&E at 0.05 is a strong prior (val63/1024 F1 0.2013,
  count err 0.150, density r 0.967), but distilling it into the legacy forward
  generator for 4 epochs did not transfer. Best epoch e3: F1 **0.1390**, count
  err 0.2795, density r 0.777 vs legacy 0.1328 / 0.268 / 0.787; +4.7% F1
  (target +25%), no density pass, CIs overlap. The prior loss rose
  0.7426→0.7586, so the objective was not being fitted; pixel SSIM improved
  (0.7818) without object gain. Mask alignment spot-checked (foreground H&E
  darker, 25/25). Artifacts `docs/heprior/`; no test945.
  Stop this recipe; next GPU step needs a user decision (stronger prior arm vs
  pivot to reverse/Phase 0).
- **Phase 1+:** Tranche A and A2 screens complete and negative; Phase 1 anchor
  not achieved. Phase 0 human sign-off still pending. No further GPU work
  without a user decision.

**DeepSeek — 2026-11-03:** This structure was chosen because the quick UAT and
the val630 object result point to two different problems—OOD/presentation versus
genuine nucleus-instance failure—and those must be separated before spending GPU
quota.

## 1. Quick-UAT evidence and its limits

The user translated the example H&E and DAPI images through the running patch UI.
Outputs are:

- `data/test/synthetic_he2dapi.png`
- `data/test/synthetic_dapi2he.png`

User assessment: **DAPI→H&E is promising but needs improvement; H&E→DAPI needs
substantially more work.** A prompt review (DeepSeek) observed that the forward
output is very dark, low-contrast, and nucleus shapes are weak; the reverse output
is recognizable but noisy, over-saturated dark red/blue, with limited eosin and
tissue architecture.

| Artifact | Mean / std | p95 / p99 | Interpretation |
|---|---:|---:|---|
| Input generic H&E | 176.35 / 54.72 | 225 / 244 | Real external H&E |
| Synthetic H&E→DAPI | 4.30 / 4.35 | 12 / 25 | Very little signal; faint/blobby nuclei |
| Input example DAPI | 24.79 / 33.91 | 39 / 225 | Sparse schematic/OOD, unusually high contrast |
| Synthetic DAPI→H&E | 133.53 / 75.30 | 239 / 249 | Strong saturation and heavy dark stain |
| HEMIT DAPI example | 13.36 / 8.90 | 29 / 37 | In-domain DAPI range is much narrower |
| HEMIT H&E example | 150.45 / 50.10 | 230 / 242 | In-domain H&E reference |

**Important validity limit:** `data/examples/he_example.png` is an external
maxpmx example, not HEMIT; the DAPI example is schematic and far outside the
HEMIT acquisition/style distribution. This quick UAT proves the workflow runs and
shows a real usability problem, but it is **not** a valid HEMIT model-quality
verdict, not test945, and not quantitative evidence.

**DeepSeek — 2026-11-03:** Added this distinction because the existing examples
were from the earlier maxpmx product demo, so treating this OOD result as the
model’s benchmark would send the next GPU run in the wrong direction.

## 2. What the existing evidence says

| Finding | Evidence | Consequence |
|---|---|---|
| Coarse nuclear density survives, instance quality does not | val630 object F1 0.0636 (CI 0.0499–0.0772), count-density r=0.929, mean counts 226.1 vs 214.0 | Optimize object separation/centres, not another global Dice or count loss |
| A 20-epoch pixel/perceptual fine-tune can trade away nuclei | Stage 2.5b FID improved but hard Dice fell 0.4315→0.2018 | Do not select on FID/LPIPS alone; object metrics must be first-class |
| Global soft Dice is insufficient | Stage 2.5c recovered Dice only to 0.4242, below legacy 0.4315 | Add local/instance geometry, not another global soft-Dice variant |
| Otsu/watershed object F1 is an unvalidated proxy | `src/models/eval_nuclear.py:38-55` | Validate against an independent learned detector/manual subset before promotion |
| The current training loss is not true SSIM | `kornia` is absent in the local environment; `src/models/losses.py:9-29` falls back to an L1/cosine proxy | A claim of “SSIM-trained” is currently false unless a differentiable SSIM backend is guaranteed |
| The declared schedule is not applied | No LR scheduler exists in `src/models/train_paired.py`; config declares linear decay | Fix/record the optimizer schedule before comparing recipes |
| Selection optimizes pixel appearance | `score = val_L1 + 0.25*(1-val_SSIM)` at `src/models/train_paired.py:301`; Dice is not passed by `main()` | Add object-aware selection or a pre-registered two-stage selection |
| “dual_branch” does not mean a dual-branch network | Trainer always instantiates the 6.17M U-Net at `src/models/train_paired.py:427-430` | Do not report architecture improvements that were never implemented |
| Reverse uploads can lose DAPI through RGB luma | Uploads become RGB; `src/models/infer.py` applies Rec.601 luma; pure blue 255 becomes ≈29 | Add a correct single-channel/blue-channel DAPI contract and manual direction override |
| Training/test acquisition differs | Legacy forward is raw H&E; 1024 native data used pack-time Macenko normalization | Record model-specific preprocessing; do not enable a “normalizer” blindly |

**DeepSeek — 2026-11-03:** The SSIM/scheduler and RGB-DAPI findings were added
from a code audit because they can masquerade as model-quality failures and would
otherwise confound the first paid experiment.

## 3. Literature position and design implications

| Source | What it establishes | What it does not justify |
|---|---|---|
| [HEMIT, arXiv:2403.18501](https://arxiv.org/abs/2403.18501) / MICCAI 2024 workshop, Springer 2025 | Same-section, cellularly aligned HEMIT; 3,717/630/945 patches; CNN+Swin dual branch improves average SSIM/Pearson/PSNR; downstream StarDist/QuPath analysis | It does not prove that a large dual-branch network is needed for our DAPI object-F1 failure, nor that its benchmark protocol matches ours |
| [Cytoland, Nat Mach Intell 2025](https://www.nature.com/articles/s42256-025-01046-2) | Physics-informed nuisance augmentations improve robustness to exposure, contrast, noise, and acquisition shifts; instance-segmentation metrics can disagree with intensity metrics | It is cellular microscopy, not H&E histology; transfer is a hypothesis |
| [Pixel super-resolved virtual staining, Nat Commun 2025](https://www.nature.com/articles/s41467-025-60387-z) | Diffusion outperforms cGAN for 2–5× super-resolution, but at native 1× resolution the difference was not statistically significant and diffusion was slower | Do not spend the quota on diffusion for our aligned same-resolution problem |
| [AQuA, Nat Biomed Eng 2025](https://www.nature.com/articles/s41551-025-01421-9) | Ground-truth-free quality/hallucination assessment can reject realistic-looking bad virtual stains better than conventional pixel metrics | Its kidney/lung performance is not a HEMIT guarantee; a lightweight QC version must be validated on our data |
| [BCI, CVPRW 2022](https://doi.org/10.1109/CVPRW56347.2022.00198) | Limited multi-scale/pyramid supervision improves paired H&E→IHC generation | It is HER2 and structural, not DAPI object fidelity |
| [SHIFT, SPIE 2018](https://doi.org/10.1117/12.2293249) | Direct H&E→DAPI/IF evidence; local detail mattered more than assuming higher-level context alone | Older serial-section data; not a modern architecture benchmark |

HEMIT’s own DAPI benchmark (`SSIM 0.815`, `Pearson 0.716`, `PSNR 28.61` for the
dual branch versus `0.791`, `0.659`, `27.93` for U-Net) shows headroom, but it is
not directly comparable to our val50/val630 protocol. It is a research reference,
not a release gate.

**DeepSeek — 2026-11-03:** The literature was used to constrain the plan, not to
justify a fashionable architecture. The strongest evidence supports object-level
metrics, acquisition-shift augmentation, and avoiding diffusion at 1× before the
data/evaluation contract is repaired.

## 4. Product USP: bidirectional virtual staining with independent trust gates

### Product thesis

**One paired H&E↔DAPI workflow, two optimized directions, one verifiable model
contract.** The bidirectional capability is the product differentiator; the
implementation may remain two direction-specific generators until a shared
architecture proves quality and efficiency.

- **H&E→DAPI — quantitative anchor.** Preserve countable nuclei, density, and
  spatial organization; report object-level evidence and an operating range.
- **DAPI→H&E — first-class visualization.** Preserve nuclear location and avoid
  invented tissue; clearly label the result as synthetic H&E-like morphology.
- **Shared contract.** One manifest/API/UI, model ID/SHA, fixed preprocessing,
  direction override, QC/abstention, synthetic labels, and CPU-first inference.

### Why the model itself is the USP

1. **Bidirectional paired learning:** both directions use the same aligned HEMIT
   signal, enabling a single research workflow rather than two unrelated demos.
2. **Object-first forward:** nuclear centres/boundaries and split/merge behaviour
   are optimized, not only FID or global SSIM.
3. **Information-aware reverse:** DAPI-only versus DAPI+panCK is treated as an
   information-ceiling question, not hidden behind a prettier image.
4. **CPU-first deployment:** approximately 6M generator parameters per direction,
   no discriminator or iterative diffusion sampler at inference.
5. **Trust contract:** model SHA, preprocessing, input-domain QC, abstention for
   schematic/OOD/low-signal inputs, and persistent synthetic labeling.
6. **Honest scope:** research visualization/nuclear analysis support; not a
   diagnostic stain replacement and not clinical equivalence.

### What the USP is not

- Not one shared bidirectional network: merged initialization failed; sharing is
  still only a future efficiency hypothesis.
- Not “first bidirectional stain model.”
- Not higher FID alone, nor prettier synthetic images.
- Not a bidirectional release if only one direction passes its gate.
- Not external/generalization evidence until an independent paired cohort is
  evaluated.

**DeepSeek — 2026-11-04:** Rewrote the USP because the user’s product thesis is
the bidirectional model itself. The defensible claim is *bidirectional workflow
with independent, auditable quality gates*, not a single shared network or a
forward-only story. This keeps reverse first-class while preventing one direction
from masking failure in the other.

## 5. Metric hierarchy and promotion gates

### Forward primary evidence

1. Independent learned nuclei detector on real DAPI and generated DAPI
   (`StarDist 2D_versatile_fluo` or a frozen equivalent), reporting matched
   object precision/recall/F1, centroid displacement, split/merge rates, and
   count error.
2. Manual review of a small stratified val subset for detector calibration.
3. Classical Otsu/watershed proxy retained only for continuity with 0.0636.
4. Pixel L1, PSNR, true skimage SSIM, Pearson, and hard Dice as secondary.
5. FID/LPIPS as diagnostics only; never a sole promotion criterion.

### Evaluation repair before promotion

- Establish the detector/registration ceiling on real HEMIT DAPI.
- Quantify residual H&E/DAPI misregistration (phase correlation or landmark
  alignment) and stratify failures by source, density, intensity, and nucleus
  size.
- Use the official train/val/test splits, val630 per-image output, and grouped
  bootstrap intervals. Touch test945 once, only for the final selected model.

### First forward success gate (provisional)

Against the matched control at the same protocol:

- Independent object F1 improves by at least **25% relative**, with a grouped
  confidence interval excluding no improvement.
- Classical proxy F1 moves in the same direction; hard Dice is non-inferior
  (no more than 0.02 absolute below control).
- Count-density r remains ≥0.90; no increase in blank/failed patches.
- L1 does not worsen by more than 5%; true SSIM does not drop by more than 0.01.
- Blinded in-domain UAT improves in nuclear visibility/separability; OOD inputs
  are flagged rather than tuned to look plausible.

These thresholds may be revised only before the experiment after the repaired
evaluator re-baselines the incumbent. Record the revision and reason.

**DeepSeek — 2026-11-03:** A relative gate plus non-inferiority was chosen
because the current Otsu F1 may change after evaluator repair; freezing an
absolute number before that would invite metric gaming.

### Reverse primary evidence

1. Nuclear-location preservation after reverse translation: matched-object
   recall, centroid displacement, and count/density error against real DAPI.
2. Tissue/morphology review tied to a stated research use case; not pixel
   prettiness and not a recovered-H&E claim.
3. Hallucination taxonomy: invented glands/tumour-like structures, removed
   nuclei, altered density, invented stroma/cytoplasm, colour/saturation collapse.
4. Counterfactual tests: nucleus delete/insert, shift/rotate, exposure change,
   blank and schematic DAPI.
5. FID/LPIPS/SSIM are diagnostics only; low saturation or blank output is a
   failure, not an aesthetic issue.

### Bidirectional release gate (provisional)

| Direction | Must pass | Diagnostic only | Decision if it fails |
|---|---|---|---|
| H&E→DAPI | Object F1 relative gain, density r≥0.90, no blank increase, non-inferior pixel metrics | FID/LPIPS | Do not promote forward; diagnose data/evaluator before more GPU |
| DAPI→H&E | Nuclear preservation, acceptable morphology review, no increase in hallucination/saturation failures | FID/LPIPS/SSIM | Keep forward-only or label reverse unavailable; do not claim bidirectional |
| System | One manifest/API/UI, verified SHAs/preprocessing, OOD abstention, CPU budget | latency benchmarks | Do not call it a release candidate |

**DeepSeek — 2026-11-04:** Added this gate because the bidirectional USP is only
credible if each direction can fail independently. A single aggregate “model
works” claim would hide exactly the reverse hallucination risk that matters most
in pathology.

## 6. Workplan

### Phase 0 — Correctness and diagnosis (no GPU; start now)

**P0.1 UAT input contract**

- Use HEMIT in-domain examples for the primary UAT: `hemit_he_example.png` and
  `hemit_dapi_ch2_example.png`.
- Keep the external maxpmx H&E and schematic DAPI as **OOD tests only**.
- Make direction explicit; ambiguous/schematic inputs require manual selection.
- Record file hash, model SHA, direction, and preprocessing with each output.

**P0.2 Display and input correctness**

- Save raw model output, but add a separate, documented DAPI display window
  (raw vs percentile-window preview) so a correctly dark DAPI image is not
  mistaken for an empty model output.
- Support single-channel DAPI explicitly and extract the blue channel for RGB
  DAPI uploads; do not use Rec.601 luma for DAPI.
- Add preprocessing parity tests between H5 training tensors and API uploads.

**Status 2026-11-03 (DeepSeek, no GPU): COMPLETE.** Added `to_dapi_uint8()` in
`src/models/infer.py`; grayscale is preserved and RGB uses channel 2 (blue),
never luma. The API still returns the raw PNG. The UI shows a separate 0.5–99.5
percentile DAPI preview with a raw toggle; the download remains raw, and the
preview reports raw mean/p99. The manifest's stale reverse “luma” string was
corrected to `mihc[...,2]`, matching the evaluated H5 tensors. Fast grayscale/RGB
tests and the real-H5 API parity test pass.

Same-patch evidence: val `he[0]` with the pinned epoch200 model gives raw mean
6.17/255, p99 26, max 43; the 0.5–99.5 display window is levels 1–29. Artifacts:
`data/test/p0_2_hemit_raw_dapi.png`, `data/test/p0_2_hemit_preview_dapi.png`,
metadata `docs/p0_2_dapi_display.json`. This proves the dark raw output is a
display/normalization issue, not an empty prediction; it does not change model
quality.

**P0.3 Evaluation repair (both directions)**

- Install/freeze StarDist or another independent nuclei detector for evaluation.
- Validate it on real DAPI and a manually reviewed subset; report the ceiling.
- Add object metrics, split/merge, centroid error, blank/failure rate, and
  patient/source-stratified reporting to the forward evaluation JSON.
- Add reverse metrics: nuclear-location preservation, saturation/blank rate, and
  hallucination-counterfactual pass rate; keep them separate from pixel scores.
- Add a registration/alignment audit and exclude or flag irreparably
  misregistered patches.

**Dependency baseline 2026-11-04 (DeepSeek):** `stardist`, `csbdeep`, `cellpose`,
and `kornia` are **not installed** in the local serving venv; `skimage 0.26.0` and
`scipy 1.18.1` are available. P0.3 must pin a detector/TensorFlow stack for the
Kaggle evaluation image, not silently install it into the CPU host. P0.4 must
either add a pinned differentiable SSIM backend or implement an exact local
version and fail closed.

**Status 2026-11-04 (DeepSeek, no GPU): IMPLEMENTED; MANUAL DETECTOR REVIEW PENDING.**
Added an isolated Python 3.11 eval env pinned by `requirements-eval.txt`
(`stardist 0.9.2`, `csbdeep 0.8.2`, `tensorflow-cpu 2.18.1`, `torch 2.15.0+cpu`).
`eval_nuclear.py` now selects `--detector otsu|stardist`, records detector
identity, and reports split/merge rates, centroid error/shift, 10 px location
F1, blank-output rate, and registration flags. Reverse mode adds
nuclear-location precision/recall/F1, saturation/blank rates, and a blank-input
hallucination counterfactual. `--sample-stride` supports source-stratified val
sampling; the earlier 32-patch sample was one source and is superseded.

Source-stratified val63 (every 10th patch, all 10 sources, no test945):

| Direction | Object F1 | Location F1 | Count error | Split / merge | Reverse precision / recall | Blank | Counterfactual |
|---|---:|---:|---:|---:|---:|---:|---:|
| H&E→DAPI | 0.073 (CI 0.057–0.089) | 0.242 (0.213–0.272) | 26.2% | 6.1% / 9.3% | — | 0% | — |
| DAPI→H&E-like | — | 0.482 (0.426–0.536) | — | — | 0.962 / 0.329 | 0% | 7/7 pass |

Interpretation: forward nuclei are often present in roughly the right count
density (Pearson 0.877) but largely mislocalized or wrongly shaped; reverse
H&E-like nuclei align tightly when found (median 1.64 px) but recall only 33%.
The StarDist H&E detector visibly misses nuclei, so reverse recall is a lower
bound. Artifacts: `docs/p0_3_stardist_he2dapi_val63.json`,
`docs/p0_3_stardist_dapi2he_val63.json`, and
`docs/review_p0_3_detectors/contact_sheet.png` (manual score pending).

**P0.4 Training correctness**

- Guarantee a differentiable true-SSIM backend on Kaggle (or implement and test
  an exact SSIM loss); fail closed if unavailable.
- Implement/record the declared LR schedule; add tests. The Stage 2.5b quality
  config has no scheduler key, and the only `linear_decay` declaration
  (`configs/hemit_dual_branch.yaml`) is not consumed by `train_paired.py`.
- Make checkpoint selection object-aware or use a pre-registered two-stage
  pixel-then-object rule.
- Record code/config/data hashes, seeds, normalization, and detector version.

**Status 2026-11-04 (DeepSeek, no GPU): COMPLETE for `train_paired.py`.** Replaced
the kornia/L1-cosine fallback with a local Gaussian-window differentiable SSIM
(window 11, sigma 1.5, data range 1.0) that fails closed on bad input and matches
`skimage` in tests. `lr_for_epoch()` now consumes `scheduler: linear_decay` (and
cosine/constant) per epoch, records the actual LR, and resumes correctly from the
epoch number. Checkpoints now carry seed, config SHA, data identity, code
revision, SSIM backend, and detector version. Validation writes
`val_history.jsonl`; training writes `selection_shortlist.json` with the top-k
pixel scores and the explicit status `PIXEL_SHORTLIST_NOT_FINAL`, requiring the
P0.3 object evaluator for final selection. Quality config declares
`scheduler: none`, seed 42, and top-k 5; the dual-branch config now declares the
schedule bounds.

20-step CPU smoke (256 px, ngf 16, 2 epochs, 2 val crops, seed 7) exited 0:
local SSIM, LR decay from `1e-4` to `0`, provenance hashes, val history, and a
2-candidate shortlist all wrote correctly. Fast suite: 87 passed, 1 skipped, 4
deselected. No training/Kaggle/test945/promotion; `--max-steps` runs no longer
create `logs/train_done.flag`.

**P0.5 Re-rank existing checkpoints without training (both directions)**

Evaluate legacy epoch169/200, Stage2.5b epoch17, and Stage2.5c epochs on the
same val protocol with the repaired object metrics. Also evaluate reverse
Stage2.5b epoch20 and the Stage2.5 baseline with the reverse metrics above. This
may recover a better existing artifact at zero GPU cost. Do not touch test945.

**Status 2026-11-04 (DeepSeek, no GPU): COMPLETE.** All candidates were run on
val63 (`sample_stride=10`) at native 1024 with StarDist, bootstrap 2000.
Candidate checkpoint SHA/patch mismatches are recorded as
`UNMANIFESTED_OR_MISMATCH`; the evaluator still fails closed unless
`--allow-unmanifested` is explicit. The 512 protocol was rejected for the
candidate sweep because dim 1024-trained outputs triggered a StarDist Clipper
abort; P0.3 512 numbers remain a separate baseline.

Forward val63 (IoU micro F1 / 10 px location F1 / count error / density r):

| Candidate | micro F1 | location F1 | count err | density r |
|---|---:|---:|---:|---:|
| legacy e200 | **0.1328** | 0.2710 | **0.268** | **0.787** |
| legacy e169 | **0.1348** | 0.2767 | 0.428 | 0.655 |
| Stage2.5b best | 0.1018 | 0.2368 | 0.380 | 0.608 |
| Stage2.5c e1 | 0.1102 | 0.2872 | 0.400 | 0.754 |
| Stage2.5c e2 | 0.1072 | **0.2884** | 0.440 | 0.772 |
| Stage2.5c e3 | 0.1153 | **0.3147** | 0.511 | 0.775 |
| Stage2.5c e4 | 0.1159 | 0.3052 | 0.499 | 0.758 |

No candidate beats epoch200 on the balanced object/count gate; epoch169's
micro-F1 edge is offset by much worse count calibration. Stage2.5c improves
location F1 but loses IoU and count. **Keep legacy epoch200 forward.**

Reverse val63 (location F1 / precision / recall / median centroid distance /
GT-H&E F1 / blank-input counterfactual):

| Candidate | loc F1 | prec | rec | cdist px | GT-H&E F1 | counterfactual |
|---|---:|---:|---:|---:|---:|---:|
| Stage2.5b e20 | **0.5196** | 0.9920 | **0.3584** | **1.50** | **0.5716** | **7/7** |
| Stage2.5 baseline | 0.2961 | 0.9963 | 0.1803 | 3.04 | 0.4768 | 1/7 |
| ch2-1024 | 0.2692 | 0.9944 | 0.1621 | 2.69 | 0.4250 | 0/7 |

**Keep Stage2.5b epoch20 reverse.** No better existing reverse artifact exists.
Artifacts: `docs/p0_5/`.

**P0.6 Bidirectional failure map**

Produce a failure atlas and metrics stratified by source, density, H&E intensity,
nucleus size, and OOD status. For forward, separate “dark output/display,”
“registration,” “blurred/merged nuclei,” and “hallucinated background.” For
reverse, separate “nuclear displacement,” “blank/saturated output,” “invented
tissue/glands,” and “stroma/cytoplasm invention.”

**Status 2026-11-04 (DeepSeek, no GPU): COMPLETE for in-domain val63.** Script
`scripts/analyze_p0_6.py`; outputs `docs/p0_6/*_failure_map.{json,md}`,
`docs/p0_6/*_atlas.png`, and per-case PNGs. OOD status is not scored because the
only external set is the non-HEMIT quick UAT, so OOD remains a documented gap,
not a fabricated stratum. Nucleus size uses a DAPI-Otsu foreground/count proxy.

- Forward: 0 dark/blank, 0 registration flags, 0 merge-rate flags at the 0.15
  threshold, 1 possible background-invention flag. F1 and count error are worst
  in low-density patches (F1 `0.081`, count error `0.511`) and low-H&E-intensity
  patches (F1 `0.071`, count error `0.530`); high density raises F1 to `0.166`
  but also merges (merge rate `0.101`). The atlas shows over-prediction in a
  sparse/stromal field and merged dense nuclei.
- Reverse: 0 displacement >5 px, 0 saturation >=1%, 0 blank, 0 “possible tissue
  invention” at the GT-H&E F1 `<0.3` screen. Location F1 is worst in high-density
  (`0.443`, cdist `1.75 px`) and low-H&E-intensity (`0.435`, cdist `1.83 px`)
  patches. The atlas shows under-detected synthetic nuclei and a saturated white
  field artifact that manual review must adjudicate.
- These are screening flags, not clinical or AR-09 evidence. Manual detector
  scoring of P0.3/P0.6 atlases remains the Phase 0 human gate.

**Phase 0 exit gate:** reproducible in-domain baseline, validated evaluator,
proven preprocessing parity, and no known training-code confound. No GPU launch
before this gate.

**Status 2026-11-09:** automated gate items are complete (P0.1–P0.6; 87 fast
tests). The evaluator was additionally checked on real DAPI val63: Otsu vs
StarDist count Pearson **0.940**, mean 10 px location F1 **0.733**, mean counts
199.7 vs 200.2 (`docs/p0_3_detector_agreement_val63.json`). Because the two
independent detectors agree, the forward object F1 ≈ 0.13 is a genuine model
mislocalization/shape failure, not only an evaluator ceiling. The human items
remain: score `docs/review_p0_3_detectors/scoring_sheet.csv` against
`contact_sheet.png`, score `docs/p0_6/manual_review_sheet.csv` against the two
atlases, and decide whether the absent HEMIT-external OOD set blocks exit or is
accepted as a documented limitation. Do not launch training on automated
results alone.

**Optimized next-stage launch order (no GPU):**

1. ~~P0.3 detector/evaluator freeze and both-direction re-baseline.~~ Implemented;
   manual detector review remains.
2. ~~P0.4 true-SSIM/scheduler/selection correctness, with a 20-step CPU smoke.~~
   Complete for `train_paired.py`.
3. ~~P0.5 zero-GPU re-rank of existing forward and reverse checkpoints.~~
   Complete: no candidate beats the defaults.
4. ~~P0.6 bidirectional failure atlas and go/no-go report.~~ Complete for
   in-domain val63; OOD and manual adjudication remain.
5. ~~Tranche A forward launch package: fixed seed SHA, config/data hashes,
   20-step smoke first, then 4 epochs; no test945; stop rules armed.~~
   **Ran 2026-11-09 (user-authorized): gate FAIL, DO_NOT_PROMOTE.** Both arms
   completed 4 epochs in ~54 min. Instance micro F1 0.1333 vs legacy 0.1328
   (target 0.166) and count guardrails failed. See `docs/tranche_a/results.json`.
   No further GPU spend on this recipe; next step requires a user decision.

This order is deliberate: each step either removes a confound or can recover an
existing artifact, so no quota is spent before the measurement system is stable.

### Phase 1 — Forward quantitative anchor (Tranche A)

**F1: Instance-aware DAPI continuation**

- **Seed:** legacy forward epoch200 (`849697d7…`), weights only, fresh optimizer
  and discriminator.
- **Data:** official HEMIT train patches at 512px, equal sample exposures for
  both arms; no test945; fixed val630/val-50 subset.
- **Arm A (control):** same U-Net and pixel/GAN recipe with true SSIM and the
  repaired LR schedule.
- **Arm B:** Arm A plus training-only nuclear foreground mask, Gaussian centre
  heatmap, and boundary/distance supervision. Auxiliary heads are not required
  at inference.
- **Budget:** 4 epochs first; extend to 8 only if B shows a clear object gain.
  Expected screen cost ≈6–8 T4 hours for two arms; measure a 20-step smoke first.
- **Selection:** repaired object F1 first; pixel metrics non-inferiority second.
- **Stop:** NaN/OOM, no object progress after 2 epochs, or material Dice/pixel
  collapse. Keep partial checkpoints.

**Why this first:** it attacks the measured centre/boundary failure directly and
does not discard the paired HEMIT signal. It avoids repeating global soft Dice.
Passing F1 does **not** authorize a bidirectional release; Phase 2 must also pass.

### Phase 2 — Reverse fidelity and information ceiling (Tranche B)

**Why reverse is now Phase 2:** the bidirectional workflow is the product thesis.
Leaving reverse behind forward robustness would optimize only half the USP and
delay the highest-risk question: how much real morphology DAPI can support.

**R1: DAPI-only versus DAPI+panCK**

- Same reverse U-Net capacity and training budget; 512px; 4 epochs per arm.
- Compare DAPI-only, DAPI+panCK, and optionally DAPI+panCK+CD3 for tissue and
  immune morphology.
- Include a deterministic recolouring baseline and a sham-channel control.
- Gate on nuclear preservation, tissue-boundary/morphology review, and
  hallucination counterfactuals, not FID alone. If panCK materially helps, ship
  it as an optional **enhanced** mode, never as DAPI-only recovered H&E.

**R2: Conservative rendering and QC**

- Test optical-density H/E reconstruction, fixed stain vectors, and colour
  clipping/saturation constraints.
- Add abstention for schematic/OOD DAPI and counterfactual tests: delete/insert
  nuclei, shift/rotate, exposure changes, blank/schematic inputs.
- Keep “H&E-like synthetic visualization” labeling and persistent metadata.

### Phase 3 — Bidirectional coverage and robustness (Tranche C)

**F2: Aligned crop coverage**

- Seed from the Phase 1 winner; replace center-only sampling with deterministic
  random aligned 512 crops from native 1024 HEMIT, preserving physical scale.
- Same U-Net, losses, and sample exposures; 4 epochs.
- Advance only if object F1 improves without registration/pixel regression.
- For the reverse side, verify that crop coverage does not increase invented
  tissue or saturation failures.

**F3: Stain and acquisition robustness**

- Add training-only H&E stain-vector, brightness, gamma, blur, and noise
  augmentation; optionally test a hematoxylin optical-density input channel.
- Validate on external H&E fields for usability and OOD abstention, not DAPI
  accuracy (no paired external DAPI ground truth yet).
- Success is a pre-defined reduction in dark/blank/degenerate outputs and stable
  in-domain object metrics, not cosmetic improvement on one example.

**F4: Optional shared bidirectional architecture**

- Only after separate forward and reverse models pass their directional gates.
- Test a compact shared encoder with direction-specific stems/heads or FiLM
  conditioning against matched separate U-Nets; do not reuse the failed merged
  initialization.
- Success requires **non-inferior quality in both directions** and either CPU
  memory/latency or sample-efficiency gain. Otherwise keep separate models.
- Do not reproduce a large Swin/transformer or foundation backbone without a
  measured object/morphology gain and a CPU budget.

### Phase 4 — External validation and bidirectional release decision

Acquire an independent paired H&E–DAPI/mIF cohort before claiming generalization.
If no external paired data exists, the product claim remains internal research
validation. Only after external and UAT gates may test945 be read once, followed
by a model-card/version decision. Release as bidirectional only if both directions
pass; otherwise ship/label the verified direction and mark the other unavailable.
No production promotion in this workplan.

**DeepSeek — 2026-11-04:** Reordered reverse ahead of forward coverage because
the bidirectional capability is the USP. Added a future matched shared-architecture
test with an explicit non-inferiority/efficiency gate, instead of repeating the
failed merged initialization or claiming a shared network before evidence.

## 7. Compute and stop rules

| Tranche | Work | Indicative T4 budget | Entry condition |
|---|---|---:|---|
| 0 | UAT, both-direction eval repair, re-rank, diagnostics | 0 GPU-h | Current |
| A | F1 forward instance-aware experiment | 6–8 h | Phase 0 exit |
| B | R1 reverse information/rendering experiment | 8–12 h | Tranche A evidence |
| C | F2/F3 bidirectional coverage and robustness | 8–12 h | Forward and reverse directional gates |
| D | F4 optional shared bidirectional architecture | 6–10 h | Both directions non-inferior; explicit approval |

- One experiment at a time; no concurrent Kaggle training.
- Preflight must return SAFE before any pull/launch.
- Stop on quota risk, OOM, data/provenance mismatch, or no object progress after
  two epochs.
- Keep per-epoch checkpoints and a resume record in `LIVE_STATE.md`.
- Do not spend the next quota on an unchanged long fine-tune, CycleGAN, diffusion,
  or a large foundation model.

## 8. Decision forks

- If **Phase 0 re-ranking** finds an existing checkpoint with materially better
  object/nuclear preservation, promote it for UAT and defer paid training.
- If **F1** wins, make object-aware DAPI the forward candidate; proceed to R1
  before claiming the bidirectional path.
- If **F1 and F2** fail, inspect labels/registration/evaluator before buying a
  larger architecture.
- If **R1** shows DAPI-only is the information ceiling, keep reverse as an
  optional DAPI+panCK enhanced mode or mark it unavailable; never label it
  recovered H&E.
- If **forward passes but reverse fails**, ship/label forward-only and keep the
  bidirectional claim gated. If **reverse passes but forward fails**, do not
  release; forward is the quantitative anchor.
- If **both directions pass**, run the bidirectional UAT/release gate and only
  then consider the optional shared architecture.
- If external paired data cannot be obtained, do not claim external
  generalization or clinical utility.

## 9. Risks and mitigations

| Risk | Mitigation |
|---|---|
| Optimizing a flawed Otsu proxy | Independent detector + manual calibration + continuous proxy reporting |
| Registration error teaches blur | Audit/stratify; exclude irreparably misregistered patches |
| Auxiliary geometry damages intensity | Bound reconstruction weights; non-inferiority gates; stop if foreground fades |
| OOD example drives wrong tuning | Separate in-domain UAT from OOD abstention cases |
| Reverse hallucination looks convincing | Counterfactual tests, QC/abstention, synthetic labeling, no recovered-H&E claim |
| One direction masks the other | Independent directional gates; no bidirectional release from a forward-only pass |
| Shared architecture causes negative transfer | Keep separate models; matched non-inferiority/efficiency test only after both directions pass |
| Single-cohort overfit | Official splits now; external paired validation before release claims |
| Quota exhaustion mid-run | Small capped arms, per-epoch checkpoints, documented resume |

## 10. DeepSeek change record

The following additions were made by **DeepSeek on 2026-11-03 and 2026-11-04**,
with the purpose stated:

1. **UAT validity split** — because the quick-UAT inputs are external/schematic,
   not HEMIT; prevents treating an OOD image as the benchmark.
2. **Phase 0 no-GPU correctness gate** — because missing kornia, missing LR
   scheduler, object-insensitive selection, and RGB-DAPI luma can confound every
   paid experiment.
3. **Object-first metric hierarchy** — because count-density r=0.929 but object
   F1=0.0636 shows that global pixel metrics are not measuring the product need.
4. **Instance-geometry forward experiment** — because global soft Dice already
   failed and the literature supports centre/boundary supervision.
5. **DAPI+panCK information-ceiling test** — because DAPI-only is underdetermined
   for H&E morphology and HEMIT already contains panCK.
6. **Explicit diffusion/architecture deferral** — because native-1× evidence does
   not support diffusion and no architecture claim is valid before evaluation
   and data defects are removed.
7. **USP wording** — because a lightweight, object-validated, CPU-first model
   with abstention is defensible now; “first bidirectional” and clinical claims
   are not.
8. **Bidirectional USP reframe (2026-11-04)** — because the product thesis is the
   two-direction model system, not a forward-only model with a reverse demo. The
   claim is now bidirectional workflow + independent quality gates, with failed
   directions labeled/unavailable rather than hidden.
9. **Reverse promoted to Phase 2 (2026-11-04)** — because deferring reverse behind
   forward robustness under-optimizes the USP and delays the highest-risk
   information-ceiling question.
10. **Optional shared bidirectional architecture (2026-11-04)** — because a
    shared model is a legitimate long-term efficiency hypothesis, but only a
    matched, non-inferiority-gated test after both separate directions pass can
    justify it; the failed merged initialization is not repeated.

## 10.1 Addendum — F1 schedule-length result (2026-11-13)

The 16-epoch cosine continuation (A3 prior-10 + instance-5, only the schedule
changed) completed on Kaggle T4 and was evaluated on val63/1024. It peaked at
**epoch 12**: micro F1 **0.1550** (+16.7% over legacy 0.1328), location F1
0.312, count error **0.271** (passes ≤0.30), density r **0.872** (fails ≥0.90),
split/merge **0.097/0.092** (worse than legacy 0.074/0.076), p99 39.3. Epoch 16
regressed to 0.1496. Decision: **DO_NOT_PROMOTE**. The four-epoch screen was
under-trained for strict F1, but longer training alone shifts errors toward
splits/merges and does not meet the gate. On maxpmx OOD the e12 checkpoint
falls to micro F1 0.0256 (legacy 0.0478), so the HEMIT gain does not transfer.
Artifacts: `docs/f1_schedule16/`, `docs/maxpmx/f1_e12_forward_val_otsu.json`.
Next technical direction: object separation/merge control and source-grouped
external validation, not another schedule extension.

## 11. References

- Bian C, Philips B, Cootes T, Fergie M. HEMIT: H&E to
  Multiplex-immunohistochemistry Image Translation with Dual-Branch Pix2pix
  Generator. arXiv:2403.18501; MICCAI 2024 Workshops, Springer 2025.
  https://arxiv.org/abs/2403.18501
- Liu Z, et al. Robust virtual staining of landmark organelles with Cytoland.
  Nature Machine Intelligence 2025. https://doi.org/10.1038/s42256-025-01046-2
- Zhang Y, et al. Pixel super-resolved virtual staining of label-free tissue
  using diffusion models. Nature Communications 2025.
  https://doi.org/10.1038/s41467-025-60387-z
- Huang L, et al. A robust and scalable framework for hallucination detection in
  virtual tissue staining and digital pathology. Nature Biomedical Engineering
  2025. https://doi.org/10.1038/s41551-025-01421-9
- Liu X, et al. BCI: Breast Cancer Immunohistochemical Image Generation Through
  Pyramid Pix2pix. CVPR Workshops 2022.
  https://doi.org/10.1109/CVPRW56347.2022.00198
- Rivenson Y, et al. Virtual histological staining of unlabelled
  tissue-autofluorescence images via deep learning. Nature Biomedical
  Engineering 2019. https://doi.org/10.1038/s41551-019-0362-y
- Burlingame EA, et al. SHIFT: speedy histopathological-to-immunofluorescent
  translation of whole slide images using conditional generative adversarial
  networks. SPIE 2018. https://doi.org/10.1117/12.2293249
