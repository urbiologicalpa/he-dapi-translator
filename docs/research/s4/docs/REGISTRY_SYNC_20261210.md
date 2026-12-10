# Registry sync — S5-007 (2026-12-10)

Task: **S5-007 (claims-docs-officer)**  
Date: 2026-12-10 UTC  
Repo HEAD at sync: `456665afd66e8f786a7010881a171bbe2343974e`  
Scope: documentation-only backfill of the `docs/PLAN.md` §5 run registry, one
stale machine-status token in `docs/progress.json`, and one dated historical note
in `docs/MODEL_CARD_LEGACY_ADDENDUM.md`.

Non-actions: no claim upgrade, no model load, no inference, no network write, no
GPU/Kaggle/test945, no data/log/checkpoint edit, no promotion, no commit/push.
Only real paths and hashes from the committed S4 evidence or existing task
evidence were used; no metric or hash was invented.

## 1. Rows added to `docs/PLAN.md` §5

Appended after R-011, using the existing six-column R-* row format. IDs R-013–R-018
were used because R-012 (M2c-COUNT) already exists in
`docs/program/KAGGLE_BUDGET.md`; R-012 was not in scope for this backfill.

| ID | Subject | Verdict recorded | Primary evidence |
|---|---|---|---|
| R-013 | R1-B frozen R1 science rerun (directory-init-only fix); val512/630 FID/LPIPS + identity | COMPLETE n=630, measurement-only; identity `EQUAL` 46/46; FID 177.873841, LPIPS 0.458424; stop `NONE` | `docs/research/s4/reverse/r1b/r1b_20261207.json` SHA-256 `71451147…eefaf8` |
| R-014 | R3A cached-output hallucination/failure audit | COMPLETE `CACHE_INCOMPLETE` / `DO_NOT_PROMOTE`; raw cache 0/63; stop `ONE_FIXED_RESULT_NO_RESUME` | `docs/research/s4/reverse/r3a/r3a_20261208.json` SHA-256 `42a63438…32457b` |
| R-015 | P0-2 selected-artifact 512 FP32 ONNX export + parity (opset 17) | Forward PASS / reverse FAIL; P0-2 NOT CLOSED; no retry or tolerance change | `docs/research/s4/product/onnx/P0_2_RESULT.md` SHA-256 `e0496981…60cbf3` |
| R-016 | P0-4a persistent SYNTHETIC watermark + provenance/identity | COMPLETE; local engineering evidence; 0.1.4 packages local unpublished | `docs/research/s4/product/P0_4A_PROVENANCE.md` SHA-256 `25b3242d…886631` |
| R-017 | P0-4b structural QC + fail-closed abstention | COMPLETE; local engineering evidence; statistical OOD `UNSET` | `docs/research/s4/product/P0_4B_STRUCTURAL_QC.md` SHA-256 `877b4c0f…109f4` |
| R-018 | P0-4c deterministic output-QC + non-pixel abstention provenance | COMPLETE; local deterministic tests; no statistical/OOD threshold | `docs/research/s4/product/P0_4C_OUTPUT_QC.md` SHA-256 `c0b643b2…94195f` |

Full hashes for each row (identity/features/data/rule/runner, ONNX/result/manifest,
wheels) are in the `docs/PLAN.md` §5 rows themselves. R-013–R-018 are
measurement/engineering evidence only; none upgrades a claim or promotes a model.

## 2. Stale strings fixed

| File | Old string | New string | Method |
|---|---|---|---|
| `docs/progress.json` | `S3_039_R1B_RUNNING_PID_140760` | `S3_039_R1B_COMPLETE_FID177.873841_LPIPS0.458424` | Single-token edit only; no reformatting. `python3 -m json.tool docs/progress.json` passes. |

The edit is confined to the top-level `status` string. All other keys and
formatting are unchanged.

## 3. Model-card handling

Added one dated historical note to `docs/MODEL_CARD_LEGACY_ADDENDUM.md` after the
intro paragraph:

> **Historical citation note (2026-12-10 UTC):** the `[MC]`, `[CLAIMS]`, and
> `[TASKS]` SHA-256 pins in this dated 2026-11-30 addendum are historical
> snapshots of the artifacts cited at authoring time; `docs/MODEL_CARD_LEGACY_DRAFT.md`
> has since been superseded (see `docs/research/s4/docs/CLAIMS_SYNC_20261210.md`,
> F5). No result, gate, or claim level is changed.

The addendum's body, evidence table, and claim boundary were not otherwise
modified. No claim level was changed.

## 4. Post-edit file SHA-256

| File | SHA-256 |
|---|---|
| `docs/PLAN.md` | `1615d75bfac24a19848f8cb9dbebef2cd5342b732d84296a836e7dd05a2e24c8` |
| `docs/progress.json` | `9be70fd5f402f24cf5a87f37e7c89835bf1233ddbe148c4ceea27390aa13cf05` |
| `docs/MODEL_CARD_LEGACY_ADDENDUM.md` | `28204206bfdeca325f5585f7a43ec5d9da99536a858749643f7921659d42a2bf` |

## 5. Remaining mismatch

- **R-012 (M2c-COUNT) is still absent from `docs/PLAN.md` §5.** It is recorded in
  `docs/program/KAGGLE_BUDGET.md`; this task's row scope was R1-B, R3A, P0-2 ONNX,
  and P0-4a/b/c only, so R-012 was not added. It remains a registry gap for a
  future sync.
- Per-run git SHAs for R-013–R-017 are not recorded in the available evidence
  pins; only P0-4c records local commit `520f4c5`. No git SHA was inferred.
- The two P0-4a source-file pins noted in `ARTIFACT_INTEGRITY_20261210.md`
  (`packages/he-dapi/README.md`, `packages/he-dapi/tests/test_he_dapi.py`) remain
  unreconciled to a later recorded hash; this documentation task did not change
  or re-pin them.

Document SHA-256 (over all preceding lines; this line excluded): 2978820efd4372a674aebd0a165157aec75eb2f18258ba9523112636c15cc83a
