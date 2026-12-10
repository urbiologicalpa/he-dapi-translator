# S3-032 — Integrated bidirectional research plan

Date: 2026-12-05 UTC  
Task: `S3-032` under `docs/program/SPRINT-04_PLAN.md`  
Status: **PLANNING AND PRE-REGISTRATION ONLY — NO EXPERIMENT EXECUTION**  
Scope: independent H&E→DAPI and DAPI→H&E-like research paths, shared product
correctness, human review, and budget decisions.

> Both directions remain in scope. Neither direction is sacrificed to make the
> budget or evidence problem appear smaller. The immediate eligible path is
> Scenario A (0 GPU) for both. Reverse output is always **H&E-like visualization**
> for research use, never a diagnostic stain substitute. No external-cohort
> generalization is inferred from HEMIT. maxpmx is an OOD diagnostic only.
> `test945` remains sealed; H1/H4/H5 remain human gates.

## 0. Decision summary

1. **Forward next scientific job:** implement and, only after explicit S3-033
   authorization and host clearance, execute once the memory-bounded **D-A-R**
   in §4. It changes process/memory implementation only. The stopped D-A result,
   original science rule SHA-256
   `88805b0e692092b25dc1d0ce2406b35a1b111450a61ad5c66d6f2abaf85ba2b6`,
   and `INCONCLUSIVE — technical/resource stop` adjudication are unchanged.
2. **Reverse next scientific job:** **R1** selected-generator identity and direct
   full-val630 perceptual provenance, with **R2** preprocessing parity as its
   product-facing companion. These close attribution/parity gaps; they do not
   establish release quality.
3. **Product now:** P0-1 same-SHA distribution, P0-2 selected-artifact ONNX,
   P0-5 exact-digest staging/promotion, then P0-4a provenance, P0-4b
   QC/OOD/abstention, and P0-3 fail-closed WSI/worker controls.
4. **GPU:** no forward or reverse GPU arm is justified now. Forward lacks a
   directional prediction for every gate-v2 item. Reverse lacks an owner-frozen
   numeric model-quality gate and a mechanism that predicts every item in it.
   Scenario C's larger envelope would not relax either admission rule.
5. **Human review:** agent work remains dry-run/logistics. The owner must name
   the human protocol owner and recruitment lead, authorize recruitment inputs,
   and resolve H1 content with a qualified human pathologist lead.

## 1. Integrated critical path and current evidence

### 1.1 Protocol boundaries that cannot be crossed

- The primary forward protocol is **registered val1024**, H5 SHA-256
  `2f339c4cf2d17d3bd349492acd6bbd719a353a293191f15e93cd341cf762443a`,
  rows `0,10,...,620` (`n=63`), StarDist `2D_versatile_fluo`, and Hungarian
  one-to-one matching at IoU `>=0.5`. Detector, crops, registration state, and
  split are fixed. Gate-v2 semantic SHA-256 is
  `15497d67aaf61d6e96f301cb27592eaf9af519fb897cbf087fb9052662ba2702`.
- Reverse P0.3 (unregistered val512/63), P0.5 (unregistered val1024/63), val50,
  and full val630 are different protocols/subsets. They are reported separately.
  No reverse object result is borrowed from forward and no val50 result is
  treated as full-split evidence.
- The selected artifacts are distinct by direction: forward generator
  `849697d73e9315a558d5963d1fa256e79fdaeefd1eb541017a1f196596f8891a`;
  reverse generator
  `8d275c83bef894f431ade2c149dc43473c6dd9d2548c2eb4b1268a7f7dff802c`.
- StarDist is an object proxy, not a pathology reference standard. Source-prefix
  bootstrap groups are not verified patient IDs. Human pathologists are the
  reference standard for the human-review track.
- A diagnostic evidence-completeness gate below is not a new model-quality
  threshold. Missing numeric acceptance limits remain `UNKNOWN`, not implicitly
  passed. Owner-approved thresholds must be frozen before relevant unblinding.

### 1.2 Evidence-linked status

| Path | Established evidence | Blocking uncertainty/failure | Immediate critical action |
|---|---|---|---|
| Forward model | Registered legacy e200: micro F1 0.2605, count 0.2951, density 0.7905, split 0.0640, merge 0.0627, p99 40.78, blank 0. F1-e12 F1 0.3011 and Stage2.5b e17 F1 0.1863 do not pass gate v2. M1/M2/M2b/M2c all `DO_NOT_PROMOTE`. | No arm predicts joint movement in F1, count, density, split, merge, p99, and blank. H-C wiring and H-B target mismatch are real defects without established full-gate effects. | D-A-R resolves only whether decoder-recoverable loss exists at frozen M2-CAL e5/p0.5. It is not a gate evaluation or a training arm. |
| Forward decoder | M2-CAL e5/p0.5: F1 0.3160959, count 0.2840841, density 0.9343722, split 0.0576225, merge 0.06267756. D-A stopped after row 0 at peak RSS 1285.9 MiB and 597.41 s. | Aggregate control parity, oracle F1, and default-FN candidate recovery are `N/A`. Row-0 values cannot be extrapolated. | Separate generator, detector, and decode processes; exact cache/control parity; <=1 GiB job-tree RSS; one fixed 63-row result. |
| Reverse baseline | Selected Stage2.5b e20 direct val630/512: L1 0.105361, PSNR 17.60098, SSIM 0.467175, Pearson 0.690555 with source-prefix CIs. P0.5 val63/1024: location precision 0.992012, recall 0.358367, F1 0.519565; blank 0/63. | High precision/low recall is conservative subset detection, not complete morphology. Full selected-generator FID/LPIPS, count/density/split/merge, blinded hallucination, and external OOD evidence are absent. | R1/R2 identity and parity, then R3 failure/counterfactual and R5 OOD protocols. |
| Reverse perceptual provenance | val50/1024 reports FID 239.18 and LPIPS 0.4875 against full container SHA `652438e1…fd108`. | The full container and selected generator are byte-distinct; tensor equality is unknown. val50 is not val630. | R1 exact state-dict comparison and direct selected-generator full-val630 evaluation. |
| Reverse later experiments | R1 control e4 has higher unregistered val63/1024 location F1 0.587802; aligned panCK 0.595176 and sham 0.591177. | R1 control saturated fraction 0.072550 with 3/63 patches >50% saturated; no full val630 pixel/perceptual result; no paired panCK-minus-sham effect CI. R1 is `DO_NOT_PROMOTE`. | Do not post-hoc replace the baseline or use panCK/sham as a DAPI-only rescue arm. |
| Shared product | Local FastAPI verifies both selected SHAs; one 512 in-domain UAT case/direction; WSI endpoint correctly returns 501. | Overall same-SHA `FAIL`: package/HF reverse absent, stale recorded PyPI, selected ONNX parity absent, provenance/OOD abstention missing, real WSI UAT absent, staging/prod controls defective. | Product P0 queue in §5 before any release discussion. |
| Human review | Recruitment/H1 pack is actionable; protocol v0.3 is DRAFT; harness has a fail-closed dry-run route. | H1 pending, OSF not submitted, no ethics/DUA determination, no enrolled readers, no human-scored reverse pack, no key opening. | R4 synthetic dry-run plus owner-led H1/recruitment; pilot cannot close release evidence. |
| Sealed test and release | Full val evidence exists only in part; current models remain research controls/defaults. | Selected-artifact test945 metrics, complete human gates, resource/UAT evidence, and manual approval are absent. | Keep test945 sealed. Any missing release item yields `DO_NOT_PROMOTE`. |

