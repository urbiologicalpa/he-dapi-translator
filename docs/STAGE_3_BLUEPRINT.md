# Stage 3 blueprint — object-level model strengthening + multi-agent human review

Date: 2026-11-17
Status: **PROPOSED** (needs user approval before GPU spend, protocol approval,
reader recruitment, or any public claim)

> **Update 2026-11-18:** M0 complete; M1 soft-prior completed 2.08 T4h and
> **failed gate v2**. Corrected full-field val1024 e1: F1 0.3587 / density
> 0.9161 pass, but count 0.3695, split 0.0714 and merge 0.0665 fail. (The old
> first-63 0.3480/0.4830/0.0789 values were invalid.) **DO_NOT_PROMOTE**; see
> `docs/research/M1_SOFTPRIOR_RESULT.md`.
>
> **Update 2026-11-19:** the user granted full approval to launch the next stage.
> M2 is re-scoped to **M2-CAL**: one new variable, a differentiable
> foreground-mass/count calibration loss, warm-started from M1 e1. The prior
> input, instance head, data, augmentation, gate v2 thresholds, and 8-epoch
> cap are pre-registered in `docs/M2_LAUNCH.md`.
Supersedes: execution/timeline sections of `docs/NEXT_PLAN_V0_3.md` (its M1–M4
and P0–P4 content is retained there; this file is the launch document)
Canonical state: `docs/LIVE_STATE.md`, `docs/TRACKER.md`, `docs/progress.json`

---

## 0. Verified state snapshot (2026-11-17 12:35 UTC)

| Check | Result |
|---|---|
| Training jobs | **none** (`pgrep train_` empty); no Kaggle kernel active |
| Host preflight | **SAFE** — C: 25.7 GB, SwapFree 1024 MB, MemAvailable 2.57 GB, `/tmp` 1.9 GB |
| Preflight warning | one corrupt legacy artifact `kaggle_ch2_output/.../dapi_pretrain/checkpoint_epoch14.pt` (unrelated, do not load) |
| Boot | new WSL boot `c6b68db6` at 12:26 UTC after ~3 days down; no project crash evidence in the previous boot tail |
| Tests | `112 passed, 4 deselected` (fast suite, 9.6 s) |
| Working tree | 14 modified + 6 untracked files (registration audit, review harness, new configs) — **not committed** |
| Data | registered H5s built: val 512/1024, train 512 (3717→3591; 2 corrupt groups dropped) |
| Review harness | implemented, dry-run PASS, protocol **DRAFT** (no readers, no sign-offs) |

### Where the science actually stands

- **Forward (H&E→DAPI), registered val 1024, StarDist, 63 patches:** legacy
  e200 micro F1 **0.2605**, F1 e12 **0.3011**, Stage 2.5b e17 **0.1863**
  (`docs/research/CONTROL_MATRIX.md`). The e12 gain over legacy on the matched
  protocol is **+15.6%**, not +94.3%; the old +94.3% compared e12-on-registered
  with e12-on-misregistered.
- **Gate status (gate v2, target 0.3256 = 1.25x legacy):** both experimental
  models **FAIL** F1, density (≥0.90), count (≤0.30), split, and merge. p99 and
  blank pass. Proxy read only, **not** AR-09. M0 is complete; e12 and 2.5b are
  **DO_NOT_PROMOTE**, legacy remains the control.
- **Reverse (DAPI→H&E-like), Stage 2.5b e20:** SSIM 0.5181, PSNR 15.84,
  FID 239.18, LPIPS 0.4875. Far from the paper target (SSIM 0.785, PSNR 28.3);
  remains experimental visualization, not recovered H&E.
- **maxpmx:** OOD only. F1 0.0478 legacy / 0.0256 F1-e12; HEMIT gain does not
  transfer. No training use.
- **R&D docs:** data audit, research log, artifacts, harness are in place but
  the run registry (`docs/PLAN.md` §5) stopped at R-007 before this stage (R-008
  and R-009 are now prepared entries) and the claim wording was scattered across
  four docs. That is the documentation gap this stage closes; see
  `docs/CLAIMS.md` (C0–C6) and `docs/program/`.

---

## 1. Track M — model strengthening, revised for quality

### 1.1 M0 (NEW, Week 0, 0 T4h): restore a matched control matrix

The +94% story is currently single-arm. Before any new training:

1. Re-evaluate **legacy e200** and **Stage 2.5b e17** on the **same registered
   val 1024 + StarDist + 63 patches** as F1-e12. They have only been scored on
   the old val or with Otsu.
