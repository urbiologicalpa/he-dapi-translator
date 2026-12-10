# Sprint 02 documentation and evidence standard

Status: **DRAFT — internal process document; no result, claim, or promotion**
Task: **S3-019** (claims-docs-officer)
Sprint: 02, 2026-11-26 through 2026-12-02 UTC
Revision: **2026-12-02 UTC** (supersedes the 2026-11-30 revision)
Scope: evidence, logging, artifact registry, handoffs, review, verdicts, claim
boundaries, and the internal H5 readiness checklist. This document changes no
gate, protocol, claim, result, or model status.

Authority inputs (hashes recomputed 2026-12-02 UTC):

| Input | SHA-256 |
|---|---|
| `docs/program/SPRINT-02_PLAN.md` | `c2fbc2adfeed01ead3ed38d9d5ac8207e8130141d48714e99e4fe1410eb007e8` |
| `docs/CLAIMS.md` | `0c5eec202421606e2a18365191e1d4294b3222c58dc012f19cc1f30a6bfb0cb6` |
| `docs/program/README.md` | `1b400483bc629596d601dab72f49da5df0c8abd7a6bf28e41bcc032a449951a4` |
| `docs/program/TASKS.json` | `b1143b4511ca4737a60e48175d0e74995ea3bac7fd62b91b6568391efa840cbb` |
| `docs/program/templates/task-log.md` | `abc1df344be35d7ad2ec2dc5ccbe828c27aef8b15661681f1709d1d728dec28d` |

Frozen gate identifier (not a file hash):
`15497d67aaf61d6e96f301cb27592eaf9af519fb897cbf087fb9052662ba2702`.
The claim register is the wording ceiling; the stricter document wins any
conflict. A result document may report a measured value; it may not upgrade a
claim.

## 1. Canonical map and write boundaries

| Fact | Canonical location | Writer / handling |
|---|---|---|
| Strategy and run registry | `docs/PLAN.md`, especially §5 | program manager / registry owner |
| Current stage and gates | `docs/STAGE_3_BLUEPRINT.md` | gate evidence is frozen and hashed |
| Live runs | `docs/LIVE_STATE.md` | append new entries; never rewrite history |
| Short/machine status | `docs/TRACKER.md`, `docs/progress.json` | program manager; JSON must validate |
| Claims and public wording | `docs/CLAIMS.md` | change only with artifact + gate + human where required |
| Tasks, dependencies, human gates | `docs/program/TASKS.json` | program manager only |
| Board and WIP | `docs/program/BOARD.md` | program manager only |
| Sprint actions | `docs/program/logs/SPRINT-02.md` | append one line per transition |
| Role diagnostics | `docs/research/s2_diag/<role>/` | owning role only |
| Resolved model artifacts | `resources/models/manifest.json` | pin path and SHA-256 |
| Review protocol | `docs/review_protocol/protocol.json` | human approval only |
| This standard + legacy card | `docs/program/SPRINT-02_DOC_STANDARD.md`, `docs/MODEL_CARD_LEGACY_DRAFT.md` | claims-docs-officer |

S3-019 writes only this standard and `docs/MODEL_CARD_LEGACY_DRAFT.md`. It does
not write the shared ledger, board, live state, tracker, claim register, source,
configuration, protocol, result JSON, or git state.

## 2. Evidence model

Every factual performance statement in a Sprint 02 deliverable must have an
adjacent citation, or an explicit table/section source, resolving to:

1. an existing repository-relative artifact path **and its full SHA-256**; or
2. an exact command, UTC date, and pass/fail count (tests only); or
3. an explicit `UNKNOWN — <reason>` when no artifact exists.

Evidence levels, from strongest to weakest:

| Level | Example | Allowed use |
|---|---|---|
| Raw/immutable result | per-image JSONL | recompute aggregate; audit trail |
| Aggregate result | `*.json` with `aggregate` | report measured value; cite path + SHA |
| Result report | `docs/research/*_RESULT.md` | interpretation; must trace to aggregate |
| Diagnostic report | `docs/research/s2_diag/...` | hypothesis evidence; not a gate |
| Summary/memo | tracker, board, handoff | never the sole source of a number |

