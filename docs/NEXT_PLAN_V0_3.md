# Next plan v0.3 — strengthen the forward model + pathologist multi-agent review

Date: 2026-11-14
Status: **PARTLY SUPERSEDED by M0 (2026-11-17).** The +94.3% figure and the 0.166
threshold below are pre-M0 single-arm numbers. Use `docs/research/CONTROL_MATRIX.md`
and gate v2 (micro F1 >= 0.3256) for M1. Other content remains background.
Supersedes: the “next actions” tail of `docs/MODEL_IMPROVEMENT_WORKPLAN.md`
Canonical state: `docs/LIVE_STATE.md`, `docs/progress.json`, `docs/TRACKER.md`

---

## 0. Executive summary

The product thesis is unchanged: **one validated bidirectional H&E↔DAPI workflow,
two direction-specific generators, independent gates.** H&E→DAPI is the
quantitative anchor; DAPI→H&E is a first-class but **H&E-like visualization**
direction.

**2026-11-14 16:55 update:** the data-vs-training audit found val GT
misregistration as the first-order defect. Per-patch registered val was built and
e12 re-evaluated with StarDist: micro F1 **0.1550→0.3011** (+94.3%), density
0.8706, count 0.3164, split 0.0776, merge 0.0802. F1/p99 pass; the other four
miss narrowly. Data repair (M4) is **done**; the remaining gap is object-level.
See `docs/research/DATA_VS_TRAINING_BOTTLENECK.md`.

Current evidence (original 2026-11-13, before data repair):

| Item | Value | Meaning |
|---|---|---|
| Legacy forward epoch200 | micro F1 **0.1328**, count err 0.268, density r 0.787 | current default |
| Best forward experiment (F1 e12) | micro F1 **0.1550** (+16.7%), count 0.271, density 0.872, split 0.097, merge 0.092 | **DO_NOT_PROMOTE** |
| Forward gate | F1 ≥0.166, density ≥0.90, count ≤0.30, split/merge not worse than legacy, p99 ≤80 | not met |
| Reverse Stage 2.5b e20 | val630 SSIM 0.4672, location F1 ~0.52 | experimental, not release quality |
| Validation | val630 + CIs + object proxy + OOD done | **test945 still untouched**; pathologist review pending |
| Program | ~62% | Phase 0 automated items done; human gate open |

Two tracks now run in parallel because they de-risk each other:

1. **Track M — model strengthening (GPU, small and pre-registered).**
   Fix the actual failure: nucleus instance separation/merge control, not just
   more epochs. First experiment injects a **soft H&E nuclei probability map** as
   an input prior (segmentation-before-staining), which is the cheapest change
   with direct literature support. Centre/boundary supervision is the second arm.
2. **Track P — pathologist multi-agent review (no GPU).**
   Build a protocol-faithful, blinded, multi-reader review harness. LLM agents
   handle logistics, independent pre-reads, disagreement mining, consensus
   bookkeeping, statistics, and process audit. **Real pathologists remain the
   only reference standard.** The harness is fail-closed until the protocol is
   approved and reader identities/roles are registered.

**Sequence:** freeze protocol + dry-run harness → build soft-prior data →
launch M1 (≈2–3 T4h) → pilot reader study → M2 only if M1 is partial → full
MRMC reader study → release decision. No test945 read and no promotion until the
human gate and directional gates pass.

---

## 1. Track M — strengthen the undertrained forward model

### 1.1 Diagnosis from the evidence

- The model is **not simply undertrained**: 16 epochs improved strict F1 from
  0.140 (e1) to 0.155 (e12), then regressed by e16. More epochs alone is not the
  lever.
- The failure moved to **object separation**: e12 split 0.097 / merge 0.092 vs
  legacy 0.0737 / 0.0759, while count error passed and pixel metrics were
  stable. Dense fields merge; sparse fields over-predict.
- A2 showed the H&E StarDist prior is strong in isolation (F1 0.2013, density
  r 0.967), but **loss-only distillation failed** (`he_nuclei` loss rose and
  object F1 stayed flat). The prior must be an **input/conditioning signal**, not
  only a late loss term.
