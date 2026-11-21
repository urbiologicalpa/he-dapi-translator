# SP1 / M1 launch contract — soft H&E-nuclei prior as an input channel

Date: 2026-11-17. Research use only; no test945; no production action.
Status: **PRE-REGISTERED, SMOKE-TESTED, NOT LAUNCHED.** No GPU run, Kaggle push,
or commit. Awaiting H3.

## Pre-registration block

- **Hypothesis:** a soft H&E-nuclei prior supplied as a fourth generator input
  channel improves instance fidelity more than loss-only prior distillation
  (A2/F1), because the generator gets the object location directly instead of
  inferring it from RGB.
- **One variable vs F1:** only the source representation changes — H&E RGB (3ch)
  becomes H&E RGB + registered prior (4ch). Losses (prior10 + instance5),
  weights, augmentation, seed, resolution, and the 16-epoch cosine 2e-5 -> 0
  schedule are held fixed.
- **Config:** `configs/hemit_dapi_softprior_512.yaml` — SHA256
  `cd78afe83d5a637aa933f82310504d2d10e1e745ee85362e3327e77e6b102bb9`.
- **Code bundle (staged, not pushed):** `.tmp_kaggle_code_softprior/code_bundle.zip`
  for `bikasash/he-dapi-code-softprior` — SHA256
  `e6b694d5653e116cdfa50185f6bd86e1d64cbb050581a3612912c5b9f6b1a0ad`
  (65 files, 209 KB, `src/` + `configs/`; no `__pycache__` or
  `node_modules`; includes the safe H&E segmenter).
- **Runner:** `scripts/kaggle/train_softprior_512.py` — SHA256
  `56a968aa4ef8f6eb13dbe52e91e030d3b4408181e4dd93b92a579c37e255e395`.
- **Kernel metadata:** `scripts/kaggle/he-dapi-softprior-512.metadata.json` —
  SHA256 `0b5aedac9df8a454ec64354394f57829d85e9fddb679d1b2d86acb657d981b20`.
- **Data:** `hemit_train_registered_512.h5` (3591 rows, SHA256
  `f78d9a2f2bd609980d6edc721c39d40c5e92bf5700f96da50ccae88223c9bc61`);
  `hemit_val_registered_512.h5` (630 rows, SHA256
  `2f339c4cf2d17d3bd349492acd6bbd719a353a293191f15e93cd341cf762443a`);
  the two registered `he_nuclei` priors must be 1:1 with these rows and their
  SHA256s are recorded at build completion; dataset H5 row counts are asserted
  by the loader. Val prior built and verified 2026-11-18: 630/630 non-empty,
  SHA256 `b918c7052ccc9aa22bbbba0178a1248055aad9f1b5f1360add5bfe8252df4399`.
  Train prior complete: 3591 rows, 98.08% non-empty (69 blank rows), 0 failed,
  SHA256 `1e7ff194f5580d5bfec2f92f524742f9ad3eb65c456b08531eb5fd1346e8a53b`.
  Prior detector: StarDist `2D_versatile_he`, `prob_thresh=0.05`, binary 0/255
  masks from the 512 center crop (the loader divides by 255 and maps to
  [-1,1]); blank/near-saturated H&E rows short-circuit to an empty mask.
- **Seed:** `resources/models/checkpoints/he2dapi/checkpoint_epoch200.pt`
  (SHA256 `6789d7d244cc6ac93dffd98a30ed2c17498aa7ee6081560dedac5173b44042aa`).
  First conv expanded 3->4: RGB filters copied, prior filter `zero` per
  `training.seed_expand_init`. Logged as `warm_start_not_exact_control`;
  `require_exact_seed: false`.
- **Gate v2 reference:** `docs/research/CONTROL_MATRIX.md`,
  `docs/M0_CONTROL_MATRIX_LAUNCH.md`, and `docs/STAGE_3_BLUEPRINT.md` §1.4
  (val63/1024, StarDist fluo, bootstrap 2000). micro F1 >= **0.3256**
  (1.25 x legacy-on-registered 0.2605) with CI excluding no gain; count error
  <= 0.30; density r >= 0.90; split/merge not worse than legacy; mean p99 <= 80;
  hard Dice not >0.02 below control; L1 <=5% worse; true SSIM <=0.01 worse.
  Miss any item -> `DO_NOT_PROMOTE`; thresholds are not moved after seeing
  results.
  **Amendment 2026-11-18:** the earlier 0.166 line was derived from the
  misregistered legacy 0.1328. M0 froze gate v2 at 0.3256 before M1 launch;
  applying it is stricter, not looser.
- **Budget:** <= 3 T4h, one GPU job at a time; expected ~2 T4h.
- **Stop rules:** crash-guard preflight SAFE before launch; stop on OOM/NaN; stop
  if val object proxy is flat for 3 epochs or mean p99 > 80; stop at e16;
  keep per-epoch checkpoints; no blind extension.
