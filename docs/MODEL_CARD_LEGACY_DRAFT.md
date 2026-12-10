# Legacy control model card — DRAFT, facts only

Status: **DRAFT — INTERNAL — RESEARCH-USE ONLY — DO_NOT_PROMOTE — H5 PENDING**
Task: **S3-019** (claims-docs-officer)
Revision: **2026-12-02 UTC**
Supersedes: the 2026-11-30 revision
(`c22add41006cd2b2ae0c51493fb6d13df83285f0c233df7197db49bd90aa4b19`). The
S3-027 addendum (`docs/MODEL_CARD_LEGACY_ADDENDUM.md`) cites that prior revision;
this revision updates provenance and adds the arm table but changes no result,
gate, claim, or status.

Scope: the legacy forward H&E→DAPI control, the companion reverse artifact
resolved by the same manifest, the four registered training arms (M1, M2-CAL,
M2b-SEP, M2c-COUNT), their recorded validation measurements, and recorded
limitations. No gate, claim, protocol, result, or model status changes.

Evidence IDs resolve to full artifact paths and SHA-256 values in §11. Every
performance table and performance statement below cites its source. Values were
recomputed from the named aggregate JSON on 2026-12-02; the result files were
read only.

## 1. Required status

- **Release status: `DO_NOT_PROMOTE`.** No model in this card is promoted,
  released, or approved for public use.
- **The legacy 512 H&E→DAPI epoch-200 model remains the control/default.**
  Default means the manifest-resolved comparison reference, not a gate-v2 pass
  or release approval [MF, CM].
- **M1, M2-CAL, M2b-SEP, and M2c-COUNT are `DO_NOT_PROMOTE`** [A1–A4].
- The legacy control is recorded as not gate-v2 compliant: its registered
  val1024 micro F1 and density correlation miss the frozen thresholds [CM, M0].
- H4 and H5 are pending; this card contains no `test945` measurement and no
  promotion or release decision [T].
- `docs/CLAIMS.md` is unchanged. C0, C1, C3, C4, C5, and C6 remain PARTIAL;
  C2 is SUPPORTED; this card adds no claim [G].
- Outputs are synthetic research artifacts. Reverse output is an H&E-like
  visualization, not recovered ground truth.

## 2. Forward model identity

Source for this table: `resources/models/manifest.json` [MF], with architecture
and recorded loss context from `docs/MODEL_CARD.md` [MC] and the registered
val1024 object artifact [M0].

| Field | Recorded value |
|---|---|
| Model ID | `he2dapi-unet-legacy512-epoch200` |
| Direction | H&E RGB → DAPI grayscale |
| Revision | `epoch200` |
| Architecture | U-Net, 3→1, `ngf=64`; PatchGAN discriminator (`ndf=64`, 3 layers) |
| Manifest checkpoint | `resources/models/checkpoints/he2dapi/generator_last.pt` |
| Manifest checkpoint SHA-256 | `849697d73e9315a558d5963d1fa256e79fdaeefd1eb541017a1f196596f8891a` |
| Object-eval checkpoint | `resources/models/checkpoints/he2dapi/checkpoint_epoch200.pt` |
| Object-eval checkpoint SHA-256 | `6789d7d244cc6ac93dffd98a30ed2c17498aa7ee6081560dedac5173b44042aa` |
| Patch/training resolution | 512 px / 512 px |
| Input preprocessing | RGB uint8, `/127.5 − 1` |
| Target | `mihc[...,2]` (DAPI blue channel) |
| Manifest quality status | `research-alpha forward default; 1024 val50 Dice 0.4315, FID 129.99` (verbatim; not reused here as an evaluated result) |
| Framework | PyTorch |
| Recorded losses | GAN + L1 + SSIM + optional DISTS + nuclei Dice |

### Checkpoint-container identity

The manifest default `generator_last.pt` and the object-evaluation checkpoint
`checkpoint_epoch200.pt` are different serialized containers with different
file hashes. `docs/progress.json` records that the published HF
`he2dapi_unet_epoch200.pt` has generator tensors matching both
`generator_last.pt` and `checkpoint_epoch200.pt["G"]` (46/46) [PR]. Metric
sections name the exact checkpoint used; neither file hash is silently
substituted for the other.

### Stale metadata caveat

Several M1–M2c result JSONs carry `model_id: he2dapi-unet-legacy512-epoch200`,
`revision: epoch200`, and the legacy `quality_status` string even though the
evaluated file is a different checkpoint. This is inherited/stale metadata.
Model identity must be taken from `checkpoint` + `checkpoint_sha256`, not from
`model_id`, `revision`, or `quality_status`.

## 3. Companion reverse artifact

This is a separate manifest entry, not the forward control. Source for identity:
`resources/models/manifest.json` [MF] and `docs/m2_dapi2he_val630.json` [RV].

