# Sprint 05 decision memo — next-step options after R1-B, R3A, and D-A-R

Task: **S5-004 (research-lead)**  
Date: 2026-12-10 UTC  
Status: **PLANNING ONLY — no GPU launch, no inference, no Kaggle, no network, no
`test945`, no claim edit, no data/log mutation, no commit.**  
Inputs: committed artifacts only. This memo does not authorize an experiment; it
ranks options for the program manager and human owner.

## 0. Authorization and scope statement

**No GPU launch is authorized by this memo.** It also does not authorize CPU
model loading, image inference, R3B execution, R5 execution, reader enrollment,
test945 access, promotion, publication, or production deployment. Any later
execution needs its own frozen rule, fresh dated owner authorization, SAFE host
preflight, resource window, and immutable outputs.

**H1, H4, and H5 remain pending.** The review protocol is DRAFT, test945 is
sealed, and no promotion/public-release decision exists. `docs/CLAIMS.md` C0/C1/C3
remain `PARTIAL`; no claim may move from this memo.

Budget reality: Stage 3 use is **4.36/9 T4h**, leaving **4.64 T4h**. The current
single-arm discretionary envelope is **≤1.50 T4h** and the reserve floor is
**≥3.14 T4h**. No option below asks for T4h.

## 1. Decisive evidence snapshot

| Artifact | Committed finding | Decision impact |
|---|---|---|
| `docs/research/s4/reverse/r1b/r1b_20261207.json` (SHA-256 `71451147…faf8`) | Selected generator/container identity **EQUAL**; direct val630/512 **FID 177.873841**, **LPIPS 0.458424**; `n=630`, no nulls; quality field explicitly `NOT_ASSESSED_MEASUREMENT_ONLY` | Perceptual provenance is now measured, but it is **not** a quality pass and cannot waive color, nuclear, hallucination, or human evidence |
| `docs/research/s4/reverse/r3a/R3A_RESULT.md` (SHA-256 `fdd8dbc3…ab3f`) | **0/63** raw cached val1024 selected-generator predictions; `CACHE_INCOMPLETE` / **DO_NOT_PROMOTE**; P0.5 reproduced exactly (micro location precision 0.9911, recall 0.3434, F1 0.5101); 0/63 automated flags, but “zero flags are not zero hallucination” | Reverse failure atlas is localization-only. Raw-image color/deconvolution/blur/texture/human fields remain **NOT_ASSESSABLE**. R3A cannot be resumed or supplemented |
| `docs/research/s4/reverse/r2/R2_RESULT.md` (SHA-256 `e08fc469…5676`) | Preprocessing parity **PASS**; grayscale/RGB-blue equivalence and luma-discordance detection | Channel contract is correct; this is correctness only, not model quality |
| `docs/research/s4/forward/dar/DAR_RESULT.md` (SHA-256 `4805a5c0…d509`) | **INCONCLUSIVE** interrupted technical stop at **9/63** rows; cause unknown; no aggregate control/oracle result; branch **closed**, no resume | Forward decoder hypothesis H-A remains unresolved; D-A-R cannot be rerun under the same rule |
| `docs/research/CONTROL_MATRIX.md` (SHA-256 `5f29d4e8…cfba3`) | Registered val1024/StarDist gate v2: F1 target 0.3256; legacy e200 F1 0.2605; F1-e12 0.3011; Stage2.5b e17 0.1863; all `DO_NOT_PROMOTE` | Forward reference protocol and gate are fixed; no new arm passes admission |
| `docs/research/M2B_RESULT.md` (`c9d5ddf4…16f5`) / `M2C_RESULT.md` (`64084ba4…f057`) | M2b and M2c every epoch `DO_NOT_PROMOTE`; count/split/merge trade-off; M2c mechanism unsupported | No capacity, schedule, or count-loss arm is justified by existing trends |
| `docs/research/s4/research/HYPOTHESIS_MATRIX.md` (`4d10da3a…a220`) | H-A only untested route to an F1 increase; D-A-R was the single decisive test; H-B defect supported but intervention effect inconclusive; H-D unsupported | With D-A-R closed, the remaining forward 0-GPU work is confirmatory, not arm-unlocking |
| `docs/research/s4/reverse/REVERSE_BASELINE_AUDIT.md` (`5de96a67…d92b`) | Selected reverse baseline `dapi2he-unet-stage25b-epoch20`, generator SHA `8d275c83…f802c`; val630 L1 0.105361, PSNR 17.60098, SSIM 0.467175, Pearson 0.690555; no complete hallucination/human/OOD evidence | Reverse remains experimental H&E-like visualization, **not** release quality |
| `docs/research/s4/research/REVERSE_QUALITY_QC_GATE_PROPOSAL.md` (`e34105e1…835a`) | Proposed four gates A–D; semantic rule `930e8b7c…7595`; **not owner-frozen**; D01–D20 open; unset thresholds remain `UNKNOWN`, not zero, not passed | Reverse promotion assessment is blocked until the owner/pathologist freezes the rule |
| `docs/research/s4/reverse/r3b/PREP.md` (`351cb1d5…cb2`) | R3B paired counterfactual battery prepared; skeleton self-check PASS; execution **NOT authorized**; D09 ring/insertion/mask rules unfrozen; rule SHA `6c9d861e…281e` | R3B is the closest prepared reverse diagnostic, but needs a human freeze and CPU inference window |
| `docs/program/SPRINT-04_PLAN.md` (`0b2cd907…2b4`) | Both directions have independent gates; no GPU arm selected; 4.64 T4h remain; H1/H4/H5 pending | Confirms the program-level stop/no-spend posture |

