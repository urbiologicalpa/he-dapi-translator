# LIVE STATE — 2026-10-23 12:45 UTC

> **Canonical strategy/decisions: [`docs/PLAN.md`](PLAN.md) v2.0.**
> **Read this file first after any WSL crash, reboot, or "what is running?" question.**
> It is the source of truth for the active run. Update it **before** launching and
> **after** every exit/crash. Do not rely on memory or assumptions.
>
> Machine: WSL2, 3.7GB RAM, 1GB swap, no GPU, 4c/8t i5-10210U.
> Repo: `/home/bikash/he-dapi-translator`.

---

## 0. RESOLVED — HEMIT channel audit (2026-10-23)

**ADR-014 is accepted and the corrected run is complete.** The raw HEMIT RGB
TIFF has **`ch2=DAPI` (blue), `ch0=panCK` (red), `ch1=CD3` (green)**. The legacy
512 model is the real DAPI model; the 1024 `ch0` forward/reverse models and
R-006 are panCK. See [`CHANNEL_AUDIT.md`](CHANNEL_AUDIT.md). The ch2 H5 rebuild
is verified; **do not launch any DAPI run from a `ch0` cache.** Corrected ch2
results are in §0.3 and [`RESULTS.md`](RESULTS.md).

### 0.1 Data correction (completed 2026-10-23 04:35 UTC)

- **Job:** rebuild 256px H5 with `dapi = mihc[...,2]` (DAPI blue), sequential
  val → test → train. Old wrong files renamed `*_256_ch0_invalid.h5`.
- **Command:**
  ```bash
  for s in val test train; do
    PYTHONPATH=. .venv/bin/python -m scripts.data.crop_hemit_h5 \
      --src data/processed/hemit_${s}_1024.h5 \
      --out data/processed/hemit_${s}_256.h5 \
      --size 256 --compression lzf
  done
  ```
- **PID:** `13311`; **log:** `logs/rebuild_256_ch2.log`.
- **Expected:** `hemit_{val,test,train}_256.h5` with attrs
  `dapi_channel=2`, `channel_order=panCK,CD3,DAPI`; sizes ~104MB / 148MB /
  596MB. Streaming, <2GB RAM.
- **Result:** DONE 04:35:46 UTC, exit 0. Verified val/test/train `dapi` is
  byte-identical to the center crop of `mihc[...,2]` (indices 0/17/629 on val),
  attrs `dapi_channel=2`; sizes 102MB/152MB/596MB. Old ch0 derivatives are
  preserved as `*_256_ch0_invalid.h5`.
- **Loader:** `PairedHEMITDataset` and `UnpairedDataset` now prefer
  `mihc[...,2]`, so the wrong 1024 `dapi` cache is ignored. Full suite:
  51 passed, 1 skipped.
- **Legacy re-verification:** 50-crop val on the legacy 512 checkpoint
  (SHA-256 `6789d7d2…4042aa`) gives FID 146.27, LPIPS 0.2468, PSNR 29.52,
  SSIM 0.7662, Pearson 0.5323, L1 0.0221; saved to
  `docs/metrics_dapi_512_legacy_val50.json`. This confirms it predicts DAPI.
- **Artifact proof (2026-10-23 10:53 UTC):** `hemit_{train,val}_512.h5["dapi"]`
  is array-equal to `mihc[...,2]`; public HF `he2dapi_unet_epoch169.pt`
  (SHA-256 `c87751…e2afdc`) has 46/46 generator tensors exactly equal to local
  `checkpoint_epoch169.pt["G"]`.
- **Next:** R-007 completed but is invalid for selection; paired U-Net remains
  default. Stage 2.5 (forward/reverse quality) is next after the quota reset.

---

## 0.2 COMPLETED corrected run — paired ch2 1024, both directions (2026-10-23 04:54–08:55 UTC)

- **Kernel:** `bikasash/he-dapi-paired-ch2-1024-both` v1
  (`/tmp/kaggle_kernel_paired_ch2_1024/`), GPU T4, private.
- **Push command:**
  ```bash
  KAGGLE_API_TOKEN="$(cat ~/.kaggle/api_token)" \
    .venv/bin/kaggle kernels push -p /tmp/kaggle_kernel_paired_ch2_1024
  ```
- **Data:** `bikasash/hemit-dapi-1024-ch0-macenko` (historical name; `mihc`
  intact, loader reads `mihc[...,2]`) + `bikasash/he-dapi-code-dapi-1024`
  v2026-10-23 04:53 (ADR-014 loader/both runner).
- **Plan:** `DAPI_DIRECTION=both`, `DAPI_STAGE=all`,
  `DAPI_PRETRAIN_EPOCHS=14`, `DAPI_FINETUNE_EPOCHS=2`,
  `DAPI_FINETUNE_STEPS=500`. Forward then reverse.
- **Outputs (kernel):** `/kaggle/working/checkpoints/dapi_{pretrain,finetune}/`,
  `/kaggle/working/checkpoints/dapi2he_{pretrain,finetune}/`.
- **Expected:** ~4–5 h; quota was **6.18 h remaining** at 04:45 UTC.
- **Stop rule:** if either direction exceeds ~2.4 h before fine-tune, cancel and
  keep the partial checkpoint; do not exhaust quota without a result.
- **Resume:** re-push the same kernel; `--resume auto` continues from the
  highest checkpoint if the output is reattached.
- **Local monitor:** PID `15902`, log `logs/kaggle_ch2_monitor.log`. The first
  output pull filled the 1.9GB `/tmp` tmpfs; checkpoints were re-pulled to
  `/home/bikash/kaggle_ch2_output`, log included.
- **Status:** `KernelWorkerStatus.COMPLETE` at 08:55 UTC; quota used ~27.3h,
  2.67h left. Both directions exit 0.
- **Verified from log:** CUDA T4, H5-only (`hemit_train_1024.h5` 11.52GB),
  `[DIRECTION] he2dapi` / `dapi2he`, `device cuda`; loader target confirmed
  against `mihc[...,2]` (MAE 0.0 vs ch2, corr 1.0 on val crop).
- **Caveats:** pretrain used 512 crops from the 1024 H5 (`patch 512 != file 1024`
  warning); DISTS was disabled (`use_dists` requires `dists_on_cpu: true`, a
  code/logic bug); no val-based checkpoint selection; only 500 fine-tune steps.
- **Canonical checkpoints** (copied into repo, gitignored):
  - `resources/models/checkpoints/he2dapi_ch2_1024/checkpoint_last.pt`
    SHA-256 `78b15ef57ef62555bcb645acca501340d6dd56348f4b17681a3b2e273952ebd5`
  - `resources/models/checkpoints/dapi2he_ch2_1024/checkpoint_last.pt`
    SHA-256 `5f930960c6fd5a0adb3beb40e1a4d1d1d239e24908b7d38c2012af8cba870f98`
- **Status docs:** `docs/metrics_ch2_1024_forward_val50.json`,
  `docs/metrics_ch2_1024_reverse_val50.json`,
  `docs/metrics_ch2_1024_{forward,reverse}_pretrain512_val50.json`.

---

## 0.3 Corrected ch2 1024 results (50 val crops, no full-split claim)

| Run | px | FID ↓ | LPIPS ↓ | PSNR | SSIM | Pearson | L1 ↓ | Dice |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Legacy 512 DAPI (200 ep) | 512 | **146.27** | **0.2468** | **29.52** | 0.7662 | 0.5323 | **0.0221** | — |
| ch2 forward pretrain | 512 | 184.73 | 0.4044 | 27.54 | 0.7431 | 0.2877 | 0.0296 | 0.0381 |
| ch2 forward fine-tune | 1024 | 215.38 | 0.3899 | 27.91 | **0.7733** | **0.5515** | 0.0250 | 0.0828 |
| ch2 reverse pretrain | 512 | 372.22 | 0.5908 | 15.13 | 0.4619 | 0.6448 | 0.1613 | — |
| ch2 reverse fine-tune | 1024 | **282.92** | **0.5317** | **15.42** | **0.4891** | **0.6644** | **0.1505** | — |
| panCK reverse (invalid DAPI) | 512 | 313.18 | 0.6051 | 13.25 | 0.4960 | 0.4634 | 0.2009 | — |

Both corrected directions are **valid but not release quality**. Forward does
not beat the 200-epoch legacy 512 model on FID/LPIPS/PSNR/L1; reverse improves on
the invalid panCK baseline but remains blurry/low-contrast (SSIM 0.489, PSNR
15.42). More 1024 fine-tuning is the next cheap test; do not promote or publish
these checkpoints.

---

## 0.4 INCIDENT — WSL VM termination, 2026-10-23 09:30 UTC

**Verdict: host disk ceiling, not a Python/OOM crash.**

- Boot `-1` (`e4c11b9f…`) ran 2026-10-22 15:17:19 → 2026-10-23 09:30:01 UTC and
  ended abruptly: the last journal line is the 09:30:01 cron entry, there is no
  shutdown target, and the next boot (`d4a60901…`, 09:37:20 UTC) logged
  `system.journal … corrupted or uncleanly shut down`.
- No Linux OOM line in boot `-1`; no Windows Kernel-Power 41 for this event.
  The WSL VM was terminated host-side.
- **Cause: Windows `C:` is full — 256 MB free at 09:52 UTC (475.5 GB volume).**
  The WSL `ext4.vhdx` is **166.9 GB (155.4 GiB)** and cannot grow. Writes that
  need new blocks fail with ENOSPC even though `df` inside WSL shows 821 GB
  free: that is the sparse vhdx's virtual maximum, not real disk.
- **Evidence chain:**
  - `logs/kaggle_ch2_monitor.log` ends at 08:55 with
    `[Errno 28] No space left on device`.
  - The first pull filled the 1.9 GB `/tmp` tmpfs; the re-pull to `/home` left
    `kaggle_ch2_output/checkpoints/dapi_pretrain/checkpoint_epoch14.pt` at
    **0 bytes** (09:08 UTC).
  - `crash_guard --preflight` at 09:52: `C: free 256 MB < 8192 MB` → BLOCKED.
