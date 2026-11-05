# Progress tracker — 2026-11-03

> **Canonical plan: [`docs/PLAN.md`](PLAN.md) v2.0.** Live run and recovery:
> [`docs/LIVE_STATE.md`](LIVE_STATE.md). This file is the short status only.
> Machine-readable counterpart: `docs/progress.json`.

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
| M2 val630 forward + reverse | **COMPLETE 2026-11-02 06:46 UTC** | Both directions, 630 rows/10 source groups each; per-image JSONL + 10,000-resample source-prefix CIs. Forward SSIM 0.7389 (CI 0.7261–0.7510); reverse 0.4672 (0.4278–0.5078); test945 untouched. Log `logs/m2_val630.log`. |
| M2 object proxy + blinded GT review | **COMPLETE 2026-11-02 07:41 UTC** | Forward val630 Otsu+watershed proxy + 16-case blinded A/B packs per direction. Object F1 0.0636 (CI 0.0499–0.0772); count density r=0.929; 7 patches predict ≤2 objects. Proxy-only, not clinical AR-09. Log `logs/m2_biological_proxy.log`; test945 untouched. |
| M1 real artifact signature gate | **PASSED 2026-11-02** | Both directions: real HEMIT patch, actual SHA, output contract, model ID/SHA + synthetic headers; 60 non-slow + 1 real-artifact slow test passed. |
| M2 representative patch UAT | **QUICK UAT COMPLETE 2026-11-03; server stopped** | User found DAPI→H&E promising but improvable and H&E→DAPI substantially weaker. Inputs were external/schematic, not HEMIT, so this is usability evidence only. Log `logs/m2_patch_uat.log`; outputs `data/test/`; no test945. |
| Model improvement R&D | **PHASE 0 P0.3–P0.6 COMPLETE; MANUAL DETECTOR/ATLAS REVIEW PENDING 2026-11-04 (DeepSeek)** | P0.3 val63/512: forward IoU F1 0.0728, location F1 0.2418, count error 26.2%; reverse location F1 0.4815, precision 0.962, recall 0.329, median shift 1.64 px, counterfactual 7/7. P0.4 adds true SSIM, consumed LR schedule, seed/provenance, val history, top-k shortlist. P0.5 val63/1024: legacy e200 remains forward best balanced (micro F1 0.1328, count err 0.268, density r 0.787); Stage2.5c e3 location F1 0.3147 but worse IoU/count; Stage2.5b e20 remains reverse best (location F1 0.5196, shift 1.50 px, counterfactual 7/7). P0.6 atlas: forward errors concentrate in low density/H&E intensity; reverse in high density/low intensity; no candidate improves defaults. Human scoring sheets ready: `docs/review_p0_3_detectors/scoring_sheet.csv` and `docs/p0_6/manual_review_sheet.csv`; scores not yet entered. 87 tests passed. No training/test945. |
| Host safety | **GREEN** | `C:` 27.7 GB free; SwapFree 1022 MB; preflight `SAFE` (1 corrupt-artifact warning) at 2026-11-04 05:49 UTC. |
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
| 3. Validation | **PARTIAL** | val630 + source-prefix CIs and object proxy complete; quick patch UAT complete but OOD. Test945, pathologist scoring, and controlled in-domain UAT pending. |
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
