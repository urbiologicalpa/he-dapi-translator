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
| C0 | Research-use H&E↔DAPI patch workflow with explicit “synthetic, not diagnostic” labeling | **PARTIAL** | `src/backend`, `src/frontend`, `packages/*`, `docs/MODEL_CARD.md` | final model-card addendum; release memo |
| C1 | One bidirectional workflow with independent direction gates and labeled failures | **PARTIAL** | `docs/STAGE_3_BLUEPRINT.md`, gate implementation, `docs/RESULTS.md` | both directions pass gate v2; release memo |
| C2 | Registration-aware evaluation/repair changes the conclusions of paired virtual-staining benchmarks | **SUPPORTED** | `docs/research/DATA_VS_TRAINING_BOTTLENECK.md`, `docs/research/artifacts/registration_*`, `docs/research/CONTROL_MATRIX.md`, `docs/research/control_matrix/*.json` | methods write-up; patient-level groups (current groups are source prefixes only) |
| C3 | Segmentation-before-staining (soft H&E-nuclei input prior) + instance-aware decoupling improves object fidelity over a matched control | **PARTIAL** | `docs/research/M1_SOFTPRIOR_RESULT.md`, `docs/research/M2_CAL_RESULT.md`: corrected full-field prior e1 F1 0.3587 / density 0.9161 vs legacy 0.2605 / 0.7905, but count 0.3695, split 0.0714 and merge 0.0665 fail gate; center-prior version failed F1 too; M2-CAL count loss did not pass gate | a prior/instance arm that passes count/split gate v2 |
| C4 | Fail-closed, multi-agent-assisted MRMC review harness with false-consensus controls | **PARTIAL** | `src/review/`, `scripts/review/run_multiagent_review.py`, `tests/test_review_harness.py`, `docs/review_protocol/` (DRAFT) | approved protocol + human sign-offs; pilot; agent calibration |
| C5 | CPU-first, abstention-capable, resource-bounded deployment for research use | **PARTIAL** | backend limits/guards, `/models` SHA reporting, `docs/ARCHITECTURE_REVIEW.md` AR-02/AR-05 | latency/abstention benchmark; final model card |
| C6 | Agent-operated R&D program with role agents, ledger, WIP limits, and human gates | **PARTIAL** | `docs/program/*`, `.opencode/agent/*`, `scripts/program/pm.py`, `tests/test_program_ledger.py` | one full sprint with verified role handoffs and human-gate decisions |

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
