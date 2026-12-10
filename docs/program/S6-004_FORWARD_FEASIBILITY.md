# S6-004 — Forward GPU-arm feasibility verdict (0-GPU, evidence-only)

Task: **S6-004 (research-lead)**
Date: 2026-12-10 UTC
Status: **PLANNING / READ-ONLY — no GPU launch, no inference, no model load, no
Kaggle, no network, no `test945`, no claim edit, no data/log mutation, no
commit/push.**
Inputs: committed artifacts only, cited by path and hash. This memo does not
authorize an experiment; it decides admissibility and names the single next
0-GPU check.

## 0. Authorization statement

**No GPU launch is authorized by this memo.** It also does not authorize CPU
model loading, image inference, R3B/R5 execution, Kaggle push/pull, `test945`
access, a claim change, promotion, publication, or production deployment. Any
later execution needs its own frozen rule, fresh dated owner authorization, SAFE
host preflight, resource window, and immutable outputs.

**H1, H4, and H5 remain pending.** The H1 owner attestation of 2026-12-10 is
recorded (`docs/review_protocol/OWNER_APPROVAL_20261210.md`), but `protocol.json`
remains DRAFT, no signatures/enrollment exist, H1 is not closed, `test945` is
sealed (H4), and no promotion/public-release decision exists (H5). Claims remain
C0/C1/C3 `PARTIAL` in `docs/CLAIMS.md`.

## 1. Verdict

**No forward GPU arm is admissible now. Stop-and-report.**

The forward arm-admission rule (SHA-256
`5847b7b8820912a5cf7cb099223c90872c2d9d81629622b56387cb171e22ae68`) is **not
met**. It requires two independent tests supporting one mechanism, a fixed 0-GPU
screen that directionally predicts **every** gate-v2 item, one changed variable,
the same registered val1024/StarDist/63 protocol, S3-021 done, H8/owner approval,
SAFE preflight, `<=1.50 T4h`, and `>=3.14 T4h` reserve. None of the existing
forward arms supplies that full-gate directional prediction.

The remaining 4.64 T4h is **not** the blocker. Spending it would be arm roulette,
not a scientific decision. The correct default is stop-and-report with the
legacy e200 control/default retained, unless the owner directs the 0-GPU D-B
audit described in §4.

## 2. Specific failure mode a forward arm would have to target

The binding forward failure is the **residual object-triad failure under the
registered val1024 + StarDist protocol** (same 63 patches, rows `0,10,...,620`;
gate-v2 SHA-256
`15497d67aaf61d6e96f301cb27592eaf9af519fb897cbf087fb9052662ba2702`): count
overprediction, split, and merge do not jointly clear threshold with F1, density,
p99, and blank, and the failures move against each other across epochs.

The most specific target-side mechanism still open is **H-B: training-target /
eval-GT geometry mismatch**. On identical eval63 DAPI at native 1024 scale, the
frozen Otsu/EDT target construction yields **88,842 centres** versus **48,373
cached StarDist GT objects** — target/GT = **1.836603x**, with more targets on
**62/63** patches (`docs/research/s2_diag/research/HYPOTHESIS_MATRIX.md`,
SHA-256 `4d10da3acd031fbc6f2f1d2db745574a3f933e0ba0dc4b5741e5774af0afa220`).
This is a confirmed mismatch, but its **intervention effect is INCONCLUSIVE**.
No existing artifact converts it into a full-gate directional prediction.

## 3. Evidence base for non-admission

| Artifact (path, SHA-256) | Committed finding | Implication |
|---|---|---|
| `docs/research/CONTROL_MATRIX.md` (`5f29d4e82a06d9694ae6720b1bece3f1ad84b7bc61397577391e7a76486cfba3`) | Registered val1024/StarDist gate v2 target F1 0.3256; legacy e200 0.2605; F1-e12 0.3011; Stage2.5b e17 0.1863; all `DO_NOT_PROMOTE`. | Protocol and gate are fixed; no arm passes admission. |
| `docs/research/M2B_RESULT.md` (`c9d5ddf496f22e4bd7e452882bbb2ea28606b22f6335151a0b1431f38e8a16f5`) | Every epoch `DO_NOT_PROMOTE`; e6 closest, count 0.3277 and merge 0.0662 fail narrowly; trend non-monotone. | No capacity/schedule arm is justified; M3 not supported. |
| `docs/research/M2C_RESULT.md` (`64084ba40c3c4acd2893ef9b718c2d4f6546f635f7cd32cf8a678ad44509f057`) | Every epoch `DO_NOT_PROMOTE`; F1 above gate but count worsened to 0.3955–0.4192 and split/merge fail; mechanism not supported. | Changing count-loss form at fixed weight/capacity is the wrong lever. |
| `docs/research/s2_diag/research/HYPOTHESIS_MATRIX.md` (`4d10da3a…a220`) | H-C confirmed defect (separation term was unwired; count is foreground mass, not cardinality); H-B confirmed mismatch, effect inconclusive; H-A partial/unresolved; H-E inconclusive; H-D not supported. | Real defects exist, but none has a demonstrated joint gate crossing; no arm. |
| `docs/research/s4/forward/dar/DAR_RESULT.md` (`4805a5c02265345e220c2da117a43fff79796a4812e452c3b0a30a7eea36d509`) | **INCONCLUSIVE** interrupted technical stop at 9/63 rows; no aggregate control/oracle result; branch closed, no resume. | H-A (decoder-recoverable loss) remains unresolved and is not re-openable under the same rule. |
| `docs/research/s4/research/BIDIRECTIONAL_RESEARCH_PLAN.md` (`86708eea894f538c7da83966b503a8d3fdcc152043cfc98204c524afa28a49f2`) | Both directions remain in scope; no forward/reverse GPU arm justified; forward lacks a directional prediction for every gate-v2 item. | Confirms the program-level no-spend posture on forward GPU. |
| `docs/program/SPRINT-05_DECISION_MEMO.md` (`76f82e2471395c8deabf19c1bb0fc92a07377a69f4a1861f714cdfb167aad084`) | No forward arm meets admission; D-B is rank 3, confirmatory only; 4.64 T4h remaining. | D-B cannot predict a full-gate crossing or unlock a GPU arm. |

