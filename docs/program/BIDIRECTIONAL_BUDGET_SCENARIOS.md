# S3-031 — Bidirectional research and production budget scenarios

Date: 2026-12-05 UTC  
Status: **PLANNING ONLY — NO GPU, LAUNCH, CAP CHANGE, OR ARM SELECTION APPROVED**

> Every future duration and allocation below is an **ESTIMATE**, not an approval,
> promise, or statement that a scientific arm is justified. Scenario A is the
> recommended planning baseline. Scenario B options are mutually exclusive unless
> the owner explicitly approves a combined envelope that still fits the current
> cap and reserve. Scenario C is inactive unless the owner explicitly raises the
> cap. This document does not choose the science, promote a model, open test945,
> or authorize production deployment.

## 1. Reconciled Stage 3 actuals

The local ledger, task ledger, live state, and four result reports agree on
**4.36/9 T4h used and 4.64 T4h remaining** [E1–E8, E12]. No Kaggle CLI call was
needed or made for this reconciliation.

| Run | Kernel / scope | Approved run ceiling | Observed stream time | Ledger T4h | Result |
|---|---|---:|---:|---:|---|
| R-008 / M0 | Local CPU control matrix | 0 | 0 | **0.00** | Complete; no GPU |
| R-009 / M1 | `bikasash/he-dapi-softprior-512` v1 | 3.00 | 7,475 s | **2.08** | Complete; gate fail |
| R-010 / M2-CAL | `bikasash/he-dapi-m2cal-512` v1 | 2.00 | 3,568 s | **0.99** | Complete; gate fail |
| R-011 / M2b-SEP | `bikasash/he-dapi-m2b-sep-512` v1 | 1.50 | 2,708 s | **0.75** | Complete; gate fail |
| R-012 / M2c-COUNT | `bikasash/he-dapi-m2c-count-512` v1 | 2.00 (H7); 1.50 run stop | 1,934 s | **0.54** | Complete; gate fail |
| **Total** | Four paid Stage 3 runs | — | **15,685 s** | **4.36** | — |

Arithmetic check: `15,685 / 3,600 = 4.356944... T4h`, rounded to **4.36**;
`9 - 4.356944... = 4.643056... T4h`, rounded to **4.64**. The displayed per-run
values also sum to 4.36. These are program stream-time accounting values, not a
new Kaggle invoice query; future planning should use the conservative billable
value if Kaggle reports a larger value [E2, E4–E7].

Current controls:

- **Uncommitted headroom:** 4.64 T4h.
- **Existing single-arm ceiling:** <=1.50 T4h.
- **Mandatory reserve after any such arm:** >=**3.14 T4h** (`4.64 - 1.50`).
- **Maximum discretionary envelope under the current cap:** **1.50 T4h**, not
  4.64 T4h, because the reserve is not silently spendable.
- S3-022 remains blocked: there is no H8 approval or full-gate directional
  prediction. No new GPU arm is authorized [E3].
- The completed runs imply roughly **0.12–0.14 T4h per epoch** for their particular
  512-pixel recipes. This is only a calibration range; architecture, validation,
  resolution, reverse rendering, evaluator, startup, failures, and Kaggle billing
  can change future cost.

## 2. Scenario A — 0-GPU-first diagnostics and product hardening

**Planning recommendation: use this scenario now.**

| Item | Estimate |
|---|---:|
| Additional T4h | **0.00** |
| Stage used / remaining | **4.36 / 4.64 T4h** |
| Explicit reserve preserved | **4.64 T4h** |
| New model or direction selected | **No** |

Work eligible under this scenario, subject to the existing task and human gates:

1. **Use existing artifacts first:** reconcile forward/reverse checkpoint identity;
   complete read-only metric/provenance audits; design full-val630, grouped-CI,
   qualitative, hallucination, saturation/blank, counterfactual, and external-OOD
   reports without sweeping checkpoints or thresholds.
2. **Memory-bounded CPU diagnostics:** run only pre-registered, fixed-result tests;
   retain the 1 GiB hard-stop lesson from D-A. CPU wall time and RAM are real costs
   even when T4h is zero. Do not turn an inconclusive diagnostic into repeated
   altered retries [E3, E12].