- A3 showed instance supervision helps boundaries but can worsen count
  calibration and over-split. The next arm must bound both failure directions.
- maxpmx is OOD: F1 0.0478 legacy / 0.0256 F1-e12, and the HEMIT gain does not
  transfer. Do not train on it without a grouped split + QC + registration audit.

### 1.2 Experiment matrix (one paid run at a time)

| ID | Hypothesis | Change vs control | Budget | Decision |
|---|---|---|---:|---|
| **M1 / SP1** | A continuous H&E nuclei probability map as an input channel improves instance fidelity more than a loss-only prior | Add 1 soft-prior channel from a frozen StarDist/Cellpose H&E model to the generator input; add variance-preserving local-statistics regularizer; keep A3 prior10+instance5, 16 epochs cosine 2e-5→0, 512 px, seed legacy e200 | ≈2–3 T4h | Pass → candidate; partial → M2 |
| **M2 / CB1** | Centre + boundary + merge-aware supervision fixes splits/merges without destroying count calibration | Add Gaussian centre heatmap + boundary-distance targets and a merge penalty; derive targets from real DAPI StarDist masks (and optionally the H&E prior); 16 epochs cosine | ≈3 T4h | Pass → candidate; fail with M1 → M4 |
| **M3 / CAP1** | If M1/M2 show object gain but still improve at the last epoch, capacity/schedule is the limiter | Extend to 32 epochs or ngf 96 with early stopping and best-checkpoint selection; no architecture zoo | ≤3 T4h | Only with object-progress evidence |
| **M4 / DATA** | If both fail, the limiter is data/labels/registration, not capacity | Misregistration audit, label-noise audit, source-stratified error review, external paired cohort plan | 0 GPU | No more GPU until resolved |

**Control for every arm:** the F1 schedule recipe/checkpoint and legacy e200 on
the same val63/1024 StarDist protocol. Do not compare across different
detectors or crops.

### 1.3 M1 implementation contract

- **Data artifact:** `data/processed/hemit_{train,val}_he_nuclei_soft_512.h5`
  containing continuous `[0,1]` H&E nuclei probability maps aligned to the
  existing 512 px HEMIT patches. Build with the frozen `2D_versatile_he` model
  (or Cellpose) at the low-threshold setting already audited (0.05). Record
  model name/version, threshold, SHA-256, and non-empty rate.
- **Dataset:** optional fifth input channel; inference still accepts 3-channel
  H&E, so the prior is computed on the fly by the same frozen detector. Training
  and inference must use identical preprocessing.
- **Model:** generator input channels 4 (H&E RGB + soft prior) for training; a
  small adapter or first-conv weight expansion preserves the legacy seed where
  possible. If exact seed loading is impossible, record it and treat the arm as
  a fresh warm start, not an exact control.
- **Loss:** existing L1/SSIM/GAN/nuclei Dice/prior/instance terms + a
  variance-preserving local second-order statistics term (match local mean and
  variance between generated and real DAPI). Bound the new term; stop if
  foreground fades.
- **Config/runner:** `configs/hemit_dapi_softprior_512.yaml`,
  `scripts/kaggle/train_softprior_512.py`, code bundle SHA, kernel metadata.
- **Stop rules:** preflight SAFE; stop on OOM/NaN; stop if val object proxy is
  flat for 3 epochs or if mean p99 >80; no test945; keep per-epoch checkpoints.
- **Artifacts:** `docs/softprior/results.json`, per-epoch JSON/JSONL, checkpoint
  dirs, `LIVE_STATE.md` entry, bootstrap CIs.

### 1.4 Promotion gate (unchanged, pre-registered)

Against the matched control at val63/1024 StarDist:

- micro F1 **≥0.166** (≥25% relative over legacy) with grouped CI excluding no gain;
- count error **≤0.30**;
- density r **≥0.90**;
- split and merge **not worse** than legacy (0.0737 / 0.0759);
- mean p99 **≤80**, no blank regression;
- hard Dice non-inferior (≤0.02 absolute below control); L1 ≤5% worse; true SSIM
  ≤0.01 worse;
