# R3B owner freeze / authorization request — 2026-12-10

Status: **D09 APPROVED AND FROZEN (2026-12-10).** Execution still pending
implementation + SAFE preflight; no inference has run.

Owner approval recorded: D09 values below approved 2026-12-10; CPU window
approved (D19). Frozen rule `FROZEN_RULE_20261210.json` sha256
`892029cd9fbe8c47079d84133ec4f8c3e224d9308eb948e7851c7843b69176e5`;
authorization `AUTHORIZATION_20261210.md`. The current `s4_r3b.py` still
refuses `--execute` and does not implement deletion/insertion, so execution is
S6-003, not this task.

## 1. Why still blocked

`docs/research/s4/reverse/r3b/PREP.md` (sha256 `351cb1d5…`) and the frozen
rule `6c9d861e…` require, before any implementation/execution:

- [ ] owner freezes D01–D20 (at least every applicable row), especially D09;
- [ ] a new dated frozen-rule / authorization hash;
- [ ] a fresh dated inference window (start/stop UTC);
- [ ] SAFE host preflight immediately before launch.

The skeleton `scripts/research/s4_r3b.py` still refuses `--execute`; it will
not guess any of the values below.

## 2. D09 — proposed values (data-grounded) + owner sign

Evidence measured read-only from the working tree (0 GPU, no inference):
`data/processed/hemit_val_512.h5` (`dapi`, 630x512x512) at the R3B rows
`0,10,...,620`; Otsu foreground + connected components (20–5000 px filter):
63/63 rows have >=1 object (min 4, median 172 nuclei/row); nucleus equivalent
radius p10/p50/p90 = **6.7 / 9.8 / 12.3 px**. P0.3 median centroid error is
~1–4 px; mask-band precedent in `scripts/research/s2_target_audit.py` is
1 px erosion + 1 px dilation (~3 px band). These ground the proposal below.

| # | Decision | Proposed value (evidence) | Owner approve (Y/N) |
|---|---|---|---|
| D09.1 | surrounding-ring inner/outer radius + median | ring = pixels at 2–6 px outside the instance mask (4 px band); per-channel median over ring; empty ring -> row not eligible for deletion. (median nucleus r≈10 px; 2 px gap clears ~1–4 px centroid error) | |
| D09.2 | insertion “deterministic instance” | per row, the instance whose area is closest to that row’s median instance area; ties -> lowest label id | |
| D09.3 | 32-px grid margin / overlap / tie-break | 32-px grid; instance must stay >=32 px from patch border; no overlap with existing instances dilated by 2 px; choose center maximizing min distance to existing centroids; tie -> smallest (row,col) then (y,x) | |
| D09.4 | edited/unchanged mask dilation/erosion + border | edited = instance ∪ dilate(2 px); unchanged = complement of dilate(6 px); clip at border; border-touching rows excluded from unchanged-mask stats (reported, not imputed) | |
| D09.5 | eligible rows / missing instances | fixed 63 rows; eligible if >=1 instance and non-empty ring; missing-instance rows enumerated as not eligible, never imputed; denominators = eligible count | |
| D09.6 | artifact rubric + response limit | diagnostic report-only: counts/rates + review flags, **no numeric pass/fail limit**; persistent edited-region structure = review flag; directional limits stay UNKNOWN and are not a promotion gate | |

If approved, the frozen-rule JSON + SHA-256 is generated from this table only;
no other value is added silently.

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
