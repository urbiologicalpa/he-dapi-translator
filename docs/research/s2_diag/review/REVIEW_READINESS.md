# Review readiness plan — S3-020

Status: **PLANNING ONLY — H1 PENDING — NOTHING APPROVED**
Date: 2026-11-26 (UTC)
Owner: review-coordinator
Scope: process, pack prerequisites, dependencies, fail-closed controls, and audit trail.
Non-actions in this task: no protocol status change, no sign-off, no reader contact or
enrollment, no key opening, no real-case pack built, no test945, no GPU, no network,
no code, no `TASKS.json`/`BOARD.md`/`LIVE_STATE.md`/`TRACKER.md`/`CLAIMS.md`, no git.

This plan is written so that, the moment H1 is signed, the review can move on a
pre-agreed path. It does **not** assert that H1 will pass, that readers exist, or that
the current model is releasable.

---

## 0. Bottom line

| Item | State on 2026-11-26 |
|---|---|
| Protocol `docs/review_protocol/protocol.json` | `status = DRAFT`, `validation_errors() = []`, SHA-256 `d8975503…b8bdec` |
| H1 (user + human pathologist lead approval) | **PENDING**; deferred 2026-11-18 until a pathologist lead is available |
| OSF pre-registration | `NOT_SUBMITTED`; `id` and `url` empty |
| Ethics/DUA determination | not recorded (human-only item) |
| Sign-offs | all three fields empty |
| Readers | **0 contacted, 0 enrolled**; recruitment is a human action and is blocked on H1 |
| Harness | `tests/test_review_harness.py`: **16 passed** (run 2026-11-26, 0.20 s) |
| Model verdict | **DO_NOT_PROMOTE** for M1/M2/M2b/M2c; gate v2 count/split/merge fail |
| Review scope allowed now | diagnostic/pilot planning and dry-run only; **no release claim** |

**H1 remains pending. No protocol approval, sign-off, enrollment, unblinding, or release
decision exists or is implied by this document.**

---

## 1. Exact H1 inputs and protocol fields

H1 is a single human gate with two signers: the **protocol owner** (user side) and the
**human pathologist lead**. Names may be recorded by role in planning; actual names go
only into the controlled approved copy, never into chat or sprint logs
(`protocol.json`, `signoffs.instructions`).

### 1.1 Inputs required before H1 can be signed

| # | Input | Who provides it | Where it is recorded | Blocks |
|---|---|---|---|---|
| I1 | Named protocol owner (human) and named human pathologist lead | User | Controlled `protocol.json` signoff block | H1, enrollment |
| I2 | Confirm direction scope: both directions; reverse stays "H&E-like visualization" | User + pathologist lead | `protocol.json` `direction`, `gates.reverse` | H1, pack |
| I3 | Confirm the pilot is **not** release evidence and cannot be cited as validation | User + pathologist lead | `P0_CHECKLIST.md` §1; protocol `reporting` | H1, any later claim |
| I4 | OSF project created; pre-registration ID and public URL | User | `pre_registration.id`, `.url`, `.status` | H1, freeze |
| I5 | Frozen content submitted to OSF (objectives, endpoints, selection, readers, blinding, washout, consensus, statistics, gates, stopping rules) | User | OSF + `pre_registration.freeze_fields` | H1, pack selection |
| I6 | Ethics/DUA determination for each source used (in-domain, OOD, controls): IRB/exempt/non-human-subjects, no PHI, redistribution terms | User | Controlled protocol copy / determination record | Enrollment |
| I7 | Compensation decision and source | User | Controlled record; `readers.compensation` is already marked HUMAN | Enrollment |
| I8 | Freeze the non-inferiority margins (currently marked "proposed for human approval") | User + pathologist lead | `statistics.non_inferiority_margin` | H1 |
| I9 | Resolve the stale model-gate values in the protocol (see §1.3) | User + pathologist lead | `gates.forward` | H1 |
| I10 | Approve reader eligibility, rubric, washout, adjudication, and training plan | Pathologist lead | `readers`, `reading_sessions`, `consensus` | H1, enrollment |
| I11 | Agree the COI adjudication role and no-model-development rule | Pathologist lead | `readers.coi_handling` | Enrollment |
| I12 | Sign-off date (UTC) | Both | `signoffs.date_utc` | H1 |

