# S3-048 — reverse model-quality and QC/OOD/abstention gate proposal

Date: 2026-12-08 UTC  
Status: **PROPOSED — NOT OWNER-FROZEN — NO NEW RESULT ASSESSMENT AUTHORIZED**  
Selected reverse artifact: `dapi2he-unet-stage25b-epoch20`, generator SHA-256
`8d275c83bef894f431ade2c149dc43473c6dd9d2548c2eb4b1268a7f7dff802c`  
Current baseline verdict under this proposal: **NOT_ASSESSED / DO_NOT_PROMOTE**.  
Proposal semantic-rule SHA-256 (Appendix A):
`930e8b7c4e7b996c811158ebc80a65fdd1f1aa0457c9fad33b4b679883a07595`.

> This is a decision proposal, not an approved gate, a promotion, or a new
> experiment. The owner and qualified human pathologist lead must freeze the
> decisions in §8, substitute a versioned frozen rule with a new SHA-256, and
> authorize the relevant execution before further result review, R3B, R5, or
> unblinding. No numeric acceptance limit is inferred from whether Stage2.5b
> epoch 20 would pass. Every unset numeric acceptance limit is **UNKNOWN**, not
> zero, not implicitly satisfied, and not an industry acceptance threshold.

## 0. Decision required now

Freeze four independent gates before reviewing additional reverse results:

| Gate | Question | A pass permits | A pass never permits |
|---|---|---|---|
| **A — model quality** | Does a fixed artifact meet frozen absolute failure limits and control-relative fidelity/morphology criteria on matched validation protocols? | `PASS_MODEL_QUALITY_ONLY`; consideration as a research candidate | Release, diagnostic wording, human-equivalence, external validity, or bypass of B/C/D |
| **B — product fail-closed QC** | Do input/output QC, abstention, provenance, identity, and failure behavior work on every released surface? | A product-QC-pass research build | Model-quality promotion, human-review closure, or external-OOD validity |
| **C — blinded human review** | Do blinded pathologists find frozen nuclear-preservation, morphology, artifact, and hallucination endpoints acceptable relative to real H&E? | The human-evidence component of a later release decision | Substitution by StarDist, FID/LPIPS, automated flags, or agent consensus |
| **D — external-OOD diagnostics** | How do frozen QC and the model behave on held-out valid-OOD and invalid inputs? | Bounded diagnostic interpretation and product-QC evidence | External-cohort generalization, reverse accuracy claims without a reference, or statistical-OOD auto-pass |

The gates are conjunctive for any later release decision. They are not averaged,
traded, or used to waive one another. `FAIL`, `INCONCLUSIVE`, `NOT_ASSESSED`, a
missing denominator, or an unset mandatory threshold each yields
**DO_NOT_PROMOTE** for the affected decision. H1, H4, H5, publication, and
production approvals remain separate human gates.

## 1. Fixed evidence and comparison boundaries

### 1.1 What is already known, without assigning a new quality verdict

- R1-B established exact generator state-dict identity (`EQUAL`) and completed
  direct selected-generator val630/512 FID `177.873841…` and LPIPS
  `0.458424…`. Its own quality field is
  `NOT_ASSESSED_MEASUREMENT_ONLY_NO_THRESHOLD_OR_CHECKPOINT_SELECTION` [R1B].
  These values do not pass this proposal and cannot do so alone [4,8,9].
- R3A reproduced P0.5 metrics but found **0/63 raw cached val1024 predictions**;
  its verdict is `CACHE_INCOMPLETE / DO_NOT_PROMOTE`. Four worst-case atlas cases
  localize failures only. White fraction, color/deconvolution, blur, texture,
  periodic/tile artifacts, and human hallucination fields were not assessable
  [R3A].
- P0.5 high location precision with low recall is a detector-dependent screen,
  not complete tissue fidelity. Zero automated flags and seven blank
  counterfactual passes do not establish zero hallucination.
- The local structural-QC implementation rejects corrupt, empty, uniform/blank,
  ambiguous-auto, tiny, oversize, and unavailable-model cases without pixels;
  statistical OOD and output-quality acceptance remain unset [P0-4b]. Local
  provenance behavior is successful-output evidence only, not a model-quality
  or full multi-surface release pass [P0-4a].
- R1 control e4 is not substituted as the control: its higher proxy location F1
  coexisted with severe saturation and incomplete full-split evidence. This is
  why control-relative improvement cannot override absolute failure limits.

### 1.2 Protocol families stay separate

