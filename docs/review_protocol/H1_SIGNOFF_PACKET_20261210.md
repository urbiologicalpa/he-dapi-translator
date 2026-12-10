# H1 sign-off packet — 2026-12-10

**Prepared by:** review-coordinator agent (logistics only)
**Status of this packet:** PREPARED FOR HUMAN ACTION — **not** an approval, signature, enrolment, or status change.
**Controlled protocol:** `docs/review_protocol/protocol.json` v0.3, status **DRAFT**.
**Protocol SHA-256:** `d89755038035ee5f91a2e4a0865b2a2012bf1f98c938671e55b4eb7209b8bdec` (unchanged).
**Parent draft text:** `docs/research/s4/review/R4_PROTOCOL_V1_DRAFT.md` (SHA-256 `cbab2753abafaf51a80fc19d11e5ef34081c501861880618eeaa02cf81a883a7`).
**Owner attestation on file:** `docs/review_protocol/OWNER_APPROVAL_20261210.md` — records owner approval of protocol content/intermediate stages and defers named signatures, OSF id, and ethics/DUA to the pre-product-build boundary.

> **Binding note (read first):** Signatures are **deferred**; the protocol **remains DRAFT**; **no reader enrolment**, contact, training, real pack, key access, test945 read, or non-dry harness run may occur until both named humans sign and status is set to APPROVED by a human. This packet contains no names, no signatures, and no fake approvals. It does not alter `protocol.json`, `docs/CLAIMS.md`, or any gate.

---

## 1. Field-by-field sign-off list

Legend: `OWNER` = named human protocol owner; `LEAD` = named human pathologist lead. Every row is **OPEN** until both named humans review and initial/sign the controlled copy. Signature/date cells are intentionally blank.