### 1.3 Integrated dependency graph

```text
S3-033 owner/PM decision: Scenario A, both directions, no GPU
  ├─ Product lane: P0-1 -> P0-2 -> P0-5 -> P0-4a -> P0-4b -> P0-3/P1
  │                    └─ R2 preprocessing fixtures feed same-SHA/package tests
  ├─ Forward lane: D-A-R implementation + host verification -> one D-A-R result
  │                    ├─ SUPPORT -> pre-register deterministic non-oracle 0-GPU screen
  │                    ├─ SCREEN_FAIL -> close decoder route; retain legacy control
  │                    └─ INCONCLUSIVE -> close H-A as unresolved; no altered retry
  ├─ Reverse lane: R1 identity/perceptual + R2 parity -> R3A cached failures
  │                    -> R3B counterfactuals -> R5 OOD/QC
  │                    -> owner-frozen independent reverse numeric gate
  ├─ Human lane: owner recruitment decisions -> qualified lead -> I1-I12/OSF/ethics
  │                    -> H1 signatures -> enrollment/training -> pilot
  │                    -> variance-sized full MRMC -> score lock -> human unblind
  └─ Convergence: independent forward gate + independent reverse gate
                       + same-SHA/UAT/ONNX/resource/OOD evidence
                       + full human evidence + H4 sealed-test decision + H5
```

Product repairs can proceed without model improvement. Human recruitment can
proceed without GPU. Neither substitutes for the other's evidence.

## 2. Literature-grounded reverse hypotheses

### 2.1 Hypotheses, predictions, and non-arm decisions

| ID | Hypothesis and internal rationale | Directional diagnostic prediction | Required 0-GPU discriminator | Arm consequence now |
|---|---|---|---|---|
| H-R0 | **Attribution/preprocessing mismatch may contaminate interpretation.** val50 names a byte-distinct container and stale `luma` metadata conflicts with the ch2 contract. | Equivalent grayscale/RGB-blue encodings should be bitwise identical after preprocessing; tensor equality, if present, resolves weight identity but not subset/protocol equivalence. A luma-discordant fixture must not silently compare equal. | R1 + R2. | Correctness only. No retrain or metric transfer by association. |
| H-R1 | **Nuclear-information bottleneck/omission.** DAPI directly supplies nuclear contrast but not all cytoplasmic, stromal, or color information; selected output has high location precision but low recall, blur, and limited eosin. | Nuclear omission/location error will be worse in the already observed high-density and low-H&E-intensity strata; global pixel/perceptual summaries may conceal these strata. | R3A all-available cached cases and R3B paired deletion/insertion/shuffle controls, with source/density/intensity strata and grouped CIs. | Supports failure localization only. It does not identify whether capacity, loss, schedule, or data is the remedy. |
| H-R2 | **Appearance–content dissociation.** Distributional/perceptual realism can coexist with invented or omitted structures; HEMIT itself shows why SSIM alone can hide a weak marker [L1], and broader reviews report metric/task disagreement [L2–L4]. | FID/LPIPS/SSIM rankings need not agree with nuclear-preservation or hallucination rankings; no single metric is sufficient. | R1 direct perceptual results reported jointly with R3 object/failure results and R4 human endpoints. | No checkpoint selection by FID/LPIPS alone and no architecture arm by analogy. |
| H-R3 | **Counterfactual and OOD inputs can elicit plausible but unsupported structures.** Blank counterfactual passes and zero automated flags do not cover realistic hallucination or valid-but-OOD input [L6,L7]. | Structurally invalid inputs must abstain without pixels; deletion/insertion/shuffle can expose omission/invention; low-signal/schematic/maxpmx behavior can differ from in-domain behavior. | R3B + R5 with frozen cases and thresholds. | Motivates fail-closed QC, not an OOD training claim or external generalization. |
| H-R4 | **Longer/alternative training is not yet a coherent mechanism.** R1 control improves one proxy F1 but has severe saturation; panCK and sham are close. | Any candidate intervention currently has conflicting predictions: location F1 may rise while saturation and other unmeasured gate items worsen. | Offline R1 paired contrasts may be reported, with no equivalence claim; complete reverse gate must be frozen before new result review. | **No reverse GPU arm.** No checkpoint, architecture, loss, panCK, or schedule shopping. |

Literature motivates the measurements, not an expected numerical gain on HEMIT.
Published results from other tissues, modalities, or cohorts are not imported as
acceptance thresholds or evidence about this selected generator.

### 2.2 External literature register (accessed 2026-12-05)

- **[L1]** Bian C, Phillips B, Cootes T, Fergie M. *HEMIT: H&E to
  Multiplex-immunohistochemistry Image Translation with Dual-Branch Pix2pix
  Generator.* arXiv:2403.18501v2 (2024). Same-section registration, DAPI/panCK/
  CD3 context, downstream StarDist analysis, and the limitation of SSIM alone for
  imbalanced markers. https://arxiv.org/abs/2403.18501
