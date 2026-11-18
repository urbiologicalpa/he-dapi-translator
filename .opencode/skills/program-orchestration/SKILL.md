---
name: program-orchestration
description: Use when planning, delegating, or tracking multi-step R&D work in this repo: sprint task IDs, role subagents, WIP limits, gate enforcement, evidence logs, and human approval checkpoints.
---

# Program orchestration

This repo runs as an agent-operated program with no dedicated human operators.
The program manager (`.opencode/agent/program-manager.md`) orchestrates role
subagents. This skill defines the operating loop.

## Roles

| Role | Agent | Owns |
|---|---|---|
| Program manager | `program-manager` | ledger, sequence, gates, approvals, delegation |
| Research lead | `research-lead` | hypothesis, pre-registration, interpretation |
| Data engineer | `data-engineer` | registered H5, priors, manifests, hashes |
| ML engineer | `ml-engineer` | configs, runners, kernels, smoke tests |
| Eval auditor | `eval-auditor` | control matrix, object metrics, verdicts |
| Review coordinator | `review-coordinator` | protocol prep, blinded packs, logistics |
| Claims/docs officer | `claims-docs-officer` | LIVE_STATE, TRACKER, registry, claims |
| Host safety QA | `host-safety-qa` | preflight, tests, resource/secret checks |
| Kaggle ops | `kaggle-ops` | status/logs, budget, pulls |

## Loop

1. Read `docs/program/TASKS.json` and `docs/STAGE_3_BLUEPRINT.md`.
2. Pick the highest-priority task whose `deps` are all `done`.
3. Verify no role exceeds one active task.
4. Set `status: in_progress`, `owner`, `started_utc`; append a sprint log line.
5. Delegate to the matching role agent with: task ID, exact files, constraints,
   deliverable, verification command, and stop conditions.
6. On return: verify the artifact yourself (file exists, hash, test run). Never
   accept "done" without evidence.
7. Set `status: done|blocked|review`, record `evidence`, `updated_utc`.
8. Run `python3 scripts/program/pm.py board`.
9. If a human gate is hit, stop and ask. Do not simulate sign-off.

## Status vocabulary

`todo` -> `in_progress` -> `review` -> `done`; or `blocked` with a `blocker`.
`cancelled` only with a reason.

## Evidence standard

Every `done` task needs at least one:
- artifact path + SHA-256 (data, checkpoint, metrics JSON);
- test command + pass count;
- log path with UTC timestamps;
- commit SHA (only when the user asked to commit).

## Human-only gates

Protocol `APPROVED` sign-off; reader enrollment; test945 read; model promotion;
public claim/publication; production deploy; any Kaggle push or GPU spend above
the pre-approved cap.

## WIP and budget

- One active task per role; one paid GPU run program-wide.
- Stage GPU cap: <=9 T4h. Stop and report at 80% of cap.
- If three tasks block on the same cause, escalate instead of retrying.

## Logging

Append to `docs/program/logs/SPRINT-<NN>.md`:
`UTC | task | role | action | command/artifact | result | next`.
Keep one line per action; no full logs. Link, do not paste.
