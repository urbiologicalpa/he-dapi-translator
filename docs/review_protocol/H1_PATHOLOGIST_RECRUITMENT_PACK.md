# H1 pathologist-lead recruitment pack — S3-028

Prepared: 2026-12-05 UTC  
Protocol: `docs/review_protocol/protocol.json` v0.3, **DRAFT**  
H1: **PENDING** — human protocol owner + human pathologist lead required  
Status of this pack: **agent-prepared logistics only; ready for owner action**

> No person has been contacted, screened, selected, nominated, enrolled, or
> scheduled. No candidate is invented or endorsed. This pack does not approve
> H1, change protocol status, provide a signature, open a key, authorize test945,
> or approve a model/release. Completed candidate records belong in an
> owner-controlled restricted system, not Git, chat, OSF attachments, or sprint
> logs.

## 1. Owner launch card — do these first

**Recommended route:** start two human-led tracks in parallel: (1) warm referral
through the owner's/partner institution's anatomic pathology chair and
pathology-informatics/computational-pathology group, and (2) a targeted job
posting through the Association for Pathology Informatics (API). Use USCAP,
DPA, CAP channels, and manual public-literature research as expansion routes.
Do not scrape member directories, private profiles, or contact data.

| Priority | Human owner action | Agent-prepared tool |
|---|---|---|
| 1 today | Name the human protocol owner and human recruitment lead; authorize lead-only outreach. Reader enrollment and wider reader recruitment remain closed. | This pack |
| 2 today | Approve recruitment channels/spend and a compensation **range or negotiation envelope**; no agent promises payment. | `recruitment/OWNER_CONTRACT_AND_H1_CHECKLIST.md` §§1–2 |
| 3 today | Send the role to institutional AP/pathology-informatics leadership for referral and submit the API posting; request rolling review. | `recruitment/OUTREACH_TEMPLATES.md` |
| 4 days 1–10 | Humans verify credentials/evidence and independently interview/score candidates; perform reference and COI checks. | `recruitment/CANDIDATE_EVALUATION_SCORECARD.md`; `recruitment/COI_AND_INDEPENDENCE_DECLARATION.md` |
| 5 days 7–17 | Human owner selects and contracts the lead; owner + lead resolve protocol content, ethics/DUA, margins, and gate inconsistency. | Owner checklist §§2–4; §8 below |
| 6 days 14–21+ | Human submits/verifies OSF registration, records ID/URL, obtains both signatures, and only then changes status to `APPROVED`. | Owner checklist §§4–5; §§8–9 below |
| 7 after H1 | Humans may enroll readers and deliver training; build/verify the real pack only under the approved/frozen protocol. | `recruitment/ONBOARDING_AND_SESSION_SCHEDULE.md`; existing P0/P1 files |

**R0** below means the date the owner authorizes human lead recruitment. **T0**
means the UTC date H1 is actually signed. Do not treat a target date as approval.

## 2. Authority split

| Agent may prepare (blank/public/synthetic only) | Human-only decision/action |
|---|---|
| Role description, public-channel research, blank rubrics/forms, schedule skeleton, dry-run verification, artifact hashes | Authorize and make every contact; choose channel/spend; screen, interview, reference-check, select, appoint, or reject a candidate |
| Public qualification/evidence criteria; no candidate scoring | Verify board/specialist standing, experience, identity, references, availability, COI, and institutional permission |
| Compensation/contract decision inputs | Set rate, cap, funding source, taxes, IP/authorship terms, sign agreement, and pay |
| OSF field map and sanitized upload checklist | Choose template/privacy/contributors, create/submit/approve OSF registration, record ID/URL, and handle amendments |
| Ethics/DUA/no-PHI checklist | Obtain and record IRB/HRPP/privacy/legal/data-custodian determinations for every source and the reader study |
| H1 sign-off checklist | Resolve protocol content, sign both H1 fields, set date, set `APPROVED`, enroll readers, and later unblind after score lock |

Agents are never the reference standard and cannot sign, enroll, adjudicate COI,
force consensus, reveal model identity to readers, or substitute for a missing
pathologist. Agent calibration is reported separately; missing evidence requires
abstention/logistics-only behavior.

## 3. Recommended pathologist-lead profile

### 3.1 Essential requirements (human verification)