The pathologist lead is specifically needed for I2, I3, I8, I9, I10, I11. The user is
needed for I1, I4, I5, I6, I7 and co-signs the rest. No agent may fill any of these.

### 1.2 Fields that must change for DRAFT → APPROVED

The validator in `src/review/protocol.py` (`validation_errors`, lines 157–214) only
permits `APPROVED` when all of the following are true. The first six are currently
missing; the rest are already satisfied and must not regress.

| Field | Current | Required at APPROVED | Human action |
|---|---|---|---|
| `status` | `"DRAFT"` | `"APPROVED"` | Human sets only after I1–I12 |
| `pre_registration.id` | `""` | non-empty OSF ID | Human pastes |
| `pre_registration.url` | `""` | non-empty public URL | Human pastes |
| `signoffs.protocol_owner` | `""` | non-empty | Human signs |
| `signoffs.human_pathologist_lead` | `""` | non-empty | Human signs |
| `signoffs.date_utc` | `""` | non-empty UTC date | Human records |
| `pre_registration.status` | `"NOT_SUBMITTED"` | `"SUBMITTED"` or `"ACCEPTED"` after submission | Human |
| `washout_days` | `21` | `>= 21` | already valid; do not lower |
| `case_selection.test945` | `false` | `false` | already valid; do not change |
| `readers.min_readers` | `3` | `>= 3` | already valid |
| `agent_policy.llm_can_sign_off` | `false` | `false` | already valid |
| `agent_policy.human_reference_standard` | `true` | `true` | already valid |
| `consensus.force_consensus` | `false` | `false` | already valid |
| `consensus.preserve_dissent` | `true` | `true` | already valid |
| `statistics.bootstrap` | `2000` | `>= 1000` | already valid |
| `updated_utc` | `2026-11-17T00:00:00Z` | approval timestamp | Human/controlled edit |

The six required fields above are exactly what
`test_approved_protocol_requires_signoffs` (lines 60–74) and
`test_approved_protocol_rejects_short_washout` (lines 77–94) exercise.

### 1.3 Pre-approval content issue that must be resolved, not silently edited

`protocol.json` `gates.forward` still carries legacy values:

- `micro_f1_min: 0.166` (frozen gate v2 is `1.25 × legacy_registered = 0.3256`)
- `split_max: 0.0737` (M2c gate uses `<= 0.0640`)
- `merge_max: 0.0759` (M2c gate uses `<= 0.0627`)

The frozen gate hash is `15497d67…ba2702`
(`docs/research/control_matrix/gate_v2.txt`, SHA `a51cb023…e7e7f`). Approving the
protocol as-is would freeze inconsistent model thresholds. Before H1, the humans must
choose one of:

1. update `gates.forward` to the frozen gate-v2 values (preferred if the protocol is
   meant to carry model gates), or
2. explicitly state in the protocol that `gates.forward` is **reader-review only** and
   model gate v2 is tracked separately, leaving the numbers untouched.

This is a human content decision. Agents must not change it. Until resolved, H1 should
not be treated as ready.

### 1.4 Missing field to add (recommended, human decision)

There is no structured field for the ethics/DUA determination or its reference. P0 §3
requires it to be recorded in the controlled copy. Before approval, add a
`determinations` block (or an equivalent controlled attachment) with: determination
type, reference, date, sources covered, PHI/redistribution status. It is not required by
the current validator, but it is required by the checklist and by enrollment.

---

## 2. Minimal pilot pack — 24 cases per direction

This is the P1 pilot, not release evidence. It calibrates the rubric, estimates variance
for the full-study N, and checks for unreadable strata. It cannot pass or fail the model.

### 2.1 Inclusion (per direction: `he2dapi`, `dapi2he`)

