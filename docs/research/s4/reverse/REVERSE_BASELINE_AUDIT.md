# S3-029 reverse DAPI→H&E-like baseline and evidence-gap audit

Date: 2026-12-05  
Scope: existing artifacts only; no model loading, inference, GPU, Kaggle, network,
test945 access, result-JSON mutation, threshold change, promotion, or claim edit.  
Companion machine-readable audit: `REVERSE_EVIDENCE_GAPS_20261205.json`.

## 1. Decision and exact baseline identity

**Verdict: `DO_NOT_PROMOTE`.** The current valid, manifest-selected research
baseline for **DAPI (`mihc[...,2]`) → H&E-like visualization** is:

- model ID: `dapi2he-unet-stage25b-epoch20`;
- architecture/revision: paired U-Net `ngf=64`, Stage 2.5b epoch 20;
- selected file: `resources/models/checkpoints/dapi2he/generator_epoch20.pt`;
- **selected file SHA-256:**
  `8d275c83bef894f431ade2c149dc43473c6dd9d2548c2eb4b1268a7f7dff802c`;
- manifest: `resources/models/manifest.json`, SHA-256
  `3649bab71a45cfc77ff3e9a7bdd146eeeda69365c7f00620d097b6246be9727f`;
- serving declaration: patch size 512, training resolution 1024, grayscale DAPI
  preserved and RGB DAPI read from blue channel 2;
- status: experimental H&E-like visualization, **not recovered H&E**, not clinical,
  and not release quality.

The val630, P0.3, P0.5, and in-domain UAT artifacts directly name this selected
file and SHA. The val50 perceptual metrics instead name the full training container
`/home/bikash/kaggle_out_stage25b_reverse/checkpoints/dapi2he_quality/checkpoint_best.pt`,
SHA-256 `652438e1906a61994c1af8db5e8f0932b91184f2722deacdf1c751fd360fd108`.
That container and the selected generator are byte-distinct serialized artifacts.
Their Stage-2.5b/epoch-20 association is documented, but tensor equality was not
tested in this audit (model loading was prohibited); therefore exact generator-only
val50 FID/LPIPS provenance is **UNKNOWN**, not silently transferred by hash.

The earlier corrected seed is
`resources/models/checkpoints/dapi2he_ch2_1024/checkpoint_last.pt`, SHA-256
`5f930960c6fd5a0adb3beb40e1a4d1d1d239e24908b7d38c2012af8cba870f98`.
It is valid ch2 evidence but is not the selected baseline.

### Why a later higher location-F1 arm does not replace this baseline

Tranche-B R1 control epoch 4 is valid DAPI-only/ch2 evidence and has higher mean
location F1 (0.5878 versus 0.5196 on the same unregistered val63/1024 screen), but
it is unmanifested, has no full val630 pixel/perceptual result, and has mean
saturated fraction 0.07255 with 3/63 patches above 50% saturation. Its registered
verdict is `DO_NOT_PROMOTE`. This audit does not post-hoc select it. The current
**product/reference baseline** therefore remains Stage2.5b e20; R1 is a negative
experimental result, not a recovered or promoted model.

## 2. Evidence validity and channel boundary

| Evidence class | Status for reverse DAPI→H&E-like baseline | Use here |
|---|---|---|
| Corrected ch2 paired U-Net seed (`dapi2he_ch2_1024`) | Valid ch2=DAPI input; undertrained, val50 only | Historical seed/comparator |
| Stage 2.5, Stage 2.5b, extension, and selected generator | Valid ch2 lineage; selected e20 has direct val630/object artifacts | Main evidence |
| R1 control | Valid DAPI-only ch2 experiment; unmanifested, saturation failure, proxy-only | Negative later experiment |
| R1 `panck` arm | Valid **DAPI+aligned panCK** multi-input experiment, not a DAPI-only artifact | Cannot become the DAPI-only baseline |
| R1 sham | Valid sham control using index-shifted ch0; not evidence of useful panCK information | Shows no measurable panCK gain in this screen |
| U-001 merged warm start | Valid ch2-derived reverse experiment, rejected; val50 SSIM 0.4478 | Does not displace separate models |
| R-007 CycleGAN | ch2 input, but invalid for architecture selection: FID/LPIPS null and Tanh output scored against `[0,1]` | No valid unpaired challenger |
| Old 1024 `ch0` paired reverse, quality pass, R-006, and their full-split/test metrics | **panCK→H&E, invalid for DAPI** | Excluded from every DAPI metric and release decision |
| Old `ch0` qualitative grid | panCK, not a DAPI audit | Excluded |
| Forward maxpmx OOD metrics | Valid forward-only OOD screen | Not reverse external validation |