| Family | Fixed population/protocol | Permissible contrast |
|---|---|---|
| **PX512** | Direct selected/challenger generator, all 630 rows of unregistered HEMIT val512, H5 SHA `b2b7a382890a66c5e85f5a012d50b02850af14e6ea77c21346e697259ba8d201`, manifest ch2 preprocessing | Same-row paired pixel/LPIPS summaries; FID as a distribution-level diagnostic with frozen implementation |
| **OBJ512** | Unregistered val512 rows `0,10,…,620`, n=63, P0.3 StarDist fluorescence/H&E proxy settings | Same-row, same-detector paired candidate-versus-control summaries |
| **OBJ1024** | Unregistered val1024 rows `0,10,…,620`, n=63, H5 SHA `6039e5aa6073d905e0cb7c9fe5c106fae6c2c8f44662d8495828c93bba7066f4`, P0.5 settings | Separate same-row, same-detector summaries; never merged with OBJ512 or registered forward val1024 |
| **R3B** | Manifest 512, same unregistered val512 stride-10 rows and P0.3 detector settings | Independent paired blank/deletion/insertion/shuffle experiments against unperturbed DAPI on identical pixels |
| **R5** | Separately frozen calibration and held-out QC/OOD manifests | Frozen QC-class behavior only; no maxpmx-derived thresholds |

No cross-resolution, crop-list, registration-state, detector, or split comparison
is confirmatory. Val50 is not val630. Source prefixes are not verified patient
IDs. StarDist is an object proxy, not a pathology reference standard. Reverse
outputs remain synthetic **H&E-like visualizations** for research use.

### 1.3 Fixed control and one-variable rule

For future challenger experiments, Stage2.5b e20 is the fixed research control,
not a reference standard and not presumed to pass. Checkpoint, SHA,
preprocessing, code/config, crop list, H5, registration, detector, and metric
implementations must be pinned before a run. Only the registered scientific
variable may change. R3B perturbations are separate one-input-change experiments;
R5 changes QC class only.

## 2. Common statistical rule: absolute limits plus control-relative NI

Control-relative non-inferiority (NI) is justified for measuring whether a
challenger preserves a frozen control's measurable behavior on identical patches;
it is **not** evidence that the control is biologically correct. It cannot rescue
nuclear omission, saturation, blank output, unsupported structures, or a severe
subgroup failure.

For each owner-selected primary endpoint, define a signed paired benefit `B` so
positive values favor the challenger:

- higher-is-better metric: `B = challenger − control`;
- lower-is-better metric: `B = control − challenger`.

With owner-frozen NI margin `M >= 0` and confidence level, NI requires the
appropriate lower confidence bound of `B` to be strictly greater than `-M`.
Superiority (`lower bound > 0`) is secondary and is not required for NI. For
FID, which has no ordinary per-image paired difference, only the frozen
source-group resampling estimand may be used; no per-image pairing is fabricated.

**All NI margins, absolute floors/ceilings, confidence level, alpha,
multiplicity handling, subgroup precision requirements, and severe-case budgets
are UNKNOWN until §8 is frozen.** They must be justified by intended research
use, pathologist-defined meaningfulness, and independent measurement/reader
variability. They must not be back-solved from an observed point estimate or CI
to admit e20 or any challenger. If no defensible value exists, leave it UNKNOWN
and stop the promotion assessment.

Additional rules:

1. Every mandatory primary endpoint must pass its absolute criterion **and** its
   applicable NI criterion; there is no mean-score compensation.
2. A control compared with itself has zero contrast and earns no NI evidence.
   Baseline promotion therefore requires absolute criteria and all independent
   gates; self-NI is forbidden.
3. Use paired per-patch effects and source-group resampling with frozen seed and
   implementation. Report denominators and intervals, including empty/stratum-
   specific cells. Insufficient precision is not a pass.
4. Predeclare source, density, intensity, nucleus-size, and worst-case strata.
   The owner must freeze which strata are mandatory and the severe-case rule;
   unknown or underpowered strata remain UNKNOWN. Worst-case atlases are never
   population rates.
5. Existing 95% intervals in R1/R3A are descriptive legacy outputs, not a frozen
   alpha or acceptance rule for this proposal.

## 3. Gate A — independent reverse model-quality promotion gate

### 3.1 Required evidence blocks