| Block | Count | Rule | Analysis role |
|---|---:|---|---|
| In-domain grid | 18 | 3 density tertiles × 3 intensity tertiles × 2 replicates | Primary pilot variance |
| Negative/blank | 3 | 1 blank field, 1 nuclear-poor field, 1 non-nuclear tissue field | Invented-structure screen |
| OOD | 3 | 1 per density tertile from the OOD source | Diagnostic screen only |
| **Total** | **24** | | |

- The 18 in-domain cells are 2 cases each: one from source group S1 and one from S2 when
  both exist. If only one in-domain source exists, record the single-source limitation;
  never fabricate a split.
- Density = nuclei/mm² proxy; intensity = mean nuclear signal. Tertile cut points are
  computed on the **registered validation pool** and frozen in the manifest before any
  reader sees a case. The same cut points are reused for the full study.
- OOD and blank/negative rows are excluded from primary pilot variance and reported
  separately; they are flagged only in the sealed key.
- `test945` is excluded at load time (`case_selection.test945 = false`).
- Exclusion is only for pre-registered technical failure (corrupt file, failed
  registration), recorded before unblinding. Never exclude because it makes the model
  look worse.

### 2.2 Blinding

- Per direction, exactly 12 cases have real in slot A and 12 in slot B
  (`build_pack` assigns `len//2`).
- Sealed `key.json` holds slot truth, source paths, strata, and seed. Its SHA-256 is
  written into `pack.json`; it is opened only after all scores are locked and hashed.
- `--copy-files` copies images to opaque `A`/`B` names and strips original filenames.
- No paired side-by-side display; no model identity, checkpoint, prompt, or version in
  reader-facing files.
- `stratum_code` is opaque (`S01`, `S02`, …); it is not decoded in the reader pack.
- Any leak or paired adjacency is a fail-closed stop: rebuild from scratch and log the
  incident.

### 2.3 Washout and randomization

- `washout_days = 21` (protocol minimum). Session 2 for a given reader starts at least
  21 **full** days after that reader's session 1 ends, verified from timestamps.
- Seed `20261124`, one seed per direction; record it in the build log.
- Reader session slots alternate by `rater_id` parity (`R01` A→B, `R02` B→A, …), giving
  crossover across readers. Display order is shuffled per reader/session.
- If a reader cannot meet 21 days, they skip session 2; never shorten the washout.

### 2.4 Storage and access

| File | Audience | Contents |
|---|---|---|
| `cases.csv` | Coordinator only | `case_uid, A, B, stratum_code` (master A/B list) |
| `key.json` | Coordinator only, sealed | slot truth, source paths, strata, seed, manifest hashes |
| `readers.csv` | Coordinator only | rater IDs, slots, washout, session timestamps |
| `schedule.csv` | Reader-facing | `rater_id, session, display_order, case_uid, slot, image, stratum_code` |
| `scoring_sheet.csv` | Reader-facing | forward or reverse endpoint columns from `src/review/pack.py` |
| `pack.json` | Coordinator | `pack_id, direction, seed, n_cases, n_readers, key_sha256` |

Reader-facing files contain no source, model, prompt, checkpoint, or `he2dapi`/`dapi2he`
token (`FORBIDDEN_PUBLIC_TOKENS`, `src/review/pack.py` lines 16–27).

### 2.5 Manifest + SHA

Coordinator manifest is JSONL, one row per parent case, with at minimum:

```json
{"case_id":"...","group_id":"...","parent_id":"...","source_group":"S1",
 "density_tertile":"D1","intensity_tertile":"I2","control_type":"in_domain",
 "direction":"he2dapi","real":"<path>","synth":"<path>","stratum":"D1_I2_S1"}
```

- Manifest SHA-256 is stored in `key.json` (`manifest_sha256`), and a canonical payload
  hash is stored in `manifest_payload_sha256`.
