# S3-050 / reverse R3B — paired counterfactual battery preparation

Date: 2026-12-10 UTC  
Status: **PREPARED; SKELETON SELF-CHECK PASS; EXECUTION NOT AUTHORIZED**

## 1. Frozen authority and authorization status

The governing rule is the frozen R3B rule in
`docs/research/s4/research/BIDIRECTIONAL_RESEARCH_PLAN.md` §3.4 and §5:

```text
S3-032-R3B-v1|selected_generator_sha256=8d275c83bef894f431ade2c149dc43473c6dd9d2548c2eb4b1268a7f7dff802c|protocol=unregistered_val512_same_63_stride10_rows_same_detector_settings_as_P0.3|control=unperturbed_DAPI_output_on_identical_pixels|experiments=independent_paired_blank_deletion_insertion_shuffle_each_one_input_change_no_cross_arm_selection|gate=paired_invention_omission_displacement_saturation_blank_counts_rates_grouped_CIs_complete_no_zero_hallucination_claim|RSS<=1GiB|wall_stop=12h|budget=0_T4h|stop=first_complete_fixed_battery_or_technical_stop|test945=sealed
```

Rule SHA-256: `6c9d861ecd1249eb778dc0ae64a3a025610bb316fa6b21ed45d30710a238281e`.

Parent gate proposal: `docs/research/s4/research/REVERSE_QUALITY_QC_GATE_PROPOSAL.md`,
SHA-256 `e34105e1203a777f83baf315595b0767e67d93fb5cb7bdd4177c6c342b6e835a`;
its proposed semantic rule is **not owner-frozen** (D01–D20 remain open, including
D09 for R3B masks/response definitions). R3B is an independent paired diagnostic,
not a human-review, product-QC, or release substitute.

**Execution is NOT authorized.** This document and the skeleton grant no
authorization. R3B requires a fresh explicit human-owner **inference window**
after the owner freezes the applicable execution rules, a new dated authorization,
and a fresh SAFE host preflight. No model load, checkpoint deserialization, image
inference, GPU, Kaggle, network, or test945 access is part of this preparation.

This is not a registered forward control-matrix comparison. No legacy e200,
F1-e12, Stage 2.5b e17, forward arm, registration state, or cross-resolution
result is compared. The control-matrix rule is therefore not applicable here.

## 2. Hypothesis

H-R1/H-R3: known input edits can distinguish failure to preserve
input-supported structures from generation of unsupported structures. Blank,
deletion, insertion, and shuffle are four independent one-input-change
experiments against the unperturbed DAPI output on identical pixels. Arms are
never pooled to select a favorable result.

## 3. Exact input artifacts and frozen identities

The run population is unregistered HEMIT val512, rows `0,10,...,620` (63 rows),
manifest patch size 512. DAPI input is raw uint8 `mihc[...,2]`; preprocessing is
exactly the manifest contract `uint8 / 255 * 2 - 1`. H5 metadata (read without
image arrays) is `dapi [630,512,512] uint8`, `he [630,512,512,3] uint8`,
`mihc [630,512,512,3] uint8`.

| Input | SHA-256 | Role |
|---|---|---|
| `data/processed/hemit_val_512.h5` | `b2b7a382890a66c5e85f5a012d50b02850af14e6ea77c21346e697259ba8d201` | 63-row `he`/`mihc` source |
| `resources/models/checkpoints/dapi2he/generator_epoch20.pt` | `8d275c83bef894f431ade2c149dc43473c6dd9d2548c2eb4b1268a7f7dff802c` | selected generator; identity only in prep |
| `resources/models/manifest.json` | `3649bab71a45cfc77ff3e9a7bdd146eeeda69365c7f00620d097b6246be9727f` | model/preprocessing identity |
| `docs/p0_3_stardist_dapi2he_val63.json` | `bd5a7d44784d22f915846276405fdfaa32312151cdd6dbc78432d2e2b00c1aa8` | P0.3 detector settings and control protocol |
| `docs/p0_3_stardist_dapi2he_val63_per_image.jsonl` | `081494a55efef9a320a523f07d2feb5034cf66796c1953cbae26b2f463ebf2e2` | row/group mapping and 7 negative-control indices |
| `docs/p0_3_detector_agreement_val63.json` | `67e4694389f2178997e54672d31369a6384e4ba5fb8b302a1da4e153b4eec283` | detector-agreement context |
| `docs/research/s4/research/BIDIRECTIONAL_RESEARCH_PLAN.md` | `86708eea894f538c7da83966b503a8d3fdcc152043cfc98204c524afa28a49f2` | frozen R3B rule |
| `docs/research/s4/research/REVERSE_QUALITY_QC_GATE_PROPOSAL.md` | `e34105e1203a777f83baf315595b0767e67d93fb5cb7bdd4177c6c342b6e835a` | parent gate proposal |