| ID | Protocol field / path | What the humans are signing off | OWNER (blank) | LEAD (blank) | Date UTC (blank) | Status |
|---|---|---|---|---|---|---|
| S-01 | `protocol_id`, `version`, `direction` | Identity v0.3, both directions; forward and reverse kept distinct | ______ | ______ | ______ | OPEN |
| S-02 | `objectives` | Primary, co-primary anchor, secondary, agreement/disagreement, audit-trail objectives | ______ | ______ | ______ | OPEN |
| S-03 | `hypotheses` | H1 forward, H2 reverse, H3 agreement, H4 agent hypotheses | ______ | ______ | ______ | OPEN |
| S-04 | `endpoints.primary`, `endpoints.primary_definition` | Primary endpoints and paired real-minus-synthetic reader-average definition | ______ | ______ | ______ | OPEN |
| S-05 | `endpoints.secondary` | Secondary forward endpoints and scales | ______ | ______ | ______ | OPEN |
| S-06 | `endpoints.reverse_primary` | Reverse primary endpoints; output is "H&E-like visualization" only | ______ | ______ | ______ | OPEN |
| S-07 | `endpoints.exploratory`, `endpoints.multiplicity` | Exploratory items and no-post-unblinding-endpoint rule | ______ | ______ | ______ | OPEN |
| S-08 | `case_selection.cases_per_direction`, `pilot_cases_per_direction`, `full_study_min/max_cases_per_direction`, `full_study_size_rule` | 24 pilot, 80–120 full, N fixed from pilot variance not effect | ______ | ______ | ______ | OPEN |
| S-09 | `case_selection.strata`, `stratification_detail` | Source/density/intensity strata and frozen tertile cut points | ______ | ______ | ______ | OPEN |
| S-10 | `case_selection.controls` | Negative/blank, OOD, real reference, positive control roles | ______ | ______ | ______ | OPEN |
| S-11 | `case_selection.ood_controls`, `negative_controls`, `blank_controls`, `test945`, `exclusion_rules` | Controls excluded from primary estimate; test945 `false`; exclusion rules | ______ | ______ | ______ | OPEN |
| S-12 | `readers.min_readers`, `target_readers`, `pilot_readers_min/max` | Minimum 3 / target 5 full; 2–3 pilot | ______ | ______ | ______ | OPEN |
| S-13 | `readers.eligibility`, `experience_mix` | Pathologist eligibility and experience-band mix | ______ | ______ | ______ | OPEN |
| S-14 | `readers.coi_fields`, `coi_handling`, `coi_declaration` | COI categories and human adjudication before enrolment | ______ | ______ | ______ | OPEN |
| S-15 | `readers.training_required`, `compensation`, `no_model_development_involvement`, `independent_first_read`, `enrollment_human_action` | Training, human compensation decision, independence, human-only enrolment | ______ | ______ | ______ | OPEN |
| S-16 | `blinding.randomized_ab`, `randomization_unit`, `sealed_key`, `key_access` | Balanced randomized A/B, sealed key, human key access after lock | ______ | ______ | ______ | OPEN |
| S-17 | `blinding.no_model_identity`, `no_paired_side_by_side`, `independent_first_read` | No model identity, no paired display, independent first read | ______ | ______ | ______ | OPEN |
| S-18 | `blinding.reader_facing_files`, `coordinator_only_files`, `no_metadata_leakage`, `leak_action` | File separation, metadata stripping, fail-closed leak handling | ______ | ______ | ______ | OPEN |
| S-19 | `reading_sessions` | Two sessions, Latin-square/crossover, room rules, fatigue guard | ______ | ______ | ______ | OPEN |
| S-20 | `washout_days`, `washout_rule` | 21 full days, verified from UTC timestamps, not memory | ______ | ______ | ______ | OPEN |
| S-21 | `consensus.method`, `delphi_scope`, `max_rounds`, `round_1/2/3` | Delphi + hierarchical cluster only where objective truth is unavailable | ______ | ______ | ______ | OPEN |
| S-22 | `consensus.force_consensus`, `senior_adjudication`, `preserve_dissent`, `dissent_reporting`, `aggregation` | No forced consensus; ties only; dissent preserved and reported | ______ | ______ | ______ | OPEN |
| S-23 | `statistics.agreement`, `statistics.effect`, `bootstrap`, `bootstrap_design` | Kappa/ICC, paired reader-average, two-way bootstrap design | ______ | ______ | ______ | OPEN |
| S-24 | `statistics.alpha`, `ci_level`, `non_inferiority_margin` | Alpha, CI level, and the three proposed margins (I8 freeze) | ______ | ______ | ______ | OPEN |
| S-25 | `statistics.counts`, `subgroups`, `hidden_stratification`, `missing_data` | Bland–Altman counts, subgroups, hidden stratification, missing-data handling | ______ | ______ | ______ | OPEN |
| S-26 | `statistics.agent_calibration` | Agent calibration set, metrics, recalibration trigger, logistics fallback | ______ | ______ | ______ | OPEN |
| S-27 | `stopping_rules` | All stop rules, including no enrolment before APPROVED + signed | ______ | ______ | ______ | OPEN |
| S-28 | `gates.forward` | Forward gates **and** resolution of stale values vs frozen gate v2 (I9) | ______ | ______ | ______ | OPEN |
| S-29 | `gates.reverse`, `gates.agreement`, `gates.agent`, `gates.release`, `gates.fail_closed` | Reverse/agreement/agent gates, human release, fail-closed rule | ______ | ______ | ______ | OPEN |
| S-30 | `reporting.guidelines`, `required_tables`, `claims_boundary` | CLAIM 2024 / TRIPOD+AI / STARD-AI mapping; no clinical claim | ______ | ______ | ______ | OPEN |
| S-31 | `agent_policy` | Human reference standard, no agent sign-off, abstention, audit flags | ______ | ______ | ______ | OPEN |
| S-32 | `human_gates` | Every human gate retained (approval, ethics/DUA, enrolment, compensation, unblinding, release, test945) | ______ | ______ | ______ | OPEN |
| S-33 | `pre_registration.registry`, `freeze_fields`, `status`, `id`, `url` | OSF route, freeze fields, truthful status/id/url after human submission (blank now) | ______ | ______ | ______ | OPEN |
| S-34 | `signoffs.*`, `status` | Both names + UTC date filled by humans; human-only DRAFT→APPROVED after all prerequisites | ______ | ______ | ______ | OPEN |
| S-35 | R4 v1 text + OSF diff | Adopt R4 protocol v1 text as the reviewed content and complete field-by-field OSF diff against the frozen SHA | ______ | ______ | ______ | OPEN |
| S-36 | Ethics/DUA + compensation | Record the controlled ethics/DUA/no-PHI determination and the compensation decision before enrolment | ______ | ______ | ______ | OPEN |

**Sign-off count:** 36 items (S-01 … S-36), all **OPEN**. No item is signed by this packet.

---

## 2. OSF pre-registration text template (blank id/url)

Use for human-only OSF entry. Starting from scratch is recommended; if a project is used, inspect every attached file. Upload sanitized protocol material only — never PHI, candidate records, `readers.csv`, `key.json`, source mappings, private signatures, or test945.

