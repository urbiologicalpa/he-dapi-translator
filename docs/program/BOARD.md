# Program board

Stage: **Stage 3** | Blueprint: `docs/STAGE_3_BLUEPRINT.md`
Updated: `2026-11-18T05:24:24Z` | GPU: **0/9 T4h**

## Tasks

| ID | Pri | Status | Owner | Task | Evidence |
|---|---:|---|---|---|---|
| S2-004 | 1 | todo | ml-engineer | M1 soft-prior launch on Kaggle T4 (<=3 T4h) with monitor and pre-registered stop rules<br>BLOCKER: H3 pending | - |
| S2-005 | 1 | todo | eval-auditor | M1 object evaluation on registered val1024 StarDist and verdict vs gate v2 | - |
| S2-006 | 2 | todo | review-coordinator | Protocol approval, reader registration, and pilot pack build (24 cases/direction)<br>BLOCKER: H1 pending | - |
| S1-001 | 0 | done | program-manager | Program OS: agent roster, ledger, runbook, logging standard | .opencode/agent/*.md<br>.opencode/skills/program-orchestration/SKILL.md<br>docs/program/README.md<br>scripts/program/pm.py<br>tests/test_program_ledger.py |
| S1-007 | 0 | done | host-safety-qa | Host safety + QA baseline for the stage | preflight SAFE (C:25749MB swap1023MB mem2201MB)<br>140 passed 1 skipped 4 deselected<br>4 secrets mode600<br>boot change = host reboot not crash<br>SAFE_TO_PREPARE |
| S1-002 | 1 | done | eval-auditor | M0 control matrix: score legacy e200, F1-e12, Stage 2.5b e17 on registered val1024 StarDist; publish gate v2 hash<br>BLOCKER: H2: user approval to push/run the Kaggle CPU eval kernel | scripts/eval_control_matrix.sh<br>docs/M0_CONTROL_MATRIX_LAUNCH.md<br>gate_v2 sha256=15497d67aaf61d6e96f301cb27592eaf9af519fb897cbf087fb9052662ba2702<br>executed locally CPU-only 2026-11-17 |
| S1-003 | 1 | done | data-engineer | Rebuild H&E-nuclei prior from registered train H5 with 1:1 row assertion<br>BLOCKER: Local StarDist/TF absent; registered prior build requires an approved Kaggle build | scripts/data/make_he_nuclei_masks.py<br>scripts/data/build_registered_he_prior.sh<br>tests/test_he_nuclei_prior.py (7 passed)<br>old unregistered prior correctly rejected 3717!=3591<br>tests/test_he_nuclei_prior.py 7 passed<br>eval venv StarDist/TF verified; warm per-patch 2-9s |
| S1-004 | 1 | done | ml-engineer | M1 implementation: 4-channel soft-prior input behind a flag, config/runner/kernel metadata, seed-expansion record, CPU smoke | src/models/datasets.py<br>src/models/train_paired.py<br>configs/hemit_dapi_softprior_512.yaml<br>scripts/kaggle/train_softprior_512.py<br>tests/test_softprior_input.py (6 passed)<br>CPU smoke OK<br>docs/SP1_LAUNCH.md<br>tests/test_softprior_input.py<br>full suite 140 passed 1 skipped 4 deselected |
| S1-005 | 1 | done | review-coordinator | Review protocol v1 and pilot pack plan (DRAFT only, human approval required)<br>BLOCKER: human pathologist lead and user sign-off | docs/review_protocol/protocol.json (DRAFT, errors=[])<br>docs/review_protocol/P0_CHECKLIST.md<br>docs/review_protocol/PILOT_PACK_PLAN.md<br>dry-run DRY_RUN_COMPLETE<br>harness 16 passed<br>docs/review_protocol/protocol.json validation errors=[]<br>DRY_RUN_COMPLETE; 16 harness tests; no sign-offs (H1) |
| S2-001 | 1 | done | eval-auditor | Execute M0 control matrix locally on CPU (legacy e200, F1-e12, Stage 2.5b e17) on registered val1024 StarDist | docs/research/control_matrix/legacy_e200_registered_val1024_stardist.json<br>docs/research/control_matrix/f1_e12_registered_val1024_stardist.json<br>docs/research/control_matrix/stage25b_e17_registered_val1024_stardist.json<br>SUMMARY.txt sha256=f473dd0340b3514b7e790724a32e176c00d137b09aed9c19d03a57fb73e9a658 |
| S2-002 | 1 | done | data-engineer | Build registered train and val H&E-nuclei priors with 1:1 row assertions using the eval venv (CPU)<br>BLOCKER: launch after M0 completes; monitor memory | PID 19965<br>log logs/registered_he_prior/runner.log<br>eval venv StarDist; val first then train<br>val prior verified 630/630 sha256 b918c7052ccc9aa22bbbba0178a1248055aad9f1b5f1360add5bfe8252df4399<br>train prior running PID 19965 log logs/registered_he_prior/runner.log<br>train restarted PID 53784 at row 850 after blank-row Clipper abort<br>logs/crash_reports/crash_20261118T042824Z.md<br>train prior sha256 1e7ff194f5580d5bfec2f92f524742f9ad3eb65c456b08531eb5fd1346e8a53b 3591 rows 98.08% non-empty 0 failed<br>val prior sha256 b918c7052ccc9aa22bbbba0178a1248055aad9f1b5f1360add5bfe8252df4399 630/630<br>row/shape 1:1 checks pass<br>real-data CPU smoke passed 4ch/in_ch5 |
| S2-003 | 1 | done | eval-auditor | Analyse control matrix, publish gate v2 verdict, and freeze the M1 launch contract | docs/research/CONTROL_MATRIX.md<br>gate_v2 target=0.3256<br>e12=0.3011 DO_NOT_PROMOTE; 2.5b=0.1863 DO_NOT_PROMOTE; legacy control=0.2605 |
| S1-006 | 2 | done | claims-docs-officer | Run registry R-008 entry + docs map + claims cross-links | docs/PLAN.md R-008/R-009<br>docs/TRACKER.md Sprint 1<br>docs/LIVE_STATE.md 13:20Z<br>docs/progress.json valid<br>docs/CLAIMS.md C6<br>docs/program/logs/SPRINT-01.md |
| S1-008 | 2 | done | kaggle-ops | Kaggle operations readiness: verify token, kernel list, budget ledger | docs/program/KAGGLE_BUDGET.md<br>token mode600<br>4 kernels COMPLETE; 17 refs listed; 0/9 T4h used |

## Human gates

| ID | Status | Gate |
|---|---|---|
| H1 | pending | Approve review protocol v1 (user + human pathologist lead) |
| H2 | resolved | M0 execution path (resolved: local CPU, no Kaggle push, no GPU) |
| H3 | pending | Approve M1 GPU launch (<=3 T4h) after M0 passes |
| H4 | pending | Authorize the single sealed test945 read |
| H5 | pending | Approve model promotion / public claim / release |
| H6 | pending | Approve commit of the pending Stage 3 work (279 dirty entries; code + docs) |

## Ready queue

Run `python3 scripts/program/pm.py next`.

Canonical rules: `docs/program/README.md`; ledger: `docs/program/TASKS.json`.
