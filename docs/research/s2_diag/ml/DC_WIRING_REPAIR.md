# S3-024 / D-C separation wiring repair

Date: 2026-11-30. Scope: CPU-only correctness evidence; no training, GPU, Kaggle,
test945, checkpoint load, configuration change, or git operation was performed.

## Minimal diff

- `src/models/train_paired.py`: added only `"separation"` to the existing
  `aux_targets` key-routing tuple. The existing `if key in batch` guard preserves
  recipes without separation. No loss formula, weight, threshold, or other term
  was changed.
- `tests/test_s2_code_audit.py`: replaced the dropped-key assertion with a fixed
  synthetic four-logit wiring probe and added a three-logit/no-target control.
  The probe records the old-path fg/centre/boundary subtotal on identical logits,
  the isolated separation term, its fourth-logit backward gradient, and count.

## Verification

Exact focused command:

```bash
/usr/bin/time -v env PYTHONPATH=. .venv/bin/python -m pytest -q tests/test_s2_code_audit.py tests/test_instance_losses.py
```

Result: **16 passed, 1 pre-existing warning** (pytest 34.41 s; timed wall clock
39.69 s). Maximum RSS was **419368 KB** (about 410 MiB), below 1 GB. No full
suite was run.

The repaired path receives `{fg, centre, boundary, separation}`; its separation
loss is finite and strictly positive, and the fourth-logit gradient is finite and
nonzero. The instance total equals the unchanged old-path non-separation subtotal
plus the isolated separation term, and count equals its independent control.
Without a separation target, the loss receives only `{fg, centre, boundary}`, the
head remains three-logit, separation contribution is zero, and instance/count
values match their controls.

## Changed-file identities

```text
3598b1ea68dca8b637a8377e528bca8e53aae3f3d3f917b7a7447b2fc0ed1f81  src/models/train_paired.py
c138b45d984b4fa2a2f4addc806e80f0b8efe28cb9886ebf754a52ee6f6277c2  tests/test_s2_code_audit.py
```

This is **correctness evidence only**, not model efficacy evidence and not
authorization to retrain, launch GPU/Kaggle work, evaluate test945, or promote a
checkpoint.
