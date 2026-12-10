# Owner decision sheet — contracting, ethics/DUA, OSF, and H1

**All decisions/signatures on this form are HUMAN-ONLY.** Agents prepared the
blank form and cannot check boxes on the owner's behalf, promise compensation,
make an ethics determination, submit OSF, sign H1, enroll readers, or set
`APPROVED`. Keep completed sensitive records in a controlled system; do not put
names, signatures, IRB/DUA identifiers, private candidate records, or keys in
Git/chat/logs.

Candidate code (if selected): `[CODE]`  
Human protocol owner: `[NAME IN CONTROLLED COPY ONLY]`  
Human recruitment lead: `[NAME IN CONTROLLED COPY ONLY]`  
R0 (human lead outreach authorized UTC): `[DATE]`  
T0 (actual H1 signature UTC, only when complete): `[DATE]`

## 1. Recruitment authorization

- [ ] Human protocol owner and recruitment lead named; authority and conflict
      checks complete.
- [ ] Lead-only contact authorized. No wider reader recruitment/enrollment is
      implied; the selected lead's reader enrollment, if any, occurs after H1.
- [ ] Institutional referral + API route approved; backup triggers and search
      end/review date set.
- [ ] Advertising/posting fees and payer approved after checking current terms.
- [ ] Standard evidence rubric, two human interviewers, reference process,
      privacy/retention notice, and secure application route approved.
- [ ] No protected/private data scraping, patient-identifiable samples, or model
      identity/pack/test945 sharing in recruitment.

Owner route/budget decision/reference: `[TEXT]`  
Authorized human/date: `[SIGNATURE / DATE]`

## 2. Compensation and contract inputs

Do not use an unverified “standard rate.” Obtain comparable senior-pathologist
consulting benchmarks from HR/procurement and account for jurisdiction and scope.

| Decision | Owner entry |
|---|---|
| Engagement entity/type; employer permission; jurisdiction | `[TEXT]` |
| Funding source, payer, currency, tax/invoice/insurance route | `[TEXT]` |
| Approved hourly/per-case/milestone structure, range, cap | `[TEXT]` |
| Advertising/recruitment budget separate from professional fees | `[TEXT]` |
| Paid protocol-review deliverables and estimated hours | `[TEXT]` |
| Interview/training/display-check preparation and delivery | `[TEXT]` |
| Pilot reading scope (if any): 96 image scores/reader across two sessions for both directions | `[TEXT]` |
| Full-study option (if any): 4N scores/reader, N=80–120/direction; option—not guaranteed volume | `[TEXT]` |
| Measured non-study minutes/image, breaks/fatigue cap, admin allowance | `[TEXT]` |
| Adjudication, disagreement review, audit/deviation meetings | `[TEXT]` |
| Cancellation, rescheduling, withdrawal, incomplete-work payment | `[TEXT]` |
| Equipment/display/secure-access requirements and allowed expenses | `[TEXT]` |
| Invoice milestones, acceptance owner, payment deadline | `[TEXT]` |
| Agreement start/end and full-study optional extension decision date | `[TEXT]` |

Workload formula for budgeting (not a rate promise):

`total hours = protocol + preparation + training + meetings + administration +
sum(directions, sessions, cases × measured minutes/case / 60) + adjudication`.

Pilot image-score count is `2 sessions × (24 forward + 24 reverse) = 96` per
reader. Full-study count is `2 × (N forward + N reverse) = 4N`, or 320–480 for
N=80–120, excluding training and breaks.

### Required contract clauses checklist

- [ ] Research-only scope; no patient diagnosis/clinical service; reverse is
      “H&E-like visualization”; pilot is not release evidence.
- [ ] Independence/no model development/training-data curation/checkpoint or
      threshold selection/study prompt design; no test945 or key access.
- [ ] Blinding, independent first read, no paired side-by-side/model identity,
      >=21-full-day washout, sealed key, score lock, and human-only unblinding.
- [ ] No result-contingent payment, forced consensus, suppression of dissent,
      post-hoc exclusions/gate changes, or guaranteed favorable publication.
- [ ] COI accuracy and ongoing disclosure; pause/review on new COI or incident.
- [ ] Confidentiality, no PHI/re-identification/linkage, approved systems,
      retention/deletion, breach notification, and permitted legal/ethics disclosure.
- [ ] Scores/comments ownership or license and anonymized reporting rights;
      authorship/attribution based on actual contribution, never guaranteed.
- [ ] Deliverable acceptance, withdrawal/replacement, cancellation, liability/
      insurance and dispute terms reviewed by owner's legal/procurement function.
- [ ] No reader enrollment or real study work before H1/ethics/DUA/compensation
      prerequisites; optional full-study work requires separate owner activation.

