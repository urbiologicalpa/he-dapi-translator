# Sprint 02 decision — S3-021

Date: 2026-11-30 UTC  
Status: **DECISION READY — ledger closure waits for the S3-009 host gate**  
Model verdict: **INCONCLUSIVE for a full-gate mechanism; no training arm justified**  
Release verdict: **legacy remains control/default; no promotion or claim upgrade**

## 1. Decision

S3-014, S3-015, S3-016, and S3-017 provide at least two independent technical
audits, but none predicts movement of every gate-v2 item. Therefore:

- **S3-022 stays blocked.** Do not request H8 or spend GPU on the current
  evidence.
- **H-C is a confirmed correctness defect:** the configured separation target is
  dropped before the loss; count mass is split/merge invariant in synthetic
  probes; the M2c one-sided loss is blind to the tested missing-nucleus case.
- **H-B is a confirmed target/eval mismatch:** on the same eval63 images,
  current targets contain 88,842 centres versus 48,373 GT objects (1.8366x).
  This does not establish that rebuilding targets will pass F1/count/split/
  merge jointly.
- **H-A is only partially supported:** M2-CAL e5 at probability 0.5 passes
  count/density/split/merge but fails F1 (0.316096 < 0.325583). The fixed
  pre-NMS oracle test D-A is still required before decoder work.
- **H-E is inconclusive; H-D/capacity is unsupported.** No M3, augmentation,
  architecture, seed, schedule, or threshold-shopping arm.

Repairing wiring or targets is a correctness action, not evidence of model
improvement and not automatic authorization to retrain.

## 2. Evidence register

| Task | Artifact | SHA-256 | Result |
|---|---|---|---|
| S3-014 | `docs/research/s2_diag/eval/ERROR_FORENSICS.md` | `05ea6dba038e93d1d5feec7b4fa82a75321e49f07b6ade18de2a88a61abe2b1c` | 11 arms/34 epoch points; no full-gate operating point |
| S3-015 | `docs/research/s2_diag/data/TARGET_AUDIT.md` | `70db10c4452bb3c2f8faa5000c497a36901fc759a3c6caedb32718f785383cfc` | target/GT centres = 1.8366x; H-B supported |
| S3-016 | `docs/research/s2_diag/ml/CODE_AUDIT.md` | `f031729770834a5410e7992ddc11e1bf1ed051b4b6768cd9578032b02b857e0d` | H-C wiring/objective defect; focused tests 7 passed |
| S3-017 | `docs/research/s2_diag/research/HYPOTHESIS_MATRIX.md` | `f7b484d06e62791cdced1c4814d9921a3b9172b97385714de353b4ef00c03a4e` | H-C > H-B > H-A > H-E > H-D; D-A pre-registered |
| S3-020 | `docs/research/s2_diag/review/REVIEW_READINESS.md` | `91cad50994cc7d6187512ffd9fd12a917ab9db199cff4ae411dd7541a3488fda` | H1/pilot timeline ready; no approval or enrollment |
| S3-009 | `docs/research/s2_diag/host/HOST_GATE.md` | `dfc3e970c57e4ed87097b4001c89ec97f5d2d18f1aed54534112dd98d5d30d16` | tests/secrets pass; preflight BLOCKED on swap |

The gate-v2 semantic hash remains
`15497d67aaf61d6e96f301cb27592eaf9af519fb897cbf087fb9052662ba2702`.
D-A's frozen rule hash is
`88805b0e692092b25dc1d0ce2406b35a1b111450a61ad5c66d6f2abaf85ba2b6`.

## 3. Legacy baseline definition

The stable product baseline is **legacy e200**, used as the control/default
research artifact, not as a release-approved or clinically validated model.
On the matched registered val1024/StarDist protocol:

| micro F1 | location F1 | count error | density r | split | merge | mean p99 |
|---:|---:|---:|---:|---:|---:|---:|
| 0.2605 | 0.3660 | 0.2951 | 0.7905 | 0.0640 | 0.0627 | 40.78 |

These are proxy validation metrics, not patient-level or reader-reference
results. Legacy does not satisfy every gate-v2 target (notably density), and
M1/M2/M2b/M2c remain `DO_NOT_PROMOTE`. The baseline package consists of the
pinned legacy checkpoint, the registered-val control-matrix result, the draft
model card, explicit channel identity (ch2=DAPI), and the limitations above.
`test945` remains sealed; H1/H4/H5 remain human gates.

## 4. Execution gate and stop rules

1. Apply the owner-approved R1 swap remediation after interactive sudo
   authentication; rerun preflight and close S3-009 only if SAFE.
2. Run D-A once under S3-017 section 5. No threshold/checkpoint sweep.
3. Run D-C as a wiring correctness probe only; no automatic retrain.
4. If D-A is negative or technically non-parity, stop decoder work and finalize
   the legacy-baseline report.
5. If D-A is positive, pre-register a deterministic **non-oracle** 0-GPU decode
   screen. Oracle output is never a gate result or deployable model.
6. A future <=1.5 T4h arm requires two independent tests supporting one
   mechanism, a 0-GPU screen directionally predicting every gate-v2 item,
   S3-021 done, H8 approval, SAFE preflight, and >=3.14 T4h reserve.
7. No gate edits, test945, promotion, public performance claim, or production
   approval by agents.

## 5. Program position

Stage 3 GPU use is unchanged at **4.36/9 T4h**. The program has shifted from
unsuccessful arm roulette to evidence-backed correctness and decode diagnosis.
A research-tool baseline can be packaged without a new model claim. A clinical
or reader-validated product remains human-schedule-bound: S3-020 estimates the
pilot at roughly T0+8–13 weeks and full MRMC/release at roughly 4–6 months
after H1 is signed; H1 is not signed.
