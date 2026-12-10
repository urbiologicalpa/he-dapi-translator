# S3-023 D-A adjudication — 2026-11-30

Decision: **INCONCLUSIVE — technical/resource stop**  
Branch: **finalize legacy research baseline; no non-oracle decoder screen and no
GPU arm**

## Evidence

- Executed the frozen D-A command once under rule SHA-256
  `88805b0e692092b25dc1d0ce2406b35a1b111450a61ad5c66d6f2abaf85ba2b6`.
- Stopped after 1/63 rows at peak RSS 1285.9 MiB (>1 GiB hard stop), wall time
  597.41 s. Row 0 passed generated-image/GT and raw/default decode parity;
  aggregate control parity and both decision readouts were not reached.
- Result report: `docs/research/s2_diag/eval/da/ORACLE_DECODE_RESULT.md`
  SHA-256 `c40cf24e289dd040537b641f0f6213dcd76b5fdf6e95d5037ab27b2186f789a7`.
- No final result JSON was created. The incomplete row-0 traces are audit-only;
  their F1/recovery values are not extrapolated and do not support or refute
  H-A.
- No altered-code retry, automatic resume, threshold/checkpoint change, GPU,
  Kaggle, test945, or git mutation.

## Program decision

The pre-registered resource rule makes this outcome INCONCLUSIVE rather than a
scientific negative. It does not open S3-026. S3-022 remains blocked because
there is still no 0-GPU screen directionally predicting every gate-v2 item and
no H8 approval.

S3-024 separately completed the separation-wiring correctness repair (16
focused tests passed). That repair is retained as a code correctness fix, not
as model efficacy evidence or retraining authorization.

The next and final active work in this sprint branch is S3-027: package the
legacy e200 control/default research baseline, D-A/D-C outcomes, limitations,
and human gates. Legacy remains non-promoted; test945 remains sealed; H1/H4/H5
remain pending.