- **Resolved 2026-10-23 10:37 UTC.** Removed only verified duplicates/caches:
  inside WSL 53.1 GB (`kaggle_dapi_1024` 16G; HEMIT/BCI/transplant/maxpmx/
  MHIST archives ~33G; invalid `*_256_ch0_invalid.h5` 0.85G; `~/.cache/uv`
  2.5G) and Windows safe caches 5.2 GB (pip 2.4G, Ollama updates 1.6G, Temp,
  SoftwareDistribution, browser caches, Downloaded Installations). **No
  checkpoint or extracted dataset was touched.** `C:` free rose **0.25 → 12.07
  GB** (9.7–12 GB while the Windows pagefile resizes). The `ext4.vhdx` still
  reports ~156 GB and was **not compacted**; the gain is from deleted
  files/caches and pagefile movement, so do not assume the vhdx shrank.
  `--preflight` now returns `RESULT: SAFE`.

**Loss audit — nothing scientifically important lost.**

| Artifact | State |
|---|---|
| Kaggle `bikasash/he-dapi-paired-ch2-1024-both` | **COMPLETE, exit 0, 08:55 UTC**; nothing to resume |
| Full Kaggle output | `/home/bikash/kaggle_ch2_output`, 2.2 GB, 33 files |
| Forward `he2dapi_ch2_1024/checkpoint_last.pt` | intact, SHA-256 `78b15ef5…52ebd5` (matches §0.2) |
| Reverse `dapi2he_ch2_1024/checkpoint_last.pt` | intact, SHA-256 `5f930960…ba870f98` (matches §0.2) |
| `dapi_pretrain/checkpoint_epoch14.pt` | **0 bytes / truncated** (optional epoch snapshot; `epoch13`, `checkpoint_last`, `generator_last` intact → no resume impact) |
| Local monitor PID 15902 | died with the VM (expected) |
| Code/docs | intact; working tree still uncommitted |

**Guard installed 2026-10-23 09:57 UTC** — `scripts/crash_guard.sh`:

- `--preflight`: hard gates (C: ≥ 8 GB, WSL root ≥ 4 GB, SwapFree ≥ 300 MB,
  MemAvailable ≥ 800 MB, no 0-byte checkpoints). Exit `2` = do not launch.
- `--sample`: 5-minute heartbeat (`logs/crash_reports/heartbeat.log`).
- `--boot-check`: writes a forensic report after any boot-id change.
- `--report`, `--watch PID`, `--install-cron`.
- `logs/boot_launch.sh`, `logs/keepalive_week.sh`, and
  `scripts/train_unpaired_safe.sh` now call `--preflight` and refuse to launch
  when it is red. Cron records heartbeats every 5 min and a boot report at
  reboot.
- **Hard rule: no training launch and no Kaggle output pull until
  `bash scripts/crash_guard.sh --preflight` exits 0.**

---

## 0.5 R-007 (Stage 2.3) — COMPLETE, INVALID FOR SELECTION

**Status: COMPLETE 2026-10-23 12:13 UTC, exit 0.** Kernel
`bikasash/he-dapi-cyclegan-ch2-256-r-007`, version 1. Training finished all 10
epochs (416–430 s/epoch; epoch 10 G 1.1104, D 0.4318). The result **cannot be
used for the Stage 2.4 decision**:

- The kernel eval command omitted `--metrics fid,lpips`, so
  `eval_cyclegan.json` has `val_FID: null` and `val_LPIPS: null`. The primary
  comparison metrics do not exist.
- The raw eval (`L1 0.3449`, `PSNR 8.45`, `SSIM 0.2215`, `Pearson -0.2984`)
  is also invalid: R-007's generator used `Tanh` output (`[-1,1]`) while
  `eval_offline` compared it directly with `[0,1]` targets. A 5-crop spot check
  with the correct denormalization gives PSNR 12.25 / SSIM 0.3698 / Pearson
  -0.2975, still far below the paired reference (15.45 / 0.4772). Even a valid
  re-eval would not be competitive.
- The run is only 10 epochs on 3,717 crops, so it is also undertrained relative
  to the paired baseline. It is a failed smoke run, not a fair architecture
  verdict.

**Artifacts:** archived invalid JSON `docs/metrics_cyclegan_ch2_256_r007_invalid.json`;
`cyclegan_G_last.pt` (SHA-256 `815023a0…9e4857`) and `generator_last.pt`
(SHA-256 `d5ef563e…39956f`) in
`/home/bikash/kaggle_r007_output/checkpoints/hemit_cyclegan_ch2_256/`.
The full output pull would have downloaded ten 289 MB epoch checkpoints; it was
stopped and a filtered pull fetched only the 91 MB needed artifacts.

**Code fixes applied after the run:** `ResnetGenerator` now ends in `Sigmoid`
so its `[0,1]` output matches the `[0,1]` losses/eval; the Kaggle kernel now
passes `--metrics fid,lpips`; regression tests pass (`43 passed, 3 deselected`).
Legacy `Tanh` CycleGAN checkpoints (R-006/R-007 and the old
`dapi2he/cyclegan_G_last.pt`) are not valid under the fixed code. The Kaggle
code dataset still contains the pre-fix copy; re-upload it before any future
CycleGAN run (none is planned).

**Decision:** R-007 is **inconclusive/invalid**; the paired U-Net remains the
default. Do not spend more GPU quota on CycleGAN. The next GPU spend is Stage
2.5 (longer 1024 paired schedule with val-based selection) after the
`2026-10-24 00:00 UTC` quota reset.

**Correct ch2 reference:** paired reverse `dapi2he_ch2_1024` at **256 px, 50
val crops** = **FID 285.29, LPIPS 0.5129, PSNR 15.45, SSIM 0.4772, L1 0.1548**
(`docs/metrics_ch2_1024_reverse_256_val50.json`). At **1024 px** the same
checkpoint gives FID 282.92 / LPIPS 0.5317 / SSIM 0.4891
(`docs/metrics_ch2_1024_reverse_val50.json`); do not mix resolutions. The old
`342.98 / 0.5904` reference is **ch0 panCK and must not be used**.

---

## 0.6 Stage 2.5 reverse — COMPLETE 2026-10-23 ~15:00 UTC (output pulled 2026-10-24)

**Status: COMPLETE (exit 0), 4/4 epochs.** The quota did not kill it; it ran
~2 h 2 min on a T4 and finished the full 4-epoch schedule. Output was pulled to
`/home/bikash/kaggle_out_stage25_reverse/` (518 MB) at 2026-10-24 03:00 UTC.

- **Result (training-time val, 50 crops):** L1 0.1520, PSNR 15.24,
  `SSIM` 0.2225. **Do not read 0.2225 as SSIM**: `validate()` used
  `SSIMLoss`, which returns 1-SSIM (or a cosine proxy when kornia is absent),
  so the best-checkpoint score was inverted. This is fixed in the 2026-10-24
  code bundle; the real SSIM/FID/LPIPS must come from `eval_offline`.
- **Checkpoints:** `checkpoint_best.pt` and `checkpoint_last.pt` are both
  epoch 3 (4th epoch) and have identical generator weights
  (G hash `a3afeab7…`); `checkpoint_best` SHA-256 `53c8d3e5…`, last
  `98b74b76…`. Epochs 1–4 are preserved locally.
- **Next:** run the Stage 2.5 eval kernel (val 630 + FID/LPIPS on 50 crops;
  test 945 is skipped because the 1024 Kaggle dataset has no test H5).

### 0.6.1 Original launch record (2026-10-23 12:56 UTC)

User approved using the remaining ~1.1 GPU-h because per-epoch checkpoints allow
resume after the quota reset. Datasets were uploaded and the training kernel was
pushed at 12:56 UTC.