- blinded in-domain UAT improves nuclear visibility/separability.

Miss any item → **DO_NOT_PROMOTE**. Report it, do not tune thresholds after the
fact. maxpmx is a diagnostic OOD screen only after the HEMIT gate.

### 1.5 What not to do

- No CycleGAN, diffusion, Swin/ViT, or shared-trunk retry.
- No test945 access for any experiment.
- No post-hoc filters promoted as model gains unless pre-registered and applied
  identically to real and synthetic.
- No training on maxpmx without grouped split + QC + registration audit.
- No concurrent Kaggle runs; one experiment at a time.

---

## 2. Track P — pathologist multi-agent review framework

### 2.1 Why this design

The failure mode of medical multi-agent systems is **false consensus**, not just
wrong labels: agents repeat initial views, defer to authority, suppress correct
minorities, and conceal disagreement (MedAgentAudit, 2025). Pathology AI
validation also has established expectations: **MRMC** reader studies with
blinding, washout, and adjudication; **CLAIM 2024**, **TRIPOD+AI**, and
**STARD-AI** reporting; **Delphi** consensus only where objective ground truth is
unavailable; and **hierarchical clustering of raters** rather than simple
majority vote when expert judgments are heterogeneous (Kawamoto, 2025).

Therefore the framework has two layers:

1. **Human layer (authority):** independent pathologist reads, blinded,
   randomized, with washout and adjudication. Human consensus is the reference
   standard.
2. **Agent layer (assistive, auditable):** orchestration, case-pack generation,
   blinding checks, independent LLM pre-reads, disagreement mining, Delphi
   bookkeeping, statistics, and process audit. Agents **cannot** sign off, and
   their outputs are calibrated against humans before any use beyond logistics.

### 2.2 Agent roles and boundaries

| Agent | Job | Cannot do |
|---|---|---|
| Orchestrator | Enforce protocol, stage order, fail-closed checks, audit log | Skip human sign-off or unblind early |
| Case-pack | Build opaque A/B packs, balance assignment, randomize order, seal key | Reveal model identity in the public sheet |
| Blinding/QC | Verify no leakage, duplicate cases, or paired adjacency; enforce washout | Override a leak alarm |
| Reader (LLM) | Optional independent pre-read with evidence refs and abstention | Be the reference standard or final label |
| Consensus | Delphi rounds, distribution summaries, hierarchical clustering, dissent report | Force consensus or majority-only decisions |
| Statistics | Fleiss/Cohen kappa, ICC, paired reader-average effects, bootstrap CIs, subgroups | Change the pre-registered primary endpoint |
| Audit | Detect repetition, authority bias, unsupported claims, contradiction neglect, minority suppression | Silently edit agent outputs |
| Safety | Check PHI, diagnostic-claim language, abstention, intended-use boundaries | Authorize a clinical claim |

**Hard rule:** every agent output carries `evidence_refs`, a confidence, and an
`abstain` option. An agent that cannot cite the case image/region abstains.

### 2.3 Protocol (established-practice sequence)

**P0 — Pre-registration and ethics (no GPU, 1–2 days).**
Freeze objectives, primary/secondary endpoints, case selection, reader
eligibility, blinding, order randomization, washout, adjudication, analysis plan,
and stopping rules. Record protocol version and SHA. Confirm IRB/DUA
determination for public de-identified HEMIT/maxpmx data; no PHI. Pre-register
on OSF (or equivalent) before reader enrollment. **The harness refuses to run a
non-dry-run without an `APPROVED` protocol.**

**P1 — Case pack and pilot (1 week).**
Stratify 24 cases/direction by source group, density tertile, intensity tertile,
and add negative/blank/OOD controls. Randomize real-vs-synthetic A/B and reader
order; seal the key. Give readers only `schedule.csv` (one image per row) and
`scoring_sheet.csv`; the master `cases.csv` stays with the coordinator and
`key.json` is sealed. Pilot with 2–3 pathologists to estimate variance, refine
the rubric, and calibrate the LLM pre-read. The pilot is **not** the release
evidence.

