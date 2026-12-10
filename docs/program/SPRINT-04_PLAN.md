# Sprint 04 — bidirectional product, evidence, production, and human review

Status: **ACTIVE — launched 2026-12-05; initial jobs are 0 GPU**  
Window: 2026-12-05 → 2026-12-11 UTC  
Program manager: `program-manager`  
Product goal: one research-use bidirectional H&E↔DAPI product with independent
forward/reverse evidence gates, patch + WSI paths, honest limitations, and a
fail-closed human-review route.

## 1. Non-negotiable industry standards

- No gate relaxation, post-hoc checkpoint selection, test945 leakage, promotion,
  clinical wording, or production auto-approval.
- Forward and reverse have independent gates. Reverse output is **H&E-like
  visualization**, never "recovered diagnostic H&E".
- Same checkpoint SHA across API/UI/Docker/HF/packages; synthetic watermark,
  explicit limitations, resource budgets, abstention/OOD behavior, and rollback.
- StarDist remains an object proxy, not a pathology reference standard. Human
  readers are the reference standard for the human-review track.
- Agents may prepare H1/recruitment logistics but cannot sign the protocol,
  enroll readers, open the blind key, or force consensus.
- Initial work is 0 GPU. Any Kaggle/GPU spend requires its pre-registration,
  SAFE preflight, budget headroom, and the appropriate human approval.

## 2. Workstreams and initial ledger

| ID | Owner | Initial deliverable | Exit/gate |
|---|---|---|---|
| S3-028 | review-coordinator | Pathologist-lead recruitment + H1 readiness pack: role specification, experience rubric, COI, compensation decision inputs, OSF/ethics/DUA checklist, outreach templates, timeline | Process complete; no signature/contact/enrollment implied; human H1 remains pending |
| S3-029 | eval-auditor | Reverse-direction baseline and evidence-gap audit using existing artifacts | Current reverse metrics/artifacts+SHA; missing full-split, qualitative, hallucination, external-OOD and release evidence; no gate invention after results |
| S3-030 | ml-engineer | Bidirectional product/manifest audit: direction router, forward/reverse artifact identity, API/UI/packages/Docker/HF, patch/WSI, ONNX, watermark/abstention | Same-SHA matrix + UAT gaps + focused verification; no production deploy |
| S3-031 | kaggle-ops | Research and production budget scenarios | Current 4.36/9 T4h reconciled; forward/reverse/confirmation/reserve options; no push/pull/spend |
| S3-032 | research-lead | Integrated bidirectional research plan after S3-029/030/031 | Forward/reverse mechanisms, literature, decisive 0-GPU tests, possible arms with directional predictions and stop rules |
| S3-033 | program-manager | Consolidated execution decision after S3-028..032 | Ordered implementation queue, human decisions, dates, gates, budget; no unapproved launch |

## 3. Execution sequence

### Phase A — evidence and recruitment launch (Dec 5)

Run S3-028, S3-029, S3-030, and S3-031 in parallel, within role WIP and host
memory limits. These jobs establish facts and logistics; they do not approve a
model, protocol, budget increase, or deployment.

### Phase B — integrated plan (Dec 6)

S3-032 combines reverse evidence, product gaps, literature, and budget. S3-033
then selects only eligible implementation jobs:

1. Product correctness/security/UAT fixes that do not change scientific claims.
2. A **new** memory-bounded 0-GPU D-A implementation contract if it preserves
   the frozen science and has a feasible resource plan.
3. Reverse-direction 0-GPU evaluation/hallucination protocol before any reverse
   training proposal.
4. H1 owner/pathologist signature and recruitment actions that actually require
   humans.

### Phase C — implementation and verification (Dec 7–10)

Implement approved product fixes and 0-GPU diagnostics. Every task needs an
artifact+SHA or test result. GPU arms remain separate human-gated decisions.

### Sprint review (Dec 11)

Report forward/reverse evidence, product-UAT closure, recruitment state, budget
used/reserved, and the next human decisions. No date is treated as permission
to relax a gate.

## 4. Budget frame

Current Stage 3 use is **4.36/9 T4h**, leaving **4.64 T4h**. The existing
<=1.5 T4h arm rule preserves >=3.14 T4h. That is insufficient to assume both a
forward and reverse training program plus confirmation without a new owner
budget decision. S3-031 must provide alternatives, including a 0-GPU-first
scenario and an expanded-budget scenario. No expanded scenario is active until
the owner explicitly approves its cap.

## 5. Human-review track and realistic schedule

H1 needs a named protocol owner and a named, qualified human pathologist lead.
Recruitment preparation starts now; actual selection, compensation, ethics/DUA,
OSF submission, sign-off, and enrollment remain human actions.

After H1 (`T0`), current readiness evidence estimates pilot completion around
**T0+8–13 weeks** and full MRMC/release around **4–6 months**, including reader
recruitment and the minimum 21-day washout. Product engineering proceeds in
parallel but cannot substitute for reader evidence or model gates.

## 6. Sprint success criteria

- Both directions have an explicit, evidence-linked baseline and remaining-gate
  map.
- Product same-SHA/UAT/deployment gaps are implemented or assigned with tests.
- Pathologist recruitment/H1 package is actionable by the owner immediately.
- Budget scenarios cover forward, reverse, confirmation, production validation,
  and reserve without hidden spend.
- Any launched model diagnostic is 0 GPU, pre-registered, memory-bounded, and
  stopped after its fixed result.
- No claim, human approval, or production status is simulated.