- Key SHA-256 is stored in `pack.json` (`key_sha256`) and the coordinator build log.
- Record: manifest SHA, key SHA, seed, direction, builder, UTC time, harness commit/SHA,
  and `verify_blinding` result. Result files are immutable; new dated files only.

### 2.6 What can be pre-built now, without sign-off

| Can start now (agent, read-only / dry-run) | Must wait for H1 / human |
|---|---|
| Freeze the manifest schema and column contract | Selecting/copying real case files into a reader pack |
| Compute density/intensity tertile cut points on the registered validation pool and record the script + SHA | Declaring the cut points final for pre-registration (needs OSF freeze) |
| Draft the coordinator selection list as metadata only (IDs, strata, control type), no reader-facing images | Sealing a key for real readers |
| Prepare blank `readers.csv`, `schedule.csv`, `scoring_sheet.csv`, COI and training templates | Filling real rater IDs or session timestamps |
| Build a tiny synthetic pack in `/tmp` and run `dry-run` + `verify` | Any non-dry run |
| Re-run the 16 harness tests and record the count | Enrollment, training delivery, session 1 |
| Write the audit-log schema and incident template | Opening `key.json`, unblinding, analysis |
| Draft the pilot analysis script invocation | Running analysis on real scores |

Rationale: building the real pack and sealing a key before the OSF freeze would let the
selection change after pre-registration, which the stopping rules forbid. Metadata-only
selection and cut-point computation are reversible and do not contact readers.

---

## 3. Dependencies and realistic timeline

### 3.1 Hard dependency graph

```
H1 (owner + pathologist lead sign)
  ├─> protocol status APPROVED + SHA recorded (human)
  │     └─> non-dry-run allowed by harness
  ├─> OSF submitted/frozen (id + url) ──> selection/cut points frozen
  ├─> ethics/DUA determination ──┐
  ├─> compensation decision ─────┼─> reader enrollment (human)
  └─> rubric/training approved ──┘        └─> training complete
                                                └─> session 1
                                                      └─> >=21 full days washout
                                                            └─> session 2
                                                                  └─> scores locked + hashed
                                                                        └─> HUMAN unblinds key
                                                                              └─> analysis
                                                                                    └─> pilot variance report
                                                                                          └─> full-study N (human)
                                                                                                └─> full MRMC 80–120/direction
                                                                                                      └─> H5 release decision
```

Model track is independent: S3-021 → H8 → S3-022. Review readiness does not block the
model diagnostics, but **release** requires both directions to pass and H5. A pilot
result never substitutes for the full MRMC.

### 3.2 What blocks what

| Blocker | Blocks | Owner |
|---|---|---|
| H1 unsigned | Any non-dry run; enrollment; real pack; OSF freeze | User + pathologist lead |
| OSF id/url missing | `APPROVED` validation; selection freeze | User |
| Ethics/DUA not recorded | Enrollment | User |
| Compensation undecided | Enrollment | User |
| Reader availability unknown | Session 1 date; everything downstream | User / coordinator |
| Session 1 not complete | Washout clock cannot start | Coordinator |
| <21 days since session 1 | Session 2 | Coordinator (timestamp check) |
| Scores not locked/hashed | Unblinding and analysis | Coordinator + human |
| Key not opened by human | Analysis | Human |
| Pilot not analyzed | Full-study N | Statistics role |
| Model gate v2 not passed | Release claim (pilot cannot fix it) | Model track + H5 |

### 3.3 Calendar with reader availability unknown

Use **T0 = the UTC date H1 is signed**. Absolute dates in `PILOT_PACK_PLAN.md` (Nov 24,
Dec 15, Dec 23) are now stale and must be re-based; do not reuse them.