No valid unpaired FID/LPIPS comparison exists. The paired architecture default is
therefore a selection default, not proof of release quality or of lower real-world
hallucination risk.

## 3. Selected-baseline pixel/perceptual results: val50 versus full val630

All rows are validation-only. Val50 is the first 50 crops; val630 is all 630 rows.
They are different subsets and must not be compared as though identical. The val50
1024/512 results are linked to the full training checkpoint above; val630 directly
pins the selected generator SHA. `UNKNOWN` means absent from the artifact, not zero.

| Metric | val50, 1024 | val50, 512 | full val630, 512 | val630 source-prefix 95% CI |
|---|---:|---:|---:|---:|
| n | 50 | 50 | 630 | 10 groups; 10,000 resamples |
| FID ↓ | 239.18 | UNKNOWN | UNKNOWN | UNKNOWN |
| LPIPS ↓ | 0.4875 | UNKNOWN | UNKNOWN | UNKNOWN |
| L1 ↓ | 0.1447 | 0.1451 | **0.1053613962** | **0.0967743595–0.1137103525** |
| PSNR dB | 15.84 | 15.89 | **17.6009787610** | **16.9287956729–18.3084721325** |
| SSIM | 0.5181 | 0.5131 | **0.4671747078** | **0.4278324142–0.5077610056** |
| Pearson | 0.6919 | 0.6505 | **0.6905547352** | **0.6463180175–0.7356009302** |
| 50-crop CI | UNKNOWN | UNKNOWN | n/a | n/a |

The val630 H5 is `data/processed/hemit_val_512.h5`, SHA-256
`b2b7a382890a66c5e85f5a012d50b02850af14e6ea77c21346e697259ba8d201`.
Its JSON says `file_epoch: 0` because it is a generator-only file; identity comes
from the manifest revision and exact file SHA, not that container field. Its stale
`preprocessing: luma` string conflicts with the manifest/P0.3/P0.5 blue-channel
contract. The evaluation used grayscale H5 DAPI, so the string does not establish
an RGB-luma computation, but release preprocessing parity remains an open evidence
item. The result JSON was not edited.

For the corrected seed only, val50 at 1024 was FID 282.92, LPIPS 0.5317, L1
0.1505, PSNR 15.42, SSIM 0.4891, Pearson 0.6644; at 256 it was FID 285.29,
LPIPS 0.5129, L1 0.1548, PSNR 15.45, SSIM 0.4772, Pearson 0.6286. These are not
full-split or selected-generator measurements.

## 4. Nuclear-location, failure, and grouped-CI evidence

### 4.1 Protocols are separate

- **P0.3:** unregistered `hemit_val_512.h5`, 63 patches (`0,10,...,620`), StarDist
  fluorescence input and H&E output proxies, 20 px Hungarian centroid matching,
  source-prefix bootstrap 2,000, seed 20261102.
- **P0.5:** unregistered `hemit_val_1024.h5`, SHA-256
  `6039e5aa6073d905e0cb7c9fe5c106fae6c2c8f44662d8495828c93bba7066f4`, the same
  63 indices and detector settings at 1024. This is **not registered val1024** and
  is never compared here with the registered forward control matrix.
- Both are screening proxies, not pathology reference standards or release gates.
  P0.5 records `UNMANIFESTED_OR_MISMATCH`: the selected SHA itself matches, but
  requested evaluation patch size 1024 differs from manifest patch size 512.

### 4.2 Selected generator direct measurements

