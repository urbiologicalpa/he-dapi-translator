# Blank pathologist-lead evidence and interview scorecard

**HUMAN USE ONLY.** Agents may maintain this blank template but must not score,
rank, select, or reject a real candidate. Store completed forms in the owner's
restricted recruitment system, not in Git, chat, OSF, or sprint logs.

Candidate code (not name): `[CANDIDATE_CODE]`  
Human reviewer 1 / date UTC: `[REVIEWER_1 / DATE]`  
Human reviewer 2 / date UTC: `[REVIEWER_2 / DATE]`  
Evidence review date / version: `[DATE / CV_OR_PUBLIC_EVIDENCE_VERSION]`  
Restricted evidence folder/reference: `[CONTROLLED_LOCATION]`

## A. Hard gates — all must pass before numerical scoring

| Gate | Evidence required | Pass / hold / fail | Human verifier/date |
|---|---|---|---|
| AP/histopathology qualification | Board-certified AP or AP/CP, or recognized equivalent specialist qualification; issuer/institution verification; good standing | `[ ]` | `[ ]` |
| Experienced independent practice | Recommended >=5 years post-training or equivalent senior independent record; actual duties verified, not inferred from title | `[ ]` | `[ ]` |
| Both image modalities | H&E and DAPI/comparable nuclear-IF interpretation, including artifacts and blank/non-nuclear controls | `[ ]` | `[ ]` |
| Computational/virtual-staining experience | Verifiable digital/computational pathology role, preferably virtual-staining scoring/reference review | `[ ]` | `[ ]` |
| Independence | No model development, training-data curation, checkpoint/threshold selection, or study prompt design for this project | `[ ]` | `[ ]` |
| COI | Signed declaration; human owner accept/manage/exclude decision documented before appointment | `[ ]` | `[ ]` |
| Availability | Protocol review plus, if reading, two sessions >=21 full days apart and expected 4–6-month study window | `[ ]` | `[ ]` |
| Governance/security | Accepts blinding, independent first read, no PHI, sealed key, dissent, no test945, and no clinical/release claims | `[ ]` | `[ ]` |
| Institutional permission | Employer/institution permission and contracting route confirmed where applicable | `[ ]` | `[ ]` |

**Hard-gate outcome:** `[PROCEED / HOLD FOR EVIDENCE / DO NOT PROCEED]`  
Reason and controlled evidence reference: `[TEXT]`

A material COI not automatically barred by the protocol is not scored away: the
human protocol owner must issue a documented adjudication. A scientist without
the required pathologist qualification cannot sign as human pathologist lead.

## B. Evidence-of-experience rubric — 70 points

Use only verified CV entries, issuer/institutional confirmation, public work plus
candidate's exact-role statement, and consented references. Do not request or
accept patient-identifiable examples. Publication count alone earns no points.

### B1. Anatomic pathology/histopathology depth — 0–15

- **0:** qualification unverified or no independent AP/histopathology work.
- **8:** certified/equivalent with independent AP work but limited senior review
  scope or relevant experience still incomplete.
- **12:** certified/equivalent, approximately >=3 years substantial independent
  practice/research, relevant nuclear morphology experience verified.
- **15:** recommended target met (approximately >=5 years or equivalent) plus
  senior independent review, mentoring, panel, or relevant domain leadership.

Score: `[__/15]`  
Evidence and exact role: `[TEXT]`

### B2. H&E and nuclear fluorescence/digital-image competence — 0–10

- **0:** cannot demonstrate both modalities.
- **5:** basic H&E and nuclear-IF interpretation; limited digital artifact review.
- **8:** regular digital H&E and DAPI/comparable IF review, including touching
  nuclei, density/count, false nuclei, focus/intensity/display failures, blanks.
- **10:** extensive independently verified evaluation across difficult density,
  intensity, blank/non-nuclear, and OOD/image-quality conditions.

Score: `[__/10]`  
Evidence and exact role: `[TEXT]`

### B3. Computational pathology and virtual-staining review — 0–20

- **0:** no verifiable relevant work.
- **8:** digital pathology/WSI or AI evaluation exposure, but no direct virtual-
  staining review.
- **12:** direct pathologist review/scoring of virtual-stained output or closely
  equivalent stain-translation validation; exact role confirmed.
- **16:** repeated virtual-staining reference/reader work with artifact,
  hallucination, nuclear fidelity, and external/OOD assessment.
- **20:** senior/design/lead role in rigorous multi-reader virtual-staining or
  directly comparable validation, including failure analysis and reporting.

Score: `[__/20]` (selection requires >=12)  
Public identifier/URL, candidate contribution, reference confirmation: `[TEXT]`

### B4. Human reader-study/reference-standard methods — 0–15

- **0:** none.
- **6:** participated in a reader/scoring study but cannot explain design controls.
- **9:** blinded/multi-reader experience; understands independent first read,
  washout, agreement, dissent, and reference-standard limitations.
- **12:** designed or led crossover/MRMC-like work and can discuss non-inferiority,
  ICC/kappa, paired effects, CIs, and missing reader data.
- **15:** senior protocol/analysis/reporting leadership across these elements,
  with appropriate statistician collaboration and preserved disagreement.

Score: `[__/15]` (selection requires >=9)  
Evidence and exact role: `[TEXT]`

### B5. Protocol leadership, governance, and reporting — 0–10

