# Sprint log

Format: `UTC | task | role | action | command/artifact | result | next`

## Sprint 01 — 2026-11-17 to 2026-11-23

2026-11-17T12:50Z | S1-001 | program-manager | created agent roster, orchestration skill, program docs, ledger, pm.py | `.opencode/agent/*.md`, `docs/program/*`, `scripts/program/pm.py` | in progress | validate and render board
2026-11-17T13:05Z | S1-001 | program-manager | roster, skill, program docs, ledger, pm.py validated; board renders | `.opencode/agent/*.md`, `.opencode/skills/program-orchestration/SKILL.md`, `docs/program/*`, `scripts/program/pm.py`, `tests/test_program_ledger.py` | done; 6 ledger tests pass | hand off S1-002..S1-005
2026-11-17T13:06Z | S1-002 | eval-auditor | built M0 control-matrix harness and frozen gate v2 before results | `scripts/eval_control_matrix.sh`, `docs/M0_CONTROL_MATRIX_LAUNCH.md` | PREPARED/BLOCKED_ON_H2; gate v2 SHA-256 15497d67aaf61d6e96f301cb27592eaf9af519fb897cbf087fb9052662ba2702; checkpoints pinned; no results | H2 approval to run Kaggle CPU eval
2026-11-17T13:07Z | S1-003 | data-engineer | extended prior builder with row assertions/manifest/verify-only and added registered-build wrapper | `scripts/data/make_he_nuclei_masks.py`, `scripts/data/build_registered_he_prior.sh`, `tests/test_he_nuclei_prior.py` | 7 tests pass; old prior rejected 3717 != 3591; local StarDist/TF absent | Kaggle build of registered prior
2026-11-17T13:08Z | S1-004 | ml-engineer | implemented 4-channel soft-prior input behind flag and pre-registered M1 | `configs/hemit_dapi_softprior_512.yaml`, `scripts/kaggle/train_softprior_512.py`, `tests/test_softprior_input.py`, `docs/SP1_LAUNCH.md` | implemented, not launched; 6 tests pass; full suite 131 passed / 4 deselected | registered prior then H3
2026-11-17T13:09Z | S1-005 | review-coordinator | wrote protocol v1 DRAFT, P0 checklist, pilot pack plan; dry-run harness | `docs/review_protocol/P0_CHECKLIST.md`, `docs/review_protocol/PILOT_PACK_PLAN.md` | DRAFT; validation errors []; dry-run complete; 16 harness tests pass; no sign-offs | H1 protocol approval
2026-11-17T13:20Z | S1-006 | claims-docs-officer | reconciled PLAN R-008/R-009, TRACKER sprint note, LIVE_STATE top entry, progress.json, CLAIMS C6, sprint log | `docs/PLAN.md`, `docs/TRACKER.md`, `docs/LIVE_STATE.md`, `docs/progress.json`, `docs/CLAIMS.md`, `docs/program/logs/SPRINT-01.md` | docs consistent; JSON valid; no metrics claimed; protocol still DRAFT | await H1/H2/H3

