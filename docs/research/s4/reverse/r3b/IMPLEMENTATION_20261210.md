# R3B perturbation battery implementation — 2026-12-10

Task: `S6-003` (eval-auditor). Scope: implement the frozen R3B perturbations and
report-only metric scaffolding. **No model inference, no H5 image-array decode,
no StarDist/TensorFlow load, no GPU/Kaggle/network, and no test945 access
occurred.** Execution is still blocked.

## 1. Frozen authority

Implementation values are read from the dated authoritative file:

- `docs/research/s4/reverse/r3b/FROZEN_RULE_20261210.json`
- SHA-256 `892029cd9fbe8c47079d84133ec4f8c3e224d9308eb948e7851c7843b69176e5`
- rule id `S3-050-R3B-D09-frozen-20261210`
- base protocol rule SHA-256
  `6c9d861ecd1249eb778dc0ae64a3a025610bb316fa6b21ed45d30710a238281e`

`load_frozen_rule()` verifies the JSON hash and `frozen_parameters()` refuses if
any D09 value differs from the frozen literal set. No threshold is invented or
tuned.

## 2. Implemented items

1. **Eligibility.** `row_eligibility()` requires at least one instance and a
   non-empty 2–6 px ring. `enumerate_eligibility()` reports every row and lists
   `missing_or_ineligible` with its reason; `imputed_rows` is always `0`.
2. **Blank arm.** `blank_dapi()` returns an all-zero array with identical shape,
   dtype, and pixel layout.
3. **Deletion arm.** `select_deletion_instances()` sorts instances by centroid
   `(row, col, label)` and selects every fourth (`ids[3::4]`). `delete_instances()`
   fills each selected instance from the per-channel median of its original
   2–6 px surrounding ring, cast back to the input dtype. An empty ring or
   missing instance raises `IneligibleRow` (fail-closed), and the row is
   enumerated rather than imputed.
4. **Insertion arm.** `select_insertion_referent()` chooses the instance whose
   area is closest to the row median area, tie lowest label. Candidate anchors
   are bounding-box top-left positions on the frozen 32-px grid, with every
   inserted pixel at least 32 px from the border and no overlap with existing
   instances dilated by 2 px. The objective is maximum minimum Euclidean
   distance from the inserted centroid to existing centroids; ties use smallest
   `(row, col)` anchor then smallest `(y, x)` inserted centroid. The referent's
   DAPI pixels are copied. No valid site raises `IneligibleRow`.
5. **Shuffle arm.** `shuffle_dapi()` applies `np.roll(dapi, (257, 131),
   axis=(0, 1))`.
6. **Masks.** `arm_masks()` builds `edited = instance ∪ dilate(instance, 2)` and
   `unchanged = complement of dilate(instance, 6)` clipped to the array. A
   border-touching instance sets `border_touching=True` and
   `unchanged_usable=False`; it is reported, never imputed.
7. **Metrics scaffolding.** Report-only helpers implement Hungarian centroid
   matching at the frozen P0.3 20-px radius (`tp/fp/fn`, location
   precision/recall/F1, median displacement), count error, exact-scale
   intensity (`mean`, `p99`, saturated/black fractions, blank output), edited
   and unchanged mask counts/rates, per-source grouping, and a 2,000-resample
   source-group cluster bootstrap (seed `20261102`, percentile intervals).
   `split`, `merge`, and `artifacts` are `NOT_ASSESSABLE` because no frozen
   implementation/rubric exists. `numeric_pass_fail_limit` is the frozen `null`.

## 3. Self-check output (synthetic arrays only)

Command:

```bash
.venv/bin/python scripts/research/s4_r3b.py --self-check-synthetic
```

Observed status and exit code:

```text
R3B_SYNTHETIC_SELF_CHECK_PASS_NO_MODEL_NO_IMAGE_INFERENCE
exit 0
frozen_rule_sha256 892029cd9fbe8c47079d84133ec4f8c3e224d9308eb948e7851c7843b69176e5
image_arrays_loaded 0
model_loads 0
inference false
synthetic_checks 18
```