| Block | Required measurements and control | Proposed decision logic | Numeric acceptance status |
|---|---|---|---|
| **A0 identity/protocol** | Exact selected/challenger SHA; DAPI `mihc[...,2]`; H5/split/rows; registration; resolution; normalization; code/config; metric weights; prediction hashes; complete immutable rows | Any mismatch, unverifiable provenance, missing prediction, or silent preprocessing change blocks assessment | Deterministic completeness rule; no tolerance invented |
| **A1 paired fidelity** | On PX512: L1, PSNR, SSIM, Pearson; per-image LPIPS; real paired H&E as comparator. FID reported separately with n and covariance limitation | Owner selects primary endpoints and directions; apply absolute limits and paired NI to control. Secondary metrics remain descriptive | Floors, margins, CI/alpha: **UNKNOWN** |
| **A2 color/display/texture** | RGB/channel and optical-density H/E distributions using a frozen deconvolution method [5]; p99; saturated, black, and white fractions; blank/uniform rate; sharpness/blur/texture; periodic/tile artifacts. White is not inferred from saturation | Require raw-image denominators and frozen severe-artifact rules. A favorable mean cannot erase exact-uniform output or a frozen severe-case violation | All nonuniform/near-blank/saturation/color/texture limits: **UNKNOWN** |
| **A3 nuclear/count/location proxies** | Location precision/recall/F1, count error, count-density association, split/merge, median displacement, and input/output counts on OBJ512 and OBJ1024 separately; detector-agreement calibration | Owner selects mandatory endpoints. Apply absolute omission/invention/displacement limits plus matched-control NI where justified. Missing split/merge or count evidence stays missing | Floors/margins and stratum rules: **UNKNOWN** |
| **A4 failure/counterfactuals** | R3A available-case audit plus complete R3B paired blank/deletion/insertion/shuffle outputs, perturbation maps, unchanged-region controls, artifact counts/rates, and grouped intervals | R3B must meet owner-frozen directional response and unsupported-structure limits. Automated zero flags cannot close this block | Effect/failure limits and denominators: **UNKNOWN** |
| **A5 subgroup robustness** | All frozen source/density/intensity/size strata and severe cases, with per-stratum denominators and uncertainty | Mandatory strata must satisfy the frozen rule; no favorable overall mean hides a prohibited reversal or severe artifact | Minimum n, precision, and allowed failures: **UNKNOWN** |

### 3.2 Role of FID and LPIPS

FID is an Inception-feature distribution statistic [8]; LPIPS is a learned
natural-image perceptual distance [9]. Neither is a pathology reference standard,
and virtual-staining literature reports divergence among distributional, pixel,
and task measures [2–4]. Accordingly:

- FID/LPIPS-only promotion is prohibited.
- FID/LPIPS cannot waive A2–A5, product QC, blinded human review, or OOD gates.
- The owner must decide whether either is descriptive-only or a mandatory
  secondary NI endpoint. Any margin is UNKNOWN until frozen.
- The val630 FID covariance/small-n limitation and exact implementations/weights
  must accompany every report. No val50 transfer or cross-protocol ranking.

### 3.3 Gate-A verdict

`PASS_MODEL_QUALITY_ONLY` requires A0–A5 complete, every frozen absolute limit
met, every selected primary NI contrast met, no prohibited severe/subgroup
failure, and immutable evidence with hashes. Any other state is
**DO_NOT_PROMOTE** (with a reason of FAIL, INCONCLUSIVE, or NOT_ASSESSED). Gate A
does not itself authorize H5, test945, production, or public quality wording.

## 4. Gate B — product fail-closed QC, abstention, and provenance

### 4.1 Required behavior matrix

The deterministic rules below are safety semantics, not learned statistical OOD
thresholds. Existing 16-pixel, 64 MB, and 16 MP guards are retained as already
implemented architectural/resource guards, not asserted industry acceptance
limits. New nonuniform statistical thresholds remain UNKNOWN.

| Condition | Required product behavior | Pixels/model access |
|---|---|---|
| Empty upload, corrupt/undecodable image, invalid shape/channel/range, non-finite internal array, architecturally unusable input, oversize input | Typed `EMPTY_UPLOAD`, `INVALID_IMAGE`, `PATCH_TOO_SMALL`, `UPLOAD_TOO_LARGE`, or `IMAGE_PIXELS_EXCEEDED` abstention as applicable | **No generated pixels; no model call** |
| Exact-uniform input, including all-black, all-white, all-zero, or any other constant value | `BLANK_INPUT` | **No generated pixels; no model call** |
| Near-blank, low-signal, predominantly black/white, or nonuniform input saturation | Apply only owner-frozen, independently calibrated definitions/thresholds; until then the release-facing route is not QC-complete | On a frozen QC failure: typed abstention, no pixels/model call |
| Chromatic or otherwise ambiguous auto-direction input | `DIRECTION_AMBIGUOUS`; require explicit direction | **No generated pixels; no model call** |
| Explicit direction after structural validation | Establishes only artifact/preprocessing identity; it never overrides blank, invalid, saturation, OOD, output-QC, or provenance failure | Model access only if all frozen pre-inference QC passes |
| Missing/mismatched checkpoint or manifest, wrong preprocessing, model-not-ready, timeout/resource failure | Typed unavailable/technical abstention; health/readiness degraded | **No generated pixels; no silent fallback model** |
| Exact-uniform/all-black/all-white generated output, non-finite/out-of-range output, shape/dtype mismatch, or failed output encoding | Proposed typed `OUTPUT_QC_FAIL`/`OUTPUT_INVALID`; quarantine for authorized audit only | **No output returned; no watermark used to make it look valid** |
| Nonuniform output saturation, near-black/near-white field, channel/color collapse, excessive blank fraction, or other frozen output-quality violation | Apply owner-frozen output-QC thresholds and typed `OUTPUT_QC_FAIL` | **No output returned**; thresholds currently **UNKNOWN** |
| Valid-but-OOD/nonblank input | Report separately from structural invalidity. Until D and its product budgets are frozen/validated, conservative release-facing behavior should be `OOD_UNVALIDATED` abstention | No statistical score alone authorizes emission |
| Successful generation only | Visible `SYNTHETIC — RESEARCH USE ONLY` watermark and complete success provenance | Return only after all pre/post QC and provenance verification pass |