Rules:

- Recompute values from the cited artifact; do not copy numbers from memory.
- Cite the level actually measured: per-image JSONL, aggregate JSON, or report.
  Do not turn an aggregate into a broader claim.
- Name proxies as proxies. StarDist `2D_versatile_fluo` and Otsu+watershed are
  screening proxies, not validated reference standards.
- Identify the split, row/patch count, checkpoint, and protocol with each metric.
- Do not pool in-domain and out-of-domain results or generalize HEMIT results to
  external cohorts.
- `test945` remains sealed unless H4 is signed; no test945 quantity is permitted
  in this sprint.
- Result JSON is immutable. Corrections require a new dated artifact naming the
  superseded file. Never edit a result to improve its wording or verdict.
- A `done` handoff requires artifact + SHA-256 + verification command/result,
  plus exact stop conditions. A document without evidence is not a result.

## 3. Per-task evidence record (required schema)

Every task transition that changes state, produces an artifact, spends GPU time,
or reports a verdict must have one evidence record with the fields below. Missing
fields are `UNKNOWN — <reason>`, never omitted or guessed.

| Field | Required content |
|---|---|
| `task_id` | exact ID from `TASKS.json` (for example `S3-019`) |
| `objective` | one sentence; falsifiable and bounded to this task |
| `owner` | role agent name; human owner only for human-gate decisions |
| `utc` | `started` and `ended`, ISO-8601 UTC (`YYYY-MM-DDTHH:MMZ`) |
| `git_sha` | 40-hex commit used; disclose a dirty tree and list touched paths |
| `inputs` | each input path + full SHA-256 + split/rows/role in the task |
| `commands` | exact, copy-pasteable command(s); environment variables named but secrets never shown |
| `artifacts` | each output path + full SHA-256 + immutable flag + type (JSON/report/manifest/checkpoint) |
| `verification` | exact command, observed output/exit code, test counts, or recomputation result |
| `gpu` | provider, device type, T4 hours spent, budget before/after; `0` for CPU tasks |
| `stop_conditions` | pre-registered abort rules; verbatim if a threshold or cap was hit |
| `verdict` | one token from §8 |
| `gate` | gate ID + SHA if a gate was evaluated; otherwise `not_applicable` |
| `claim_impact` | `none` or the claim ID whose status could move; status is not changed here |
| `next` | next owner/task, or `stop` |
| `supersedes` | prior artifact path + SHA if this record corrects one; otherwise `none` |

```yaml
task_id: <S3-NNN>
objective: <one falsifiable sentence>
owner: <role>
utc: {started: <YYYY-MM-DDTHH:MMZ>, ended: <YYYY-MM-DDTHH:MMZ>}
git_sha: <40-hex>
inputs:
  - {path: <path>, sha256: <64-hex>, role: <split/rows/seed/config>}
commands:
  - <exact command>
artifacts:
  - {path: <path>, sha256: <64-hex>, immutable: true|false, type: <json|report|manifest|checkpoint>}
verification:
  command: <exact command>
  observed: <exit code / test count / recomputed value>
gpu: {provider: <local-cpu|kaggle-t4|none>, device: <id>, t4h_spent: <float>, budget_before: <float>, budget_after: <float>}
stop_conditions: <verbatim rule or "none triggered">
verdict: <PASS_GATE_V2|DO_NOT_PROMOTE|INCONCLUSIVE|SCREEN_FAIL|INVALID|BLOCKED|NOT_APPLICABLE|UNKNOWN>
gate: <gate-id + SHA | not_applicable>
claim_impact: <none | C0..C6>
next: <owner/task | stop>
supersedes: <path + SHA | none>
```

Worked example (read-only, already recorded; no result is changed here):

