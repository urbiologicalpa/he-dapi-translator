# S3-042 / reverse R3A — fixed cached-audit result

Date: 2026-12-08 UTC  
Status: **CACHE_INCOMPLETE**  
Verdict: **DO_NOT_PROMOTE**

## 1. Verdict and exact gate

The single authorized execution of `bash scripts/research/s4_r3a.sh --execute`
completed with exit status 0 and one fixed result. There was no retry, resume,
overwrite, inference, model/checkpoint load, or image-array substitution.

Exact gate rule: **PROMOTE_CANDIDATE requires complete 63/63 raw cached
selected-generator val1024 predictions and complete counts/rates/grouped CIs; any
missed gate item is DO_NOT_PROMOTE. If 63/63 raw predictions are unavailable, emit
CACHE_INCOMPLETE and limit the report to reproducible P0.5 metrics and the P0.6
atlas. Zero flags are not zero hallucination; four worst cases are localization
only.**

Frozen rule SHA-256:
`e45139930b4e70efe2d775a0c5ebccdf0a7556ae1a80c5075cbed5f7be5e5a68`.
The raw-cache gate failed (0/63), so the verdict is **DO_NOT_PROMOTE**. This is an
unregistered val1024/63 reverse screening audit, not a registered control-matrix
comparison or release-quality assessment.

## 2. Cache and control coverage

| Item | Verified coverage |
|---|---:|
| Raw selected-generator predictions on unregistered val1024 rows `0,10,...,620` | **0/63** |
| P0.5 selected-generator per-image metric rows | **63/63** |
| P0.5 prediction SHA records without corresponding arrays | **63/63** |
| Paired real H&E selected rows available by H5 metadata | **63/63** |
| P0.6 rendered worst-case composites / atlas | **4 / 1** |
| R1-B arrays | **630 excluded** — val512/630, wrong H5/resolution/population |

P0.5 identity remained fixed: selected generator SHA-256
`8d275c83bef894f431ade2c149dc43473c6dd9d2548c2eb4b1268a7f7dff802c`, unregistered
`hemit_val_1024.h5` SHA-256
`6039e5aa6073d905e0cb7c9fe5c106fae6c2c8f44662d8495828c93bba7066f4`, 63 patches
from `--num 630 --sample-stride 10`, fluorescence StarDist `2D_versatile_fluo` on
raw DAPI, H&E StarDist proxy with one-to-one Hungarian centroid matching at 20 px.
The existing P0.5 `UNMANIFESTED_OR_MISMATCH` limitation (1024 evaluation versus
manifest patch size 512) is unchanged. No checkpoint was opened.

## 3. Exact P0.5 reproduction

All 63 row indices, source identities, count identities, atlas links, three micro
location aggregates, and all five pre-existing grouped-bootstrap entries passed the
implementation's exact reproduction checks (`rtol=0`, `atol=1e-12`). Totals are
49,924 input nuclei, 17,298 predicted H&E nuclei, 17,144 matched `tp`, 154 unmatched
prediction `fp`, and 32,780 unmatched input `fn`. These are detector-matching
proxies, not pathologist invention/omission labels.

| Reproduced quantity | Exact value |
|---|---:|
| Micro location precision | 0.9910972366747601 |
| Micro location recall | 0.3434019709959138 |
| Micro location F1 | 0.5100711076730833 |
| Mean location precision | 0.9920123856381121 |
| Mean location recall | 0.3583673334665185 |
| Mean location F1 | 0.5195650907296037 |
| Mean median centroid distance (px) | 1.5006936760168488 |
| Mean GT-H&E location F1 | 0.5716056206400186 |
| Mean p99 | 233.04761904761904 |
| Mean saturated fraction | 0.00017301872293785136 |
| Mean black fraction | 0.0 |
| Blank-output rate | 0.0 |

### Pre-existing source-grouped bootstrap, exactly reproduced

Protocol: 2,000 source-prefix cluster resamples, seed 20261102, 10 groups;
source prefixes are not verified patient IDs.

