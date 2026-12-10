# Kaggle Budget — S1-008

- Date: 2026-11-30 (UTC; refreshed against `TASKS.json`/board)
- Account: `bikasash` (values not recorded)
- Auth method: token file `~/.kaggle/api_token` (mode 600) passed via
  `KAGGLE_API_TOKEN` env var for each call; `~/.kaggle/kaggle.json` also present
  (mode 600). No `KAGGLE_*` shell env vars set persistently.
- Stage cap: **9 T4h**
- Used: **4.36 T4h**
- Remaining: **4.64 T4h**
- Active run: **none**; no new GPU arm authorized. A <=1.5 T4h future arm must
  retain the >=3.14 T4h reserve and requires S3-021, H8, and SAFE preflight.

## Per-run budget

| Run | Milestone | Planned | Used | Status |
|-----|-----------|---------|------|--------|
| R-008 | M0 | 0 T4h (CPU) | 0 | planned |
| R-009 | M1 | <= 3 T4h | **2.08** | COMPLETE — 16/16 epochs, gate FAIL |
| R-010 | M2-CAL | <= 2 T4h | **0.99** | COMPLETE — 8/8 epochs, gate FAIL (count/split/merge) |
| R-011 | M2b-SEP | <= 1.5 T4h | **0.75** | COMPLETE — 6/6 epochs, gate FAIL |
| R-012 | M2c-COUNT | <= 2.0 T4h (H7) | **0.54** | COMPLETE — 4/4 epochs, gate FAIL |
| D1 | micro-sam diagnostic | <= 0.25 T4h | 0 | not authorized; no gate change |
| conditional | future decisive arm | <= 1.5 T4h | 0 | S3-022 blocked; no full-gate prediction or H8 |
| reserve | unallocated | remaining 4.64 T4h | 0 | held; >=3.14 T4h must remain after any arm |

## Kernels observed (read-only `kernels list --user bikasash --page-size 20`)

Last run timestamps and status verified via `kaggle kernels status`:

| Ref | Last run (UTC) | Status |
|-----|----------------|--------|
| bikasash/he-dapi-softprior-512 | 2026-11-18 11:39:17 | COMPLETE (2.08 T4h) |
| bikasash/he-dapi-f1-schedule16-512 | 2026-11-13 07:02:34 | COMPLETE |
| bikasash/he-dapi-eval-registered-val-e12 | 2026-11-14 16:38:38 | COMPLETE |
| bikasash/he-dapi-heprior-512 | 2026-11-11 08:10:53 | COMPLETE |
| bikasash/he-dapi-tranche-a3-prior-instance-512 | 2026-11-12 09:18:24 | COMPLETE |

Other refs seen in listing (not individually status-checked): `he-dapi-fix-small-download`,
`he-dapi-tranche-b-r1-reverse-512`, `he-dapi-heprior20-512`, `he-dapi-tranche-a-instance-512`,
`he-dapi-u001-shared-trunk-pilot`, `he-dapi-paired-stage25c-forward-dice`,
`he-dapi-paired-stage25b-reverse-ext`, `he-dapi-paired-stage25b-reverse`,
`he-dapi-paired-stage25b-forward`, `he-dapi-paired-stage25-reverse`,
`he-dapi-cyclegan-ch2-256-r-007`, `he-dapi-paired-ch2-1024-both`,
`he-dapi-cyclegan-hemit-dapi2he-256`, `he-dapi-cyclegan-hemit-dapi2he-1024`,
`he-dapi-dapi2he-quality-eval-cpu`, `he-dapi-he2dapi-quality-eval-cpu`.

## Rules

- **`kaggle kernels push` and `kaggle kernels output` (pull) require a
  `bash scripts/crash_guard.sh --preflight` result of SAFE.** Full user approval
  for the Stage 3 next step was granted 2026-11-19; the production-approval rule
  still applies to any `cd-production` environment.
- No GPU launch without recorded stage budget headroom above.
- Read-only operations permitted: `list`, `status`, `logs`, `files`.
- Note: Kaggle CLI 2.2.4 is outdated vs 2.2.5 (warning only, not an error).

## 2026-11-20 — M2b-SEP prepared; preflight blocked

- M2b-SEP pre-registered/implemented/CPU-smoked; no Kaggle push.
- Preflight 2026-11-20T04:04:19Z **BLOCKED**: `SwapFree 264MB < 300MB`.
  No launch, no pull, no GPU spend.
- Planned reservation: M2b <=1.5 T4h; D1 micro-sam diagnostic <=0.25 T4h;
  conditional micro-sam prior/target <=1.0 T4h each. Stage remains
  3.07/9 used, 5.93 remaining.
- Resolve swap (reboot WSL or end the 968MB `opencode` swap holder), rerun
  preflight, then build/upload the code bundle and push one T4 kernel.

## Errors

None. All commands succeeded.

## 2026-11-18 — M1 soft-prior (COMPLETE, gate FAIL)

- Kernel: `bikasash/he-dapi-softprior-512` v1, T4, 16 epochs, cap 3 T4h.
- Started 2026-11-18T09:05Z (queued); COMPLETE at 11:39:17Z.
- Runtime from logs: 7475 s = **2.08 T4h**. Kernel billable hours may round up
  on Kaggle; use 2.08 for the program ledger, leaving **6.92 T4h** in the stage.
- Result: best object e1 micro F1 0.3089 vs gate 0.3256; count error 0.4340 and
  density r 0.7865 also fail. **DO_NOT_PROMOTE.** See
  `docs/research/M1_SOFTPRIOR_RESULT.md`.
- No extension or second M1 arm launched. Any new GPU run needs approval.