```yaml
task_id: S3-019
objective: Publish a documentation standard and a facts-only legacy model-card draft without new claims.
owner: claims-docs-officer
utc: {started: 2026-11-30T06:10Z, ended: <UTC timestamp at handoff>}
git_sha: cb984f3d8b2d6b840067c86edf0453ac24d42fc8  # dirty pre-existing tree; this task touched only the two docs; no commit
inputs:
  - {path: docs/program/SPRINT-02_PLAN.md, sha256: c2fbc2adfeed01ead3ed38d9d5ac8207e8130141d48714e99e4fe1410eb007e8, role: sprint contract}
  - {path: docs/CLAIMS.md, sha256: 0c5eec202421606e2a18365191e1d4294b3222c58dc012f19cc1f30a6bfb0cb6, role: wording ceiling}
commands:
  - sha256sum docs/MODEL_CARD_LEGACY_DRAFT.md docs/program/SPRINT-02_DOC_STANDARD.md
  - python3 -c "import json; json.load(open('docs/research/m2/m2_e1_fullprior_val1024.json'))"
artifacts:
  - {path: docs/program/SPRINT-02_DOC_STANDARD.md, sha256: <report final hash in response>, immutable: false, type: report}
  - {path: docs/MODEL_CARD_LEGACY_DRAFT.md, sha256: <report final hash in response>, immutable: false, type: report}
verification:
  command: recompute each cited number from the named JSON; rerun sha256sum
  observed: all cited values matched the named JSON keys; hashes refreshed 2026-12-02
gpu: {provider: none, device: none, t4h_spent: 0.0, budget_before: 4.36, budget_after: 4.36}
stop_conditions: no GPU, Kaggle, network, test945, promotion, push, or shared-state edit
verdict: NOT_APPLICABLE
gate: {id: gate-v2, sha256: 15497d67aaf61d6e96f301cb27592eaf9af519fb897cbf087fb9052662ba2702}
claim_impact: none
next: S3-022 (blocked; not launched)
supersedes: docs/program/SPRINT-02_DOC_STANDARD.md@5e698418605bd3c51c68451c6025776ee1ce9ab2b8e69ab327d4d3ae86da6470; docs/MODEL_CARD_LEGACY_DRAFT.md@c22add41006cd2b2ae0c51493fb6d13df83285f0c233df7197db49bd90aa4b19
```

Never self-embed a document's own final SHA-256 (it is circular). Report it in
the handoff or sprint-log line after the file is final.

## 4. Sprint-log line format and role write map

Log path: `docs/program/logs/SPRINT-02.md`. The file is append-only. Use ISO-8601
UTC, one action per line, repository-relative paths, and no pasted logs, secrets,
tokens, or personal data. This format follows
`docs/program/templates/task-log.md`.

```text
UTC | task | role | action | command/artifact | result | next
```

Line rules:

- Exactly one physical line per transition. No embedded newlines.
- `UTC` is `YYYY-MM-DDTHH:MMZ` (minute precision is sufficient; seconds allowed).
- Keep `|` out of field bodies. Use `;` inside a field; `|` is the delimiter.
- Append only. Never reorder, edit, or delete prior lines. A correction is a new
  line that names the superseded line or artifact.
- One line per transition: `started`, `blocked`, `resumed`, `completed`,
  `failed`, or `superseded`.
- Include the full SHA-256 for every durable artifact, or write
  `UNKNOWN — <reason>`.
- `result` is a verdict or a measured outcome, not prose about intent.
- `next` names the next owner/task or `stop`.

Where each role writes:

| Role | May write | Must not write |
|---|---|---|
| `program-manager` | `TASKS.json`, `BOARD.md`, `LIVE_STATE.md`, `TRACKER.md`, `progress.json`, `PLAN.md` §5, shared sprint summary | result JSON content; another role's diagnostics |
| `claims-docs-officer` | this standard, `docs/MODEL_CARD_LEGACY_DRAFT.md`, claim-wording drafts, its own sprint lines | `CLAIMS.md` status changes without artifact + gate + human; shared board/ledger |
| `eval-auditor` | `docs/research/s2_diag/eval/` + named deliverable, eval scripts/logs | shared docs; other roles' directories |
| `data-engineer` | `docs/research/s2_diag/data/` + manifests/SHA | shared docs; raw data mutation |
| `ml-engineer` | `docs/research/s2_diag/ml/` + code-audit tests | shared docs; production code outside its task |
| `research-lead` | `docs/research/s2_diag/research/` + hypothesis matrix | shared docs; GPU launch |
| `host-safety-qa` | `docs/research/s2_diag/host/` + gate evidence | shared docs; any launch |
| `review-coordinator` | `docs/research/s2_diag/review/` + readiness plan | protocol approval; reader enrollment |