The decisive conclusion is not “another architecture is due.” It is: **the
forward route has no admitted arm, the reverse route has no frozen numeric gate,
and the remaining evidence gaps are failure/hallucination/OOD/human evidence and
product correctness.** Those are 0-T4h questions, but several require human
freeze or a CPU inference window.

## 2. Binding rules for every option

1. **One changed variable per experiment.** No checkpoint, seed, threshold, crop,
   detector, or registration shopping after results.
2. **Forward object protocol is registered val1024 + StarDist on the same 63
   patches** (`0,10,…,620`), gate v2 SHA-256
   `15497d67aaf61d6e96f301cb27592eaf9af519fb897cbf087fb9052662ba2702`.
   Never compare across detectors, crops, or registration states.
3. **Reverse protocols stay separate:** PX512 (val512/630), OBJ512 (val512/63),
   OBJ1024 (unregistered val1024/63), R3B (val512/63 paired), and R5. No
   cross-resolution/crop/registration/detector comparison is confirmatory.
4. **`maxpmx` is an OOD diagnostic only.** It never sets a threshold, an accuracy
   benchmark, or an external-generalization claim.
5. **Pre-register hypothesis, control, gate hash, budget, stop rules, and
   sealed-test policy before a run.** A technical failure is not a scientific
   negative and cannot be relabeled as one.
6. **Sealed test:** `test945` is not read; H4 is required for any read; no tuning
   after a sealed result. The existing human blind key remains sealed.
7. **Claims:** no “first,” “SOTA,” “clinical-grade,” “recovered H&E,” or
   external-cohort generalization. Reverse output is H&E-like visualization only.

## 3. Ranked next-step options

| Rank | Option | Additional T4h | Executable now? | Main blocker | Decision value |
|---:|---|---:|---|---|---|
| **1** | **Reverse hallucination/quality: R3B, then R5** | **0.00** | No | Owner freeze of D01–D20 (esp. D09) + fresh CPU inference window | Highest: addresses the largest named reverse evidence gap with a prepared, fixed battery |
| **2** | **Stop-and-report / decision-ready closure** | **0.00** | Yes | Owner acceptance of stop; H1/H4/H5 stay pending | Correct default if the human freeze/window is not granted; prevents claim creep and unproductive spend |
| **3** | **Forward object fidelity: D-B target-feasibility audit** | **0.00** | Yes (read-only, no model load) | No forward arm admission; D-A-R closed | Low: confirmatory only; cannot predict a full-gate crossing or unlock a GPU arm |

### Rank 1 — Reverse hallucination/quality (R3B, then R5)

**Hypothesis.** H-R1/H-R3: the selected reverse generator preserves
input-supported structures less reliably than it generates unsupported but
plausible structures. Known input edits should produce differential invention,
omission, persistence, and displacement, while fixed QC should abstain without
pixels on structurally invalid inputs.

**Decisive 0-GPU test.** The frozen **R3B paired counterfactual battery** on the
unregistered val512 stride-10 63 rows, same P0.3 detector settings, selected
generator SHA `8d275c83bef894f431ade2c149dc43473c6dd9d2548c2eb4b1268a7f7dff802c`,
H5 SHA `b2b7a382890a66c5e85f5a012d50b02850af14e6ea77c21346e697259ba8d201`.
Four independent one-input-change arms against unperturbed DAPI on identical
pixels: **blank** on the seven existing negative controls, **deletion** (every
fourth frozen DAPI instance, surrounding-ring median fill), **insertion** (frozen
deterministic instance to the non-overlapping 32-px-grid location maximizing
distance), and **shuffle** (`np.roll(257,131)`). R5 follows only after R3B and
only with owner-frozen QC thresholds.

