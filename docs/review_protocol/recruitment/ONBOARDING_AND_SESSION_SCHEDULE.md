# Pathologist-lead onboarding, reader training, and session schedule

This is a blank operational plan. **No training or enrollment has occurred.**
Before H1, only public/non-study material and synthetic dry-runs are permitted.
Reader enrollment, real training on the approved protocol, real pack creation,
and session scheduling are human-led post-approval actions. Never open a key or
reveal model identity to readers.

## 1. Phase gates

| Phase | Allowed work | Human gate to exit |
|---|---|---|
| Selection/pre-H1 | Public role information, credential/evidence checks, non-study hypothetical interview, COI, contracting, protocol review | Human selects/contracts lead; I1–I12 and OSF closed; both H1 signatures; human sets `APPROVED` |
| Post-H1/pre-enrollment | Human verifies final compensation, ethics/DUA/no-PHI, source permissions, reader eligibility/COI, real-pack plan | Owner enrolls each reader using rater IDs; approved controlled protocol and SHA recorded |
| Pack/training readiness | Real pack built only from frozen selection; `verify_blinding` PASS; image metadata/PHI inspection; sealed key; synthetic/non-study training | Human confirms readers trained, pack/incident checks clear, dry-run evidence acceptable, agent calibrated or logistics-only |
| Sessions | Independent first reads, exact timestamps, breaks/deviations, no model/other-reader/AI feedback | Each session locked; session 2 only after >=21 full days from that reader's session 1 end |
| Lock/unblind/analysis | All scores complete or deviations recorded; scoring files hashed/locked | Human authorizes key opening only after lock; agent analysis/calibration reported separately |

Any missing gate means stop. `DRY_RUN_COMPLETE` or a passing unit test does not
substitute for a human gate.

## 2. Lead onboarding before H1 signature

The contracted lead reviews the DRAFT with the human owner and records requested
changes/decisions transparently. No reader enrollment occurs during this review.

1. **Scope and claims:** both directions; forward nuclear visibility/separability/
   action; reverse nuclear preservation/morphology plausibility/hallucination;
   reverse always H&E-like; pilot not release evidence.
2. **Clinical/image rubric:** touching/faint/false nuclei, approximate counts,
   artifacts/display failures, blank/non-nuclear/OOD controls, reverse invented/
   removed structures, abstention and escalation anchors.
3. **Design:** 24 cases/direction pilot, full-study variance-based N (80–120 cap
   unless human scope decision), source/density/intensity strata, A/B balance,
   no paired side-by-side, independent first read, crossover/Latin-square order.
4. **Human factors:** two sessions, >=21 full days, fatigue cap/breaks, missing
   scores/withdrawal, reader experience mix, secure remote/display conditions.
5. **Analysis:** paired reader-average effect, two-way bootstrap (2000), ICC(2,1),
   Fleiss/Cohen kappa, Bland–Altman counts, subgroups/sign reversals, missing data,
   proposed margins, agent calibration separate from human reference.
6. **Consensus:** Delphi max three rounds only without objective truth; anonymized
   feedback; hierarchical clustering; senior tie-only adjudication; dissent kept.
7. **Open content:** I8 margins, I9 stale model-gate values, I6 determinations,
   reader eligibility/training/COI role, OSF frozen fields and amendment process.

Lead review record (controlled): `[LOCATION/DATE]`  
Issues resolved and unresolved dissent: `[TEXT]`  
Human readiness to proceed to OSF/H1: `[YES / NO / CONDITIONS]`

## 3. Reader training curriculum (human lead, 60–90 minutes)

Use at least six cleared non-study synthetic/public cases spanning both directions,
blank/non-nuclear, difficult density/intensity, artifact, and OOD examples. Keep
these disjoint from pilot cases, agent prompt-development cases, calibration, and
held-out sets. Do not show real/synthetic labels before an independent training
score where calibration is intended.