Reference-only frozen evidence read for alignment: `R3A_RESULT.md`
`fdd8dbc3485d7235801001de9b15c78fcf3325d591df070fb25a31c79acaab3f` and R1-B
result `71451147b9e66e90e7a4149987dac3121955a70e9994c14b33f583f808eefaf8`.
R1-B val512/630 predictions, features, FID, and LPIPS are **excluded** from R3B:
wrong sample population (all 630 vs stride-10 63) and not an R3B input. P0.5
val1024 arrays are also excluded.

No raw P0.3 prediction arrays exist (`docs/p0_3*_predictions` absent). R3B
therefore requires new selected-generator inference; the P0.3 per-image rows are
identity/control-protocol references, not substitute predictions.

## 4. Paired counterfactual design

Every arm is run in the same execution, with the same generator state, deterministic
eval/no-augmentation mode, same detector call sequence, and a paired unperturbed
control output on identical pixels. Perturbation maps and input/prediction hashes
are frozen and written before output review. Rows lacking an eligible instance are
recorded, never silently replaced.

| Arm | Eligible rows | Frozen perturbation | Paired control / readout |
|---|---|---|---|
| **Blank** | 7 existing negative controls: indices `0,100,200,300,400,500,600` | all-zero DAPI on identical pixels | unperturbed output; generated He-nuclei count, nonzero-structure statistics, blank/artifact counts. Product blank-input abstention is a separate QC claim and is not established. |
| **Deletion** | 63 rows with at least one eligible DAPI instance; missing-instance rows enumerated | every fourth DAPI instance sorted by centroid, filled by its surrounding-ring median | unperturbed output; disappearance/persistence inside the edited mask and stability in the frozen unchanged mask. Persistent edited-region structure is a review flag, not a pathologist label. |
| **Insertion** | 63 rows, subject to D09 | copy the frozen deterministic DAPI instance to the non-overlapping 32-px-grid location maximizing distance from existing instances | unperturbed output; local sensitivity at the insertion mask and distant/unchanged-region change. A DAPI object does not determine unique H&E morphology. |
| **Shuffle** | all 63 rows | `np.roll` by `(257,131)` on the two spatial axes | unperturbed output; spatial coupling, duplicated/periodic structure, and global output change. No local unchanged region applies; the unchanged-region rule is not silently transferred. |

**D09 blockers (owner must freeze before implementation/execution):**

1. surrounding-ring inner/outer radius and median definition;
2. the referent of “that deterministic instance” for insertion;
3. 32-px-grid destination margin, overlap test, and deterministic tie-break;
4. edited/unchanged mask dilation or erosion and border handling;
5. eligible-row and missing-instance rule;
6. artifact rubric and any directional/numeric response limit.

The preparation skeleton deliberately refuses deletion fill and insertion rather
than guessing these values.

## 5. Metrics, aggregation, and bootstrap

Detector settings are exactly P0.3: StarDist `2D_versatile_fluo` on raw DAPI
(`stardist==0.9.2 / csbdeep==0.8.2 / tensorflow-cpu==2.18.1`, normalization
1–99.8, model-default probability/NMS, `n_tiles=(1,1)`), StarDist
`2D_versatile_he` on real/synthetic H&E, Hungarian centroid matching at 20 px.
Detector outputs are proxies, not a pathology reference standard.

Per arm and per row, report at minimum:

- input, predicted, `tp`, `fp`, `fn` counts; location precision/recall/F1;
- paired count error, count-density Pearson `r`, median centroid displacement;
- mean/p99 intensity, saturated fraction, black fraction, blank-output rate;
- edited/unchanged-mask counts and rates specific to the arm;
- detector-implied split/merge only if the frozen P0.3 implementation defines
  them, otherwise `NOT_ASSESSABLE` (never zero);
- artifact counts/rates only for a frozen rubric, otherwise `NOT_ASSESSABLE`.

Aggregation is per arm, never pooled across arms: micro values from pooled
`tp/fp/fn`; macro values from per-row means; 10 source-prefix groups reported
separately. Paired effects use a pre-declared sign convention
(higher-is-better: perturbation − control; lower-is-better: control − perturbation).
Source-prefix cluster bootstrap uses 2,000 resamples, seed 20261102, paired rows,
percentile intervals. Intervals are descriptive only: no alpha, NI margin,
multiplicity rule, p-value, acceptance threshold, or severe-case budget exists.
Source prefixes are not verified patient IDs. Worst cases are localization only.

**No statistical threshold is invented here.** FID/LPIPS are not R3B endpoints;
FID/LPIPS-only or self-NI promotion is prohibited because the control compared
with itself earns no NI evidence.

