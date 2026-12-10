# Sprint 03 plan — decisive 0-GPU decode and correctness closure

Status: **DECISIVE TASKS EXECUTED 2026-11-30; legacy-baseline branch complete**  
Window: 2026-12-03 → 2026-12-09 UTC  
Program manager: `program-manager`  
Stage GPU: 4.36/9 T4h used; no new GPU arm authorized

## 1. Objective

Resolve the smallest remaining mechanism question without more model-arm
roulette: determine whether the near-miss M2-CAL-e5/p0.5 operating point has
recoverable pre-NMS candidates, repair the proven separation-wiring defect, and
either advance a deterministic 0-GPU decoder screen or freeze the honest legacy
baseline.

## 2. Entry gates

- Owner-approved R1 swapfile applied interactively; preflight SAFE; S3-009 done.
- `docs/research/S2_DECISION.md` reviewed and S3-021 closed.
- No active training/Kaggle job; MemAvailable/SwapFree inside the host envelope.

## 3. Workstream

| Order | Proposed ID | Owner | Work | Exit evidence |
|---:|---|---|---|---|
| 1 | S3-023 | eval-auditor | Execute frozen D-A once: M2-CAL e5, p=0.5, same registered val1024/StarDist63, identical raw candidates, GT-assisted oracle upper bound | per-object match table + JSON + report + SHA; control reproduction; all resource hashes |
| 2 | S3-024 | ml-engineer | D-C correctness repair: route `aux_targets["separation"]` only; focused synthetic gradient/regression tests | focused tests pass; default/non-separation recipes unchanged; diff + report + SHA |
| 3 | S3-025 | data-engineer | D-E artifact-only train/eval distribution statistics, fixed subset and pre-registered readouts | manifest + JSON + report + SHA; H-E verdict |
| 4 | S3-026 | research-lead + eval-auditor | Only if D-A supports decoder loss: pre-register and run one deterministic non-oracle 0-GPU decode screen | every gate-v2 item on same 63 patches; no oracle/GT assistance |
| 5 | S3-027 | claims-docs-officer | If D-A fails/remains inconclusive: finalize legacy-baseline technical report and model-card addendum | facts-only report + SHA; no claim upgrade |

WIP remains one active task per role. D-A and D-C may run in parallel only if
the host memory envelope permits; otherwise D-C first because it is lighter.
D-E is independent but must not delay D-A. S3-026 and S3-027 are mutually
exclusive branches, not parallel scope growth.

## 4. Schedule

| Date | Target |
|---|---|
| Dec 3 | R1/preflight closure; D-C wiring repair and focused tests |
| Dec 4 | D-A single fixed oracle result; no retries with changed science |
| Dec 5 | PM adjudication: non-oracle decode branch or legacy-baseline branch |
| Dec 6–7 | Execute selected branch; D-E only within spare host bandwidth |
| Dec 8 | Independent artifact/hash/test verification; documentation sync |
| Dec 9 | Sprint review; decide whether any future arm meets the admission rule |

## 5. Hard stop rules

- D-A support requires both oracle micro F1 >=0.32558310827399956 and >=50% of
  default FN GT objects having a pre-NMS IoU>=0.5 candidate.
- Oracle results are upper bounds, never gate passes, selected checkpoints, or
  deployable decoders.
- D-C/D-E establish correctness/mechanism only; they do not unlock retraining.
- No S3-022/H8 request unless two independent tests support one mechanism and a
  fixed 0-GPU screen predicts every gate-v2 item directionally.
- Any resource stop is `INCONCLUSIVE`, not a scientific negative.
- No test945, promotion, public claim, Kaggle push/pull, or GPU without the
  corresponding human gate and SAFE preflight.

## 6. Product position after this sprint

- **Expected research-tool outcome by Dec 9:** either a documented legacy
  baseline with known defects/limitations, or a validated 0-GPU decoder result
  that justifies a separately pre-registered next step.
- **Not promised:** a gate-passing model, clinical validation, or release.
- **Human review track:** H1 remains unsigned. S3-020 estimates pilot completion
  around T0+8–13 weeks and full MRMC/release around 4–6 months after H1; reader
  recruitment and the 21-day washout cannot be compressed by agents.

## 7. Execution outcome — 2026-11-30

- Entry host gate passed after R1; S3-009/S3-021 closed.
- **S3-024 D-C done:** one-key separation routing repair; focused 16 passed;
  full suite 156 passed / 1 skipped / 4 deselected. Correctness only.
- **S3-023 D-A done with INCONCLUSIVE resource stop:** 1/63 rows, peak RSS
  1285.9 MiB, no aggregate result. S3-026 was not opened.
- **S3-027 done:** legacy baseline technical report and model-card addendum
  finalized. S3-022 remains blocked; no GPU arm or promotion is authorized.
- D-E was not needed for the selected stop-and-report branch and is deferred.
