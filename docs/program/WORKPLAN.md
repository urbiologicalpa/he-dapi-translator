# Workplan — next 50% of remaining Stage 3 scope

Date: 2026-11-21 UTC
Owner: program-manager
Horizon: 2026-11-21 → 2026-12-04 (two weeks)
Definition of “half”: close roughly half of the remaining Stage 3 gap — finish
the M2b decision, run one evidence-backed next mechanism **or** the M4 data
audit, refresh the claim/model-card package, and leave Track P ready for the
human gate. No gate is relaxed to hit the date.

## 1. Starting point

| Item | State |
|---|---|
| M0 control matrix | COMPLETE; gate v2 frozen `15497d67…` |
| M1 soft prior | COMPLETE, DO_NOT_PROMOTE (count/split/merge fail) |
| M2-CAL | COMPLETE, DO_NOT_PROMOTE (best F1 e1 0.3587; count .3695, split .0714, merge .0665) |
| M2b-SEP | Training COMPLETE 6/6, **0.75 T4h**; object eval running; e1 provisional DO_NOT_PROMOTE |
| GPU budget | **3.82 / 9 T4h** used; **5.18 T4h** remaining; report at 7.2 |
| Test945 | sealed (H4 pending) |
| Claims | C2 SUPPORTED; C0/C1/C3/C4/C5/C6 PARTIAL; H5 pending |
| Git | H6 approved; pending Stage 3 code/docs to be committed |

During evaluation, the authoritative run state is `docs/LIVE_STATE.md`; do not
start a second paid GPU run.

## 2. Agent bandwidth (one active task per role)

| Role | Now | Bandwidth | Next assignment |
|---|---|---|---|
| program-manager | coordinating M2b + this plan | 1 task | ledger/workplan, gate enforcement |
| eval-auditor | **busy**: M2b 6-checkpoint object eval (pid 3648) | 0 until ~05:05Z | verdict + result doc |
| kaggle-ops | idle after M2b pull (0.75 T4h recorded) | 1 task | next kernel only after pre-registration |
| ml-engineer | idle | 1 task | implement M3 **only** if object-progress evidence |
| data-engineer | idle | 1 CPU task | M4 label/registration audit if M2b fails |
| research-lead | idle | 1 task | M2b interpretation; M3/M4 decision memo |
| review-coordinator | blocked on H1 | 0 (human gate) | protocol package ready; no reader enrollment |
| claims-docs-officer | idle | 1 task | TRACKER/progress/claims/model-card sync |
| host-safety-qa | idle | 1 task | full suite + preflight before any next launch |

Practical concurrency: one local CPU eval (running) + one documentation task;
no second GPU run; no local training. Host headroom is ~2.4 GB available and
1 GB swap, so do not run StarDist eval and a full test suite at the same time.

## 3. Milestones

### W1 — close M2b and decide (Nov 21–27)

1. **S3-006** — finish all six full-field val1024 evals; record per-epoch
   F1/count/density/split/merge/p99 and a single verdict. Evidence:
   `docs/research/m2b/`, `docs/research/M2B_RESULT.md`.
2. **S3-007** — commit pending Stage 3 code/docs under H6 (no data, logs,
   secrets, or checkpoints). One commit for code+docs; a second for M2b
   results after the verdict.
3. **S3-008** — research-lead decision memo:
   - M3 (capacity/schedule) only if object metrics show monotone progress and
     the remaining failure is plausibly capacity-limited;
   - otherwise M4 data audit (0 GPU) first.
4. **S3-009** — host QA: full fast suite, secret scan, preflight; record pass
   counts and hashes before any next paid launch.
5. **S3-010** — claims/docs sync: TRACKER, progress.json, run registry R-011,
   CLAIMS rows C0/C1/C3, budget.

Exit gate W1: M2b verdict recorded; exactly one next mechanism chosen and
pre-registered, or M4 started; repo clean and pushed; no gate moved.

### W2 — execute one step and package (Nov 28–Dec 4)

- If **M3**: pre-register config/bundle/seed/gate/stop rules, CPU smoke, one
  ≤3 T4h T4 run, pull after COMPLETE + SAFE preflight, evaluate all epochs.
  This consumes at most 3.0 T4h → **6.82/9 used, 2.18 remaining**.
- If **M4**: label-noise and source-stratified error audit (0 GPU), plus a
  written decision on whether the next GPU spend is justified.
- Parallel (both branches): model-card addendum draft; Track P protocol package
  staged for H1; LinkedIn draft limited to approved claim wording.
- **No** test945, **no** promotion, **no** public performance claim.

Exit gate W2 (= half of remaining scope): one additional evidence-backed
decision is complete, claims/model card are current, and the next step is
either a pre-registered confirmation arm or a stop-and-report recommendation.

### Later (not launched by this plan)

- Dec 5–18: confirmation/closed-loop eval only if the next arm passes; else
  freeze technical report.
- Human pilot/MRMC remains schedule-bound on H1 (protocol sign-off + reader
  enrollment); it does not block the model track and cannot be shortened by
  agents.
- Test945 read remains H4 and only after gate v2 + human pilot pass.

## 4. Stop rules

- Stop the arm at the pre-registered epoch/T4h cap; no extension after seeing
  results.
- Stop if NaN, blank/saturation regression, or a new metric failure appears.
- Three tasks blocked on the same cause → escalate to the human owner.
- Any request to change gate v2 requires a new pre-registration and human
  approval.

## 5. Public/LinkedIn position (H5 pending)

**Not approved now:** product-performance promotion, “improved virtual
staining”, clinical/diagnostic wording, “first”, “SOTA”, or external-cohort
generalization.

**Possible after H5 approval:** a research-tool update limited to
- open-source, research-use alpha (synthetic output, not diagnostic),
- registration-aware evaluation changes conclusions (C2, SUPPORTED),
- gated bidirectional workflow is the intended USP (C1 still PARTIAL).

Technical-claim readiness requires all gate v2 items on the registered
val1024 protocol; product/pilot promotion additionally requires H1 and the
human review. Do not schedule a public performance post before those.