1. **Anatomic pathology/histopathology qualification.** Board-certified in
   Anatomic Pathology or AP/CP, or an equivalent recognized national specialist
   histopathology qualification, in good standing. This is deliberately stronger
   than the protocol's minimum for an ordinary reader (board-certified **or
   board-eligible**). A non-pathologist computational scientist cannot fill the
   required pathologist-lead signature role.
2. **Experienced AP practice.** Recommended target: at least five years of
   post-training AP/histopathology practice or an equivalent record of senior
   independent histopathology review. Years alone do not establish competence;
   verify actual case/research responsibilities. Any alternative requires a
   documented owner decision without weakening the existing protocol minimum.
3. **Nuclear image competence in both modalities.** Demonstrated interpretation
   of H&E morphology **and** fluorescence nuclear images (DAPI or closely
   comparable nuclear IF), including touching nuclei, density, false/extra
   nuclei, focus/intensity/display artifacts, and blank/non-nuclear controls.
4. **Computational-pathology/virtual-staining review.** Tangible role in digital
   pathology/WSI, computational pathology, AI image validation, or virtual
   staining; the strongest evidence is pathologist scoring/reference-standard
   review of virtual-stained output, artifact/hallucination assessment, or
   multi-reader evaluation. General AI interest or model authorship alone is not
   sufficient.
5. **Reader-study methods.** Working knowledge of blinded independent first
   reads, randomized/crossover designs, washout, inter-reader agreement,
   reference standards, disagreement/dissent, and uncertainty. MRMC leadership
   is preferred; a statistician remains available for design/analysis questions.
6. **Independence and availability.** No role in this model's development,
   training-data curation, checkpoint/threshold selection, or study prompt
   design; COI acceptable to the human protocol owner; available for protocol
   review and, if also a reader, two sessions at least 21 full days apart with
   pilot/full-study availability over the following 4–6 months.
7. **Leadership and research governance.** Able to challenge endpoints and
   margins, train readers, protect blinding/no-PHI rules, preserve dissent, and
   support CLAIM 2024/TRIPOD+AI/STARD-AI reporting without making a clinical or
   release claim.

### 3.2 Preferred differentiators

- Senior/first/corresponding authorship or explicitly documented reader-panel
  leadership on virtual staining, WSI, nuclear segmentation/detection, or
  computational-pathology validation.
- Pathology informatics fellowship, graduate research training, or equivalent
  practical experience; multi-institution/external-OOD review experience.
- Prior protocol/IRB/DUA/OSF involvement and experience training diverse readers.
- Familiarity with non-inferiority margins, ICC/kappa, paired reader-average
  effects, bootstrap CIs, Bland–Altman counts, and hidden stratification.
- Relevant tissue domain experience, balanced against independence and breadth;
  do not select on institution, seniority, or publication count alone.

### 3.3 Automatic hold/stop conditions

Unverified credentials; no H&E or nuclear-IF competence; prior involvement with
this model/training data/prompts; refusal to disclose COI; unwillingness to
protect blinding, independent first read, sealed keys, or >=21-day washout;
suggestion that agents replace human readers; result-contingent conclusions; or
inability to label reverse output only as **H&E-like visualization**. A material
COI not explicitly prohibited by the protocol is adjudicated and documented by
the human owner, not silently waived.

## 4. Recruitment route and compliant sourcing

Use the advertisement and messages in `recruitment/OUTREACH_TEMPLATES.md`.
Only humans send them. Target a diverse qualified pool and keep selection based
on the same evidence rubric for everyone.