2026-11-17T14:10Z | S1-002 | eval-auditor | executed M0 locally on CPU (no GPU, no Kaggle) | `docs/research/control_matrix/{legacy_e200,f1_e12,stage25b_e17}_registered_val1024_stardist.json` | legacy 0.2605; e12 0.3011; 2.5b 0.1863; gate v2 target 0.3256; e12/2.5b DO_NOT_PROMOTE | S2-003 verdict
2026-11-17T14:40Z | S2-003 | eval-auditor | wrote matched-protocol control matrix and corrected the +94% interpretation | `docs/research/CONTROL_MATRIX.md`; `docs/research/RESEARCH_LOG.md` | e12 vs legacy +15.6% F1, not +94%; split/merge/count worse; no promote | prep M1 after priors
2026-11-18T03:20Z | S1-007 | host-safety-qa | read-only preflight + fast suite + secret audit; verified legacy cron is inert | preflight SAFE; 131 passed / 4 deselected; 4 tokens mode600; `logs/train_done.flag` present | SAFE_TO_PREPARE; no launch until priors/H3 | keep swap headroom; commit review pending H6
2026-11-18T03:30Z | S1-008 | kaggle-ops | verified auth, listed kernels, wrote budget ledger | `docs/program/KAGGLE_BUDGET.md` | 0/9 T4h used; 4 kernels COMPLETE; no push | M0 ran locally, no Kaggle needed
2026-11-18T03:38Z | S2-002 | data-engineer | launched registered val+train prior build on CPU with the eval venv | PID 19965; `logs/registered_he_prior/runner.log`; `scripts/data/build_registered_he_prior.sh` | preflight SAFE; val 0/630 -> 50/630 in ~3 min; ~3.6 s/patch; ETA ~4 h | verify val, then train; no M1 until both pass
2026-11-18T03:57Z | S2-002 | data-engineer | val prior verified 630/630 non-empty; train prior started | `data/processed/hemit_val_registered_he_nuclei_512.h5` sha256 b918c7052ccc9aa22bbbba0178a1248055aad9f1b5f1360add5bfe8252df4399; `logs/registered_he_prior/runner.log` | val PASS; train 50/3591 at 03:59Z; ETA ~2.2h; PID 19965; RSS ~0.9GB | train verify; then M1 prep + H3
2026-11-18T04:31Z | S2-002 | data-engineer | train prior aborted at 798/799 (blank patch, Clipper abort); hardened safe segmenter + per-row flush; resumed | `logs/crash_reports/crash_20261118T042824Z.md`; `scripts/data/make_he_nuclei_masks.py`; `src/models/eval_nuclear.py`; PID 53784 | val unaffected; train resumed at row 850; progress rollback 880->849 to last flush; tests 13 eval_nuclear pass | train verify; then M1 prep + H3
2026-11-18T05:24Z | S2-002 | data-engineer | registered train+val priors COMPLETE and verified; real-data M1 CPU smoke passed | train sha256 1e7ff194f5580d5bfec2f92f524742f9ad3eb65c456b08531eb5fd1346e8a53b; val sha256 b918c7052ccc9aa22bbbba0178a1248055aad9f1b5f1360add5bfe8252df4399; `logs/registered_he_prior/runner_resume2.log`; `/tmp/opencode/sp1_smoke` | train 3591/3591, 98.08% non-empty, 0 failed; smoke 4ch/in_ch5, val L1 .0135; bundle e8822ea6...; no GPU/push | H3 for upload + M1
2026-11-18T09:05Z | S2-004 | kaggle-ops | H3 approved; uploaded private registered data/code/seed; pushed M1 kernel v1 | `bikasash/he-dapi-softprior-512` v1 (QUEUED); code sha256 e6b694d5...; registered data train 2.87GB + val 524MB; seed epoch200 | preflight SAFE; 0/9 T4h used; monitor filtered logs | run 16 epochs; stop at 3 T4h; then evaluate locally
2026-11-18T11:39Z | S2-004 | kaggle-ops | M1 kernel COMPLETE 16/16 epochs; logs visible only at completion (block buffering) | `bikasash/he-dapi-softprior-512` v1; stream time 7475 s | 2.08 T4h used; best pixel e14 score 0.0502; best saved score 0.0502 | pull output after preflight; object gate
2026-11-18T12:02Z | S2-005 | eval-auditor | preflight SAFE; pulled 1.5 GB M1 output; found evaluator lacked 4th prior channel | `/home/bikash/kaggle_softprior_output`; `src/models/eval_nuclear.py` | added `--he-nuclei-h5`; 15 tests pass | score all 16 checkpoints
2026-11-18T12:06Z | S2-005 | eval-auditor | first object pass misaligned prior (upscaled 512->1024) | `docs/research/m1/sp1_e14_object_val1024.json` (superseded) | 512 prior is a center crop of 1024 (corr 0.97); upscale invalid | center-pad and rerun
2026-11-18T15:28Z | S2-005 | eval-auditor | completed object re-rank of all 16 M1 checkpoints on registered val1024 StarDist with center-padded prior | `docs/research/m1/sp1_e{1..16}_object_val1024.json`; `docs/research/M1_SOFTPRIOR_RESULT.md` | best e1 F1 0.3089, count 0.4340, density 0.7865, split 0.0730; all epochs fail count+density; **DO_NOT_PROMOTE** | no new GPU; diagnose calibration before next arm
2026-11-18T16:30Z | S2-005 | eval-auditor | post-hoc full-field 1024 prior sensitivity for 63 evaluated patches | `data/processed/hemit_val_registered_he_nuclei_1024_eval63.h5` sha256 0f44524c...; `docs/research/m1/sp1_e{1,2,3,4,5,14}_fullprior_object_val1024.json` | e1 F1 0.3480 and density 0.9125 now pass; count 0.4830 and split 0.0789 still fail; **DO_NOT_PROMOTE** unchanged. **[INVALID 2026-11-19: first-63 rows; 56/63 priors blank. Correct values in M2_CAL_RESULT.md.]** | report count/split as active defect; no new GPU

