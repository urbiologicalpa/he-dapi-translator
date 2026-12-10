# Sprint 05 plan — 2026-12-10 (0-GPU readiness + decision-ready)

> Program-manager authored. No human gate is simulated. Everything here is
> 0-GPU, 0-Kaggle-spend, no publish/deploy, no test945, no model promotion.

## State at launch

- No active training or Kaggle job. R1-B COMPLETE (FID 177.873841 / LPIPS
  0.458424; identity EQUAL; checksums verified). R3A cached audit
  `CACHE_INCOMPLETE`/`DO_NOT_PROMOTE`.
- Stage 3 GPU **4.36/9 T4h** used. No forward/reverse GPU arm is justified by
  current evidence; H1/H4/H5 are pending; production deploy stays manual.
- Git: local `main` is ahead of `origin/main`; push is blocked because the PAT is
  read-only (403 on write). Owner action required.
- S3-049 DONE; S3-050 BLOCKED after prep (needs owner freeze D01–D20 + window).

## Objective

Finish every remaining 0-GPU, no-human-gate item so the program is
**decision-ready** the moment H1/H4/H5 and a write-capable PAT are unblocked.
Do not start a GPU arm, reader enrollment, test945 read, promotion, publish,
push, or deploy.

## Tasks (WIP = one active per role)

| ID | Owner | Deliverable | Gate |
|---|---|---|---|
| S5-001 | host-safety-qa | Re-validate host: preflight, full fast suite, secret hygiene, disk/swap; no launch | SAFE + tests green |
| S5-002 | kaggle-ops | Read-only Kaggle audit: budget 4.36/9, kernel statuses, token validity; no push/pull | facts + no spend |
| S5-003 | claims-docs-officer | Reconcile CLAIMS/model card/registry with committed evidence; no upgrade | wording <= CLAIMS.md |
| S5-004 | research-lead | Next-step decision memo: forward vs reverse options, pre-registration outlines, gates, budgets | no GPU launch |
| S5-005 | program-manager | Sprint plan, ledger/board sync, closeout log | pm.py validate |
| S5-006 | data-engineer | Integrity audit of committed R1-B/R3A/P0-4 artifacts + registry cross-check | hashes only, no inference |

## Human gates (unchanged — do not simulate)

- **H1** review protocol: DRAFT, no signature/reader enrollment.
- **H4** test945: sealed.
- **H5** promotion/public claim/release: not approved.
- **Production deploy:** manual approval only; agents never approve.
- **Kaggle push / GPU > cap:** not authorized by this sprint.

## Stop rules

- Any task needing a human gate, Kaggle push, GPU spend, model inference, or
  network write stops and reports.
- Three tasks blocking on the same cause -> escalate to owner instead of retry.
- Host preflight non-SAFE -> stop launches, report.
- Do not modify frozen science artifacts or thresholds.

## Exit criteria

All six tasks done with hashed evidence, `pm.py validate` VALID, board synced,
and a single decision-ready handoff: what to run first once H1/H4/H5/PAT clear.