| Field | Recorded value |
|---|---|
| Model ID | `dapi2he-unet-stage25b-epoch20` |
| Direction | DAPI → H&E-like visualization |
| Revision | `epoch20` |
| Architecture | U-Net, `ngf=64` |
| Checkpoint | `resources/models/checkpoints/dapi2he/generator_epoch20.pt` |
| Checkpoint SHA-256 | `8d275c83bef894f431ade2c149dc43473c6dd9d2548c2eb4b1268a7f7dff802c` |
| Patch/eval resolution | 512 px (manifest `patch_size`; val630 JSON resolution 512) |
| Target | H&E-like visualization, not ground truth |
| Manifest quality status | `experimental; 512 val50 SSIM 0.5131, PSNR 15.89; blinded review pending` (verbatim; not reused here as an evaluated result) |

The manifest's “blinded review pending” text is a status, not reader evidence.
The review protocol remains DRAFT, with OSF pre-registration unsubmitted and
sign-offs empty [R]; the readiness plan records 0 readers contacted and 0
enrolled [V].

## 4. Data: source HEMIT and registered artifacts

Sources: `docs/DATA.md` [D], `docs/CHANNEL_AUDIT.md` [CA], the registration
manifests [REG], and the prior manifests [PRIOR]. The object measurements in
§6 use the registered val1024 H5. The supplementary val630 pixel measurements
in §8.1 and §8.3 use the source val512 H5, as labeled there. §7 is run metadata,
not a measurement.

| Item | Recorded value |
|---|---|
| Dataset | HEMIT same-slide paired H&E and mIHC patches |
| License | CC BY 4.0 |
| Source corpus | 5,292 pairs total |
| Source split | train 3,717 / validation 630 / test 945 |
| Native patch size | 1024 × 1024 |
| Label channels | `ch0` panCK (red), `ch1` CD3 (green), `ch2` DAPI (blue) |
| DAPI extraction | `mihc[...,2]`, not Rec.601 luma |
| Pairing assumption | aligned H&E/mIHC patches |

### Data artifacts used by the arms and pixel checks

| Artifact | Rows / selection | SHA-256 |
|---|---|---|
| `hemit_train_registered_512.h5` | 3,591 selected of 3,717 source rows; 126 dropped | `f78d9a2f2bd609980d6edc721c39d40c5e92bf5700f96da50ccae88223c9bc61` |
| Source `hemit_train_512.h5` | 3,717 rows | `6ac3f697e7cd447861978205416265879e8823e5d17d3372a5e1b2c9f884fe8c` |
| `hemit_val_registered_1024.h5` | 630 of 630 rows | `2f339c4cf2d17d3bd349492acd6bbd719a353a293191f15e93cd341cf762443a` |
| `hemit_val_registered_512.h5` | 630 of 630 rows | `1718863ed52357b020056b7bbb061b50fd6a3d95f687a83bdea82a5518a27d56` |
| Source `hemit_val_512.h5` (used by the val630 pixel JSONs, §8) | 630 rows | `b2b7a382890a66c5e85f5a012d50b02850af14e6ea77c21346e697259ba8d201` |
| `hemit_train_registered_he_nuclei_512.h5` | 3,591 rows; 3,522 non-empty (98.08%) | `1e7ff194f5580d5bfec2f92f524742f9ad3eb65c456b08531eb5fd1346e8a53b` |
| `hemit_val_registered_he_nuclei_512.h5` | 630 rows; 630 non-empty (100%) | `b918c7052ccc9aa22bbbba0178a1248055aad9f1b5f1360add5bfe8252df4399` |
| `hemit_val_registered_he_nuclei_1024_eval63.h5` | 630 rows; 63 populated at indices 0,10,…,620 | `0f44524c74dbf88d5c0db65aab0d5285b05d1d21e9003f2cb0e6d33758d7b6eb` |

The registered arms and the object evaluation use the corrected alignment; the
supplementary val630 pixel checks in §8.1/§8.3 use the source val512 and are
labeled as such. The source corpus counts remain the original HEMIT split. The
945-row test split is not used by any measurement in this draft and no test945
claims are made.

**Legacy training provenance:** the legacy checkpoint predates the registered
rebuild. Its exact training H5 file and SHA are `UNKNOWN — not recorded in the
reviewed artifacts`. The source configs record the source split
`[3,717 / 630 / 945]`; this draft does not claim the legacy model trained on the
registered train file.

## 5. Object-evaluation protocol and frozen gate v2

Sources: gate definition [GT], gate pointer [GP], control report [CM], and the
immutable legacy object artifact [M0].

| Protocol item | Recorded value |
|---|---|
| Split | registered val1024 |
| Evaluated patches | 63, selected with `--num 630 --sample-stride 10 --patch-size 1024` |
| Data | `data/processed/hemit_val_registered_1024.h5` |
| Data SHA-256 | `2f339c4cf2d17d3bd349492acd6bbd719a353a293191f15e93cd341cf762443a` |
| Detector | StarDist `2D_versatile_fluo`; stardist 0.9.2 / csbdeep 0.8.2 / TensorFlow 2.18.1 |
| Matching | one-to-one Hungarian assignment, IoU ≥ 0.5 |
| Bootstrap | 2,000 resamples grouped by 10 source prefixes |
| Reference-status caveat | proxy only; not a validated pathology detector and not AR-09 evidence |
| Group caveat | source prefixes are not verified patient IDs |

The gate pointer contains frozen gate identifier
`15497d67aaf61d6e96f301cb27592eaf9af519fb897cbf087fb9052662ba2702`.
The pointer file's own SHA-256 and the gate text's SHA-256 are separately listed
in §11 [GP, GT].

