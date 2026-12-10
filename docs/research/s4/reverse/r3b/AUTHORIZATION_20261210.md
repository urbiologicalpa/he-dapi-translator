# R3B authorization record — 2026-12-10

Owner: `urbiologicalpa` (human). Recorded by program-manager. No signature is
fabricated; formal signature remains deferred per owner instruction.

## Granted by owner (2026-12-10T15:27Z)

- **D09 freeze approved.** Frozen rule:
  `docs/research/s4/reverse/r3b/FROZEN_RULE_20261210.json`
  SHA-256 `892029cd9fbe8c47079d84133ec4f8c3e224d9308eb948e7851c7843b69176e5`.
- **CPU window approved (D19):** local CPU only, 0 T4h, <=1 GiB job-tree RSS,
  <=12 h wall, one fixed battery, no resume, no altered-parameter retry.
- Base rule `6c9d861e…`; selected generator `8d275c83…`; 63 rows `0..620 step 10`.

## Not yet satisfied (execution still blocked)

- [ ] perturbation battery implemented (S6-003); the current
      `scripts/research/s4_r3b.py` deliberately refuses `--execute` and does not
      implement deletion fill / insertion.
- [ ] SAFE `scripts/crash_guard.sh --preflight` immediately before launch.
- [ ] dated window start/stop written into this file at launch.

## Status

**NOT EXECUTED.** No model load, no inference, no GPU/Kaggle/network, no
test945. Scope is diagnostic-only: no promotion, no claim, no gate change.

## Non-waivables

No gate-v2 lowering after results; no test945; no promotion/publish; no GPU over
cap; no fabricated signatures.
