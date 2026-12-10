# Sprint 02 — root-cause sprint to a legacy baseline

Status: **ACTIVE** (owner directive 2026-11-26: all roles engaged, diagnostic
first, no unverified claims)
Program manager: `program-manager`
Window: 2026-11-26 → 2026-12-02 UTC
Stage: 3 | GPU used 4.36/9 T4h | remaining **4.64 T4h**
Gate v2 frozen: `15497d67aaf61d6e96f301cb27592eaf9af519fb897cbf087fb9052662ba2702`

## 1. Why this sprint exists

Four pre-registered arms (M1, M2, M2b, M2c) all fail the same gate triad —
**count, split, merge** — while F1, density, p99 and blank can pass. Changing
the count-loss form (M2c) made count worse. Threshold sweeps found no operating
point that passes. M4 showed labels, registration and the evaluator are clean.
We have therefore been treating symptoms, not the mechanism.

This sprint stops model-arm roulette. It is a **diagnostic sprint**: isolate the
failure with existing artifacts (0 GPU), name the mechanism, and only then
pre-register one decisive arm. The deliverable is a **legacy baseline
definition** (what "done" means for a stable product model), not another
optimistic run.

## 2. Hypotheses to discriminate (not yet claims)

| ID | Hypothesis | Decisive 0-GPU test | If true |
|---|---|---|---|
| H-A | **Decoder/operating-point loss**: generator maps contain separable nuclei, but StarDist post-processing discards them | Oracle decode of raw probability/aux separation maps on fixed patches; compare to StarDist output | Fix decode/post-process; no retrain |
| H-B | **Target/eval mismatch**: training aux targets (nuclei/separation/boundary) are generated at a different scale/threshold/width than eval GT | Recompute targets from GT and compare to training tensors; measure interface width and object counts | Rebuild targets; one short arm |
| H-C | **Objective misalignment**: count loss and pixel losses do not reward instance separation/count at the operating point | Gradient/behavior probe on synthetic blobs; check loss response to split/merge/count perturbations | New composite objective, pre-registered |
| H-D | **Representation/capacity**: fixed 512/ngf64 cannot represent dense nuclei at 1024 eval | Tiny-subset overfit test (10 patches, object eval) and error-vs-density curve | Capacity arm justified (M3) |
| H-E | **Train/eval domain gap**: patch sampling/augmentation differs from full-field 1024 eval | Compare train patch stats vs eval patch stats; error by density/source (M4 already partly done) | Data/augmentation fix |

Rule: an arm is allowed only if a test gives a **directional prediction of a
gate crossing**. "Try it and see" is out of scope.

## 3. Task ledger (Sprint 02)

| ID | Owner | Task | Deps | Deliverable / verification |
|---|---|---|---|---|
| S3-014 | eval-auditor | Error forensics on existing M1/M2/M2b/M2c per-image JSONs: FP/FN by size, density, source; split-vs-merge coupling; Pareto front of prob_thresh/NMS | — | `docs/research/s2_diag/eval/ERROR_FORENSICS.md` + JSON; reproducible script |
| S3-015 | data-engineer | Training-target vs eval-GT audit: nuclei/separation/boundary channels, scale, thresholds, 1:1 rows; quantify mismatch | — | `docs/research/s2_diag/data/TARGET_AUDIT.md` + manifest/SHA |
| S3-016 | ml-engineer | Code + training-signal audit: count/aux loss wiring, decoder, EMA, resume; synthetic perturbation tests | — | `docs/research/s2_diag/ml/CODE_AUDIT.md` + tests pass |
| S3-017 | research-lead | Literature-grounded hypothesis matrix; rank H-A..H-E; decision memo with stop rules | S3-014..S3-016 | `docs/research/s2_diag/research/HYPOTHESIS_MATRIX.md` |
| S3-009 | host-safety-qa | Host gate + QA baseline: preflight, swap remediation, suite, memory envelope for diagnostics (expanded) | — | `docs/research/s2_diag/host/HOST_GATE.md` |
| S3-019 | claims-docs-officer | Documentation standard + Sprint 02 registry/log skeleton + legacy model-card draft (facts only) | — | `docs/program/SPRINT-02_DOC_STANDARD.md`, `docs/MODEL_CARD_LEGACY_DRAFT.md` |
| S3-020 | review-coordinator | Review readiness plan (no approval): H1 dependencies, pilot pack, timeline | — | `docs/research/s2_diag/review/REVIEW_READINESS.md` |
| S3-021 | program-manager | Consolidate diagnostics; gate decision; define legacy baseline; no GPU before H8 | S3-014..S3-017, S3-009, S3-019, S3-020 | `docs/research/S2_DECISION.md` |
| S3-022 | ml-engineer | Conditional decisive arm (≤1.5 T4h) after S3-021 + H8 | S3-021, H8 | pre-registration + launch evidence |