## 2026-11-19 — M2-CAL

- 05:23Z kernel `bikasash/he-dapi-m2cal-512` v1 pushed; COMPLETE 8/8, 0.99 T4h.
- Correct eval protocol: val1024, `--num 630 --sample-stride 10 --patch-size
  1024`; the prior H5 is populated every 10th row. The earlier first-63
  full-field run was invalid (blank priors) and M1's table is corrected.
- Result: e1 F1 0.3587, count 0.3695, density 0.9161, split 0.0714, merge
  0.0665; e5 count 0.3382 but F1 0.3107. **DO_NOT_PROMOTE.**
- `docs/research/M2_CAL_RESULT.md`; budget 3.07/9 T4h, remaining 5.93.

## 2026-11-21 — M2b-SEP launch

- 03:17Z preflight SAFE after WSL restart (SwapFree 1024MB, C: 9771MB).
- 03:19Z code dataset `bikasash/he-dapi-code-softprior` updated with bundle
  `99c37ef6…` (67 entries); m2b config confirmed in the version.
- 03:22Z kernel `bikasash/he-dapi-m2b-sep-512` v1 pushed (6 epochs, lr 5e-6,
  cap 1.5 T4h); monitor pid 2192, `logs/kaggle_m2b_monitor.log`.
- No eval yet; output pull waits for COMPLETE + second SAFE preflight.
- 04:08Z kernel COMPLETE 6/6 epochs; 2708 s = **0.75 T4h** (cap 1.5);
  pulled 6 checkpoints + best/last to `/home/bikash/kaggle_m2b_output`.
- Pixel proxy: best e4 score 0.0537 (L1 .0165/SSIM .8511); e6 .0568. Proxy is
  not the gate; all 6 checked for object verdict.
- 04:16Z eval launched pid 3648: full-field val1024/stride-10 StarDist,
  bootstrap 2000, outputs `docs/research/m2b/`, logs `logs/m2b_eval/`.
- Budget **3.82/9 T4h**, remaining **5.18**.
- 04:35Z Workplan `docs/program/WORKPLAN.md` added: two-week plan to close
  ~half the remaining Stage 3 gap; next tasks S3-007..S3-012 in TASKS.json.
- 04:34Z local commit `cb984f3` (253 files; no data/logs/checkpoints; secret
  scan clean). Push blocked: `~/.github_pat` returns GitHub API 401; refresh
  token then `git push origin main`.
- Agent bandwidth: eval-auditor busy (M2b eval), 7 roles idle, review-coordinator
  blocked on H1; GPU 3.82/9 T4h; no second GPU launch.