Frozen thresholds used for every arm [GT, CM]:

```text
micro_F1 >= 1.25 * legacy_registered_F1  -> 0.3256 absolute
density_r >= 0.90
count_error <= 0.30
split <= legacy_registered_split         -> 0.0640
merge <= legacy_registered_merge         -> 0.0627
mean_p99 <= 80
no blank regression
```

Split and merge are defined relative to the legacy control. The legacy artifact
can therefore be the comparison denominator without satisfying the complete
candidate gate [CM].

## 6. Measured object verdicts (registered val1024 / 63 patches)

All values below were recomputed from the named aggregate JSON. The gate reading
is against §5. No arm passes every threshold; every arm is `DO_NOT_PROMOTE`.

| Arm (reported checkpoint) | micro F1 | count err | density r | split | merge | p99 | blank | Gate reading | Source JSON |
|---|---:|---:|---:|---:|---:|---:|---:|---|---|
| Legacy e200 (control) | 0.2605 | 0.2951 | 0.7905 | 0.0640 | 0.0627 | 40.78 | 0 | not gate-compliant (control); fails F1 + density | [M0] |
| F1 e12 | 0.3011 | 0.3164 | 0.8706 | 0.0776 | 0.0802 | 39.35 | 0 | fails F1, density, count, split, merge | [F1] |
| Stage 2.5b e17 | 0.1863 | 0.4150 | 0.6113 | 0.0798 | 0.0695 | 28.65 | 0 | fails F1, density, count, split, merge | [S25B] |
| M1 soft prior, center-prior as-built (e1) | 0.3089 | 0.4340 | 0.7865 | 0.0730 | 0.0625 | 36.56 | 0 | fails F1, density, count, split | [M1E1] |
| M2-CAL (e1, best F1) | 0.3587 | 0.3695 | 0.9161 | 0.0714 | 0.0665 | 47.63 | 0 | fails count, split, merge | [M2E1] |
| M2b-SEP (e6, closest) | 0.3334 | 0.3277 | 0.9242 | 0.0638 | 0.0662 | 45.97 | 0 | fails count, merge | [M2BE6] |
| M2c-COUNT (e4, best F1) | 0.3494 | 0.4192 | 0.9184 | 0.0724 | 0.0658 | 42.76 | 0 | fails count, split, merge | [M2CE4] |

Arm notes, all from the cited aggregate JSON or result document:

- **M1:** e1 is the highest-F1 object candidate; all 16 center-prior epochs
  exceed the count-error ceiling (best 0.4340) and fall below density 0.90 (best
  0.7865), so no checkpoint from this run can pass [A1, M1E1].
- **M1 full-field sensitivity:** the original initial-63 full-field table in
  `M1_SOFTPRIOR_RESULT.md` is invalid (56/63 priors blank) and is not cited as
  current [M1CORR]. The corrected val1024/stride-10 values in `M2_CAL_RESULT.md`
  are 0.3587 / 0.3695 / 0.9161 / 0.0714 / 0.0665 / 47.63. Those values are from
  M2-CAL epoch 1, whose seed is the M1 e1 checkpoint
  (`a6e1fc074a2ef7d5f405a5637634e9f57f9a7317c41f397a19480de7ec7bd2f3`), not a
  re-score of the frozen M1 checkpoint. They are not used as the M1 verdict
  [A2, M1CORR].
- **M2-CAL:** e1 has the highest F1; e5 has the lowest count error (0.3382) but
  F1 0.3107, density 0.9322, split 0.0602, merge 0.0606, p99 39.29, so it still
  fails F1. No epoch passes [A2, M2E5].
- **M2b-SEP:** e6 is the closest overall (count 0.3277 and merge 0.0662 miss
  narrowly); e4 has the highest F1 (0.3518) but count 0.4162; e2 is the only
  epoch with merge at the gate (0.0625) but count 0.3428 and split 0.0724 fail;
  e1 has p99 127.44. No epoch passes [A3, M2BE6, M2BE2].
- **M2c-COUNT:** every epoch exceeds the F1 gate; e4 has the highest F1 but the
  worst count; e1 is 0.3493 / 0.3960 / 0.9154 / 0.0702 / 0.0669 / 41.08. Count
  error is worse than the M2b e6 parent (0.3277): the four M2c epochs measure
  0.3955–0.4192. No epoch passes [A4, M2CE1, M2CE4].
- **All arms:** blank-output rate is 0. The StarDist result is proxy-only and is
  not AR-09 evidence.

## 7. Training arms (single-change chain)

All arms start from the registered H&E→DAPI task and the same frozen gate v2.
The chain is one change at a time; none is promoted. Config and seed hashes are
full SHA-256 values. GPU hours are from the result documents and sum to the
Stage 3 spend.