| Order | Route | Exact human action | Expected value / caution |
|---|---|---|---|
| 1 | Owner/partner institution AP chair + pathology informatics/computational pathology group | Ask a departmental administrator or chair to circulate the role and refer independent senior AP pathologists; ask for public evidence links and permission before storing details. | Fastest access to experienced reviewers and local IRB/contracting support. A warm introduction is not evidence or selection. |
| 1 parallel | Association for Pathology Informatics (API) job board | Submit the targeted posting only after owner approval of current fees/terms; request rolling applications. Check current price/policy at the official page. | Best targeted external reach; allow posting/admin lag. Use official job-board channels, not unsolicited listserv promotion. |
| 2 | Manual public research bibliography | A human searches public virtual-staining/digital-pathology reader studies and identifies **types** of senior pathologist roles; contact only public institutional/corresponding-author channels after COI precheck. | Finds relevant evidence quickly; publication authorship does not prove scoring experience. No automated scraping or private-data enrichment. |
| 3 | USCAP Career Center; CAP digital-pathology/community channels | Owner/employer posts through official employer channels and asks CAP's public Digital and Computational Pathology contact about permissible circulation. | Broad AP reach, generally slower/less targeted than API. |
| 3 | Digital Pathology Association (DPA) | A member/owner uses sanctioned career/community channels or asks DPA administration about a posting. | Strong digital-pathology reach. Member-only directories/communities are not scraping sources. |
| 4 | Public institutional group directories | Use public group pages to find a generic administrator/contact form and request circulation; no candidate list is copied into this repository. | Useful international expansion; verify local specialist equivalence and cross-border contracting. |

Public channel references are in §13. No private directory export, purchased
contact list, credential inference, social-profile scraping, or bulk unsolicited
messaging is permitted.

## 5. Selection workflow, evidence rubric, and timeline

### 5.1 Required workflow

1. **Human screen:** use the scorecard hard gates; obtain CV, qualification
   evidence, public bibliography/role evidence, availability, and preliminary
   COI. Do not request patient-identifiable work samples.
2. **Evidence verification:** verify certification/specialist standing through
   the issuer or institution, confirm exact candidate role in 1–2 relevant
   studies, and obtain two professional references with consent. Public papers
   are leads, not proof of contribution.
3. **Structured interview:** two humans independently score identical questions
   and a non-study/public hypothetical case. Do not expose study cases, reader
   scores, keys, checkpoints, prompts, or model identity to a prospective reader.
4. **Decision rule:** recommended selection threshold >=80/100, evidence >=48/70,
   AP evidence >=12/15, computational/virtual-staining >=12/20, reader-study
   >=9/15, and blinding/independence interview >=6/8. All hard gates must pass.
   Scores support—but never replace—the human owner's documented decision.
5. **Close:** human owner adjudicates COI, checks references/institutional
   permission, selects the lead, agrees written scope/compensation, and records a
   controlled decision. Use pseudonymous candidate codes in any summary.

Full anchors, interview questions, red flags, and blank score fields are in
`recruitment/CANDIDATE_EVALUATION_SCORECARD.md`.

### 5.2 Selection/H1 schedule

| Window from R0 | Human milestone | Exit evidence |
|---|---|---|
| R0 | Protocol owner + recruitment lead named; outreach, spend, compensation envelope approved | Owner authorization in controlled record |
| R0+1–3 business days | Institutional referral request sent; API posting submitted; public-research search started | Posting/referral receipt; no reader enrollment |
| R0+3–10 business days | Rolling eligibility/evidence screens; target at least three credible prospects, but never fill quota with an unqualified person | Restricted screening records |
| R0+7–14 business days | Two-interviewer structured panels for shortlisted candidates; references and COI in parallel | Independent scorecards + COI/reference evidence |
| R0+10–17 business days | Owner selection and agreement; lead begins paid/contracted protocol review | Signed human agreement; no H1 signature yet |
| R0+14–21+ business days | I1–I12 resolved; ethics/DUA path recorded; OSF submitted/verified; both H1 signatures and controlled status change | H1 complete only if §§8–10 all pass |

**Realistic H1 timing:** a warm referral plus parallel contracting/ethics/OSF can
close in about three weeks; with December holidays and normal institutional
review, plan **4–6 weeks from R0** (if R0 = 2026-12-05, plan approximately
**2027-01-02 through 2027-01-16**). Earlier completion is possible only when all
human dependencies close sooner; it is not a commitment. After actual H1 (T0),
retain the existing realistic estimate: pilot completion **T0+8–13 weeks** and
full MRMC/release decision around **4–6 months**, not the obsolete absolute dates
in the pilot plan.

## 6. COI and no-model-development rules

The candidate declaration is `recruitment/COI_AND_INDEPENDENCE_DECLARATION.md`.
Collect at least the protocol's exact COI categories: employment; relevant AI/
pathology consultancies; equity/financial interest; prior involvement with this
model; and relationship to sponsor. Also disclose training-data curation,
checkpoint/threshold selection, study prompt design, relevant IP, close sponsor/
team relationships, and perceived conflicts. The human owner records accept /
manage / exclude and rationale before selection/enrollment.