| Quantity | P0.3 val63/512 | P0.5 val63/1024 | P0.5 grouped 95% CI |
|---|---:|---:|---:|
| Mean location precision | 0.961797 | 0.992012 | 0.988893–0.994684 |
| Mean location recall | 0.329381 | 0.358367 | 0.319947–0.393447 |
| Mean location F1 | 0.481527 | **0.519565** | **0.473125–0.560336** |
| Micro location precision | 0.992216 | 0.991097 | UNKNOWN |
| Micro location recall | 0.323371 | 0.343402 | UNKNOWN |
| Micro location F1 | 0.487773 | **0.510071** | UNKNOWN |
| Mean median centroid distance px | 1.63578 | **1.50069** | **1.36652–1.66148** |
| Mean GT-H&E location F1 | 0.466492 | 0.571606 | UNKNOWN |
| Total input nuclei | 12,614 | 49,924 | n/a |
| Total predicted H&E nuclei | 4,111 | 17,298 | n/a |
| Mean input/predicted nuclei | 200.22/65.25 | 792.44/274.57 | UNKNOWN |
| Count error | UNKNOWN | UNKNOWN | UNKNOWN |
| Count-density Pearson r | UNKNOWN | UNKNOWN | UNKNOWN |
| Split/merge rates | UNKNOWN | UNKNOWN | UNKNOWN |
| Mean p99 (8-bit) | 230.984 | **233.048** | UNKNOWN |
| Mean saturated fraction | 0.000169199 | **0.000173019** | **0.000016938–0.000381147** |
| Mean black fraction | 0 | 0 | UNKNOWN |
| Blank-output rate | 0/63 | **0/63** | UNKNOWN |
| Blank counterfactual | 7/7 pass | **7/7 pass** | UNKNOWN |

High precision with low recall means conservative detection of a subset of input
nuclei, not complete nuclear or tissue fidelity. The H&E detector itself is not
pathologist-validated; recall is a detector-dependent screening measurement.

P0.5 per-source mean location F1 (source prefixes are not verified patient IDs):

| Source group | n | F1 | Source group | n | F1 |
|---|---:|---:|---|---:|---:|
| `[12146,53552]` | 7 | 0.504470 | `[16770,48227]` | 6 | 0.582962 |
| `[15379,50610]` | 6 | 0.561072 | `[17118,50662]` | 7 | 0.519134 |
| `[15407,49420]` | 6 | 0.611035 | `[17177,49472]` | 6 | 0.590379 |
| `[16374,46927]` | 7 | **0.364670** | `[17681,52463]` | 6 | 0.472270 |
| `[16589,45753]` | 6 | 0.512632 | `[17780,53623]` | 6 | 0.505431 |

P0.6 identifies worse performance at high density (F1 0.44316) and low H&E
intensity (0.43528), and selected four worst-case examples for review. Automated
screens flagged 0/63 displacement >5 px, 0/63 saturation ≥1%, 0/63 blank, and 0/63
GT-H&E-invention `<0.3`. Zero flags are not proof of zero hallucination: the atlas
contains smoothing/nuclear under-detection and a white-field artifact, and its
manual scoring sheet is blank.

### 4.3 R1 same-screen experimental results

These are unregistered val63/1024 results with the same 63 patches and detector
settings as P0.5. Pixel/perceptual metrics and registered-val results are UNKNOWN
for all three arms.

| Arm | Input | Mean location F1 (95% CI) | Micro location F1 | Mean saturated fraction | Blank | Counterfactual |
|---|---|---:|---:|---:|---:|---:|
| R1 control e4 | DAPI ch2 only | 0.587802 (0.563981–0.611362) | 0.588546 | **0.072550** | 0/63 | 7/7 |
| R1 panCK e4 | DAPI ch2 + aligned ch0 | 0.595176 (0.571504–0.619826) | 0.595247 | 0.002103 | 0/63 | 7/7 |
| R1 sham e4 | DAPI ch2 + shifted ch0 | 0.591177 (0.571784–0.611725) | 0.592530 | 0.008461 | 0/63 | 7/7 |

The stored result verdict is `NO_PANCK_INFORMATION_GAIN; DO_NOT_PROMOTE`.
Aligned panCK and sham estimates are close and their intervals overlap; a paired
panCK-minus-sham effect CI is **UNKNOWN**, so this is not an equivalence proof.
Control saturation (including 3/63 patches >50% saturated) independently blocks
promotion. R1 does not establish a new release baseline.

## 5. Qualitative, hallucination, external/OOD, and human-review status

- **Architecture-selection review:** `selection_reverse.md` explicitly says no
  qualitative audit was performed for R-007. Its cost table's lower/higher
  hallucination-risk language is not empirical validation.
- **Existing blinded pack:** `docs/review_m2/dapi2he/` contains 16 A/B cases and a
  contact sheet. Pathologist scoring is absent; the key was not opened in this
  audit. This is preparation, not a blinded result.
- **Failure atlas:** P0.6 contains four worst-selected reverse cases and an empty
  manual sheet. It supports failure localization, not a representative quality
  estimate or an absence-of-hallucination claim.