2. Re-freeze the gate as **gate v2** relative to the new legacy control, not the
   old 0.1328: `F1 ≥ 1.25 × legacy_registered`, density ≥0.90, count ≤0.30,
   split/merge not worse than legacy_registered, p99 ≤80. Record the hash of
   this rule before training. This prevents silent goalpost movement.
3. Report per-source-group F1 and grouped bootstrap CIs (not just pooled).
4. Keep `test945` sealed.

**Pass condition for M0:** a committed `docs/research/CONTROL_MATRIX.md` with
three models × one protocol + gate v2 hash. No GPU required (Kaggle CPU/StarDist).
**Status: COMPLETE 2026-11-17.** Artifacts committed to the working tree; verdict
in `docs/research/CONTROL_MATRIX.md`.

### 1.2 M1 pre-launch defect found today (must fix before launch)

`data/processed/hemit_train_he_nuclei_512.h5` was built from the
**unregistered** `hemit_train_1024.h5` (attr `source`). The registered train H5
has **3591** rows (2 groups dropped, 12 corrected) vs 3717, so row indices no
longer align. Training M1 on the existing prior file would silently pair H&E
patches with the wrong prior and, worse, with the wrong DAPI targets.

Required Week-0 artifact:
`data/processed/hemit_train_registered_he_nuclei_512.h5` built from
`hemit_train_registered_512.h5` H&E (`mihc[...,0:3]`) with the frozen StarDist
`2D_versatile_he` @ `prob_thresh=0.05`; record model/version, threshold, H5
SHA-256, non-empty rate, and a 1:1 row-count assertion (3591).

### 1.3 Experiment sequence (one paid run at a time)

| ID | Hypothesis | Minimal change | Budget | Kill / promote |
|---|---|---|---:|---|
| **M1 / SP1** | A soft H&E-nuclei prior as an **input channel** improves instance fidelity more than loss-only distillation (A2 failed) | H&E RGB + 1 StarDist prior channel; keep A3 prior10+instance5, 16 ep cosine 2e-5→0, 512 px, seed legacy e200; add bounded local mean/variance regularizer | 2–3 T4h | Promote if gate v2 passes; partial → M2 |
| **M2 / CAL** | M1's residual errors are count calibration and split, not prior coverage; a bounded foreground-mass loss fixes the count bias without a new backbone | Foreground-mass (count) loss on generated DAPI (`count_aux_weight 2.0`); 4ch prior input + instance aux unchanged; seed M1 e1; 8 ep cosine 1e-5 | ≤2 T4h | Only because M1 partial (full prior F1/density pass); promote only on gate v2 with count ≤0.30, split ≤0.0640 |
| **M2b / SEP** | Merge is under-supervised because the existing boundary target is the outer contour, not the interface between touching nuclei | Add a fourth train-only auxiliary channel supervised by internal watershed interfaces between adjacent DAPI instances; seed M2 e1; keep count loss; 6 ep at 5e-6 | **≤1.5 T4h** | Gate v2 unchanged; primary merge ≤0.0627; promote only if all thresholds pass; no extension |
| **M3 / CAP** | Capacity/schedule is the limiter | 32 epochs or ngf 96 + early stopping | ≤3 T4h | Only with monotone object-progress evidence |
| **M4 / DATA** | Labels/registration still dominate | label-noise + source-stratified error audit; external paired cohort plan | 0 GPU | If both M1/M2 fail |

Rules: no CycleGAN/diffusion/Swin/shared-trunk retry; no test945; no concurrent
Kaggle runs; every arm keeps per-epoch checkpoints and a pre-written
pre-registration block (config SHA, code-bundle SHA, gate hash, stop rules).

### 1.4 Architecture position — what we can and cannot claim

**Cannot claim:** algorithm novelty for H&E→DAPI. HEMIT (2024), DGR (2026),
mSIGHT (2025) already cover supervised and misalignment-resistant translation.
Do not use "first", "SOTA", or clinical/diagnostic language.

**Defensible, evidence-linked contributions** (claim register):

| ID | Claim | Evidence today | Needed to publish |
|---|---|---|---|
| C1 | A single **bidirectional** H&E↔DAPI workflow with **independent direction gates** and explicit failure labeling | product + gate implementation exists; forward partial, reverse early | both directions gated, release memo |
| C2 | **Registration-aware evaluation and repair** for paired virtual staining materially changes conclusions | matched control matrix + grouped CIs; e12 +15.6% vs legacy; old relative story corrected | methods write-up; patient-level groups |
| C3 | **Segmentation-before-staining** input conditioning + instance-aware decoupling beats a matched control at object level | hypothesis, prior data being rebuilt | M1/M2 gate v2 pass |
| C4 | A **fail-closed, multi-agent-assisted MRMC review harness** with false-consensus controls | harness + 16 tests + dry-run | approved protocol + pilot + agent calibration |
| C5 | **CPU-first, abstention-capable** deployment for research-use virtual nuclear staining | backend guards/shape/limits exist | latency/abstention benchmark + model card |