- **[L2]** Bai B, Yang X, Li Y, et al. *Deep learning-enabled virtual
  histological staining of biological samples.* Light: Science & Applications
  12, 57 (2023). Supports paired-registration care and complementary pixel,
  cellular-feature, downstream, and expert evaluation.
  https://doi.org/10.1038/s41377-023-01104-7
- **[L3]** Latonen L, Koivukoski S, Khan U, Ruusuvuori P. *Virtual staining for
  histology by deep learning.* Trends in Biotechnology 42(9), 1177–1191 (2024).
  Supports intended-use-specific computational and histological validation and
  expert assessment of artifacts. https://doi.org/10.1016/j.tibtech.2024.02.009
- **[L4]** Klöckner P, Teixeira J, Montezuma D, et al. *H&E to IHC virtual
  staining methods in breast cancer: an overview and benchmarking.* npj Digital
  Medicine 8, 384 (2025). Reports that pixel/distributional metrics can diverge
  and that distributional similarity does not establish preservation of
  pathological information. https://doi.org/10.1038/s41746-025-01741-9
- **[L5]** Macenko M, Niethammer M, Marron JS, et al. *A method for normalizing
  histology slides for quantitative analysis.* IEEE ISBI 2009, 1107–1110.
  Grounds optical-density stain-vector/deconvolution measurements; it does not
  validate a synthetic image. https://doi.org/10.1109/ISBI.2009.5193250
- **[L6]** Cohen JP, Luck M, Honari S. *Distribution Matching Losses Can
  Hallucinate Features in Medical Image Translation.* MICCAI 2018, 529–536.
  Motivates explicit feature addition/removal controls rather than trusting
  target-distribution realism. https://doi.org/10.1007/978-3-030-00928-1_60
- **[L7]** Huang L, Li Y, Pillar N, Keidar Haran T, Wallace WD, Ozcan A. *A
  robust and scalable framework for hallucination detection in virtual tissue
  staining and digital pathology.* Nature Biomedical Engineering (2025).
  Distinguishes technical and realistic hallucinations and uses independent
  pathologist quality assessment. Its reported detector performance is **not**
  transferred to this repository. https://doi.org/10.1038/s41551-025-01421-9
- **[L8]** Heusel M, Ramsauer H, Unterthiner T, Nessler B, Hochreiter S. *GANs
  Trained by a Two Time-Scale Update Rule Converge to a Local Nash Equilibrium.*
  NeurIPS 2017. Origin of FID as a distributional feature statistic.
  https://proceedings.neurips.cc/paper/2017/hash/8a1d694707eb0fefe65871369074926d-Abstract.html
- **[L9]** Zhang R, Isola P, Efros AA, Shechtman E, Wang O. *The Unreasonable
  Effectiveness of Deep Features as a Perceptual Metric.* CVPR 2018, 586–595.
  Origin of LPIPS on natural-image perceptual judgments, not a pathology
  reference standard. https://doi.org/10.1109/CVPR.2018.00068
- **[L10]** FDA, Health Canada, MHRA. *Good Machine Learning Practice for
  Medical Device Development: Guiding Principles* (2021). Used only as an
  engineering/evidence checklist for data independence, reference standards,
  representative testing, clear information, and monitoring—not as a claim of
  regulatory clearance. https://www.fda.gov/media/153486/download

## 3. Required reverse 0-GPU protocols

### Common execution policy

Every execution requires the corresponding rule hash below, exact input/code/
metric implementation hashes, CPU-only settings, no network/Kaggle, host resource
clearance before model loading, immutable new dated outputs, and one fixed stop.
No threshold/checkpoint/seed shopping, result-JSON mutation, cross-registration
comparison, or `test945` access. FID/LPIPS always report implementation, weights,
normalization, sample count, and small-n limitations; they are never standalone
quality gates [L4,L8,L9].

### 3.1 R1 — selected-generator perceptual provenance

- **Hypothesis:** H-R0/H-R2. Exact tensor comparison will resolve whether the
  selected generator and full training container contain the same generator
  weights; direct evaluation is still required for full-split perceptual values.
- **Control/change:** measurement only. Compare generator state-dict keys,
  shapes, dtypes, and exact tensor values between selected SHA `8d275c83…f802c`
  and container SHA `652438e1…fd108`. Byte equality is not required for tensor
  equality; inequality is reported as inequality, not repaired.
- **Direct perceptual protocol:** selected generator only, all 630 rows of
  `hemit_val_512.h5` SHA `b2b7a382…8d201`, manifest 512 preprocessing, frozen
  FID/LPIPS implementations. Stream predictions/features; store prediction and
  feature hashes. Do not compare val50 and val630 as matched subsets.
- **Evidence gate:** identity labeled `EQUAL`, `NOT_EQUAL`, or `TECHNICAL_UNKNOWN`;
  direct FID/LPIPS complete at `n=630` with no null/`UNKNOWN` fields. Otherwise
  R1 is `INCONCLUSIVE`. This is not a quality pass.
- **Budget/stop/seal:** 0 T4h; <=1 GiB RSS; 12 h wall cap; identity phase then
  one fixed perceptual result or technical stop. test945 sealed.
- **Rule SHA-256:** `4c4505fbe7c3f2039bb5eb0547fc7f14d1399b3bfb898879ef4d2d32c423033c`
  (canonical line in Appendix A).

### 3.2 R2 — preprocessing parity

- **Hypothesis:** H-R0. Semantically equivalent grayscale and RGB-blue inputs
  should produce identical normalized tensors; a discordant luma input should
  expose an incorrect conversion.
- **Control/change:** manifest control preserves grayscale and selects RGB
  channel 2, mapping to `[-1,1]`; only container encoding changes on identical
  underlying pixels. Fixtures: grayscale, replicated RGB, blue-only RGB, and
  RGB whose luma differs from blue.
- **Evidence gate:** bitwise tensor/shape/dtype/range parity for equivalent
  encodings and successful luma-discordance detection. No model load is needed;
  downstream exact-SHA output parity belongs to P0-1/P0-2 verification.
- **Budget/stop/seal:** 0 T4h; <=512 MiB RSS; 30 min; one fixture matrix or
  technical stop. test945 sealed.
- **Rule SHA-256:** `7dbe63cbafc141cd0fce6073d71ce01fe567ae16acd65a268d52f906687f1f2c`.

### 3.3 R3A — cached hallucination/failure audit