- **Quick OOD UAT:** the external/schematic DAPI example was recognizable to the
  user but noisy/over-saturated with limited eosin and tissue architecture. There
  is no aligned ground truth, FID/LPIPS, pathologist score, or quantitative OOD
  accuracy result.
- **In-domain UAT:** one 512 HEMIT reverse case has output mean 148.64, p99 242,
  `synthetic=true`, and `research_use_only=true`. This is usability/provenance
  evidence only, not a quality pass or representative patch/WSI UAT.
- **External reverse status: UNKNOWN.** maxpmx Otsu results are forward-only
  (legacy e200 micro F1 0.04783; F1-e12 0.02561) and cannot be assigned to the
  reverse model. P0.6 explicitly did not score OOD. No reverse external-cohort
  metric, reverse maxpmx result, or validated OOD abstention result exists in the
  allowed artifacts.
- **Review protocol:** version 0.3 is DRAFT, OSF is NOT_SUBMITTED, signoffs are
  empty, and no readers are enrolled. The 24-case/direction pilot is variance and
  rubric preparation only. Release evidence requires the later full study, not the
  pilot. Reverse reader endpoints are nuclear preservation, morphology
  plausibility, and hallucination; reader non-inferiority and agreement results
  are UNKNOWN.

Consequently, there is evidence of blur/color-contrast mismatch, nuclear omission,
and local artifacts, but no completed blinded hallucination audit. It is invalid
to claim either “no hallucination” or clinically faithful/recovered H&E.

## 6. v0.2.0 reverse release-criterion map

The canonical product gate is `docs/PLAN.md` §1 (five items), ADR-009/010, with the
older `WORKPLAN.md` reverse-relevant checklist and `LAUNCH_CHECKLIST.md` mapped
below. The WORKPLAN line saying `mihc[...,0]` is stale and superseded by accepted
ADR-014 (`ch2=DAPI`); it is not followed. `PARTIAL` and `UNKNOWN` do not pass.

| ID | Exact criterion/gate input | Existing reverse evidence | Status |
|---|---|---|---|
| V1a | Corrected, release-quality reverse weights | Exact ch2 selected generator and lineage exist; weak/artifact-prone experimental output | **FAIL** |
| V1b | Full 630 val metrics | Selected-generator val630 L1/PSNR/SSIM/Pearson plus source-prefix CIs | Present, but insufficient alone |
| V1c | Full 945 test metrics for selected artifact | No selected-generator test945 result; test945 remains sealed | **MISSING** |
| V1d | Checkpoint SHA-256 manifest | Local manifest and actual selected-file hash match | Present locally |
| V2 | Same checkpoint SHA in API, UI, Docker, HF, packages | Manifest/in-domain patch evidence only; current card says one-way public release and no bidirectional product | **NOT DEMONSTRATED** |
| V3 | Direction router + patch + WSI documented UAT | One in-domain patch plus limited quick UAT; no complete router/patch matrix; model card says web WSI disabled | **FAIL** |
| V4 | CPU/ONNX inference benchmark within stated budget | No selected-reverse CPU/ONNX latency, peak-RSS, throughput, tiling, or budget-pass artifact | **MISSING** |
| V5a | Card states data, target channel, resolution, limitations, research-use-only | MODEL_CARD contains these and calls reverse experimental/not release quality | Documentation present |
| V5b | Manual production approval | Not requested or granted; human gate remains | **MISSING** |
| W1 | Corrected H5 verified with DAPI channel | ch2 correction and loader precedence documented; supersedes stale ch0 WORKPLAN text | Present |
| W2 | Full val+test metrics record target channel | Val target is H&E-like; test missing | **PARTIAL/FAIL** |
| W3 | Manifest includes target, resolution, split, git SHA | Manifest has target/resolutions; split/git SHA occur in eval JSON, not all in manifest | **PARTIAL** |
| W4 | Demo/package/HF/Docker load same corrected checkpoint | No reverse same-SHA release matrix | **MISSING** |
| W5 | No panCK metrics or ONNX attached to DAPI release | No reverse release bundle audit; old panCK artifacts are excluded here | **UNKNOWN** |
| L1 | CIs before v0.2.0 | Val630 grouped CIs exist; val50 FID/LPIPS CIs and test CIs absent | **PARTIAL** |
| A10 | Synthetic/research-use labels, UI/API watermark/disclaimer, no diagnostic claim | Card and UAT metadata satisfy labeling in part; actual reverse watermark behavior across surfaces UNKNOWN | **PARTIAL** |
| S3 | Qualitative/blinded audit, failure analysis, limitations | Failure atlas and limitations exist; blinded human audit unscored | **PARTIAL/FAIL** |
| RP1 | Reverse nuclear preservation non-inferior to real reference | DRAFT protocol only; no reader result | **MISSING** |
| RP2 | No hallucination increase | Seven blank counterfactuals and automated screens only; no blinded audit | **MISSING** |
| RP3 | Reader agreement interpretable | No ICC/kappa or reader results | **MISSING** |
| RP4 | Both directional gates and human release decision | Forward gate failures are independent; reverse gates and human decision open | **FAIL** |