All roles append only their own sprint lines. The program manager is the only
writer of shared state and is responsible for reconciling the board, ledger,
live state, tracker, and progress JSON.

## 5. No-hallucination checklist

Run this checklist before marking any evidence record or handoff `done`.

### 5.1 Numbers

- [ ] Every number has a named artifact path and a key/section.
- [ ] The number was recomputed from that artifact in this session, not recalled.
- [ ] Precision, units, and denominator are stated (for example `micro_F1`,
      `mean_count_error`, `n=63`, `T4h`).
- [ ] The same protocol/split/checkpoint is used for every compared number.
- [ ] Arithmetic (ratios, deltas, percentages) shows inputs and rounding.
- [ ] An invalidated table is labeled with its correction and is not cited as
      current. Example: the M1 initial-63 full-field table is invalid; the valid
      citation is `docs/research/M1_SOFTPRIOR_RESULT.md` + `CORRECTION_FULLPRIOR.md`
      and the corrected M2-CAL epoch-1 sensitivity.
- [ ] Stale result metadata is not used as model identity. Example: several M1–M2c
      result JSONs carry `model_id: he2dapi-unet-legacy512-epoch200`; use
      `checkpoint` + `checkpoint_sha256`, not `model_id`/`revision`.

### 5.2 `UNKNOWN` convention

- [ ] Unmeasured, missing, sealed, or unverified information is written
      `UNKNOWN — <reason>`.
- [ ] `UNKNOWN` is never replaced by `0`, a blank, an estimate, or a carry-forward
      number.
- [ ] Each `UNKNOWN` names what would resolve it (artifact, H-gate, or test).
- [ ] A result that cannot be interpreted is `INVALID` or `INCONCLUSIVE`, not a
      convenient `UNKNOWN`.

### 5.3 Immutable result files

- [ ] Result JSON/JSONL/CSV are read-only after creation.
- [ ] A correction creates a new dated file (or a dated correction note) that
      names the superseded file and SHA.
- [ ] The pre/post SHA-256 is recorded; no in-place edit or reformat.
- [ ] A manifest maps every artifact to its SHA-256.
- [ ] A report may interpret a result; it may not overwrite the result.

### 5.4 Claim provenance and H5 wording boundary

- [ ] Every claim cites a file path + full SHA-256, or an explicit test result.
- [ ] The claim status is copied from `docs/CLAIMS.md`; it is not upgraded here.
- [ ] H5 is a human gate. Until H5 is signed, no release, public, promotion, or
      "production-ready" wording is allowed.
- [ ] `test945` is not read and no test945 quantity is reported; H4 is pending.
- [ ] Reverse output is described as an H&E-like visualization, not recovered
      ground truth.
- [ ] HEMIT results are not generalized to external cohorts.
- [ ] No term from the prohibited-wording list in `docs/CLAIMS.md` appears as a
      claim. Check the full list rather than relying on memory; that list is the
      ceiling, including priority, leaderboard, equivalence, clinical, and
      diagnostic wording.

### 5.5 Proxy versus validation

- [ ] StarDist `2D_versatile_fluo` is called a screening proxy, not a validated
      pathology reference or AR-09 evidence.
- [ ] Otsu+watershed is called a proxy.
- [ ] Source-prefix bootstrap groups are called source-prefix groups, not verified
      patient IDs.
- [ ] No proxy result is promoted to a gate pass without the pre-registered gate.

### 5.6 Provenance and hygiene

- [ ] `git_sha` is recorded; a dirty tree is disclosed.
- [ ] No secret, token, or credential appears in a log, artifact, or command.
- [ ] No network, Kaggle, GPU, or test945 access occurred outside the task's
      authorization.
- [ ] The host preflight was `SAFE` before any GPU/pull, or the run is `BLOCKED`.
- [ ] The artifact path is repository-relative and exists at the recorded SHA.

