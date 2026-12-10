# Registry sync B — S5-008 (2026-12-10)

Task: **S5-008 (claims-docs-officer)**  
Date: 2026-12-10 UTC  
Repo HEAD at edit: `e24a9f769acb99dac6e1f280a9df81333cfd34b6` (`e24a9f7`, 2026-12-10)
plus the documentation edits recorded here.  
Scope: close the three items left open by
`docs/research/s4/docs/REGISTRY_SYNC_20261210.md`: the R-012 (M2c-COUNT)
cross-reference, per-run git SHAs for R-013–R-017, and the two P0-4a source-file
pins.

Non-actions: no claim upgrade, no model load, no inference, no network, no
GPU/Kaggle/test945, no data/log/checkpoint edit, no promotion, no commit/push.
No result or evidence JSON was modified. Only real paths, commits, and hashes
observed in this checkout were used; nothing was inferred.

## 1. R-012 cross-reference

`docs/PLAN.md` §5 keeps its append-only R-001–R-018 rows unchanged except for the
per-row `git` notes in §2 below. One footnote line was added under the table,
after the existing S5-007 note:

> *R-012 cross-reference (S5-008, 2026-12-10): R-012 = M2c-COUNT, recorded in
> `docs/program/KAGGLE_BUDGET.md` § Per-run budget (0.54 T4h used; COMPLETE —
> 4/4 epochs, gate FAIL). No duplicate R-012 row is added here.*

R-012 (M2c-COUNT) therefore remains recorded once, in
`docs/program/KAGGLE_BUDGET.md`; §5 now explicitly points to it.

## 2. Git SHA coverage for R-013–R-017

Method: for each row's primary evidence artifact,

```bash
git log -1 --format='%h %ad' --date=short -- <artifact>
git log --diff-filter=A -1 --format='%h %ad' --date=short -- <artifact>
```

All five artifacts are tracked; none is untracked, so no `untracked` marker was
needed. Each returned the same commit for first-add and last-touch.

| ID | Primary artifact | git (introduced+last touch) |
|---|---|---|
| R-013 | `docs/research/s4/reverse/r1b/r1b_20261207.json` | `520f4c5` 2026-12-10 |
| R-014 | `docs/research/s4/reverse/r3a/r3a_20261208.json` | `520f4c5` 2026-12-10 |
| R-015 | `docs/research/s4/product/onnx/P0_2_RESULT.md` | `520f4c5` 2026-12-10 |
| R-016 | `docs/research/s4/product/P0_4A_PROVENANCE.md` | `520f4c5` 2026-12-10 |
| R-017 | `docs/research/s4/product/P0_4B_STRUCTURAL_QC.md` | `520f4c5` 2026-12-10 |

Coverage: **5/5 rows** for R-013–R-017. The same compact note
`; git `520f4c5` (2026-12-10, introduced+last touch)` was appended to each row's
Evidence cell in `docs/PLAN.md` §5. R-018 already recorded local commit
`520f4c5` and was not changed.

## 3. P0-4a source-file pin reconciliation

Current hashes were computed with:

```bash
sha256sum packages/he-dapi/README.md packages/he-dapi/tests/test_he_dapi.py
```

Later-pin check: the changed/key-file tables in `P0_4B_STRUCTURAL_QC.md` §6 and
`P0_4C_OUTPUT_QC.md` §7 were searched for both paths. Neither file appears in
either table. `P0_4B_STRUCTURAL_QC.md` §4 cites
`packages/he-dapi/tests/test_he_dapi.py` only as a `pytest` path, with no hash.
No superseding evidence pin was found.

| File | P0-4a pin | Current observed | Later recorded pin | Verdict |
|---|---|---|---|---|
| `packages/he-dapi/README.md` | `329c6f668f44310b15ab25f7e902e2b941042a85f94f62d3d8227356a77b54b0` | `ff4f63d6c81a3c994de1f8bbae55cf6ff022122702aa22be32b953667d6cbacc` | none | **NOT SUPERSEDED — pin reconciled to observed hash** |
| `packages/he-dapi/tests/test_he_dapi.py` | `1af7ca853914070afbb8a6abbf2a78bf4e49d47e52f4c525f5d09f47cfdbff45` | `2673d989a1c35d79c68d2025f6e90e8f23e1a04d41dffecb5580674f988b278b` | none | **NOT SUPERSEDED — pin reconciled to observed hash** |

The observed values match §4 of
`docs/research/s4/data/ARTIFACT_INTEGRITY_20261210.md`. That audit had no later
recorded replacement for these two files; this document is that later record.
`P0_4A_PROVENANCE.md` was deliberately left unmodified so its historical
SHA-256 `25b3242d66980ce7a5ca6aa548f329b312e70974b2d581c6d493c2ebb7886631`
(recorded in `docs/PLAN.md` §5 R-016) stays valid.

## 4. Files changed by this task and SHA-256

| File | SHA-256 after edit |
|---|---|
| `docs/PLAN.md` | `b28e8c551f7b6e7074abced3d24bb0f1e3910a29223c9731147a661dd31ffa4b` |
| `docs/research/s4/docs/REGISTRY_SYNC_20261210B.md` | reported in the final line of this document |

## 5. Commands used

```bash
git rev-parse HEAD
git log -1 --format='%h %ad %s' --date=short
git log -1 --format='%h %ad' --date=short -- <artifact>        # R-013..R-017
git log --diff-filter=A -1 --format='%h %ad' --date=short -- <artifact>
git ls-files --error-unmatch <artifact>
sha256sum packages/he-dapi/README.md packages/he-dapi/tests/test_he_dapi.py
sha256sum docs/PLAN.md
grep -n 'README.md\|test_he_dapi' docs/research/s4/product/P0_4B_STRUCTURAL_QC.md \
  docs/research/s4/product/P0_4C_OUTPUT_QC.md
```

## 6. Residual mismatch

- The two historical P0-4a pins still differ from the current file bytes. This
  note reconciles them to observed hashes; it does not rewrite the historical
  P0-4a evidence document. A future integrity audit should treat this document
  as the later recorded pin.
- R-012 still has no §5 row by design; the cross-reference points to
  `docs/program/KAGGLE_BUDGET.md`.
- The recorded git SHA `520f4c5` is the repository commit that introduced the
  evidence artifacts, not a per-run launch commit; it cannot distinguish
  individual run start times.
- No claim level, model-card claim, gate, dataset, log, or checkpoint changed.

Document SHA-256 (over all preceding lines; this line excluded): bf9f4e34cb528de37c442653224304ffab96b72924a0a76f175f2c413ca4cb59