| Arm | Single change vs parent | Epochs | T4h | Reported checkpoint (epoch / SHA-256) | Seed SHA-256 | Config SHA-256 | Verdict / source |
|---|---|---:|---:|---|---|---|---|
| M1 soft prior | Registered H&E-nuclei prior as a 4th generator input channel; prior/instance aux losses | 16 | 2.08 | e1 `a6e1fc074a2ef7d5f405a5637634e9f57f9a7317c41f397a19480de7ec7bd2f3` | `6789d7d244cc6ac93dffd98a30ed2c17498aa7ee6081560dedac5173b44042aa` (legacy e200) | `cd78afe83d5a637aa933f82310504d2d10e1e745ee85362e3327e77e6b102bb9` | `DO_NOT_PROMOTE` [A1] |
| M2-CAL | Add differentiable foreground-mass/count loss, weight 2.0 | 8 | 0.99 | e1 `7ca48d9eaf3b212339aa5d4c62ba791fb650ce59f7e4200a82345917dddf979f`; e5 `0d0d5e81bb712bf3d9d07e9325a0680789916f6b5b75520e461bf3f63af4a82b` | `a6e1fc074a2ef7d5f405a5637634e9f57f9a7317c41f397a19480de7ec7bd2f3` (M1 e1) | `edec75da7e86f408f4fdf5eaf80271f2ef4e9dc4fc051eb589f6bcd0059734c7` | `DO_NOT_PROMOTE` [A2] |
| M2b-SEP | Add train-only internal-watershed separation channel/loss | 6 | 0.75 | e6 `27a7bb5ebf33c91a532c293769cb68d4d22addf0827f19e9f84b09004e6c770e` | `a6e1fc074a2ef7d5f405a5637634e9f57f9a7317c41f397a19480de7ec7bd2f3` (M1/M2 e1) | `b4e79ae2ddf7cc6c5eb5e220c960473a6454175e362b66adea863cf7129dc6e8` | `DO_NOT_PROMOTE` [A3] |
| M2c-COUNT | Replace symmetric count loss with one-sided overprediction hinge; same weight/threshold/temperature | 4 | 0.54 | e4 `3bbf99b6315fd006f62ee08b81e70c4dc6ca0acc16e008d877bff63012d07acd`; e1 `7946bd53ad48e541ab2b18dc21dc3ca0078cf21255be14fd91819e2ef280941b` | `27a7bb5ebf33c91a532c293769cb68d4d22addf0827f19e9f84b09004e6c770e` (M2b e6) | `19ad137b3f486d9ecd4c890dce249639a9f27d0c6a69a0b02fcfe1c832998a0b` | `DO_NOT_PROMOTE` [A4] |

The M1–M2c reported checkpoints are Kaggle output paths (for example
`/home/bikash/kaggle_m2c_output/checkpoints/he2dapi_m2c_count_512/checkpoint_epoch4.pt`)
and are not committed under `resources/models/`. Their identity in this card is
the recorded SHA-256; whether a durable local copy exists is
`UNKNOWN — not verified in this task`.

Recorded arm-run context:

- M2 runner: `scripts/kaggle/train_m2cal_512.py`, SHA-256
  `a2f59c705330f98da39f71d8488d5077a233cf45b08ada4429c084be3f95593c`;
  code bundle `80a1396ef034920f5ee3198dc645a77e2b5af0c3e3ff363334725c0372e5427f`
  [M2MAN].
- M2b runner: `scripts/kaggle/train_m2b_sep_512.py`, SHA-256
  `de695b725f5b8489edc180fba1507c918fc9aa0b54aebcc25fe1023c2df25bee`;
  code bundle `99c37ef605e29edb2a1ecbb3061a91feaa1329f7d76e76dd9c7198b56db3d721`
  [A3].
- M2c runner: `scripts/kaggle/train_m2c_count_512.py`, SHA-256
  `db96eb5c2bd146809b6adfb552524b75f9c7e0bceb07d81d0455205f25e8a089`;
  parent checkpoint `27a7bb5ebf33c91a532c293769cb68d4d22addf0827f19e9f84b09004e6c770e`
  [A4, M2CL].
- M1 code bundle: `e6b694d5653e116cdfa50185f6bd86e1d64cbb050581a3612912c5b9f6b1a0ad`
  (recorded in `docs/SP1_LAUNCH.md` and the sprint log; the current runner file
  hash is not asserted as the run-time hash because the bundle is the recorded
  launch artifact) [A1, SL].

Stage 3 GPU spend recorded at the M2c close: **4.36 / 9 T4h**, **4.64 T4h
remaining** [A4, P]. This is a budget statement, not a result.

## 8. Measured pixel performance (supplementary)

Pixel measurements are not substitutes for the object protocol in §5–§6.

### 8.1 Forward legacy, validation 630 at 512 px

All values in this table come from `docs/m2_he2dapi_val630.json` [PX], using
manifest checkpoint `generator_last.pt` [MF, CK].

**Sample caveat:** the JSON records `n = 630` but also `metric_n = 50`; the
aggregate pixel values are computed on 50 images, not all 630. The per-image
sidecar has 630 lines. The H5 is the source `data/processed/hemit_val_512.h5`
(SHA `b2b7a382890a66c5e85f5a012d50b02850af14e6ea77c21346e697259ba8d201`), not
the registered `hemit_val_registered_512.h5`.

