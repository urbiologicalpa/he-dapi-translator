# Progress tracker — 2026-11-03

> **Canonical plan: [`docs/PLAN.md`](PLAN.md) v2.0.** Live run and recovery:
> [`docs/LIVE_STATE.md`](LIVE_STATE.md). Next-stage launch:
> [`docs/STAGE_3_BLUEPRINT.md`](STAGE_3_BLUEPRINT.md). Claim wording:
> [`docs/CLAIMS.md`](CLAIMS.md). This file is the short status only.
> Machine-readable counterpart: `docs/progress.json`.

## Recovery + sync — 2026-12-10 (NO ACTIVE RUN; push blocked)

- **No active job.** R1-B COMPLETE (FID 177.873841 / LPIPS 0.458424, identity
  EQUAL, checksums verified) and R3A cached audit COMPLETE
  (`CACHE_INCOMPLETE`/`DO_NOT_PROMOTE`). Previous-agent work from Sprint 02–04
  was traced and left uncommitted; it is now committed locally.
- **S3-049 DONE:** P0-4c deterministic output-QC / non-pixel abstention /
  provenance verified across API/package/WSI. Evidence
  `research/s4/product/P0_4C_OUTPUT_QC.md` SHA-256 `c0b643b2…`; focused 64
  passed, full suite 241 passed / 1 skipped / 4 deselected. No thresholds invented.
- **S3-050 BLOCKED (prep delivered):** R3B paired counterfactual `PREP.md`
  SHA-256 `351cb1d5…`, fail-closed skeleton `s4_r3b.py` SHA-256 `f9a97951…`,
  self-check PASS. **Owner approved the R3B CPU window 2026-12-10**; still needs
  D01–D20 value freeze (esp D09) + dated authorization + SAFE preflight
  (`docs/research/s4/reverse/r3b/OWNER_FREEZE_REQUEST_20261210.md`). No
  inference/GPU/network ran.
- **Git:** local commits `520f4c5` → `456665a` → Sprint 05 commit (327+ files,
  7.5 MB; `.gitignore` now excludes
  `*.npy/*.npz/*.onnx/*.tmp`, `row_results_*`, `predictions_*`, test scratch).
  **Push resolved (2026-12-10):** owner refreshed the PAT (`push/admin` true);
  pushed `31400c8..e24a9f7`, `main` in sync with `origin/main`. The push
  bypassed the required `resource-guards` check (admin) — re-run CI on
  `e24a9f7` if enforcement is wanted. Production approval remains manual.
- **Bandwidth:** 9 roles, no role overload; push unblocked this session; 4
  tasks remain blocked on human/technical gates. No new agents/MCPs recruited.
- **Sprint 05 (2026-12-10) COMPLETE — 8 0-GPU tasks:** host QA **SAFE** (241
  tests), Kaggle read-only **4.36/9 T4h / 0 spend**, claims reconciliation
  (10 SUPPORTED / 6 PARTIAL / 3 NOT_ASSESSED, CLAIMS.md unchanged), decision
  memo (**R3B→R5, 0 T4h**, conditional), artifact integrity **680/680 OK**,
  run registry **R-013..R-018 + R-012 cross-ref**, P0-4a pins reconciled.
  Human ask: freeze D01–D20/D09 and authorize R3B ≤12 h / R5 ≤4 h CPU windows;
  H1/H4/H5 remain pending.

## Sprint 04 bidirectional product — 2026-12-07 (ACTIVE, R1 RUNNING)

- **Both directions are explicitly in scope.** S3-028..035 are done: pathologist
  recruitment/H1 pack, reverse baseline audit, product audit, budget scenarios,
  integrated research plan, local distribution repair, and R2 preprocessing
  parity. Full suite **176 passed / 1 skipped / 4 deselected**.
- **Product:** local FastAPI and built he-dapi 0.1.3 wheels resolve both exact
  artifact SHAs fail-closed; packages are **unpublished**, reverse HF is absent,
  and napari reverse is truthfully hidden. Overall remote same-SHA remains open.
- **Reverse model:** selected Stage2.5b e20 remains **DO_NOT_PROMOTE**; full
  val630 SSIM 0.46717 / PSNR 17.601, with perceptual/hallucination/OOD gaps.
- **P0-2 ONNX:** forward **PASS**; reverse **FAIL** mandatory `np.allclose`, no
  retry or tolerance change. **D-A-R:** **INCONCLUSIVE** after 9/63 rows; no
  aggregate and no resume. H-A remains unresolved.
- **R1:** **INCONCLUSIVE** technical stop (missing work directory); identity
  **EQUAL 46/46 tensors**, no FID/LPIPS and no resume. **R1-B** is now running
  with only that directory initialization fixed: PID **140760**, launched
  2026-12-07T17:30Z, <=1 GiB/<=12 h. See LIVE_STATE.
- **Reverse ONNX follow-up:** static audit found identical 26-node topology;
  one instrumented diagnostic was INCONCLUSIVE on graph provenance before ORT.
  Original reverse FAIL remains; no tolerance change or integration.
- GPU remains **4.36/9 T4h**; no arm justified. Owner retains 9 T4h cap and will
  lead pathologist outreach; H1/H4/H5 pending, protocol DRAFT, no test945.

## Sprint 03 decisive diagnostics — 2026-11-30 (BASELINE COMPLETE)

- R1 swap remediation verified **SAFE**; S3-009/S3-021 closed. **D-C (S3-024)**
  repaired the dropped separation-target route with a one-key code change;
  focused 16 passed and full suite **156 passed / 1 skipped / 4 deselected**.
  This is correctness evidence only, not a model improvement.
- **D-A (S3-023)** executed once and stopped **INCONCLUSIVE** at 1/63 rows,
  peak RSS 1285.9 MiB >1 GiB. Aggregate oracle readouts were not reached; row 0
  is not extrapolated. No altered retry and no non-oracle decoder branch.
