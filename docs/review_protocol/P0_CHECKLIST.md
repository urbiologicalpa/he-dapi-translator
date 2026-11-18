# P0 checklist — pre-registration, ethics, and human sign-off

Task: S1-005. Protocol: `docs/review_protocol/protocol.json` (status **DRAFT**,
version 0.3). This checklist is **fail-closed**: any unchecked box on a P0 item
blocks reader enrollment and any non-dry-run.

Every item marked `HUMAN` must be performed by a named human. Agents may prepare
drafts and links but may not sign, enroll, approve, or declare ethics status.
Do not paste names, signatures, PHI, IRB numbers, or tokens into chat or sprint
logs; record them only in the controlled copies.

Legend: `[ ]` open · `HUMAN` human-only action · `AGENT` may prepare, human confirms.

## 1. Scope freeze

- [ ] AGENT: protocol fields complete and valid; `validation_errors() == []`.
- [ ] HUMAN: confirm direction scope (both directions; reverse stays "H&E-like
      visualization").
- [ ] HUMAN: confirm the pilot is **not** release evidence and cannot be cited
      as model validation.
- [ ] AGENT: record protocol SHA-256 in the P1 kickoff note (not in this file
      until frozen).

## 2. Pre-registration (OSF or equivalent)

- [ ] HUMAN: decide registry (default OSF) and create the project.
- [ ] HUMAN: enter these frozen fields (from `protocol.json`):
      objectives, hypotheses, primary/secondary endpoints, case selection and
      stratification, reader eligibility, blinding, washout, consensus method,
      statistics, non-inferiority margins, gates, stopping rules.
- [ ] HUMAN: record the pre-registration ID and public URL.
- [ ] HUMAN: paste ID/URL into `pre_registration.id` and `pre_registration.url`.
- [ ] HUMAN: set `pre_registration.status` after submission
      (`SUBMITTED` / `ACCEPTED`), never before.
- [ ] HUMAN: confirm no field was edited after submission; amendments must be
      timestamped and justified.

OSF field map:

| OSF field | Source in protocol.json |
|---|---|
| Study design | `objectives`, `hypotheses` |
| Primary outcomes | `endpoints.primary`, `endpoints.reverse_primary` |
| Eligibility | `readers.eligibility` |
| Sampling | `case_selection` |
| Blinding | `blinding`, `reading_sessions` |
| Analysis plan | `statistics`, `gates` |
| Stopping rules | `stopping_rules` |
| Registration type | `pre_registration.registry` |

## 3. Ethics / DUA determination

- [ ] HUMAN: determine whether the public de-identified HEMIT/maxpmx data
      require IRB review, exemption, or are non-human-subjects research.
- [ ] HUMAN: confirm no PHI; confirm de-identification and redistribution terms.
- [ ] HUMAN: determine DUA status for each source used in the pilot
      (in-domain, OOD, controls).
- [ ] HUMAN: record the determination reference in the controlled protocol copy.
- [ ] AGENT: keep this file free of identifying determination numbers.
- [ ] HUMAN: confirm the reader-facing pack contains no source-identifying
      metadata beyond the pre-registered `stratum_code`.

## 4. Sign-off instructions (HUMAN only)

1. HUMAN protocol owner reviews the frozen DRAFT and the P0 checklist.
2. HUMAN pathologist lead reviews endpoints, rubric, washout, and adjudication.
3. HUMANs resolve every open `HUMAN` item and every disagreement.
4. HUMANs sign the controlled copy of `protocol.json`:
   `signoffs.protocol_owner`, `signoffs.human_pathologist_lead`,
   `signoffs.date_utc`.
5. HUMAN sets `"status": "APPROVED"` **only after** steps 1–4.
6. AGENT then re-runs validation and records the approved SHA-256.
7. AGENT must never set `APPROVED`, never fill signoffs, and never contact
   readers.

- [ ] HUMAN: protocol owner signed.
- [ ] HUMAN: pathologist lead signed.
- [ ] HUMAN: status changed to APPROVED (not by an agent).
- [ ] AGENT: post-approval `validation_errors()` empty and SHA recorded.

## 5. Reader registration and COI

- [ ] HUMAN: recruit readers; target 5, minimum 3 in the full study; 2–3 in the
      pilot.
- [ ] HUMAN: verify eligibility (pathologist qualification, experience band,
      no model-development role, availability for both sessions).
- [ ] HUMAN: collect COI declarations: employment, relevant consultancies,
      equity/financial interest, prior model involvement, sponsor relationship.
- [ ] HUMAN: adjudicate any material COI; record decision.
- [ ] HUMAN: register `readers.csv` (rater IDs only; no names in the pack).
- [ ] HUMAN: confirm compensation decision and source before enrollment.
- [ ] HUMAN: deliver reader training; confirm the rubric was understood.
- [ ] AGENT: may generate blank registration and COI templates only.

## 6. Calibration set (LLM pre-read)

- [ ] AGENT: assemble a human-graded calibration subset, disjoint from any
      prompt-development cases.
- [ ] HUMAN: grade the calibration subset (or approve a human-graded subset).
- [ ] AGENT: hold out a second human-graded set for the post-calibration check.
- [ ] AGENT: report kappa, sensitivity, specificity, F1, ECE.
- [ ] HUMAN: decide whether the agent layer may exceed logistics
      (threshold: kappa >= 0.4 with acceptable CIs).
- [ ] AGENT: if the threshold is not met, keep agents logistics-only.

## 7. Dry-run reproduction

- [ ] AGENT: `PYTHONPATH=. .venv/bin/python -c` load protocol and print
      `validation_errors()`; expect `[]`.
- [ ] AGENT: build a synthetic tiny pack in `/tmp` (never real cases) and run:
      `PYTHONPATH=. .venv/bin/python -m scripts.review.run_multiagent_review dry-run --protocol docs/review_protocol/protocol.json --pack <tmp pack> --out <tmp out>`
- [ ] AGENT: expect `DRY_RUN_COMPLETE`, `human_gate: PENDING`, abstentions equal
      pre-reads offline, `audit.flag_count == 0`.
- [ ] AGENT: run `PYTHONPATH=. .venv/bin/python -m pytest tests/test_review_harness.py -q`.
- [ ] HUMAN: read the dry-run summary and confirm it is logistics-only.

## 8. Fail-closed checks (must all pass before any non-dry-run)

- [ ] Protocol `status == APPROVED` and all three signoffs non-empty.
- [ ] `pre_registration.id` and `.url` non-empty.
- [ ] `washout_days >= 21` and each reader's session timestamps prove it.
- [ ] `case_selection.test945 == false`; test945 is untouched.
- [ ] Blinding verification PASS on the pack (`verify_blinding`).
- [ ] No forbidden tokens in `cases.csv`, `readers.csv`, `schedule.csv`,
      `scoring_sheet.csv`.
- [ ] Key sealed; `key.json` hash recorded; no human has opened it.
- [ ] Readers registered, COI declared, training complete.
- [ ] Ethics/DUA determination recorded.
- [ ] Agent layer calibrated or restricted to logistics.
- [ ] No reader contact, no enrollment, no unblinding by an agent.

If any box is open: **STOP**. Write the blocker in `docs/program/TASKS.json`
and ask the human owner.