A checked documentation sub-item cannot compensate for any missing weight, test,
UAT, resource, human, or same-SHA requirement.

## 7. Required gate CATEGORIES and protocols (no new numeric thresholds)

These are required evidence categories, not relaxed gates. Acceptance thresholds,
margins, and budgets must be frozen by the authorized owner before unblinding or
new result review; none is invented here.

### G1 — Pixel/perceptual fidelity

1. Freeze selected file SHA, generator/container relationship, H5 SHA, split,
   registration state, crop list, resolution, normalization, code/config hash, and
   FID/LPIPS implementations before evaluation.
2. Evaluate all val630 rows with per-image L1, PSNR, SSIM, Pearson and prediction
   hashes; report FID/LPIPS at a declared full/fixed metric n with no null fields.
   Keep val50 and full-val tables separate and same-resolution comparisons only.
3. Use source-group bootstrap CIs and label prefixes as non-patient groups. Do not
   substitute registered-val object results for unregistered pixel results.
4. After selection and human authorization only, perform the single sealed test945
   read under the identical frozen protocol. Until then test metrics are UNKNOWN.

### G2 — Color and morphology

1. Pre-register paired real-H&E comparisons of channel/color distributions, stain
   deconvolution, contrast/saturation, white/black fractions, sharpness/texture,
   nuclear count/location/shape, and tissue architecture.
2. Report source, density, intensity, nucleus-size, and worst-case strata with CIs;
   include detector-agreement/manual calibration before treating StarDist H&E
   outputs as more than a proxy.
3. Keep native 1024 and serving 512 protocols separate; include tiling/seam checks
   for any WSI claim. No single mean may hide subgroup reversal or severe cases.

### G3 — Hallucination and failure audit

1. Pre-register blank, empty/nuclear-poor, non-nuclear tissue, negative, OOD, and
   counterfactual deletion/insertion/shuffle controls, plus random stratified and
   worst-case fields.
2. Score invented nuclei, glands, stroma, tumor-like structures, omission,
   displacement, saturation, blur, color collapse, and periodic/tile artifacts
   against real references. Record every exclusion before unblinding.
3. Report counts/rates and grouped CIs, not just zero automated flags. Seven blank
   counterfactual passes and four atlas cases are screening only and cannot close
   this category.

### G4 — Human blinded review

1. Obtain human protocol-owner and pathologist-lead approval, ethics/DUA decisions,
   OSF pre-registration, reader eligibility/COI/compensation, training, and sealed
   pack/key checks before any non-dry run.
2. Use the DRAFT design only after approval: pilot 24 cases/direction for variance,
   then a variance-sized full 80–120 case/direction MRMC study; independent first
   read, balanced A/B, two sessions with ≥21-day washout, no paired adjacency.
3. Freeze reverse primary endpoints and non-inferiority margins before unblinding;
   report two-way reader/case CIs, agreement, subgroup effects, dissent,
   abstention, and protocol deviations. Pilot results are not release evidence.

### G5 — Resource, OOD abstention, and release integrity

1. Benchmark the exact selected SHA on CPU and ONNX for patch and WSI paths:
   latency, throughput, peak RSS, memory envelope, tiling seams, output parity,
   failure behavior, and rollback. Freeze the budget before reading results.
2. Test blank, corrupt, wrong-channel, low-signal, schematic, external maxpmx, and
   other OOD inputs. Require explicit synthetic labeling and fail-closed
   abstention rather than plausible output when QC fails; report false-accept and
   abstention behavior separately from in-domain quality.
3. Verify the same SHA and preprocessing in API/UI/Docker/HF/packages, a complete
   direction-router/patch/WSI UAT, clean panCK/ONNX separation, and manual
   production approval. Any missing item remains `DO_NOT_PROMOTE`.