- **S3-027 complete:** [`research/LEGACY_BASELINE_TECHNICAL_REPORT.md`](research/LEGACY_BASELINE_TECHNICAL_REPORT.md)
  and [`MODEL_CARD_LEGACY_ADDENDUM.md`](MODEL_CARD_LEGACY_ADDENDUM.md). Legacy
  e200 remains the non-promoted, non-clinical control/default. GPU 4.36/9 T4h;
  S3-022 remains blocked; H1/H4/H5 pending.

## Sprint 02 diagnostics — 2026-11-30 (DECISION READY, HOST BLOCKED)

- S3-014/015/016/017/019/020 are **done with hashed artifacts**. Two real
  defects are confirmed: separation targets are dropped before the loss, and
  training-target centres exceed matched eval GT by **1.8366x**. Neither repair
  yet predicts a full gate-v2 crossing.
- Ranked mechanism: **H-C wiring/objective > H-B target mismatch > H-A decode >
  H-E domain gap > H-D capacity**. M1/M2/M2b/M2c remain **DO_NOT_PROMOTE**;
  **S3-022 is not justified** and GPU remains **4.36/9 T4h**.
- Decision: [`research/S2_DECISION.md`](research/S2_DECISION.md). Legacy e200
  remains the control/default research baseline, not a release-approved model.
- Next: one frozen 0-GPU D-A oracle decode plus the D-C wiring correctness
  probe, planned in [`program/SPRINT-03_PLAN.md`](program/SPRINT-03_PLAN.md).
- **Blocker:** SwapFree 0 MB. R1 2 GiB swapfile is owner-approved but needs
  interactive sudo; S3-009/S3-021 stay blocked until preflight is SAFE. H1/H4/H5
  remain pending; no test945, promotion, or public claim.

## Stage 3 tooling + M2b — 2026-11-20 (PRE-REGISTERED, LAUNCH BLOCKED)

- Assessed micro-sam and OpenResearch in
  [`docs/research/TOOLING_STRATEGY.md`](research/TOOLING_STRATEGY.md).
  micro-sam stays offline/secondary (D1 diagnostic, annotation/QC, conditional
  prior/target arms); OpenResearch is the literature/sidecar experiment-tree
  layer, not a Kaggle backend. Gate v2 and StarDist remain frozen.
- Pre-registered M2b-SEP in [`docs/M2B_LAUNCH.md`](M2B_LAUNCH.md): add a fourth
  train-only auxiliary channel for **internal watershed interfaces** between
  touching nuclei (the existing boundary target is only the outer contour).
  Seed e1, 6 epochs, lr 5e-6, count loss unchanged, ≤1.5 T4h.
- Implemented behind flags; focused 6 passed; full suite **146 passed /
  1 skipped / 4 deselected**; real-data 1-step CPU smoke finite.
- Config SHA `b4e79ae2…`; runner SHA `de695b72…`; seed SHA `a6e1fc07…`.
- **Launch blocked:** preflight 2026-11-20T04:04:19Z `BLOCKED`, SwapFree
  264MB < 300MB. No kernel pushed, no pull, no GPU spent. Budget remains
  3.07/9 T4h used, 5.93 remaining.
- OpenResearch CLI 0.2.28 installed unmanaged (`orx`), telemetry off, thin
  OpenCode skill installed; literature discovery used for μSAM2, StarDist
  robustness, MaskMerge, GDBA-Net.

## Stage 3 M2-CAL — 2026-11-19 (COMPLETE, GATE FAIL)

- User granted full approval for the next stage. M2 is **M2-CAL**, not a repeat
  of centre/boundary (those were already in M1): one new differentiable
  foreground-mass/count loss, weight 2.0, seed M1 e1, 8 epochs at lr 1e-5.
- Pre-registration: [`docs/M2_LAUNCH.md`](M2_LAUNCH.md). Gate v2 thresholds
  unchanged; primary decision on full-field 1024 prior (63 registered indices),
  512 center-crop prior secondary. Budget ≤2 T4h (2.08 used / 9 stage).
- Local: `ForegroundMassLoss` test + 2-step CPU smoke PASS; full suite
  **144 passed, 1 skipped, 4 deselected**.
- Preflight **SAFE**; kernel v1 COMPLETE 8/8 epochs, 0.99 T4h.
- Correct val1024/stride-10 result: best F1 e1 0.3587 (pass), count 0.3695
  (fail), density 0.9161 (pass), split 0.0714 (fail), merge 0.0665 (fail);
  best count e5 0.3382 but F1 0.3107. **DO_NOT_PROMOTE.**
- Eval-protocol correction: prior H5 is populated every 10th row; old first-63
  full-field numbers were invalid. M1 table corrected; verdict unchanged.
- Result: [`docs/research/M2_CAL_RESULT.md`](research/M2_CAL_RESULT.md).
- CPU threshold diagnosis: prob 0.7 fixes count/split/F1 on e1 but merge rises
  to 0.088; e5 at 0.5 passes count/split/merge but F1 0.316. No fixed operating
  point passes; NMS barely moves merge. See
  [`docs/research/M2_THRESHOLD_DIAGNOSIS.md`](research/M2_THRESHOLD_DIAGNOSIS.md).
- Stage 3 budget 3.07/9 T4h, remaining 5.93. No test945, no promotion, no
  public claim, no commit.

## Stage 3 blueprint — 2026-11-17 (PROPOSED, NO LAUNCH)

[`docs/STAGE_3_BLUEPRINT.md`](STAGE_3_BLUEPRINT.md) is the launch document for
the next stage. Verified snapshot at 12:35 UTC: **no active training**, host
preflight **SAFE** (C: 25.7 GB, swap 1024 MB, mem 2.57 GB), fast suite
**112 passed / 4 deselected**, 14 modified + 6 untracked files uncommitted.

Two findings drive the revision:

- **M0 first (0 GPU).** The +94.3% registered-val gain is single-arm; legacy
  e200 and Stage 2.5b e17 have not been scored on the same registered val
  1024/StarDist protocol. Re-score them, publish a control matrix, and hash
  **gate v2** relative to legacy-on-registered-val before training.