- **Hypothesis:** H-R1/H-R2. Cached selected-generator cases will localize
  omission, color, blur, and artifact failures that aggregate metrics obscure.
- **Control/change:** no inference or scientific change. Use P0.5 metrics and
  **all actually available** cached predictions on the same unregistered
  val1024/63 rows, paired real H&E, plus the four pre-existing P0.6 worst cases.
  Worst cases are failure localization, never population estimates.
- **Readouts:** invented/omitted/displaced nuclei, glands/stroma/tumor-like
  structures where assessable, color/deconvolved H/E distributions [L5],
  saturation, white/black fractions, blur/texture, and periodic/tile artifacts;
  counts/rates and grouped CIs where denominators support them.
- **Evidence gate:** inventory cached-image completeness before analysis. If all
  63 images are unavailable, emit `CACHE_INCOMPLETE` and limit the report to
  reproducible metrics/atlas; do not invent images or population rates. Human
  fields remain blank and the existing blind key remains sealed.
- **Budget/stop/seal:** 0 T4h; <=768 MiB RSS; 2 h; one cached audit or technical
  stop. test945 sealed.
- **Rule SHA-256:** `e45139930b4e70efe2d775a0c5ebccdf0a7556ae1a80c5075cbed5f7be5e5a68`.

### 3.4 R3B — paired counterfactual failure battery

- **Hypothesis:** H-R1/H-R3. Known input edits will distinguish failure to
  preserve input-supported structures from generation of unsupported structures.
- **Control/change:** selected generator at manifest 512, the same unregistered
  val512 stride-10 63 rows and P0.3 detector settings. Each perturbation is an
  independent paired experiment against unperturbed DAPI on identical pixels;
  arms are never pooled to select a favorable result.
- **Frozen perturbations:** blank = all-zero DAPI on the seven existing negative
  controls; deletion = every fourth frozen DAPI instance sorted by centroid,
  filled by its surrounding-ring median; insertion = copy that deterministic
  instance to the non-overlapping 32-px-grid location maximizing distance from
  existing instances; shuffle = `np.roll` by `(257,131)` on the two spatial axes.
  Perturbation maps and real/prediction hashes are frozen before output review.
  Rows lacking an eligible instance are recorded, not silently replaced.
- **Evidence gate:** paired invention, omission, displacement, saturation, blank,
  and artifact counts/rates with denominators and grouped CIs are complete.
  Automated zero flags cannot close hallucination evidence; oracle/perturbation
  outputs are diagnostics, not deployable references.
- **Budget/stop/seal:** 0 T4h; <=1 GiB RSS; 12 h; one complete fixed battery or
  technical stop. test945 sealed.
- **Rule SHA-256:** `6c9d861ecd1249eb778dc0ae64a3a025610bb316fa6b21ed45d30710a238281e`.

### 3.5 R4 — human blinded review and dry run

- **Hypothesis:** on the owner/pathologist-frozen endpoints, reverse nuclear
  preservation can be non-inferior to real H&E without increased hallucination;
  current evidence is `UNKNOWN`.
- **Control/change:** balanced blinded real/synthetic image source, independent
  initial reads, no paired adjacency, two sessions separated by >=21 full days.
  Before H1, only synthetic/dry-run data are permitted. The existing 16-case A/B
  pack remains unscored and its key sealed.
- **Design after human approval:** pilot 24 cases/direction for variance/rubric
  only; full 80–120 cases/direction MRMC, >=3 readers (target 5), reader/case
  uncertainty, agreement, subgroup effects, dissent, abstention, and deviations.
  Pilot results are not release evidence.
- **Human gate:** H1 signatures, OSF registration, ethics/DUA/no-PHI and
  redistribution decisions, compensation, reader COI/training, frozen endpoints,
  non-inferiority margins, analysis/multiplicity, and release rule precede any
  non-dry run. Proposed margins in the recruitment pack are not agent-approved.
  Humans unblind only after score lock/hash.
- **Budget/stop/seal:** 0 T4h; elapsed time follows the recruitment pack. Stop on
  missing H1 prerequisites, leak/PHI/COI/key/washout incident, insufficient
  readers, or unlocked scores. test945 sealed.
- **Rule SHA-256:** `41db7af8e5c41edcea62f9507f27095c647461592ae51b09a99993df92cf3c28`.

### 3.6 R5 — OOD and abstention diagnostic

- **Hypothesis:** H-R3. Deterministic invalid-input QC can prevent unsupported
  pixels; valid-but-OOD inputs require separately reported false-accept and
  abstention behavior.
- **Control/change:** frozen in-domain calibration cases and deterministic valid
  input checks; only QC class changes. Cases: blank, corrupt, wrong-channel,
  low-signal, schematic, and maxpmx. maxpmx is OOD-only and never a reverse
  accuracy benchmark or external validation claim.
- **Evidence gate:** structurally invalid inputs return typed abstention with no
  generated pixels; valid OOD cases have a complete QC/output/failure report.
  Calibration cases and thresholds are frozen before OOD unblinding and are never
  learned from maxpmx. Until numeric QC thresholds are owner-approved, R5 is a
  diagnostic and product abstention remains incomplete.
- **Budget/stop/seal:** 0 T4h; <=1 GiB RSS; 4 h; one fixed matrix or technical
  stop. External generalization forbidden; test945 sealed.
- **Rule SHA-256:** `a85a6041aeac2138854aa56fb854bf0e46d9993fddd9611a18e7165b9b898f5d`.

## 4. NEW D-A-R memory-bounded implementation pre-registration

### 4.1 Frozen science — no alteration of the stopped contract

- **Hypothesis (unchanged H-A):** at fixed M2-CAL e5 generated images and
  `prob_thresh=0.5`, a material subset of default-decoded false negatives already
  has a geometrically valid pre-NMS StarDist candidate.
- **Fixed inputs:** checkpoint SHA
  `0d0d5e81bb712bf3d9d07e9325a0680789916f6b5b75520e461bf3f63af4a82b`;
  registered val1024 H5 SHA `2f339c4c…443a`; eval63 prior SHA
  `0f44524c74dbf88d5c0db65aab0d5285b05d1d21e9003f2cb0e6d33758d7b6eb`;
  rows `0,10,...,620`; generated probability 0.5, NMS 0.3, frozen GT defaults,
  Hungarian IoU >=0.5.
