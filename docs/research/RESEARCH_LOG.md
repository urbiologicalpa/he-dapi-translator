# Research log — data vs training bottleneck

All timestamps UTC. No GPU, no training, no `test945` access.

## 2026-11-14 13:20 — scope

- Question: is the forward H&E→DAPI bottleneck data (labels/alignment/coverage) or
  model/training (capacity/objective/schedule)?
- Constraints: zero-GPU audit first; no claims without a measurement or citation;
  preserve `test945`; do not promote.
- Prior state read: `docs/LIVE_STATE.md`, `docs/progress.json`,
  `docs/TRACKER.md`, `docs/f1_schedule16/*`, `docs/p0_6/*`,
  `docs/p0_5/*per_image.jsonl`.

## 2026-11-14 13:35 — H5 and provenance inspection

- `hemit_train_512.h5`: 3,717 pairs; 59 source groups; 63 patches/group.
- `hemit_val_512.h5`: 630 pairs; 10 groups.
- `hemit_test_512.h5`: 945 pairs; 15 groups; groups disjoint from train/val.
- `hemit_*_1024.h5`: `dapi` dataset is **not** the blue DAPI channel
  (mean ~0.0004, max 4 on train index 0), while `mihc[...,2]` has the real DAPI
  (mean ~7.8). The corrected loader reads `mihc[...,2]`.
- `hemit_*_512.h5`: `dapi=mihc[...,2]` and `dapi_channel=2`; correct.
- Artifact: inspection notes in this log; no data changed.

## 2026-11-14 13:45 — 512 registration scan (hematoxylin proxy)

Command shape:

```bash
.venv/bin/python - <<'PY'
# 120 random patches per split; rgb2hed H channel; phase_cross_correlation
# on distance transforms; NCC before/after shift
PY
```

Result:

| Split | Median shift | >2 px | >5 px | NCC 0→shift |
|---|---:|---:|---:|---:|
| train | 0.10 px | 16.7% | 15.0% | 0.737→0.735 |
| val | 7.41 px | 94.2% | 73.3% | 0.518→0.604 |

Artifact: `artifacts/audit_512_hed.json`
SHA-256 `80b61ec2eea76920795ce128856a5ac83f5d9260ebeb997bbb861087d88cc4bd`.

## 2026-11-14 13:55 — high-pass NCC confirmation

Same 120 patches/split, H&E H channel vs DAPI, high-pass + z-score, NCC at zero
and after the estimated shift.

| Split | Median shift | >2 px | >5 px | NCC 0 | NCC shift | Gain |
|---|---:|---:|---:|---:|---:|---:|
| train | 0.20 px | 16.7% | 15.0% | 0.917 | 0.922 | 0.003 |
| val | 7.85 px | 93.3% | 73.3% | 0.326 | 0.651 | 0.278 |

97.5% of val patches gained >0.02 NCC from the shift; 15.8% of train patches did.
Artifact: `artifacts/audit_512_ncc.json`
SHA-256 `11327491143b4ccc3cb67c0df355af5b7da4aac5add905f5faf3d5217f876573`.

## 2026-11-14 14:00 — raw 1024 TIFF confirmation

Loaded the original `input/*.tif` and `label/*.tif` pairs directly (not H5).
60 random pairs/split.

| Split | Median shift | >2 px | NCC 0 | NCC shift | Groups |
|---|---:|---:|---:|---:|---:|
| train | 0.20 px | 20% | 0.924 | 0.926 | 41 |
| val | 8.32 px | 90% | 0.291 | 0.576 | 10 |
| test | 0.10 px | 1.7% | 0.929 | 0.931 | 15 |

Val group medians: 1.35–12.69 px, direction consistent within group. Test is
aligned. This rules out a 512-packer-only bug.

## 2026-11-14 14:03 — train group audit (300 patches)

| Metric | Value |
|---|---:|
| Median shift | 0.20 px |
| >2 px | 18.0% |
| >5 px | 17.3% |
| >20 px | 2.3% |
| Groups with median >2 px | 12 / 59 |

Artifact: `artifacts/train_registration_300.json`
SHA-256 `d764d5e7700d2fd1b49f5a6ccbd07ae1c71c1e1c5807345a17ec7c56c75a776b`.

Bad groups:

- **Irrecoverable / gross mispairing:** `[15769,56500]` median ~209 px,
  post-shift NCC 0.04; `[15379,58805]` median ~255 px, post-shift NCC -0.02.
- **Translation-recoverable:** `[15769,55345]` 21.6 px; `[12152,57535]` 17.5 px;
  `[15955,51262]` 16.5 px; `[14098,52657]` 11.8 px;
  `[15995,49963]` 11.7 px; `[13215,61369]` 14.6 px; `[12449,56334]` 9.8 px;
  `[14181,60117]` 8.4 px; `[15808,52604]` 5.8 px; `[12483,53864]` 5.9 px.
  Post-shift NCC 0.40–0.64.