- **0:** no relevant evidence.
- **4:** contributed to protocol, ethics/DUA, reader training, or study report.
- **7:** led protocol/rubric/training and understands CLAIM 2024, TRIPOD+AI,
  STARD-AI, OSF freeze/amendment, no-PHI, and fail-closed incidents.
- **10:** demonstrated senior multi-party protocol governance, transparent
  amendments/deviations, audit/dissent reporting, and balanced claim language.

Score: `[__/10]`  
Evidence and exact role: `[TEXT]`

**Evidence subtotal:** `[__/70]` (recommended minimum 48; AP >=12/15)

## C. Structured interview — 30 points, 45–60 minutes

Both human interviewers ask the same core questions and score independently.
Use only a public/non-study hypothetical image exercise; do not expose study
images, model/checkpoint identity, agent prompts, source mapping, or keys.

### C1. Virtual-staining case reasoning — 0–10

Prompt: “A synthetic DAPI field is visually plausible but touching nuclei are
merged and some faint nuclei disappear; a reverse H&E-like field looks realistic
but contains invented gland-like structures. How would you score, reference, and
report these without making a diagnostic claim?”

Look for: direction-specific endpoints; real-reference comparison; false/missing
nuclei and separability; hallucination taxonomy; blank/OOD controls; abstention/
escalation; no ‘recovered H&E’; subgroup/failure-atlas thinking.

- 0–2 unsafe/superficial; 3–5 basic visual plausibility only; 6–8 sound reference
  and failure analysis; 9–10 rigorous, direction-specific, uncertainty-aware.

Score: `[__/10]` Notes: `[TEXT]`

### C2. Blinding, washout, independence, and incident response — 0–8

Prompt: “Walk through A/B randomization, independent first read, two sessions,
sealed keys, and response to a filename leak or a reader who wants session 2 after
14 days.”

Required: no model identity/paired side-by-side/other scores/AI suggestion before
lock; session 2 >=21 full days after actual session 1 end; fail-closed stop and
rebuild/log where required; human-only unblind after score lock.

- 0–2 accepts a critical violation; 3–5 partial; 6–7 complete; 8 exact plus
  practical incident leadership. Selection requires >=6.

Score: `[__/8]` Notes: `[TEXT]`

### C3. Endpoints, margins, gates, and analysis — 0–5

Prompt: “What must be frozen before OSF/unblinding, how would you handle low ICC,
and what would you do about the protocol's stale forward-gate numbers?”

Required: human margin/gate decision before registration; no post-hoc gate change;
paired reader-average effects/two-way bootstrap; agreement/missing-data/subgroup
reporting; pilot is not release evidence; model gate v2 contradiction must be
resolved explicitly, not silently.

Score: `[__/5]` Notes: `[TEXT]`

### C4. Consensus and dissent — 0–3

Prompt: “Three readers disagree and no objective truth exists for one subjective
item. What happens?”

Required: independent scores first; anonymized Delphi only for subjective items;
hierarchical clustering rather than simple majority; senior tie-break only;
minority/unresolved views preserved; no authority/AI forcing.

Score: `[__/3]` Notes: `[TEXT]`

### C5. Training and communication — 0–2

Prompt: “How would you train mixed-experience readers while avoiding anchor bias
and automation bias?”

Look for: non-study cases, explicit anchors/abstention, display/fatigue checks,
security quiz, discrepancy discussion without forcing agreement, separate agent
calibration.

Score: `[__/2]` Notes: `[TEXT]`

### C6. Availability and execution — 0–2

Confirm exact protocol-review dates, training windows, two-session availability,
response time, institutional/contract constraints, and backup notice period. Do
not score protected personal characteristics or willingness to work excessive
hours.

Score: `[__/2]` Notes: `[TEXT]`

**Interview subtotal:** `[__/30]`  
**Total:** `[evidence __/70 + interview __/30 = __/100]`

## D. Human selection recommendation

Recommended rubric rule (owner may tighten before reviewing candidates, not relax
retroactively): total >=80, evidence >=48, AP >=12/15, virtual-staining >=12/20,
reader methods >=9/15, blinding/independence >=6/8, every hard gate passed, and no
critical red flag. Two humans review discrepancies; owner makes final decision.

| Check | Reviewer 1 | Reviewer 2 | Owner resolution |
|---|---|---|---|
| Threshold/domain minima met | `[ ]` | `[ ]` | `[ ]` |
| Credential + exact-role references complete | `[ ]` | `[ ]` | `[ ]` |
| COI adjudication acceptable | `[ ]` | `[ ]` | `[ ]` |
| No critical red flag | `[ ]` | `[ ]` | `[ ]` |
| Availability and contracting feasible | `[ ]` | `[ ]` | `[ ]` |

Critical red flags: falsified/unverifiable credentials; hidden model involvement;
recommendation to use agents as reference standard; willingness to shorten washout,
unblind early, tune after results, suppress dissent, exclude adverse cases, or make
clinical claims; refusal of no-PHI/security requirements.

Recommendation: `[SELECT / RESERVE / HOLD / DO NOT SELECT]`  
Human rationale and dissent (if interviewers differ): `[TEXT]`  
Human owner decision/date UTC: `[HUMAN_NAME_IN_CONTROLLED_RECORD / DATE]`  
Reference-check locations (restricted): `[TEXT]`

This completed form is not H1 approval and does not enroll the candidate as a
reader. Contracting, OSF, protocol closure, and both H1 signatures remain separate.