```
Registry:                         OSF
Registration type:                [ ] Secondary Data Preregistration
                                  [ ] General Preregistration
                                  [ ] Other: ____________________
Title:                            ______________________________________________
Registration ID:                  ____________________   <-- BLANK, human fills after submit
Public URL:                       ____________________   <-- BLANK, human fills after submit
Submitted UTC:                    ____________________   <-- BLANK
Registration state:               [ ] NOT_SUBMITTED (current)  [ ] SUBMITTED  [ ] ACCEPTED
Frozen protocol SHA-256:          ____________________   (draft reference: d8975503...b8bdec)
Embargo / public setting:         ____________________
Contributors (human only):        ____________________
```

**Field map to paste from `protocol.json` (do not invent values):**

| OSF section | Source in protocol.json | Value / paste status |
|---|---|---|
| Study design | `objectives`, `hypotheses` | [ ] pasted |
| Primary outcomes (forward) | `endpoints.primary`, `endpoints.primary_definition`, `endpoints.secondary` | [ ] pasted |
| Primary outcomes (reverse) | `endpoints.reverse_primary` | [ ] pasted |
| Eligibility | `readers.eligibility`, `readers.experience_mix` | [ ] pasted |
| Sampling / case selection | `case_selection` (sizes, strata, controls, exclusions) | [ ] pasted |
| Blinding & sessions | `blinding`, `reading_sessions` | [ ] pasted |
| Washout | `washout_days`, `washout_rule` (>=21 days) | [ ] pasted |
| Consensus / dissent | `consensus` | [ ] pasted |
| Analysis plan | `statistics` (agreement, effect, bootstrap, margins, missing data, agent calibration) | [ ] pasted |
| Multiplicity / gates | `endpoints.multiplicity`, `gates` | [ ] pasted |
| Stopping rules | `stopping_rules` | [ ] pasted |
| Registration type | `pre_registration.registry` | [ ] selected |

**Human completion checklist:**

- [ ] Protocol content, endpoints, margins, reader rules, blinding/washout, consensus, statistics, gates, stop rules resolved by owner + lead.
- [ ] I9 gate mismatch resolved explicitly (update to gate v2 **or** declare protocol values reader-review-only with gate v2 tracked separately).
- [ ] Field-by-field diff against frozen protocol completed; no field edited after submission.
- [ ] Sanitized materials only; no names, signatures, PHI, keys, or private records.
- [ ] Actual id/url/state/date/SHA recorded truthfully; then and only then set `pre_registration.id`, `.url`, `.status` in the controlled copy.
- [ ] Amendments later are dated, justified, and human-controlled; no endpoint/case/gate additions after unblinding.

---

## 3. Ethics / DUA determination checklist (human-only)

No agent or investigator may self-declare exemption. Record determinations in a controlled attachment or approved copy only — never in Git, chat, or sprint logs. Unknown provenance, possible PHI, missing redistribution rights, or scope change = **STOP**.

| Check (per source: HEMIT, maxpmx/OOD, each control, any added source) | HEMIT | maxpmx/OOD | Negative/blank controls | Added source |
|---|---|---|---|---|
| Source/version/custodian identified | [ ] | [ ] | [ ] | [ ] |
| Original ethics/consent context verified | [ ] | [ ] | [ ] | [ ] |
| License/DUA permits reader display + redistribution | [ ] | [ ] | [ ] | [ ] |
| Attribution and commercial-use limits recorded | [ ] | [ ] | [ ] | [ ] |
| Permitted derived outputs (renders, screenshots) confirmed | [ ] | [ ] | [ ] | [ ] |
| Retention/deletion and cross-border limits recorded | [ ] | [ ] | [ ] | [ ] |
| IRB/HRPP outcome (review / exemption / non-human-subjects) recorded | [ ] | [ ] | [ ] | [ ] |
| Consent/waiver/limited-review conditions recorded | [ ] | [ ] | [ ] | [ ] |
| Reader-response/professional-metadata study determination recorded | [ ] | [ ] | [ ] | [ ] |
| No-PHI inspection of pixels, labels, burned-in text, filenames, EXIF/DICOM/TIFF, free text | [ ] | [ ] | [ ] | [ ] |
| Opaque reader IDs; source mapping sealed | [ ] | [ ] | [ ] | [ ] |
| Incident route and secure role-based storage confirmed | [ ] | [ ] | [ ] | [ ] |