| Quantity | Recorded value |
|---|---:|
| n recorded / metric_n | 630 / 50 |
| H5 | `hemit_val_512.h5` (source) |
| Resolution | 512 px |
| PSNR | 29.23 dB |
| SSIM | 0.7389 |
| Pearson | 0.5072 |
| L1 | 0.0252 |
| Pixel Dice at threshold 0.1 | 0.1526 |

### 8.2 Forward legacy, validation subset of 50 at 512 px

All values in this table come from `docs/metrics_dapi_512_legacy_val50.json`
[PV50], using `checkpoint_epoch200.pt` [CK200].

| Quantity | Recorded value |
|---|---:|
| n | 50 |
| PSNR | 29.52 dB |
| SSIM | 0.7662 |
| Pearson | 0.5323 |
| L1 | 0.0221 |
| FID | 146.27 |
| LPIPS | 0.2468 |
| Pixel Dice at threshold 0.1 | 0.1638 |

### 8.3 Companion reverse, validation 630 at 512 px

All values in this table come from `docs/m2_dapi2he_val630.json` [RV], using
`generator_epoch20.pt` [MF].

**Sample caveat:** the JSON records `n = 630` but also `metric_n = 50`; the
aggregate pixel values are computed on 50 images, not all 630. The per-image
sidecar has 630 lines. The H5 is the source `data/processed/hemit_val_512.h5`
(SHA `b2b7a382890a66c5e85f5a012d50b02850af14e6ea77c21346e697259ba8d201`), not
the registered `hemit_val_registered_512.h5`.

| Quantity | Recorded value |
|---|---:|
| n recorded / metric_n | 630 / 50 |
| H5 | `hemit_val_512.h5` (source) |
| Resolution | 512 px |
| PSNR | 17.60 dB |
| SSIM | 0.4672 |
| Pearson | 0.6906 |
| L1 | 0.1054 |

The reverse values are recorded measurements only; no reverse gate pass is
recorded in the claim register [G].

### 8.4 Additional object-proxy observation

On validation 630 at 512 px, the independent Otsu+watershed screening proxy
recorded mean nuclei F1 0.0636 and count-density Pearson 0.9293 [OP]. The
artifact's `aggregate.micro_F1` is 0.0615; the 0.0636 value is
`aggregate.mean_F1`, which is the mean-over-images F1, not the micro F1. The
artifact is explicitly proxy-only and does not satisfy AR-09 or establish
release utility.

**Sidecar caveat:** the aggregate totals are consistent with 630 images
(`total_gt_objects / mean_gt_count = 630`), but
`m2_he2dapi_nuclear_object_val630_per_image.jsonl` contains only 1 row (index 0),
so the aggregate is not reconstructable from the sidecar. This is a recorded
provenance gap, not a result change.

## 9. Intended use and recorded limitations

**Intended scope:** research on virtual staining, paired image translation,
reproducibility, and deployment using the stated data and artifact contract.
Outputs must remain labeled synthetic.

**Out of scope:** patient care, medical decision-making, pathology reporting,
treatment selection, replacement of real stains, or treating reverse H&E-like
output as ground truth. External-cohort performance is `UNKNOWN — no
external-cohort validation artifact is cited by this card`.

Recorded limitations and caveats:

1. **No gate pass.** Legacy e200 is 0.2605 micro F1 versus the 0.3256 candidate
   threshold and 0.7905 density r versus 0.90; M1/M2/M2b/M2c also fail at least
   one threshold [M0, CM, A1–A4].
2. **Object-gate residuals.** Count error, split, and merge remain the recurring
   failures. M2b e6 misses count by 0.0277 and merge by 0.0035; M2c count is
   worse than its parent. These are recorded, not promoted [A2–A4].
3. **Proxy reference.** StarDist and Otsu+watershed results are screening-proxy
   measurements, not validated reference-standard evidence [M0, OP].
4. **Grouping.** Bootstrap groups are source prefixes, not verified patient IDs;
   patient-level intervals are not reported [M0, PX, G].
5. **Registration regime.** The registered val1024 audit records shifts greater
   than 2 px in 95.1% of patches and greater than 5 px in 71.9%; the high-shift
   half has count error 0.45 versus 0.24 in the low-shift half. Source:
   `docs/research/M4_DATA_AUDIT.md` [M4]. This is a data-audit measurement, not
   a model claim.
6. **Training implementation caveats.** The existing model card records an
   L1/cosine fallback when `kornia` is unavailable and that configured LR decay
   is not applied by the current trainer [MC]. This draft does not re-run
   training to re-establish those implementation facts; treat them as recorded
   caveats pending a fresh check.
7. **Architecture scope.** The implementation is a U-Net baseline, not the
   dual-branch architecture described in the external HEMIT paper [MC].
8. **Display versus raw output.** The recorded display preview applies a
   0.5–99.5 percentile window (levels 1.0–29.0) and is marked `display_only`;
   the raw PNG is a separate artifact [DD]. This card does not make a broader
   claim about every download path.
9. **Resource envelope.** Full-field latency, memory, and abstention performance
   is `UNKNOWN — no benchmark artifact satisfying C5 is cited`; C5 lists that
   benchmark as missing [G].
10. **Reverse status.** The companion artifact is experimental in the manifest
    [MF], and its measured val630 SSIM/PSNR are 0.4672/17.60 dB [RV]. No reverse
    gate pass is recorded [G].
