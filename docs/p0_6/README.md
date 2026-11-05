# P0.6 manual review

Open `he2dapi_atlas.png` and `dapi2he_atlas.png` (or the individual case PNGs)
and fill `manual_review_sheet.csv`. This is the human adjudication step for the
Phase 0 exit; it does not authorize a release by itself.

Scoring fields:

- `nuclear_fidelity_1to5`: 5 = nuclei clearly separated and correctly placed;
  1 = unusable.
- `artifact_severity_1to5`: 5 = severe blur, saturation, white field, or texture
  invention; 1 = none.
- `hallucination_1to5`: 5 = clearly invented tissue/glands/stroma; 1 = none.
  For forward, treat extra DAPI nuclei in empty H&E as hallucination.
- `display_issue_yes_no`: note dark output, clipping, or preview-window issues.

Record only what is visible. Do not infer DAPI accuracy from synthetic H&E, and
do not treat these atlases as AR-09 or clinical evidence. The cases are the
worst-selected examples, not a representative quality estimate; use the
per-source tables in `*_failure_map.md` for that.
