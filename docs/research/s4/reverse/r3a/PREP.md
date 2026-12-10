# S3-042 / reverse R3A — cached-output failure-audit preparation

Date: 2026-12-08 UTC  
Status: **PREPARED; STATIC/METADATA CHECKS PASS; AUDIT NOT EXECUTED**

## 1. Frozen authority and gate

Protocol: `docs/research/s4/research/BIDIRECTIONAL_RESEARCH_PLAN.md` §3.3 and the
frozen R3A rule. The implementation is offline measurement only: no inference,
checkpoint/model load, scientific change, threshold tuning, or checkpoint selection.

```text
S3-032-R3A-v1|artifact=selected_reverse_P0.5_val63_1024_and_P0.6_cached_outputs_only|change=none_offline_measurement|control=paired_real_HE_on_identical_unregistered_rows_and_registration_state|audit=all_63_stratified_descriptives_plus_4_preexisting_worst_cases_not_population_estimates|readouts=nuclear_omission_invention_displacement_color_saturation_blur_white_black_periodic_artifacts|gate=complete_counts_rates_grouped_CIs_and_unscored_human_fields_left_blank_no_absence_claim|RSS<=768MiB|wall_stop=2h|budget=0_T4h|stop=one_fixed_cached_audit_or_technical_stop|blind_key=sealed|test945=sealed
```

Rule SHA-256: `e45139930b4e70efe2d775a0c5ebccdf0a7556ae1a80c5075cbed5f7be5e5a68`.

Exact gate rule: **PROMOTE_CANDIDATE requires complete 63/63 raw cached
selected-generator val1024 predictions and complete counts/rates/grouped CIs; any
missed gate item is DO_NOT_PROMOTE. If 63/63 raw predictions are unavailable, emit
CACHE_INCOMPLETE and limit the report to reproducible P0.5 metrics and the P0.6
atlas. Zero flags are not zero hallucination; four worst cases are localization
only.** Thus the currently bound execution can produce only `CACHE_INCOMPLETE` /
`DO_NOT_PROMOTE`, not a complete image-population failure audit.

## 2. Actually available cached coverage

| Input | Available coverage | Use / limitation |
|---|---:|---|
| Raw selected-generator predictions on unregistered val1024 rows `0,10,...,620` | **0/63 arrays** | The expected cache directory is absent. No image-only population measurement is possible. |
| P0.5 selected-generator per-image metrics | **63/63 rows** | Reproducible detector/location/count/saturation/black/blank statistics; 63 prediction SHA values exist, but hashes are not cached images. |
| Paired real H&E in `hemit_val_1024.h5` | **63/63 selected rows by metadata** | H5 `he` and `mihc` are each `[630,1024,1024,3]`, `uint8`; no array was read during preparation. |
| P0.6 selected reverse worst-case composites | **4/63 rows** | Rendered, resized, label-overlaid panels for localization only; not raw outputs and not population samples. |
| P0.6 selected reverse atlas | **1 PNG** | Visualization/reference only; its pixels are not quantitative input. |
| R1-B `predictions_20261207` | 630 NPY files, **excluded** | Direct val512/630 cache: wrong H5, resolution, and sample population. Neither headers nor arrays were read. |

The four pre-existing P0.6 cases are case 01 `worst_location_F1` index **200**,
case 02 `worst_centroid_distance` index **190**, case 03 `most_saturated` index
**10**, and case 04 `worst_GT_HE_F1` index **180**. They remain failure-localization
examples, never population estimates. The manual sheet's five human fields are
blank for all four reverse rows; the blind key remains sealed and unaccessed.

## 3. Fixed cached-audit behavior

The implementation first verifies every registered input hash and the cache
inventory. With the bound 0/63 raw cache it writes `CACHE_INCOMPLETE`, loads no
image arrays, and restricts output to:

- exact P0.5 row/aggregate/micro reproduction, input/predicted counts, detector-
  matched `tp/fp/fn`, macro/micro count error, count-density Pearson `r`, location
  precision/recall/F1, centroid displacement, GT-H&E proxy F1, p99, saturation,
  black fraction, blank rate, per-source summaries, and existing P0.6 strata;
- source-prefix grouped percentile bootstrap (2,000 resamples, seed 20261102),
  including an exact reproduction check for all five pre-existing P0.5 bootstrap
  entries before derived intervals are accepted; source prefixes are not verified
  patient IDs;
- the four atlas records and their P0.5 metrics, clearly marked localization-only;
- explicit `NOT_ASSESSABLE_CACHE_INCOMPLETE` / null entries for RGB color,
  deconvolved H/E, white fraction, blur, texture, periodic/tile artifacts, and
  glands/stroma/tumor-like structures. White fraction is not inferred from
  saturation. Existing saturation/black/blank metrics are not presented as new
  image-array measurements.

`fp/fn` and centroid distance are detector-dependent proxies, not manual labels of
invented, omitted, or displaced nuclei. Human invention/omission and all other
human scores stay null/blank. Zero automated flags never mean zero hallucination.
No qualitative score is inferred from a PNG. Density/intensity CIs are not invented
because their row-level assignments would require unavailable image-array reads.

## 4. Registered cached-input identities