| Metric | Mean | 95% CI | Bootstrap SD |
|---|---:|---:|---:|
| Location precision | 0.9920123856381121 | [0.9888932129586292, 0.9946837551986769] | 0.0015140414576330543 |
| Location recall | 0.3583673334665185 | [0.319946511639139, 0.3934473819334191] | 0.019312618755754404 |
| Location F1 | 0.5195650907296037 | [0.47312547625955814, 0.5603364500542748] | 0.02260160632358498 |
| Median centroid distance (px) | 1.5006936760168488 | [1.3665224178380058, 1.6614756995862214] | 0.0767145470625325 |
| Saturated fraction | 0.00017301872293785136 | [1.6937611831559077e-05, 0.0003811472157637275] | 9.318065744933694e-05 |

### Derived cached-metric summaries and grouped intervals

| Metric | Mean / observed | 95% CI | Bootstrap SD |
|---|---:|---:|---:|
| Per-image count error | 0.6385899087044172 | [0.6027065838895163, 0.6775078434016873] | 0.019585982698605387 |
| Count-density Pearson r (63 paired rows) | 0.6360726436991612 | [0.19014719285044107, 0.9324489702160589] | 0.20790629321733697 |
| Detector omission rate | 0.6416326665334815 | [0.6065526180665806, 0.6800534883608609] | 0.019312618755754397 |
| Detector unmatched-prediction rate | 0.007987614361887893 | [0.005316244801323024, 0.011106787041370733] | 0.0015140414576330478 |
| p99 | 233.04761904761904 | [226.48203125, 238.03216205837174] | 3.0821397691264663 |

Micro count error is 0.6535133402772214; micro detector omission rate is
0.6565980290040863; micro unmatched-prediction rate is 0.008902763325239912.
Flag counts are 0/63 for blank output, saturation >=1%, median displacement >5 px,
and the pre-existing GT-H&E-F1<0.3 tissue-invention proxy. **Zero flags do not
establish zero hallucination or absence of artifacts.**

### Per-source-group summaries

| Source prefix | n | Mean location F1 | Mean count error |
|---|---:|---:|---:|
| `[12146,53552]` | 7 | 0.5044696182662526 | 0.6586289287185088 |
| `[15379,50610]` | 6 | 0.5610721482288838 | 0.6012944688291061 |
| `[15407,49420]` | 6 | 0.6110352488461832 | 0.5539563488782172 |
| `[16374,46927]` | 7 | 0.36466968214407147 | 0.7662612674110484 |
| `[16589,45753]` | 6 | 0.512632087096278 | 0.6417099107220535 |
| `[16770,48227]` | 6 | 0.5829615815377682 | 0.5842641444171397 |
| `[17118,50662]` | 7 | 0.5191337052696896 | 0.6378304202509157 |
| `[17177,49472]` | 6 | 0.5903794184457674 | 0.5748943798391716 |
| `[17681,52463]` | 6 | 0.47226965408314653 | 0.6871255722217496 |
| `[17780,53623]` | 6 | 0.5054314744627949 | 0.6554418307117246 |

Existing P0.6 descriptives remain consistent with failure localization at high
density (location F1 0.44315868547049836, n=16) and low H&E intensity
(0.4352804915698758, n=16). Their density/intensity CIs were not recomputed because
row-level assignments would require image arrays; no substitute assignments were
created.

## 4. P0.6 atlas localization records

These four worst-selected cases are **localization only, never population
estimates**. Their resized/overlaid PNG pixels were not used as quantitative raw
predictions. Human fields remain null/unscored.