3. **Patch-product hardening:** exact same-SHA checks across manifest, API, UI,
   packages, Docker, HF, and evaluation; real both-direction artifact smoke tests;
   ONNX numerical parity for the exact shipped checkpoint; bounded uploads/workers;
   synthetic labels/watermark; abstention/OOD behavior; rollback evidence [E9].
4. **Production-validation preparation:** CPU latency/RSS/throughput measurements,
   failure injection, container and package tests, representative patch UAT, and a
   UAT results template. Do not treat the historical quick UAT as model validation.
5. **Human-review logistics:** metadata schemas, synthetic dry-runs, reader rubric
   and recruitment materials. H1, OSF, ethics/DUA, compensation, enrollment,
   non-dry packs, unblinding, and reader analysis remain human-gated [E10].
6. **WSI contract only on the weak host:** tiny synthetic ragged/seam/coverage tests
   and resource/preflight design. Real SVS/OME-TIFF UAT belongs on a separately
   resourced worker, not the 3.7 GB WSL host [E9].

**Exit/report:** an evidence-backed integrated plan may propose, but not launch,
future arms with directional predictions, frozen independent direction gates,
fixed evaluation scope, measured resource envelopes, and stop rules. Scenario A
does not establish that either direction merits training.

## 3. Scenario B — options inside the current 9 T4h cap

All rows below are **alternative, non-stackable planning envelopes**. Each keeps
at least **3.14 T4h** in reserve and respects the <=1.50 T4h discretionary
ceiling. Savings from an under-run remain unspent; they do not automatically fund
another row. Every option still needs scientific justification, pre-registration,
appropriate owner approval, SAFE preflight, and one-kernel-at-a-time execution.

| Option | Possible scope, not a selected arm | Training EST. | Eval./confirmation EST. | Total EST. | Remaining / reserve after maximum | Explicitly not funded |
|---|---|---:|---:|---:|---:|---|
| **B-F** | One bounded forward research package | 0.75–1.25 | 0.10–0.25 | **0.85–1.50** | **3.14–3.79** | Reverse training; independent confirmation; WSI |
| **B-R** | One bounded reverse research package | 0.75–1.25 | 0.10–0.25 | **0.85–1.50** | **3.14–3.79** | Forward training; independent confirmation; WSI |
| **B-C** | Confirmation/evaluation only on already frozen artifact(s) and protocol | 0.00 | 0.25–0.75 | **0.25–0.75** | **3.89–4.39** | New training; another exploratory arm; test945 |
| **B-S** | Two deliberately small directional screens, only if one pre-registered combined plan fits | 0.50–0.60 each | 0.20–0.30 shared | **1.20–1.50** | **3.14–3.44** | Two full arms; independent confirmation; WSI |

Consequences:

- **B-F and B-R are not both automatically affordable.** At their maxima they would
  estimate 3.00 T4h and leave only 1.64 T4h, violating the 3.14 T4h reserve.
- Adding a normal B-C confirmation after a maximum B-F or B-R also violates the
  current discretionary envelope. A train-plus-confirmation program therefore
  needs either a smaller explicitly approved combined design or Scenario C.
- B-S is not evidence that two meaningful arms are justified or adequately powered;
  it is only a capped resource shape for S3-032/S3-033 to accept or reject.
- Confirmation means repeating a frozen artifact/protocol or evaluating a frozen
  confirmation set, not selecting a better epoch afterward. Test945 remains sealed
  and requires separate H4 authorization.
- Patch UAT can remain CPU/0-T4h under A. Any optional GPU production validation
  must fit inside the selected B envelope; there is no hidden production add-on.

## 4. Scenario C — expanded owner-decision cap for a serious bidirectional program

**Illustrative owner decision:** raise the total Stage 3 cap from **9 to 24 T4h**.
That is a **+15 T4h cap increase**, leaving **19.64 T4h** of future headroom after
the 4.36 T4h already used. This scenario is **inactive** without an explicit owner
decision on the new cap; even after a cap decision, each run still needs its own
scientific and operational gates.