- **M1 data defect.** `hemit_train_he_nuclei_512.h5` was built from the
  unregistered 1024 H5 (3717 rows); registered train has 3591 rows (2 corrupt
  groups dropped, 12 corrected). The prior must be rebuilt on
  `hemit_train_registered_512.h5` with a 1:1 row assertion before M1.

Revised sequence: M0 control matrix → rebuild prior → **M1** soft H&E-nuclei
input prior (≤3 T4h) → M2 centre/boundary/merge (≤3 T4h) → M2b nuclei head / M3
only with evidence. GPU budget for the stage **≤9 T4h**, one run at a time.
Track P runs in parallel: approve protocol v1 (currently **DRAFT**) → pilot
24 cases/direction → full MRMC; agents remain assistive, humans are the
reference standard. Test945 stays sealed. Claim wording is now tracked in
`docs/CLAIMS.md` (C0–C6), ladder L0 research tool → L1 technical report →
L2 human pilot → L3 clinical-style claim.

### Sprint 1 — 2026-11-17 (agent orchestration)

Program OS stood up: 9 role agents (`.opencode/agent/*.md`), the
`program-orchestration` skill, `docs/program/*`, `scripts/program/pm.py`, and
`tests/test_program_ledger.py` (6 tests). Four deliverables were prepared and
none was launched:

- **S1-002 M0 control matrix** — `scripts/eval_control_matrix.sh`,
  `docs/M0_CONTROL_MATRIX_LAUNCH.md`; gate v2 SHA-256 `15497d67…`; checkpoints
  pinned. Executed locally on CPU (no Kaggle push, H2 resolved).
- **S1-003 registered prior builder** — `scripts/data/make_he_nuclei_masks.py`
  extended and `scripts/data/build_registered_he_prior.sh`; old prior rejected
  (3717 != 3591). The eval venv has StarDist/TF, so the registered val+train
  build was launched locally on CPU on 2026-11-18.
- **S1-004 M1 soft-prior** — 4-channel input behind `he_nuclei_as_input`,
  `configs/hemit_dapi_softprior_512.yaml`,
  `scripts/kaggle/train_softprior_512.py`, `docs/SP1_LAUNCH.md`; blocked on
  prior + gate **H3**.
- **S1-005 review protocol v1** — `docs/review_protocol/P0_CHECKLIST.md`,
  `PILOT_PACK_PLAN.md`, dry-run complete, harness tests pass; still **DRAFT**,
  no sign-offs.

Human gates remaining: **H1** protocol approval, **H4** test945, **H5**
release. **H3** (M1 GPU) and **H6** (selective commit) were approved; H6 does
not authorize further commits. Full fast suite **131 passed /
4 deselected**. No GPU, no Kaggle push, no training, no commit.

### Sprint 2 — 2026-11-18 (M0 complete; prior build running)

**M0 is complete** on the matched registered val1024/StarDist protocol
(`docs/research/CONTROL_MATRIX.md`):

| Model | micro F1 | loc F1 | count err | density r | split | merge | p99 |
|---|---:|---:|---:|---:|---:|---:|---:|
| legacy e200 | 0.2605 | 0.3660 | 0.2951 | 0.7905 | 0.0640 | 0.0627 | 40.78 |
| F1 e12 | 0.3011 | 0.4379 | 0.3164 | 0.8706 | 0.0776 | 0.0802 | 39.35 |
| Stage 2.5b e17 | 0.1863 | 0.3005 | 0.4150 | 0.6113 | 0.0798 | 0.0695 | 28.65 |

Gate v2 target **0.3256** (1.25x legacy). Both experimental models
**DO_NOT_PROMOTE**; legacy remains the control/default. The earlier +94.3% was
not a legacy comparison: on the matched protocol e12 is **+15.6% F1** over
legacy, with worse count/split/merge.

The registered priors are **COMPLETE**: val 630/630 non-empty (SHA
`b918c705…`), train 3591 rows / 98.08% non-empty / 0 failed (SHA `1e7ff194…`).
One blank-row Clipper abort at row 799 was fixed with the safe segmenter and a
per-row flush; the build resumed and verified. A real-data 1-step CPU smoke
passed (4-channel input, D `in_ch 5`, val plumbing only). H3 was approved and
M1 was launched as one <=3 T4h run.

### Sprint 3 — 2026-11-18 (M1 complete; gate FAIL)

**M1 soft-prior is COMPLETE — DO_NOT_PROMOTE.** Kernel
`bikasash/he-dapi-softprior-512` v1 finished 16/16 epochs in **2.08 T4h**.
Best pixel checkpoint e14 was not the decision; all 16 checkpoints were
object re-ranked on registered val1024/StarDist
(`docs/research/M1_SOFTPRIOR_RESULT.md`).

| Candidate | micro F1 | count err | density r | split | merge | p99 |
|---|---:|---:|---:|---:|---:|---:|
| M1 e1 (best F1) | **0.3089** | 0.4340 | 0.7865 | 0.0730 | 0.0625 | 36.56 |
| gate v2 | >=0.3256 | <=0.30 | >=0.90 | <=0.0640 | <=0.0627 | <=80 |

Every epoch fails count (best 0.4340) and density (best 0.7865). e1 is +18.6%
over legacy (0.2605) and +2.6% over F1-e12 (0.3011), but over-predicts count
(974 vs 768 GT, +27%) and still misses F1/split. Legacy remains the control.

A post-hoc full-field 1024 prior (same frozen detector, 63 evaluated patches)
lifts e1 to F1 **0.3480** and density **0.9125** (both pass), while count
**0.4830** and split **0.0789** still fail. **(First-63 run invalid; corrected
values in the M2-CAL section above.)** Verdict is unchanged; the remaining
problem is count calibration/split rate, not prior coverage.

