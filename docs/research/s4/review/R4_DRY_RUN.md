# S3-043 / reverse R4 synthetic dry run

Date: 2026-12-08  
Rule SHA-256: `41db7af8e5c41edcea62f9507f27095c647461592ae51b09a99993df92cf3c28`  
Parent protocol SHA-256: `d89755038035ee5f91a2e4a0865b2a2012bf1f98c938671e55b4eb7209b8bdec` (verified)

## Verdict

**BLOCKED_FAIL_CLOSED_GAPS.** Both synthetic dry runs passed their logistics assertions, but the native harness is not ready for any non-dry review: sealed control typing is dropped, short washouts are accepted, and analysis lacks verified score-lock/hash plus human-only unblinding inputs. Protocol status remains **DRAFT**, H1 remains **PENDING**, and no human review is permitted by this report.

This is a synthetic logistics/schema audit, not model validation, human validation, a clinical claim, protocol approval, or release evidence. No source files were changed.

## Frozen scope and fixtures

- Both directions used six arithmetic-generated synthetic cases: two in-domain, one blank, one invalid, and two OOD. The invalid generated-side fixture deliberately contains non-image bytes.
- Three placeholder readers (`R01`–`R03`) and two sessions produced 36 schedule/scoring rows and 36 offline pre-reads per direction. Placeholders are not enrolled people.
- Packs used seed `20261208`, balanced A/B assignment, copied files with opaque names, complementary session slots, and 21-day washout fields.
- No patient/case pack, test945, real key access/unblinding, reader contact/enrollment, sign-off, protocol status change, model/checkpoint load, heavy inference, GPU/Kaggle/network, shared-ledger/LIVE_STATE/TRACKER/CLAIMS, or git edit occurred. Synthetic fixture keys were used only by pack/blinding schema tests.
- R1-B was not invoked or modified.

## Test and dry-run results

| Suite/run | Result |
|---|---|
| Legacy `tests/test_review_harness.py` | **16 passed, 0 failed, 0 errors** |
| New synthetic R4 contract suite | **15 passed, 5 failed, 0 errors** (20 tests) |
| Final total | **31 passed, 5 failed, 0 errors** (36 tests) |
| Forward dry run | **DRY_RUN_COMPLETE**; 6 cases, 36/36 abstentions, 0 audit flags, H1 gate PENDING |
| Reverse dry run | **DRY_RUN_COMPLETE**; 6 cases, 36/36 abstentions, 0 audit flags, H1 gate PENDING |
| Persisted machine audit | **23 checks: 19 PASS / 4 FAIL** |

Before the final counted runs, a missing `--basetemp` parent caused setup errors (legacy 7 passed/9 errors; synthetic 4 passed/1 failed/15 errors). Creating that fixture-only parent corrected test setup; no scientific run was altered or repeated. Final counts above are from clean invocations.

### Controls that passed

- Direction-specific scoring schemas, row counts, balanced randomization, opaque filenames, blinding/leak checks, and recorded synthetic key hashes.
- Independent first-read logistics: one slot and six unique cases per reader/session, complementary session 2, blank initial scores, and no paired adjacency.
- Offline abstention for every fixture, thereby including blank/invalid/OOD rows; all agent outputs remained assistive and uncalibrated.
- Reverse instructions say **“H&E-like visualization”** and explicitly prohibit “recovered H&E” wording.
- Numeric minority dissent remained in the distribution with `UNRESOLVED` and `forced=false`; no human consensus or free-text dissent adjudication was simulated.
- Non-dry use of a DRAFT protocol was refused before output. Analysis without `--unblind` returned `REFUSED` before attempting key access. No unblinding was executed.
- Audit logs contained 42 hash-bearing entries/direction; traces contained 36 abstentions/direction.

### Blocking failures

| Failed contract test(s) | Finding | Consequence |
|---|---|---|
| `test_sealed_key_retains_blank_invalid_ood_control_types[he2dapi]` and `[dapi2he]` | `build_pack` drops manifest `control_type`; sealed synthetic keys contain no blank/invalid/OOD/in-domain labels. | Separate control reporting and typed control handling cannot be validated. Generic offline abstention is not invalid-input QC evidence. |
| `test_pack_rejects_short_washout` | A 20-day pack setting was accepted. | Washout is schema-only, not fail-closed. |
| `test_populated_short_washout_timestamps_fail_closed` | Timestamps exactly 20 days apart were accepted by the dry run. | Per-reader >=21-full-day timestamp enforcement is absent. |
| `test_analyze_requires_verified_score_lock_and_human_unblind_attestation` | `cmd_analyze` has `--unblind`, but no score-lock/hash input or human-authorization attestation gate. | A bare flag is insufficient proof of lock or human-only unblinding. |

These gaps block non-dry use even though the DRAFT gate itself works. No production source remediation was attempted under the fixture-only write constraint.

## Exact commands