11. **No reader evidence.** Protocol approval and sign-offs are absent [R], and
    reader contact/enrollment counts are both zero [V].
12. **Legacy training provenance.** The exact legacy training H5/SHA is
    `UNKNOWN — not recorded in the reviewed artifacts`; the registered rebuild
    is an evaluation/arm artifact, not proof of the legacy training file.
13. **Stale result metadata.** See §2. Do not use `model_id`/`revision` from the
    M1–M2c JSONs as identity.
14. **Pixel sample size.** The val630 pixel JSONs report `n = 630` but
    `metric_n = 50`; their aggregate values describe 50 images, not 630. They
    also use the source `hemit_val_512.h5`, not the registered val512. Do not
    cite them as 630-image registered-val aggregates.
15. **Otsu sidecar.** The Otsu+watershed aggregate is consistent with 630 images,
    but its per-image JSONL has 1 row, so the aggregate cannot be reconstructed
    from the sidecar [OP].

## 10. Unknown register

| Item | State | Reason / resolution |
|---|---|---|
| `test945` metrics | `UNKNOWN` | H4 pending; sealed split not read |
| External-cohort performance | `UNKNOWN` | no external validation artifact cited |
| Patient-level confidence intervals | `UNKNOWN` | source-prefix groups only, not patient IDs |
| Pathology reader agreement | `UNKNOWN` | 0 readers contacted/enrolled; protocol DRAFT |
| Legacy training H5 exact file/SHA | `UNKNOWN` | not recorded in reviewed artifacts |
| Full-field latency/abstention | `UNKNOWN` | no C5 benchmark artifact |
| Frozen M1 checkpoint full-field re-score | `UNKNOWN` | original initial-63 run invalid; corrected value is M2-CAL e1 seeded from M1 e1, not a frozen-M1 re-score |
| Single-model parameter count | `UNKNOWN` | not independently recomputed here; `docs/MODEL_RESEARCH.md` reports 12,341,252 for two separate generators [MR] |
| Medical/patient benefit | `UNKNOWN` | no artifact; out of scope for this draft |

## 11. Evidence registry

All artifact hashes below were recomputed with `sha256sum` on 2026-12-02. Result
JSON was read only and was not modified.