- **Control (unchanged):** default StarDist NMS on identical raw candidates.
  **Only scientific contrast (unchanged):** GT-assisted pre-NMS oracle selection.
- **Diagnostic support rule (unchanged):** with aggregate control parity, support
  requires both oracle micro F1 >=0.32558310827399956 and default-FN pre-NMS
  candidate recovery fraction >=0.5. Otherwise `SCREEN_FAIL`; technical,
  resource, or parity failure is `INCONCLUSIVE`. Oracle output is an upper bound,
  never a gate result or deployable decoder.
- **New implementation rule SHA-256:**
  `759b9daaa024c3d6a576e07dd382f63ce288fbd9f44bfb6e3bb268b9b8bc4d51`.
  The original science rule hash above remains authoritative for the hypothesis.

### 4.2 Sole changed variable: technical memory implementation

1. **Sequential process isolation.** A generator-only process writes one row's
   uint8 prediction and exits. A detector-only process loads StarDist, computes
   frozen GT labels, raw candidates, and canonical direct-decode parity, writes
   atomic arrays, and exits. A decode process loads no generator/TensorFlow model
   and streams default/oracle metrics. Generator and detector are never
   co-resident; rows and JSONL records are never accumulated in memory.
2. **Hard resource supervision.** A lightweight parent starts separate process
   groups with one CPU thread, no CUDA, and no network. It polls job-tree RSS at
   1 s, kills the active group above 1024 MiB, enforces a 20 min row timeout and
   12 h total wall cap, and records `/usr/bin/time -v` per process. A run is valid
   only if measured job-tree peak RSS is <=1024 MiB. A synthetic supervisor test
   precedes execution; no registered image or scientific readout is used for that
   test. Host preflight must be SAFE with MemAvailable >=800 MB and SwapFree
   >=300 MB. If the supervisor cannot bound the complete process tree, do not
   launch.
3. **Cache identity and parity.** Reuse only validated row-0 NPZ SHA
   `29309a2ec6c21dc8c9327474c0714b918f4fb13887b29d1fdc38350012fcdcff`.
   Verify its original metadata and content hashes without rewriting it. The old
   `.tmp` traces remain audit-only and are not aggregated. New caches retain the
   original science metadata and add a distinct implementation SHA field; cache
   creation is atomic and one row at a time. Any foreign, partial, mismatched, or
   unverifiable cache is a technical stop.
4. **Control parity on every row and aggregate.** Regenerated predictions must
   match pinned per-image SHAs, GT counts must match, and raw/default NMS must
   exactly match canonical `predict_instances` labels, retained points,
   probabilities, and polygon coordinates. Aggregate default micro F1/precision/
   recall, count error, density r, split, and merge must reproduce the frozen
   e5/p0.5 control within `1e-12` relative and absolute tolerance. Report p99,
   blank, location F1, per-source results, and 2,000 grouped bootstraps
   (seed 20261102) as in the original protocol.
5. **Outputs:** new dated implementation/result files only; never overwrite the
   stopped result or original cache. Include process/resource logs, code and
   input SHAs, per-image and GT-object JSONL, cache SHAs, decision JSON, and a
   SHA256SUMS file. Result JSONs are immutable.

### 4.3 Budget, stop rules, sealed policy, and branches

- **Budget:** 0 T4h; local CPU only; target <=768 MiB RSS, hard <=1 GiB job-tree
  RSS; <=20 min/row and <=12 h total. The row-0 observation makes this a long CPU
  job, so S3-033 must schedule it explicitly with live-state command/log/resource
  documentation and no resume; wall time is not permission for an extension.
- **Before launch:** explicit S3-033 authorization of this technical rerun,
  verified hashes, SAFE host gate, bounded supervisor test, no other heavy job,
  and documented output/log paths. No automatic resume from the stopped run.
- **Stop:** one complete fixed 63-row result, or any hash/protocol mismatch,
  missing local resource/network requirement, cache/control/parity failure,
  malformed arrays, incomplete rows, existing final output, unexpected exception,
  row/wall timeout, RSS stop, or host-resource risk. No altered-parameter retry.
- **Branches:** `SUPPORT_DECODER_RECOVERABLE_LOSS` permits only a separately
  pre-registered deterministic non-oracle 0-GPU decoder screen; `SCREEN_FAIL`
  closes the decoder route; `INCONCLUSIVE` leaves H-A unresolved and closes this
  implementation branch. None opens S3-022 or any GPU arm.
- **Seal:** `test945=not_read`; no training, Kaggle, threshold/NMS grid,
  checkpoint/seed shopping, promotion, or claim change.

## 5. Prioritized jobs for S3-033

Dependencies are hard. One active job per role and one paid GPU run program-wide
remain in force; this queue is entirely 0 GPU. Product jobs change engineering,
not scientific gates or model selection.