Run from repository root. The common prefix below is shown exactly as used:

```bash
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=. OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 .venv/bin/python docs/research/s4/review/fixtures/prepare_synthetic.py
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=. OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 .venv/bin/python -m scripts.review.run_multiagent_review pack --manifest docs/research/s4/review/fixtures/manifest_he2dapi.json --out docs/research/s4/review/fixtures/packs/he2dapi --seed 20261208 --direction he2dapi --readers 3 --washout-days 21 --copy-files
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=. OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 .venv/bin/python -m scripts.review.run_multiagent_review pack --manifest docs/research/s4/review/fixtures/manifest_dapi2he.json --out docs/research/s4/review/fixtures/packs/dapi2he --seed 20261208 --direction dapi2he --readers 3 --washout-days 21 --copy-files
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=. OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 .venv/bin/python -m scripts.review.run_multiagent_review verify --pack docs/research/s4/review/fixtures/packs/he2dapi
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=. OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 .venv/bin/python -m scripts.review.run_multiagent_review verify --pack docs/research/s4/review/fixtures/packs/dapi2he
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=. OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 .venv/bin/python -m scripts.review.run_multiagent_review dry-run --protocol docs/research/s4/review/fixtures/protocol_he2dapi.json --pack docs/research/s4/review/fixtures/packs/he2dapi --out docs/research/s4/review/fixtures/dry_run/he2dapi --max-cases 6
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=. OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 .venv/bin/python -m scripts.review.run_multiagent_review dry-run --protocol docs/research/s4/review/fixtures/protocol_dapi2he.json --pack docs/research/s4/review/fixtures/packs/dapi2he --out docs/research/s4/review/fixtures/dry_run/dapi2he --max-cases 6
mkdir -p docs/research/s4/review/fixtures/test_tmp
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=. OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 .venv/bin/python -m pytest tests/test_review_harness.py -q -p no:cacheprovider --basetemp=docs/research/s4/review/fixtures/test_tmp/legacy
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=. OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 .venv/bin/python -m pytest docs/research/s4/review/fixtures/test_r4_synthetic.py -q -p no:cacheprovider --basetemp=docs/research/s4/review/fixtures/test_tmp/synthetic
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=. OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 .venv/bin/python docs/research/s4/review/fixtures/validate_synthetic.py
```

## Artifacts and hashes

Full per-file hashes are in `R4_DRY_RUN_RESULTS.json` and `SHA256SUMS`.

| Artifact | SHA-256 |
|---|---|
| `R4_DRY_RUN_RESULTS.json` | `5bfac0ca7a906d53ca7466f1ce09198dc65f3888dffe01e1eb9d856bbb5d4049` |
| `fixtures/fixture_manifest.json` | `d7bb07eff38f71a1c5d4ed950e5d0280ddcaa969648e84f8cba74e8d7a318553` |
| `fixtures/packs/he2dapi/pack.json` | `b8de3cf72cb74bbff820501f6eb7520848380522ee51e9546af93c0cbefe1414` |
| `fixtures/packs/dapi2he/pack.json` | `1112282c47efa0542f1dfea6049938e1c3981d0a685580ec1b4067c7126bcd45` |
| `fixtures/dry_run/he2dapi/review_summary.json` | `2637cfc5368aebb97aa59f17899899c1f3cd9d12f3ba250d558c304925b00031` |
| `fixtures/dry_run/dapi2he/review_summary.json` | `ec29f83d263408237a678f42dce17d6e448d2e6279fc48ac360f5f29df59d000` |
| `fixtures/dry_run/he2dapi/audit_log.jsonl` | `5c27546c9932623a1cf125c637092263ee996948e0068f826899ac8eea8d09b4` |
| `fixtures/dry_run/dapi2he/audit_log.jsonl` | `31638d8cfeace16d6f656adb5ae235b80414523a3c11fb541f6e99bbdbfd8e74` |

Pack manifests, schedules, scoring sheets, reader timestamp templates, audit logs, and traces are under `fixtures/packs/` and `fixtures/dry_run/`. `R4_PROTOCOL_V1_DRAFT.md` supplies prepared protocol-v1 text only; `R4_SIGNOFF_CHECKLIST.md` remains entirely unchecked. `READER_RECRUITMENT_STATUS.md` records zero contacted/enrolled readers.

## Remaining actions

1. Remediate and independently test sealed control metadata, 21-full-day timestamp enforcement, and verified score-lock/hash plus human-only unblinding before any non-dry run.
2. Humans complete H1 signatures and any status change, OSF registration, frozen endpoints/margins/statistics/release rule, ethics/DUA/no-PHI/redistribution decisions, and compensation.
3. Humans lead reader contact, eligibility/COI review, enrollment, training, scheduling, and actual washout verification.
4. Humans confirm score completeness/deviations, lock and hash scores, and only then may an authorized human unblind. Agents remain logistics-only absent separate calibration evidence.
