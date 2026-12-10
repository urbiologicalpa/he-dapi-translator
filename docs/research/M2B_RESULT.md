# M2b-SEP result — internal-separation follow-up

Date: 2026-11-21 UTC
Kernel: `bikasash/he-dapi-m2b-sep-512` v1, 6/6 epochs, **2708 s = 0.75 T4h**
(cap 1.5). Checkpoints in `/home/bikash/kaggle_m2b_output` (6 epochs +
best/last). Pre-registration: `docs/M2B_LAUNCH.md`. Gate v2 unchanged
(SHA-256 `15497d67…`). Test945 untouched.

## Verdict

**DO_NOT_PROMOTE.** No epoch passes all gate v2 thresholds. The separation
target does what it was designed to do on one epoch — e2 reaches merge
**0.0625** (pass) — but no checkpoint unites merge with count/split/F1. e6 is
the closest candidate overall: F1, density, split and p99 pass; count
**0.3277** (fail >0.30) and merge **0.0662** (fail >0.0627) miss narrowly.

## Primary: full-field 1024 prior (63 patches, val1024/stride 10)

Gate: F1 ≥0.3256, count ≤0.30, density ≥0.90, split ≤0.0640, merge ≤0.0627,
p99 ≤80, blank 0.

| ep | F1 | count | density | split | merge | p99 | blank | result |
|---:|---:|---:|---:|---:|---:|---:|---:|---|
| 1 | 0.2887 | **0.1630** | 0.9363 | **0.0535** | 0.0655 | 127.44 | 0 | fail F1/merge/p99 |
| 2 | 0.3380 | 0.3428 | 0.9273 | 0.0724 | **0.0625** | 56.79 | 0 | fail count/split |
| 3 | 0.3476 | 0.3879 | 0.9179 | 0.0714 | 0.0667 | 47.10 | 0 | fail count/split/merge |
| 4 | **0.3518** | 0.4162 | 0.9148 | 0.0726 | 0.0659 | 45.11 | 0 | fail count/split/merge |
| 5 | 0.3503 | 0.4083 | 0.9126 | 0.0723 | 0.0670 | 43.89 | 0 | fail count/split/merge |
| 6 | 0.3334 | 0.3277 | 0.9242 | **0.0638** | 0.0662 | 45.97 | 0 | fail count/merge |

Closest misses: e6 count +0.0277 and merge +0.0035; e2 count +0.0428 and
split +0.0084. All blank rates 0; no saturation after e1 (e1 p99 127.44 is a
single-epoch anomaly, not a stable operating point).

## Interpretation

- The internal-watershed separation target is functionally active: merge
  reaches the gate at e2 and p99 recovers sharply from e1. The mechanism is
  not inert.
- The epoch trade-off is real: e1 has the best count/split but the worst F1 and
  p99; e2 has merge but loses split; e6 has split/F1/p99 but misses count and
  merge. There is no single checkpoint that combines the per-epoch strengths.
- **M3 capacity is not supported.** The trend is non-monotone (F1 peaks e4,
  count worsens e2–e5, merge is U-shaped), so more epochs/capacity is not a
  well-justified next spend.
- **Next (program default): M4 data audit, 0 GPU** — check GT-label/detector
  noise, source-stratified errors, and registration provenance before spending
  the remaining 5.18 T4h. A targeted M2c (count + separation, one new
  pre-registered change) is defensible only if M4 shows labels are clean.
- No promotion, no public performance claim, no test945. H5 remains pending.

## Artifacts

- Metrics: `docs/research/m2b/m2b_e{1..6}_fullprior_val1024.json`; per-image
  JSONL alongside each. Manifest:
  `docs/research/m2b/manifest.json` SHA-256
  `8ba08ee588287781ace20787663eb97132595682cc73eee460d59e04f7ab7546`.
- e6 metric SHA-256 `c47611c08cf73bfde762bce04a0457f6cbb0ab03ac2c319b6354fb03a744dfc0`;
  e2 metric SHA-256 `79ce765c490e3dcab6e40c12dd70cce7bbec84706231c0882c86172dc86a046a`.
- Checkpoints: `/home/bikash/kaggle_m2b_output/checkpoints/he2dapi_m2b_sep_512/`.
- Config SHA `b4e79ae2…`; runner SHA `de695b72…`; code bundle SHA
  `99c37ef6…`; seed SHA `a6e1fc07…`.
- Budget: 0.75 T4h used; Stage 3 **3.82/9**, remaining **5.18**.