## 8. Recommended 0-GPU next tests using existing artifacts

1. **Artifact-identity audit (no inference):** compare manifest, metric JSONs, and
   release surfaces; record the generator/full-checkpoint distinction and stale
   preprocessing metadata. A separately authorized CPU tensor/state-dict equality
   check may resolve container equivalence without running inference.
2. **Frozen offline reanalysis:** reproduce the val630 and P0.5 aggregates/CIs from
   JSONL, add only pre-registered subgroup/worst-case summaries and paired R1
   contrasts; do not add post-hoc acceptance thresholds or call overlapping CIs
   equivalence.
3. **Cached-output color/failure audit:** use existing atlas/review images and any
   already stored predictions to tabulate color, saturation, blur, nuclear omission,
   and periodic artifacts; keep the blind key sealed and do not fabricate reader
   scores.
4. **Review dry run:** validate protocol/pack completeness and blinding with
   synthetic/dry-run data only. Human approval, enrollment, real non-dry review,
   and unblinding remain blocked.
5. **Protocol preparation:** freeze G1–G5 and the resource/OOD test matrix before
   any future CPU/ONNX inference or sealed test read. Reverse external/OOD metrics
   remain UNKNOWN until such an authorized evaluation exists.

## 9. Recomputation and artifact-integrity notes

Using only standard JSON/JSONL parsing and NumPy arithmetic (no model import):

- val630 contains exactly 630 rows, indices 0–629, 10 source groups; all four means
  reproduce the stored bootstrap means exactly.
- P0.5 and P0.3 contain exactly 63 rows, indices `0,10,...,620`, 10 groups; all
  reported means, micro location precision/recall/F1, blank rates, and 7/7
  counterfactual counts reproduce exactly.
- R1 control means and micro values also reproduce exactly from its 63-row JSONL.
- `numpy.random.default_rng(20261102)`, resampling 10 sorted source prefixes with
  replacement and taking 2.5/97.5 percentiles, reproduces every checked val630
  (10,000) and P0.5 (2,000) CI endpoint exactly.
- Documentation discrepancy: RESULTS.md says Stage2.5 baseline counterfactual 1/7,
  while its immutable P0.5 JSON says 7/7. This audit uses the artifact value and
  flags the prose discrepancy; no result was edited.
- No reverse count-error, density-r, split, merge, or registered-val metric was
  present in the selected reverse artifacts; these remain UNKNOWN rather than
  borrowed from forward evaluation.

## 10. Evidence registry (SHA-256 recomputed 2026-12-05)

### Selected checkpoints and manifests

| Artifact | SHA-256 |
|---|---|
| `resources/models/checkpoints/dapi2he/generator_epoch20.pt` | `8d275c83bef894f431ade2c149dc43473c6dd9d2548c2eb4b1268a7f7dff802c` |
| `/home/bikash/kaggle_out_stage25b_reverse/checkpoints/dapi2he_quality/checkpoint_best.pt` | `652438e1906a61994c1af8db5e8f0932b91184f2722deacdf1c751fd360fd108` |
| `resources/models/checkpoints/dapi2he_ch2_1024/checkpoint_last.pt` | `5f930960c6fd5a0adb3beb40e1a4d1d1d239e24908b7d38c2012af8cba870f98` |
| `resources/models/checkpoints/dapi2he_ch2_1024/generator_last.pt` | `1e9bbf2bb5a8bf8c224ab1eac539df13f19cfe2292dd2772423c5b6dd9689bc2` |
| `/home/bikash/kaggle_out_stage25_reverse/checkpoints/dapi2he_quality/checkpoint_best.pt` | `53c8d3e5a641c8761cb44271cf6bff7598103f388dceb1fd4231ad4a1adf4990` |
| `/home/bikash/kaggle_out_stage25b_reverse_ext/checkpoints/dapi2he_quality/checkpoint_best.pt` | `196d40ffaa54bcc1780e0c6c31a69990647174d23c16cb44c90c82b881fd7405` |
| R1 control / panCK / sham checkpoints | `0236e2290db7c1ebdca477b314734325d6eb31420eda55f1bd797eefb4020fda` / `fe72add1a8b1a2daf9c7f0ce2c5493486b14096bd9fbdbfc7e03fd1004ddf54c` / `7ad46d89968a3c72b434b55b6d7f367b631db427d4005d2f7bbd9b655617cf86` |
| `resources/models/manifest.json` | `3649bab71a45cfc77ff3e9a7bdd146eeeda69365c7f00620d097b6246be9727f` |

