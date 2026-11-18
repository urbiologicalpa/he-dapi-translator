# Program operating model

This repository is run as an agent-operated R&D program. The human owner sets
scope, approves spend and human gates, and signs release claims. Everything else
is planned, delegated, executed, verified, and logged by role agents.

## Authority

| Layer | Can decide | Cannot decide |
|---|---|---|
| Human owner | scope, GPU spend, protocol approval, reader enrollment, test945, promotion, publication | n/a |
| Program manager agent | task order, delegation, WIP, gate enforcement, blocking | anything in the human column |
| Role agents | execution inside their role | cross-role scope, gates, claims, spend |
| Review agents (LLM) | logistics, pre-reads, disagreement mining | sign-off, reference standard, consensus forcing |

Human gates are listed in `docs/program/TASKS.json` (`human_gates`). An agent
must stop at a human gate and ask.

## Cadence

- Sprint = one week, Monday UTC. Board: `docs/program/BOARD.md`.
- Standup = `python3 scripts/program/pm.py board` + `next`.
- WIP limit = one active task per role; one paid GPU run program-wide.
- GPU cap = 9 T4h for Stage 3. Report at 80% (7.2 h).
- Dependencies are hard. Do not start a task whose `deps` are not `done`.

## Sequence (from the blueprint)

M0 control matrix -> registered prior rebuild -> M1 -> M2 only if M1 is partial
-> M2b/M3 only with evidence -> M4 data audit if both fail. Track P runs in
parallel and never blocks on GPU.

## Evidence and logging

- Every task transition appends one line to `docs/program/logs/SPRINT-<NN>.md`.
- Every `done` task needs an artifact with SHA-256, a test result, or a log path.
- Result JSONs are immutable; add a new dated file.
- `docs/LIVE_STATE.md` is append-only for run entries.
- Claims move only via `docs/CLAIMS.md`.

## Tools and MCP policy

Native tools plus role subagents cover the current workload. No MCP server is
enabled by default. A new MCP server must be (1) pinned to a version, (2)
least-privilege, (3) read-only unless it owns a specific write action, (4)
recorded in this file with its purpose, and (5) approved by the human owner.
Never attach a server that can push to GitHub, post publicly, or read `$HOME`
secrets without explicit approval.

## Escalation

Block the task, write the blocker in the ledger, and ask the human owner when:
- a gate fails and the fix would change the pre-registered gate;
- a launch needs spend or a human signature;
- three tasks block on the same cause;
- data provenance or channel identity is uncertain;
- a claim would exceed `docs/CLAIMS.md`.

## Canonical documents

- Strategy: `docs/PLAN.md`
- Current stage: `docs/STAGE_3_BLUEPRINT.md`
- Live runs: `docs/LIVE_STATE.md`
- Short status: `docs/TRACKER.md` + `docs/progress.json`
- Claims: `docs/CLAIMS.md`
- Run registry: `docs/PLAN.md` section 5
- Tasks: `docs/program/TASKS.json`
- Launch/monitor commands: `docs/program/RUNBOOK.md`