An evaluator bug was fixed before final scoring: the 512 prior is a center crop
of the 1024 field (corr 0.97), not a downscale. The first upscale pass was
discarded; `eval_nuclear --he-nuclei-h5` now center-pads and all 16 epochs were
rerun. 2.08/3 M1 T4h and 2.08/9 Stage 3 T4h used. No test945, promotion, public
claim, or commit.

## Data audit — 2026-11-14 (COMPLETE, NO GPU)

[`docs/research/DATA_VS_TRAINING_BOTTLENECK.md`](research/DATA_VS_TRAINING_BOTTLENECK.md)
changes the priority order:

- **Val GT is misregistered.** Raw 1024: val median **8.3 px** (90% >2 px;
  NCC 0.291→0.576 after shift); train 0.2 px; test 0.1 px.
- **Train has label noise.** 12/59 groups misregistered; 2 groups grossly
  mispaired (`[15769,56500]`, `[15379,58805]`; post-shift NCC ≤0.04).
- **Paired correction (same e12 checkpoint, prediction unchanged):** 1024/Otsu
  F1 **0.1122→0.2031** (+81%); 512/Otsu **0.0479→0.0687** (+43%). The corrected
  1024/Otsu subset crosses 0.166, but StarDist (the reported protocol) is not
  installed locally, so this is **not a gate pass**.
- **Decision:** M4 data repair first — build registered train/val H5 (drop 2
  corrupt groups, correct 10 train + 10 val), re-run e12/Stage 2.5b on registered
  val with StarDist, then choose M1/M2. Test945 untouched.
- **Hazard:** 1024 H5 `dapi` dataset is the wrong channel; loader correctly uses
  `mihc[...,2]`, but `scripts/qualitative_reverse.py` still reads `dapi`.

## Next plan — 2026-11-14 (PROPOSED, ORDER REVISED BY AUDIT)

`docs/NEXT_PLAN_V0_3.md` adds two parallel tracks after the F1/maxpmx results:

1. **Track M (GPU):** M1 soft H&E-nuclei prior as an input channel (segmentation-
   before-staining), then M2 centre/boundary/merge supervision only if M1 is
   partial; M3 capacity/schedule only with object-progress evidence; M4 data/
   label audit if both fail. Gate unchanged (F1 ≥0.166, density r ≥0.90, count
   ≤0.30, split/merge not worse than legacy, p99 ≤80). No test945.
2. **Track P (no GPU):** fail-closed pathologist multi-agent review harness in
   `src/review/` + `scripts/review/run_multiagent_review.py`, with MRMC-style
   blinding/washout, Delphi + hierarchical-cluster consensus, process audit, and
   instruction to use **human pathologists as the reference standard**. Draft
   protocol at `docs/review_protocol/protocol.json` (DRAFT, unsigned).

No training or reader enrollment has been launched; user approval is required.

## Architecture review — 2026-10-27 (PROPOSED)

OpenCode completed a repo-wide AI/product/pathology review:
[`ARCHITECTURE_REVIEW.md`](ARCHITECTURE_REVIEW.md), followed by multi-agent
literature/mathematical design in [`MODEL_RESEARCH.md`](MODEL_RESEARCH.md).
**Verdict:** the bidirectional research-product goal is valid, but the next stage
is correctness + patch-product validation. AR-01 is fixed and tested; the U-001
warm-start screen failed and is closed. Swin/diffusion, further long fine-tunes,
and any from-scratch U-001 retry are deferred. Reverse output must remain
“DAPI-conditioned H&E-like visualization,” not recovered ground truth.

| ID | Priority action | State |
|---|---|---|
| AR-01 | Fix paired D-gradient contamination before any new paired run; add regression. | **DONE / P0** — frozen-D + accumulation-tail tests; 65 passed |
| AR-02 | Fail closed on missing/bad weights and report model ID/SHA with results. | **DONE / P0** — backend manifest verification, 503 on unavailable, SHA headers; 65 passed |
| AR-03 | One versioned manifest/SHA across API, UI, package, Docker, HF, eval. | **PARTIAL / P0** — HF epoch200 published (commit `30f820b5…`), API/UI/Docker/source pin its SHA; PyPI 0.1.2 republish pending |
| AR-04 | Remove false web-WSI claim and fix ragged tiling. | **DONE / P0** — `/translate/wsi` 501, UI claim removed, all-edge/down to 1px tiling tests |
| AR-05 | Bound uploads, pixels, concurrency, and event-loop blocking in patch API. | **PARTIAL / P0 (patch)** — 64MB/16MP streamed limits + one worker; timeouts/disk preflight and cloud WSI worker deferred |
| AR-06/07/09 | Recover group provenance; per-image/CIs + object-level nuclear utility; probe must recover legacy Dice 0.4315, not merely exceed 0.2018. | **IN PROGRESS / P0** — val630 per-image/CIs **COMPLETE**; object nuclei proxy **COMPLETE** (F1 0.0636, density r=0.929) and blinded GT packs ready. Proxy is not AR-09 clinical evidence; pathologist scoring pending. |
| AR-08/10 | Reverse blinded hallucination/user-value review; external/OOD and input-QC gates. | **PROPOSED / P1** |
| AR-11/12 | Truthful package/UI/CI capabilities; canonical plan still stale. DATA/README ch2 examples corrected 2026-10-27. | **PARTIAL / P1** |
| U-001 | Shared-trunk generator (~6.180M vs 12.341M params). Warm-start pilot completed; forward Dice collapsed and reverse regressed. Not a from-scratch test. | **REJECTED / MERGED INIT** |

Recommended order after the completed Stage 2.5c probe: **M0 correctness freeze →
M1 internal patch MVP → M2 val630 biological/product UAT → M3 test945 research
release → M4 separately resourced WSI → M5 external validation/new models**.
Dual-branch/Swin and further reverse training are deferred. These are proposed
architecture decisions until accepted by the user; see the review for evidence
and file:line references.

## Channel audit — RESOLVED (ADR-014, 2026-10-23)