**P2 — Full MRMC reader study (2–3 weeks, scheduling-bound).**
Target 80–120 cases/direction (starting point; confirm with pilot precision),
≥3 readers (target 5), mixed experience, no model-development involvement.
Two reading sessions per reader/case, **≥21-day washout**, randomized modality
order (Latin-square/crossover), independent first read, no model identity, no
paired side-by-side display.

**P3 — Consensus and adjudication (1 week).**
Delphi 2–3 rounds only for items without objective ground truth. Report medians,
IQR, % agreement, and dissent. Use hierarchical clustering of raters for
consensus estimates; do not substitute simple majority vote. Senior adjudication
only for ties; unresolved disagreement stays unresolved and is reported.

**P4 — Analysis and release decision (1 week).**
MRMC-style paired reader-average effects with two-way bootstrap CIs (readers ×
cases), Fleiss/Cohen kappa, ICC(2,1), Bland–Altman for counts, source/density/
intensity subgroups, failure atlas. Report per CLAIM 2024 + TRIPOD+AI/STARD-AI
(checklist mapping in the protocol). Update the model card. Release only if the
directional gates pass; otherwise label the direction unavailable or
forward-only.

### 2.4 Scoring tasks

**Forward (H&E→DAPI):**
nuclear visibility (1–7), separability of touching nuclei (1–7), approximate
count, false/extra nuclei (0–5), artifact severity (1–5), display issue (Y/N),
confidence (1–3), action (accept / amend / reject / escalate), free text.

**Reverse (DAPI→H&E-like):**
nuclear preservation (1–7), tissue/morphology plausibility (1–7), hallucination
taxonomy (invented glands/tumour-like structures, removed nuclei, altered
density, invented stroma/cytoplasm, colour/saturation collapse), artifact
severity, confidence, action, free text. Never ask “is this recovered H&E?”

### 2.5 Statistics

- **Agreement:** Fleiss’ kappa (multi-rater categorical), Cohen’s kappa (two
  raters), ICC(2,1) for ordinal/continuous scores.
- **Effect:** paired real-vs-synthetic reader-average difference with two-way
  bootstrap CI; report effect size, not only p-values.
- **Counts:** Bland–Altman and count error against the real reference.
- **Subgroups:** source group, density, intensity, nucleus-size proxy; report
  hidden stratification.
- **Consensus:** Delphi medians/IQR and cluster-consensus; report minority views.
- **Agent calibration:** Cohen’s kappa, sensitivity/specificity/F1, ECE against
  the human consensus; held-out calibration set; re-calibrate on any
  model/prompt/rubric change. If kappa is low or CIs are wide, agents remain
  logistics-only.

### 2.6 False-consensus and automation-bias controls

- Independent first read before any AI suggestion is revealed.
- No majority-only synthesis; preserve dissent and require evidence refs.
- Anonymized round-2 feedback; no authority ranking in prompts.
- Audit flags for repetition, authority bias, contradiction neglect, and
  minority suppression; report rates.
- Agents abstain on unsupported/OOD cases; abstention is a valid outcome.
- Human override is always available and logged; override quality is audited.
- No agent output enters training or model improvement without a separate
  governed change process.

### 2.7 Deliverables

- Approved protocol + OSF pre-registration.
- Sealed key, public scoring sheets, reader pack, washout schedule.
- Agent audit log (JSONL) with hashes and evidence refs.
- Statistics JSON + consensus report + disagreement/minority report.
- Human-signed scoring sheets and adjudication memo.
- CLAIM/TRIPOD+AI/STARD-AI mapping.
- Model-card addendum and release decision memo.
- Updated `docs/LIVE_STATE.md` / `docs/progress.json` / `docs/TRACKER.md`.

### 2.8 Launch checklist