Final commercial decision/reference: `[CONTROLLED CONTRACT LOCATION]`  
Human owner/legal-procurement approval/date: `[SIGNATURES / DATES]`

## 3. Ethics/IRB/DUA and no-PHI checklist

Human HRPP/IRB/ethics/privacy/legal/data custodians must decide status. Public or
de-identified data does not permit an agent or investigator to self-declare an
exemption. Cover both secondary image research and new reader-response research.

### 3.1 Source-by-source determination register (restricted controlled copy)

| Source/role (HEMIT in-domain; maxpmx/OOD; blanks/negative/real duplicates; any new source) | Version/custodian + license/DUA/redistribution/display terms | IRB/HRPP type + controlled reference/date | PHI/de-identification + no-linkage status | Conditions/owner sign-off |
|---|---|---|---|---|
| `[SOURCE 1]` | `[TEXT]` | `[TEXT]` | `[TEXT]` | `[TEXT]` |
| `[SOURCE 2]` | `[TEXT]` | `[TEXT]` | `[TEXT]` | `[TEXT]` |
| `[CONTROL/OOD]` | `[TEXT]` | `[TEXT]` | `[TEXT]` | `[TEXT]` |

For every row verify original ethics/consent context, attribution, derivative/
reader-display rights, commercial-use limits if applicable, retention/deletion,
cross-border/institutional restrictions, and scope of the exact study activity.
The HEMIT public repository is a starting point, not a substitute for reviewing
current upstream terms: https://github.com/BianChang/HEMIT-DATASET.

### 3.2 Required human determinations

- [ ] HRPP/IRB outcome recorded: review/approval, exemption, or non-human-
      subjects determination; decision-maker and scope identified; any limited
      review/consent/waiver conditions satisfied.
- [ ] Reader participation, professional metadata, scores, free text, and
      publication/OSF plans included in the ethics/privacy assessment.
- [ ] DUA/license/redistribution decision recorded separately for each in-domain,
      OOD, and control source; no unapproved redistribution in reader packs/OSF.
- [ ] Human decision on adding a protocol `determinations` block vs controlled
      attachment: type, reference, date, sources, PHI/redistribution status.
- [ ] No re-identification, subject contact, identifier linkage, test945 access,
      or use beyond approved scope; secure role-based access and incident route.
- [ ] Changes in sources, images, readers, scope, or jurisdiction trigger re-review.

Determination location (no identifier in Git): `[TEXT]`  
Human owner + institutional decision-maker/date: `[CONTROLLED SIGN-OFF]`

### 3.3 No-PHI/no-leak inspection before real pack or training

- [ ] Pixel content, WSI labels, burned-in annotations, and blank/control fields
      inspected for identifiers; provenance/channel identity is certain.
- [ ] Original filenames, paths, EXIF/DICOM/TIFF metadata, timestamps, accession/
      source/patient-like IDs removed from reader-facing materials.
- [ ] Reader-facing IDs/strata opaque; source mapping and `key.json` sealed with
      coordinator-only access; no model/checkpoint/prompt/version tokens.
- [ ] Schedule/scoring sheets/free-text guidance prohibit names, identifiers, and
      patient-like details; logs/screen shares/video calls contain no PHI.
- [ ] Training uses non-study synthetic/public cleared examples; no private prior-
      employer cases; candidate CV/reference files stored separately off-repo.
- [ ] OSF attachments contain no PHI, private signatures, candidate records,
      readers list, source map, key, or test945; project auto-attachments inspected.
- [ ] Access list, encryption/storage, secure transfer, retention/deletion, and
      incident contact approved by the human data/security owner.
- [ ] Any suspected PHI/provenance/leak causes immediate fail-closed stop, access
      restriction, human incident review, and pack rebuild if required.

No-PHI inspection record/date/human: `[CONTROLLED RECORD]`

Official inputs: OHRP decision charts https://www.hhs.gov/ohrp/regulations-and-policy/decision-charts-2018/index.html;
exempt determination FAQ https://www.hhs.gov/ohrp/regulations-and-policy/guidance/faq/exempt-research-determination/index.html;
HIPAA de-identification https://www.hhs.gov/hipaa/for-professionals/privacy/special-topics/de-identification/index.html.

## 4. OSF pre-registration action record

Human guide: https://help.osf.io/article/330-create-a-registration.

- [ ] Owner + selected lead resolved I1–I12 content before registration, including
      both-direction scope, non-release pilot, margins, stale gate values, reader
      rules, washout, consensus/dissent, statistics, and stopping rules.
- [ ] Owner selected template: `[SECONDARY DATA PREREGISTRATION / OSF PREREGISTRATION / OTHER]`.
- [ ] Start-from-scratch vs existing project chosen; if project, every component/
      storage add-on/auto-attached file inspected for sensitive/unintended content.