**Determination record (blank):** type ____ · controlled reference ____ · date ____ · covered sources/activities ____ · PHI/redistribution status ____ · decision-maker (human) ______.

- [ ] Human owner engaged HRPP/IRB, privacy, legal, and each data custodian.
- [ ] Determinations cover existing image data **and** new reader-response research.
- [ ] No determination numbers/private documents pasted into chat/Git.

---

## 4. Reader enrollment + COI / compensation checklist (human-only)

Agents may prepare blank templates only. No person may be contacted, screened, selected, nominated, enrolled, or scheduled by an agent. Counts at preparation: **0 contacted, 0 applicants, 0 selected, 0 enrolled.**

| Item | Required before enrolment | State |
|---|---|---|
| Named human protocol owner | Appointed by owner | [ ] OPEN |
| Named human pathologist lead | Verified AP qualification, nuclear-IF competence, virtual-staining review, independence, availability | [ ] OPEN |
| Reader pool | Min 3 / target 5 full; 2–3 pilot; one less-experienced + one experienced | [ ] OPEN |
| Eligibility verification | Board-certified/eligible pathologist or owner-recorded equivalent; both modalities; no model-development role; two sessions >=21 days apart | [ ] OPEN |
| COI: employment | Declared before enrolment | [ ] OPEN |
| COI: relevant AI/pathology consultancies | Declared | [ ] OPEN |
| COI: equity/financial interest | Declared | [ ] OPEN |
| COI: prior involvement with this model | Declared | [ ] OPEN |
| COI: relationship to sponsor | Declared | [ ] OPEN |
| COI adjudication | Human owner records accept/manage/exclude + rationale | [ ] OPEN |
| Compensation | Amount/range, cap, funding source, payer, currency, milestones recorded by human **before** offer/enrolment | [ ] OPEN |
| Contract/scope | Independence, no result-contingent bonus, IP/publication, withdrawal terms | [ ] OPEN |
| `readers.csv` | Human registers rater IDs only; no names in reader pack | [ ] OPEN |
| Training | Human lead delivers training on non-study synthetic/public cases; readiness quiz passed | [ ] OPEN |
| Enrolment record | Human-only; audit fields kept off-repo | [ ] OPEN |

**Signature/authorisation (blank):** enrolment authorizer (human) ____________ · date UTC ________ · compensation approver ____________ · COI adjudicator ____________.

- [ ] No agent promised compensation, contacted a candidate, or adjudicated COI.
- [ ] No candidate names, CVs, references, or emails stored in this repository.

---

## 5. Blinding / washout / schedule checklist

| Control | Requirement | State |
|---|---|---|
| Balanced A/B | 12 real in slot A / 12 in slot B per direction; seed recorded (`20261124` per pilot plan) | [ ] OPEN |
| Sealed key | `key.json` sealed; SHA-256 in `pack.json`/coordinator log; not opened | [ ] OPEN |
| Reader-facing files | `schedule.csv` + `scoring_sheet.csv` only; no `cases.csv`/`key.json`/`readers.csv` | [ ] OPEN |
| Metadata | Filenames/EXIF stripped; display size/windowing normalized; no model/prompt/checkpoint ids | [ ] OPEN |
| Independent first read | No agent suggestion, pair info, aggregate, feedback, or other-reader scores | [ ] OPEN |
| No paired display | Real/synthetic not shown side-by-side or adjacently | [ ] OPEN |
| Session 2 | Complementary slot; same reader; no feedback before lock | [ ] OPEN |
| Washout | >=21 full days from session 1 end, proven by UTC timestamps | [ ] OPEN |
| Fatigue guard | Pre-set cases/sitting, logged breaks, stop on self-report | [ ] OPEN |
| Score lock | All sheets locked + hashed; lock manifest (sheet/pack/key SHA, lock UTC, human record) | [ ] OPEN |
| Unblinding | Authorized human only, after verified lock/hash; agents never open keys | [ ] OPEN |
| Fail-closed | Any leak/adjacency = stop, rebuild from scratch, log incident | [ ] OPEN |

**Schedule skeleton (fill with actual UTC dates after enrolment; do not use stale absolute dates):**