**Claim ladder:** L0 research tool (now) → L1 internal technical report/arXiv
tool+benchmark after M0–M2 gate v2 → L2 workshop/journal after human pilot →
L3 clinical-style claim only after full MRMC. No claim jumps a rung.

**Publication targets, in order:** (a) JOSS/napari tool paper after C4 harness
+ C1 wording (low risk, can be prepared without new science); (b)
MICCAI/arXiv tool+benchmark paper built on C2+C3+C4; (c) full validation paper
only after MRMC. The **USP is the gated bidirectional workflow**, not a novel
generator.

---

## 2. Track P — multi-agent review launch blueprint

### 2.1 What already exists (do not rebuild)

- `src/review/protocol.py` — fail-closed protocol, `DRAFT|APPROVED|RETIRED`,
  sign-off validation; non-dry runs refuse unless `APPROVED`.
- `src/review/pack.py` — blinded A/B pack builder, randomization, sealed key,
  blinding verification.
- `src/review/orchestrator.py` — roles, abstention, audit log, agent trace.
- `src/review/stats.py` — Fleiss/Cohen kappa, ICC(2,1), paired reader bootstrap,
  Delphi summary.
- `scripts/review/run_multiagent_review.py` — `init|pack|dry-run|analyze`.
- `docs/review_protocol/protocol.json` — **DRAFT**, unsigned.
- `tests/test_review_harness.py` — 16 tests.

**Non-negotiable:** LLM agents are logistics/assistive only; human pathologists
are the reference standard; agents cannot sign off, unblind, or force consensus.

### 2.2 Launch stages and gates

| Stage | Work | Gate to proceed | Owner |
|---|---|---|---|
| P0 (Week 0) | Freeze protocol v1, endpoints, rubric, stopping rules; record ethics/DUA determination; pre-register on OSF; obtain two human sign-offs | protocol `APPROVED` + SHA; harness dry-run reproducible | user + pathologist lead |
| P1 (Weeks 1–3) | Build 24 cases/direction stratified pack (source, density, intensity + negative/OOD controls); 2–3 reader pilot; LLM pre-read calibration on human-graded subset | pilot ICC/kappa usable; rubric ambiguities resolved; agent kappa reported | coordinator + 2–3 pathologists |
| P2 (Weeks 4–6) | Full MRMC 80–120 cases/direction, ≥3 (target 5) readers, 2 sessions, ≥21-day washout, Latin-square order | ≥3 readers complete both sessions; blinding audit PASS | coordinator |
| P3 (Week 7) | Delphi only where no objective truth; hierarchical cluster consensus; dissent report | consensus report + unresolved-disagreement log | statistics role |
| P4 (Week 8) | CLAIM 2024 / TRIPOD+AI / STARD-AI mapping; model-card addendum; release memo | human-signed memo + claim register updated | user |

Pilot is **not** release evidence. If readers slip, the model track continues;
the release decision waits. No synthetic-only shortcut.

### 2.3 Harness deliverables (already scripted, add during P0–P1)

- `protocol.json` + SHA, sign-off block, OSF ID.
- `cases.csv` (coordinator), `schedule.csv`, `scoring_sheet.csv`, sealed
  `key.json`.
- `audit_log.jsonl`, `agent_trace.jsonl`, `review_summary.json`.
- `stats.json` (kappa/ICC/bootstrap/subgroups) and consensus/disagreement memo.

---

## 3. R&D documentation system (make it durable)

1. **Run registry** — extend `docs/PLAN.md` §5 continuously: R-008 (M0 control
   matrix), R-009 (M1), R-010 (M2), etc. Each row: config SHA, code-bundle SHA,
   data SHA, kernel ref, checkpoint SHA, verdict.
2. **Claim register** — `docs/CLAIMS.md` (C1–C5 above) with status
   `UNSUPPORTED|PARTIAL|SUPPORTED` and the exact artifact that supports it.
3. **Experiment pre-registration block** — required header in every new
   `docs/*_LAUNCH.md`: hypothesis, one changed variable, gate + hash, stop
   rules, budget, sealed-test policy.