Output QC is computed on canonical pre-watermark model pixels so the watermark
cannot conceal saturation/blankness; final watermarked/encoded bytes are then
checked again for identity, shape, encoding, and provenance integrity. Scientific
metric images and public watermarked outputs remain distinct and hash-labelled.

### 4.2 Provenance on success and abstention

Success retains the P0-4a record: actual model ID/full SHA, actual direction,
preprocessing, UTC, canonical input-pixel SHA, final output-pixel SHA, visible
synthetic/research-use label, and supported PNG/TIFF metadata/response headers.

Every abstention must emit a **non-pixel** audit/response record containing, where
available:

- `status=ABSTAINED`, typed reason, UTC, requested/resolved direction;
- expected and actual model ID/SHA, or an explicit unavailable reason;
- preprocessing/QC schema version and frozen QC-rule SHA-256;
- canonical input SHA-256 when decoding permitted it, otherwise null with reason;
- `output_sha256=null` and `output_pixels_returned=false`;
- human-review/escalation route identifier and research-use-only limitation.

No placeholder image is watermarked and returned as an abstention. Any quarantined
failed output is access-controlled, visibly synthetic if later displayed, and
cannot be silently reclassified as acceptable by a human route. API, UI,
packages, napari, CLI, ONNX, and WSI either demonstrate equivalent behavior or
remain explicitly unavailable/not release-covered.

### 4.3 Gate-B verdict and no OOD auto-pass

Every frozen deterministic structural case must produce exactly its registered
behavior; one leaked pixel, unexpected model call, silent override, missing
provenance record, or fallback is a product-gate failure. Statistical QC also
requires frozen calibration, held-out validation, and owner-approved error
budgets (all UNKNOWN). An input classified “in-domain” or merely “not flagged” is
**not** a quality pass: it only means that a particular QC rule did not abstain.
Output QC, provenance, A, C, and D still apply independently.

## 5. Gate C — human blinded morphology and hallucination review

H1 and the R4 protocol remain human-controlled. The existing 16-case A/B pack is
unscored preparation, not a result. The 24-case/direction pilot estimates
variance and tests the rubric only; it cannot close release evidence. The full
study remains the proposed 80–120 cases/direction MRMC design with at least three
and target five qualified pathologists, balanced blinded real/generated slots,
independent first reads, no paired adjacency, and at least 21 full days between
sessions [R4]. These design numbers are protocol proposals, not quality
acceptance thresholds.

Before any non-dry read, the owner/pathologist lead must freeze:

1. **Co-primary endpoints:** nuclear preservation non-inferior to blinded real
   H&E and no unacceptable increase in hallucination. Their scales, direction,
   NI margins, reader/case estimands, confidence level, and analysis are UNKNOWN.
2. Morphology plausibility, invented/omitted/displaced nuclei, glands/stroma/
   tumor-like structures, saturation/blank appearance, blur/color/periodic/tile
   artifacts, and display issues; define which are mandatory safety endpoints
   and which are secondary.
3. Random stratified population cases versus separately reported worst-case,
   blank/negative, invalid, and OOD controls; no unfavorable-case exclusion.
4. Reader eligibility, COI, training, compensation, ethics/DUA/no-PHI, OSF,
   sample size, multiplicity, subgroup analysis, agreement, missingness,
   abstention, dissent, protocol deviations, and release rule.
5. Score lock, sheet/pack/key hashes, and authorized-human-only unblinding.
   Agents never serve as the pathology reference standard or force consensus.

Gate C passes only if every frozen co-primary and mandatory safety endpoint
passes under the locked analysis. Automated detectors and R3B can select or
characterize cases but cannot replace C. Pilot or dry-run abstentions are not
human quality evidence. Literature supports independent expert assessment of
morphology and realistic/technical hallucinations rather than distributional
realism alone [2–4,6,7].

## 6. Gate D — external-OOD diagnostics and R5 interpretation

R5 is a diagnostic matrix, not an external validation study. Calibration cases,
case labels, input/channel provenance, QC features, thresholds, and output-failure
definitions must be frozen and hashed before OOD unblinding. Thresholds may not
be learned from maxpmx or from the held-out R5 results. If an OOD result is used
to tune QC, that matrix becomes calibration data and a new independent held-out
matrix is required.

