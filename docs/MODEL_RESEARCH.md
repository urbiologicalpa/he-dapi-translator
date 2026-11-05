# Unified bidirectional model research — U-001 proposal

> **Date:** 2026-10-27; warm-start pilot completed/rejected 2026-10-28.
> **Status:** architecture proposal; merged-initialization screen failed, so
> U-001 remains untested from scratch and is not a novelty claim. **Author:**
> OpenCode with focused multi-agent architecture, literature, and
> training-correctness reviews requested by the user.
> **Constraints:** Kaggle T4 training only; 3.7GB CPU-only development/inference;
> limited GPU quota. No local model training or clinical validation is implied.

## 1. Decision in one paragraph

Test **one shared-morphology U-Net trunk with small modality-specific input stems
and output heads**, packaged as one generator checkpoint for both directions.
Keep the existing separate U-Nets as the control. The hypothesis is parameter
efficiency and useful shared nuclear morphology—not biological invertibility.
Do not add cycle consistency, Swin, diffusion, or a large pathology foundation
model to the first comparison.

This is an engineering combination of established pix2pix, domain-conditioning,
and domain-specific-normalization ideas. A targeted literature search found no
confirmed peer-reviewed demonstration of **one weight set/single generator doing
the exact H&E→DAPI and DAPI→H&E pair**, but this is not proof that none exists.
The exact bidirectional domains and all component ideas have precedents.

## 2. Why not simply make the two mappings inverses?

Let \(H\) be H&E and \(D\) be DAPI. Forward translation estimates a conditional
mapping \(G(H,F)\approx D\); reverse translation estimates \(G(D,R)\approx H\).
The reverse distribution \(p(H\mid D)\) is one-to-many: DAPI does not uniquely
specify eosin, cytoplasm, stroma, glands, or tumour morphology.

A cycle penalty

\[
L_{cycle}=\|G(G(H,F),R)-H\|_1+\|G(G(D,R),F)-D\|_1
\]

does not solve this. If a fabricated \(\widetilde H\) satisfies
\(G(\widetilde H,F)=D\), its reverse cycle error can be zero while its tissue
morphology is false. Strong forward cycle pressure can also encourage hidden
information in imperceptible DAPI perturbations. Therefore:

- paired L1/SSIM supervision remains dominant;
- cycle loss is **zero in U-001** and is never a selection metric;
- any later low-weight cycle ablation must pass counterfactual hallucination
  tests, not merely improve cycle error;
- reverse output remains **DAPI-conditioned H&E-like visualization**.

## 3. Architecture and exact parameter reasoning

The current generator has four downsamplings, `ngf=64`. Including convolution
biases and BatchNorm affine parameters, its parameter count is

\[
P(i,o)=6{,}164{,}480+1024i+2049o.
\]

Hence forward \(P(3,1)=6{,}169{,}601\), reverse
\(P(1,3)=6{,}171{,}651\), and separate generators total **12,341,252**
parameters (about **47.1MiB FP32**).

| Candidate | Approx. parameters | Assessment |
|---|---:|---|
| Separate U-Nets (control) | 12.341M | No negative transfer; two generator artifacts. Same per-direction inference cost as unified. |
| Shared encoder + dual decoders | 9.585M | Saves one encoder; forces both modalities through one input representation. |
| Single fully conditioned U-Net | 6.17M | Maximum sharing, but input/output semantics and decoder capacity interfere most. |
| **U-001: stems/heads + shared trunk** | **6.180M** | **Recommended minimal change; separate modality semantics with shared morphology.** |

### U-001 structure

- Input stems \(S_H:\mathbb{R}^3\to\mathbb{R}^{64}\) and
  \(S_D:\mathbb{R}^1\to\mathbb{R}^{64}\), replacing direction-specific `enc1`.
- Shared `enc2–enc4` and `dec4–dec2` trunk, retaining the same skip connections.
- Output heads \(O_D:\mathbb{R}^{128}\to\mathbb{R}^{1}\) and
  \(O_H:\mathbb{R}^{128}\to\mathbb{R}^{3}\), replacing direction-specific `dec1`.
- Direction-specific BatchNorm affine parameters and running statistics in shared
  blocks. Only the selected direction executes at inference.

Approximate accounting:

\[
P_{U001}=6{,}164{,}416+4{,}224+8{,}196+2{,}688
=\boxed{6{,}179{,}524}
\]

or **23.6MiB FP32**, about **49.9% fewer generator parameters** than separate
models. This does **not** halve activation memory, FLOPs, or latency. A single
artifact is operationally simpler; quality must be established experimentally.