| Case | Index / group | Localization metrics | Detector counts (`tp/fp/fn`) | Composite SHA-256 |
|---|---|---|---|---|
| 01 `worst_location_F1` | 200 / `[16374,46927]` | location F1 0.1585518102372035; median distance 2.106441907732434 px; GT-H&E F1 0.3846153846153845 | 127 / 1 / 1347 | `a6faf493f1c310dc49c9757ae054c49947a7697f417ad985104069b84da211d1` |
| 02 `worst_centroid_distance` | 190 / `[16374,46927]` | location F1 0.2282541640962369; median distance 2.34582509914953 px; GT-H&E F1 0.4610687022900763 | 185 / 0 / 1251 | `62036a341d1de8387e48b1c5a22637b876719123ed74829e99d76bddff44cbe8` |
| 03 `most_saturated` | 10 / `[12146,53552]` | location F1 0.4864864864864865; median distance 1.1878324635025082 px; saturated fraction 0.0040518442789713545 | 99 / 0 / 209 | `a7abba5aad4c5594a6e7c657523d2e9fb4b74cdc05590ab7c326355934c8d25f` |
| 04 `worst_GT_HE_F1` | 180 / `[15407,49420]` | location F1 0.6220204313280363; median distance 1.3154356514046541 px; GT-H&E F1 0.31316725978647686 | 274 / 2 / 331 | `892a69ffb4c1be520ef122892d877972e9a56e59bf707fcb04ab89bcb9d4faef` |

Atlas `docs/p0_6/dapi2he_atlas.png` SHA-256:
`4d94215cc5ba5b83c85fd69a9eba9e8276a4a4cebc542c96913c62027d1c8560`.

## 5. Unavailable image and human readouts

RGB color distributions, deconvolved hematoxylin/eosin, white fraction, blur,
texture, periodic artifacts, tile artifacts, and glands/stroma/tumor-like structure
assessments are `NOT_ASSESSABLE_CACHE_INCOMPLETE`, with null values/population rates
and denominator 0. White fraction is not inferred from saturation. Existing P0.5
saturation, black-fraction, and blank metrics are reproduced metrics, not new image
measurements.

Nuclear fidelity, artifact severity, hallucination, display issue, notes, and manual
invented/omitted-nuclei fields remain blank/null. No real/human scoring was performed.
The blind key and test945 remained sealed and unaccessed.

## 6. Runtime, resources, and immutable hashes

- Wall time: **95.17 s** (1:35.17); user 21.00 s; system 73.16 s; exit status 0.
- Maximum RSS: **55,416 KiB = 54.1171875 MiB**, below the 512 MiB cap; wall cap was
  1,800 s. Swaps: 0.
- Recorded execution: image arrays loaded 0; model loads 0; new inference false;
  network/GPU/Kaggle/test945 none or sealed.

| Artifact | SHA-256 |
|---|---|
| `r3a_20261208.json` | `42a634386340a1c0bc0b4b46ac135a980047eefeb2304e0fef9219253432457b` |
| `r3a_20261208_per_image.jsonl` | `fd2561d35c95149caf689854c4740f1872e05584aee6f2fd0d4ec22a03cc4ed8` |
| `run_manifest_20261208.json` | `e20b5603fa06b12b78fddb9328df8a13372bb34f3a432f63b66f42c48a5d5af5` |
| `r3a_20261208.SHA256SUMS` | `e0978fc087420cb6eeaeea489cb1d6fcad98d98aa683c060bbffdbb41d79151c` |
| `execution_20261208.log` | `3aaa25e0d34a1278f3a742a2d852c9f67dc308b807bc04e88aceae646ac8dd92` |
| `supervisor_20261208.time` | `fd62ef81458c805d9bd4511581304898b44a93d2e4b17d3830ba1b1cc5472fac` |
| `PREP.md` | `25b8baa7d46f3d27a308e89fb462e86c367277d83553e11e2de759a1ab2485a7` |
| `scripts/research/s4_r3a.py` | `0739f8dcb5e1dacdaa3d0d7f76667fc5c4ed762035029a6a91c12315cb45d457` |
| `scripts/research/s4_r3a.sh` | `34b3fc815d962a39737d199c6628fd188092376487bb73735f9edeea0d3f24e5` |

## 7. Remaining blocker and separate authorization

The full cached image failure audit remains blocked by the absence of raw
val1024/63 selected-generator predictions. Generating any missing raw cache would
require **separate explicit human-owner authorization, a new protocol/PREP and
execution window, host/resource clearance, and new immutable outputs**, because it
would require model/checkpoint loading and new inference. R1-B val512 arrays cannot
be substituted. This completed R3A result cannot be resumed, supplemented in place,
or used to authorize cache generation.