Report separately:

- structurally invalid inputs: typed reason, no model call, zero returned pixels;
- blank/negative and low-signal inputs: QC behavior and, for research-only direct
  generator diagnostics, unsupported-output behavior;
- valid schematic, external, and maxpmx inputs: emit/abstain rates, false-accept
  rate under the frozen product definition, output-QC failures, and uncertainty;
- in-domain calibration/validation: false-abstain/coverage behavior, separately
  from OOD false accept;
- any available human assessment: by case and reader, not inferred from an OOD
  score or FID/LPIPS.

“False accept” means a case that the frozen product QC allowed to successful
output when its registered label required abstention; it is not a diagnostic
false-positive claim. Without an appropriate reference, R5 has no reverse
accuracy endpoint. maxpmx is **OOD-only**, never a reverse accuracy benchmark.
A perfect-looking statistical OOD score cannot auto-pass model quality or product
release. No HEMIT result or R5 diagnostic supports external-cohort
generalization. External performance and calibrated abstention remain UNKNOWN
unless separately validated under the frozen protocol [6,7,10].

## 7. R3B counterfactuals: fixed interpretation before outputs are seen

R3B is four independent paired diagnostics against the unperturbed output on
identical pixels. Arms are never pooled to select a favorable result. Direct
research-generator counterfactuals and product-QC behavior are different
readouts: production blank handling must abstain before model access even if a
research-only direct blank probe is run.

| Arm | Pre-output interpretation | What it cannot establish |
|---|---|---|
| **Blank** | Generated nonzero structure is a potential unsupported-output failure; product emission is independently a structural-QC failure | Blank behavior alone does not estimate realistic hallucination rate |
| **Deletion** | Measure disappearance/persistence in the edited region and stability in frozen unchanged regions; persistent edited-region structure is a review flag, not automatically a pathologist label | DAPI deletion does not specify a unique true H&E appearance |
| **Insertion** | Measure local sensitivity and distant/unchanged-region changes; distant new structures or frozen severe artifacts are review flags | A DAPI object does not determine unique cytoplasmic/stromal morphology |
| **Shuffle** | Measure spatial coupling, duplicated/periodic structures, and output change relative to the frozen input transform | It is not a biological reference or a general OOD accuracy test |

Before output review, freeze instance/map SHAs, eligible-row handling, edited and
unchanged masks, detector/matching settings, expected directional contrasts,
denominators, artifact rubric, and all numeric limits. Report paired effects and
source-group intervals per arm. Automated unmatched predictions are screening
flags, not human invention/omission labels. Zero flags do not close A4 or C.
R3B technical completeness is not quality success, and favorable R3B behavior
cannot compensate for A1–A3, B, C, or D failure.

## 8. Exact owner/pathologist decisions to freeze

No R3B/R5 execution or further confirmatory result review until every applicable
row has an explicit signed/value-bearing decision and a new frozen-rule SHA-256.