The package model must expose direction explicitly. “Auto” routing is a UI
feature, not permission to hide preprocessing or uncertainty.

## 4. Objective and interference measurement

For paired predictions \(\widehat D=G(H,F)\) and \(\widehat H=G(D,R)\), use the
existing direction-specific primary losses:

\[
\ell_t=\lambda_{L1}\|\widehat y_t-y_t\|_1+
\lambda_{SSIM}(1-\operatorname{SSIM}(\widehat y_t,y_t))+
\lambda_{GAN}\ell_{cGAN,t}.
\]

Start with the clean baseline weights, separate training-only PatchGANs, and no
cycle/gradient/colour/DISTS additions. Soft nuclear Dice is a forward auxiliary,
not a substitute for object-level evaluation.

Alternate directions across microbatches to bound activation memory and expose
each direction to the same number of samples. Measure negative transfer directly:

\[
c=\frac{\nabla_\theta\ell_F\cdot\nabla_\theta\ell_R}
{\|\nabla_\theta\ell_F\|_2\,\|\nabla_\theta\ell_R\|_2+\epsilon}.
\]

Persistent \(c<0\) plus worse held-out metrics is evidence against sharing; a
cosine value alone is not a reason to add another optimizer. If U-001 loses, keep
separate models rather than increasing complexity.

### Mandatory optimizer correction first

The current paired trainer backpropagates generator adversarial loss through an
unfrozen discriminator after discriminator gradients were accumulated
(`src/models/train_paired.py:110-161`). Freeze D during G backward and restore it
afterward. Gradient-accumulation tails also need explicit per-network pending
counts and correct normalization (`train_paired.py:189,204-207`).

No architecture comparison is valid until regressions prove:

1. G backward leaves every `D.grad` unchanged/None while G still receives GAN
   gradients;
2. D updates are unchanged by the presence of G backward;
3. a one-sample accumulation tail has the correct scale and steps only nonempty
   optimizer groups;
4. seeds, data order, initialization, code/config hashes, and SSIM backend are
   recorded. Warm starts must be weights-only with fresh Adam/discriminators.

## 5. Literature map and transferable ideas