| Wave | Reader code | Session 1 UTC | Earliest session 2 UTC (S1 + 21 full days) | Actual session 2 UTC | Washout verified |
|---|---|---|---|---|---|
| W1 | ______ | ______ | ______ | ______ | [ ] |
| W1 | ______ | ______ | ______ | ______ | [ ] |
| W2 | ______ | ______ | ______ | ______ | [ ] |
| W2 | ______ | ______ | ______ | ______ | [ ] |
| W3 | ______ | ______ | ______ | ______ | [ ] |

- [ ] Schedules approved by a human; actual timestamps recorded in `readers.csv`.
- [ ] Reader who cannot meet 21 days skips session 2; washout never shortened.

---

## 6. Deferral and DRAFT notice (explicit)

- **Signatures are deferred.** `signoffs.protocol_owner`, `signoffs.human_pathologist_lead`, and `signoffs.date_utc` remain **empty**. No signature in this packet is real or implied.
- **The protocol remains DRAFT.** `protocol.json` stays `"status": "DRAFT"`; `pre_registration.id`/`.url` remain empty and `.status` remains `NOT_SUBMITTED`. Only a human may set `APPROVED`, and only after both signatures + OSF id/url exist.
- **No reader enrolment until signed.** No contact, screening, selection, enrolment, training, real pack, key access, test945 read, or non-dry harness run may occur before APPROVED + both signatures.
- The owner attestation of 2026-12-10 approves content and intermediate stages; it is **not** a substitute for the named signatures the harness validates.
- This packet is agent-prepared logistics only and does **not** change claims, gates, protocol status, or any evidence row.

---

## 7. Unresolved items blocking H1 closure

| ID | Blocker | Who must act | Status |
|---|---|---|---|
| B-01 | `protocol.json` still `DRAFT`; harness refuses non-dry runs | Human owner + lead (after prerequisites); agent may not flip | OPEN |
| B-02 | `signoffs.protocol_owner` empty | Named human protocol owner | OPEN |
| B-03 | `signoffs.human_pathologist_lead` empty | Named human pathologist lead | OPEN |
| B-04 | `signoffs.date_utc` empty | Both humans | OPEN |
| B-05 | `pre_registration.id` empty | Human owner/lead on OSF | OPEN |
| B-06 | `pre_registration.url` empty | Human owner/lead on OSF | OPEN |
| B-07 | `pre_registration.status` still `NOT_SUBMITTED` | Human after OSF submission | OPEN |
| B-08 | Named protocol owner not formally appointed | Human owner | OPEN |
| B-09 | Named human pathologist lead not appointed/verified | Human owner | OPEN |
| B-10 | Ethics/DUA/no-PHI/redistribution determination absent for HEMIT, maxpmx/OOD, controls | Human owner + HRPP/IRB/privacy/legal/data custodian | OPEN |
| B-11 | Compensation amount/range, cap, and funding source not recorded | Human owner | OPEN |
| B-12 | I9: protocol `gates.forward` stale vs frozen gate v2; contradiction unresolved | Human owner + lead decide update vs reader-review-only declaration | OPEN |
| B-13 | I8: non-inferiority margins not formally frozen/accepted | Human owner + lead before OSF/unblinding | OPEN |
| B-14 | Readers not recruited/enrolled/trained (0 enrolled; eligibility, COI, training open) | Human owner (agents cannot) | OPEN |
| B-15 | OSF registration not submitted; field-by-field diff not completed | Human owner + lead | OPEN |
| B-16 | Harness gaps: score-lock/hash + human unblinding-authorization not implemented; R4 contract suite and washout-timestamp enforcement open | Engineering/agent prepares; human reviews; blocks non-dry use | OPEN |
| B-17 | R4 sign-off checklist all items open | Humans (and agents for prep items) per `R4_SIGNOFF_CHECKLIST.md` | OPEN |

**H1 closure status: PENDING.** Owner-approved / signature-deferred is not closed.

---

## 8. Packet integrity

This packet's body digest (all content above this heading, i.e., excluding this section) is recorded below. Any embedded full-file digest would change the digest, so the full-file value is recorded in the companion manifest `H1_SIGNOFF_PACKET_20261210.sha256` and in the task report.

- Body SHA-256 (sections 1–7): `e39cd116206f05b5f7529a9e6f429227cb06ce79c99a1c52583fe716d34aa9eb`
- Companion full-file manifest: `docs/review_protocol/H1_SIGNOFF_PACKET_20261210.sha256`
- Source protocol SHA-256: `d89755038035ee5f91a2e4a0865b2a2012bf1f98c938671e55b4eb7209b8bdec` (unchanged, still DRAFT)

<!-- BODY-END -->