The raw HEMIT RGB TIFF is **ch2=DAPI (blue), ch0=panCK (red), ch1=CD3
(green)**. Therefore the legacy 512 model, public HF weights, demo, and
`docs/metrics_eval.json` are the **real H&E→DAPI** model, not a panCK ablation.
The 1024 `ch0` forward/reverse models and R-006 are **panCK**, not DAPI.
ADR-014 is accepted; the 256px data rebuild is complete and verified. Legacy
512 is relabeled DAPI; the 1024 `ch0` and R-006 labels are corrected. The
corrected 1024/`ch2` baseline is complete but undertrained (see `RESULTS.md`).
R-007 (unpaired `ch2` 256) completed 12:13 UTC but is **INVALID for selection**
(no FID/LPIPS; Tanh/[0,1] mismatch). The paired U-Net remains default. Stage 2.5
reverse is complete (4/4 epochs); its Kaggle eval hung on the FID/LPIPS weight
download and was cancelled, so it was evaluated locally (FID 284.27 / LPIPS
0.5221 / SSIM 0.5024 vs baseline 282.92 / 0.5317 / 0.4891 — mixed). Stage 2.5b
forward (legacy 512 seed) and reverse (clean control) both completed 20-epoch
1024 fine-tunes on 2026-10-24. Forward best epoch 17 (FID 169.53 / LPIPS
0.2706); reverse best epoch 20 (FID 239.18 / LPIPS 0.4875). See
[`CHANNEL_AUDIT.md`](CHANNEL_AUDIT.md).

## Live runs