| Evidence | What it establishes | What it does **not** establish for us |
|---|---|---|
| [HEMIT, MICCAI workshop 2024](https://arxiv.org/abs/2403.18501) | Aligned same-section H&E→DAPI/CD3/panCK; CNN+Swin improves its forward benchmark; StarDist/QuPath downstream analysis. | Not bidirectional; “dual-branch” is not two directions. |
| [Scalable multi-staining, PLOS Comput Biol 2025](https://doi.org/10.1371/journal.pcbi.1013516) | Shared H&E encoder, eight stain decoders, paired/unpaired cycles, modular deployment and QC. | H&E→many, not exact reciprocal H&E↔DAPI. |
| [StarGAN, CVPR 2018](https://openaccess.thecvf.com/content_cvpr_2018/html/Choi_StarGAN_Unified_Generative_CVPR_2018_paper.html) | One target-conditioned generator for arbitrary domain pairs. | Not pathology-specific or proof of structure preservation. |
| [HistoStarGAN, KBS 2023](https://doi.org/10.1016/j.knosys.2023.110780) | Unified stain transfer/normalization/segmentation and explicit warnings about altered nuclei/markers. | Not H&E↔DAPI; visual plausibility is not biological fidelity. |
| [DUST, IEEE ISBI 2025](https://doi.org/10.1109/ISBI60581.2025.10980971) | One source+target-conditioned diffusion model across H&E/MT/PAS/PASM. | No DAPI; diffusion is not the first CPU/T4 baseline. |
| [SACSI-CUT, SPIE 2025](https://doi.org/10.1117/12.3041579) | DAPI+eosin fluorescence→H&E with structure/intensity constraints. | One-way and not DAPI-only; eosin supplies missing morphology information. |
| [Xing et al., IEEE TMI 2021](https://doi.org/10.1109/TMI.2020.3042789) | Exact H&E/DAPI domains with bidirectional mappings for nucleus-detection adaptation. | Separate translation generators and a different downstream goal; not one artifact. |
| [FPM2Stain Net, BOE 2026](https://doi.org/10.1364/BOE.586327) | Shared encoder–fusion–decoder jointly outputs H&E/DAPI/LAP2/panCK from FPM input, with structural constraints. | Not H&E/DAPI cross-input reciprocal translation; much heavier pipeline. |

Recent unified H&E→multi-IHC models (UNIStainNet, PGVMS, HUSE) further support
conditioning/modularity, but do not confirm exact H&E↔DAPI reciprocity. Therefore
our defensible contribution is a **lightweight, explicitly evaluated single-artifact
H&E↔DAPI research workflow**, subject to evidence—not “the first bidirectional
stain model.”

## 6. Fair T4 experiment contract (proposed U-001-A/B)

**Question:** at equal directional sample exposures, does U-001 preserve both
directions while halving generator weight storage?

### Arms and initialization

- **A (control):** separate unchanged U-Nets, two independent discriminators.
- **B (candidate):** U-001, same trunk/width, modality stems/heads and
  direction-specific normalization, same two discriminators.
- Same official splits, preprocessing, augmentation, primary losses, LR, AMP,
  batch1/effective8, validation crops, and checkpoint policy.
- Cleanest comparison is from scratch with identical trunk initialization. Any
  warm start must use the same declared donor mapping in both arms and fresh
  optimizer/discriminator state.

### Compute accounting

For \(N=3717\), batch \(B=1\), accumulation \(A=8\):

- one **bidirectional epoch** means each direction sees all 3717 pairs once;
- each arm consumes **7434 directional microbatches/epoch**;
- each direction has \(464\times8+5=3717\) samples, hence **465 updates/epoch**;
- separate models have 930 direction-specific updates; a unified joint optimizer
  may have 465 joint updates. Match **sample exposures and wall-clock**, not the
  raw optimizer-step count;
- record T4 wall time including data stalls, validation, and checkpointing.

Use 512px for the architecture screen, not a costly 1024 release run. First run a
small deterministic shape/gradient/20-step smoke. Then use a capped two-arm pilot;
measure throughput before promising total hours. Do not run both arms concurrently
on the limited quota. Extend to at most four bidirectional epochs only if both
arms show learning and the candidate is not already clearly inferior. A second
seed is confirmation, not part of the first spend.

### Selection and no-go gates

Evaluate the same val-50 every epoch with forward hard Dice added to logging.
Forward candidates must first reach **hard Dice ≥0.4315** on the comparable 1024
protocol before biological eligibility; then use the frozen L1/SSIM composite.
Do not compare D-loss across runs. FID/LPIPS are secondary diagnostics on best
and last only. Confirm selected candidates on val630 with per-image results and
appropriately grouped/bootstrap intervals; touch test945 only after final model
selection.

Proposed screen non-inferiority margins (to ratify before launch):

- either direction: SSIM drop >0.01, PSNR drop >0.2dB, or L1 increase >5%;
- forward: hard Dice drop >0.02; final FID increase >5% or LPIPS increase >0.01;
- persistent gradient conflict plus validation degradation;
- NaN/OOM/data fallback/provenance mismatch: immediate stop.

Proceed only if both directions pass **and** U-001 provides either CI-supported
quality/sample-efficiency improvement or at least 25% parameter/memory saving.
Otherwise retain separate models. A successful screen still requires object-level
nuclear F1/count/density, reverse hallucination counterfactuals, and CPU RSS/
latency tests before product integration.

## 7. Product/package implications

The `he-dapi` and `napari-he-dapi` 0.1.2 source packages are **forward-only
alpha artifacts**: `WEIGHT_FILES` contains only `he2dapi`
(`packages/he-dapi/src/he_dapi/model.py:14-20`). Their reverse CLI/widget choices
currently fail rather than provide a working model. They must not be represented
as proof of a bidirectional release.

Before a U-001 package release:

- one signed/checksummed manifest defines both directions, stems/heads,
  normalization, preprocessing, SHA/revision, and quality status;
- the package reuses one verified inference core rather than duplicating the
  training architecture; it caches the model and does not reload per tile;
- forward-only packages fail clearly on reverse until a verified reverse artifact
  exists; large-input memory and napari UI threading are fixed separately;
- v0.1.x artifacts remain unchanged. New weights require an explicit version and
  user-approved publish; epoch200 became canonical on 2026-10-28 (HF commit
  `30f820b5…`, API/package SHA `849697d7…`). PyPI 0.1.2 republish remains pending.

## 8. First execution: warm-start integration pilot (2026-10-28)

To avoid an immediate from-scratch two-arm quota spend, the first run tests a
narrower question: can one artifact be initialized from the two strongest
teachers and then preserve both directions?

- **Kernel:** `bikasash/he-dapi-u001-shared-trunk-pilot` (T4, 2 epochs, 512px).
- **Seeds:** forward legacy-200 SHA `6789d7d2…4042aa`; reverse Stage2.5b-20 SHA
  `652438e1…0fd108`.
- **Initialization:** shared convolutions averaged; per-direction BN, stems and
  heads copied from their teacher.
- **Recipe:** batch 2 × accumulation 4, lr 3e-5, GAN 1 / L1 100 / SSIM 10; no
  cycle, DISTS, colour, gradient, or nuclei term.
- **Measured merge damage (val-50, 512):** forward L1 0.0325 / SSIM 0.5323 /
  Dice 0.2696; reverse L1 0.3446 / SSIM 0.1255. The averaged trunk is not a
  valid weighted average of independently trained basins, so this pilot is a
  **recovery screen**, not evidence for or against U-001 from scratch.
- **Decision rule:** inspect epoch 1 and epoch 2 validation. If reverse/forward
  do not recover toward teacher quality, reject merged initialization and keep
  the separate models; do not spend on FID/LPIPS or extension. Any later
  architecture claim still requires the compute-matched arms in §6.
- **Final result (2/2 epochs, rejected):** best epoch 1 had forward L1 0.0236 /
  SSIM 0.7560 / **Dice 0.0603** and reverse L1 0.1549 / SSIM 0.4478. The matched
  512 teachers score forward Dice 0.1638 / SSIM 0.7662 and reverse SSIM 0.5131.
  Epoch 2 worsened forward Dice to 0.0388 and reverse SSIM to 0.4281.
- **Conclusion:** reject merged initialization. Averaging independently trained
  trunks is not a valid model-soup operation here; the resulting damage cannot
  be repaired in two pixel-only epochs. Keep separate models. A future U-001
  test must start from matched initialization, include a forward nuclei term,
  and use the compute-matched arms in §6. No FID/LPIPS was spent.

## 9. Contribution and next handoff

This document adds the mathematical architecture, literature position, objective,
parameter accounting, compute equivalence, falsification gates, and package
implications. It is linked from `ARCHITECTURE_REVIEW.md`, `TRACKER.md`, and
`progress.json`. The current GPU run is the recovery screen in §8; optimizer
correctness is fixed and regression-tested (60 passed, 1 skipped, 3 deselected).

## 10. Post-UAT improvement direction — DeepSeek 2026-11-03

**Added by DeepSeek because the quick UAT and val630 object metrics changed the
priority from architecture exploration to object-faithful forward improvement.**
No GPU was launched; quota is exhausted. The full plan is
[`MODEL_IMPROVEMENT_WORKPLAN.md`](MODEL_IMPROVEMENT_WORKPLAN.md).

Key conclusions:

- The quick-UAT inputs were an external maxpmx H&E image and a schematic DAPI
  image, not HEMIT. They expose a real usability issue but are not a benchmark
  verdict and must not be used for model selection.
- The product thesis is **bidirectional virtual staining as one workflow**, not
  a forward-only model with a reverse demo. Forward is the quantitative anchor;
  reverse is first-class but must be labeled H&E-like and pass its own gate.
  Forward’s bottleneck is nucleus instance fidelity (`object F1 0.0636` with
  `count-density r=0.929`), not coarse density. The next model experiment is
  instance-aware supervised DAPI regression with centre/boundary geometry, not
  another global soft-Dice or long fine-tune.
- Before any paid experiment: repair the Otsu evaluator with an independent
  learned detector, guarantee true differentiable SSIM on Kaggle, implement the
  declared LR schedule, make checkpoint selection object-aware, and fix RGB-DAPI
  luma preprocessing. These are correctness gates, not model novelty.
- Reverse is a **first-class Phase 2** direction because bidirectional capability
  is the USP; it must still be labeled “H&E-like visualization.” Test DAPI-only
  versus DAPI+panCK as an information-ceiling experiment before buying more
  reverse capacity.
- A future **shared bidirectional architecture** is an efficiency hypothesis only
  after both separate models pass. It must beat matched separate U-Nets on
  non-inferiority plus CPU/sample efficiency; the failed merged initialization is
  not repeated.
- Do not spend quota on diffusion at native resolution, CycleGAN, large Swin/ViT
  backbones, another merged bidirectional warm start, or FID-only tuning. The
  closest diffusion evidence shows no significant 1× advantage, and the merged
  warm start already failed.
- Defensible USP: a lightweight, deterministic, CPU-first **bidirectional**
  virtual-staining system with object-level forward validation, reverse
  hallucination controls, documented operating range, and abstention/QC—not a
  “first bidirectional” architecture claim.

**DeepSeek — 2026-11-04:** Reframed the post-UAT direction after the user
clarified that the model’s bidirectional capability itself is the USP. Reverse
moved from “subordinate assist” to Phase 2 with an independent gate; the plan now
distinguishes bidirectional *workflow* from a shared *network*.