- **No test945** for any part of this experiment.
- **Local smoke (2026-11-18, CPU only, not a result):** 1 epoch / 1 step with
  the real registered train + both priors, seed expansion, and 2 val crops
  passed. Log: `[INPUT] ... 4 channels; D in_ch 5`, `[INIT]
  warm_start_not_exact_control`, val L1 0.0135 / SSIM 0.8194 (n=2). Smoke
  checkpoint in `/tmp/opencode/sp1_smoke` (not for promotion). Seed code hash
  `31400c868c5c5b44f0cce27989721469220af8ef`; config hash `cd78afe83d5a`.

## Deferred / blockers before launch

- **Local mean/variance regularizer deferred.** No existing bounded local
  second-order loss is implemented; `local_mean_var_weight: 0.0` and
  `local_mean_var_status: deferred_no_existing_bounded_loss` are recorded in the
  config. Do not invent one during this arm.
- **Registered prior artifacts.** `hemit_train_registered_he_nuclei_512.h5` and
  `hemit_val_registered_he_nuclei_512.h5` must be built and 1:1 row-checked
  (3591 train / 630 val) before launch. The existing `hemit-he-nuclei-512`
  dataset is unregistered (3717 rows) and must not be mixed with registered H5.
- **Soft map.** The current prior builder emits thresholded masks (0/255); the
  loader accepts continuous `[0,1]` maps unchanged. If a continuous soft artifact
  is required, rebuild it with the same frozen detector and record its SHA.
- **Kaggle datasets/kernel are not pushed.** Metadata names planned sources; the
  code bundle and registered data datasets must exist before any push.

## Inference caveat

Training now consumes 4 channels. Deployment/inference still receives 3-channel
H&E, so the prior must be computed on the fly by the same frozen StarDist
detector and preprocessing (threshold, center crop, normalization) used to build
the training prior. This adds the `stardist`/`tensorflow` (or Cellpose)
dependency to inference and must be gated with a clear error/abstention if the
detector is unavailable. A 3-channel-only model remains the default; this arm
does not change default behavior.

## RESULT — 2026-11-18 (COMPLETE, DO_NOT_PROMOTE)

- Kernel `bikasash/he-dapi-softprior-512` v1: 16/16 epochs, COMPLETE at
  11:39:17Z; stream time 7475 s = **2.08 T4h** of the 3 T4h cap.
- Best pixel checkpoint e14 (score 0.0502), but all 16 checkpoints were object
  re-ranked as required.
- **Best object checkpoint e1:** micro F1 **0.3089** (+18.6% vs legacy 0.2605),
  count error **0.4340**, density r **0.7865**, split 0.0730, merge 0.0625,
  p99 36.56, blank 0. SHA
  `a6e1fc074a2ef7d5f405a5637634e9f57f9a7317c41f397a19480de7ec7bd2f3`.
- **Gate v2 FAIL:** F1 < 0.3256, density < 0.90, count > 0.30, split > 0.0640.
  Every one of the 16 epochs fails count (best 0.4340) and density (best
  0.7865), so no checkpoint from this run can pass. **DO_NOT_PROMOTE**; legacy
  remains the control.
- **Evaluator correction:** the 512 prior is a center crop of the 1024 field
  (corr 0.97 at offset 256,256), not a downscale. The first pass upscaled the
  prior and was discarded. `eval_nuclear --he-nuclei-h5` now center-pads a
  smaller prior, and all 16 epochs were rerun.
- Artifacts: `docs/research/M1_SOFTPRIOR_RESULT.md`,
  `docs/research/m1/sp1_e{1..16}_object_val1024.json`, `logs/m1/`, output pull
  `/home/bikash/kaggle_softprior_output`.
- No extension, no new GPU arm, no test945, no promotion/public claim, no
  commit.

### Post-hoc full-field prior sensitivity

The pre-registered 512 prior covers only the center of a 1024 field. A
full-field 1024 prior was computed for the 63 evaluated patches with the same
frozen detector (`data/processed/hemit_val_registered_he_nuclei_1024_eval63.h5`,
SHA `0f44524c74dbf88d5c0db65aab0d5285b05d1d21e9003f2cb0e6d33758d7b6eb`) and
used without changing any threshold.

**CORRECTION 2026-11-19:** the original first-63 run was invalid (56/63 blank
priors). Correct protocol is `--h5 hemit_val_registered_1024.h5 --num 630
--sample-stride 10 --patch-size 1024`. Corrected e1: F1 **0.3587**, density
**0.9161**, count **0.3695**, split **0.0714**, merge **0.0665**, p99 47.63,
blank 0. F1/density pass; count, split and merge fail. The old
0.3480/0.4830/0.0789 values are superseded. See
`docs/research/M2_CAL_RESULT.md`. Verdict remains **DO_NOT_PROMOTE**.

