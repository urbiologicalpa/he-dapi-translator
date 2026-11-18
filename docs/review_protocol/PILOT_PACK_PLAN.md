# Pilot pack plan — S1-005 (24 cases per direction)

Status: **PLANNED / DRAFT**. No pack has been built with real cases. No reader
has been contacted. The pilot is **not release evidence**.

Basis: `docs/review_protocol/protocol.json` (DRAFT), Track P §2.3–2.5 of
`docs/NEXT_PLAN_V0_3.md`, and the harness in `src/review/pack.py`.

## 0. Non-negotiables

- 24 cases **per direction** (`he2dapi`, `dapi2he`), 48 pack rows per lane pair.
- Sealed key, balanced real/synthetic A/B, independent first read, no paired
  display, no model identity.
- Session 2 starts **>=21 full days** after that reader's session 1.
- Test945 is never sampled.
- The pilot estimates variance and fixes the rubric. It does not test a release
  gate and cannot be reported as validation.

## 1. Exact 24-case stratification (per direction)

| Block | Count | Selection rule | Analysis role |
|---|---:|---|---|
| In-domain evaluation | 18 | 3 density tertiles x 3 intensity tertiles x 2 replicates | Primary pilot variance |
| Negative/blank controls | 3 | 1 blank field, 1 empty/nuclear-poor field, 1 non-nuclear tissue field | False-nuclei / invented-structure screen |
| OOD controls | 3 | 1 per density tertile from the OOD source | Diagnostic screen only |
| **Total** | **24** | | |

In-domain 18-cell grid (2 cases per cell, one per source group where available):

| Density \ Intensity | I1 low | I2 mid | I3 high |
|---|---:|---:|---:|
| D1 low | 2 | 2 | 2 |
| D2 mid | 2 | 2 | 2 |
| D3 high | 2 | 2 | 2 |

Rules:

- Tertile cut points (density = nuclei/mm² proxy; intensity = mean nuclear
  signal) are computed on the registered validation pool and frozen in the pack
  manifest before any reader sees a case. The same cut points are reused for the
  full study.
- Within each in-domain cell, choose 1 case from source group S1 and 1 from S2
  when both exist. If only one in-domain source exists, draw both from it and
  record the single-source limitation; do not fabricate a source split.
- No case appears in both lanes as a separate row; both lanes derive from the
  same 24 parent fields where the direction exists, with direction-specific
  rendered images.
- Blank/negative and OOD rows always obtain synthetic counterparts from the
  same pipeline; they are scored like any case but flagged in the sealed key
  only.
- OOD and blank/negative rows are **excluded from the primary pilot variance**
  and reported separately.
- Test945: excluded at load time.

Coordinator master (`cases.csv`, not reader-facing) also records
`parent_id`, `source_group`, `density_tertile`, `intensity_tertile`,
`control_type`, and the frozen cut points.

## 2. A/B randomization and sealed key

- Per direction, exactly 12 cases have real in slot A and 12 have real in slot B
  (balanced; `build_pack` guarantees `len//2`).
- Pack seed: `20261124` (record in the build log; one seed per direction).
- Reader session slots alternate by `rater_id` parity (`R01` A then B, `R02` B
  then A, ...), giving crossover across readers.
- `key.json` contains slot truth, source paths, strata, and seed; its SHA-256 is
  written to `pack.json` and to the coordinator log. It is not opened until all
  scores are locked and hashed.
- Build order (agent, dry-run only until HUMAN approval):

```bash
python -m scripts.review.run_multiagent_review pack \
  --manifest <coordinator>/pilot_he2dapi.jsonl \
  --out /tmp/pilot_he2dapi --seed 20261124 --direction he2dapi --readers 3 --copy-files
python -m scripts.review.run_multiagent_review pack \
  --manifest <coordinator>/pilot_dapi2he.jsonl \
  --out /tmp/pilot_dapi2he --seed 20261124 --direction dapi2he --readers 3 --copy-files
python -m scripts.review.run_multiagent_review verify --pack /tmp/pilot_he2dapi
python -m scripts.review.run_multiagent_review verify --pack /tmp/pilot_dapi2he
```

- `--copy-files` strips original filenames (A/B names only).
- Any leak or paired adjacency: stop, rebuild from scratch, log incident.

## 3. Reader-facing files and columns

`schedule.csv` (one image per row):

| rater_id | session | display_order | case_uid | slot | image | stratum_code |

`scoring_sheet.csv` — forward (`he2dapi`):