The lead/readers must not:

- develop, train, debug, tune, select, or promote this model; curate its training
  data; design study-agent prompts; or use reader findings for model improvement;
- access test945, model/checkpoint identity, sealed keys, source mapping, other
  readers' scores, or paired side-by-side images before authorized;
- discuss cases or receive aggregate/AI feedback before independent first reads
  are locked; reveal real/synthetic identity or infer it from filenames/metadata;
- alter endpoints, margins, cases, gates, or subgroups after unblinding; suppress
  minority views; or make payment/publication conditional on favorable results.

Protocol/rubric review by the lead is allowed and required; it is not permission
to enter model development. Any later development role ends that person's
independent-reader eligibility for this study. Reader/agent output enters no
training or improvement process without a separate governed change process.
Any actual/suspected leak, COI change, or development involvement is a
fail-closed pause and human incident review.

## 7. Compensation and contract decision inputs

The owner must decide and document the items below before an offer or enrollment;
the blank decision table is in `recruitment/OWNER_CONTRACT_AND_H1_CHECKLIST.md` §2.

- **Engagement:** independent contractor vs institutional secondment/employment;
  jurisdiction, tax, insurance, institutional permission, payer, funding source,
  currency, invoice route, payment milestones, recruitment/advertising budget.
- **Rate structure:** hourly vs per-case vs fixed milestones; approved range/cap;
  lead protocol-review time, interviews, training, reading sessions, adjudication,
  meetings, administration, rescheduling/cancellation, and reasonable expenses.
  Benchmark comparable senior pathologist consulting through HR/procurement; do
  not fabricate a universal market rate.
- **Measured workload:** pilot is 96 image scores per reader across two sessions
  for both directions (2 × [24 forward + 24 reverse]); full study is 4N scores
  per reader (320–480 when N=80–120/direction), before breaks/administration.
  Use a non-study timing exercise to set per-case time; include both directions,
  training, and a fatigue cap rather than pricing from an optimistic guess.
- **Scope/acceptance:** protocol review, documented training, independent scores,
  audit/deviation review, and tie-only adjudication; who accepts deliverables;
  withdrawal/replacement and incomplete-work payment.
- **Independence:** no result-contingent bonus, no obligation to reach consensus,
  no suppression of negative findings/dissent, ongoing COI disclosure, no model
  development, no test945/key access, confidentiality and secure deletion.
- **IP/publication:** ownership/license of scores and comments, attribution and
  authorship by actual contribution (never guaranteed as recruitment inducement),
  permission for anonymized reporting, no patient or private candidate data.

## 8. Ethics/IRB/DUA and no-PHI gate

The human owner must engage the relevant HRPP/IRB/ethics, privacy, legal, and
data-custodian offices. Public/de-identified status does **not** authorize the
agent or investigator to self-declare exemption. Determinations cover both the
existing image data and the new reader-response/professional-metadata research.

Before H1 closure and before any reader enrollment/real pack, record for HEMIT,
maxpmx/OOD, each control, and any added source:

- source/version/custodian, original ethics/consent context, license/DUA and
  redistribution/reader-display rights, attribution, commercial-use limits,
  permitted derived outputs, retention/deletion, and cross-border restrictions;
- IRB/HRPP outcome (review, exemption, or non-human-subjects determination),
  decision-maker, controlled reference/date, covered sources/activities, and any
  consent/waiver/limited-review conditions; never paste determination numbers or
  private documents into chat/Git;
- no re-identification, subject contact, linkage to identifiers, or use outside
  the approved research scope; secure role-based storage and an incident route;
- a no-PHI inspection of pixels/WSI labels/burned-in text, filenames, EXIF/DICOM/
  TIFF metadata, source IDs, free text, scoring sheets, logs, screen shares,
  training cases, emails, and OSF files. Reader-facing IDs are opaque; source
  mappings stay sealed. Candidate CVs/references are personal data, not study
  images, and remain restricted off-repo.