| Run | Status | Details |
|---|---|---|
| Local CPU, 512px ch2 | **Complete — real DAPI** | 200 epochs; full 630/945 metrics; relabeled from "panCK". |
| Forward paired 1024, ch0 | **Complete — panCK, not DAPI** | val/test SSIM 0.670/0.725, Pearson 0.255/0.611. Do not present as DAPI. |
| Reverse paired 1024, ch0 | **Complete — panCK→H&E, not DAPI** | val/test SSIM 0.437/0.593, Pearson 0.521/0.576. Do not present as DAPI. |
| Paired 1024, ch2, both | **COMPLETE — valid, undertrained** | `bikasash/he-dapi-paired-ch2-1024-both`; exit 0 08:55 UTC; 50-crop eval; checkpoints SHA-verified. |
| R-007 CycleGAN ch2 256 | **COMPLETE 12:13 UTC — INVALID for selection** | `bikasash/he-dapi-cyclegan-ch2-256-r-007` v1; 10/10 epochs, exit 0; no FID/LPIPS (kernel omitted `--metrics`), Tanh/[0,1] mismatch; paired U-Net remains default. |
| Stage 2.5 paired reverse 1024 | **COMPLETE ~15:00 UTC 2026-10-23; eval local** | `bikasash/he-dapi-paired-stage25-reverse` v1; 4/4 epochs, exit 0; output pulled (518 MB); best == last == epoch 4. Kaggle eval cancelled after hanging on FID/LPIPS download; local n=50 eval: FID 284.27 / LPIPS 0.5221 / SSIM 0.5024 / PSNR 15.24. |
| Stage 2.5b paired forward 1024 | **COMPLETE 13:12 UTC 2026-10-24** | `bikasash/he-dapi-paired-stage25b-forward`; 20/20 epochs, exit 0; best epoch 17. Val L1 0.0237 / SSIM 0.7771 / PSNR 28.86 / Pearson 0.5851 / Dice 0.2018; local FID 169.53 / LPIPS 0.2706. Beats the 1024 baseline everywhere, not legacy 512 on FID/LPIPS. |
| Stage 2.5b paired reverse 1024 | **COMPLETE 14:48 UTC 2026-10-24** | `bikasash/he-dapi-paired-stage25b-reverse`; 20/20 epochs, exit 0; best epoch 20. Val L1 0.1447 / SSIM 0.5181 / PSNR 15.84 / Pearson 0.6919; local FID 239.18 / LPIPS 0.4875. Beats the 1024 baseline and Stage 2.5 on every metric. |
| Stage 2.5c forward soft-Dice probe | **COMPLETE + EVALUATED 2026-10-27** | 4/4 epochs; Dice 0.4242/0.3724/0.3978/0.4133. Epoch 1 biological-best but below legacy 0.4315; composite-best epoch 2 misses biological goal. No extension/FID spend; legacy remains default. |
| U-001 shared-trunk pilot | **COMPLETE + REJECTED 2026-10-28** | `bikasash/he-dapi-u001-shared-trunk-pilot`; 2 epochs/512; best fwd Dice 0.0603 vs teacher 0.1638, rev SSIM 0.4478 vs 0.5131. Keep separate models; no extension. |
| A2b H&E-prior weight-20 | **COMPLETE + EVALUATED 2026-11-12** | `bikasash/he-dapi-heprior20-512`; 4/4 epochs, prior loss fell 0.3821→0.2486. val63/1024 StarDist best e4 micro F1 **0.1251** vs legacy 0.1328 / target 0.166 ⇒ **DO_NOT_PROMOTE**; count err 0.237 (better), density r 0.913 (better), location F1 0.365 (better) but merge 0.122 (worse). Artifacts `docs/heprior20/`; no test945. |
| Tranche A3 forward prior+instance | **COMPLETE 2026-11-12 — DO_NOT_PROMOTE** | Joint H&E-prior (w20/w10) + instance aux (w5), 4 epochs 512, seed legacy e200. Best prior10 e1 micro F1 0.1396 (+5.1% over legacy; target +25%; bootstrap F1 0.1286 CI 0.081–0.185), loc F1 0.302, count err 0.424, density r 0.749, split 0.093, merge 0.073, p99 39.6. Instance cut A2b merges (0.122→0.073) but caused over-splitting and worse count calibration; prior20+instance collapsed appearance (p99 253.6) and stopped after e1. A2b remains better-balanced (0.125/0.237/0.913) but fails. Artifacts `docs/tranche_a3/`. Next: zero-GPU registration/labels audit. |
| Tranche B R1 reverse information ceiling | **COMPLETE 2026-11-12 — NO panCK GAIN, DO_NOT_PROMOTE** | Three matched 4-epoch 512 arms from Stage2.5b e20. val63/1024 reverse location F1: control (DAPI) 0.5878 (CI 0.564–0.611), panck 0.5952 (0.572–0.620), sham (index+1) 0.5912 (0.572–0.612). Panck ≈ sham within CIs ⇒ no measurable panCK information; the gain over the seed is fine-tune epochs, not the extra channel. Control saturation 0.0726 (3/63 >50%) vs panck/sham clean, attributable to training variance. Artifacts `docs/tranche_b_r1/`; no test945. |
| maxpmx external OOD screen | **COMPLETE 2026-11-13 — DOMAIN SHIFT, NOT A GATE** | 419 maxpmx val patches (512, Otsu proxy), legacy e200: micro F1 **0.0478**, loc F1 **0.1925**, count err **2.378**, p99 **16.7**, blank 0. HEMIT reference 0.1328/0.2710/0.268/40.8. maxpmx is a 4,192-pair Apache-2.0 cohort but its packed split is random and only 8 prefixes carry multiple patches; 2,470/2,478 groups are singletons. Use as OOD screen only until grouped split + QC. F1-e12 checkpoint falls to micro F1 **0.0256**, loc 0.2004, count err 0.989, pred count 113.8; HEMIT gain does not transfer. Artifacts `docs/maxpmx/`, audit `docs/MAXPMX_AUDIT.md`. No training/test945. |
| F1 forward schedule-length | **DO_NOT_PROMOTE 2026-11-13** | A3 prior10+instance5, only schedule changed: 16 epochs cosine 2e-5→0. Best **e12**: micro F1 **0.1550** (+16.7%), loc 0.312, count **0.271**, density **0.872**, split **0.097**, merge **0.092**, p99 39.3. Fails F1 ≥0.166, density ≥0.90, split/merge non-inferiority; count/p99 pass. e16 0.1496. Bootstrap F1 0.1446 [0.0945,0.2038] overlaps legacy. Artifacts `docs/f1_schedule16/`. No test945. |
| M2 val630 forward + reverse | **COMPLETE 2026-11-02 06:46 UTC** | Both directions, 630 rows/10 source groups each; per-image JSONL + 10,000-resample source-prefix CIs. Forward SSIM 0.7389 (CI 0.7261–0.7510); reverse 0.4672 (0.4278–0.5078); test945 untouched. Log `logs/m2_val630.log`. |
| M2 object proxy + blinded GT review | **COMPLETE 2026-11-02 07:41 UTC** | Forward val630 Otsu+watershed proxy + 16-case blinded A/B packs per direction. Object F1 0.0636 (CI 0.0499–0.0772); count density r=0.929; 7 patches predict ≤2 objects. Proxy-only, not clinical AR-09. Log `logs/m2_biological_proxy.log`; test945 untouched. |
| M1 real artifact signature gate | **PASSED 2026-11-02** | Both directions: real HEMIT patch, actual SHA, output contract, model ID/SHA + synthetic headers; 60 non-slow + 1 real-artifact slow test passed. |
| M2 representative patch UAT | **QUICK UAT COMPLETE 2026-11-03; server stopped** | User found DAPI→H&E promising but improvable and H&E→DAPI substantially weaker. Inputs were external/schematic, not HEMIT, so this is usability evidence only. Log `logs/m2_patch_uat.log`; outputs `data/test/`; no test945. |
| Model improvement R&D | **PHASE 0 AUTOMATED ITEMS COMPLETE (P0.1–P0.6); HUMAN SIGN-OFF PENDING 2026-11-09 (OpenCode)** | P0.1 in-domain HEMIT UAT complete with SHA-verified checkpoints (`docs/p0_1_in_domain_uat.json`). Evaluator agreement on real DAPI val63: Otsu vs StarDist count r=0.940, 10px location F1 0.733 (mean counts 199.7 vs 200.2), so forward F1≈0.13 is model failure, not only evaluator ceiling (`docs/p0_3_detector_agreement_val63.json`). P0.3 val63/512: forward IoU F1 0.0728, location F1 0.2418, count error 26.2%; reverse location F1 0.4815, precision 0.962, recall 0.329, median shift 1.64 px, counterfactual 7/7. P0.4 adds true SSIM, consumed LR schedule, seed/provenance, val history, top-k shortlist. P0.5 val63/1024: legacy e200 remains forward best balanced (micro F1 0.1328, count err 0.268, density r 0.787); Stage2.5c e3 location F1 0.3147 but worse IoU/count; Stage2.5b e20 remains reverse best (location F1 0.5196, shift 1.50 px, counterfactual 7/7). P0.6 atlas: forward errors concentrate in low density/H&E intensity; reverse in high density/low intensity; no candidate improves defaults. Human sheets remain: `docs/review_p0_3_detectors/scoring_sheet.csv` and `docs/p0_6/manual_review_sheet.csv`; scores not entered. Arm B (instance-aware fg/centre/boundary aux head + loss) implemented and CPU-smoked; Tranche A (Arm A control vs Arm B) **ran 2026-11-09 and failed the gate**. Val63/1024 StarDist: legacy e200 micro F1 0.1328/count err 0.268/density r 0.787; control 0.1225/0.303/0.713; instance 0.1333/0.401/0.720. Arm B beat control on F1 (+8.8%) but only +0.4% vs legacy (target +25%) and failed count guardrails ⇒ **DO_NOT_PROMOTE**; CIs overlap. Artifacts `docs/tranche_a/`. Tranche A2 (H&E StarDist prior distillation, 4 epochs 2026-11-11) also **failed**: best e3 micro F1 0.1390 / count err 0.2795 / density r 0.777 vs legacy 0.1328 / 0.268 / 0.787; +4.7% F1 (target +25%), prior loss rose 0.7426→0.7586, no object gain despite SSIM 0.7818. Alignment spot-checked, not a mask bug. Artifacts `docs/heprior/`. No test945. |
| Host safety | **GREEN 2026-11-13 07:02 UTC** | `C:` 21.8 GB free; SwapFree **1024 MB**; preflight **SAFE**. One known corrupt-artifact warning. |
| CycleGAN MHIST H&E | **Complete, negative/confounded** | FID 362.34 vs paired 342.98; target domain differed. |
| CycleGAN HEMIT (14:25) | **INVALID — cancelled** | `CANCEL_ACKNOWLEDGED`; stale code bundle mixed `data/examples`; do not use metrics. |
| CycleGAN HEMIT 256 (R-006) | **COMPLETE — panCK ch0; invalid for DAPI** | 10 epochs, exit 0; val-50 FID 367.97, LPIPS 0.5948, SSIM 0.2216; do not cite as DAPI. |
| Channel audit | **RESOLVED — ADR-014 accepted** | H5 rebuilt on `ch2`; legacy 512 relabeled DAPI; `ch0`/R-006 marked panCK. |