## 6. Handoff template between agents

Copy this block into the handoff message. Keep it short; put detail in the
artifact. A handoff is not `done` until the receiver can reproduce the result.

```markdown
### Handoff
- From / to: <role> -> <role>
- Task: <S3-NNN>   Status: <done|blocked|in_progress>
- UTC: <YYYY-MM-DDTHH:MMZ>
- Objective: <one falsifiable sentence>
- Inputs:
  - <path>  sha256=<64-hex>  role=<split/seed/config>
- Commands (exact):
  - <copy-pasteable command>
- Artifacts:
  - <path>  sha256=<64-hex>  immutable=<yes|no>
- Verification:
  - command: <exact command>
  - observed: <exit code / test count / recomputed value>
- Gate: <id + SHA | not_applicable>
- GPU/time: <provider/device, T4h spent, budget before/after>
- Stop conditions: <verbatim, or "none triggered">
- Verdict: <token from §8>
- Claim impact: <none | C0..C6> (status unchanged here)
- Open risks / UNKNOWN: <item — reason — resolution>
- Supersedes: <path + SHA | none>
- Next: <owner/task | stop>
```

Receiver acknowledgement (required for a cross-role handoff):

```text
ACK <task> | inputs_hashed=<yes/no> | command_reproduced=<yes/no> | blocker=<none|text>
```

## 7. Program-manager review checklist

Run before accepting any `done` transition or closing a sprint task. A single
unchecked item blocks `done`.

**Authority and scope**
- [ ] Task exists in `TASKS.json`; dependencies are `done`.
- [ ] WIP limit respected: one active task per role; one paid GPU run program-wide.
- [ ] Human gate was not bypassed; H1/H4/H5/H8 status matches the task.
- [ ] GPU budget is within cap; 80% report issued if ≥7.2 T4h.
- [ ] Host preflight was `SAFE` before any launch or pull.

**Evidence completeness**
- [ ] Objective, owner, UTC, inputs, commands, artifacts, verification, GPU/time,
      stop conditions, verdict, gate, claim impact, and next are present.
- [ ] Every artifact has a full SHA-256; every number has a source.
- [ ] Test evidence names the command and pass/fail counts.
- [ ] `UNKNOWN` is used where evidence is missing; no inferred pass.

**Reproducibility and integrity**
- [ ] The reviewer independently recomputes at least one cited number.
- [ ] The reviewer re-runs `sha256sum` on the primary artifact(s).
- [ ] Result files were not edited; corrections are new dated artifacts.
- [ ] Manifests are internally consistent (path, SHA, rows, split).
- [ ] Stale metadata (`model_id`, `revision`, `quality_status`) is flagged and
      not used as identity.
- [ ] Invalidated tables are not cited as current.

**Claims and wording**
- [ ] Claim status is unchanged unless the artifact + pre-registered gate + human
      sign-off exist.
- [ ] No release, public, promotion, or over-claim wording.
- [ ] `test945` is `not_read`; no test945 quantity appears.
- [ ] Proxies are labeled; no external-cohort generalization.

**Hygiene**
- [ ] No secrets, tokens, or personal data in logs/artifacts.
- [ ] No unauthorized network, Kaggle, or GPU access.
- [ ] A sprint-log line was appended with UTC, task, role, action, artifact+SHA,
      result, and next.
- [ ] The handoff includes the receiver acknowledgement when cross-role.

If an item fails: record `BLOCKED` or `INVALID` with the reason, do not mark the
task `done`, and do not edit the result to make the checklist pass.

## 8. Verdict and status vocabulary

| Token | Meaning |
|---|---|
| `PASS_GATE_V2` | every frozen gate-v2 threshold passed on the registered protocol with hashed evidence; this is not a promotion |
| `DO_NOT_PROMOTE` | a gate threshold failed, evidence is insufficient for promotion, or the artifact is a control |
| `INCONCLUSIVE` | the test cannot discriminate the hypothesis; record why |
| `SCREEN_FAIL` | the registered zero-GPU screen failed; no paid run followed |
| `INVALID` | artifact or protocol defect prevents interpretation |
| `BLOCKED` | a dependency, human gate, resource, or safety condition prevents execution |
| `NOT_APPLICABLE` | the task produces no result verdict (documentation, audit, or process task); its evidence is the artifact itself |
| `UNKNOWN` | not measured, missing, or not independently verified |