The existing readiness review recommends a human-added `determinations` block or
controlled attachment containing type, reference, date, sources, and PHI/
redistribution status. This is a human content decision; it has not been added.
Stop on unknown provenance/channel identity, possible PHI, missing permission,
or a scope change that invalidates an earlier determination. Detailed checklist:
`recruitment/OWNER_CONTRACT_AND_H1_CHECKLIST.md` §3.

## 9. OSF pre-registration actions (human only)

1. Owner + selected lead first resolve the scope, endpoints, margins, reader
   rules, blinding/washout, consensus, statistics, gates, and stopping rules;
   resolve the gate mismatch in §10 and record ethics/DUA status appropriately.
2. Owner chooses the registration route/template. For this existing-image study,
   consider **Secondary Data Preregistration** or the general **OSF
   Preregistration**; the owner decides. Starting from scratch avoids unintended
   project attachments. If a project is used, inspect every attached file.
3. Upload/copy only sanitized protocol materials—never PHI, candidate records,
   `readers.csv`, `key.json`, source mappings, private signatures, or test945.
   Choose contributors, license, and public/embargo settings deliberately. The
   current P0/harness expects a non-empty registration ID and URL; if embargo is
   chosen, the owner must resolve how the required URL/evidence will be recorded
   before H1 rather than inventing either field.
4. Enter at least `objectives`, `hypotheses`, primary/secondary endpoints, case
   selection/stratification/controls/exclusions, reader eligibility, blinding,
   sessions and >=21-day washout, consensus/dissent, statistics/multiplicity/
   margins/missing data/agent calibration, gates, and stopping rules. Preserve
   the MRMC design and the rule that Delphi/cluster consensus applies only where
   objective truth is unavailable.
5. Human reviews a field-by-field diff against the frozen protocol, submits, and
   completes contributor/admin approval/archiving. Record actual registration ID,
   public URL, submission state, UTC date, and frozen protocol SHA-256. Only then
   set `pre_registration.id`, `.url`, and `.status` truthfully in the controlled
   protocol copy.
6. Later changes use a dated, justified OSF update/protocol amendment under human
   control. No endpoint/case/gate addition after unblinding; never silently edit
   the frozen registration.

Official OSF instructions note that registrations are time-stamped/read-only and
that associated project files may be archived; see the URL in §13. Blank mapping:
`recruitment/OWNER_CONTRACT_AND_H1_CHECKLIST.md` §4 and existing `P0_CHECKLIST.md` §2.

## 10. Exact H1 fields and final content blockers

### 10.1 Signature fields copied from `protocol.json`

The three signer/date fields are currently empty and must remain empty in all
agent-prepared copies. Role/instruction strings below are existing metadata, not
additional signatures.

```json
"signoffs": {
  "protocol_owner": "",
  "protocol_owner_role": "HUMAN named protocol owner",
  "human_pathologist_lead": "",
  "human_pathologist_lead_role": "HUMAN named pathologist lead",
  "date_utc": "",
  "instructions": "Human sign-off only. Agents must leave these empty. Record names only in the approved copy, not in chat or logs."
}
```

After all prerequisites and OSF submission, the two humans fill
`signoffs.protocol_owner`, `signoffs.human_pathologist_lead`, and
`signoffs.date_utc`; only a human then changes `"status": "DRAFT"` to
`"status": "APPROVED"` and updates `updated_utc`. The validator also requires
non-empty `pre_registration.id` and `.url`, `washout_days >=21`, and all other
existing invariants. `pre_registration.status` must truthfully become
`SUBMITTED` or `ACCEPTED`, not be pre-filled. Post-approval agent verification
is allowed; approval itself is not.

### 10.2 I1–I12 closure checklist

Use the full checklist in `docs/research/s2_diag/review/REVIEW_READINESS.md` §1.
All items should be closed before treating H1 as correctly complete:

| IDs | Human closure required |
|---|---|
| I1–I3 | Named owner + lead; both directions with reverse labeled H&E-like; pilot acknowledged as non-release evidence |
| I4–I5 | OSF ID/public URL and frozen content actually submitted |
| I6 | Ethics/DUA/no-PHI/redistribution determination for each in-domain, OOD, and control source (absolute enrollment blocker) |
| I7 | Compensation amount/range, cap, and funding source before enrollment |
| I8 | Freeze proposed non-inferiority margins: nuclear visibility 0.5, separability 0.5, accept-rate absolute 0.10—or a documented human alternative before OSF/unblinding |
| I9 | Resolve stale `gates.forward` values explicitly (below) |
| I10–I11 | Lead approves eligibility, rubric, washout, adjudication/training, COI role, and no-model-development rule |
| I12 | Both humans record actual UTC sign-off date |