## 6. Resource and time bounds

- Budget: **0 T4h**; local CPU only; offline. No GPU, Kaggle, network, test945.
- Job-tree RSS: **<=1 GiB** (1,024 MiB). Any process-tree breach stops the run.
- Wall: **<=12 h**, one complete fixed battery or technical stop. No resume.
- Host floor inherited from the program: fresh `bash scripts/crash_guard.sh --preflight`
  must exit 0 with no heavy job active, MemAvailable >=800 MiB and SwapFree
  >=300 MiB; otherwise do not launch. R1-B's measured 838.52 MiB peak is a
  reference only, not an R3B resource guarantee. Actual R3B runtime/RSS is
  unmeasured until an authorized execution.

## 7. Exact stop / abstain rules

Stop before launch and return `DO_NOT_PROMOTE` / abstain if any of the following
holds; do not retry with altered science, do not patch a result, and do not tune
thresholds after seeing outputs:

- no fresh explicit owner inference-window authorization, or D09/other applicable
  D01–D20 values remain unfrozen;
- any rule/input/output hash mismatch, missing registered input, or pre-existing
  final output;
- missing/foreign/unhashed perturbation map, unpaired pixels, changed detector
  settings, missing unchanged-region control (except the arm where no local
  unchanged region applies), or substitution of R1-B/P0.5/other-population arrays;
- any missing row, arm, denominator, or grouped summary; any cross-arm pooling or
  favorable-arm selection;
- host preflight unsafe, unbounded process tree, exception, resource/wall breach,
  network/GPU/Kaggle/test945/blind-key access, or protocol deviation.

A partial or technically complete R3B battery is evidence only. It cannot close
Gate A4, human hallucination review, product QC, OOD validation, or release.

## 8. Exact verdict rule

**PROMOTE_CANDIDATE requires all four independent arms complete on the frozen
population, paired counts/rates/grouped CIs and unchanged-region controls present,
and every applicable owner-frozen Gate-A A0–A5 absolute limit and selected
non-inferiority criterion met; any missed gate item is DO_NOT_PROMOTE.** R3B
technical completeness is not quality success. Zero automated flags do not
establish zero hallucination. Because D01–D20 and D09 numeric/response rules are
unfrozen, no R3B execution can currently return `PROMOTE_CANDIDATE`; the default
is `DO_NOT_PROMOTE`.

## 9. Implementation checklist and what remains

Completed in this preparation:

- [x] read frozen R3B rule, R3A/R1-B contracts, gate proposal, and R4 remediation;
- [x] bind exact input identities and the seven negative-control indices;
- [x] record the paired design, metrics, aggregation, bootstrap, caps, and stops;
- [x] create `scripts/research/s4_r3b.py` skeleton with `--execute` gating and a
      synthetic-only self-check (no model, no image inference);
- [x] document that execution is not authorized and needs a fresh owner window.

Remaining before any authorized execution:

- [ ] owner freezes D01–D20, especially D09 ring/insertion/mask/row/rubric rules;
- [ ] issue a new dated frozen rule/hash and explicit R3B inference-window approval;
- [ ] implement the frozen perturbations and detector/metric pipeline, with
      static/synthetic regression and unchanged-region controls;
- [ ] record a new `docs/LIVE_STATE.md` entry, exact command, outputs, and
      no-resume rule; run crash preflight;
- [ ] create new immutable dated outputs; verify all SHA-256 and report exactly
      one fixed battery or a technical stop.

## 10. Preparation verification and implementation identity

Self-check ran with Python 3.14.4 / NumPy 2.5.3 and **zero model loads, zero image
arrays, zero inference**: status `R3B_PREP_SELF_CHECK_PASS_NO_MODEL_NO_IMAGE_INFERENCE`,
wall 0.20 s, maximum RSS 37,408 KiB. Synthetic checks passed for the frozen blank
array, `np.roll(257,131)` shuffle, every-fourth-by-centroid deletion selection,
fail-closed deletion/insertion on unresolved D09 parameters, absence of
torch/tensorflow/h5py imports, and absent final outputs.

| Preparation artifact | SHA-256 |
|---|---|
| `scripts/research/s4_r3b.py` | `f9a979516b0c9020373044087f06896d7547233075cc1ae91cc4db6e5227a46c` |
| `docs/research/s4/reverse/r3b/self_check_20261210.log` | `ee034f9a7824ea9e2b2f82d3848cb4e4a8f6601a4d9564fbd6dd035b6ab7b239` |

`--execute` verifies the rule and every input hash, then refuses with
`EXECUTION_NOT_AUTHORIZED`; it contains no inference implementation. No result,
quality claim, promotion, or execution occurred.