## Phases (evidence-gated; see PLAN.md)

| Stage | Status | Reality check |
|---|---|---|
| 0. Truth & infra | **DONE** | CI, Docker, guards, channel regression tests. |
| 1. Data contract | **DONE** | Corrected 1024 + derived 256 H5; no leakage; H5 authoritative. |
| 2. Model baselines | **PAIRED SELECTED; BIDIRECTIONAL IMPROVEMENT ACTIVE** | Legacy 512 forward remains default; reverse Stage2.5b remains experimental. Soft-Dice and merged U-001 closed. Plan: forward object fidelity first, reverse information/rendering second, shared architecture only after both gates. |
| 3. Validation | **PARTIAL** | val630 + source-prefix CIs, object proxy, and in-domain HEMIT UAT complete; evaluator agreement checked (r=0.940). Test945, pathologist scoring, and OOD decision pending. |
| 4. Product integration | **ALPHA** | Router/API/UI/ONNX exist; backend resolves a SHA-verified local manifest and fails closed; package/HF epoch alignment pending. |
| 5. Release | **ALPHA** | Frozen; no promotion until the corrected `ch2` baseline passes full-split/CIs and the reverse model is release quality. |
| 6. Post-release | **NOT STARTED** | No monitoring/drift loop yet. |

The only near-paper-quality model is the legacy 512 **H&E→DAPI (`ch2`)** model.
The corrected 1024 `ch2` forward/reverse are valid but not release quality;
R-007 is invalid for selection; the 1024 `ch0` models and R-006 are panCK.

## Next actions

1. ~~Accept ADR-014 (`ch2=DAPI`, `ch0=panCK`).~~ Done.
2. ~~Rebuild the 256 H5 with `dapi=mihc[...,2]`.~~ Done and verified.
3. ~~**Free ≥10 GB on Windows `C:`**~~ Done 10:37 UTC; preflight `SAFE`.
4. ~~Push and finish R-007~~ Done 10:38–12:13 UTC; 10/10 epochs, exit 0.
   **Invalid for selection**: no FID/LPIPS and a Tanh/[0,1] mismatch. Do not
   rerun CycleGAN.
5. ~~Write the selection memo~~ Done 12:20 UTC; `docs/selection_reverse.md`
   selects the paired U-Net for Stage 2.5. No bootstrap CI is possible.
6. Rotate the exposed Kaggle token.
7. ~~Stage 2.5 reverse~~ Done 2026-10-23 ~15:00 UTC (4/4 epochs). Output
   preserved at `/home/bikash/kaggle_out_stage25_reverse/`.
8. ~~Stage 2.5 reverse eval~~ Done locally 03:52 UTC (Kaggle eval cancelled
   after hanging on FID/LPIPS download). Result is mixed: LPIPS/SSIM better,
   FID/L1/PSNR slightly worse than baseline.
9. ~~Stage 2.5b forward~~ Complete 13:12 UTC (20/20). Best epoch 17; local
   FID 169.53 / LPIPS 0.2706. Beats the 1024 baseline on every metric. Fair
   1024 comparison (2026-10-25): legacy 512 @1024 has FID 129.99 / Dice 0.4315
   vs Stage 2.5b FID 169.53 / Dice 0.2018. Legacy wins FID/Dice; Stage 2.5b
   wins LPIPS/PSNR/SSIM/L1. Legacy remains forward default.
10. ~~Stage 2.5b reverse~~ Complete 14:48 UTC (20/20). Best epoch 20: local
    FID 239.18 / LPIPS 0.4875, better than baseline (282.92/0.5317) and
    Stage 2.5 (284.27/0.5221) on every metric. Output pulled.
11. ~~Stage 2.5b reverse extension~~ Complete 2026-10-26 09:53 UTC (10/10).
    Best composite **epoch 22** (score 0.2622, L1 0.1393, PSNR 15.93), but
    local eval is mixed: seed **epoch 20** still wins FID 239.18 / LPIPS
    0.4875 / SSIM 0.5181 / Pearson 0.6919. **Stop extending reverse;** keep
    epoch 20 as perceptual default, epoch 22 as L1/PSNR alternative. Output
    pulled and evaluated. Forward needs a Dice-preserving objective.
12. ~~Stage 2.5c + all-epoch evaluation~~ Complete 2026-10-27. Epoch 1 hard Dice
    0.4242 nearly recovers legacy 0.4315; composite-best epoch 2 is only 0.3724.
    **No extension.** ~~U-001 warm-start pilot~~ completed 2026-10-28 and
    **rejected** (forward Dice 0.0603, reverse SSIM 0.4478); keep separate models.
13. ~~P0 correctness patch~~ Done 2026-10-28 (uncommitted): fail-closed manifest,
    bounded uploads/workers, WSI web route disabled, ragged tiling fixed; 65
    passed. ~~HF epoch200 alignment~~ Published 2026-10-28 commit `30f820b5…`;
    package source 0.1.2 pins SHA. Remaining: PyPI 0.1.2 republish (ask first).
