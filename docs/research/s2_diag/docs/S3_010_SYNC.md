# S3-010 documentation sync

Date: 2026-11-30 UTC

| File | Exact change | SHA-256 after sync |
|---|---|---|
| `docs/PLAN.md` | Replaced R-011's stale planned/swap-blocked status with the completed M2b-SEP run record: UTC dates, git/config/data/checkpoint hashes, kernel v1, `DO_NOT_PROMOTE` verdict, and pre-registered 6-epoch stop. | `5104c4cb9e6f32d185fbac5f0b093aacb7f785634f60b3e6eb37f0c741c36e41` |
| `docs/CLAIMS.md` | Linked the completed model-card addendum from C0/C1/C3; linked M2b/M2c outcomes and the bounded D-C/D-A interpretation from C3; added dated evidence hashes; retained full-gate and matched-control requirements. | `0c5eec202421606e2a18365191e1d4294b3222c58dc012f19cc1f30a6bfb0cb6` |

- Claim statuses: C0 `PARTIAL → PARTIAL`; C1 `PARTIAL → PARTIAL`; C3 `PARTIAL → PARTIAL`.
- M2c and D-A were not already represented in the run registry, so no new registry IDs or cross-links were invented.
- M2b/M2c remain `DO_NOT_PROMOTE`; D-C is correctness-only; D-A is technical `INCONCLUSIVE` with no aggregate. Legacy e200 remains the non-promoted control/default; `test945` remains sealed; H1/H4/H5 remain pending.
- No PM-owned file, gate, metric, result JSON, or claim status was changed. No remaining inconsistency or blocker exists within this delegated scope.