| ID | Artifact path | SHA-256 |
|---|---|---|
| P | `docs/program/SPRINT-02_PLAN.md` | `c2fbc2adfeed01ead3ed38d9d5ac8207e8130141d48714e99e4fe1410eb007e8` |
| G | `docs/CLAIMS.md` | `0c5eec202421606e2a18365191e1d4294b3222c58dc012f19cc1f30a6bfb0cb6` |
| T | `docs/program/TASKS.json` | `b1143b4511ca4737a60e48175d0e74995ea3bac7fd62b91b6568391efa840cbb` |
| MF | `resources/models/manifest.json` | `3649bab71a45cfc77ff3e9a7bdd146eeeda69365c7f00620d097b6246be9727f` |
| CK | `resources/models/checkpoints/he2dapi/generator_last.pt` | `849697d73e9315a558d5963d1fa256e79fdaeefd1eb541017a1f196596f8891a` |
| CK200 | `resources/models/checkpoints/he2dapi/checkpoint_epoch200.pt` | `6789d7d244cc6ac93dffd98a30ed2c17498aa7ee6081560dedac5173b44042aa` |
| PR | `docs/progress.json` | `966f33134e85160763b7795f50da76dc3f13d567870aa3856eb1f2e10f43997b` |
| CM | `docs/research/CONTROL_MATRIX.md` | `5f29d4e82a06d9694ae6720b1bece3f1ad84b7bc61397577391e7a76486cfba3` |
| GT | `docs/research/control_matrix/gate_v2.txt` | `a51cb0232a11f9c9e7815b348071bcf7c98f52ff46d7700f07d3d13592fe7e7f` |
| GP | `docs/research/control_matrix/gate_v2.sha256` | `d1221a0c19d70105dfc7d8235cc02830e5049e975257c30e6f7812ed39de8694` |
| M0 | `docs/research/control_matrix/legacy_e200_registered_val1024_stardist.json` | `a5b815cd8e02adcd269141c40254c2a70aeab00b11fe0edcf520d900147fe93a` |
| F1 | `docs/research/control_matrix/f1_e12_registered_val1024_stardist.json` | `a5e6a4b560ce0c8b7038b8a4a086c65c461d77d59b59feef312bb5304bde16c4` |
| S25B | `docs/research/control_matrix/stage25b_e17_registered_val1024_stardist.json` | `63a038b1327388c3678c9f86198fe43872d2e39f4ae9990b744e6ab6116efdda` |
| A1 | `docs/research/M1_SOFTPRIOR_RESULT.md` | `a4657d524b7e49e9b62b896488bc5a95614bd9a367c82ceb158ebb79838367f7` |
| M1CORR | `docs/research/m1/CORRECTION_FULLPRIOR.md` | `f43b525f0a7c58404255d34ec2223689536cca3b47b5a7e9748199d672a00ac6` |
| M1E1 | `docs/research/m1/sp1_e1_object_val1024.json` | `aa4d95519f7885b89027849b4572d05e90e1b0ea986185e7fc4415d6d919d104` |
| A2 | `docs/research/M2_CAL_RESULT.md` | `5685c628dd03ca92f2a1c96467a91504c6aef5c0868c36d1e5284c893ccd23a3` |
| M2E1 | `docs/research/m2/m2_e1_fullprior_val1024.json` | `05182b0c05b829d27357a70ccf8d439c5b638c87bfba876f4246eda71e70e164` |
| M2E5 | `docs/research/m2/m2_e5_fullprior_val1024.json` | `66b40ed26c4fc104055ea0553656960a2259713e702718e2387f76cfc08a0871` |
| M2MAN | `docs/research/m2/manifest.json` | `13e372d84d5d4167a25403ca235374a69a9ae35a429ab8a20b47acbe06086dcd` |
| A3 | `docs/research/M2B_RESULT.md` | `c9d5ddf496f22e4bd7e452882bbb2ea28606b22f6335151a0b1431f38e8a16f5` |
| M2BE2 | `docs/research/m2b/m2b_e2_fullprior_val1024.json` | `79ce765c490e3dcab6e40c12dd70cce7bbec84706231c0882c86172dc86a046a` |
| M2BE6 | `docs/research/m2b/m2b_e6_fullprior_val1024.json` | `c47611c08cf73bfde762bce04a0457f6cbb0ab03ac2c319b6354fb03a744dfc0` |
| M2BMAN | `docs/research/m2b/manifest.json` | `8ba08ee588287781ace20787663eb97132595682cc73eee460d59e04f7ab7546` |
| A4 | `docs/research/M2C_RESULT.md` | `64084ba40c3c4acd2893ef9b718c2d4f6546f635f7cd32cf8a678ad44509f057` |
| M2CE1 | `docs/research/m2c/m2c_e1_fullprior_val1024.json` | `a1cb0323eba69625f6eb3665cb69dd38a7a6004ff9d9b371b2673bbe4d5b4aea` |
| M2CE4 | `docs/research/m2c/m2c_e4_fullprior_val1024.json` | `afa7485a2413e25e5296da828641508683e0f1bf6b2ef0e74c1e78acfa511d97` |
| M2CCTL | `docs/research/m2c/control_match.json` | `05db6b485dbb032889fd98cdfe213915469b9fc0d34a8a853fe3884ad3c65806` |
| M2CL | `docs/M2C_LAUNCH.md` | `89a5965c142b7c1a9318a69e36933b7e0bc4f57d8e898427eeeaf2257ab759bb` |
| PX | `docs/m2_he2dapi_val630.json` | `95be717033e6dde42e9215e39dc34aff479fb9f1a9efd0148a4a9b33a67e63d3` |
| PV50 | `docs/metrics_dapi_512_legacy_val50.json` | `1fa611f8d450cca8a4f19aa637836d5e9f55fdcf45adc256d8405d2671d8f975` |
| RV | `docs/m2_dapi2he_val630.json` | `7204a7a36af1cd0fe89c3ff6cbb815c563b14d0a6c80f6fee2e6b26b470a9763` |
| OP | `docs/m2_he2dapi_nuclear_object_val630.json` | `602736c41a24a8c066dc6b001bc2c4c3b3e3b0775ebcf0beb4864b385865444a` |
| M4 | `docs/research/M4_DATA_AUDIT.md` | `aa4c015f9b925cd7aa84477945f4bbd759a0dafed0b874599dcb4ef3df38bbad` |
| D | `docs/DATA.md` | `2e0bae2dc62d86377968ba149ef4327ab4d04fb9e4866e53fe5193c6afcfd30d` |
| CA | `docs/CHANNEL_AUDIT.md` | `990fd49cc332a53f70165a0cd2f19db31dbcfb3233e49f3e97feda3cad3e2a3f` |
| REG1 | `docs/research/registration_manifests/hemit_train_registered_512.json` | `6c96dabb5992861cc9a44d2e61da94ebcbbb4a0c5159a2628bb26d9cba004010` |
| REG2 | `docs/research/registration_manifests/hemit_val_registered_1024.json` | `91a4bfc38964076c34666ba6d7704a4cd79fd9d890c8474d1d6f5e896e81aff8` |
| REG3 | `docs/research/registration_manifests/hemit_val_registered_512.json` | `4f378f3b9951081f6a0441e460c6e00c2ff4b8d950169fa8e53f84cba9d5a4d0` |
| PRIOR1 | `docs/research/artifacts/hemit_train_registered_he_nuclei_512.manifest.json` | `a0be550c6aa91dd2d0501ae82d585c020c4dd020b711b090d2ac0a39bfa4a99b` |
| PRIOR2 | `docs/research/artifacts/hemit_val_registered_he_nuclei_512.manifest.json` | `47e07f286a0f61f41be775a31113e49992e5751dbc66d78ac311dc3a44fcbb3d` |
| PRIOR3 | `docs/research/artifacts/hemit_val_registered_he_nuclei_1024_eval63.manifest.json` | `f29e796e8622c3a68960eba8dbae9d27a9dd06d8db87cc41a3fc78e085ce8b43` |
| MC | `docs/MODEL_CARD.md` | `df87f0fb8fc9df2465212dd34036311e1412be5984848de963014ead5a2d340f` |
| MR | `docs/MODEL_RESEARCH.md` | `e833069e2f624e42a2d29495cc5bb30c4d4bb257644a723ae6d3feaebd2c082e` |
| R | `docs/review_protocol/protocol.json` | `d89755038035ee5f91a2e4a0865b2a2012bf1f98c938671e55b4eb7209b8bdec` |
| V | `docs/research/s2_diag/review/REVIEW_READINESS.md` | `91cad50994cc7d6187512ffd9fd12a917ab9db199cff4ae411dd7541a3488fda` |
| DD | `docs/p0_2_dapi_display.json` | `e3ce11851e3f21dc85ad03065fe92254791c1562d5eeb53781fea10b3e2a623f` |
| DEC | `docs/research/S2_DECISION.md` | `07575581c805171831c71436aeccef76b817501e4a9d2e5c0df4bd842c83140d` |
| RPT | `docs/research/LEGACY_BASELINE_TECHNICAL_REPORT.md` | `fd0cc639d7a86028a6ef0efa3470c11b8809c2bd75cfb4db8aa42d031050ce6f` |
| ADD | `docs/MODEL_CARD_LEGACY_ADDENDUM.md` | `679e226654cde5bd28f7acf88cd88568f1e08245f37cc34aba9c4e70a96879f1` |
| SL | `docs/program/logs/SPRINT-02.md` | `bfddc2fee65d57a21d749f3d8a6a32875789667b3dafe67f15ec12017a50dbee` |
| SP1 | `docs/SP1_LAUNCH.md` | `5a05ddca74c08d62055a53c346a191279e8b4e8e062fb0a32503a88e5715a917` |
| SP1B | `docs/research/artifacts/sp1_code_bundle.sha256` | `046225263aa98068c89c1687ee4867f4ada6e89b23dbc193f44726079af2daaa` |