The decisive pattern: F1 can be raised (M2-CAL e1 0.3587; M2c every epoch
>=0.3256) but count/split/merge then fail; when count/split/merge are closest
(M2b e6), count and merge still miss. There is no single checkpoint or loss form
that unites the items, and D-A (the only F1-recovery route) closed without a
result. No new arm has a defensible directional prediction for all of F1, count,
density, split, merge, p99, and blank.

## 4. Smallest decisive 0-GPU pre-check (D-B target-feasibility audit)

**This is the single next 0-GPU forward check, not a GPU arm.** It is
confirmatory only and cannot by itself make any GPU arm admissible.

- **Hypothesis (H-B).** The frozen training-target instance definition is
  geometrically incompatible with the frozen eval StarDist label definition at a
  level that reproduces the observed target/GT centre excess, so target rebuild
  is a real lever (effect on the model remains untested).
- **Protocol.** Registered val1024 context, same 63 patches, fixed M2-CAL e5
  checkpoint pin
  `0d0d5e81bb712bf3d9d07e9325a0680789916f6b5b75520e461bf3f63af4a82b`,
  H5 SHA `2f339c4cf2d17d3bd349492acd6bbd719a353a293191f15e93cd341cf762443a`,
  eval63 prior SHA
  `0f44524c74dbf88d5c0db65aab0d5285b05d1d21e9003f2cb0e6d33758d7b6eb`,
  StarDist `2D_versatile_fluo` defaults, Hungarian IoU `>=0.5`. Use existing
  frozen/cached target and GT-label artifacts only; **no generator model load and
  no image inference**. If any step would require loading a model or running
  inference, that is a new CPU-window decision, not this audit.
- **Control.** The frozen target pipeline. **Sole change:** the feasibility
  summary itself; no target parameter is tuned.
- **Readouts.** Target-vs-GT object counts, foreground mass, centre/boundary
  geometry, and per-stratum denominators on a fixed, source-stratified,
  pre-registered subset. No aggregate promotion gate.
- **Gate.** Correctness/feasibility only: rows align, the mismatch reproduces or
  does not, and every denominator is present. A new rule hash must be frozen
  before execution; none exists today. D-B cannot cross gate v2 and cannot
  reopen D-A-R.
- **Budget.** **0 T4h**; `<=512 MiB`; `<=2 h`; no model load; SAFE host
  preflight. CPU wall/RSS are still real costs.
- **Stop.** Any hash/protocol mismatch, missing denominator, resource breach, or
  any attempt to convert feasibility into an arm justification.

## 5. Expected falsification

- If the frozen targets are already geometrically compatible with eval GT
  (counts, foreground, centre/boundary geometry agree within the pre-registered
  tolerance), **H-B is weakened as a lever** and no target rebuild is justified.
- If they are incompatible, that only motivates a **new pre-registration** with a
  full directional prediction for every gate-v2 item. It does **not** justify a
  launch, and it does not reopen the closed D-A-R branch.
- Either outcome leaves the arm-admission rule unmet: two independent tests
  supporting one mechanism are still required, and D-B is one confirmatory audit,
  not a second independent mechanism test. Therefore D-B cannot change the §1
  verdict.

## 6. Budget and T4h accounting (must fit 4.64 remaining)

- Ledger: **4.36/9 T4h used, 4.64 T4h remaining** (`docs/program/TASKS.json`;
  `docs/program/BIDIRECTIONAL_BUDGET_SCENARIOS.md`, SHA-256
  `59d8b3e2024ec7279861e8cf2011be336015d49bd02a1ab4b2476cf53c3f98c5`).
- Existing single-arm ceiling is **`<=1.50 T4h`**, with a mandatory reserve of
  **`>=3.14 T4h`**. A hypothetical arm at 1.50 T4h would fit inside 4.64
  (`4.64 - 1.50 = 3.14`), so **budget arithmetic is not the blocker**.
- **This memo and the D-B pre-check request 0.00 T4h.** No GPU charge is made.
- Any future forward GPU arm is still blocked by the admission rule, not by
  budget; the reserve is not silently spendable.