| Path | SHA-256 |
|---|---|
| `data/processed/hemit_val_1024.h5` | `6039e5aa6073d905e0cb7c9fe5c106fae6c2c8f44662d8495828c93bba7066f4` |
| `docs/p0_5/reverse_stage25b_e20_1024.json` | `3b34f99e24adbee6d2edadd5683400f35891133c1aa9e93e1ced1053e7f1f956` |
| `docs/p0_5/reverse_stage25b_e20_1024_per_image.jsonl` | `c4fb22bee2f261ed0bdd87af3e377dfca0bc5e01ef85080ea5a9361b7dcf737e` |
| `docs/p0_6/dapi2he_failure_map.json` | `c9169885be2f8e468df664adcd8adac3826ef473f20091ad60fc3b2a0df60219` |
| `docs/p0_6/index.json` | `6e8575e9ca873012183c3270910253699cfe70f9c94e80f7aca7fc5b27136b50` |
| `docs/p0_6/manual_review_sheet.csv` | `ad6e9d226925c8123f615add05e156b1289f9f83642f50db7f7b6297adaddf7a` |
| `docs/p0_6/dapi2he_atlas.png` | `4d94215cc5ba5b83c85fd69a9eba9e8276a4a4cebc542c96913c62027d1c8560` |
| `docs/p0_6/dapi2he_case_01.png` | `a6faf493f1c310dc49c9757ae054c49947a7697f417ad985104069b84da211d1` |
| `docs/p0_6/dapi2he_case_02.png` | `62036a341d1de8387e48b1c5a22637b876719123ed74829e99d76bddff44cbe8` |
| `docs/p0_6/dapi2he_case_03.png` | `a7abba5aad4c5594a6e7c657523d2e9fb4b74cdc05590ab7c326355934c8d25f` |
| `docs/p0_6/dapi2he_case_04.png` | `892a69ffb4c1be520ef122892d877972e9a56e59bf707fcb04ab89bcb9d4faef` |
| `docs/research/s4/research/BIDIRECTIONAL_RESEARCH_PLAN.md` | `86708eea894f538c7da83966b503a8d3fdcc152043cfc98204c524afa28a49f2` |
| `docs/research/s4/reverse/r1b/run_manifest_20261207.json` (exclusion metadata) | `bcb3a4f8d2302e47701604ebd0db6e304cafaa1499ee6a799f573a8749308447` |

P0.5 also binds selected generator SHA-256
`8d275c83bef894f431ade2c149dc43473c6dd9d2548c2eb4b1268a7f7dff802c`; the checkpoint
is neither opened nor deserialized. The recorded `UNMANIFESTED_OR_MISMATCH`
limitation (1024 evaluation versus manifest patch size 512) remains explicit.

## 5. Exact later command and resource/stop contract

Working directory: `/home/bikash/he-dapi-translator`. Execution requires a separate
explicit execution request; this preparation is not execution authorization.

```bash
bash scripts/research/s4_r3a.sh --execute
```

The launcher checks the runner SHA, refuses every pre-existing output, runs
`scripts/crash_guard.sh --preflight`, and applies CPU-only/offline/one-thread
settings. Python applies a hard **512 MiB address-space cap**; GNU `timeout` applies
a **30 min external wall cap** (15 s kill grace), and `/usr/bin/time -v` records
actual maximum RSS. These are stricter implementation caps than the frozen
768 MiB/2 h maxima and do not relax the science rule. Runtime/RSS are unmeasured
until the one execution.

Stop after the first fixed result or any hash/inventory/schema/bootstrap/resource/
wall/write failure. **No resume, overwrite, altered retry, second scientific run,
or post-result threshold change.** Partial artifacts are audit-only. There is no
network, GPU, Kaggle, training, test945, blind-key, shared-ledger, LIVE_STATE,
TRACKER, CLAIMS, or git action.

## 6. Immutable output paths

All outputs are new under `docs/research/s4/reverse/r3a/`:

- `r3a_20261208.json` and `r3a_20261208_per_image.jsonl`;
- `run_manifest_20261208.json` and `r3a_20261208.SHA256SUMS`;
- `execution_20261208.log`, `supervisor_20261208.time`, and their `.sha256` sidecars.

Atomic create-only writers refuse existing destinations. The checksum manifest
covers the result, per-image metrics, run manifest, implementation, PREP, and every
registered input. Existing result JSONs are never edited.

## 7. Implementation identity and preparation checks

| Artifact | SHA-256 |
|---|---|
| `scripts/research/s4_r3a.py` | `0739f8dcb5e1dacdaa3d0d7f76667fc5c4ed762035029a6a91c12315cb45d457` |
| `scripts/research/s4_r3a.sh` | `34b3fc815d962a39737d199c6628fd188092376487bb73735f9edeea0d3f24e5` |

Verified with Python 3.14.4, NumPy 2.5.3, and h5py 3.16.0:

- Python AST parse and `bash -n scripts/research/s4_r3a.sh`: **PASS**.
- `scripts/research/s4_r3a.py --verify-only`: **PASS** for frozen rule, every input
  hash, exact 63-row indices/selected-generator binding, four atlas identities,
  blank manual fields, PNG IHDR metadata, H5 metadata, exclusions, and absent
  outputs. It loaded **zero image arrays**, performed **zero model loads**, and ran
  **zero inference/audit computation**.

**Readiness/blocker:** ready only for the fixed `CACHE_INCOMPLETE` metrics/atlas
execution. The full image failure audit is blocked by absent raw val1024/63 cached
predictions; creating them would require a separately authorized protocol and new
inference, which is forbidden here.