**Minimal pre-registration outline.**
- *Control:* unperturbed DAPI output on identical pixels; unchanged-region
  controls retained per arm.
- *Change:* exactly one perturbation per arm; arms are never pooled or selected
  after review.
- *Gate:* existing R3B rule SHA-256
  `6c9d861ecd1249eb778dc0ae64a3a025610bb316fa6b21ed45d30710a238281e`;
  completeness of paired counts/rates/grouped CIs and unchanged-region controls.
  With D01–D20 unfrozen, the verdict default is **DO_NOT_PROMOTE**; technical
  completeness is not quality success. R5 rule SHA-256
  `a85a6041aeac2138854aa56fb854bf0e46d9993fddd9611a18e7165b9b898f5d`;
  typed no-pixel abstention for structurally invalid inputs, frozen calibration
  before OOD unblinding, `maxpmx` OOD-only.
- *Budget:* **0 T4h**; R3B CPU ≤1 GiB job-tree RSS and ≤12 h; R5 ≤1 GiB and ≤4 h;
  one fixed battery or technical stop. No GPU/Kaggle/network/test945.
- *Stop:* no fresh owner inference window; any D09/D01–D20 value unfrozen; hash
  mismatch; missing/foreign perturbation map; unpaired pixels; missing
  unchanged-region control; missing row/arm/denominator; cross-arm pooling;
  resource/wall breach; any altered retry.
- *Sealed policy:* `test945` sealed; blind key sealed; no human scoring.

**Estimated T4h.** **0.00** (CPU wall/RSS still real costs). No charge against
the 4.64 T4h balance.

**Required human gate.** Owner/pathologist freeze of D01–D20, especially **D09**
(ring inner/outer radius, insertion referent, edited/unchanged masks, row/rubric
rules), a new dated frozen rule/hash, a fresh explicit **CPU inference window**,
and SAFE preflight. H1 is not required for R3B itself; H1 is required for Gate C
(human review). H4/H5 remain pending and are not touched.

**Expected falsification.** If all four arms show no paired difference beyond
frozen noise, or if deletion/insertion fail to change the output in the expected
direction, H-R1/H-R3 are not supported as measured. If edited-region structure
persists after deletion, or appears after insertion/blank, that is a local
review flag, **not** a population hallucination rate. A technically complete
battery still cannot establish zero hallucination or a promotion.

**Why it is or is not justified now.** It is the **best-justified scientific next
step** because it is already prepared, is 0 T4h, and directly targets the largest
open reverse evidence gap (G3/A4 failure and hallucination audit). It is **not
executable today** because D09/D01–D20 are unfrozen and no inference window has
been granted. The blocker is a human freeze, not a missing model or budget.

### Rank 2 — Stop-and-report / decision-ready closure

**Hypothesis.** No further evidence can change the program decision until the
human gates and frozen rules exist. The decision-relevant conclusion is the
current one: forward `DO_NOT_PROMOTE` with legacy e200 as a non-promoted
control/default; reverse `NOT_ASSESSED`/`DO_NOT_PROMOTE` with an experimental
H&E-like baseline. Additional GPU spend would be arm roulette.

**Decisive 0-GPU test.** None. The only remaining work is read-only
reconciliation already assigned to S5-003 (claims/model card/registry) and
S5-006 (artifact integrity), plus this memo. No new model load or image read.

**Minimal pre-registration outline.**
- *Control:* current committed evidence set and hashes.
- *Change:* none.
- *Gate:* no new gate; report must cite existing artifact SHAs and keep
  C0/C1/C3 `PARTIAL`.
- *Budget:* **0 T4h**, no CPU model load.
- *Stop:* any new frozen rule, owner authorization, or complete directional
  prediction supersedes the stop; otherwise close.
- *Sealed policy:* `test945` sealed; no promotion.

**Estimated T4h.** **0.00**.

**Required human gate.** Owner accepts the stop/decision-ready posture. H1, H4,
and H5 remain pending; no release is implied. Production stays manual.

**Expected falsification.** A new owner-frozen reverse gate, a complete
forward/reverse directional prediction, or a new admissible arm would supersede
this option. Until then, stopping is the correct default rather than a failure.