The legacy e200 artifact remains **control/default**, meaning the
manifest-resolved comparison reference. That status is not a gate pass or a
release decision. **M1, M2-CAL, M2b-SEP, and M2c-COUNT are `DO_NOT_PROMOTE`.**
Their verdict sources are listed in §10.

## 9. Run-entry requirements

Every run entry must include all fields below. Missing values are `UNKNOWN` with
a reason, never omitted or guessed. This is the minimum for a run; a task also
needs the per-task record in §3.

| Field | Required content |
|---|---|
| Date UTC | launch and completion timestamps |
| Git SHA | exact code revision; disclose a dirty tree |
| Config + SHA | actual config path and SHA-256 |
| Data + SHA | dataset/H5 path, SHA-256, split, rows, sampling |
| Kernel ref/version | kernel slug/version, or local environment identifier |
| Checkpoint + SHA | every evaluated checkpoint path and SHA-256 |
| Verdict | one token from §8 |
| Stop reason | completed, cap, crash, gate fail, or human stop, verbatim |
| Evidence | immutable result and report paths with SHA-256 |
| Budget | T4h spent/remaining for GPU runs |
| Seal | `test945: not_read` unless H4 is signed |

```yaml
run_id: <id>
objective: <one sentence>
owner: <role>
date_utc: {launched: <UTC>, completed: <UTC>}
git_sha: <40-hex>
config: {path: <path>, sha256: <64-hex>}
data: {path: <path>, sha256: <64-hex>, split: <split>, rows: <int>}
kernel: {ref: <slug-or-local>, version: <version>}
checkpoints: [{path: <path>, sha256: <64-hex>}]
gpu: {provider: <local-cpu|kaggle-t4>, device: <id>, t4h_spent: <float>, budget_before: <float>, budget_after: <float>}
stop_conditions: <verbatim>
stop_reason: <verbatim>
verdict: <PASS_GATE_V2|DO_NOT_PROMOTE|INCONCLUSIVE|SCREEN_FAIL|INVALID|BLOCKED|NOT_APPLICABLE|UNKNOWN>
evidence: [{path: <path>, sha256: <64-hex>}]
test945: not_read
```

`LIVE_STATE.md` receives new entries only. A correction is a later entry linking
to the earlier one, never a rewrite. The program manager is the only writer of
`LIVE_STATE.md`, `TRACKER.md`, `progress.json`, `BOARD.md`, and `TASKS.json`.

## 10. Evidence registry (verified 2026-12-02 UTC)

These hashes were recomputed with `sha256sum` on 2026-12-02. The gate pointer
file's own hash is distinct from the frozen gate identifier it contains.

