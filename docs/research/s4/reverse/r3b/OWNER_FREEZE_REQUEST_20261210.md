# R3B owner freeze / authorization request — 2026-12-10

Status: **NOT AUTHORIZED — awaiting owner values.** CPU window acknowledged;
D01–D20 value freeze, dated authorization, and SAFE preflight still missing.

Owner action recorded: CPU window for R3B approved on 2026-12-10 (D19 partial).
This does **not** authorize execution by itself (fail-closed rule from
`PREP.md` and `REVERSE_QUALITY_QC_GATE_PROPOSAL.md` §8).

## 1. Why still blocked

`docs/research/s4/reverse/r3b/PREP.md` (sha256 `351cb1d5…`) and the frozen
rule `6c9d861e…` require, before any implementation/execution:

- [ ] owner freezes D01–D20 (at least every applicable row), especially D09;
- [ ] a new dated frozen-rule / authorization hash;
- [ ] a fresh dated inference window (start/stop UTC);
- [ ] SAFE host preflight immediately before launch.

The skeleton `scripts/research/s4_r3b.py` still refuses `--execute`; it will
not guess any of the values below.

## 2. D09 — exact values to freeze (from PREP.md §4)

Fill each; leave blank = still blocked.

| # | Decision | Owner value | Owner initials |
|---|---|---|---|
| D09.1 | surrounding-ring inner radius, outer radius, and median definition | | |
| D09.2 | referent of “that deterministic instance” for insertion | | |
| D09.3 | 32-px-grid destination margin, overlap test, deterministic tie-break | | |
| D09.4 | edited/unchanged mask dilation or erosion and border handling | | |
| D09.5 | eligible-row rule and missing-instance rule | | |
| D09.6 | artifact rubric and any directional/numeric response limit | | |

## 3. Other applicable D01–D20 rows

Full table: `docs/research/s4/research/REVERSE_QUALITY_QC_GATE_PROPOSAL.md` §8.
For R3B the applicable rows are D01, D02, D03, D04, D05, D07, D08, D09,
D11, D13, D18, D19. Rows still `UNKNOWN` (notably D04, D05, D07, D08) must be
given a value or explicitly declared out of scope for a **diagnostic-only**
R3B (no promotion/claim may rest on it).

- [ ] owner confirms applicable-row status (values or explicit diagnostic-only
      scope) — describe:

## 4. Authorization window (fill at launch time)

- start UTC: __________  stop UTC: __________ (cap ≤12 h)
- resource envelope: local CPU only, ≤1 GiB job-tree RSS, 0 T4h, one run
- preflight: `bash scripts/crash_guard.sh --preflight` must return SAFE
- no resume, no altered-parameter retry, no GPU/Kaggle/network inference

## 5. Owner signature

- owner: ____________________  date_utc: __________
- frozen-rule SHA-256 (assigned after values are fixed): ____________________

Until every box above is filled, S3-050 stays **BLOCKED** and no inference runs.