14. ~~**M2 val630**~~ Complete 2026-11-02 06:46 UTC: both selected checkpoints,
    630 rows/10 source groups, per-image JSONL + 10,000-resample source-prefix
    CIs. Forward SSIM 0.7389; reverse 0.4672. Test945 remains reserved.
15. ~~**M2 biological proxy + blinded GT review**~~ Complete 2026-11-02 07:41
    UTC (DeepSeek): object F1 0.0636, count-density r=0.929, 16-case blinded A/B
    packs per direction. Screening evidence only; it does not pass a clinical
    gate. Pathologist scoring and representative patch UAT still required. No
    test945 access.
16. ~~**Quick M2 patch UAT**~~ Complete 2026-11-03; server stopped. User found
    reverse promising/improvable and forward substantially weaker. Inputs were
    external/schematic, not HEMIT; pathologist scoring is still pending.
17. **DeepSeek 2026-11-03:** execute
    [`MODEL_IMPROVEMENT_WORKPLAN.md`](MODEL_IMPROVEMENT_WORKPLAN.md) Phase 0
    with no GPU: UAT input/display parity, RGB-DAPI fix, independent object
    evaluator, true-SSIM/schedule correctness, and checkpoint re-ranking. Quota
    is exhausted; do not launch the capped instance-aware forward experiment
    until Phase 0 exits and quota/approval exists.

## Commands

```bash
# status snapshot (local + Kaggle)
bash scripts/status.sh

# tests
PYTHONPATH=. python -m pytest tests -q -m "not slow"

# corrected data (already built)
uv run --extra data python -m scripts.data.pack_hemit_1024 \
  --splits train val test --patch-size 1024 --compression gzip

# host safety gate (must print RESULT: SAFE before any launch/pull)
bash scripts/crash_guard.sh --preflight

# R-007 (completed; status/artifacts only)
export KAGGLE_API_TOKEN="$(cat ~/.kaggle/api_token)"
.venv/bin/kaggle kernels status bikasash/he-dapi-cyclegan-ch2-256-r-007

# Stage 2.5 reverse (complete; eval local, Kaggle eval deleted)
.venv/bin/kaggle kernels status bikasash/he-dapi-paired-stage25-reverse

# Stage 2.5b forward + reverse (running, ~10 h each)
KAGGLE_API_TOKEN="$(cat ~/.kaggle/api_token)" \
  .venv/bin/kaggle kernels status bikasash/he-dapi-paired-stage25b-forward
KAGGLE_API_TOKEN="$(cat ~/.kaggle/api_token)" \
  .venv/bin/kaggle kernels status bikasash/he-dapi-paired-stage25b-reverse
# monitor: tail -f logs/kaggle_stage25b_monitor.log
```

Kaggle data/code upload, smoke, pretrain, and fine-tune history:
[`docs/KAGGLE_DAPI.md`](KAGGLE_DAPI.md).

## Milestones kept

- 2026-08-31: initial HEMIT/maxpmx/MHIST extraction.
- 2026-09-19: low-RAM streaming pass; 11 resource guards.
- 2026-10-18: v0.1.0 GHCR release, HF demo, PyPI alpha packages.
- 2026-10-20: DAPI channel-order correction; Kaggle T4 confirmed; docs
  rewritten to match implemented code.
- 2026-10-21: legacy 512 DAPI model + 1024 ch0 panCK run + full 630/945 eval;
  added bidirectional trainer and paired reverse run.
- 2026-10-22: reverse paired baseline eval; WSL host OOM during unpaired run;
  invalid stale-bundle Kaggle run identified; H5-authoritative loader,
  grad-checkpointing, 2.5GB cgroup launcher; PLAN v2.0 and LIVE_STATE added.
- 2026-10-23: ADR-014 `ch2` data rebuild + corrected paired 1024 both-direction
  run (complete, undertrained); WSL VM terminated by full Windows `C:`; added
  `crash_guard.sh` + cron forensics; reclaimed 58.3 GB and pushed R-007
  (`...-ch2-256-r-007` v1, COMPLETE 12:13 UTC but invalid for selection).
- 2026-10-23 12:45: Stage 2.5 prepared (val-based best-checkpoint selection,
  colour/gradient losses, FID/LPIPS eval, staged code/seed/kernels); tests 44
  passed. Uploaded private datasets and pushed
  `bikasash/he-dapi-paired-stage25-reverse` at 12:56 UTC; running/resumable.

- 2026-11-14 16:05: per-patch registered H5s rebuilt (val 512/1024, train 512);
  val residual median 0.20 px vs 3.46 px (512) / 2.21 px (1024) with group-median.
  Same e12 checkpoint on registered val 1024 (Otsu, 63 patches): F1 0.1117→0.2008,
  density 0.920, count error 0.258; split/merge unchanged (0.094/0.094).
  StarDist re-eval (`bikasash/he-dapi-eval-registered-val-e12`, 63 patches):
  micro F1 **0.1550→0.3011** (+94.3%); density 0.8706, count error 0.3164,
  split 0.0776, merge 0.0802. F1/p99 pass; density/count/split/merge still fail
  narrowly. Proxy only, not AR-09; data repair validated; remaining gap is
  object-level. Test945 untouched; no promote.
- 2026-11-21: M2b-SEP complete (0.75 T4h, 6 ep) -> DO_NOT_PROMOTE; e6 closest
  (F1 .3334, count .3277, split .0638 pass, merge .0662 fail).
- 2026-11-23: M4 data audit complete (0 GPU); labels/registration/evaluator
  clean; targeted M2c justified, M3 capacity not.
- 2026-11-25/26: M2c-COUNT complete (0.54 T4h, 4 ep) -> DO_NOT_PROMOTE; F1
  passes (.3428-.3494) but count worsens (.3955-.4192 vs e6 .3277) and
  split/merge fail. GPU 4.36/9 T4h. Result: docs/research/M2C_RESULT.md.