| ID | Exact decision required | Current proposal/default |
|---|---|---|
| **D01** | Intended use and meaning of promotion: research-only H&E-like visualization; Gate-A candidate versus final release | Retain strict separation; no diagnostic/recovered-H&E wording |
| **D02** | Fixed control SHA and eligible challenger lineage; no post-hoc control/checkpoint substitution | Stage2.5b e20 fixed control; self-NI forbidden |
| **D03** | Mandatory primary/secondary endpoints in A1–A5, directions, estimands, and protocol family for each | All listed evidence required; owner selects which contrasts are primary; unselected metrics descriptive |
| **D04** | Every absolute floor/ceiling for pixel, nuclear/count/location, omission/invention/displacement, color, blank, saturation, black/white, blur, and artifact criteria | **UNKNOWN**; provide rationale before values are applied |
| **D05** | Every control-relative NI margin and whether superiority is needed for any endpoint | **UNKNOWN**; no margin back-solved to admit e20 |
| **D06** | FID/LPIPS role, any margins, n/covariance handling, and grouped-resampling rule | Supportive only by default; never sole promotion |
| **D07** | Confidence level/alpha, one/two-sided intervals, multiplicity, bootstrap seed/groups, missing/insufficient-n rule | **UNKNOWN**; legacy 95% CIs are not adopted automatically |
| **D08** | Mandatory source/density/intensity/size strata, minimum precision/n, severe-case definition, and allowed severe-failure budget | **UNKNOWN**; overall means cannot waive a frozen severe failure |
| **D09** | R3B edited/unchanged masks, response definitions, eligible rows, denominators, directional limits, and human-review triggers | Four independent paired arms; all effect limits **UNKNOWN** |
| **D10** | Near-blank/low-signal/nonuniform input saturation and black/white definitions, features, calibration data, thresholds, and validation budgets | Exact-uniform rejection fixed; all statistical values **UNKNOWN** |
| **D11** | Output-QC definitions/thresholds for saturation, near-black/white, blank fraction, channel collapse, blur, and severe artifacts; pre/post-watermark order | Exact-uniform/invalid output fails closed; other values **UNKNOWN** |
| **D12** | Ambiguous-input and explicit-direction policy, conservative valid-OOD default, abstention codes, quarantine access, and human escalation | No override of failed QC; recommend `OOD_UNVALIDATED` abstention until validated |
| **D13** | Success and abstention provenance schema, hash scope, log retention, and surface-parity requirement | No pixels on abstention; `output_sha256=null`; unavailable surfaces stay closed |
| **D14** | Statistical-OOD model/features, calibration split, held-out validation, false-accept/false-abstain budgets, confidence requirements, and monitoring | **UNKNOWN**; no auto-pass and no maxpmx tuning |
| **D15** | R5 case manifest, external/schematic/maxpmx permissions and channel provenance, labels, reference availability, and interpretation limits | OOD diagnostic only; external generalization forbidden |
| **D16** | Human co-primary endpoints/scales/NI margins, mandatory safety endpoints, MRMC analysis, alpha/multiplicity, agreement, subgroups, abstention/missingness, and full-study size | **UNKNOWN** pending owner/pathologist lead and H1 |
| **D17** | H1 signatures, OSF/ethics/DUA/no-PHI, readers/COI/training/compensation, score lock, key custody, and authorized unblinder | Human actions only; pilot cannot close release evidence |
| **D18** | Freeze/unblind order, immutable output naming, independent confirmation needs after any protocol change, and who may adjudicate deviations | Freeze before R3B/R5/result review; post-unblind changes invalidate confirmatory status |
| **D19** | R3B/R5 CPU windows and resource envelopes, host clearance, one-run-at-a-time scheduling, and stop authority | Existing 0-GPU caps in §9; no automatic launch |
| **D20** | Conditions for H4 sealed-test authorization and H5 promotion after A–D and product/resource/UAT gates | test945 stays sealed; validation success does not automatically open it |

A decision to leave any mandatory value UNKNOWN is a decision to remain blocked,
not permission to use a descriptive statistic as a pass threshold.

## 9. Execution budgets, entry conditions, and stop rules

### 9.1 This S3-048 task

No inference/model load, GPU/Kaggle, network-dependent evaluation, test945,
source/ledger/LIVE_STATE/TRACKER/CLAIMS/git edit, promotion, or result-JSON
mutation is part of this task. Budget: **0 T4h**. Deliverable: this proposal and
its final SHA-256 only.

### 9.2 Future R3B/R5 pre-registration block

- **R3B:** selected generator SHA above; rule SHA-256
  `6c9d861ecd1249eb778dc0ae64a3a025610bb316fa6b21ed45d30710a238281e`;
  0 T4h, local CPU only, <=1 GiB job-tree RSS, <=12 h, one complete fixed battery
  or technical stop. Separate owner CPU-window authorization and SAFE host
  preflight required. No resume/altered-parameter retry.
- **R5:** selected generator/QC identity as applicable; rule SHA-256
  `a85a6041aeac2138854aa56fb854bf0e46d9993fddd9611a18e7165b9b898f5d`;
  0 T4h, local CPU only, <=1 GiB job-tree RSS, <=4 h, one fixed matrix or
  technical stop. Calibration and thresholds must be frozen before OOD
  unblinding; maxpmx never sets thresholds. Separate owner authorization and
  SAFE host preflight required.
- Both require immutable new dated outputs, exact code/input/config/metric SHAs,
  resource logs, complete denominators, no network/Kaggle, no test945, and one
  fixed result. Passing technical completeness is not quality promotion.

### 9.3 Common stop rules

Stop and leave the verdict INCONCLUSIVE/DO_NOT_PROMOTE on any checkpoint/H5/code/
preprocessing/hash mismatch; uncertain data provenance or channel identity;
unfrozen threshold or endpoint; incomplete row/arm/denominator; blind/key leak;
unexpected existing final output; exception; resource/wall limit; host risk;
unbounded process tree; or protocol deviation. Do not patch a result in place or
retry with altered science. Any threshold/endpoint change after output review
requires a new versioned protocol and independent confirmation; the viewed result
cannot be relabelled confirmatory.

Additional specific stops:

- **R3B:** missing/foreign perturbation maps, unpaired pixels, pooled-arm
  selection, detector change, missing unchanged-region control, or substitution
  of R1-B val512/630 arrays for the registered R3B population.
- **R5:** calibration/OOD overlap, threshold inspection/tuning on held-out OOD,
  maxpmx-derived cutoff, missing typed no-pixel invalid behavior, unknown input
  provenance, or any attempt to convert an OOD score into model-quality evidence.