**Why it is or is not justified now.** It is **justified now as the default** if
the owner will not freeze D01–D20 or grant a CPU inference window. It is not a
science advance and leaves the reverse hallucination gap open, so it ranks behind
R3B when that gate can be cleared.

### Rank 3 — Forward object fidelity (D-B target-feasibility audit; no GPU arm)

**Hypothesis.** H-B: a training-target/eval-GT geometry mismatch still
contributes to the forward object failure. A read-only target-feasibility audit
can confirm or falsify whether the frozen target pipeline is compatible with the
frozen eval labels. D-A-R (H-A) is closed and cannot be resumed, so no decoder
oracle rerun is proposed.

**Decisive 0-GPU test.** **D-B frozen target-feasibility audit** on the
registered val1024 protocol, same 63 patches, fixed M2-CAL e5 checkpoint SHA
`0d0d5e81bb712bf3d9d07e9325a0680789916f6b5b75520e461bf3f63af4a82b`, H5 SHA
`2f339c4cf2d17d3bd349492acd6bbd719a353a293191f15e93cd341cf762443a`, eval63
prior SHA `0f44524c74dbf88d5c0db65aab0d5285b05d1d21e9003f2cb0e6d33758d7b6eb`,
StarDist `2D_versatile_fluo` defaults, Hungarian IoU ≥0.5. **No model load and no
image inference** in the target-feasibility audit itself; the prior/cache paths
must be confirmed before any later use.

**Minimal pre-registration outline.**
- *Control:* frozen target pipeline; the only change is the feasibility summary.
- *Readouts:* target-vs-GT object counts, foreground mass, centre/boundary
  geometry, per-stratum denominators. No aggregate promotion gate.
- *Gate:* correctness/feasibility only; it cannot predict a full-gate crossing.
  A new rule hash must be frozen before execution; none exists today.
- *Budget:* **0 T4h**; ≤512 MiB; ≤2 h; no model load. If any step would load a
  model or run inference, that is a **new** CPU-window decision, not this audit.
- *Stop:* any hash/protocol mismatch, missing denominator, resource breach, or
  attempt to convert feasibility into an arm justification.
- *Sealed policy:* `test945` sealed.

**Estimated T4h.** **0.00**.

**Required human gate.** No H1/H4/H5 for the read-only audit, but SAFE host
clearance is required. Any forward GPU arm still needs the failed arm-admission
rule `5847b7b8820912a5cf7cb099223c90872c2d9d81629622b56387cb171e22ae68`
(complete directional prediction for every gate-v2 item, H8/owner approval,
SAFE preflight, ≤1.5 T4h, ≥3.14 T4h reserve). That admission is **not met**.

**Expected falsification.** If the frozen targets are already geometrically
compatible with eval GT, H-B is weakened as a lever and no target rebuild is
justified. If they are incompatible, that only motivates a new pre-registration
with a full directional prediction; it does **not** justify a launch. D-B cannot
cross gate v2 and cannot reopen D-A-R.

**Why it is or is not justified now.** It is cheap and authorization-light, but
it is **confirmatory only**. D-A-R closed without a scientific result, no forward
arm meets admission, and D-B cannot change that. It ranks last because its
information cannot unlock a decision; running it is optional bookkeeping, not a
priority.

## 4. Ranking rationale and budget ask

- No forward or reverse **GPU arm** meets its admission rule. The forward route
  has no full-gate directional prediction and D-A-R is closed. The reverse route
  has no owner-frozen numeric gate and no full-gate directional prediction.
- Every recommended action is **0 T4h**. The 4.64 T4h balance stays untouched;
  no cap change, no Scenario B/C selection, no hidden CPU/cloud cost.
- CPU wall/RSS are still real constraints: R3B ≤1 GiB/≤12 h, R5 ≤1 GiB/≤4 h,
  D-B ≤512 MiB/≤2 h. The host preflight and one-heavy-job rule still apply.
- If the owner later wants a GPU arm, the current envelope is ≤1.50 T4h with
  ≥3.14 T4h reserve, but **no arm is admissible today**; a budget increase is not
  a scientific justification.

**Budget ask: 0.00 additional T4h.** The human ask is narrower: freeze D01–D20
(especially D09) and grant a fresh ≤12 h CPU inference window for R3B, plus a
≤4 h window for R5. No GPU window is requested.

## 5. Explicit non-authorizations and pending gates

- **NO GPU launch is authorized by this memo.**
- No CPU model load, image inference, R3B/R5 execution, Kaggle push/pull, network
  write, `test945` read, blind-key access, promotion, publication, or production
  deployment is authorized.