Artifact: `artifacts/train_bad_groups.json`
SHA-256 `3814a1f48a37b8b0216a2c740e97731041d8272ea119c709c7f3daf3c134f9a1`.

## 2026-11-14 14:06 — paired model experiment, 512/Otsu

Checkpoint: `he2dapi_f1_schedule16_512/checkpoint_epoch12.pt`.
63 val patches (`stride=10`). Prediction unchanged; GT DAPI shifted by the
independent estimate.

| | Baseline | Corrected GT | Relative |
|---|---:|---:|---:|
| Micro F1 | 0.0479 | 0.0687 | +43.5% |
| Precision | 0.0594 | 0.0840 | |
| Recall | 0.0401 | 0.0582 | |
| Count error | 0.3261 | 0.3075 | |
| Split rate | 0.0281 | 0.0311 | |
| Merge rate | 0.0823 | 0.0848 | |

Artifact: `artifacts/paired_e12_512_otsu.json`
SHA-256 `94105427c713b091b3260cb870c8fd56d0a3ea51205093158cdf4dfa6ef0b60b`.

## 2026-11-14 14:09 — paired model experiment, 1024/Otsu

Same checkpoint; 32 val patches (`stride=20`) at 1024.

| | Baseline | Corrected GT | Relative |
|---|---:|---:|---:|
| Micro F1 | 0.1122 | **0.2031** | **+81.0%** |
| Precision | 0.1092 | 0.1960 | |
| Recall | 0.1154 | 0.2108 | |
| Count error | 0.0573 | 0.0752 | |
| Split rate | 0.0939 | 0.0981 | |
| Merge rate | 0.0957 | 0.1012 | |

Corrected F1 crosses the 0.166 gate on this Otsu subset. **Not a gate pass**:
the reported 0.155 uses StarDist fluo, which is not installed locally. The valid
claim is the paired delta on the same detector.

Artifact: `artifacts/paired_e12_1024_otsu.json`
SHA-256 `e7fb5e09bc0530ceb2c49de4406e36afdc4b484227a7d0cd30ab4bf67df12ae4`.

## 2026-11-14 14:10 — training dynamics and published baseline

- F1 schedule 16: train L1 0.0162→0.0127; val L1 0.0273→0.0279 (best 0.0259 e2);
  val SSIM best 0.7701 e5, 0.7425 e16; G loss 22.45→16.72; D loss 0.623→0.554.
- Train improves while val plateaus after e5 → generalization gap.
- Pixel best e5 vs object best e12 → selection mismatch.
- HEMIT U-Net baseline (arXiv:2403.18501, Table 2): DAPI SSIM 0.791,
  Pearson 0.659, PSNR 27.929. Our Stage 2.5b forward: SSIM 0.7771,
  Pearson 0.5851, PSNR 28.86, Dice 0.2018. Comparable SSIM/PSNR, lower Pearson.

## 2026-11-14 14:10 — literature check

Queries and sources:

- `HEMIT H&E to DAPI virtual staining arXiv 2403.18501 SSIM Pearson baseline`
  → https://arxiv.org/abs/2403.18501 ; https://github.com/BianChang/HEMIT-DATASET
- `misregistration paired image translation virtual staining H&E DAPI registration error`
  → https://www.nature.com/articles/s41467-026-71038-2 ;
    https://doi.org/10.34133/2020/9647163
- `label noise image-to-image translation paired microscopy registration deep learning`
  → https://arxiv.org/abs/2303.06193 ;
    https://papers.neurips.cc/paper_files/paper/2021/file/0f2818101a7ac4b96ceeba38de4b934c-Paper.pdf ;
    https://www.nature.com/articles/s41467-023-40218-9

Key external facts used:

- HEMIT is described as cellular-level aligned from the **same tissue section**
  (not consecutive sections), so the val offset is anomalous.
- Published HEMIT U-Net baseline is a controlled same-dataset reference:
  DAPI SSIM 0.791 / Pearson 0.659 / PSNR 27.929.
- Misalignment is a known first-order failure mode in paired virtual staining;
  explicit registration is standard.

## 2026-11-14 14:11 — decision

- **Do not launch M1 soft-prior yet.**
- Build registered train/val H5 (drop the 2 corrupt train groups; correct the 10
  recoverable train groups; correct all 10 val groups).
- Re-run the same checkpoints on registered val with the same StarDist protocol.
- If the gate passes with unchanged predictions, the prior failure was a
  measurement failure. If not, proceed to M2/M1 with a clean baseline.