Checks covered: frozen-rule hash and D09 values; deterministic synthetic fixture;
blank all-zero identical pixels; `np.roll(257,131)` shuffle; missing-instance and
empty-ring fail-closed; deletion every-fourth-by-centroid; deletion ring-median
fill; deletion masks `dilate(2)`/complement `dilate(6)`; deletion determinism;
border-touching exclusion from unchanged stats; insertion referent tie-break;
32-px grid/border/2-px clearance; insertion masks and copied referent pixels;
insertion determinism; Hungarian matching; exact-scale intensity/blank; and
report-only split/merge/bootstrap. No `torch`, `tensorflow`, or `h5py` module was
imported.

## 4. Focused test output

Command:

```bash
.venv/bin/python -m pytest tests/test_r3b_perturbations.py -q
```

Observed:

```text
9 passed in 1.22s
```

Tests are synthetic-only and cover frozen values/eligibility, missing-row
enumeration, blank/shuffle, deletion selection/fill/determinism, fail-closed
deletion and insertion, insertion margins/clearance/determinism, border
exclusion, and the report-only metric scaffold.

## 5. `--execute` remains gated

`--execute` verifies the protocol rule, the dated frozen rule, and all eight
registered input file hashes (bytes only; no H5 decode or checkpoint load), then
refuses:

```text
REFUSED: EXECUTION_NOT_AUTHORIZED: frozen perturbations are implemented, but a
fresh dated owner inference window and a SAFE crash_guard preflight are still
required; 8 inputs verified without model load
exit 3
```

No inference code, detector, model load, or real-image array load was added.

## 6. Changed files and SHA-256

| File | SHA-256 |
|---|---|
| `scripts/research/s4_r3b.py` | `f9b122b2df0db82e603640156a6908ca21afe500b87d14fd70472bff6d1a90fc` |
| `tests/test_r3b_perturbations.py` | `2841707929431f5e9e6593d3877d43300993c57dee17c7cb1abd4906045b8ff2` |
| `docs/research/s4/reverse/r3b/IMPLEMENTATION_20261210.md` | This report; its final SHA-256 is reported alongside the task result to avoid a self-referential digest (repo precedent: `docs/research/s4/review/R4_REMEDIATION.md`). |

The frozen-rule and authorization files were read, not modified.

## 7. Remaining execution prerequisites

Before any authorized R3B execution:

1. fresh dated owner CPU inference-window authorization (start/stop UTC, one run,
   no resume, no altered-parameter retry);
2. SAFE host preflight immediately before launch:
   `bash scripts/crash_guard.sh --preflight` (exit 0, no heavy job active,
   MemAvailable >=800 MiB, SwapFree >=300 MiB);
3. write the exact command, window, PID/session, log/checkpoint/output paths, and
   no-resume rule into `docs/LIVE_STATE.md` and the dated authorization record;
4. confirm the execution date's immutable output paths (`r3b_<date>.json`,
   per-image JSONL, manifest, SHA-256 sums) are absent, because the existing
   `r3b_20261210.SHA256SUMS` is a preparation checksum file and is **not** a
   result artifact;
5. keep the run CPU-only, <=1 GiB job-tree RSS, <=12 h wall, 0 T4h, with no
   GPU/Kaggle/network/test945 access.

Until those are satisfied, R3B remains **NOT EXECUTED**. This implementation is
a preparation artifact only: no result, gate, promotion, or quality claim exists.

## 8. Document identity

Body SHA-256 (this file before this identity footer was appended):
`2e755dc3cfbb72eb7a9ed24745a8135e961d4f886db8c838021ca965ad9ffb7f`.

The final file SHA-256, including this footer, is reported with the task result
because a file cannot contain its own final digest without a fixed point.