**I9 options (human choice, no agent edit):** protocol `gates.forward` currently
contains `micro_f1_min=0.166`, `split_max=0.0737`, and `merge_max=0.0759`. Frozen
model gate v2 uses `micro_F1 >=1.25×legacy_registered_F1` (reported target
0.3256), `split <=legacy_registered_split` (0.0640), `merge
<=legacy_registered_merge` (0.0627), density >=0.90, count error <=0.30, p99
<=80, no blank regression. Humans must either update the protocol to gate v2 or
explicitly declare these protocol values reader-review-only with model gate v2
tracked separately. Do not approve an unexplained contradiction or relax a gate.
Source: `docs/research/control_matrix/gate_v2.txt` and readiness §1.3.

### 10.3 Harness checks to cite, not bypass

- `src/review/protocol.py` `Protocol.validation_errors()` (lines 157–214) and
  `require_approved()` (221–230) enforce valid approved inputs and fail closed.
- `tests/test_review_harness.py::test_protocol_draft_is_fail_closed`,
  `test_approved_protocol_requires_signoffs`, and
  `test_approved_protocol_rejects_short_washout` cover DRAFT refusal, required
  OSF/sign-offs, and washout; `test_orchestrator_non_dry_run_blocks_draft` covers
  orchestration. Passing tests never supplies human approval.
- `P0_CHECKLIST.md` §8 additionally requires blinding PASS, sealed key, reader
  COI/training, ethics/DUA, and agent calibration/logistics restriction before
  non-dry work. Actual timestamp washout and score lock remain process controls.

## 11. Onboarding and training plan

Only after H1, ethics/DUA, compensation, human enrollment, and real-pack
authorization: the human lead delivers a 60–90 minute session using non-study
synthetic/public training cases, then a short display/platform check and readiness
review. Cover scope/no clinical use; forward and reverse scoring anchors;
artifacts/hallucinations and abstention; no PHI; independent first read; no paired
side-by-side/model identity/other-reader/AI feedback; fatigue breaks; deviations;
sealed key and score lock; and exact timestamp washout.

Recommended readiness gate for human approval: all blinding/PHI/washout quiz items
correct, completion of at least six non-study cases spanning both directions and
blank/OOD/artifact examples, zero critical independence/security violation, and
documented review of scoring discrepancies without forcing agreement. Training
cases must not contaminate pilot, calibration, or held-out agent sets. Full plan,
schedule formulas, readiness record, and incident actions:
`recruitment/ONBOARDING_AND_SESSION_SCHEDULE.md`.

## 12. Contingency if recruitment or H1 slips

| Trigger | Permitted response | Prohibited shortcut |
|---|---|---|
| No qualified lead by R0+10 business days | Expand API/USCAP/DPA/public-literature/institutional routes; owner reassesses compensation and contract friction; keep rolling reviews. | Lowering AP/virtual-review hard gates, inventing a candidate, or treating a publication as verified experience |
| No selection by R0+21 business days | Owner chooses extended search, revised budget/timeline, or pause; document blocker in the human/PM process. | Owner-only H1 signature, agent/temporary unqualified sign-off, backdating, or reader enrollment |
| Ethics/DUA/OSF/contract delayed | Continue only blank templates and synthetic dry-runs; shift downstream dates day-for-day. | Real reader pack, OSF ID fabrication, enrollment before compensation/determinations |
| Lead withdraws before/during study | Pause affected activity; recruit/verify replacement; repeat protocol review and required signatures/amendment transparently. | Silent substitution, signature reuse, or hiding a protocol deviation |
| Fewer than 2 pilot readers or <3 full-study readers | Wait/stagger human recruitment; report two-reader ICC instability if applicable; model work proceeds independently. | Agent readers, synthetic human labels, reduced minimum, shortened washout |
| Blinding/PHI/COI/key/washout incident | Fail-closed stop, restrict access, human incident review, rebuild from scratch where required, preserve audit trail. | Editing scores quietly, early unblinding, post-hoc exclusions/gate changes |