- `test945` stays untouched.

## Reproduction and audit tooling

- `src/research/registration.py`
  SHA-256 `197cd5d2195a3abccc549a556271a336772a2798ad44057b2bd91f8726624e10`
- `scripts/research/audit_registration.py`
  SHA-256 `c5c598d40be1d454230ccd0514bc03fbd3e371774e10cc53aeceb9d7c7df1d29`
- `tests/test_registration_audit.py`
  SHA-256 `557052edc792b7d7df5477f2b8f989e291d1cd80352bea45e2e95d78b6e96c6f`
- Tests: `5 passed` (`.venv/bin/python -m pytest tests/test_registration_audit.py -q`).
  Full fast suite under the repo's 2500 MB address-space cap: **110 passed, 1
  skipped, 6 failed**; all 6 failures are torch `could not create a primitive` /
  `DefaultCPUAllocator` under `ulimit -v`, and a failing test passes when run
  without the cap. Not caused by this audit code.
- CLI smoke: `--split val --num 20 --stride 10` reproduced val median 7.59 px,
  NCC 0.316→0.476, 100% >2 px on the two sampled patches.
- Report: `docs/research/DATA_VS_TRAINING_BOTTLENECK.md`
  SHA-256 `75c1761c1ad976da137a8213aff89605524e522780b96fd29713a07815a2d6e3`

## 2026-11-14 16:05 — per-patch registration + registered-val re-eval

- Group-median registration left residual shift (val 512 median 3.46 px; 1024
  median 2.21 px) because per-patch shifts vary within a group.
- Added `--shift-mode per_patch` to `scripts/data/register_hemit_h5.py`:
  measure each patch; adopt its shift only if NCC gain ≥0.02 and magnitude
  ≤64 px; otherwise keep the group median. Chosen shifts are logged per patch
  to `<out>.shifts.jsonl`; manifest records mode/stats.
- Rebuilt registered H5s:
  - val 512 sha256 `1718863ed52357b020056b7bbb061b50fd6a3d95f687a83bdea82a5518a27d56`
  - val 1024 sha256 `2f339c4cf2d17d3bd349492acd6bbd719a353a293191f15e93cd341cf762443a`
  - train 512 sha256 `f78d9a2f2bd609980d6edc721c39d40c5e92bf5700f96da50ccae88223c9bc61`
    (3717 source, 3591 selected, 126 dropped = 2 corrupt groups)
- Registered-val residual audits:
  - 512: median 0.20 px, p90 0.34, 7.1% >2 px, 4.8% >5 px; NCC 0.605→0.610.
  - 1024: median 0.20 px, p90 0.59, 4.8% >2 px, 0% >5 px; NCC 0.525→0.530.
  - Remaining low-NCC patches are blank/edge cases; group-level residual is gone.
- Object re-eval, same `checkpoint_epoch12.pt`, Otsu, 63 patches at 1024:
  - original val: F1 0.1117, density 0.9202, count 0.2429, split 0.0921,
    merge 0.0917, p99 39.35.
  - registered val: F1 **0.2008**, density **0.9209**, count **0.2584**,
    split 0.0941, merge 0.0939, p99 39.35.
  - F1 +79.7% with unchanged predictions; split/merge unchanged.
- Stage 2.5b registered val 1024 Otsu: F1 0.1193, density 0.9002, count 0.4297
  → e12 remains the best forward candidate. 512 registered e12: F1 0.0689,
  density −0.116, count 32.5 → 512 inference unusable.
- **Interpretation:** the val registration bug accounts for most of the
  reported object-gate failure. e12 now clears F1/density/count on the Otsu
  proxy, but split/merge still exceed gate; StarDist is the reported protocol
  and is not installed locally. Do not call this a gate pass yet.
- **Kaggle:** pushed `bikasash/he-dapi-eval-registered-val-e12` at 15:58 UTC
  (T4, internet). It rebuilds the registered H5 from the original 1024 H5 +
  `hemit_val_registered_1024.shifts.jsonl`, then runs e12 with StarDist fluo.
  Status at 16:05 UTC: QUEUED.
- Train registered 512 spot-check (`--num 300 --stride 12`, n=25): median shift
  0.20 px, p90 0.28, 0% >2 px, NCC 0.922→0.922. The 2 corrupt groups are gone.

## 2026-11-14 16:55 — StarDist re-eval on registered val (COMPLETE)

- Kernel `bikasash/he-dapi-eval-registered-val-e12` v3, CPU, TF 2.22,
  StarDist `2D_versatile_fluo`, same `checkpoint_epoch12.pt`, 63 patches
  (`--num 630 --sample-stride 10`, patch 1024). It rebuilt the registered H5
  from the original 1024 H5 + `hemit_val_registered_1024.shifts.jsonl`, so the
  eval H5 hash is `05f30931...` (Kaggle build), not the local artifact hash.