`gate_v2.sha256` contains frozen gate identifier
`15497d67aaf61d6e96f301cb27592eaf9af519fb897cbf087fb9052662ba2702`;
it is not the SHA-256 of the pointer file itself.

## 12. Status summary and missing H5 items

The bounded internal statement at this revision is:

> **Release status `DO_NOT_PROMOTE`. Legacy e200 remains control/default and is
> not gate-v2 compliant; M1, M2-CAL, M2b-SEP, and M2c-COUNT are `DO_NOT_PROMOTE`;
> `test945` is not read; H5 remains pending.**

Internal evidence checklist, not release wording. H5 remains pending [T].

| # | Missing item | State at 2026-12-02 |
|---:|---|---|
| 1 | Forward candidate passing gate v2 | absent; M1/M2/M2b/M2c are `DO_NOT_PROMOTE` [A1–A4] |
| 2 | Reverse-direction gate pass | not recorded; C1 remains PARTIAL [G] |
| 3 | Authorized sealed `test945` read | H4 pending; no test945 quantity in this card [T] |
| 4 | Sprint 02 decision memo | present (`docs/research/S2_DECISION.md`, [DEC]); not used here as a claim source |
| 5 | Legacy-baseline definition if no candidate passes | present in `docs/research/LEGACY_BASELINE_TECHNICAL_REPORT.md` [RPT] and the addendum [ADD]; this card is the draft |
| 6 | H1 protocol approval, OSF pre-registration, and sign-offs | `DRAFT` / `NOT_SUBMITTED` / empty [R] |
| 7 | Reader enrollment, pilot, and required full reader study | 0 contacted/0 enrolled; subsequent reader work pending [V] |
| 8 | Final model-card addendum and release memo | addendum exists [ADD]; release memo missing; this file is a draft [G] |
| 9 | Latency/abstention benchmark | missing under C5 [G] |
| 10 | Independently validated object reference standard | unmet; current StarDist artifact is proxy-only [M0] |
| 11 | Verified patient-level groups | current groups are source prefixes only [G, M0] |
| 12 | Package/PyPI artifact alignment | pending in the existing model card [MC] |

## 13. Revision control

This 2026-12-02 revision:

- adds the registered-HEMIT data table (train 3,591/3,717; val 630/630; eval63
  prior; test sealed) with hashes;
- adds the M1/M2/M2b/M2c measured-verdict and training-arm tables;
- replaces stale `CLAIMS.md`, `TASKS.json`, and `progress.json` citations with
  the hashes recomputed on 2026-12-02;
- records the stale `model_id`/`revision` metadata caveat and the invalid
  initial-63 M1 full-field table;
- records the M2-CAL epoch-1 provenance of the corrected 0.3587 value;
- labels the val630 pixel tables as 50-image aggregates over the source
  val512 H5, and records the 1-row Otsu per-image sidecar gap;
- records the current S2 decision memo and legacy baseline report as present,
  without using them to create a claim.

It supersedes the 2026-11-30 draft
(`c22add41006cd2b2ae0c51493fb6d13df83285f0c233df7197db49bd90aa4b19`). The
S3-027 addendum cites that prior revision; this revision does not alter the
addendum or any result file. Future factual changes require a dated revision
with new or revalidated artifact citations.
