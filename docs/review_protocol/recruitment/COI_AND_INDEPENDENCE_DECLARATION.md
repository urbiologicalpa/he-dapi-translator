# Blank COI, independence, and confidentiality declaration

**HUMAN COLLECTION AND ADJUDICATION ONLY.** Completed declarations are restricted
personal/professional records. Do not place them in Git, chat, OSF, reader packs,
or logs. Use a candidate code in summaries. This is not an H1 signature or reader
enrollment form.

Candidate code: `[CANDIDATE_CODE]`  
Role sought: `[PATHOLOGIST_LEAD / POTENTIAL_READER / BOTH]`  
Disclosure period chosen by owner/institution: `[PERIOD]`  
Declaration date UTC: `[DATE]`  
Controlled record location: `[LOCATION]`

## 1. Protocol-required COI disclosures

Answer each item fully; use “none” rather than leaving blank. Include current and
relevant prior activity within the owner/institution-approved disclosure period.

| Protocol field | Disclosure questions | Candidate response/evidence reference |
|---|---|---|
| `employment` | Current/recent employers, appointments, institutional roles, and relevant outside activities | `[TEXT]` |
| `consultancies_relevant_to_AI_pathology` | Consulting/advisory roles, speaking, fees, grants, or in-kind support relevant to AI, digital/computational pathology, virtual staining, image analysis, or competing products | `[TEXT]` |
| `equity_or_financial_interest` | Equity, options, royalties, licensing, patents, honoraria, or other financial interests relevant to sponsor/technology/competitors | `[TEXT]` |
| `prior_involvement_with_this_model` | Any architecture/code/data/training/debugging/evaluation/checkpoint/threshold/model-card/release work for this project | `[TEXT]` |
| `relationship_to_sponsor` | Employment, funding, familial/close personal, supervisory, business, or other material relationship with sponsor/owner/model team | `[TEXT]` |

Additional disclosures:

- Training-data selection, annotation, curation, registration, or quality control:
  `[TEXT]`
- Study-agent/LLM prompt design, prompt evaluation, or agent-output training use:
  `[TEXT]`
- Relevant intellectual property, pending applications, or contractual publication
  restrictions: `[TEXT]`
- Any other actual, potential, or perceived conflict, including a relationship
  that could affect independent scoring or public confidence: `[TEXT]`
- Institutional permission/outside-activity approval needed: `[TEXT]`

## 2. No-model-development and reader-independence undertaking

If appointed, the candidate confirms that they will not, for this study:

1. Develop, train, debug, tune, select, promote, or release the model; choose
   checkpoints or operating thresholds; curate training data; or design study-
   agent prompts. Protocol/rubric review is allowed only within the lead role.
2. Use reader scores, adjudications, free text, or agent outputs for model
   training/improvement. Any later separate governed change process is outside
   this declaration and ends independent-reader eligibility where applicable.
3. Access test945, sealed `key.json`, real/synthetic source mapping, model/version/
   checkpoint identity, or other readers' scores before specifically authorized.
4. View paired images side by side, seek real/synthetic labels, inspect identifying
   metadata, or discuss a case before the required independent scores are locked.
5. Receive AI suggestions, aggregate feedback, or prior-case feedback before the
   protocol permits them; agents are assistive and never the reference standard.
6. Shorten the >=21-full-day washout, pressure another reader, force consensus,
   suppress minority views, or allow seniority to replace documented dissent.
7. Add/remove cases, endpoints, margins, gates, or subgroups after unblinding;
   exclude a case because it makes the model look worse; or make clinical/
   diagnostic/release claims from the pilot.
8. Introduce PHI or identifying information into images, filenames, free text,
   scoring sheets, screen shares, email, OSF, Git, or logs; attempt re-
   identification/linkage; or share pack materials outside approved access.
9. Accept result-contingent compensation or publication conditions. Payment and
   authorship are not tied to favorable results or consensus.

The candidate agrees to preserve independent first reads, abstain/escalate when
evidence is insufficient, report actual/suspected leaks or COI changes immediately,
and pause affected work pending human review. Any model-development involvement
or unmanageable COI is a fail-closed eligibility issue, not something to score away.

Candidate declaration: `[CONFIRM / EXCEPTIONS LISTED ABOVE]`  
Candidate signature/date UTC (human, controlled copy only): `[SIGNATURE / DATE]`

## 3. Confidentiality and secure handling

Approved systems/storage and access route: `[TEXT]`  
Materials the candidate may receive before H1: `[PUBLIC/NON_STUDY MATERIAL ONLY]`  
Materials prohibited before approval/enrollment: `[REAL PACK/KEYS/SCORES/TEST945]`  
Return/deletion/incident-contact instructions: `[TEXT]`

Confidentiality does not prohibit protected disclosure required by law, reporting
of safety/ethics concerns, or publication of truthful anonymized negative results
and unresolved dissent under the approved protocol.

## 4. Human COI adjudication

**Human protocol owner only; no agent recommendation or signature.**

- [ ] Identity/credential and disclosure completeness verified.
- [ ] No prior model development/training-data/prompt involvement, or candidate
      excluded from independent lead/reader role.
- [ ] Employment/consulting/financial/sponsor relationships reviewed.
- [ ] Institutional permission and management conditions reviewed.
- [ ] Any management plan preserves blinding, independence, and no-model-development
      requirements; otherwise exclude.

Decision: `[ACCEPT / ACCEPT WITH WRITTEN MANAGEMENT / EXCLUDE / HOLD]`  
Material COI and rationale (restricted narrative): `[TEXT]`  
Management conditions, responsible human, review dates: `[TEXT]`  
Human protocol owner signature/date UTC: `[SIGNATURE / DATE]`  
Candidate acknowledgment of conditions/date UTC: `[SIGNATURE / DATE]`

Re-review triggers: new employment/consulting/equity/IP/sponsor relationship;
any model-development request; suspected leak; protocol amendment; or at least at
each new study phase if required by the owner/institution. Re-review does not
retroactively cure a breach; pause and document the incident.