## 2026-11-23 — M4 data audit (S3-011)

- 05:57Z host reboot (`646fb3bb -> 2d982e2a`), clean shutdown; `train_procs=0`.
  No Kaggle kernel quota-killed: m2b and m2cal both `COMPLETE`; GPU 3.82/9.
- 06:01Z preflight SAFE (C: 23573MB, SwapFree 1024MB, MemAvailable 2502MB).
- 06:15Z S3-011 relaunched (0 GPU, no test945, `data/` read-only); audit
  complete 07:06Z with reproducible script + manifest.
- Registration provenance PASS: train 3717->3591 (126 dropped, 2 groups), val
  630/630; H5 SHA-256 match manifests; shifts 1:1.
- Label noise: StarDist deterministic 63/63; blur×gamma count CV 3.31% mean
  (9.4% of 0.30 count gate).
- Source strata: e2 top-2 groups only 29.8% of errors; worst F1
  `[12146,53552]` 0.230, `[17118,50662]` 0.270.
- Correlations: e2 F1 vs ncc_chosen rho 0.764 (p=0.0005); raw shift rho 0.114
  (ns); legacy count_error vs shift rho 0.378 (p=0.0045).
- Verdict: labels/registration/evaluator clean; targeted M2c (count +
  separation, same capacity, <=2 T4h) justified; M3 capacity not. Gate v2
  unchanged.
- Evidence: `docs/research/M4_DATA_AUDIT.md`; `docs/research/m4/manifest.json`;
  script `scripts/research/audit_m4_data.py`; S3-013 added (blocked on human
  GPU-spend approval). PAT revalidated 200; push pending owner request.

## 2026-11-25/26 — M2c-COUNT (S3-013)

- H7 approved by owner 2026-11-23: one targeted M2c arm, <=2 T4h, gate v2 unchanged.
- Pre-registration `docs/M2C_LAUNCH.md`: one-sided overprediction count loss
  (same weight 2.0), 4-epoch continuation from M2b e6 at lr 2e-6.
- 0-GPU screen first (pre-registered): e6 control reproduced exactly; primary
  e2+e6 blend F1 .3353, count .3472, split .0699, merge .0647 => SCREEN_FAIL.
- Implementation: `losses.py` mode (default symmetric), config SHA 19ad137b,
  runner db96eb5c, bundle 0bdf0d53 (68 entries), parent dataset
  `bikasash/he-dapi-m2b-e6-seed` (e6 sha 27a7bb5e).
- Focused 8 passed; full fast suite 148 passed 1 skipped 4 deselected; CPU
  smoke resumed e6 start_epoch 0 with finite instance/count losses.
- Preflight SAFE 14:21Z; kernel `bikasash/he-dapi-m2c-count-512` v1 RUNNING
  14:22Z -> COMPLETE 14:54:29Z, ~1934s = 0.54 T4h (cap 1.5; H7 2.0).
- Parent G+D+aux_head(4ch)+optimizers verified; pulled 4 checkpoints to
  `/home/bikash/kaggle_m2c_output`; budget 4.36/9 T4h.
- Object eval running: full-field val1024/stride-10 StarDist, all 4 epochs;
  logs `logs/m2c_eval/`; verdict pending.
- Result: **DO_NOT_PROMOTE**. e1 .3493/.3960/.0702/.0669, e2 .3442/.4098/.0709/.0664,
  e3 .3428/.3955/.0709/.0669, e4 .3494/.4192/.0724/.0658 (F1/count/split/merge).
  All fail count+split+merge; p99/blank/density pass. Count worsened vs e6
  (.3277 -> .3955-.4192); absolute merges rose 4157 -> 4368-4402. Evidence:
  `docs/research/M2C_RESULT.md` (64084ba4), eval JSONs a1cb0323/ba4d1de2/
  c9907012/afa7485a. Budget 4.36/9 T4h. S3-013 done; no extension/promotion.