| Module | Required content | Completion evidence |
|---|---|---|
| Scope/claims | Research-only; no diagnosis; reverse H&E-like; pilot non-release; no test945 | Reader explanation/attestation |
| Forward rubric | Nuclear visibility 1–7, separability 1–7, count estimate, false nuclei 0–5, artifact 1–5, display Y/N, confidence 1–3, action/free text | Completed practice rows |
| Reverse rubric | Nuclear preservation 1–7, morphology plausibility 1–7, hallucination Y/N/type, artifact 1–5, saturation/blank Y/N, confidence/action/free text | Completed practice rows |
| Actions/uncertainty | `accept / amend / reject / escalate / ABSTAIN`; evidence-linked comments; no pressure to infer missing detail | Scenario responses |
| Blinding | Random A/B, no model/checkpoint/prompt identity, no source metadata, no paired side-by-side, no discussion/other scores | 100% safety quiz |
| Independence/agents | Independent first read; no AI suggestion/aggregate feedback before lock; agent output separate and not reference standard | 100% safety quiz |
| Washout/sessions | Actual session-end timestamps; >=21 full days; complementary slot; no rehearsal using study images | Schedule acknowledgment |
| Security/no PHI | Approved device/storage; no downloads/sharing unless authorized; no identifiers in free text/screen share; incident contact | 100% security quiz |
| Display/fatigue | Normalized display/windowing, zoom instructions, breaks, pre-set sitting cap, stop on fatigue/technical failure | Platform/display check |
| Dissent/incidents | No consensus forcing; minority views retained; leak/PHI/COI/withdrawal/technical-deviation routes | Incident scenario response |

### Recommended readiness decision (human lead approves before use)

- 100% on blinding, no-PHI, independent-first-read, sealed-key, and washout quiz;
- all required practice cases/fields completed, including both directions and an
  abstention/escalation example;
- zero critical independence/security/blinding violation after remediation;
- display/platform check passed and availability/timestamps feasible;
- scoring discrepancies discussed against anchors without forcing agreement;
- human lead documents readiness or remediation. No agent readiness sign-off.

Reader code: `[RATER_ID ONLY IN CONTROLLED RECORD]`  
Training cases/version/hash: `[TEXT]`  
Quiz/practice/display result: `[TEXT]`  
Remediation required/completed: `[TEXT]`  
Human lead readiness decision/date: `[READY / NOT READY / DATE]`

## 4. Schedule template — re-base from actual T0 and timestamps

Do not reuse the obsolete absolute dates in the old pilot plan as actual
appointments. **T0 = actual H1 signature date.** Reader recruitment remains
the dominant uncertainty; dates below are planning windows, not permission.

| Milestone | Relative planning window | Owner / evidence |
|---|---|---|
| Post-approval validation + frozen protocol SHA | T0 to T0+3 days | Agent verify allowed; human approved record |
| Ethics/DUA/compensation final confirmation | Before enrollment | Human controlled determination/contract |
| Reader human enrollment + rater IDs | After H1 and prerequisites | Human `readers.csv`; 2–3 pilot readers; full >=3, target 5 |
| Frozen selection/cut points + real pack | T0 to T0+5 days if inputs ready | Coordinator manifest, `pack.json`, key SHA, blinding PASS |
| Training/readiness | After enrollment; allow 1 week | Human readiness records |
| Session 1 | When reader/pack ready; realistic T0+3–8 weeks | Actual `session_1_utc`, slot, deviations |
| Washout | From each reader's actual session 1 **end** | `session_2_utc >= session_1_end_utc + 21×24 hours` |
| Session 2 | Earliest after exact washout; realistic T0+7–12 weeks | Actual `session_2_utc`, slot, deviations |
| Score lock/hash | After last session 2; 1–3 days target | Locked scoring sheet SHA and missing-data/deviation record |
| Human unblind | Only after score lock | Human authorization; key access audit |
| Pilot analysis | After authorized unblind; 1–2 weeks | Stats, disagreement, failure atlas, agent calibration separately |
| Pilot complete | Existing realistic estimate T0+8–13 weeks | Human-reviewed variance/full-N memo |
| Full MRMC/release path | Approximately 4–6 months post-T0 | 80–120/direction, both gates, H5; no pilot shortcut |

