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
  `e8822ea6ecf4f6e3bb23c9cdd693c9f0c8c3d6094114e3d8be97acdc2211c18b`
  (538 files, 17.1 MB, `src/` + `configs/`; no `__pycache__`; includes the
  safe H&E segmenter used by the prior builder).
- **Runner:** `scripts/kaggle/train_softprior_512.py` — SHA256
  `0271671f4497dc0cead5a7669bce0d632542af4b52406c0762b6b1615cd6ddca`.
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