- [ ] Contributors, bibliographic visibility, license, affiliations, funding, and
      public vs embargo settings deliberately approved. If embargoed, owner resolved
      how non-empty ID/URL evidence meets P0/harness requirements without fabrication.
- [ ] Frozen fields entered: objectives, hypotheses, endpoints/multiplicity, case
      selection/strata/controls/exclusions, readers, blinding, sessions/washout,
      consensus, statistics/margins/missing data/subgroups/agent calibration,
      gates, and stopping rules.
- [ ] MRMC design retained; Delphi/hierarchical clustering only for subjective
      items lacking objective truth; real-reference counts/hallucinations not voted away.
- [ ] Field-by-field diff against controlled protocol completed and frozen protocol
      SHA-256 recorded; no key/PHI/candidate record/test945 uploaded.
- [ ] Human submitted registration and completed required admin/contributor review;
      actual submission/archiving state verified (not assumed from a draft).
- [ ] Actual ID/URL/status/date recorded below and copied truthfully by a human to
      `pre_registration.id`, `.url`, `.status` in the controlled protocol.
- [ ] Amendment owner/process established; no silent edits or post-unblinding
      endpoint/case/gate additions.

OSF template/project/privacy choice: `[TEXT]`  
Frozen protocol SHA-256: `[SHA256]`  
Registration ID: `[HUMAN ENTRY]`  
Registration public URL: `[HUMAN ENTRY]`  
Status + submission/archive UTC: `[HUMAN ENTRY]`  
Human submitter/verifier: `[CONTROLLED SIGN-OFF]`

## 5. Final H1 readiness and exact signature record

### 5.1 I1–I12 go/no-go

| ID | Required evidence before H1 is treated as complete | Open/closed + controlled reference |
|---|---|---|
| I1 | Named human protocol owner and qualified human pathologist lead | `[ ]` |
| I2 | Both directions; reverse remains H&E-like visualization | `[ ]` |
| I3 | Pilot explicitly not release evidence/validation | `[ ]` |
| I4 | Actual OSF ID and public URL | `[ ]` |
| I5 | Frozen OSF content submitted/verified | `[ ]` |
| I6 | Ethics/DUA/no-PHI/redistribution determination each source; absolute enrollment blocker | `[ ]` |
| I7 | Compensation and source decided before enrollment | `[ ]` |
| I8 | Non-inferiority margins frozen before OSF/unblinding | `[ ]` |
| I9 | Stale forward gates resolved explicitly | `[ ]` |
| I10 | Lead approved eligibility, rubric, washout, adjudication, training | `[ ]` |
| I11 | COI adjudicator and no-model-development rule accepted | `[ ]` |
| I12 | Actual UTC sign-off date ready to record by both humans | `[ ]` |

I8 human margin decision (current proposals: visibility 0.5, separability 0.5,
accept-rate absolute 0.10): `[CONTROLLED DECISION]`

I9 human gate decision: `[UPDATE PROTOCOL TO FROZEN GATE V2 / DECLARE READER-
REVIEW-ONLY WITH MODEL GATE V2 SEPARATE / OTHER DOCUMENTED RESOLUTION]`.
Current contradictory values and frozen rule are documented in
`../H1_PATHOLOGIST_RECRUITMENT_PACK.md` §10 and
`docs/research/control_matrix/gate_v2.txt`. No agent edit is permitted.

### 5.2 Exact existing sign-off fields

Only after every required human prerequisite is satisfied, the humans complete
these fields in the controlled approved copy. Agents leave them empty.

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

- [ ] Human protocol owner filled `signoffs.protocol_owner`.
- [ ] Human pathologist lead filled `signoffs.human_pathologist_lead`.
- [ ] Humans filled actual `signoffs.date_utc`.
- [ ] Human updated `updated_utc` and changed `status` from `DRAFT` to `APPROVED`
      only after the signatures and prerequisites above.
- [ ] Human preserved `washout_days=21` (or higher), `case_selection.test945=false`,
      `readers.min_readers>=3`, human reference standard, no agent sign-off,
      no forced consensus, preserved dissent, and bootstrap >=1000.
- [ ] Post-approval agent validation/SHA verification assigned; non-dry run still
      requires all P0 §8 checks, blinding PASS, sealed key, enrolled/trained
      readers, ethics/DUA, and agent calibration or logistics-only restriction.

Actual H1 T0 UTC: `[HUMAN ENTRY]`  
Approved protocol controlled location: `[TEXT]`  
Approved protocol SHA-256 (post-signature verification): `[SHA256]`

This form does not itself constitute a signature. H1 remains pending until the
controlled `protocol.json` is valid, signed by both humans, and human-marked
`APPROVED` with real OSF fields. Reader enrollment is a later human action.
