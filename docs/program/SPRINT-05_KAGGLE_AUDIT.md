# SPRINT-05 Kaggle Audit — S5-002

- Task: S5-002 (kaggle-ops)
- Mode: READ-ONLY audit. No push, no pull, no delete, no GPU spend, no uploads/downloads.
- Audit time: 2026-12-10T05:32:54Z (UTC)
- Operator: kaggle-ops agent
- Host: /home/bikash/he-dapi-translator (WSL)

## 1. Credential

| Check | Result |
|---|---|
| `~/.kaggle/api_token` present | **YES** |
| Mode | **600** (`-rw-------`, bikash:bikash) |
| Size | 37 bytes |
| Value printed/exposed | No — never echoed; read only via `KAGGLE_API_TOKEN="$(cat ~/.kaggle/api_token)"` |
| `~/.kaggle/kaggle.json` | present, mode 600 (unused) |

CLI used: `.venv/bin/kaggle` (v2.2.4; outdated-vs-2.2.5 is a warning only). Authentication with the raw KGAT token succeeded (no auth errors).

## 2. Stage T4 budget

Source: `docs/program/KAGGLE_BUDGET.md` (SHA-256 `dae425d83136c351050ee62d019cdbf2d5fdf1c76f98a26b37986d637fe756ea`).

| Field | Value |
|---|---|
| Stage cap | **9.00 T4h** |
| Used | **4.36 T4h** |
| Remaining | **4.64 T4h** |
| Active run | none |
| New GPU arms authorized this audit | none |

Confirmation: usage = 4.36/9 T4h and remaining = 4.64 T4h, exactly as stated in the budget doc.

### Per-run ledger (from KAGGLE_BUDGET.md)

| Run | Milestone | Used (T4h) | Status |
|---|---|---|---|
| R-009 | M1 | 2.08 | COMPLETE — gate FAIL |
| R-010 | M2-CAL | 0.99 | COMPLETE — gate FAIL |
| R-011 | M2b-SEP | 0.75 | COMPLETE — gate FAIL |
| R-012 | M2c-COUNT | 0.54 | COMPLETE — gate FAIL |
| Reserved / future | — | 0 | held; >=3.14 T4h reserve |

## 3. Kernel statuses (read-only)

All calls succeeded; network/Kaggle API **available**.

| Kernel ref | Last run (UTC) | Status | Billable during audit |
|---|---|---|---|
| bikasash/he-dapi-m2c-count-512 | 2026-11-25 14:22:48 | **COMPLETE** | No |
| bikasash/he-dapi-m2b-sep-512 | 2026-11-21 03:22:15 | **COMPLETE** | No |
| bikasash/he-dapi-m2cal-512 | 2026-11-19 05:21:42 | **COMPLETE** | No |
| bikasash/he-dapi-softprior-512 | 2026-11-18 09:25:26 | **COMPLETE** | No |

`kaggle kernels list --user bikasash` used to locate refs; `kaggle kernels status <ref>` used per kernel. No kernel was RUNNING/QUEUED. No `push`/`output`/`delete` executed.

## 4. Spend during this audit

- **GPU spend delta: 0 T4h.**
- Operations performed: `kernels status`, `kernels list` only (both free, read-only).
- No push, pull, output download, or delete was issued.
- Budget remains **4.36 / 9 T4h used, 4.64 T4h remaining**.

## 5. Errors / blockers

- **None.** All Kaggle CLI calls exited 0.
- Note: CLI 2.2.4 vs 2.2.5 advisory warning emitted (cosmetic, not an error). Upgrade is out of scope for a read-only audit.
- No `crash_guard.sh --preflight` run was required (no pull/push).

## 6. Artifact

- Document path: `docs/program/SPRINT-05_KAGGLE_AUDIT.md`
- SHA-256 of this document body (all content above this footer): see `SELF_SHA` file / final report.

---
**Document body SHA-256** (all bytes above this footer): `4e3fb095402ec9c18679830f44175e071780688111dbf25cb4141b213c6da389`