| Future allocation | EST. maximum T4h | Purpose and guardrail |
|---|---:|---|
| Forward research | **4.50** | Multiple bounded attempts only if each has a pre-registered mechanism and stop rule; not a commitment to spend all of it |
| Reverse research | **4.50** | Separate program and independent gates; H&E-like visualization only, never recovered diagnostic H&E |
| Confirmation / replication | **2.50** | Frozen winner(s), frozen protocol, repeat/confirmation evaluation; cannot be diverted silently to exploration |
| Scientific evaluation | **2.00** | Full val630, grouped CIs, qualitative failures, reverse hallucination/counterfactual and external-OOD work; no test945 without H4 |
| Production validation / UAT compute | **1.00** | Optional GPU patch/full-field benchmarking, exact-artifact API/Docker/ONNX validation, and bounded WSI-worker tests; cloud non-T4 costs are separate |
| Technical contingency | **2.50** | OOM/infrastructure recovery or a pre-authorized rerun; failed attempts consume actuals and cannot reset the ledger |
| **Unallocated reserve** | **2.64** | Owner/PM-held reserve, not an arm and not a spending target |
| **Total future headroom** | **19.64** | Plus 4.36 already used = **24.00 T4h total cap** |

The forward and reverse allocations are planning envelopes, not claims that their
science, difficulty, or expected runtime is equivalent. Confirmation is budgeted
separately so a promising training result cannot consume the resources needed to
check it. Contingency is not permission for altered-parameter retries, threshold
shopping, seed shopping, or extensions after a scientific failure.

## 5. Production-validation and UAT compute considerations

1. **CPU-first patch validation is feasible but must be re-measured.** Historical
   measurements on the 3.7 GB host include 399 ms for a 512x512 forward ONNX patch,
   94 ms for a 256x256 reverse ONNX patch, and an extrapolated ~6.4 s/~1 GB RSS for
   a tiled 2048x2048 case [E8]. They are calibration references, **not SLAs**, do
   not cover every current/future checkpoint, and do not close the unknown
   full-field latency/memory/abstention envelope.
2. **Reader-pack inference is usually smaller than training compute.** The readiness
   plan calls for 24 cases/direction for a pilot and 80–120/direction for full MRMC
   [E10]. Frozen inference packs can be generated on CPU where memory and time
   permit, with all outputs and provenance hashed. Human recruitment, two sessions,
   and the >=21-day washout dominate elapsed time; pilot results are not release
   evidence.
3. **Evaluation is not free merely because training stops.** Full-field inference,
   StarDist/object metrics, counterfactuals, bootstrap analysis, external OOD,
   storage, and rerun handling need explicit wall-clock/RAM/disk estimates. T4h is
   only one resource ledger.
4. **WSI needs a separate production resource decision.** Real WSI requires a
   background/resumable worker, bounded concurrency, scratch/output budgets,
   pyramidal output, coverage/seam tests, max-dimension/RSS/disk/latency/failure-rate
   reporting, and rollback. Cloud CPU/GPU hours, storage, and egress are not captured
   by the T4h ledger and need separate costing/approval [E9].
5. **Production UAT evidence:** exact checkpoint SHA on every surface, real
   forward/reverse artifact smoke, ONNX parity, bounded-worker behavior, truthful
   synthetic/watermark labels, abstention/OOD tests, representative patch UAT, and
   rollback. No production deploy or production approval is included in any scenario.

## 6. Reporting and stop thresholds

### Budget/operations

- Report every run's seconds, stream T4h, conservative billable T4h if available,
  cumulative stage use, option allocation use, remaining headroom, and reserve.
- **80% reporting threshold:** current cap = **7.20 T4h total used**. Current use
  is 4.36 T4h (48.4%), leaving 2.84 T4h before that reporting point. Report also
  at 80% of each selected run/option envelope.
- If Scenario C is approved, its 80% stage reporting point becomes **19.20 T4h
  total used**; until then 7.20 remains the operative threshold.
- **Current hard cap:** 9.00 T4h; **current reserve floor:** 3.14 T4h;
  **current discretionary/run envelope:** <=1.50 T4h. Do not launch if the measured
  or forecast cost would cross the selected envelope or reserve.