- **Product QC:** any generated byte returned on abstention, model call before
  required validation, explicit-direction bypass, silent fallback, or missing/
  mismatched success or abstention provenance.
- **Human review:** missing H1/ethics/DUA/compensation/OSF prerequisites,
  insufficient readers, identity/PHI/COI/key incident, paired adjacency, invalid
  washout, unlocked/incomplete scores, lock/hash mismatch, or nonhuman unblinding.
- **Sealed test:** no test945 read until H4 explicitly authorizes one frozen
  final protocol. A failed or unfavorable sealed result does not permit tuning
  and re-reading the same test set.

## 10. Current baseline adjudication and blockers

**Stage2.5b e20 is NOT_ASSESSED under Gate A and remains DO_NOT_PROMOTE.**
There is no frozen numeric gate against which to pass it, self-NI is invalid,
R1-B supplies only perceptual measurements, R3A is cache-incomplete, R3B and R5
have no results under this proposal, output-QC/statistical-OOD thresholds are
unset, and no completed blinded pathology review exists. The local structural-QC
and successful-output provenance tests do not change this verdict.

Immediate blockers, in order:

1. Owner/pathologist freeze of D01–D20 and a new frozen-rule hash.
2. R3B paired counterfactual evidence and raw-image color/artifact assessment;
   missing cache cannot be replaced with another protocol's arrays.
3. Frozen calibration/held-out R5 manifests, product output-QC and abstention
   provenance, and validated false-accept/false-abstain behavior.
4. H1 and the full blinded human morphology/hallucination evidence; pilot is not
   sufficient.
5. Independent product/resource/same-SHA/UAT/ONNX/WSI requirements, H4 sealed
   test decision, and H5 remain unchanged.

No reverse GPU/training arm is admitted by this proposal. The existing reverse
arm-admission rule still requires two independent tests supporting one mechanism
and a fixed 0-GPU screen directionally predicting every frozen model-quality gate
item, in addition to owner spend and host approvals.

## 11. External literature and standards basis

These references justify measurement categories, failure controls, reporting,
and human review; none supplies a numeric HEMIT acceptance threshold or evidence
about this selected generator.

1. Bian C, Phillips B, Cootes T, Fergie M. *HEMIT: H&E to Multiplex-
   immunohistochemistry Image Translation with Dual-Branch Pix2pix Generator.*
   arXiv:2403.18501v2 (2024). Registration/context and limitations of SSIM alone.
   https://arxiv.org/abs/2403.18501
2. Bai B, Yang X, Li Y, et al. *Deep learning-enabled virtual histological
   staining of biological samples.* Light: Science & Applications 12, 57 (2023).
   Complementary pixel, cellular, downstream, registration, and expert evaluation.
   https://doi.org/10.1038/s41377-023-01104-7
3. Latonen L, Koivukoski S, Khan U, Ruusuvuori P. *Virtual staining for
   histology by deep learning.* Trends in Biotechnology 42(9), 1177–1191 (2024).
   Intended-use-specific computational/histological validation and artifact review.
   https://doi.org/10.1016/j.tibtech.2024.02.009
4. Klöckner P, Teixeira J, Montezuma D, et al. *H&E to IHC virtual staining
   methods in breast cancer: an overview and benchmarking.* npj Digital Medicine
   8, 384 (2025). Metric divergence and the inadequacy of distributional
   similarity for pathological-information preservation.
   https://doi.org/10.1038/s41746-025-01741-9
5. Macenko M, Niethammer M, Marron JS, et al. *A method for normalizing
   histology slides for quantitative analysis.* IEEE ISBI 2009, 1107–1110.
   Optical-density/stain-vector measurement basis, not synthetic-image validation.
   https://doi.org/10.1109/ISBI.2009.5193250
6. Cohen JP, Luck M, Honari S. *Distribution Matching Losses Can Hallucinate
   Features in Medical Image Translation.* MICCAI 2018, 529–536. Motivates
   addition/removal controls rather than trusting target-distribution realism.
   https://doi.org/10.1007/978-3-030-00928-1_60
7. Huang L, Li Y, Pillar N, Keidar Haran T, Wallace WD, Ozcan A. *A robust and
   scalable framework for hallucination detection in virtual tissue staining and
   digital pathology.* Nature Biomedical Engineering (2025). Technical/realistic
   hallucination distinction and independent pathologist assessment; published
   detector performance is not transferred here.
   https://doi.org/10.1038/s41551-025-01421-9
8. Heusel M, Ramsauer H, Unterthiner T, Nessler B, Hochreiter S. *GANs Trained
   by a Two Time-Scale Update Rule Converge to a Local Nash Equilibrium.*
   NeurIPS 2017. Origin of FID as a feature-distribution statistic.
   https://proceedings.neurips.cc/paper/2017/hash/8a1d694707eb0fefe65871369074926d-Abstract.html