| Order/lane | Proposed job | Role | Dependencies | Required deliverables/evidence |
|---|---|---|---|---|
| 0 | Consolidated decision: Scenario A, both directions, D-A-R yes/no, owner actions | program-manager | S3-028..032 done | Ordered decision record with exact gates/budget; no launch implied |
| P1 / ML-1 | **P0-1 same-SHA distribution resolver** with reverse HF/package identity, direction preprocessing, fail-closed overrides, hide broken napari reverse; use R2 fixtures | ml-engineer | S3-033; R2 protocol available | Focused tests, built-but-unpublished packages, updated same-SHA matrix+SHA; no HF/PyPI publish |
| P2 / ML-2 | **P0-2 exact selected-artifact ONNX** forward/reverse exports and direction-aware runtime | ml-engineer | ML-1; host clearance for export/parity | Source-checkpoint/ONNX SHA binding, FP32 numerical parity, latency/RSS artifact; exclude panCK bench artifacts |
| P3 / ML-3 | **P0-5 staging and promotion integrity** | ml-engineer | ML-2; no production approval requested | Non-200 degraded readiness, both-direction real-artifact staging smoke, immutable image digest, hosted health/rollback tests; manual production gate untouched |
| P4 / ML-4 | **P0-4a persistent output provenance** | ml-engineer | ML-1 | Visible synthetic/H&E-like labels plus embedded model ID/SHA/direction/preprocessing in API/download/package/napari bytes; tests+SHA |
| P5 / ML-5 + Eval-4 | **P0-4b typed QC/OOD/abstention** | ml-engineer + eval-auditor | R5 calibration/frozen thresholds; ML-4 | No-pixel typed abstention and human-review route, frozen patch/OOD UAT, false-accept/abstention report; no MC-dropout claim |
| P6 / ML-6 + Host-2 | **P0-3 keep WSI closed and make CLI/worker fail closed** | ml-engineer + host-safety-qa | ML-1; separate worker decision for real UAT | Loader errors replace zero-fill, manifest verification, bounded queue/deadline/RSS/disk design, tiny ragged/seam tests; real SVS/OME-TIFF UAT only on approved separate worker |
| F1 / Eval-1 | **D-A-R implementation, verification, and conditional single execution** | eval-auditor; host-safety-qa reviews envelope | Explicit S3-033 D-A-R authorization; §4 hashes; SAFE host | New implementation+test evidence, resource log, fixed result+SHA or technical-stop report; original stopped artifacts unchanged |
| R1 / Data-1 | **R2 preprocessing fixture manifest** and exact input/channel identity support | data-engineer | S3-033 | Frozen fixture/manifest+SHA, ch2/luma parity results; no model quality claim |
| R2 / Eval-2 | **R1 selected-generator identity and direct val630 perceptual provenance** | eval-auditor | S3-033; host clearance for model/metric loads | State-dict verdict, direct `n=630` FID/LPIPS or technical stop, predictions/features/result+SHA |
| R3 / Eval-3 | **R3A cached failure audit, then R3B counterfactual battery** | eval-auditor | R1/R2; cached inventory; separate host clearance for R3B | Cached completeness verdict, stratified failure report, paired counterfactual results+SHA; blind key sealed |
| H1 / Review-1 | **R4 synthetic dry run and owner H1 logistics** | review-coordinator | S3-028; owner names/actions | Dry-run/blinding report+SHA; I1–I12 checklist state; no contact, signature, enrollment, real pack, or unblinding by agent |
| O1 / Data-2 | **R5 calibration and OOD manifest** | data-engineer | Owner approves calibration split and source permissions | Frozen calibration/OOD cases, QC class labels, input SHAs, no maxpmx-derived thresholds |
| Later / ML-7 | P1 router/model cache/resource guards, UI response provenance, multi-surface UAT; then P2 drift cleanup | ml-engineer | All P0 items closed or explicitly owner-prioritized | Focused tests and multi-surface UAT+SHA; no scientific promotion |

## 6. Budget scenarios and arm admission

### 6.1 Mapping

| Scenario | What this plan assigns there | Decision boundary |
|---|---|---|
| **A — 0-GPU-first (active recommendation)** | All §5 jobs; D-A-R; R1–R5; product P0/P1; H1 logistics/dry run; CPU/ONNX/resource validation; 0.00 additional T4h. Current use remains 4.36/9 T4h and 4.64 T4h remains unspent. | CPU wall/RSS/disk limits remain binding. Any model-load run needs host clearance and its fixed rule hash. No model or direction selected by this scenario. |
| **B-C — frozen confirmation/evaluation, 0.25–0.75 T4h** | Only a future already-frozen artifact/protocol confirmation that cannot feasibly be completed on cleared CPU resources. None is currently requested. | Owner must approve the exact envelope and operational launch; no training, new exploration, or test945. Confirmation cannot select a better epoch afterward. |
| **B-F / B-R / B-S** | No assignment. Forward fails the existing arm-admission rule; reverse fails R-ARM below. B-S is a resource shape, not evidence that two small screens are meaningful. | Reconsider only after complete directional predictions and scientific/human gates. Current <=1.50 T4h discretionary ceiling and >=3.14 T4h reserve remain unchanged. |
| **C — illustrative 24 T4h total cap** | Potential future serious bidirectional train-and-confirm program: forward 4.50, reverse 4.50, confirmation 2.50, scientific evaluation 2.00, production validation 1.00, contingency 2.50, unallocated 2.64 T4h. | Inactive unless owner explicitly raises 9→24 T4h. Even then every arm needs its own prediction, pre-registration, approval, SAFE preflight, and one-run-at-a-time execution. |

### 6.2 Forward arm admission — still failed

The existing rule SHA
`5847b7b8820912a5cf7cb099223c90872c2d9d81629622b56387cb171e22ae68`
requires two independent tests supporting one mechanism, a fixed 0-GPU screen
that directionally predicts **every** gate-v2 item, one changed variable, the
same registered val1024/StarDist/63 protocol, S3-021 done, H8 approval, SAFE
preflight, <=1.5 T4h, and >=3.14 T4h reserve. D-A-R, even if supportive, is
GT-assisted and cannot satisfy the non-oracle full-gate prediction requirement.

### 6.3 Reverse arm admission — new, not currently met

Rule SHA-256
`6910bda36512d1a427f71f36f3506ae83be4db6eaf407000588cfa6336c3c27a`
(canonical line in Appendix A) requires:

1. an independent numeric reverse model-quality gate frozen by the authorized
   owner before new result review;
2. two independent tests supporting the same mechanism;
3. a fixed 0-GPU screen predicting the direction of **every** model-quality gate
   item, including applicable pixel/perceptual, color, nuclear/count/location,
   saturation/blank, and hallucination/counterfactual outcomes;
4. identical split, registration, resolution, crop list, detector, and metric
   implementations, with one changed variable; and
5. owner GPU approval, SAFE preflight, selected budget envelope, and reserve.

Human, product, resource, and sealed-test gates remain mandatory independently;
they cannot be waived by a favorable training prediction. R1 control's higher
location F1 plus severe saturation is a concrete example of an incomplete and
conflicting prediction, not an arm justification.

## 7. Exact owner decisions requested