| ID | Artifact | SHA-256 |
|---|---|---|
| P | `docs/program/SPRINT-02_PLAN.md` | `c2fbc2adfeed01ead3ed38d9d5ac8207e8130141d48714e99e4fe1410eb007e8` |
| G | `docs/CLAIMS.md` | `0c5eec202421606e2a18365191e1d4294b3222c58dc012f19cc1f30a6bfb0cb6` |
| T | `docs/program/TASKS.json` | `b1143b4511ca4737a60e48175d0e74995ea3bac7fd62b91b6568391efa840cbb` |
| R0 | `docs/program/README.md` | `1b400483bc629596d601dab72f49da5df0c8abd7a6bf28e41bcc032a449951a4` |
| L | `docs/program/templates/task-log.md` | `abc1df344be35d7ad2ec2dc5ccbe828c27aef8b15661681f1709d1d728dec28d` |
| GT | `docs/research/control_matrix/gate_v2.txt` | `a51cb0232a11f9c9e7815b348071bcf7c98f52ff46d7700f07d3d13592fe7e7f` |
| GP | `docs/research/control_matrix/gate_v2.sha256` | `d1221a0c19d70105dfc7d8235cc02830e5049e975257c30e6f7812ed39de8694` |
| MF | `resources/models/manifest.json` | `3649bab71a45cfc77ff3e9a7bdd146eeeda69365c7f00620d097b6246be9727f` |
| CK | `resources/models/checkpoints/he2dapi/generator_last.pt` | `849697d73e9315a558d5963d1fa256e79fdaeefd1eb541017a1f196596f8891a` |
| CK200 | `resources/models/checkpoints/he2dapi/checkpoint_epoch200.pt` | `6789d7d244cc6ac93dffd98a30ed2c17498aa7ee6081560dedac5173b44042aa` |
| PR | `docs/progress.json` | `966f33134e85160763b7795f50da76dc3f13d567870aa3856eb1f2e10f43997b` |
| M0 | `docs/research/control_matrix/legacy_e200_registered_val1024_stardist.json` | `a5b815cd8e02adcd269141c40254c2a70aeab00b11fe0edcf520d900147fe93a` |
| CM | `docs/research/CONTROL_MATRIX.md` | `5f29d4e82a06d9694ae6720b1bece3f1ad84b7bc61397577391e7a76486cfba3` |
| A1 | `docs/research/M1_SOFTPRIOR_RESULT.md` | `a4657d524b7e49e9b62b896488bc5a95614bd9a367c82ceb158ebb79838367f7` |
| M1C | `docs/research/m1/CORRECTION_FULLPRIOR.md` | `f43b525f0a7c58404255d34ec2223689536cca3b47b5a7e9748199d672a00ac6` |
| A2 | `docs/research/M2_CAL_RESULT.md` | `5685c628dd03ca92f2a1c96467a91504c6aef5c0868c36d1e5284c893ccd23a3` |
| A3 | `docs/research/M2B_RESULT.md` | `c9d5ddf496f22e4bd7e452882bbb2ea28606b22f6335151a0b1431f38e8a16f5` |
| A4 | `docs/research/M2C_RESULT.md` | `64084ba40c3c4acd2893ef9b718c2d4f6546f635f7cd32cf8a678ad44509f057` |
| M4 | `docs/research/M4_DATA_AUDIT.md` | `aa4c015f9b925cd7aa84477945f4bbd759a0dafed0b874599dcb4ef3df38bbad` |
| DEC | `docs/research/S2_DECISION.md` | `07575581c805171831c71436aeccef76b817501e4a9d2e5c0df4bd842c83140d` |
| RPT | `docs/research/LEGACY_BASELINE_TECHNICAL_REPORT.md` | `fd0cc639d7a86028a6ef0efa3470c11b8809c2bd75cfb4db8aa42d031050ce6f` |
| ADD | `docs/MODEL_CARD_LEGACY_ADDENDUM.md` | `679e226654cde5bd28f7acf88cd88568f1e08245f37cc34aba9c4e70a96879f1` |
| MC | `docs/MODEL_CARD.md` | `df87f0fb8fc9df2465212dd34036311e1412be5984848de963014ead5a2d340f` |
| R | `docs/review_protocol/protocol.json` | `d89755038035ee5f91a2e4a0865b2a2012bf1f98c938671e55b4eb7209b8bdec` |
| V | `docs/research/s2_diag/review/REVIEW_READINESS.md` | `91cad50994cc7d6187512ffd9fd12a917ab9db199cff4ae411dd7541a3488fda` |

Task-deliverable hashes are not self-embedded. Record them in the handoff and
sprint log after the files are final. The registry entries for S3-014/015/016/
017/009 are verified by their owners; this standard does not re-verify another
role's result, only its presence if cited.

## 11. Change control

- This standard is process evidence only; it moves no claim and no gate.
- Do not silently rewrite a rule after seeing a result. Add a dated revision
  stating the reason and preserve prior result artifacts.
- Only the program manager may mark the sprint process complete in shared state.
- Conflicts resolve in favor of the frozen gate, human-gate authority, and the
  stricter claim boundary; report the conflict rather than editing around it.
- A document may be revised; a result artifact may not. When a revision changes a
  citation, record the superseded path + SHA in the revision note.