### Pixel/perceptual metric artifacts

| Artifact | SHA-256 |
|---|---|
| `docs/m2_dapi2he_val630.json` | `7204a7a36af1cd0fe89c3ff6cbb815c563b14d0a6c80f6fee2e6b26b470a9763` |
| `docs/m2_dapi2he_val630_per_image.jsonl` | `983da049522cea69240826eb1cba72cc6cc1fdb1d0fa0293489cca471ab2bded` |
| `docs/metrics_stage25b_reverse_best_val50_local.json` | `7bf038420cc9b8d67a02d860b5d3fcfd58573f752f620a238aac6519f1fce57d` |
| `docs/metrics_stage25b_reverse_best_512_val50.json` | `644041e2eab65b9dc297cf2024d2d045cfa570675080c1726856ce0ffb16eced` |
| `docs/metrics_ch2_1024_reverse_val50.json` | `f90401cb9c7d926e4da0fe30123b60328d6dfc429c30e996f01c01d88f6e6935` |
| `docs/metrics_ch2_1024_reverse_256_val50.json` | `957c41de929f74e3f6951e4168eb74b8d2882595b5fbc8f8218959de3bee4b10` |
| `docs/metrics_ch2_1024_reverse_pretrain512_val50.json` | `e40a1e7f7a4894307a0a05a6b7ab712f408fec20b1ad34519a152e50ce8736a5` |
| `docs/metrics_stage25_reverse_best_val50_local.json` | `191bfc4c62c9b1e9a629dddd28be575926aab11a6411a35c208f28b37666e417` |
| `docs/metrics_stage25_reverse_best_val50_local_fid.json` | `e6e2b720734f9bd3dd5b0a442e916002e47f2b1736633385a3cc870e71808778` |
| `docs/metrics_stage25b_reverse_ext_best_val50_local.json` | `93c8d7c5630414368ea50d31c4ecc938be3236fdef850cd4912d3ce8f77e35a1` |
| `docs/metrics_u001_best_dapi2he_512_val50.json` | `f3af85fc2ec621dd884915c9922d79059052ab143253843b75651eb6e9cab9fa` |

### Reverse object/failure/UAT/OOD artifacts

| Artifact | SHA-256 |
|---|---|
| `docs/p0_3_stardist_dapi2he_val63.json` | `bd5a7d44784d22f915846276405fdfaa32312151cdd6dbc78432d2e2b00c1aa8` |
| `docs/p0_3_stardist_dapi2he_val63_per_image.jsonl` | `081494a55efef9a320a523f07d2feb5034cf66796c1953cbae26b2f463ebf2e2` |
| `docs/p0_5/reverse_stage25b_e20_1024.json` | `3b34f99e24adbee6d2edadd5683400f35891133c1aa9e93e1ced1053e7f1f956` |
| `docs/p0_5/reverse_stage25b_e20_1024_per_image.jsonl` | `c4fb22bee2f261ed0bdd87af3e377dfca0bc5e01ef85080ea5a9361b7dcf737e` |
| `docs/p0_5/reverse_stage25_baseline_1024.json` / JSONL | `e530ac1931b05c1d6ce401e666f420824f30a312fc3b4e35230fe880cdfb1154` / `a661a3693df74908898d60f23cc8f34e755710684aedc638f592d6aa19c9dece` |
| `docs/p0_5/reverse_ch2_1024_1024.json` / JSONL | `cab8573e85d756b169ab189113d9754b156dbe160d0c9053877e42775278037f` / `e9c81791c3a4b04ce1a727c61d845828d05f1cd57490bf5f69c1091c2deaaf05` |
| `docs/p0_6/dapi2he_failure_map.json` | `c9169885be2f8e468df664adcd8adac3826ef473f20091ad60fc3b2a0df60219` |
| `docs/p0_6/dapi2he_atlas.png` | `4d94215cc5ba5b83c85fd69a9eba9e8276a4a4cebc542c96913c62027d1c8560` |
| `docs/p0_6/manual_review_sheet.csv` | `ad6e9d226925c8123f615add05e156b1289f9f83642f50db7f7b6297adaddf7a` |
| `docs/p0_1_in_domain_uat.json` | `8ff8371291c99a6566474342630f0f335417a6c2faad3961c31f6b26690198d7` |
| `docs/review_m2/dapi2he/contact_sheet.png` | `59d762df9a522d45a2ae6c6a50d0548ddf47cb43200cf870d26f6d758f3fb1a7` |
| `docs/tranche_b_r1/results.json` | `89976d05a80629103cf229d106d651b078e950a345760ce6e8c38fce51e55d89` |
| R1 control JSON / JSONL | `b0addb7a07f0d57d934e5eeb0b75ebfe32a760efb3fb553c1004c92d94547541` / `a2c006d1e8ca31e62402c270624ac1b569432941299c770b47280a80a4f8cf27` |
| R1 panCK JSON / JSONL | `c2b9db920f9d90b443ff4dd5506630576482804db2eaafa600a5469130be87cc` / `5549c6851cf264682b31873bbe39cd83bbe5fe3d3303f32d0703a660ba2d5f89` |
| R1 sham JSON / JSONL | `f10c7037e23fb4cd93a5dea3fd15742053f62bc4ed25d76c5c4835c60a6ff289` / `e3d64db858ca86fabd70edd1be094c23c3433b65b1c420777dba0d8d1d1e9612` |
| `docs/maxpmx/legacy_forward_val_otsu.json` | `094799657e1e8d08b825f9d509fc31f216d18530fda33675349680b30355d8d4` |
| `docs/maxpmx/f1_e12_forward_val_otsu.json` | `81c488e2449cc915456d9233143317b27d8e40ce67b93b27ce59caa50ffd600a` |
| `docs/maxpmx_external_eval.json` | `02c850e3037ac4652d4baad633d2176ce78b5384eed6961f93b247d806ae71ce` |