- **Kernel:** `bikasash/he-dapi-paired-stage25-reverse` v1
  (https://www.kaggle.com/code/bikasash/he-dapi-paired-stage25-reverse).
- **Push command:**
  ```bash
  KAGGLE_API_TOKEN="$(cat ~/.kaggle/api_token)" \
    .venv/bin/kaggle kernels push -p /home/bikash/kaggle_stage/stage25_kernel
  ```
- **Datasets:** `bikasash/he-dapi-code-stage25` (code_bundle.zip, 60 KB) and
  `bikasash/he-dapi-dapi2he-ch2-1024-seed` (checkpoint_last.pt, 78.3 MB), both
  private and `ready`; plus the existing
  `bikasash/hemit-dapi-1024-ch0-macenko` H5 payload.
- **Outputs (kernel):** `/kaggle/working/checkpoints/dapi2he_quality/`:
  `checkpoint_epoch*.pt`, `checkpoint_last.pt`, `checkpoint_best.pt`,
  `generator_last.pt`, `generator_best.pt`.
- **Expected stop:** quota exhaustion after ~1–2 epochs; epoch 1 is saved at
  ~33 min, so a quota kill does not lose the run.
- **Resume (after reset):** pull only the output/checkpoints, create a private
  resume dataset (e.g. `bikasash/he-dapi-stage25-resume`), add it to the
  kernel's `dataset_sources`, and re-push the same kernel. The quality stage
  detects a quality checkpoint and continues from the next epoch instead of
  resetting to epoch 1. Run `bash scripts/crash_guard.sh --preflight` before
  pulling.
- **Monitor:** `kaggle kernels status bikasash/he-dapi-paired-stage25-reverse`;
  log-only pull:
  `kaggle kernels output ... -p /home/bikash/kaggle_stage25_logs --file-pattern '.*\.log$'`.

- **Seed:** `resources/models/checkpoints/dapi2he_ch2_1024/checkpoint_last.pt`,
  SHA-256 `5f930960…ba870f98` (epoch 1, direction `dapi2he`). Staged copy:
  `/home/bikash/kaggle_stage/stage25_seed/checkpoint_last.pt` (79 MB).
- **Config:** `configs/hemit_dapi2he_quality_1024.yaml` — 4 epochs, batch 1 ×
  grad-accum 8, lr 3e-5, fp32, GAN 3 / L1 50 / SSIM 10 / colour 20 / gradient
  25; DISTS off (offline VGG risk). Fixed validation: 50 crops from
  `hemit_val_1024.h5` every epoch.
- **Selection:** `score = val_L1 + 0.25 × (1 − val_SSIM)`; saves
  `checkpoint_best.pt` and `generator_best.pt` in addition to
  `checkpoint_last.pt`. Final FID/LPIPS on best and last; test 945 only once for
  the selected checkpoint.
- **Code changes:** `src/models/train_paired.py` gained `validate()`,
  `--val-h5/--val-num/--val-every`, and best-checkpoint saves;
  `src/models/losses.py` now moves VGG to the input device and the DISTS gate
  respects `dists_weight` on CUDA; `scripts/kaggle/eval_dapi_1024.py` now
  evaluates best/last with `--metrics fid,lpips --metric-num 50`.
  Tests: **44 passed, 3 deselected**.
- **Local staging (uploaded):**
  - code: `/home/bikash/kaggle_stage/stage25_code/` (~312 KB; `code_bundle.zip`
    + minimal `scripts/kaggle`)
  - seed: `/home/bikash/kaggle_stage/stage25_seed/` (79 MB)
  - training kernel: `/home/bikash/kaggle_stage/stage25_kernel/`
    (`bikasash/he-dapi-paired-stage25-reverse`)
  - eval kernel: `/home/bikash/kaggle_stage/stage25_eval/`
    (`bikasash/he-dapi-paired-stage25-eval`; uses the training kernel output)
- **Data:** existing `bikasash/hemit-dapi-1024-ch0-macenko` (historical name;
  loader reads `mihc[...,2]`).
- **Budget/stop:** ~14,868 microbatches (~1,859 optimizer steps). The 2026-10-23
  1024 fine-tune measured ~0.53 s/microbatch on the T4, so expect **~2.2 h
  training + ~0.5 h eval**; quota will stop this first attempt after ~1–2
  epochs. Stop at 4 h or on OOM/no-progress; keep partial checkpoints.
- **Eval (after training completes):**
  ```bash
  KAGGLE_API_TOKEN="$(cat ~/.kaggle/api_token)" \
    .venv/bin/kaggle kernels push -p /home/bikash/kaggle_stage/stage25_eval
  ```
  Run `bash scripts/crash_guard.sh --preflight` before any output pull. Do not
  launch while `SwapFree < 300 MB`.

## 0.7 Stage 2.5b forward — LAUNCHED 2026-10-24 03:10 UTC (long run)

**Why a new forward experiment, not the 4-epoch Stage 2.5 recipe.** The
2026-10-22 forward quality pass (panCK ch0, same 4-epoch colour/gradient recipe)
was a **negative result**: FID 77.14 → 89.32 at 512px, LPIPS 0.1407 → 0.1412,
PSNR 33.88 → 32.49, SSIM 0.728 → 0.664. Repeating that recipe on `ch2` would
spend quota on a known-bad loss mix. The forward direction is also the product's
primary direction, and its best checkpoint is still the **legacy 512 epoch-200**
model (FID 146.27 / SSIM 0.7662), while the corrected 1024 `ch2` model is
undertrained (FID 215.38) after only 2×500 fine-tune steps.

**Hypothesis H1:** a long, paper-aligned 1024 fine-tune seeded from the legacy
512 epoch-200 checkpoint beats both the 1024 `ch2` baseline and the legacy 512
model on val FID/LPIPS, without colour collapse.

- **Kernel:** `bikasash/he-dapi-paired-stage25b-forward` (private, T4,
  internet off). Staged at
  `/home/bikash/kaggle_stage/stage25b_forward/`.
- **Push command:**
  ```bash
  KAGGLE_API_TOKEN="$(cat ~/.kaggle/api_token)" \
    .venv/bin/kaggle kernels push -p /home/bikash/kaggle_stage/stage25b_forward
  ```
- **Datasets:** `bikasash/he-dapi-code-stage25` (new version 2026-10-24 03:05:
  real-SSIM validation, eval skips missing test, forward long config),
  `bikasash/he-dapi-he2dapi-legacy512-seed` (new, 78.3 MB, SHA-256
  `6789d7d2…4042aa` = `resources/models/checkpoints/he2dapi/checkpoint_epoch200.pt`),
  `bikasash/hemit-dapi-1024-ch0-macenko` (train/val H5; loader reads
  `mihc[...,2]`).
- **Config:** `configs/hemit_dapi_quality_1024.yaml` — 20 epochs, batch 1 ×
  grad-accum 8, lr 3e-5 (paper), fp32, GAN 1 / L1 50 / SSIM 10 / nuclei Dice 2,
  **colour 0 / gradient 0** (negative-result ablation), DISTS off. Fixed val:
  50 crops from `hemit_val_1024.h5` every epoch; `checkpoint_best.pt` selected
  by `L1 + 0.25*(1 - SSIM_skimage)`.
- **Compute:** ~1,802–1,881 s/epoch measured in Stage 2.5, so 20 epochs ≈
  **10 h**; fits one T4 session. Stop on OOM/no-progress; per-epoch checkpoints
  survive a quota stop.
- **Outputs:** `/kaggle/working/checkpoints/dapi_quality/` (epochs, last, best,
  generators). Pull after completion, then run the eval kernel on val 630 with
  FID/LPIPS (50 metric crops).
- **Gate:** val FID **and** LPIPS below the legacy 512 reference (146.27 /
  0.2468) and below the 1024 ch2 baseline (215.38 / 0.3899), with no visible
  colour collapse/hallucination. Otherwise record a negative result and keep
  the legacy 512 model as default.
- **Concurrent:** `bikasash/he-dapi-paired-stage25-eval` is pushed at the same
  time to evaluate the completed Stage 2.5 reverse checkpoints (val 630 +
  FID/LPIPS); the two runs use separate kernels. Monitor quota; total expected
  spend ≈ 10.5 GPU-h of the fresh weekly allowance.

## 0.8 M2 val630 validation — COMPLETE 2026-11-02 06:46 UTC

**Decision:** the next stage is product validation, not more GPU training. M1's
real-artifact signature gate passed on both manifest-pinned directions: actual
SHA-256, real HEMIT patch inference, output shape/mode, model ID/SHA headers, and
synthetic warning. The evaluator now fails closed on missing data/SHA mismatches,
writes per-image metrics/provenance, and computes deterministic source-prefix
cluster bootstrap CIs. Tests: **60 passed, 4 deselected**, plus **1 real-artifact
slow test passed**; two-image end-to-end eval smoke passed.

**Completion:** both directions exited normally; launcher 4038 and eval children
have exited. Both JSONL files contain exactly 630 rows / 10 source groups.
Forward: L1 0.02523, PSNR 29.23, SSIM 0.7389 (CI 0.7261–0.7510), Pearson
0.5072, pixel Dice 0.1526. Reverse: L1 0.10536, PSNR 17.60, SSIM 0.4672
(CI 0.4278–0.5078), Pearson 0.6906. Full CIs are in the output JSON and
`RESULTS.md`. No eval process remains; post-run preflight SAFE at 06:47 UTC
(C: 26.4GB, SwapFree 1023MB). **M2 quantitative val metric collection is done;
M2 biological review/UAT is not.**

- **Scope:** forward then reverse, sequential on CPU, **val630 only**. No test945,
  FID/LPIPS, training, Kaggle output pull, or model promotion.
- **Models:** forward `he2dapi/generator_last.pt` SHA-256
  `849697d73e9315a558d5963d1fa256e79fdaeefd1eb541017a1f196596f8891a`;
  reverse `dapi2he/generator_epoch20.pt` SHA-256
  `8d275c83bef894f431ade2c149dc43473c6dd9d2548c2eb4b1268a7f7dff802c`.
- **Inputs:** `data/processed/hemit_val_512.h5`, 630 rows, SHA-256
  `b2b7a382890a66c5e85f5a012d50b02850af14e6ea77c21346e697259ba8d201`;
  sorted filenames from `data/raw/hemit/extracted/val/{input,label}`. CIs are
  **source-prefix cluster bootstrap**, not patient-level.
- **Code/config identity:** `src/models/eval_offline.py` SHA-256
  `cb3511473a71e09c33acdde60c59a248693ab3f9b0536228709b8d715b475057`;
  `resources/models/manifest.json` SHA-256
  `b0c30d8961ab15064a85a7956a7af5d11d6625d6f0b0c457e7416db490a52915`.
  Bootstrap 10,000 resamples, seed `20261102`, patch 512, OMP/MKL 4 threads.
- **Log/PID:** `logs/m2_val630.log`, launcher/session PID **4038** in
  `logs/m2_val630.pid`; first child evaluator PID 4047. Preflight SAFE at 06:16
  (C: 21.8GB, SwapFree 1023MB; only the known optional zero-byte warning).
  Expected tens of minutes per direction; stop on OOM,
  SwapFree <300MB, or no progress for 20 minutes.
- **Outputs:** `docs/m2_{he2dapi,dapi2he}_val630.json` and
  `docs/m2_{he2dapi,dapi2he}_val630_per_image.jsonl`.
- **Launch/resume command from repo root** (resume reruns both read-only val
  directions and overwrites only their own M2 outputs):
  ```bash
  setsid nohup bash -lc '
    set -e
    echo $$ > logs/m2_val630.pid
    export PYTHONPATH=/home/bikash/he-dapi-translator
    export OMP_NUM_THREADS=4 MKL_NUM_THREADS=4
    .venv/bin/python -u -m src.models.eval_offline \
      --manifest resources/models/manifest.json \
      --checkpoint resources/models/checkpoints/he2dapi/generator_last.pt \
      --direction he2dapi --split val --h5 data/processed/hemit_val_512.h5 \
      --patch-size 512 --num 630 --provenance-root data/raw/hemit/extracted \
      --per-image-out docs/m2_he2dapi_val630_per_image.jsonl \
      --bootstrap 10000 --bootstrap-seed 20261102 --bootstrap-group source \
      --label m2-he2dapi-legacy512-epoch200 --target "DAPI ch2" \
      --out docs/m2_he2dapi_val630.json
    .venv/bin/python -u -m src.models.eval_offline \
      --manifest resources/models/manifest.json \
      --checkpoint resources/models/checkpoints/dapi2he/generator_epoch20.pt \
      --direction dapi2he --split val --h5 data/processed/hemit_val_512.h5 \
      --patch-size 512 --num 630 --provenance-root data/raw/hemit/extracted \
      --per-image-out docs/m2_dapi2he_val630_per_image.jsonl \
      --bootstrap 10000 --bootstrap-seed 20261102 --bootstrap-group source \
      --label m2-dapi2he-stage25b-epoch20 --target "H&E-like visualization" \
      --out docs/m2_dapi2he_val630.json
  ' >> logs/m2_val630.log 2>&1 < /dev/null &
  ```

## 0.9 M2 biological proxy + blinded GT review — COMPLETE 2026-11-02 07:41 UTC

**Completion (DeepSeek):** exit `0`; evaluator PID 7797 exited. Forward object
proxy completed 630 rows / 10 source groups and both blinded review packs have
16 cases each. Strict object F1 is **0.0636** (95% source-prefix CI
0.0499–0.0772), while count density correlation is **0.929** and mean counts are
close (GT 226.1 vs pred 214.0). The proxy does **not** pass a clinical utility
gate: translated DAPI preserves cell-density patterns but not nucleus-level
boundaries. Seven patches had <=2 predicted objects; several also had high pixel
SSIM, showing why object metrics were needed. No test945, training, or promotion.
Post-run preflight `SAFE` (C: ~22GB, SwapFree ~1.0GB).

**Why:** M2 val630 pixel metrics are complete, but object-level nuclear utility
and a blinded ground-truth review pack did not exist. No validated nuclei
detector is installed (`cellpose`/`stardist` absent), so this run uses a frozen
classical Otsu+watershed detector as an explicit **proxy only**. It does not
satisfy AR-09 or establish clinical utility.

**DeepSeek changes (reason):**
- `src/models/eval_nuclear.py` — new val-only object-level proxy and blinded
  A/B review-pack builder; needed to launch the next M2 gate without test945 or
  retraining. Detector is identical on GT and prediction; matching is
  one-to-one Hungarian at IoU >= 0.5.
- `src/models/eval_offline.py` — shared frozen-generator loader and
  caller-selected bootstrap metrics; needed so object metrics reuse the same
  10-source-prefix deterministic CIs instead of duplicating/altering the
  protocol.
- `tests/test_eval_nuclear.py` — regression tests for segmentation, object
  matching, 0–1 output scaling, blind determinism, and custom bootstrap.
- Documentation/tracker edits below are by **DeepSeek** to remove the stale
  `M2_VAL630_RUNNING` state and record the actual completed metrics/reasons.

**Verified GT:** `dapi == mihc[...,2]` on val samples; 630 rows, 512px, HEMIT;
DAPI uint8 range 1–98. Worst forward pixel L1 is index 190 (`0.048231`); best is
`0.002898`. Review cases are sampled evenly across all 630 rows.

**Scope:** forward object metrics on all val630; blinded review packs (16 cases
each direction) from the same val H5. **No test945, no training, no Kaggle, no
model promotion.** Review sheets show `Input | A | B`; A/B order is shuffled
per case and the separate `key.json` must not be opened before scoring.

**Artifacts:**
- `docs/m2_he2dapi_nuclear_object_val630.json`
- `docs/m2_he2dapi_nuclear_object_val630_per_image.jsonl`
- `docs/review_m2/{he2dapi,dapi2he}/contact_sheet.png`
- `docs/review_m2/{he2dapi,dapi2he}/cases/case_XX.png`
- `docs/review_m2/{he2dapi,dapi2he}/key.json`

**Identity:** manifest SHA-256
`b0c30d8961ab15064a85a7956a7af5d11d6625d6f0b0c457e7416db490a52915`;
val H5 SHA-256
`b2b7a382890a66c5e85f5a012d50b02850af14e6ea77c21346e697259ba8d201`;
`src/models/eval_nuclear.py` SHA-256
`fc48ec81bb022847543e042752ab079a0fe31ede75198145d92105a1fcbda432`;
forward checkpoint SHA-256 `849697d7…f8891a`; reverse `8d275c83…7dff802c`.
Tests: **66 passed, 4 deselected**; preflight `SAFE` at 07:15 UTC (C: 22.0GB,
SwapFree 1021MB; only the known unrelated truncated historical checkpoint).

**Log/PID:** launcher/session PID **7788** in `logs/m2_biological_proxy.pid`;
evaluator child PID **7797** ran 07:15–07:41 UTC and exited. Log
`logs/m2_biological_proxy.log`; exit `0` in `logs/m2_biological_proxy.exit`.
Runtime 26 min CPU; post-run preflight `SAFE`.

**Launch/resume command from repo root** (read-only; reruns overwrite only these
M2 proxy/review outputs):
```bash
setsid nohup bash -lc '
  set -e
  echo $$ > logs/m2_biological_proxy.pid
  export PYTHONPATH=/home/bikash/he-dapi-translator
  export OMP_NUM_THREADS=4 MKL_NUM_THREADS=4
  .venv/bin/python -u -m src.models.eval_nuclear \
    --mode both --num 630 \
    --manifest resources/models/manifest.json \
    --checkpoint resources/models/checkpoints/he2dapi/generator_last.pt \
    --reverse-checkpoint resources/models/checkpoints/dapi2he/generator_epoch20.pt \
    --h5 data/processed/hemit_val_512.h5 \
    --provenance-root data/raw/hemit/extracted \
    --per-image-out docs/m2_he2dapi_nuclear_object_val630_per_image.jsonl \
    --bootstrap 10000 --bootstrap-seed 20261102 \
    --out docs/m2_he2dapi_nuclear_object_val630.json \
    --review-dir docs/review_m2 --review-n 16 --review-seed 20261102
  echo $? > logs/m2_biological_proxy.exit
' >> logs/m2_biological_proxy.log 2>&1 < /dev/null &
```

## 0.10 M2 representative patch UAT — QUICK UAT COMPLETE; SERVER STOPPED 2026-11-03 05:30 UTC

**Next job selected from the tracker:** serve the production-built patch UI/API for
representative user UAT. Pathologist scoring of the blinded A/B packs remains a
human gate. **No training, test945 access, Kaggle job, output pull, or model
promotion is justified or launched.** The frontend production build completed
successfully before this record was written.

- **Session/PID:** session `m2_patch_uat`; server PID **1955**, recorded in
  `logs/m2_patch_uat.pid`.
- **Log:** `logs/m2_patch_uat.log`.
- **Code/config identity:** git `4311c60` plus the existing uncommitted working
  tree; manifest SHA-256
  `b0c30d8961ab15064a85a7956a7af5d11d6625d6f0b0c457e7416db490a52915`;
  built UI `src/frontend/dist/`.
- **Launch/resume command from repo root:**
  ```bash
  setsid nohup bash -lc '
    echo $$ > logs/m2_patch_uat.pid
    export PYTHONPATH=/home/bikash/he-dapi-translator
    export OMP_NUM_THREADS=2 MKL_NUM_THREADS=2
    exec .venv/bin/uvicorn src.backend.main:app --host 0.0.0.0 --port 8000
  ' >> logs/m2_patch_uat.log 2>&1 < /dev/null &
  ```
- **UAT URL:** `http://localhost:8000/`; API checks: `/health` and `/models`.
- **Stop command:** `kill "$(cat logs/m2_patch_uat.pid)"` after UAT, or on
  OOM/resource pressure. Resume with the launch command above.
- **Startup verification:** PID 1955 listened on port 8000; `/health` returned
  `ready:true` for both pinned models with matching SHAs, `/models` returned 200,
  and the built UI returned HTTP 200.
- **Quick-UAT outcome (user, 2026-11-03):** the example H&E and DAPI images were
  translated through the UI. User feedback: DAPI→H&E is promising but needs
  improvement; H&E→DAPI needs substantially more work. Outputs are
  `data/test/synthetic_{he2dapi,dapi2he}.png`. These are example-image/OOD UAT
  artifacts, **not HEMIT test945 or quantitative validation**. Server PID 1955
  was stopped cleanly at 05:30 UTC after the session.
- **Follow-up:** the improvement R&D and staged gates are in
  [`MODEL_IMPROVEMENT_WORKPLAN.md`](MODEL_IMPROVEMENT_WORKPLAN.md). GPU quota is
  exhausted; Phase 0 is CPU/no-GPU work. Do not launch training until Phase 0
  exits and quota is available.

## 1. Current stage

| Item | State (verified 2026-11-04 06:15 UTC) |
|---|---|
| Roadmap phase | **M1 real-artifact gate PASSED → M2 UAT done; Phase 0 no-GPU repair active** |
| Sub-stage | **P0.3 evaluator implemented; P0.4–P0.6 complete; manual detector review is the remaining Phase 0 human gate** |
| Primary compute | **None; UAT server PID 1955 stopped; no training/Kaggle process** |
| Primary run status | M2 val630/object proxy/quick UAT **COMPLETE**; P0.3 val63 StarDist baseline **COMPLETE** |
| **Primary run validity** | OOD UAT inputs; val630 Otsu F1 0.0636; StarDist val63 IoU F1 0.0728 but location F1 0.2418 and count error 26.2%. Reverse location F1 0.4815, recall 32.9%, counterfactual 7/7. No test945 access |
| Local CPU training | **STOPPED**; no training or Kaggle job launched; quota exhausted |
| Host safety | **GREEN — C: 27.7 GB free; SwapFree 1022 MB; preflight SAFE (1 corrupt-artifact warning) at 2026-11-04 05:49 UTC** |
| Next gate | Manual detector/atlas scoring (P0.3 + P0.6) → Phase 0 exit. Then Tranche A forward and Tranche B reverse only after new quota approval |

**No release: corrected baselines are undertrained; no model promotion.**
**Do not restart the local CPU run while swap free is below ~300MB.**

---

## 2. What is running / not running now (verified 2026-11-03 05:50 UTC)

### Running
- **No Kaggle training/eval, no local training, and no UAT server.** U-001
  completed and its filtered output was pulled; monitor PID `24414` exited. The
  patch-UAT server PID 1955 was stopped at 05:30 UTC after the quick session.
- **DeepSeek 2026-11-03:** quota is exhausted; the next work is the no-GPU Phase
  0 in `MODEL_IMPROVEMENT_WORKPLAN.md`, not a training launch.
- **Decision:** reject merged warm start. U-001 remains untested from scratch;
  do not launch another arm without a new explicit budget decision.
- **P0 patch landed (uncommitted):** backend fails closed on missing/SHA-mismatched
  weights, resolves both directions from `resources/models/manifest.json`,
  returns model ID/SHA headers, streams uploads with 64MB/16MP limits, and runs
  inference in one worker thread. `/translate/wsi` now returns 501 and the web
  UI no longer claims WSI. Ragged/small-image tiling and merge clipping fixed.
  HF epoch200 published 2026-10-28 (commit `30f820b5…`, SHA `849697d7…`), and
  package source 0.1.2 pins it. Remaining AR-03 gap: PyPI 0.1.2 republish.

### Stage 2.5 / 2.5b status
- **Stage 2.5 reverse:** COMPLETE (4/4 epochs). Output pulled to
  `/home/bikash/kaggle_out_stage25_reverse/`. Best == last (epoch 4); eval
  running.
- **Stage 2.5b forward:** launched 2026-10-24 03:10 UTC; expected ~10 h.
- **Code:** `validate()` now uses real skimage SSIM (fixes inverted best
  selection); eval skips a missing test split and dedupes best==last. Tests:
  **45 passed, 3 deselected**.
- **Datasets:** `bikasash/he-dapi-code-stage25` updated 03:05 UTC;
  `bikasash/he-dapi-he2dapi-legacy512-seed` created 03:07 UTC (ready).

### Completed — R-007 (invalid for selection)
- **Kaggle `bikasash/he-dapi-cyclegan-ch2-256-r-007` v1:** COMPLETE 12:13 UTC,
  exit 0, 10/10 epochs. Eval JSON has `val_FID`/`val_LPIPS` null because the
  kernel omitted `--metrics fid,lpips`; raw metrics are additionally invalid
  due the Tanh/[0,1] mismatch. See §0.5. Paired U-Net remains default.

### Completed — valid for DAPI
- **Kaggle `bikasash/he-dapi-paired-ch2-1024-both`:** COMPLETE 08:55 UTC,
  both directions exit 0, output pulled to `/home/bikash/kaggle_ch2_output`.
  See §0.2–0.3. This is the corrected ch2 baseline, not a release candidate.

### Completed — invalid for DAPI
- **Kaggle R-006:** `bikasash/he-dapi-cyclegan-hemit-dapi2he-256`
  - Status `COMPLETE` at 2026-10-22 18:55 UTC; 10 epochs, 929 steps/epoch,
    AMP, ~414s/epoch; exit 0.
  - Logs: `logs/kaggle_256_final.log`, `logs/kaggle_256_stdout.log`.
  - Output pulled: `cyclegan_G_last.pt` (45.5MB) and
    `eval_cyclegan.json` to `/tmp/k256_eval/`.
  - Training log verified H5-only: `HE: 0 files + H5 …`, `synthetic=False`,
    `device cuda`, `[AMP] mixed precision fp16`.
  - **Target is panCK (`ch0`), not DAPI.** Local 50-crop eval:
    FID 367.97, LPIPS 0.5948, PSNR 11.37, SSIM 0.2216, Pearson 0.1596.
    Do not use these as DAPI metrics. See [`CHANNEL_AUDIT.md`](CHANNEL_AUDIT.md).
  - Qualitative grid: `docs/qualitative_dapi2he/hemit_val_compare.png`
    (DAPI column is `ch0`/panCK; the CycleGAN output is generic nuclei).

### Cancelled
- **Kaggle (invalid):** `bikasash/he-dapi-cyclegan-hemit-dapi2he-1024`
  - Status `CANCEL_ACKNOWLEDGED` (confirmed 17:19 UTC). Earlier `RUNNING`
    readings were API lag; the user's UI check was correct.
  - Its metrics must not be used; see §4.

### Not running
- Local `train_unpaired` / `train_unpaired_safe.sh`: **none** (`pgrep` empty).
- Paired `train_paired`: **none** (long-finished; `logs/train_done.flag` present).
- Local auto-resume cron for unpaired: **removed** (only the original paired
  `boot_launch.sh` entries remain).
- Local unpaired checkpoint dir
  `resources/models/checkpoints/hemit_cyclegan_dapi2he_256/`: **empty**.
  The old `.../hemit_cyclegan_dapi2he_1024/cyclegan_G_last.pt` (Oct 22 14:52,
  30MB) is from an aborted run, has **no optimizer/D state**, and must **not**
  be resumed.

### Memory state at 10:44 UTC (after reboot)
```
Mem: 3807 total, 1557 used, 2250 available
Swap: 1024 total, 0 used, 1023 free
```
Swap recovered after the reboot and C: cleanup. There is still **no
passwordless sudo**; keep local 4-net training stopped and use Kaggle.

---

## 3. Crash history (what actually happened)

- Boot `-1` (journal boot ID `96a7469f…`) ran **14:38:37 → 15:10:18 UTC** and
  then WSL disappeared (host-side kill, no Linux OOM line in journal).
- `wiki/06-training/profile_unpaired.json` last entries:
  - `15:09:23` and `15:09:45` `cyclegan:start`
  - previous epochs ended with **`swap_free_mb: 0.0`**, RAM ~80–84%
- The crashing config (working tree at that time) was:
  - `batch_size: 2`, `grad_accum: 4`, `num_workers: 2`
  - `mixed_precision: true` (no-op on CPU)
  - 4 networks: 2× ResNet-9 generators + 2× PatchGAN discriminators
  - `he_root: data/raw/hemit` → **10,584 TIFFs**, including label/val/test
- Conclusion: batch 2 + two DataLoader worker copies + 4-net activations
  exceeded the 3.7GB WSL commit and the VM was killed by the host.
- The local run was restarted later with safe settings and reached step 50, but
  global swap hit **1023/1024MB**; it was stopped deliberately at 16:20 UTC to
  avoid a second crash.

---

## 4. Why the 14:25 Kaggle kernel is INVALID (evidence, not assumption)

The kernel itself ran, but the **code bundle it mounted is stale**.

- Code dataset: `bikasash/he-dapi-code-dapi-1024` (5,434,626 bytes,
  last updated `2026-10-22 14:23:48 UTC`).
- Local copy of the uploaded zip: `/home/bikash/kaggle_code/code_bundle.zip`
  (4.9MB, mtime `Oct 22 14:23`).
- Inside that zip:
  - `configs/cyclegan_hemit_dapi2he.yaml` uses
    `he_root: data/raw/hemit`,
    `dapi_root: data/processed/hemit_train_1024.h5`,
    `patch_size: 256`.
  - `data/examples/` **is included** in the zip (7 example PNGs).
  - `src/models/datasets.py` is the **pre-fix** version: it still has the
    `[None]*8` sentinel and the examples fallback before the H5 is resolved.
- Runtime consequence on Kaggle:
  - `data/raw/hemit` does not exist → `he_files` falls back to
    `data/examples/he_*.png` (2 images).
  - DAPI falls back to `data/examples/dapi_*.png` (3 images).
  - With the old 50/50 branch, **~50% of both domains come from those 2–3
    repeated example PNGs**, not HEMIT.
  - Reads are 1024px gzip chunks center-cropped to 256 → ~6s/step, ~15h run.
- **Decision:** cancel this session; do not report its metrics. It is a
  plumbing run at best and a contaminated comparison at worst.

---

## 5. Exact code/data changes made on 2026-10-22 (uncommitted)

Run `git status --short` to see them. Summary:

| File | Change | Why |
|---|---|---|
| `configs/cyclegan_hemit_dapi2he.yaml` | H5-only 256 paths, `he_root` = train/input, `batch_size: 1`, `grad_accum: 8`, `num_workers: 0`, `mixed_precision: false`, `grad_checkpoint: true`, checkpoint dir `..._256` | Prevent WSL OOM; keep effective batch 8; no label/val/test leakage |
| `src/models/datasets.py` | Explicit `he_h5`/`dapi_h5` is now authoritative: no root glob, no `data/examples` fallback, no synthetic sentinel | Stop 50% example-image sampling; make H5-only real |
| `src/models/train_unpaired.py` | ResBlock gradient checkpointing (`torch.utils.checkpoint`, `use_reentrant=False`); checkpoint hardlink (`checkpoint_last.pt` → latest epoch inode) | Cut activation RAM ~1GB and avoid a second 276MB write |
| `tests/test_datasets.py` | Added explicit-H5-authoritative regression test | Lock the fix |
| `scripts/train_unpaired_safe.sh` | New crash-safe local launcher: flock, cgroup `MemoryHigh=2200M/MemoryMax=2500M/SwapMax=128M`, auto-resume, fast-failure backoff | Never kill WSL again |
| `scripts/data/crop_hemit_h5.py` | New 1024→256 center-crop builder (LZF) | Fast 256 reads |
| `AGENTS.md` | Removed obsolete Kaggle **STAND DOWN**; documented `KAGGLE_API_TOKEN` usage | Reflect verified 2026-10-22 reality |
| `docs/LIVE_STATE.md` | This file | Crash-recovery source of truth |
| `scripts/status.sh` | One-shot status snapshot | Avoid assumptions |
| `scripts/kaggle/he-dapi-cyclegan-hemit-dapi2he-1024.*` | Pulled kernel + metadata, preserved for audit | Reproducibility |

Local artifacts:
- `data/processed/hemit_train_256.h5` — 596MB, 3,717 pairs (built 15:07 UTC)
- `data/processed/hemit_val_256.h5` — 104MB, 630 pairs (15:08 UTC)
- `data/processed/hemit_test_256.h5` — 148MB, 945 pairs (15:08 UTC)
- Labels (historical, **WRONG** — do not use): the 1024 H5 `dapi` is `ch0`,
  which the 2026-10-23 audit identifies as panCK. Correct mapping is
  `ch2=DAPI`, `ch0=panCK`, `ch1=CD3`. See `docs/CHANNEL_AUDIT.md`.

---

## 6. Exact commands

### Status
```bash
cd /home/bikash/he-dapi-translator
bash scripts/status.sh
```

### Kaggle status / logs / output
```bash
export KAGGLE_API_TOKEN="$(cat ~/.kaggle/api_token)"
.venv/bin/kaggle kernels status bikasash/he-dapi-cyclegan-hemit-dapi2he-1024
.venv/bin/kaggle kernels logs   bikasash/he-dapi-cyclegan-hemit-dapi2he-1024 | tail -100
.venv/bin/kaggle kernels output bikasash/he-dapi-cyclegan-hemit-dapi2he-1024 -p /tmp/k_hemit_out
```
Live logs are not available through the old API until the session exits; use the
Kaggle web page for live output.

### Cancel the invalid Kaggle session (manual, one click)
1. Open <https://www.kaggle.com/code/bikasash/he-dapi-cyclegan-hemit-dapi2he-1024>
2. Bottom-left **View Active Events** → three dots → **Stop Session**.
3. Confirm `kaggle kernels status …` no longer says `RUNNING`.

### Corrected GPU run (only after the invalid session is stopped)
**Staged and ready as of 2026-10-22 16:32 UTC:**

1. Code dataset **`bikasash/he-dapi-code-hemit-256`** (private, READY) contains
   `code_bundle.zip` (41.8KB, 22 files): fixed `src/models/datasets.py`, the
   T4 config `configs/cyclegan_hemit_dapi2he_kaggle.yaml`, and
   `scripts/data/crop_hemit_h5.py`. No `data/` and no `node_modules`.
2. New kernel script `scripts/kaggle/he-dapi-cyclegan-hemit-dapi2he-256.py`
   slices `hemit_{train,val}_1024.h5` from
   `bikasash/hemit-dapi-1024-ch0-macenko` to 256 LZF H5 **in-kernel** (no
   848MB upload), trains 10 epochs with batch 4 × accum 2 + AMP, then evals on
   `hemit_val_256.h5` (`--num 630`).
3. Staging folder `/tmp/kaggle_kernel_hemit256/` with
   `kernel-metadata.json` (id `bikasash/he-dapi-cyclegan-hemit-dapi2he-256`,
   T4, private).

**Push command (already executed 16:42 UTC; version 1 queued):**
```bash
export KAGGLE_API_TOKEN="$(cat ~/.kaggle/api_token)"
.venv/bin/kaggle kernels push -p /tmp/kaggle_kernel_hemit256
```
Expected runtime: ~10 min crop + ~40–60 min training + ~5 min eval.
Checkpoints/output: `/kaggle/working/checkpoints/hemit_cyclegan_dapi2he_256/`.

Suggested eval after training:
```bash
PYTHONPATH=. .venv/bin/python -m src.models.eval_offline \
  --checkpoint resources/models/checkpoints/hemit_cyclegan_dapi2he_256/cyclegan_G_last.pt \
  --direction dapi2he --h5 data/processed/hemit_val_256.h5 \
  --patch-size 256 --num 630 --label cyclegan-hemit-dapi2he-256 \
  --target 'H&E (HEMIT unpaired)' --out docs/metrics_dapi2he_cyclegan_hemit_256.json
```

### Local resume (only if Kaggle is dead AND swap free > 300MB)
```bash
cd /home/bikash/he-dapi-translator
free -m                      # check SwapFree
rm -f logs/unpaired_done.flag
MAX_STEPS=300 EPOCHS=10 setsid nohup bash scripts/train_unpaired_safe.sh \
  >> logs/train_unpaired.log 2>&1 < /dev/null &
```
The launcher fences the trainer in a 2.5GB cgroup. It does **not** fix global
swap pressure; do not start it on a box with full swap.

---

## 7. Known risks / unknowns (do not assume)

1. **Kaggle session is invalid** — see §4; cancel it.
2. **Kaggle live log** is not visible until exit; status `RUNNING` does not prove
   the config is correct (we proved it is wrong via the bundle zip).
3. **Swap is full** (1022/1024MB) with no passwordless sudo. Local training is
   unsafe until reboot or swap recovery.
4. **Working tree is uncommitted.** Do not run `git checkout --` on
   `configs/`, `src/models/datasets.py`, `src/models/train_unpaired.py`,
   `tests/test_datasets.py`.
5. **Kaggle token was echoed during auth debugging** on 2026-10-22. Rotate it in
   Kaggle account settings; keep the new value in `~/.kaggle/api_token` (600).
6. The local 256 H5 was built from the 1024 H5 with a center crop; it is not a
   native 256 acquisition. This matches the paired baseline crop policy.

---

## 8. Recovery checklist after a crash / reboot

1. `uptime` and `journalctl --list-boots | tail -3` → identify the dead boot.
2. `free -m` → if SwapFree < 300MB, do **not** start training.
3. `pgrep -af 'train_unpaired|train_paired'` → confirm what survived.
4. Read this file and `git status --short`.
5. Local unpaired checkpoints:
   `ls -lt resources/models/checkpoints/hemit_cyclegan_dapi2he_256/`.
6. Kaggle:
   `kaggle kernels status bikasash/he-dapi-cyclegan-hemit-dapi2he-256` and
   `...-1024` (expect `RUNNING`/`CANCEL_ACKNOWLEDGED` respectively).
7. If the Kaggle session finished, pull output and evaluate before launching
   anything new.
8. Update this file with the new state **before** the next launch.

---

## 9. Update log

- `2026-10-22 16:25 UTC` — Created. Recorded crash, invalid Kaggle run, local
  stop, exact changes, commands, and recovery steps.
- `2026-10-22 16:32 UTC` — Staged corrected run: code dataset
  `bikasash/he-dapi-code-hemit-256` READY; 256 kernel script/metadata staged in
  `/tmp/kaggle_kernel_hemit256/`; push blocked on stopping the invalid T4
  session.
- `2026-10-22 16:42 UTC` — Pushed corrected kernel version 1; status `QUEUED`
  behind the invalid 14:25 session. Git checkpoint `3a52ed8`.
- `2026-10-22 17:21 UTC` — Invalid 14:25 kernel confirmed `CANCEL_ACKNOWLEDGED`.
  v1/v2 of the corrected kernel exited in 6s because the wrapper lacked the
  `if __name__ == "__main__"` guard; added it, pushed v3, and confirmed
  `RUNNING` + GPU quota consumption. Added ADR-013.
- `2026-10-22 16:40 UTC` — Added `docs/PLAN.md` v2.0 (stages, gates, ADR log,
  run registry). Marked `WORKPLAN.md` v1.1 historical. Reconciled
  TRACKER/progress/README status. Invalid session still RUNNING; corrected run
  remains staged.
- `2026-10-23 09:52 UTC` — Crash forensics: WSL terminated 09:30:01 due to full
  Windows `C:` (256 MB free); `ext4.vhdx` 155.4 GiB could not grow. Loss audit:
  canonical ch2 checkpoints intact; one 0-byte `dapi_pretrain/checkpoint_epoch14.pt`.
  Added `scripts/crash_guard.sh` + cron heartbeat/boot reports and preflight
  fencing in `boot_launch.sh`, `keepalive_week.sh`, `train_unpaired_safe.sh`.
- `2026-10-23 09:59 UTC` — Evaluated corrected `dapi2he_ch2_1024` at 256 px/50
  val crops: FID 285.29, LPIPS 0.5129. This replaces the invalid ch0
  `342.98 / 0.5904` reference for R-007.
- `2026-10-23 10:00 UTC` — R-007 (`bikasash/he-dapi-cyclegan-ch2-256`, Stage
  2.3) staged at `/home/bikash/kaggle_stage/he-dapi-cyclegan-ch2-256`.
- `2026-10-23 10:37 UTC` — Host recovered: removed 53.1 GB of verified
  duplicates/archives/caches in WSL and 5.2 GB of Windows safe caches;
  `C:` free 0.25 → 12.07 GB, preflight `SAFE`. Checkpoints untouched.
- `2026-10-23 10:38 UTC` — Pushed R-007 v1 as
  `bikasash/he-dapi-cyclegan-ch2-256-r-007`; status `RUNNING`, quota 2.64 GPU-h.
  Monitor `logs/kaggle_r007_monitor.sh` polls every 2 min.
- `2026-10-23 12:13 UTC` — R-007 COMPLETE, exit 0; 10/10 epochs, 416–430 s/epoch.
  Eval JSON has no FID/LPIPS (kernel omitted `--metrics fid,lpips`), and raw
  metrics are invalid due Tanh/[0,1] mismatch. **INVALID for selection**; paired
  U-Net remains default. Filtered pull kept only 91 MB of artifacts.
- `2026-10-23 12:20 UTC` — Fixed `ResnetGenerator` to `Sigmoid` ([0,1] contract),
  added `--metrics fid,lpips` to the CycleGAN kernel, and fixed the backend
  reverse checkpoint (`dapi2he_ch2_1024/generator_last.pt`). Tests: 43 passed,
  3 deselected.
- `2026-10-23 12:41 UTC` — Preflight `SAFE` (C: 9.9 GB, SwapFree 894 MB); one
  warning remains for the known 0-byte
  `kaggle_ch2_output/checkpoints/dapi_pretrain/checkpoint_epoch14.pt` (optional
  epoch snapshot; no resume impact).
- `2026-10-23 12:45 UTC` — Stage 2.5 prepared: val-based best-checkpoint
  selection (`val_L1 + 0.25*(1-val_SSIM)` on 50 fixed 1024 crops), DISTS device
  fix, eval best/last with FID/LPIPS, and staged code/seed/kernel/eval dirs.
  No upload, no push, no GPU spent. Tests: **44 passed, 3 deselected**.
- `2026-10-23 12:54 UTC` — Preflight `SAFE` (C: 9.9 GB, SwapFree 895 MB) before
  the Stage 2.5 upload; known 0-byte optional epoch snapshot still warned.
- `2026-10-23 12:55 UTC` — Uploaded private datasets
  `bikasash/he-dapi-code-stage25` (code_bundle.zip) and
  `bikasash/he-dapi-dapi2he-ch2-1024-seed` (78.3 MB); both `ready`.
- `2026-10-23 12:56 UTC` — Pushed `bikasash/he-dapi-paired-stage25-reverse` v1;
  status `RUNNING`. Fixed the quality-stage resume path so a re-push continues
  from a quality `checkpoint_last.pt` instead of resetting to epoch 1.
- `2026-10-24 02:50 UTC` — Host reboot (new boot ID
  `b15d4b64…`); WSL was down since ~02:35, no crash report was generated.
  After boot: C: 14.0 GB free, SwapFree 1024 MB, no training process;
  preflight `SAFE`. No checkpoint loss.
- `2026-10-24 03:00 UTC` — Stage 2.5 reverse output pulled (518 MB) to
  `/home/bikash/kaggle_out_stage25_reverse/`. Confirmed best == last == epoch 4
  (G hash `a3afeab7…`); checkpoint_best SHA-256 `53c8d3e5…`, last `98b74b76…`.
- `2026-10-24 03:05 UTC` — Fixed `validate()` to use real skimage SSIM (the old
  `SSIMLoss` reported 1-SSIM and inverted best selection); eval now skips a
  missing test split and dedupes best==last. New regression test. Tests:
  **45 passed, 3 deselected**. Updated code dataset `he-dapi-code-stage25`
  (version 2026-10-24 03:05).
- `2026-10-24 03:07 UTC` — Created private dataset
  `bikasash/he-dapi-he2dapi-legacy512-seed` (78.3 MB, legacy epoch-200,
  SHA-256 `6789d7d2…4042aa`); `ready`.
- `2026-10-24 03:10 UTC` — Pushed `bikasash/he-dapi-paired-stage25b-forward`
  (20 epochs, lr 3e-5, no colour/grad, nuclei Dice, real-SSIM val selection)
  and `bikasash/he-dapi-paired-stage25-eval` (reverse val 630 + FID/LPIPS).
  Expected spend ≈10.5 GPU-h of the fresh weekly quota.
- `2026-10-24 03:21 UTC` — Staged the reverse control kernel
  `bikasash/he-dapi-paired-stage25b-reverse` at
  `/home/bikash/kaggle_stage/stage25b_reverse/`: 20 epochs, lr 3e-5, no
  colour/grad, nuclei Dice off, seeded from the corrected 1024 reverse
  baseline. New config `configs/hemit_dapi2he_1024_long.yaml`; code dataset
  updated with `DAPI_QUALITY_CONFIG` override (version 2026-10-24 03:21).
- `2026-10-24 03:52 UTC` — Stage 2.5 reverse local eval (n=50, 1024):
  **FID 284.27 / LPIPS 0.5221 / SSIM 0.5024 / PSNR 15.24 / L1 0.1520 /
  Pearson 0.6654** vs baseline **282.92 / 0.5317 / 0.4891 / 15.42 / 0.1505 /
  0.6644**. Mixed: LPIPS/SSIM improved, FID/L1/PSNR slightly worse; the
  colour/grad recipe is not a clear win and is not the bottleneck.
  JSON: `docs/metrics_stage25_reverse_best_val50_local_fid.json`.
  The Kaggle eval kernel hung ~55 min on the FID/LPIPS weight download and was
  cancelled; local eval used the cached weights instead.
- `2026-10-24 03:56 UTC` — Pushed Stage 2.5b reverse control
  `bikasash/he-dapi-paired-stage25b-reverse` v1 (RUNNING, ~10 h): 20 epochs,
  lr 3e-5, no colour/grad, nuclei Dice off, seeded from the corrected 1024
  reverse baseline. Config `configs/hemit_dapi2he_1024_long.yaml`; code dataset
  version 2026-10-24 03:22 adds `DAPI_QUALITY_CONFIG`. Monitor now watches both
  forward and reverse and pulls filtered best/last/generators/logs.
- `2026-10-24 08:05 UTC` — Live Kaggle snapshot (via
  `kaggle kernels logs -f <kernel>`, which works for running kernels):
  - forward: epoch **10/20** started; val best so far **epoch 1**
    (L1 0.0252 / SSIM 0.7656 / PSNR 28.68 / score 0.0838); later epochs
    oscillate (SSIM 0.736–0.758), train L1 still falling → mild overfit.
  - reverse: epoch **8/20** started; val best so far **epoch 4**
    (L1 0.1469 / SSIM 0.5136 / PSNR 15.71 / score 0.2685), already better
    than the 1024 reverse baseline (L1 0.1505 / SSIM 0.4891 / PSNR 15.42).
  - Both ~33–36 min/epoch; expected terminal ~14:00–16:00 UTC.
- `2026-10-24 13:12 UTC` — **Stage 2.5b forward COMPLETE** (20/20, exit 0).
  Best **epoch 17**: val L1 0.0237 / SSIM 0.7771 / PSNR 28.86 / Pearson
  0.5851 / Dice 0.2018 (score 0.0794). Local n=50 eval: **FID 169.53 /
  LPIPS 0.2706**. vs 1024 ch2 baseline (215.38 / 0.3899 / SSIM 0.7733 /
  Dice 0.0828) it improves every metric; vs legacy 512 (146.27 / 0.2468 /
  SSIM 0.7662 / Dice 0.1638) it wins SSIM/Pearson/Dice but loses
  FID/LPIPS/PSNR/L1. Caveat: legacy is 512, new is 1024. Output pulled to
  `/home/bikash/kaggle_out_stage25b_forward` (best SHA `3850b8ba…`).
  Preflight was briefly blocked at C: 8094 MB; removed 262 MB of >1-day
  Windows temp files, preflight SAFE, then pulled.
- `2026-10-24 14:48 UTC` — **Stage 2.5b reverse COMPLETE** (20/20, exit 0).
  Best **epoch 20** (final epoch): val L1 0.1447 / SSIM 0.5181 / PSNR 15.84
  (score 0.2651); epoch 19 had regressed to 0.2979. Output pulled to
  `/home/bikash/kaggle_out_stage25b_reverse` (best SHA `652438e1…`); FID/LPIPS
  eval running locally. Structural metrics already beat baseline
  (0.1505 / 0.4891 / 15.42) and Stage 2.5 (0.1520 / 0.5024 / 15.24).
- `2026-10-25 05:00 UTC` — Fair 1024 forward comparison: legacy 512
  checkpoint run at 1024 gives **FID 129.99 / LPIPS 0.2977 / PSNR 28.25 /
  SSIM 0.6562 / Pearson 0.5846 / L1 0.0289 / Dice 0.4315**; Stage 2.5b 1024
  is **169.53 / 0.2706 / 28.86 / 0.7771 / 0.5851 / 0.0237 / 0.2018**. Legacy
  wins FID and nuclei Dice; Stage 2.5b wins LPIPS/PSNR/SSIM/L1. **Legacy 512
  remains the forward default.** JSON:
  `docs/metrics_legacy512_at1024_val50_local.json`.

## Stage 2.5b reverse extension — launched 2026-10-26 04:10 UTC
- **Kernel:** `bikasash/he-dapi-paired-stage25b-reverse-ext` (private, GPU T4)
- **Purpose:** 10 more clean reverse epochs (21-30) from the epoch-20 best.
- **Seed dataset:** `bikasash/he-dapi-dapi2he-stage25b-best-seed`,
  `checkpoint_last.pt` SHA `652438e1906a61994c1af8db5e8f0932b91184f2722deacdf1c751fd360fd108`.
- **Config:** `configs/hemit_dapi2he_1024_long.yaml` (lr 3e-5, no colour/grad,
  nuclei Dice 0, val 50/epoch, batch 1 x grad_accum 8).
- **Command:** `kaggle kernels push -p /home/bikash/kaggle_stage/stage25b_reverse_ext`
- **Output:** `/kaggle/working/checkpoints/dapi2he_quality/`; local pull target
  `/home/bikash/kaggle_out_stage25b_reverse_ext`.
- **Monitor:** `logs/kaggle_stage25b_reverse_ext_monitor.sh` PID `46882`,
  log `logs/kaggle_stage25b_reverse_ext_monitor.log`.
- **Resume:** rerun the same kernel push (seed is fixed), or locally resume
  `checkpoint_best.pt` with `--epochs 30` using the runner args in
  `scripts/kaggle/train_dapi_1024.py`.

## Stage 2.5c forward soft-Dice probe — COMPLETE 2026-10-27 16:00 UTC
- **Kernel:** `bikasash/he-dapi-paired-stage25c-forward-dice` (private, T4,
  internet off); staged at `/home/bikash/kaggle_stage/stage25c_forward_dice/`.
- **Purpose:** resume the interrupted 2026-10-26 forward work. The old hard
  threshold made `NucleiDiceLoss` non-differentiable; use soft Dice (weight 10)
  for 4 epochs instead of spending quota on another L1/SSIM-only fine-tune.
- **Seed:** `bikasash/he-dapi-he2dapi-legacy512-seed`, legacy epoch 200 SHA-256
  `6789d7d2…4042aa` (1024 val-50 hard Dice 0.4315; Stage 2.5b dropped to 0.2018).
- **Data/code:** existing HEMIT train/val H5 dataset (loader reads DAPI
  `mihc[...,2]`) plus updated `bikasash/he-dapi-code-stage25` bundle.
  Config `configs/hemit_dapi_quality_1024_dice.yaml`, SHA-256
  `5edd8bb8823825be56ce8f655c1f3a1b94aee46b43d84e46fc26775cd486b2cf`;
  bundle `/home/bikash/kaggle_stage/stage25_code/code_bundle.zip`, SHA-256
  `53c273e544840ebbc1e8a49a3cbee79fc1ef08b15e38831715f71150d4c2dacd`.
- **Recipe:** 4 epochs, 1024px, batch 1 x grad-accum 8, lr 5e-5, fp32,
  GAN 1 / L1 50 / SSIM 10 / soft nuclei Dice 10 (threshold 0.1, temp 0.05),
  colour/grad/DISTS off, fixed 50-crop val every epoch. Expected ~2.3 h.
- **Validation:** 48 passed, 3 deselected. Eval keeps the historical
  hard-threshold Dice (`soft=False`) so metrics remain comparable.
- **Preflight:** SAFE 2026-10-27 13:39 UTC; C: 34.0 GB, SwapFree 1024 MB.
  Only the known optional zero-byte ch2 epoch-14 snapshot warns; no resume impact.
- **Launch:**
  ```bash
  KAGGLE_API_TOKEN="$(cat ~/.kaggle/api_token)" \
    .venv/bin/kaggle datasets version -p /home/bikash/kaggle_stage/stage25_code \
    -m "Stage 2.5c differentiable nuclei Dice probe"
  KAGGLE_API_TOKEN="$(cat ~/.kaggle/api_token)" \
    .venv/bin/kaggle kernels push -p /home/bikash/kaggle_stage/stage25c_forward_dice
  ```
- **Outputs:** `/kaggle/working/checkpoints/dapi_quality/`; local filtered pull
  `/home/bikash/kaggle_out_stage25c_forward_dice/` (all 4 epoch checkpoints plus
  best/last/generators/logs). Monitor script
  `logs/kaggle_stage25c_forward_dice_monitor.sh`; log
  `logs/kaggle_stage25c_forward_dice_monitor.log`; monitor PID `9831`.
- **Launch result:** code dataset uploaded and kernel v1 pushed 13:44 UTC;
  status `RUNNING` at 13:45 UTC. Live log confirms the Stage 2.5c config,
  `he2dapi`, legacy seed reset to epoch 0, 4 total epochs, and 50-crop val.
  Live training log: use `kaggle kernels logs -f` with the standard filtered
  epoch/val/error command; final log target `logs/kaggle_stage25c_final.log`.
- **Stop/rules:** stop on OOM, CUDA failure, no epoch progress, or quota stop;
  per-epoch checkpoints preserve partial work. Resume by attaching the quality
  output checkpoint as an input dataset and re-pushing with 4 total epochs.
- **Gate:** revised by the architecture review: compare every epoch with legacy
  at 1024; hard Dice should recover to at least 0.4315 with pre-registered
  non-inferiority, not merely exceed 0.2018. No promotion from this probe.
- **Completion:** Kaggle COMPLETE at 16:00:58 UTC; monitor PID 9831 exited after
  a preflight-safe filtered pull. All four epoch checkpoints and best/last are in
  `/home/bikash/kaggle_out_stage25c_forward_dice/checkpoints/dapi_quality/`.
  Composite-best is epoch 2 (training val L1 0.0261, SSIM 0.7517, PSNR 28.66,
  score 0.0882); epochs 3–4 did not improve the composite.
- **Offline evaluation:** COMPLETE for all four epochs (val-50 hard Dice, L1,
  SSIM, PSNR, Pearson; log `logs/stage25c_eval_all.log`). Dice by epoch:
  **0.4242 / 0.3724 / 0.3978 / 0.4133**. Epoch 1 is biological-best but remains
  below legacy 0.4315; composite-best epoch 2 misses the biological goal. See
  `docs/RESULTS.md` and `docs/metrics_stage25c_epoch{1,2,3,4}_val50.json`.
  **Decision: no extension, no FID/LPIPS spend, legacy remains default.**
  U-001 was subsequently run as a warm-start screen and rejected (see current
  run section above); no further GPU run is active.
- **Checkpoint SHA-256:** epoch1 `a7da1f58…2a65`, epoch2 `3efa1c83…92e5ca`,
  epoch3 `9dcf0d7c…b52e`, epoch4 `e2bc1208…9b74`, best `ad8a7bb7…9f56b`,
  last `d77289e9…3ff51`.
- **Post-run architecture review:** `docs/ARCHITECTURE_REVIEW.md` and
  `docs/MODEL_RESEARCH.md`. Before any further paired GPU training, fix the
  discriminator-gradient contamination and accumulation-tail correctness
  (AR-01 fixed and tested). U-001 was launched as a merged warm-start screen,
  failed, and is closed; separate models remain the default.
- `2026-11-03 05:10 UTC` — Built the production frontend and launched the
  representative patch UAT UI/API on port 8000 (PID 1955, log
  `logs/m2_patch_uat.log`). Health, model SHA, `/models`, and UI returned 200.
  No training or test945 access.
- `2026-11-03 05:30 UTC` — User completed the quick UAT and PID 1955 was stopped.
  User feedback: DAPI→H&E promising but improvable; H&E→DAPI needs substantially
  more work. Inputs were external/schematic OOD, not HEMIT; outputs are
  `data/test/synthetic_{he2dapi,dapi2he}.png`.
- `2026-11-03 05:52 UTC` — **DeepSeek** added the post-UAT model deep-research
  plan `docs/MODEL_IMPROVEMENT_WORKPLAN.md` and synchronized PLAN/TRACKER/
  progress/RESULTS/MODEL_RESEARCH. Reason: the forward bottleneck is nucleus
  instance fidelity, and the audit found no-GPU correctness gaps (OOD UAT
  inputs, missing true-SSIM backend, missing LR scheduler, RGB-DAPI luma,
  object-insensitive selection) that must be closed before a paid experiment.
  No training was launched; quota is exhausted.
- `2026-11-03 06:08 UTC` — **DeepSeek** completed Phase 0 P0.2/no-GPU. Fixed RGB
  DAPI preprocessing to use the blue channel instead of Rec.601 luma and kept
  grayscale parity; added a separate 0.5–99.5 percentile DAPI preview in the UI
  while preserving raw download. Corrected the manifest's stale reverse “luma”
  preprocessing string to `mihc[...,2]`. Same-patch val artifact: raw mean
  6.17/255, p99 26, max 43, window levels 1–29, proving dark≠empty. Tests: 78
  passed, 1 skipped, 4 deselected; real-artifact slow test passed; frontend
  production build passed. No training, Kaggle, test945, or model promotion.
- `2026-11-04 05:44 UTC` — **DeepSeek** reframed the workplan around the actual
  bidirectional USP: one validated H&E↔DAPI workflow, two direction-specific
  generators, independent gates. Reverse moved to Phase 2 ahead of forward
  coverage; a matched shared-architecture test is deferred until both directions
  pass. Added reverse metrics/hallucination gates and a bidirectional release
  gate. Current stage remains Phase 0, P0.2 complete; P0.3 is next. No training
  launched.
- `2026-11-04 06:15 UTC` — **DeepSeek** implemented P0.3 without touching the
  serving venv. Created isolated `~/.venvs/he-dapi-eval` (Python 3.11) pinned by
  `requirements-eval.txt` (`stardist 0.9.2`, `csbdeep 0.8.2`,
  `tensorflow-cpu 2.18.1`, `torch 2.15.0+cpu`). `eval_nuclear.py` now supports
  StarDist DAPI/H&E, split/merge, centroid error/shift, 10 px location F1,
  blank/registration flags, reverse location/saturation/hallucination metrics,
  and source-stratified sampling. Source-stratified val63 (every 10th patch, all
  10 sources): forward IoU F1 0.0728 (CI 0.0573–0.0893), location F1 0.2418,
  count error 26.2%, split/merge 6.1%/9.3%; reverse location F1 0.4815
  (0.4256–0.5355), precision 0.9618, recall 0.3294, median centroid distance
  1.64 px, blank inputs 7/7 passed. Generated
  `docs/review_p0_3_detectors/contact_sheet.png`; manual detector scoring is
  pending because the StarDist H&E model visibly misses nuclei. No training,
  Kaggle, test945, or promotion. Preflight SAFE at 05:49 UTC (C: 27.7 GB free,
  SwapFree 1022 MB); one known corrupt `kaggle_ch2_output` checkpoint warning.
- `2026-11-04 07:10 UTC` — **DeepSeek** completed P0.4 for `train_paired.py`.
  Replaced the missing-kornia L1/cosine SSIM proxy with a local Gaussian-window
  differentiable SSIM that matches skimage in tests and fails closed. Added
  per-epoch `linear_decay`/cosine/constant LR resolution, seeded training,
  config/data/code provenance in checkpoints, `val_history.jsonl`, and
  `selection_shortlist.json` with status `PIXEL_SHORTLIST_NOT_FINAL` (top-k
  pixel shortlist still requires P0.3 object re-rank). 20-step CPU smoke at
  256 px/ngf16/seed7 exited 0; LR decayed 1e-4→0; shortlist had 2 candidates.
  Fast suite 87 passed, 1 skipped, 4 deselected. `--max-steps` no longer writes
  `logs/train_done.flag`. No training/Kaggle/test945/promotion.
- `2026-11-04 13:55 UTC` — **DeepSeek** launched P0.5 candidate re-rank in the
  background, **no training/GPU/test945**. PID `43353`, script
  `/tmp/p0_5_candidates.sh`, runner log `logs/p0_5/runner.log`, status
  `docs/p0_5/status.txt`, per-candidate logs `logs/p0_5/*.log`. All candidates
  use the common val63 protocol at native 1024 (`sample_stride 10`), StarDist
  `2D_versatile_fluo` for forward, StarDist `2D_versatile_he` for reverse,
  bootstrap 2000. Candidate list: forward legacy epoch169/200 (epoch200 complete),
  Stage2.5b best, Stage2.5c epochs 1–4; reverse Stage2.5b epoch20, Stage2.5
  baseline, and corrected ch2-1024. `--allow-unmanifested` records
  `UNMANIFESTED_OR_MISMATCH` rather than failing closed. Preflight SAFE; C:
  23.6 GB free, SwapFree 442 MB, MemAvailable 2273 MB. The 512 protocol is not
  used for candidate comparison because dim 1024-trained outputs triggered a
  StarDist Clipper abort; the P0.3 512 numbers remain the separate baseline.
  Resume/monitor: `bash /tmp/p0_5_candidates.sh` is idempotent (skips completed
  JSONs); inspect `docs/p0_5/status.txt`.
- `2026-11-04 15:29 UTC` — **P0.5 COMPLETE**; runner exited 0. No candidate beats
  the defaults. Forward val63/1024: legacy e200 `0.1328` micro-F1, `0.2710`
  location F1, `0.268` count error, `0.787` density r; e169 `0.1348/0.2767/0.428/
  0.655`; Stage2.5c e3 best location `0.3147` but IoU `0.1153`, count error
  `0.511`; Stage2.5b `0.1018/0.2368/0.380/0.608`. **Keep legacy e200 forward.**
  Reverse: Stage2.5b e20 location F1 `0.5196`, precision `0.9920`, recall
  `0.3584`, median shift `1.50 px`, GT-H&E F1 `0.5716`, counterfactual `7/7`;
  Stage2.5 baseline `0.2961` and ch2 `0.2692`. **Keep Stage2.5b e20 reverse.**
  Artifacts `docs/p0_5/`; 10/10 candidate JSONs.
- `2026-11-04 15:35 UTC` — **P0.6 COMPLETE** for in-domain val63. Script
  `scripts/analyze_p0_6.py`; outputs `docs/p0_6/` (failure maps, atlases,
  8 case PNGs). Forward: 0 dark/blank, 0 registration, 0 merge flags at 0.15,
  1 possible background-invention; low density/H&E intensity drive count error
  (`0.511`/`0.530`). Reverse: 0 displacement >5 px, 0 saturation >=1%, 0 blank,
  0 GT-H&E-invention flag; high density and low H&E intensity are worst
  (location F1 `0.443`/`0.435`). OOD is not scored (only non-HEMIT quick UAT
  exists) and remains a documented gap. Manual adjudication of the atlases is
  still required. Fast suite 87 passed, 1 skipped, 4 deselected. No
  training/GPU/test945/promotion.
- `2026-11-04 15:40 UTC` — Added the Phase 0 human-gate packets:
  `docs/review_p0_3_detectors/scoring_sheet.csv` (48 panel rows) and
  `docs/p0_6/manual_review_sheet.csv` (8 worst-case rows), with short READMEs.
  These are scoring templates only; no scores have been entered. Phase 0 exit
  remains blocked on human adjudication and the OOD decision.
- `2026-11-04 16:15 UTC` — **Operational note:** `logs/train_done.flag` is a
  live cron guard, not scratch state. Deleting it makes `logs/boot_launch.sh`
  relaunch `train_paired` on the next 5-minute tick. At 07:10 and 16:15 this
  caused a no-op resume from epoch200 (`start_epoch=200`, `epochs=200`, zero
  epochs); it re-saved `generator_last.pt` with the **same** manifest SHA
  `849697d7…` and recreated the flag. No weights changed, no GPU. Leave the flag
  in place while the run is finished; its content is authoritative.