| rater_id | session | display_order | case_uid | slot | nuclear_visibility_1to7 | separability_1to7 | count_estimate | false_nuclei_0to5 | artifact_severity_1to5 | display_issue_yes_no | confidence_1to3 | action | free_text |

`scoring_sheet.csv` — reverse (`dapi2he`):

| rater_id | session | display_order | case_uid | slot | nuclear_preservation_1to7 | morphology_plausibility_1to7 | hallucination_present_yes_no | hallucination_type | artifact_severity_1to5 | saturation_blank_yes_no | confidence_1to3 | action | free_text |

Rules: `action` is one of `accept | amend | reject | escalate` (or `ABSTAIN`).
No source, model, prompt, or checkpoint column. `stratum_code` is opaque
(`S01`, `S02`, ...) and is not decoded in the reader pack. `free_text` must not
contain reader identity or patient-like identifiers.

Per reader: 2 sessions x 24 rows = 48 scoring rows per lane; 3 readers = 144
rows per lane. Full pack: 288 scoring rows across both directions.

## 4. Washout calendar (relative to 2026-11-24, a Tuesday)

Earliest session 2 = session 1 date + 21 days. If session 1 runs on
2026-11-24, earliest session 2 is **2026-12-15**. A reader whose session 1 ends
later shifts session 2 by the same number of days.

| Wave | Reader(s) | Session 1 (UTC) | Earliest session 2 (UTC) | Notes |
|---|---|---|---|---|
| Build | agent | 2026-11-20 | — | dry-run pack only; no readers |
| W1 | R01 | 2026-11-24 | 2026-12-15 | earliest legal start |
| W1 | R02 | 2026-11-24 | 2026-12-15 | complementary slot |
| W2 | R03 | 2026-11-27 | 2026-12-18 | staggered |
| W2 | R04 | 2026-11-27 | 2026-12-18 | only if approved |
| W3 | R05 | 2026-12-01 | 2026-12-22 | target 5th reader |
| Lock | — | 2026-12-23 | — | scores hashed and locked |
| Unblind | HUMAN | 2026-12-23 | — | after lock; key opened by human |
| Analysis | agent | 2026-12-24 → 2026-12-30 | — | pilot variance report |

- Record actual `session_1_utc` / `session_2_utc` in `readers.csv`; enforcement is
  timestamp-based, not self-report.
- If a reader cannot meet 21 days, they skip session 2; do not shorten washout.
- Pilot reads must finish before the full-study pack is frozen.

## 5. Pilot analysis (variance -> full-study size)

Primary pilot quantities:

1. Paired reader-average difference (real minus synthetic) per direction, with
   two-way bootstrap CI (readers x cases), using `src/review/stats.py`.
2. SD of the paired difference `s_d`, and ICC(2,1) across readers.
3. Fleiss/Cohen kappa for actions; ICC for ordinal scores.
4. Count bias/limits of agreement against the real reference.
5. Abstention rate, scoring time per case, free-text ambiguity themes.
6. Agent pre-read calibration (kappa, ECE) on the human-graded subset only.

Case-count rule for the full study (pre-registered form):

```
n_cases = ceil( (z^2 * s_d^2 / h^2) * (1 + (k-1)*ICC) / k )
h = 0.25 points (1-7 scale), z = 1.96, k = target readers (5)
action: n = ceil( z^2 * p*(1-p) / 0.10^2 ), p = pilot accept rate
full N = max(n_cases, action_n), clipped to [80, 120]
```

Illustrative arithmetic only (not a result): if `s_d = 1.2` and `ICC = 0.3`,
then `n_cases = ceil(3.8416 * 1.44 / 0.0625 * 1.6 / 5) = ceil(28.3) = 29`,
which the clip raises to the 80-case floor. Replace with measured values.

Rules:

- Fix N from pilot **variance**, never from pilot effect size.
- If measured N exceeds 120, the human owner decides: narrow scope, add a
  direction-specific study, or accept a wider CI. Do not silently raise N.
- Rubric revision is allowed **once** after the pilot, then frozen; record the
  version and hash.
- Pilot subgroup cells are too small for inference; report them descriptively
  and use them only to check that no cell is systematically unreadable.

## 6. Why the pilot is not release evidence

- 24 cases/direction is underpowered for gate decisions and subgroup claims.
- Pilot readers also calibrate the rubric, so their scores are not independent
  of the instrument they helped refine.
- The pilot has no adjudication memo, no full MRMC analysis, and no release
  sign-off path.
- Any pilot signal is a planning input for the full study only. Release still
  requires the full 80–120 case/direction study, both directional gates, and the
  human release decision.
- Never cite pilot numbers in `docs/CLAIMS.md`, the model card, or any public
  material.