| ID | Owner decision | Recommendation/default | What remains blocked regardless |
|---|---|---|---|
| O1 | Retain 9 T4h cap and activate Scenario A for **both** directions? | **Yes, now.** No artificial narrowing; preserve all 4.64 T4h headroom. | GPU/Kaggle, model promotion, test945, production. |
| O2 | Authorize the §4 technical D-A-R implementation and one resource-bounded execution? | **Yes if the 12 h CPU window and host envelope are acceptable; otherwise close H-A as unresolved.** No scientific parameter changes. | S3-022/GPU, non-oracle screen unless SUPPORT, altered retries. |
| O3 | Approve a reverse-gate freeze session and the calibration/result-unblinding sequence? | **Yes.** Freeze numeric model-quality and QC acceptance thresholds with the pathologist lead before new result review/unblinding. | Reverse GPU arm, release-quality wording, threshold changes after results. |
| O4 | Name human protocol owner and recruitment lead; authorize lead-only outreach channels/spend and compensation negotiation envelope? | **Yes, using the S3-028 institutional + API route.** Humans perform all contact, screening, selection, and contracts. | Reader enrollment, real pack, agent signatures/contact. |
| O5 | With pathologist lead, resolve I1–I12: OSF, ethics/DUA/no-PHI, compensation, rubric, COI, margins, and the forward protocol-gate mismatch? | Align model thresholds with gate v2 or explicitly label protocol values reader-only; do not leave a contradiction. | H1 `APPROVED`, non-dry review, enrollment, unblinding. |
| O6 | Approve local CPU model-load/evaluation windows within each fixed RSS/wall cap? | Approve per job after SAFE host review; D-A-R needs the explicit 12 h window. | Concurrent heavy jobs, host OOM, extensions beyond caps. |
| O7 | Provision and cost a separately resourced WSI worker for real SVS/OME-TIFF UAT? | Defer until P0 worker contract exists; do not use the 3.7 GB host. | Real WSI UAT, WSI availability/release criterion. |
| O8 | Select any Scenario B arm or raise the cap to 24 T4h now? | **No current GPU selection.** Revisit B only after admission; consider C only if both directions later become eligible and train-plus-confirm is desired. | Cap/spend is never scientific justification by itself. |
| O9 | Publish new packages/HF artifacts, approve production, open test945, or promote a model? | **Not requested now.** Package/HF publication and production require their existing human gates; test945 requires H4 and promotion H5. | All public release/promotion actions and claims. |

## 8. Handoff

- **What changed:** both directions now have one integrated evidence map; reverse
  has literature-grounded failure hypotheses and fixed 0-GPU protocols; forward
  has a new implementation-only D-A-R pre-registration with separate processes,
  exact cache/control parity, <=1 GiB RSS, and explicit runtime stops.
- **What it means:** current blockers are evidence integrity, failure/OOD/human
  validation, and product correctness—not a lack of more GPU architectures. The
  selected reverse artifact remains an experimental H&E-like visualization;
  forward legacy remains the non-promoted control/default.
- **Next decision point:** S3-033 chooses O1/O2 and starts the P0 product queue.
  D-A-R determines only whether a non-oracle decoder screen deserves separate
  pre-registration. R1/R2 establish reverse provenance before R3/R5. No GPU arm
  is justified at this decision point.

## Appendix A — canonical hashed rule lines

Each hash is SHA-256 of the exact UTF-8 line in its code block, with no trailing
newline. These lines are execution identifiers, not replacements for the full
controls above.

### D-A-R — `759b9daaa024c3d6a576e07dd382f63ce288fbd9f44bfb6e3bb268b9b8bc4d51`

```text
S3-032-D-A-R-v1|science_rule_sha256=88805b0e692092b25dc1d0ce2406b35a1b111450a61ad5c66d6f2abaf85ba2b6|checkpoint_sha256=0d0d5e81bb712bf3d9d07e9325a0680789916f6b5b75520e461bf3f63af4a82b|h5_sha256=2f339c4cf2d17d3bd349492acd6bbd719a353a293191f15e93cd341cf762443a|prior_sha256=0f44524c74dbf88d5c0db65aab0d5285b05d1d21e9003f2cb0e6d33758d7b6eb|rows=0,10,...,620|n=63|generated_prob=0.5|nms=0.3|matching=Hungarian-IoU>=0.5|change=sequential_process_isolation_streaming_and_supervision_only|reuse=validated_row_000000_npz_sha256_29309a2ec6c21dc8c9327474c0714b918f4fb13887b29d1fdc38350012fcdcff_only|control=per_row_prediction_GT_raw_NMS_and_aggregate_metric_parity|support=original_D-A_only|models_never_coresident|RSS_target<=768MiB|RSS_hard_stop=1GiB_job_tree|wall_stop=12h|row_timeout=20min|budget=0_T4h|stop=first_complete_result_or_any_parity_resource_technical_stop|test945=sealed
```

### R1 — `4c4505fbe7c3f2039bb5eb0547fc7f14d1399b3bfb898879ef4d2d32c423033c`

```text
S3-032-R1-v1|selected_generator_sha256=8d275c83bef894f431ade2c149dc43473c6dd9d2548c2eb4b1268a7f7dff802c|container_sha256=652438e1906a61994c1af8db5e8f0932b91184f2722deacdf1c751fd360fd108|change=none_measurement_only|identity_control=exact_generator_state_dict_keys_shapes_dtypes_and_tensor_values|perceptual_protocol=selected_generator_direct_val630_512_H5_b2b7a382890a66c5e85f5a012d50b02850af14e6ea77c21346e697259ba8d201|metrics=FID_LPIPS_with_frozen_implementations_and_streaming_features|gate=identity_reported_and_630_complete_no_null_or UNKNOWN_perceptual_fields|RSS<=1GiB|wall_stop=12h|budget=0_T4h|stop=identity_phase_then_one_fixed_perceptual_result_or_technical_stop|test945=sealed
```

### R2 — `7dbe63cbafc141cd0fce6073d71ce01fe567ae16acd65a268d52f906687f1f2c`

```text
S3-032-R2-v1|selected_generator_sha256=8d275c83bef894f431ade2c149dc43473c6dd9d2548c2eb4b1268a7f7dff802c|control=manifest_grayscale_preserved_and_RGB_blue_channel_2_normalized_to_minus1_plus1|change=input_container_encoding_only_on_identical_underlying_pixels|fixtures=grayscale_replicated_RGB_blue_only_RGB_and_luma_discordant_RGB|gate=bitwise_tensor_and_output_range_parity_for_equivalent_encodings_and_luma_discordance_detected|model_load=false|RSS<=512MiB|wall_stop=30min|budget=0_T4h|stop=one_fixed_fixture_matrix_or_technical_stop|test945=sealed
```