9. Zhang R, Isola P, Efros AA, Shechtman E, Wang O. *The Unreasonable
   Effectiveness of Deep Features as a Perceptual Metric.* CVPR 2018, 586–595.
   LPIPS origin on natural-image judgments, not a pathology reference standard.
   https://doi.org/10.1109/CVPR.2018.00068
10. FDA, Health Canada, MHRA. *Good Machine Learning Practice for Medical Device
    Development: Guiding Principles* (2021). Used only as an engineering/evidence
    checklist for independent data, reference standards, representative testing,
    clear information, and monitoring; no regulatory-clearance claim.
    https://www.fda.gov/media/153486/download
11. Mongan J, Moy L, Kahn CE Jr. *Checklist for Artificial Intelligence in
    Medical Imaging (CLAIM): A Guide for Authors and Reviewers.* Radiology:
    Artificial Intelligence 2(2), e200029 (2020). Reporting/checklist basis only.
    https://doi.org/10.1148/ryai.2020200029
12. Obuchowski NA, Rockette HE. *Hypothesis testing of diagnostic accuracy for
    multiple readers and multiple tests: an ANOVA approach with dependent
    observations.* Communications in Statistics — Simulation and Computation
    24(2), 285–308 (1995). MRMC methodological background; no margin is imported.
    https://doi.org/10.1080/03610919508813243

Internal evidence anchors: [R1B] `docs/research/s4/reverse/r1b/r1b_20261207.json`;
[R3A] `docs/research/s4/reverse/r3a/R3A_RESULT.md`;
[R4] `docs/research/s4/review/R4_PROTOCOL_V1_DRAFT.md`;
[P0-4a] `docs/research/s4/product/P0_4A_PROVENANCE.md`;
[P0-4b] `docs/research/s4/product/P0_4B_STRUCTURAL_QC.md`.

## 12. Handoff

- **What changed:** a four-gate, owner-decision proposal now separates reverse
  model quality, fail-closed product QC/provenance, blinded pathology review,
  and external-OOD diagnostics. Absolute failure limits and matched-control NI
  are conjunctive; self-NI, FID/LPIPS-only promotion, and statistical-OOD
  auto-pass are forbidden.
- **What it means:** current e20 remains NOT_ASSESSED/DO_NOT_PROMOTE. R1-B and
  structural-QC completeness do not establish quality, and R3A's missing cache,
  unset thresholds, absent R3B/R5 evidence, and absent human review remain
  blockers.
- **Next decision point:** owner/pathologist lead resolves D01–D20 and issues a
  signed frozen rule with a new SHA-256 before further result review or R3B/R5.
  Only then can separately authorized, resource-cleared fixed diagnostics run;
  their interpretation remains bounded by §§6–9.

## Appendix A — canonical proposed semantic rule

SHA-256 of the exact UTF-8 line below, without a trailing newline:
`930e8b7c4e7b996c811158ebc80a65fdd1f1aa0457c9fad33b4b679883a07595`.
This hashes the proposal structure only; it is not owner approval. The frozen
rule must add the D01–D20 values/signatures and receive a new hash.

```text
S3-048-REVERSE-QUALITY-QC-GATE-PROPOSAL-v1|status=PROPOSED_NOT_OWNER_FROZEN|baseline_sha256=8d275c83bef894f431ade2c149dc43473c6dd9d2548c2eb4b1268a7f7dff802c|baseline_verdict=NOT_ASSESSED_DO_NOT_PROMOTE|freeze=before_further_result_review_R3B_R5_or_unblinding|A=model_quality_identity_pixel_perceptual_color_nuclear_counterfactual_absolute_floors_AND_paired_control_relative_NI_all_mandatory|B=fail_closed_invalid_blank_ambiguous_saturation_black_white_output_QC_abstention_provenance_no_pixels_on_abstain|C=H1_blinded_MRMC_nuclear_preservation_NI_AND_no_hallucination_increase_required|D=external_OOD_diagnostic_only_no_auto_pass_no_generalization|FID_LPIPS=supportive_never_sole_promotion|numeric_thresholds=PROPOSED_OR_UNKNOWN_owner_pathologist_freeze_no_e20_targeting|control=selected_e20_fixed_not_presumed_pass_self_NI_forbidden|protocol=no_cross_crop_resolution_registration_detector_comparison|R3B=paired_diagnostics_not_human_or_release_substitute|R5=calibration_frozen_before_OOD_unblinding_maxpmx_OOD_only|missing_fail_unknown=DO_NOT_PROMOTE|budget=R3B_0T4h_1GiB_12h_R5_0T4h_1GiB_4h|stop=first_fixed_result_or_protocol_resource_identity_safety_failure_no_altered_retry|test945=sealed
```