Recruitment delay never justifies a release claim. Pilot is not release evidence;
full MRMC, both directional gates, human H5, and any separately authorized sealed
test945 read remain unchanged. Agents must not update shared ledgers/state as part
of this pack; the human owner/program manager handles status separately.

## 13. Evidence, repository citations, and public sources

### Existing protocol/readiness basis

- `docs/program/SPRINT-04_PLAN.md` S3-028 and §5: lead recruitment + H1 logistics;
  T0+8–13-week pilot and 4–6-month full-study estimate.
- `docs/review_protocol/protocol.json`: reader eligibility/COI/independence,
  blinding, sessions, washout, consensus, agent policy, human gates, exact sign-offs.
- `docs/review_protocol/P0_CHECKLIST.md`: scope/OSF/ethics/sign-off/enrollment and
  fail-closed checks.
- `docs/review_protocol/PILOT_PACK_PLAN.md`: 24 cases/direction, scoring sheets,
  randomization/sealed key and washout mechanics. Its old absolute dates are stale;
  re-base from actual session timestamps.
- `docs/research/s2_diag/review/REVIEW_READINESS.md`: I1–I12, gate mismatch,
  recommended determinations record, dependencies, timeline, current zero-reader status.
- `src/review/protocol.py`, `src/review/pack.py`,
  `scripts/review/run_multiagent_review.py`, `tests/test_review_harness.py`:
  fail-closed protocol, pack/scoring/schedule, explicit unblind flag, and tests.
- `docs/research/control_matrix/gate_v2.txt`: frozen model-gate rule.

### Public sources (accessed 2026-12-05; no contact made)

Recruitment channels (channel evidence only; no person is recommended):

- API home/job ecosystem: https://www.pathologyinformatics.org/
- API job board: https://apai.mcjobboard.net/jobs
- API official advertising/policy/pricing input: https://www.pathologyinformatics.org/advertise-with-api
- API platform code (jobs through proper channels): https://www.pathologyinformatics.org/digital-platform-code-of-conduct
- USCAP Career Center: https://uscap.org/careers
- ICPI public list of society job boards: https://pathologytraining.org/society-job-boards/
- CAP Digital Pathology Topic Center/public committee contact: https://www.cap.org/education/practice-hubs/digital-pathology-topic-center
- DPA home: https://digitalpathologyassociation.org/
- DPA Collaborate description (member/private boundaries): https://digitalpathologyassociation.org/dpa-collaborate

Governance/reporting:

- OSF create-a-registration guide: https://help.osf.io/article/330-create-a-registration
- HHS OHRP 2018 decision charts: https://www.hhs.gov/ohrp/regulations-and-policy/decision-charts-2018/index.html
- HHS exempt-determination FAQ: https://www.hhs.gov/ohrp/regulations-and-policy/guidance/faq/exempt-research-determination/index.html
- HHS HIPAA de-identification guidance: https://www.hhs.gov/hipaa/for-professionals/privacy/special-topics/de-identification/index.html
- HEMIT public source/license starting point (owner must verify current terms): https://github.com/BianChang/HEMIT-DATASET
- CLAIM 2024 checklist: https://rsna.github.io/claim/checklist.html and https://doi.org/10.1148/ryai.240300
- TRIPOD+AI: https://doi.org/10.1136/bmj-2023-078378
- STARD-AI: https://doi.org/10.1038/s41591-025-03953-8
- MRMC design reference already cited by the project: https://doi.org/10.1148/radiol.211593

## 14. Current reader-recruitment/audit status

At preparation: **0 contacted; 0 applicants; 0 selected/nominated; 0 enrolled;
H1 pending; protocol DRAFT; OSF NOT_SUBMITTED; all H1 signature fields empty;
no real reader pack created; no key opened; test945 untouched.** No GPU/Kaggle,
external message, shared ledger/state/CLAIMS, or Git action was performed.

Owner-controlled recruitment audit fields (use candidate codes off-repo):
`utc, human_actor, candidate_code, channel, action, evidence_location,
credential_check, COI_decision, scorecard_location, contract_status, next_action,
incident_flag`. Do not log names, emails, signatures, PHI, private reference
content, or keys here. Artifact paths and SHA-256 are recorded in
`recruitment/PACK_MANIFEST.md`.