Per-reader schedule record (controlled):

| Field | Entry |
|---|---|
| `rater_id` (no name in reader pack) | `[R__]` |
| Human enrollment/eligibility/COI/training references | `[TEXT]` |
| Session 1 slot / scheduled start / actual end UTC | `[TEXT]` |
| Earliest legal session 2 start UTC (computed from actual end) | `[TEXT]` |
| Session 2 slot / actual start/end UTC | `[TEXT]` |
| Washout verification human/date | `[TEXT]` |
| Missed cases, withdrawal, technical/fatigue deviations | `[TEXT]` |
| Score-lock timestamp and scoring-sheet SHA-256 | `[TEXT]` |
| Human unblind authorization timestamp/actor | `[TEXT]` |

Session 2 must not be scheduled earlier to meet a deadline. A reader who cannot
meet washout skips or delays session 2; do not shorten washout or impute silently.

## 5. Blinding, pack, and audit controls

- Reader-facing files are only approved `schedule.csv` and `scoring_sheet.csv`;
  `cases.csv`, `readers.csv`, and `key.json` are coordinator-only. Use the columns
  already generated by `src/review/pack.py`; do not create a competing rubric.
- Copy files with opaque names, strip original filenames and image metadata, and
  inspect pixels/burned-in labels separately. `verify_blinding` checks CSV tokens,
  not every possible image/metadata leak.
- Key SHA goes in `pack.json` and the controlled build record. Key opens only by
  human after all scores are locked and hashed. The CLI's `--unblind` flag is not
  proof of score lock; the process record is required.
- Audit each contact/training/session/deviation/access action with UTC, human
  actor, rater code, payload/file SHA where applicable, and next action. Do not
  record names, emails, PHI, free-text identifiers, or key contents in shared logs.
- Agents abstain when evidence is missing. Any assistive pre-read is calibrated on
  a disjoint human-graded set and held-out check; report kappa, sensitivity,
  specificity, F1, ECE and CIs separately. Kappa <0.4/wide CI/missing evidence =
  logistics-only. Agent output never replaces human reads or forces consensus.

Repository verification basis: `P0_CHECKLIST.md` §§7–8,
`PILOT_PACK_PLAN.md` §§2–5, `src/review/pack.py`,
`src/review/protocol.py`, and `tests/test_review_harness.py`.

## 6. Incident and slippage playbook

| Event | Immediate action | Restart condition |
|---|---|---|
| Lead/reader withdrawal | Pause affected reads; preserve existing locked scores and deviations; human reviews replacement/amendment | Human eligibility/COI/training and any required protocol/OSF/signature update |
| <2 pilot readers / <3 full readers | Do not start/claim the applicable study; continue human recruitment | Minimum human readers met; agents never substitute |
| Blinding/model-identity/paired-adjacency leak | Stop, restrict pack, log incident, rebuild from scratch as protocol requires | Human incident closure + fresh blinding/PHI verification |
| Suspected PHI/provenance/DUA issue | Stop distribution/access and notify human privacy/data owner | Written human clearance; remove/rebuild affected materials |
| Washout <21 full days | Do not conduct/accept session 2; reschedule | Timestamp proof satisfies exact interval |
| Early key access/unblind request | Refuse; preserve key and scores | All scores locked/hashed and explicit human authorization |
| Recruitment/ethics/contract delay | Shift schedule day-for-day; continue only permitted synthetic/blank work | Human gate complete; no gate or qualification relaxation |
| Low agreement/rubric ambiguity | Report; use pilot to refine rubric once under protocol, preserve scores/dissent | Human-approved frozen revision before full study; no effect-driven N/gate change |

Model work may proceed independently, but review delay never authorizes model
promotion, test945, a clinical claim, or a release decision.