- **H1 pending:** review protocol DRAFT; no signature, enrollment, or human pack.
- **H4 pending:** `test945` sealed; no read authorized.
- **H5 pending:** no promotion, public claim, or release approved.
- **Claims unchanged:** C0/C1/C3 remain `PARTIAL`; reverse output remains
  experimental H&E-like visualization, not recovered H&E.
- **`maxpmx` remains OOD-diagnostic only.**

## 6. Handoff

**What changed.** R1-B completed the selected-generator identity and direct
val630 perceptual measurement; R3A closed as cache-incomplete and did not supply
a raw-image hallucination audit; D-A-R closed as an interrupted technical stop;
the reverse gate proposal and R3B preparation are ready but not owner-frozen or
authorized.

**What it means.** The next binding constraints are human freezes and evidence
completeness, not GPU capacity. The only prepared, high-value 0-T4h scientific
next step is the reverse R3B/R5 path; the correct fallback is stop-and-report;
forward D-B is confirmatory bookkeeping.

**Next decision point.** The owner either (a) freezes D01–D20/D09 and issues a
CPU inference window, which makes R3B the first test, or (b) accepts
stop-and-report and leaves H1/H4/H5 pending. Do not launch a GPU arm, do not read
`test945`, and do not upgrade a claim in either branch.

**Artifact hashes used in this memo.**

| Artifact | SHA-256 |
|---|---|
| `docs/research/s4/reverse/r1b/r1b_20261207.json` | `71451147b9e66e90e7a4149987dac3121955a70e9994c14b33f583f808eefaf8` |
| `docs/research/s4/reverse/r3a/R3A_RESULT.md` | `fdd8dbc3485d7235801001de9b15c78fcf3325d591df070fb25a31c79acaab3f` |
| `docs/research/s4/reverse/r3a/r3a_20261208.json` | `42a634386340a1c0bc0b4b46ac135a980047eefeb2304e0fef9219253432457b` |
| `docs/research/s4/reverse/r3b/PREP.md` | `351cb1d5a541d8fe7da8be7d0120c7fda048dfd5c6482163b48140d35aa23cb2` |
| `scripts/research/s4_r3b.py` | `f9a979516b0c9020373044087f06896d7547233075cc1ae91cc4db6e5227a46c` |
| `docs/research/s4/reverse/r2/R2_RESULT.md` | `e08fc4695bcdb674f62423fa135a171f94135ce211a1d4621515c7a0bfe75676` |
| `docs/research/s4/forward/dar/DAR_RESULT.md` | `4805a5c02265345e220c2da117a43fff79796a4812e452c3b0a30a7eea36d509` |
| `docs/research/s4/research/BIDIRECTIONAL_RESEARCH_PLAN.md` | `86708eea894f538c7da83966b503a8d3fdcc152043cfc98204c524afa28a49f2` |
| `docs/research/s4/research/REVERSE_QUALITY_QC_GATE_PROPOSAL.md` | `e34105e1203a777f83baf315595b0767e67d93fb5cb7bdd4177c6c342b6e835a` |
| `docs/research/s4/reverse/REVERSE_BASELINE_AUDIT.md` | `5de96a67d899c952927d05c1b3d8ac3db08563668db86181890703237933d92b` |
| `docs/research/M2B_RESULT.md` | `c9d5ddf496f22e4bd7e452882bbb2ea28606b22f6335151a0b1431f38e8a16f5` |
| `docs/research/M2C_RESULT.md` | `64084ba40c3c4acd2893ef9b718c2d4f6546f635f7cd32cf8a678ad44509f057` |
| `docs/research/CONTROL_MATRIX.md` | `5f29d4e82a06d9694ae6720b1bece3f1ad84b7bc61397577391e7a76486cfba3` |
| `docs/research/s2_diag/research/HYPOTHESIS_MATRIX.md` | `4d10da3acd031fbc6f2f1d2db745574a3f933e0ba0dc4b5741e5774af0afa220` |
| `docs/program/SPRINT-04_PLAN.md` | `0b2cd90719bf14570f0d0dea8411557731fadcea73f844f247256625584dd2b4` |

<!-- SELF-HASH-BLOCK: the SHA-256 below is computed over this file with this
entire block removed, UTF-8, no trailing newline. This keeps the memo
self-verifying without a stale embedded hash. -->
Memo body SHA-256: `76f82e2471395c8deabf19c1bb0fc92a07377a69f4a1861f714cdfb167aad084`
<!-- END SELF-HASH-BLOCK -->
