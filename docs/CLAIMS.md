# Claim register

Purpose: one place that says what this project may claim, what evidence supports
it, and what is still missing. A claim may only move `UNSUPPORTED → PARTIAL →
SUPPORTED` when the named artifact exists and is hashed. Public wording must
never exceed this register. See `docs/STAGE_3_BLUEPRINT.md` §1.4.

Status legend: **UNSUPPORTED** (no evidence), **PARTIAL** (evidence exists but
gates/humans incomplete), **SUPPORTED** (gate + artifact + human sign-off where
required).

| ID | Claim (max wording) | Status | Supporting artifact | What is still missing |
|---|---|---|---|---|
| C0 | Research-use H&E↔DAPI patch workflow with explicit “synthetic, not diagnostic” labeling | **PARTIAL** | `src/backend`, `src/frontend`, `packages/*`, `docs/MODEL_CARD.md`, `docs/MODEL_CARD_LEGACY_ADDENDUM.md` | release memo |
| C1 | One bidirectional workflow with independent direction gates and labeled failures | **PARTIAL** | `docs/STAGE_3_BLUEPRINT.md`, gate implementation, `docs/RESULTS.md`, `docs/MODEL_CARD_LEGACY_ADDENDUM.md` | both directions pass gate v2; release memo |
| C2 | Registration-aware evaluation/repair changes the conclusions of paired virtual-staining benchmarks | **SUPPORTED** | `docs/research/DATA_VS_TRAINING_BOTTLENECK.md`, `docs/research/artifacts/registration_*`, `docs/research/CONTROL_MATRIX.md`, `docs/research/control_matrix/*.json` | methods write-up; patient-level groups (current groups are source prefixes only) |
| C3 | Segmentation-before-staining (soft H&E-nuclei input prior) + instance-aware decoupling improves object fidelity over a matched control | **PARTIAL** | `docs/research/M1_SOFTPRIOR_RESULT.md`, `docs/research/M2_CAL_RESULT.md`: corrected full-field prior e1 F1 0.3587 / density 0.9161 vs legacy 0.2605 / 0.7905, but count 0.3695, split 0.0714 and merge 0.0665 fail gate; center-prior version failed F1 too; M2-CAL count loss did not pass gate. `docs/research/M2B_RESULT.md` and `docs/research/M2C_RESULT.md`: every epoch is `DO_NOT_PROMOTE`; `docs/MODEL_CARD_LEGACY_ADDENDUM.md`: D-C is correctness-only and D-A is technical `INCONCLUSIVE` with no aggregate | an arm that passes every gate-v2 threshold with matched-control support |
| C4 | Fail-closed, multi-agent-assisted MRMC review harness with false-consensus controls | **PARTIAL** | `src/review/`, `scripts/review/run_multiagent_review.py`, `tests/test_review_harness.py`, `docs/review_protocol/` (DRAFT) | approved protocol + human sign-offs; pilot; agent calibration |
| C5 | CPU-first, abstention-capable, resource-bounded deployment for research use | **PARTIAL** | backend limits/guards, `/models` SHA reporting, `docs/ARCHITECTURE_REVIEW.md` AR-02/AR-05 | latency/abstention benchmark; final model card |
| C6 | Agent-operated R&D program with role agents, ledger, WIP limits, and human gates | **PARTIAL** | `docs/program/*`, `.opencode/agent/*`, `scripts/program/pm.py`, `tests/test_program_ledger.py` | one full sprint with verified role handoffs and human-gate decisions |

### Dated evidence for the 2026-11-30 sync

- `docs/MODEL_CARD_LEGACY_ADDENDUM.md` — SHA-256 `679e226654cde5bd28f7acf88cd88568f1e08245f37cc34aba9c4e70a96879f1`.
- `docs/research/M2B_RESULT.md` — SHA-256 `c9d5ddf496f22e4bd7e452882bbb2ea28606b22f6335151a0b1431f38e8a16f5`.
- `docs/research/M2C_RESULT.md` — SHA-256 `64084ba40c3c4acd2893ef9b718c2d4f6546f635f7cd32cf8a678ad44509f057`.
- `docs/research/s2_diag/ml/DC_WIRING_REPAIR.md` — SHA-256 `b2c509f384e1cff5bc29aec1a0a02c16db2fda092af89d4593d5be5948cfc5fd`.
- `docs/research/s2_diag/eval/da/ORACLE_DECODE_RESULT.md` — SHA-256 `c40cf24e289dd040537b641f0f6213dcd76b5fdf6e95d5037ab27b2186f789a7`.

C0/C1/C3 remain **PARTIAL**. M2b and M2c remain `DO_NOT_PROMOTE`; D-C is
correctness-only; D-A is technical `INCONCLUSIVE` with no aggregate. Legacy e200
remains the non-promoted control/default; `test945` remains sealed; H1/H4/H5
remain pending.

## Prohibited wording until the corresponding claim is SUPPORTED

- “First” bidirectional H&E↔DAPI tool.
- “State-of-the-art”, “paper-equivalent”, or “clinical-grade”.
- DAPI→H&E output described as “recovered H&E” or diagnostic morphology.
- Any quantitative claim on `test945` before a single authorized read.
- Any HEMIT improvement generalized to external cohorts (maxpmx is OOD-only).

## Change process

1. Add or edit a row only with a dated artifact path and SHA-256.
2. `SUPPORTED` requires the pre-registered gate to pass, not a post-hoc metric.
3. Human-dependent claims (C4 and clinical wording) also require a signed
   protocol/consensus memo.
4. Record every change in `docs/LIVE_STATE.md` and `docs/TRACKER.md`.