- Stop on OOM, NaN, blank/degenerate output, missing identity/provenance, budget
  cap, or flat pre-registered progress. Technical failures still consume actuals.
  One paid run at a time; SAFE preflight before launch or output pull.

### Scientific and product reporting

- Do not relax the existing forward gate-v2 reference: micro F1 >=0.3256, count
  error <=0.30, density r >=0.90, split <=0.0640, merge <=0.0627, p99 <=80, and
  blank 0 [E11]. These values are reported here for continuity, not as a new arm
  justification. Freeze the applicable protocol before any future run.
- Reverse needs its own pre-registered numeric gate and report scope, including
  location preservation, saturation/blank behavior, hallucination/counterfactual
  checks, qualitative failures, and external OOD. This document does not invent
  those thresholds or borrow forward F1 as a reverse gate.
- Report full-split denominators, per-image provenance, grouped CIs, failures, and
  immutable artifact SHAs. Do not substitute val63, pixel metrics, a pilot, or UAT
  for release evidence. Test945 requires H4; promotion/release requires H5.
- Pre-register production pass/fail thresholds for the exact artifact and workload
  before UAT: latency, RSS, disk, concurrency, numerical parity, coverage/seams,
  failure rate, abstention/OOD behavior, and rollback. Historical benchmark numbers
  must not silently become acceptance thresholds.

## 7. Owner decision required

1. **Recommended planning path:** retain the 9 T4h cap and execute Scenario A;
  preserve all 4.64 T4h while S3-029/030/032 establish evidence and S3-033 decides
  the implementation queue.
2. If a paid option is later justified, explicitly select **one** Scenario B
  envelope (or a smaller combined envelope) and approve its scientific launch gate;
  do not assume forward + reverse + confirmation fits.
3. For a serious train-and-confirm bidirectional program, explicitly approve or
  reject the illustrative **24 T4h total cap** and its allocations. Silence leaves
  the current 9 T4h cap unchanged.

## 8. Evidence register (local files; SHA-256 recomputed 2026-12-05)

| ID | Artifact | SHA-256 |
|---|---|---|
| E1 | `docs/program/SPRINT-04_PLAN.md` | `0b2cd90719bf14570f0d0dea8411557731fadcea73f844f247256625584dd2b4` |
| E2 | `docs/program/KAGGLE_BUDGET.md` | `dae425d83136c351050ee62d019cdbf2d5fdf1c76f98a26b37986d637fe756ea` |
| E3 | `docs/program/TASKS.json` | `ea5c3cd2e54eb82df2391044b5b159362771aa63561437fb310a16313745614e` |
| E4 | `docs/research/M1_SOFTPRIOR_RESULT.md` | `a4657d524b7e49e9b62b896488bc5a95614bd9a367c82ceb158ebb79838367f7` |
| E5 | `docs/research/M2_CAL_RESULT.md` | `5685c628dd03ca92f2a1c96467a91504c6aef5c0868c36d1e5284c893ccd23a3` |
| E6 | `docs/research/M2B_RESULT.md` | `c9d5ddf496f22e4bd7e452882bbb2ea28606b22f6335151a0b1431f38e8a16f5` |
| E7 | `docs/research/M2C_RESULT.md` | `64084ba40c3c4acd2893ef9b718c2d4f6546f635f7cd32cf8a678ad44509f057` |
| E8 | `docs/BENCHMARK.md` | `663e259422b0b71313ed3fba885c48151cacf040928599e4e884ad14998c52f8` |
| E9 | `docs/ARCHITECTURE_REVIEW.md` | `73b16e9112a450ff9377c746bc2331624d2aef47b699822c8d9101929dc9a5a7` |
| E10 | `docs/research/s2_diag/review/REVIEW_READINESS.md` | `91cad50994cc7d6187512ffd9fd12a917ab9db199cff4ae411dd7541a3488fda` |
| E11 | `docs/research/control_matrix/gate_v2.txt` | `a51cb0232a11f9c9e7815b348071bcf7c98f52ff46d7700f07d3d13592fe7e7f` |
| E12 | `docs/LIVE_STATE.md` | `cadcfd837478aa7fc23f2ec78965c21e70c046f1baa3a1f75282d4f1401bc243` |