- Original val (same checkpoint/detector/patches), from
  `docs/f1_schedule16/forward_e12_val63_1024.json`:
  - micro F1 0.1550; density 0.8720; count error 0.2706; split 0.0969;
    merge 0.0922; p99 39.35.
- Registered val:
  - micro F1 **0.3011** (+94.3%); mean F1 0.2893; density 0.8706;
    count error 0.3164; split 0.0776; merge 0.0802; p99 39.35.
- Gate read (proxy only, not AR-09): F1 PASS, p99 PASS; density FAIL,
  count FAIL, split FAIL, merge FAIL. Failures are close (density −0.029,
  count +0.016, split +0.004, merge +0.004).
- Artifacts: `docs/research/artifacts/e12_registered_val1024_stardist.json`
  sha256 `6d384e7c2937c2b8f42e7070d8b55ef43215f3e8d77d2799253e556c501d5493`;
  per-image JSONL sha256 `1c0641ce5f920bad0fe244f9573cda635a74bcda4ddd479d63cf189639d1ecb3`.
- **Decision:** data repair is validated as the dominant first-order fix. The
  remaining gate gap is small and object-level (overprediction and boundary
  quality), so model refinement (M2/M1) now has a clean baseline. No promote;
  test945 untouched; human pathologist review still required.

## 2026-11-17 — M1 registered H&E nuclei prior: build contract (S1-003)

- **Problem:** `data/processed/hemit_train_he_nuclei_512.h5` has 3717 rows and
  attr `source=data/processed/hemit_train_1024.h5` (unregistered). The registered
  train H5 has 3591 rows (2 corrupt groups dropped, 12 corrected), so the old
  prior is not row-aligned. Using it in M1 would pair H&E with the wrong prior
  and the wrong DAPI target, so any M1 result would be silently invalid.
- **Required artifact:** `data/processed/hemit_train_registered_he_nuclei_512.h5`,
  built from H&E `mihc[...,0:3]` in `hemit_train_registered_512.h5` with frozen
  StarDist `2D_versatile_he` @ `prob_thresh=0.05` and a 1:1 row assertion (3591).
- **Exact command:** `bash scripts/data/build_registered_he_prior.sh`
  (preflight, resume from `.progress`, manifest under `docs/research/artifacts/`,
  then verify-only). Direct builder form:
  `PYTHONPATH=. .venv/bin/python -m scripts.data.make_he_nuclei_masks --src data/processed/hemit_train_registered_512.h5 --out data/processed/hemit_train_registered_he_nuclei_512.h5 --patch 512 --prob-thresh 0.05 --expected-rows 3591 --manifest-out docs/research/artifacts/hemit_train_registered_he_nuclei_512.manifest.json`
- **Verify-only:** add `--verify-only`; it does not import StarDist/TF and fails
  closed on row/shape mismatch or zero non-empty masks.
- **Status:** contract + wrapper + CPU tests landed; build not run locally
  (`tensorflow`/`stardist`/`csbdeep` not installed in the repo venv). StarDist
  build is deferred to the eval venv or Kaggle after preflight. The unregistered
  prior stays quarantined and must not be used in M1.

## 2026-11-17 — M0 control matrix COMPLETE (matched protocol)

- Ran legacy e200, F1 e12, and Stage 2.5b e17 locally on CPU (`~/.venvs/he-dapi-eval`,
  StarDist `2D_versatile_fluo`, registered val1024, 63 patches, bootstrap 2000).
  No GPU, no Kaggle, no test945.
- Micro F1: legacy **0.2605**, F1 e12 **0.3011**, 2.5b e17 **0.1863**.
  Gate v2 target = 1.25 x legacy = **0.3256**. Both experimental models miss it.
- e12 vs legacy on the matched protocol: F1 +15.6%, location F1 +19.6%, density
  +10.1% relative (0.8706 < 0.90), count error 0.3164 vs 0.2951 (worse),
  split 0.0776 vs 0.0640 (worse), merge 0.0802 vs 0.0627 (worse).
- The earlier "+94.3%" was e12-on-registered vs e12-on-misregistered, not vs
  legacy. Registration remains the first-order fix; object separation/count
  calibration is the remaining gap.
- Verdict: **DO_NOT_PROMOTE** for e12 and 2.5b; legacy remains control/default.
- Artifacts: `docs/research/CONTROL_MATRIX.md`,
  `docs/research/control_matrix/*.json`, `SUMMARY.txt` (SHA `f473dd03…`).
  Gate v2 SHA `15497d67…` unchanged.