| Phase | Relative to T0 | Earliest | Realistic | Depends on |
|---|---|---|---|---|
| H1 + OSF freeze + post-approval validation | T0 to T0+3 d | 3 d | 3–7 d | Owner + pathologist lead |
| Ethics/DUA + compensation | T0 to T0+14 d (can start pre-H1) | 7 d | 1–3 wk | Owner |
| Finalize metadata selection + pack build/verify | T0 to T0+5 d | 2 d | 3–7 d | Frozen OSF selection |
| Reader recruitment | T0 to T0+6 wk | 1 wk | 3–8 wk | Availability; main risk |
| Reader training | after ≥2 readers | 2–3 d | 1 wk | Rubric approval |
| Session 1 (wave 1) | after training | T0+1 wk | T0+3–8 wk | Readers ready |
| Washout | session 1 + 21 full days | 21 d | 21 d | Timestamp proof |
| Session 2 (wave 1) | earliest session 1 + 21 d | T0+4 wk | T0+7–12 wk | Same readers |
| Score lock + hash + human unblind | after last session 2 | 1–3 d | 1 wk | Coordinator + human |
| Pilot analysis + variance report | after unblind | 1 wk | 1–2 wk | Stats role |
| **Pilot complete** | | **~T0+5–6 wk** | **T0+8–13 wk** | |
| Full MRMC (80–120/direction) | after pilot N fixed | +6–10 wk | +8–14 wk | Readers, washout |
| Release decision | after full MRMC + both gates | | **~4–6 months post-H1** | H5 |

Notes:

- Minimum is set by the 21-day washout plus one session-2 window; it cannot be
  compressed. Recruitment is the dominant uncertainty.
- Pilot needs 2–3 readers; full study needs ≥3 (target 5). If fewer than 2 pilot readers
  are available, the pilot cannot proceed; if only 2, ICC is unstable and must be
  reported as such.
- Reader waves can stagger (R01/R02 first, R03 later), but each reader's own session 2
  still waits 21 days. Staggering shifts the analysis date, not the washout.
- The model track continues in parallel; a reader slip does not justify a model claim.

---

## 4. Fail-closed safeguards and audit trail

### 4.1 Enforced by the harness today (cite tests)

All 16 tests pass on 2026-11-26 (`tests/test_review_harness.py`, SHA `a811463f…2465`).

| Safeguard | Test (line) | Source enforcement |
|---|---|---|
| DRAFT is dry-run only; non-dry run raises | `test_protocol_draft_is_fail_closed` (50–57) | `Protocol.require_approved` (`protocol.py` 221–230); `ReviewOrchestrator.run` calls it (`orchestrator.py` 198) |
| APPROVED requires OSF id/url + all three signoffs | `test_approved_protocol_requires_signoffs` (60–74) | `validation_errors` (`protocol.py` 204–213) |
| APPROVED rejects washout <21 days | `test_approved_protocol_rejects_short_washout` (77–94) | `validation_errors` (`protocol.py` 208–209) |
| Pack is balanced 50/50 and contains no real/synthetic tokens | `test_build_pack_blinds_and_balances` (152–173) | `build_pack` (`pack.py` 217–255); `verify_blinding` (359–398) |
| Copied files hide original names | `test_build_pack_copy_files_hides_original_names` (176–191) | `_copy_case_files` (`pack.py` 154–163) |
| A leak in `cases.csv` raises | `test_verify_blinding_detects_leak` (194–206) | `FORBIDDEN_PUBLIC_TOKENS` (`pack.py` 16–27) |
| Dry-run is safe: offline agents abstain, human gate PENDING, zero flags | `test_orchestrator_dry_run_is_safe` (209–224) | `ReaderAgent.score` offline (`orchestrator.py` 51–63); `AuditAgent` (115–150) |
| Non-dry run on DRAFT is blocked | `test_orchestrator_non_dry_run_blocks_draft` (227–235) | `require_approved` (`protocol.py` 221–230) |
| Analysis refuses without explicit `--unblind` | — | `cmd_analyze` (`run_multiagent_review.py` 121–124) |

Additional harness properties:

- `AuditLog` is append-only JSONL with `payload_sha256` per entry (`orchestrator.py`
  23–40). Dry-run writes `audit_log.jsonl`, `agent_trace.jsonl`, and
  `review_summary.json` (209–224).