### Narrative and protocol sources

| Artifact | SHA-256 |
|---|---|
| `docs/selection_reverse.md` | `1f71692213eab6e1dd902b32a72a6fe44a6b3300b61649fdbf9b83ec6c7ddd66` |
| `docs/RESULTS.md` | `00a623579feabf5365a10d3b42cb53b5801ce19d6ba94261c764ee83244f1cc4` |
| `docs/MODEL_CARD.md` | `df87f0fb8fc9df2465212dd34036311e1412be5984848de963014ead5a2d340f` |
| `docs/MODEL_CARD_LEGACY_ADDENDUM.md` | `679e226654cde5bd28f7acf88cd88568f1e08245f37cc34aba9c4e70a96879f1` |
| `docs/PLAN.md` | `5104c4cb9e6f32d185fbac5f0b093aacb7f785634f60b3e6eb37f0c741c36e41` |
| `docs/WORKPLAN.md` | `84bc383d684ad3520b3c9e434ce7b456a7181b8ac8b0342505b6cf34712bba00` |
| `docs/LAUNCH_CHECKLIST.md` | `ef3df5c9b1f8cb66018748bd30bb58799dbecb73a55bc751e556d928e7148eb1` |
| `docs/MAXPMX_AUDIT.md` | `61ab8b5677f11f76fbc70041ef3c7366070316224a8256a24a64f335fac3a5f7` |
| `docs/review_protocol/protocol.json` | `d89755038035ee5f91a2e4a0865b2a2012bf1f98c938671e55b4eb7209b8bdec` |
| `docs/review_protocol/P0_CHECKLIST.md` | `0c4212f5a262791a70f202230c4a172f1c0a01d8f660dc281aae97fd4f8a41c4` |
| `docs/review_protocol/PILOT_PACK_PLAN.md` | `17e03109b6964fde9e733c0f0e3a5023abeb84fe900a5e6b8744360a46f78129` |

## 11. Final gate paragraph

The exact gate rule is PLAN §1/ADR-009/010 (PLAN SHA-256
`5104c4cb9e6f32d185fbac5f0b093aacb7f785634f60b3e6eb37f0c741c36e41`) plus the
fail-closed reverse reader gate in protocol v0.3 (SHA-256
`d89755038035ee5f91a2e4a0865b2a2012bf1f98c938671e55b4eb7209b8bdec`):
corrected release-quality weights, full val630 and test945, same SHA everywhere,
router/patch/WSI UAT, in-budget CPU/ONNX evidence, required card/labels and manual
approval, and missing reverse reader/hallucination inputs must all be closed.
Any missed item yields **`DO_NOT_PROMOTE`**. Selected baseline SHA-256
`8d275c83bef894f431ade2c149dc43473c6dd9d2548c2eb4b1268a7f7dff802c` therefore
remains an experimental H&E-like visualization baseline and is **not release
quality**. No threshold was relaxed or added after seeing results.