1. User approves scope, reader recruitment, and any compensation.
2. Ethics/DUA determination recorded.
3. Protocol `status = APPROVED`, signed, SHA recorded.
4. Case pack built, blinding checked, key sealed, washout dates fixed.
5. Readers registered with COI declarations; training/calibration completed.
6. LLM pre-read calibrated on a human-graded subset and held-out check.
7. Dry-run passes; audit log and statistics reproduce on fixtures.
8. Only then enroll readers and open the first session.

---

## 3. Sequence, budget, and decision forks

| Week | Track M | Track P | GPU |
|---|---|---|---|
| 0 (now) | Freeze M1 contract; build soft-prior data | Freeze protocol; dry-run harness | 0 |
| 1 | M1 launch + eval | Recruit readers; pilot pack | 2–3 h |
| 2–3 | M2 only if M1 partial | Pilot reads + rubric calibration | ≤3 h |
| 4–6 | M3 only with evidence | Full MRMC + consensus | ≤3 h |
| 7 | Data audit if needed | Final stats + release memo | 0 |

**Decision forks:**

- M1 passes → forward candidate; proceed to human review + reserved test945.
- M1 partial, M2 passes → forward candidate.
- M1 and M2 fail → M4 data/label audit; no more GPU until resolved.
- Forward passes, reverse fails → ship/label forward-only; do not claim
  bidirectional.
- Reverse passes, forward fails → do not release; forward is the anchor.
- Both pass → bidirectional release candidate; manual production approval stays
  with the user per `AGENTS.md`.
- Agents disagree with humans → humans win; recalibrate or retire the agent
  layer.

**Hard constraints:** no test945 before the human gate; no production promotion;
one paid experiment at a time; host preflight SAFE before any launch/pull; no
clinical/diagnostic claim.

---

## 4. References

- Obuchowski NA, Bullen JA. Multireader Diagnostic Accuracy Imaging Studies:
  Fundamentals of Design and Analysis. Radiology. 2022.
  https://doi.org/10.1148/radiol.211593
- Collins GS, et al. TRIPOD+AI statement. BMJ. 2024.
  https://doi.org/10.1136/bmj-2023-078378
- Sounderajah V, et al. The STARD-AI reporting guideline. Nature Medicine. 2025.
  https://doi.org/10.1038/s41591-025-03953-8
- Mongan J, et al. Checklist for Artificial Intelligence in Medical Imaging
  (CLAIM): 2024 Update. Radiology: AI. 2024.
  https://doi.org/10.1148/ryai.240300
- Pantanowitz J, et al. How does AI perform compared to human expert panels in
  medical Delphi studies? A pilot study through the lens of pathology. 2026.
  https://pmc.ncbi.nlm.nih.gov/articles/PMC13185839/
- Kawamoto M. More Experts, Less Accuracy? Optimizing Ground Truth Consensus
  for Pathology AI. Laboratory Investigation. 2025.
  https://www.laboratoryinvestigation.org/article/S0023-6837(25)01555-7/pdf
- Zhu Y, et al. Auditing medical multi-agent AI reveals risks of false
  consensus (MedAgentAudit). arXiv:2510.10185. 2025.
  https://arxiv.org/abs/2510.10185
- Lu X, et al. Agentic systems in computational pathology: architectures,
  evidence, and translational challenges. 2026.
  https://pmc.ncbi.nlm.nih.gov/articles/PMC13525681/
- Ghezloo F, et al. PathFinder: A Multi-Modal Multi-Agent System for Medical
  Diagnostic Decision-Making Applied to Histopathology. 2025.
  https://pathfinder-dx.github.io/
- Shao C, et al. MSCF-Net: unified multi-scale feature disentanglement for
  co-registered nucleus segmentation and virtual staining. 2026.
  https://doi.org/10.3389/fcell.2026.1818305
- “Segmentation-before-Staining Improves Structural Fidelity in Virtual
  IHC-to-Multiplex IF Translation.” arXiv:2603.16160.
  https://arxiv.org/html/2603.16160
- Bian C, et al. HEMIT. arXiv:2403.18501. 2024.
  https://arxiv.org/abs/2403.18501