## 7. Pre-registration outline (D-B only; not a GPU arm)

- **Hypothesis:** H-B as in §4.
- **Control:** frozen target pipeline; only the feasibility summary changes.
- **Fixed inputs:** checkpoint/H5/prior pins in §4; same 63 rows; StarDist
  defaults; Hungarian IoU `>=0.5`.
- **Readouts:** target/GT counts, foreground, centre/boundary geometry,
  per-stratum denominators; no post-hoc parameter sweep.
- **Gate:** correctness/feasibility only; new rule hash frozen before execution;
  no aggregate promotion gate and no full-gate crossing prediction.
- **Budget:** 0 T4h; `<=512 MiB`; `<=2 h`; no model load; SAFE preflight.
- **Stop:** hash/protocol mismatch, missing denominator, resource breach, or any
  attempt to convert feasibility into an arm justification.
- **Sealed policy:** `test945` not read; no tuning after a sealed result.
- **Human gate:** none of H1/H4/H5 is required for the read-only audit, but SAFE
  host clearance is required; any forward GPU arm still needs H8/owner approval
  under the admission rule.

## 8. Why stop-and-report, not a launch

1. No arm satisfies the admission predicate; D-A-R closed without a result and
   cannot be rerun; H-A is unresolved.
2. M2b/M2c and M1/M2-CAL show the object items trade off; no mechanism predicts
   joint movement in every gate-v2 item.
3. H-C and H-B are confirmed defects but have no established full-gate effect;
   fixing wiring or targets is a correctness prerequisite, not an arm result.
4. The remaining 4.64 T4h is real but unspendable without a scientific
   justification; spending it now would violate the one-variable and
   full-gate-prediction rules.
5. D-B is optional confirmatory bookkeeping and cannot unlock an arm; the
   honest default is to report the stop and keep the legacy control/default.

## 9. Explicit non-authorizations and pending gates

- **NO GPU launch is authorized by this memo.**
- No CPU model load, image inference, R3B/R5 execution, Kaggle push/pull,
  network write, `test945` read, blind-key access, promotion, publication, or
  production deployment is authorized.
- **H1 pending:** owner attestation recorded 2026-12-10; `protocol.json` stays
  DRAFT; no signatures, OSF, ethics/DUA, reader enrollment, or unblinding.
- **H4 pending:** `test945` sealed; no read authorized.
- **H5 pending:** no promotion, public claim, or release approved.
- **Claims unchanged:** C0/C1/C3 remain `PARTIAL`; reverse output remains
  experimental H&E-like visualization, not recovered H&E. No "first", "SOTA",
  "clinical-grade", or external-cohort generalization from HEMIT.
- **`maxpmx` remains an OOD diagnostic only.**

## 10. Handoff

**What changed.** The forward question is closed at the planning level: no GPU
arm is admissible on existing evidence. The single 0-GPU check that could be
run is the D-B target-feasibility audit, and it is confirmatory only.

**What it means.** The binding constraints are a missing full-gate directional
prediction and unresolved mechanism evidence, not T4h. The 4.64 T4h balance stays
untouched; legacy e200 remains the non-promoted control/default.

**Next decision point.** Owner either (a) directs the 0-GPU D-B audit and accepts
that it cannot unlock an arm, or (b) accepts stop-and-report and leaves H1/H4/H5
pending. Do not launch a GPU arm, do not read `test945`, and do not upgrade a
claim in either branch.

**Artifact hashes cited above.** `docs/research/CONTROL_MATRIX.md`
`5f29d4e82a06d9694ae6720b1bece3f1ad84b7bc61397577391e7a76486cfba3`;
`docs/research/M2B_RESULT.md`
`c9d5ddf496f22e4bd7e452882bbb2ea28606b22f6335151a0b1431f38e8a16f5`;
`docs/research/M2C_RESULT.md`
`64084ba40c3c4acd2893ef9b718c2d4f6546f635f7cd32cf8a678ad44509f057`;
`docs/research/s2_diag/research/HYPOTHESIS_MATRIX.md`
`4d10da3acd031fbc6f2f1d2db745574a3f933e0ba0dc4b5741e5774af0afa220`;
`docs/research/s4/forward/dar/DAR_RESULT.md`
`4805a5c02265345e220c2da117a43fff79796a4812e452c3b0a30a7eea36d509`;
`docs/research/s4/research/BIDIRECTIONAL_RESEARCH_PLAN.md`
`86708eea894f538c7da83966b503a8d3fdcc152043cfc98204c524afa28a49f2`;
`docs/program/SPRINT-05_DECISION_MEMO.md`
`76f82e2471395c8deabf19c1bb0fc92a07377a69f4a1861f714cdfb167aad084`.

<!-- SELF-HASH-BLOCK: the SHA-256 below is computed over all bytes before this
block, UTF-8, with trailing newlines stripped. This keeps the memo
self-verifying without a stale embedded hash. -->
Memo body SHA-256: `00aea0ce294a20434a4b65eb3de6964ed51bd707a6e8cd9f0aaaf2fac972c83c`
<!-- END SELF-HASH-BLOCK -->