### R3A — `e45139930b4e70efe2d775a0c5ebccdf0a7556ae1a80c5075cbed5f7be5e5a68`

```text
S3-032-R3A-v1|artifact=selected_reverse_P0.5_val63_1024_and_P0.6_cached_outputs_only|change=none_offline_measurement|control=paired_real_HE_on_identical_unregistered_rows_and_registration_state|audit=all_63_stratified_descriptives_plus_4_preexisting_worst_cases_not_population_estimates|readouts=nuclear_omission_invention_displacement_color_saturation_blur_white_black_periodic_artifacts|gate=complete_counts_rates_grouped_CIs_and_unscored_human_fields_left_blank_no_absence_claim|RSS<=768MiB|wall_stop=2h|budget=0_T4h|stop=one_fixed_cached_audit_or_technical_stop|blind_key=sealed|test945=sealed
```

### R3B — `6c9d861ecd1249eb778dc0ae64a3a025610bb316fa6b21ed45d30710a238281e`

```text
S3-032-R3B-v1|selected_generator_sha256=8d275c83bef894f431ade2c149dc43473c6dd9d2548c2eb4b1268a7f7dff802c|protocol=unregistered_val512_same_63_stride10_rows_same_detector_settings_as_P0.3|control=unperturbed_DAPI_output_on_identical_pixels|experiments=independent_paired_blank_deletion_insertion_shuffle_each_one_input_change_no_cross_arm_selection|gate=paired_invention_omission_displacement_saturation_blank_counts_rates_grouped_CIs_complete_no_zero_hallucination_claim|RSS<=1GiB|wall_stop=12h|budget=0_T4h|stop=first_complete_fixed_battery_or_technical_stop|test945=sealed
```

### R4 — `41db7af8e5c41edcea62f9507f27095c647461592ae51b09a99993df92cf3c28`

```text
S3-032-R4-v1|parent_protocol_sha256=d89755038035ee5f91a2e4a0865b2a2012bf1f98c938671e55b4eb7209b8bdec|change=real_vs_synthetic_image_source_within_balanced_blinded_pair|control=independent_first_read_of_real_HE_with_no_paired_adjacency|before_H1=synthetic_dry_run_only|pilot=24_cases_per_direction_variance_only|full=80_to_120_cases_per_direction_MRMC_min3_readers_target5_two_sessions_washout>=21_full_days|gate=human_frozen_endpoints_margins_statistics_and_release_rule_before_unblinding|budget=0_T4h|stop=missing_H1_ethics_DUA_compensation_OSF_reader_leak_key_incident_or_score_unlock|unblind=human_after_score_lock_only|test945=sealed
```

### R5 — `a85a6041aeac2138854aa56fb854bf0e46d9993fddd9611a18e7165b9b898f5d`

```text
S3-032-R5-v1|selected_generator_sha256=8d275c83bef894f431ade2c149dc43473c6dd9d2548c2eb4b1268a7f7dff802c|change=input_QC_class_only|control=frozen_in_domain_calibration_cases_and_deterministic_valid_input_checks|cases=blank_corrupt_wrong_channel_low_signal_schematic_maxpmx|gate=typed_abstention_no_pixels_for_structurally_invalid_inputs_and_complete_false_accept_abstention_failure_report_for_valid_OOD|thresholds=frozen_before_OOD_unblinding_not_learned_from_maxpmx|maxpmx=OOD_diagnostic_only|RSS<=1GiB|wall_stop=4h|budget=0_T4h|stop=one_fixed_matrix_or_technical_stop|external_generalization=forbidden|test945=sealed
```

### Reverse arm admission — `6910bda36512d1a427f71f36f3506ae83be4db6eaf407000588cfa6336c3c27a`

```text
S3-032-REVERSE-ARM-ADMISSION-v1|require=independent_numeric_reverse_gate_frozen_before_new_result_review_AND_two_independent_tests_same_mechanism_AND_fixed_0GPU_screen_directionally_predicts_every_model_quality_gate_item|protocol=same_split_registration_resolution_crop_list_detector_and_metric_implementations|one_changed_variable|require=owner_GPU_approval_SAFE_preflight_budget_and_reserve|otherwise=0GPU_only|human_product_resource_and_sealed_test_gates=unchanged|test945=sealed
```

## Appendix B — verified input register

| Input | SHA-256 / verification |
|---|---|
| `docs/research/s4/reverse/REVERSE_BASELINE_AUDIT.md` | `5de96a67d899c952927d05c1b3d8ac3db08563668db86181890703237933d92b` — matched supplied value |
| `docs/research/s4/product/BIDIRECTIONAL_PRODUCT_AUDIT.md` | `b89e452dea0a5f157efa7f643d279ad5782ef5da73fd4ea8552fe54dd0eda571` — matched supplied value |
| `docs/program/BIDIRECTIONAL_BUDGET_SCENARIOS.md` | `59d8b3e2024ec7279861e8cf2011be336015d49bd02a1ab4b2476cf53c3f98c5` — matched supplied value |
| `docs/review_protocol/H1_PATHOLOGIST_RECRUITMENT_PACK.md` | `33e55395edb0b09a0059e7b77e6591cb3eefb345eb8536ffd1bec24f2067a513` — matched supplied value |
| `docs/research/s2_diag/research/HYPOTHESIS_MATRIX.md` | `4d10da3acd031fbc6f2f1d2db745574a3f933e0ba0dc4b5741e5774af0afa220` — recomputed 2026-12-05 |
| `docs/research/S3_DA_ADJUDICATION.md` | `116212413c2f4b8c427d31ebd543f576e118b2a6cfb24e670bfc39f7b50ddf54` — recomputed 2026-12-05 |
| `scripts/research/s2_oracle_decode.py` | `d39b71fd5bc70c9c4170c9d34bef4b234f81ec5a52abaf76aa8fe46d9d46bed3` — original implementation identity |
| `docs/research/s2_diag/eval/da/cache/row_000000.npz` | `29309a2ec6c21dc8c9327474c0714b918f4fb13887b29d1fdc38350012fcdcff` — only eligible old cache |

Verification of this deliverable:

```bash
sha256sum docs/research/s4/research/BIDIRECTIONAL_RESEARCH_PLAN.md
```

The final artifact SHA-256 belongs in the handoff, not embedded self-referentially
in this file.