WIP: one active task per role; one paid GPU run program-wide. S3-022 stays
`blocked` until S3-021 and H8.

## 4. Orchestration and handoffs

```
eval-auditor ─┐
data-engineer ├─> research-lead (hypothesis matrix) ─> program-manager (gate)
ml-engineer  ─┘                                         │
host-safety-qa ─────────────────────────────────────────┤
claims-docs-officer ── documentation standard ──────────┤
review-coordinator ── review readiness ─────────────────┘
                                                        │
                                          H8 (human) ──> S3-022 one arm
```

- Each agent writes only under its own `docs/research/s2_diag/<role>/` plus the
  named deliverable. No edits to `TASKS.json`, `BOARD.md`, `LIVE_STATE.md`,
  `TRACKER.md`, `CLAIMS.md`, shared code, or git state.
- The program manager is the only writer of the ledger/board/shared docs.
- Inputs are read-only: `docs/research/m{1,2,2b,2c}/`, `docs/research/m4/`,
  `data/processed/` metadata, `src/`, `configs/`. **No test945. No GPU. No
  Kaggle. No network** except `research-lead` literature search.
- Every handoff includes artifact path + SHA-256 + exact command + stop
  conditions.

## 5. Documentation and no-hallucination standard

- One sprint-log line per action:
  `UTC | task | role | action | command/artifact | result | next`.
- Every claim in a deliverable cites a file path and SHA-256 or a test count.
- Numbers must be recomputed from artifacts; no copy-from-memory.
- Unknown/unavailable data is written as `UNKNOWN` with the reason.
- Result files are immutable; new dated files only.
- A task is `done` only with artifact + SHA + verification command/result.
- No performance claim, promotion, push, or public wording in this sprint.
  Release wording belongs to H5 and `docs/CLAIMS.md`.

## 6. Host and budget gates

- Host preflight is currently **BLOCKED** (SwapFree 151 MB < 300 MB). Diagnostics
  must stay light (<1 GB RSS); heavy model loads wait for host remediation.
- No Kaggle push/pull and no GPU without a SAFE preflight and H8.
- Budget reserve: keep **≥3.14 T4h** after any decisive arm (spend ≤1.5 T4h).

## 7. Schedule

| Day | Work | Exit |
|---|---|---|
| 0 (Nov 26) | Launch 7 diagnostics in parallel; write plan/ledger | all tasks `in_progress` with artifact dirs |
| 1 (Nov 27) | Forensics + target + code audits complete | S3-014/015/016 done |
| 2 (Nov 28) | Literature matrix + host + docs + review readiness | S3-017/009/019/020 done |
| 3 (Nov 29) | PM gate: mechanism named or `INCONCLUSIVE` | S3-021 + decision memo |
| 4 (Dec 1) | If evidence supports: pre-register one arm; H8 | S3-022 ready/blocked |
| 5 (Dec 2) | Legacy baseline spec + model card + sprint review | sprint close |

## 8. Exit criteria

- **Pass:** one mechanism supported by ≥2 independent tests, with a predicted
  gate crossing and a pre-registered ≤1.5 T4h arm.
- **Pivot:** no mechanism passes; stop GPU arms and define the legacy baseline
  at the current best honest operating point (likely legacy control + explicit
  limitations).
- **Either way:** ledger, board, sprint log, LIVE_STATE, progress.json updated;
  no unverified claim; no auto-promotion.