4. **Result immutability** — never edit a result JSON; add a new dated file.
5. **Docs map** — one paragraph at the top of `docs/TRACKER.md` pointing to
   canonical plan / live state / blueprint / claims / registry.
6. **Reproducibility** — `bash scripts/status.sh` + preflight snapshot pasted
   into every launch entry; artifact SHA-256 on every metric file.

---

## 4. Timeline (quality-first, 8 weeks, holidays buffered)

| Week | Dates | Track M (GPU) | Track P (no GPU) | Exit criterion |
|---|---|---|---|---|
| 0 | Nov 17–23 | M0 control matrix; rebuild registered prior H5; write M1 config/runner/kernel; local CPU smoke | Protocol v1 approved + OSF; recruit readers; pilot pack skeleton | gate v2 hash + M1 bundle ready; protocol APPROVED |
| 1 | Nov 24–30 | **M1 launch (2–3 T4h)** + eval | Reader training; pilot pack finalized; dry-run | M1 verdict vs gate v2 |
| 2 | Dec 1–7 | M2 only if M1 partial; else release-candidate package | Pilot reads (2–3 readers) | M2 launched or forward candidate frozen |
| 3 | Dec 8–14 | M2 eval; M3 only with monotone evidence | Pilot analysis; rubric calibration | Object decision recorded |
| 4–6 | Dec 15–Jan 4 | No new GPU unless M3 justified; freeze candidate | Full MRMC (scheduling-bound) | Reader sessions complete |
| 7 | Jan 5–11 | Docs/claim register/candidate eval on sealed test once gates pass | Consensus + adjudication | Test945 read authorized only if gate v2 + human pilot pass |
| 8 | Jan 12–18 | Release memo / model card | Final stats + CLAIM/TRIPOD mapping | Release/no-release decision |

**GPU budget:** M0 0, M1 ≤3, M2 ≤3, M2b ≤1.5, D1 micro-sam diagnostic ≤0.25, M3 ≤3 → **≤9 T4h** for the stage.
One run at a time. Any week slip moves later rows, not the gates.

**Non-negotiables:** no quality shortcut by lowering gate v2 after seeing
results; no test945 peek; no claim before its evidence row is SUPPORTED.

---

## 5. Risks and controls

| Risk | Control |
|---|---|
| Training on misaligned prior/targets | rebuild prior on registered H5 + 1:1 row assertion |
| Moving the gate after seeing results | gate v2 hashed in pre-registration; M0 committed first |
| Single-arm "improvement" | matched control matrix on identical protocol |
| Overfitting to HEMIT | grouped/source-stratified CIs; maxpmx stays diagnostic |
| Review harness gives false legitimacy | fail-closed protocol; agents assist only; human sign-off |
| Reader recruitment slips | model track independent; release waits; pilot not release evidence |
| Host OOM/disk | preflight before every launch/pull; Kaggle for GPU; no local 4-net runs |
| Doc drift | run registry + claim register + dated immutable artifacts |
| Public claim inflation | claim ladder L0–L3 with artifact requirements |

---

## 6. Immediate actions this week (in order)

1. **Approve this blueprint** and choose the publication target order.
2. Commit the pending registration + review-harness work (after review) as one
   stage commit; no secrets/data.
3. Run M0: legacy e200 + Stage 2.5b e17 on registered val 1024 StarDist; write
   `docs/research/CONTROL_MATRIX.md`; hash gate v2.
4. Rebuild `hemit_train_registered_he_nuclei_512.h5`; assert 3591 rows.
5. Produce `configs/hemit_dapi_softprior_512.yaml`,
   `scripts/kaggle/train_softprior_512.py`, kernel metadata, code bundle; local
   CPU smoke; record all SHAs in `docs/SP1_LAUNCH.md`.
6. Approve protocol v1 with a human pathologist lead; register readers; start
   the pilot pack.
7. Create `docs/CLAIMS.md` and add R-008 to `docs/PLAN.md` §5.

**Explicitly NOT in this step:** no GPU launch, no reader enrollment, no test945,
no public claim, no model release until the gates above pass.

---

## 7. User decisions required

| # | Decision | Default |
|---|---|---|
| D1 | Approve blueprint + gate v2 control-first sequence | yes |
| D2 | Approve M1 budget ≤3 T4h after M0 passes | yes |
| D3 | Publication order: tool paper first, then benchmark | yes |
| D4 | Pathologist recruitment route + compensation + ethics determination | user-owned |
| D5 | Timeline: 8 weeks with holidays buffered | yes |