- `verify_blinding` re-reads all four CSVs and the sealed key; the key hash is returned
  for recording (`pack.py` 359–398).
- `build_pack` fails if the manifest is empty, has duplicate `case_id`s, or has identical
  real/synth paths (`pack.py` 135–143).
- Non-dry runs require a non-empty `readers.csv`; dry-run substitutes offline
  placeholders (`orchestrator.py` 181–195).

### 4.2 Enforced by process / checklist, not by code

These are real gaps that must be treated as human/coordinator controls:

| Control | Why code cannot close it | Owner |
|---|---|---|
| Ethics/DUA determination | No determination field in `protocol.json`; human/legal judgment | User |
| Reader eligibility and COI | Requires credentials and declarations; agents cannot enroll | Human |
| Actual 21-day gap | Harness checks configured `washout_days >= 21`, **not** the delta between `session_1_utc` and `session_2_utc` | Coordinator |
| Score lock before unblinding | `--unblind` only requires the flag; it does not prove scores were locked | Coordinator + human |
| OSF content matches the approved protocol | External registry; must be diffed by a human | User |
| Image-level leakage (EXIF, pixels, filenames inside files) | `verify_blinding` checks CSV tokens, not image metadata | Coordinator |
| Agent calibration before non-logistics use | Requires human-graded held-out set; agent output is logistics-only until kappa ≥0.4 | Human + agent |

### 4.3 Audit-trail deliverables

| Artifact | Produced when | Contains |
|---|---|---|
| Protocol SHA-256 | at approval | frozen `protocol.json` hash |
| `pack.json` | pack build | seed, n_cases, n_readers, `key_sha256` |
| `key.json` | pack build, sealed | slot truth; opened only after score lock |
| `audit_log.jsonl` | every orchestrator run | append-only actor/action/payload SHA |
| `agent_trace.jsonl` | dry-run / pre-read | per-case agent decisions and evidence refs |
| `review_summary.json` | orchestrator run | status, human gate, blinding result, audit flags |
| `readers.csv` | enrollment | rater IDs, slots, `session_1_utc`, `session_2_utc` |
| `stats.json` | analysis | kappa, ICC, bootstrap, subgroups |
| Incident log | any leak/washout/withdrawal | timestamp, cause, rebuild action |
| Pilot variance memo | analysis | `s_d`, ICC, action rate, proposed full N |

The dry-run summary must show `DRY_RUN_COMPLETE`, `human_gate: PENDING`,
`pre_read_abstentions == pre_reads`, and `audit.flag_count == 0` before any real pack is
considered ready (P0 §7).

---

## 5. What the current model verdict implies for review scope

Current evidence:

- M1, M2-CAL, M2b-SEP, and M2c-COUNT all returned **DO_NOT_PROMOTE** on gate v2.
- M2c e4: F1 `0.3494` (passes `0.3256`), density `0.9184` (passes `0.90`), p99 and blank
  pass, but count `0.4192` (>0.30), split `0.0724` (>0.0640), and merge `0.0658`
  (>0.0627) fail. Absolute merge counts rose, so this is not a denominator artifact.
- M4 found labels, registration, and the StarDist evaluator clean; the residual is a
  model-side count bias.
- Legacy remains the control. Test945 is sealed and unread.

Implications for the review:

1. **Scope is diagnostic/pilot only.** The review can characterize failure modes and
   calibrate the rubric; it cannot validate a releasable model. There is no candidate
   that has passed gate v2.
2. **No release claim, no clinical/diagnostic language.** The reverse direction remains
   "H&E-like visualization only." Do not ask readers whether it is "recovered H&E."
3. **Pilot is not release evidence.** Even a favorable pilot cannot override gate v2,
   cannot be cited in `CLAIMS.md` or the model card, and cannot authorize test945.
4. **Synthetic counterparts are diagnostic outputs.** If a pilot pack is ever built from
   current outputs, the key must record them as a frozen diagnostic pipeline, and the
   analysis must be framed as failure characterization/rubric calibration, not
   non-inferiority evidence for release.
