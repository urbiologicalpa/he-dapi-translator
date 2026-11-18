# Kaggle Budget — S1-008

- Date: 2026-11-17 (UTC)
- Account: `bikasash` (values not recorded)
- Auth method: token file `~/.kaggle/api_token` (mode 600) passed via
  `KAGGLE_API_TOKEN` env var for each call; `~/.kaggle/kaggle.json` also present
  (mode 600). No `KAGGLE_*` shell env vars set persistently.
- Stage cap: **9 T4h**
- Used: **0 T4h**
- Remaining: **9 T4h**

## Per-run budget

| Run | Milestone | Planned | Used | Status |
|-----|-----------|---------|------|--------|
| R-008 | M0 | 0 T4h (CPU) | 0 | planned |
| R-009 | M1 | <= 3 T4h | 0 | planned |
| reserve | — | remaining ~6 T4h | 0 | held |

## Kernels observed (read-only `kernels list --user bikasash --page-size 20`)

Last run timestamps and status verified via `kaggle kernels status`:

| Ref | Last run (UTC) | Status |
|-----|----------------|--------|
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

- **`kaggle kernels push` and `kaggle kernels output` (pull) require explicit user approval
  AND a `bash scripts/crash_guard.sh --preflight` result of SAFE.**
- No GPU launch without recorded stage budget headroom above.
- Read-only operations permitted: `list`, `status`, `logs`, `files`.
- Note: Kaggle CLI 2.2.4 is outdated vs 2.2.5 (warning only, not an error).

## Errors

None. All commands succeeded.
