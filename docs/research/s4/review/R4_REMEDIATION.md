# S3-044 R4 harness remediation

Date: 2026-12-08  
Scope: synthetic fail-closed remediation of the gaps demonstrated in `R4_DRY_RUN.md`.

## Verdict

**SYNTHETIC CONTRACTS PASS; HUMAN REVIEW REMAINS BLOCKED.** The final legacy suite passed 16/16 and the R4 synthetic suite passed 28/28 (44/44 total). Protocol status remains **DRAFT**, H1 remains **PENDING**, and no non-dry review, real unblinding, reader contact/enrollment, or clinical/release claim is authorized by this report.

## Minimal remediation

1. **Typed sealed controls:** `CaseSpec` now retains `control_type` (default `in_domain` for legacy manifests), normalization reads the manifest value, and each sealed-key case records it. Blank, invalid, OOD, and in-domain fixtures therefore remain typed without adding control labels to reader-facing files.
2. **Washout enforcement:** pack creation rejects `washout_days < 21` before creating output; protocol validation applies the same minimum in every status. Orchestration checks every reader's timezone-aware actual session timestamps and rejects intervals shorter than 21 full 24-hour days. Blank timestamp templates remain usable for dry-run logistics only; non-dry runs require both actual timestamps.
3. **Locked-score and human-only unblinding gate:** `analyze --unblind` now additionally requires `--score-lock` and `--human-unblind-attestation`. Before reading the key, the CLI requires LOCKED status, human-authorized lock metadata, verified completeness, exact score SHA-256, complete row identifiers/actions, a numeric selected score for every non-abstention, and an explicit authorized-human unblind attestation bound to both score and lock SHA-256 values. Bare `--unblind`, incomplete/unlocked/wrong-hash scores, and missing/nonhuman attestations return `REFUSED` without analysis output or key access. The valid control uses only a synthetic key.

The attestation check is a schema/provenance gate, not cryptographic proof of human identity. Genuine lock and unblind attestations must be created and verified by authorized humans.

## Focused coverage

The R4 suite now covers sealed control typing in both directions; 20-day rejection; exact 21-day acceptance; rejection at 21 days minus one second; one short reader among otherwise valid readers; bare-flag, missing-attestation, unlocked, wrong-hash, incomplete-score, and nonhuman-attestation refusal; and successful synthetic analysis with a valid lock/hash/attestation. Existing DRAFT non-dry refusal and source-protocol unsigned/DRAFT checks remain passing.

## Final commands and results

Run from repository root; no network, GPU, Kaggle, real cases/readers, or real keys were used.

```bash
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=. OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 /usr/bin/time -v .venv/bin/python -m pytest docs/research/s4/review/fixtures/test_r4_synthetic.py -q -p no:cacheprovider --basetemp=/tmp/opencode/r4-synthetic-remediation
```

Result: **28 passed, 0 failed, 0 errors** in 1.70 s; maximum RSS **74,008 KiB**.

```bash
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=. OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 /usr/bin/time -v .venv/bin/python -m pytest tests/test_review_harness.py -q -p no:cacheprovider --basetemp=/tmp/opencode/r4-legacy-remediation
```

Result: **16 passed, 0 failed, 0 errors** in 0.19 s; maximum RSS **72,764 KiB**. Combined final result: **44 passed, 0 failed, 0 errors**. Both runs remained below 512 MiB.

A development invocation initially produced 27 passed/1 failed because the new valid-analysis fixture requested 20 bootstraps while the pre-existing statistics API requires at least 100. The fixture was corrected to 100; only the clean final counts above are remediation results.

## Changed files and SHA-256

| File | SHA-256 |
|---|---|
| `src/review/pack.py` | `0ba86dad05cfdf6027ef8f63319c2e485935c1fb681e1e0a6427a0c9d60f432c` |
| `src/review/orchestrator.py` | `bf4a2f082c48ed10b3e0fc8a4015e860b0ccfbc0039c32a6230cee9261d71b9f` |
| `src/review/protocol.py` | `fe388a5092383169766f831454b74fe3f9c88b4f0c85337502d3bb1f72a755d9` |
| `scripts/review/run_multiagent_review.py` | `2c69ac471a549c52f5d836a36aaf5b586d5b459ac5f14d557efddd44cfc89d61` |
| `docs/research/s4/review/fixtures/test_r4_synthetic.py` | `f3281fb59c5e5e251e851c6217dab3f3bb90c0fc0a739d7a789e2aa13010e62a` |
| `docs/research/s4/review/R4_REMEDIATION.md` | This report; its final SHA-256 is reported alongside the task result to avoid a self-referential hash. |

## Safety and remaining human-only blockers

No real case/reader/contact/enrollment, H1 signature, protocol approval/status change, test945 access, model/checkpoint load, GPU/Kaggle/network, R1-B invocation, R3A execution, shared-ledger/LIVE_STATE/TRACKER/CLAIMS update, or git operation occurred. Test artifacts were confined to `/tmp/opencode`.

Humans must still complete H1 review/signatures and any APPROVED status decision; OSF registration and frozen endpoints/margins/statistics/release rules; ethics/DUA/no-PHI/redistribution and compensation decisions; reader eligibility/COI review, contact, enrollment, training, scheduling, and actual washout verification; score-completeness/deviation confirmation, locking and hashing; and authorized-human-only key unblinding. Agents remain assistive and separately calibrated or abstaining.