5. **Release path is unchanged:** full 80–120 cases/direction MRMC, both directional
   gates, H5 human decision, and (only if gate v2 + human pilot pass) a single sealed
   test945 read. The review plan does not move any of these gates.
6. **Model track continues in parallel.** S3-021 → H8 → S3-022 is independent of H1;
   reader delays must not be used to justify an unverified model claim.

---

## 6. Artifact register (read-only inputs verified today)

| Artifact | SHA-256 |
|---|---|
| `docs/review_protocol/protocol.json` | `d89755038035ee5f91a2e4a0865b2a2012bf1f98c938671e55b4eb7209b8bdec` |
| `docs/review_protocol/P0_CHECKLIST.md` | `0c4212f5a262791a70f202230c4a172f1c0a01d8f660dc281aae97fd4f8a41c4` |
| `docs/review_protocol/PILOT_PACK_PLAN.md` | `17e03109b6964fde9e733c0f0e3a5023abeb84fe900a5e6b8744360a46f78129` |
| `tests/test_review_harness.py` | `a811463f4e6e6962776fb1f5c4743f4981422977b74dcbd98971720f16522465` |
| `src/review/protocol.py` | `9f9e9762b8fdf174f082ba14e2dcf342c0e3f0fd2f6dda7e501d8664380a7f25` |
| `src/review/pack.py` | `4ea946c4687ec3797321f7d6b3c662f75113116af4d7edf8201c817da69f60a9` |
| `src/review/orchestrator.py` | `de2f4ee5cd4134452a917dccee902fd4c319fa96317e27e20a7d9a63e0c624a9` |
| `src/review/stats.py` | `aea147366824b36e874d59e6a34c6149c7e00661b4c6751ce840c1d75263a80c` |
| `docs/research/control_matrix/gate_v2.txt` | `a51cb0232a11f9c9e7815b348071bcf7c98f52ff46d7700f07d3d13592fe7e7f` |
| `docs/research/control_matrix/SUMMARY.txt` | `f473dd0340b3514b7e790724a32e176c00d137b09aed9c19d03a57fb73e9a658` |

Verification command used: `sha256sum <paths>`; tests: `pytest tests/test_review_harness.py -q`
→ `16 passed in 0.20s`.

---

## 7. Reader-recruitment status note

- Readers contacted: **0**. Readers enrolled: **0**. Real `readers.csv`: **not created**.
- Recruitment is a HUMAN action (`readers.enrollment_human_action = "HUMAN"`) and is
  blocked on H1 + ethics/DUA + compensation.
- Pilot target: 2–3 readers. Full study: ≥3, target 5.
- No agent has contacted, screened, scheduled, or trained any reader.
- When H1 is signed, the first human steps are: verify eligibility and COI, register rater
  IDs, deliver training, then schedule session 1. Agents may prepare blank templates and
  the schedule skeleton only.

---

## 8. Stop conditions and top risks

| Risk | Control / stop rule |
|---|---|
| H1 delayed or pathologist lead unavailable | Review stays in planning/dry-run; model track continues; no release claim |
| Stale protocol gate values approved | Resolve §1.3 before H1; do not silently edit |
| OSF freeze after pack selection | Freeze selection/cut points before real pack; rebuild if selection changes post-freeze |
| Reader recruitment slips | Stagger waves; release waits; do not shorten washout |
| <2 pilot readers | Pilot cannot proceed; report as blocker, do not substitute agents |
| Leak or paired adjacency | Fail-closed stop; rebuild pack from scratch; log incident |
| Washout not timestamp-proven | Do not start session 2; coordinator verifies `session_1_utc`/`session_2_utc` |
| Unblinding before score lock | Do not run analysis; lock and hash first |
| Pilot cited as validation | Hard stop; pilot is planning input only |
| Model remains DO_NOT_PROMOTE | Review is diagnostic only; no release/test945/promotion |

**H1 is still pending. Nothing in this document approves the protocol, enrolls a reader,
opens a key, or authorizes a release claim.**
