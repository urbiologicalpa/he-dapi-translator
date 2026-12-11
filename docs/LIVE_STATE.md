# LIVE STATE — 2026-11-19 07:40 UTC

> **Canonical strategy/decisions: [`docs/PLAN.md`](PLAN.md) v2.0.**
> **Read this file first after any WSL crash, reboot, or "what is running?" question.**
> It is the source of truth for the active run. Update it **before** launching and
> **after** every exit/crash. Do not rely on memory or assumptions.
>
> Machine: WSL2, 3.7GB RAM, 1GB swap, no GPU, 4c/8t i5-10210U.
> Repo: `/home/bikash/he-dapi-translator`.

---

## 2026-12-11 02:08 UTC — S3-050 R3B BATTERY COMPLETE (REPORT-ONLY)

- 63 rows x 4 arms = 252 records; 245 OK, 7 frozen-rule INELIGIBLE; wall
  **809.67 s**; peak **1,134,408 KiB (1,107.8 MiB)** < amended 1280 MiB; 0 T4h;
  preflight SAFE. Result sha256 `4f9421dc…`; memo `3c8c3aa9…`.
- Headline: blank 0 detected nuclei in 63/63; deletion (n=61) P 0.956 / R 0.373 /
  edited-mask 4.95%; insertion (n=58) P 0.989 / R 0.364 / inserted-mask 1.79%;
  shuffle (n=63) F1 0.481.
- Interpretation: no blank-output hallucination at detector level; low recall
  across arms is consistent with the H&E proxy missing synthetic nuclei, so it is
  not evidence of structural faithfulness. No claim/promotion; S3-036 unresolved.

## 2026-12-11 01:55 UTC — S3-050: SMOKE PASSED; FULL R3B BATTERY LAUNCHING

- Smoke: exit 0, 4 arms, 36 s, peak **1,090,664 KiB (1,065.1 MiB)**, preflight
  SAFE; output `docs/research/s4/reverse/r3b/r3b_smoke_20261210.json`.
- 41.1 MiB over D19's 1024 MiB -> `D19_AMENDMENT_20261211.md` sets 1280 MiB for
  this diagnostic only (frozen rule/authorization hashes unchanged).
- Full command: `PYTHONPATH=.:packages/he-dapi/src TF_CPP_MIN_LOG_LEVEL=2
  scripts/research/s4_r3b_run.py --execute --authorize 892029cd…`.
  Output `docs/research/s4/reverse/r3b/r3b_20261210.json`; log
  `logs/r3b_full_20261211.log`; 0 T4h, one attempt, no resume.
- Stop: OOM, SwapFree <300 MiB, hash mismatch, non-determinism.

## 2026-12-10 16:30 UTC — S3-050: R3B RUNNER BUILT; 1-ROW SMOKE LAUNCHING

- Runner `scripts/research/s4_r3b_run.py` sha256 `baafbe40…`; wiring tests
  `tests/test_r3b_run_wiring.py` sha256 `81ed9be4…` (**8 passed**). `--execute`
  and `--smoke` require `--authorize 892029cd…`; runner re-runs
  `crash_guard --preflight` and refuses unless `RESULT: SAFE`.
- Why smoke: frozen envelope is **≤1 GiB RSS**; measure peak before 63×4.
- Command: `PYTHONPATH=.:packages/he-dapi/src TF_CPP_MIN_LOG_LEVEL=2
  scripts/research/s4_r3b_run.py --smoke --authorize 892029cd…` (row 0, four arms).
- Stop rules: OOM, SwapFree <300 MB, non-SAFE preflight, hash mismatch.
- This is a 1-row technical smoke, not the battery; no primary result claimed.

## 2026-12-10 15:55 UTC — S6-003 PRIMITIVES DONE; RUNNER + RAM DECISION PENDING

- Implemented in `scripts/research/s4_r3b.py` (sha256 `f9b122b2…`): eligibility,
  blank, deletion ring-median, insertion grid, shuffle, edited/unchanged masks,
  report-only metrics + bootstrap. `tests/test_r3b_perturbations.py`
  (sha256 `28417079…`): **9 passed**; synthetic self-check PASS (18 checks).
- **Execution runner still absent.** `s4_r3b.py` imports no model/H5 and
  `--execute` always raises `EXECUTION_NOT_AUTHORIZED`; nothing was inferred.
- Preflight SAFE but **SwapFree 659 MB**; the frozen ≤1 GiB RSS envelope is
  unverified for TF/torch CPU. Need a 1-row smoke; if it exceeds 1 GiB the owner
  must amend D19 or stop. **No inference has run.**

## 2026-12-10 15:27 UTC — OWNER APPROVED D09 + H1 ATTESTATION; SPRINT 06 OPEN

- **D09 frozen** from measured H5 evidence: `FROZEN_RULE_20261210.json`
  sha256 `892029cd…`; authorization `AUTHORIZATION_20261210.md`; 63/63 rows
  eligible; nucleus r p50 9.77 px; ring 2–6 px; CPU window approved (D19).
- **H1 owner attestation** recorded: `docs/review_protocol/OWNER_APPROVAL_20261210.md`
  sha256 `7829436d…`. Signatures/OSF/ethics deferred to pre-product-build;
  `protocol.json` stays DRAFT; H1 not closed; no reader enrollment.
- **S6 open:** ledger 76 tasks VALID. S6-002 done; S6-001 (H1 packet) active.
  S6-003 = implement R3B battery then run (0 T4h, ≤1 GiB, ≤12 h) after SAFE
  preflight. **No R3B inference has run** — skeleton still refuses `--execute`.
- Non-waivables unchanged: no gate-v2 lowering, no test945, no promotion/publish,
  no GPU over cap, no fabricated signatures.

## 2026-12-10 06:45 UTC — CI FIXED GREEN; R3B WINDOW APPROVED, FREEZE PENDING

- **CI green on `e39bafe`.** `guards` and `cd-staging` both pass. Fixes: secret
  scan `hf_[A-Za-z0-9]{30,}` (stops matching `hf_distribution` test name);
  smoke `PYTHONPATH=.:packages/he-dapi/src`; smokes accept fail-closed
  `/health` 503 (`MODEL_NOT_READY`) when weights are absent.
- **S3-050:** owner approved the R3B **CPU window** (D19 partial). Execution
  still blocked: D01–D20 value freeze (D09 six items), new frozen-rule hash,
  dated authorization, SAFE preflight. Request doc:
  `docs/research/s4/reverse/r3b/OWNER_FREEZE_REQUEST_20261210.md`
  sha256 `8bf281eb…`. No inference launched.
- **H1 review path:** `docs/review_protocol/README.md`,
  `protocol.json` (v0.3 DRAFT), `docs/research/s4/review/R4_PROTOCOL_V1_DRAFT.md`,
  `H1_PATHOLOGIST_RECRUITMENT_PACK.md`, `PILOT_PACK_PLAN.md`, `P0_CHECKLIST.md`.
  H1 needs two human signatures + OSF id + ethics/DUA + readers + blinding PASS.

## 2026-12-10 06:05 UTC — SPRINT 05 CLOSEOUT; push resolved; gates still human

- **No active heavy job.** Sprint 05 (0-GPU) closed: S5-001..S5-008.
  Host QA SAFE (241 passed), Kaggle read-only 4.36/9 T4h (0 spend), claims
  reconciliation 10 SUPPORTED/6 PARTIAL/3 NOT_ASSESSED, decision memo
  R3B→R5 at 0 T4h, artifact integrity 680/680 OK, run registry R-013..R-018
  + R-012 cross-ref, P0-4a pins reconciled.
- **Git sync RESOLVED.** PAT refreshed by owner: API 200, repo permissions
  `push/admin` true. Pushed `31400c8..e24a9f7`; `main == origin/main`.
  GitHub reported the push bypassed required check `resource-guards` (admin);
  re-run CI on `e24a9f7` if the check must be enforced.
- **Still human-gated (unchanged by design):** H1 (protocol/S2-006), H4
  (test945), H5 (promotion/claim). S3-050 R3B execution needs owner freeze of
  D01–D20 (esp D09) + a fresh CPU inference window; R5 ≤4 h. No GPU arm
  authorized; 4.64 T4h remain.
- **Independent blocks (technical, not agent-fixable):** S3-036 reverse ONNX
  parity FAIL; S3-012 M3 ruled out; S3-022 INCONCLUSIVE/no H8.

## 2026-12-10 05:09 UTC — RECOVERY / HANDOFF TRACE; no active job; git sync

- **No active heavy job.** Last scientific exits: R1-B COMPLETE (FID 177.873841,
  LPIPS 0.458424, identity EQUAL, all 649 checksums verified) and R3A cached
  audit COMPLETE (`CACHE_INCOMPLETE`/`DO_NOT_PROMOTE`). `pgrep` shows no
  `s4_*`/training process; preflight SAFE 05:06Z (C: 14591MB, SwapFree 1016MB,
  MemAvailable 2524MB; known corrupt ch2 checkpoint warning only).
- **Trace of prior agent work since last commit (`cb984f3`, 2026-11-21):**
  Sprint 02 diagnostics S3-014..S3-021; Sprint 03 D-A/D-C/R1 (S3-023/024/038);
  Sprint 04 bidirectional S3-028..S3-048: R1-B perf provenance, reverse ONNX
  forward PASS/reverse FAIL (no tolerance change), D-A-R INCONCLUSIVE, R1-B
  COMPLETE, R3A cached audit, R4 fail-closed remediation, P0-4a provenance,
  P0-4b structural QC, P0-3 WSI worker, reverse quality/QC gate proposal.
  All of this was left **uncommitted** (34 modified tracked files + 76 untracked
  entries) with **2 local commits ahead of `origin/main`**.
- **Open tasks:** S3-049 (P0-4c deterministic output-QC) in_progress/ml-engineer;
  S3-050 (R3B paired counterfactual prep) in_progress/eval-auditor (prep only,
  execution needs a new owner inference window); S2-006 todo/review-coordinator
  blocked on H1. Four tasks blocked (S3-007 push, S3-012, S3-022, S3-036).
- **Agent bandwidth:** 9 role agents; only 2 active + 1 todo, 4 blocked. The
  bottleneck is human gates (H1/H4/H5) and the 9 T4h cap (4.36 used), not agent
  headcount. **No new agents, MCP servers, or tools recruited this session.**
- **Git sync:** `~/.github_pat` API 200; local `main` ahead 2, behind 0. This
  session extends `.gitignore` to stop `*.npy/*.npz/*.onnx/*.tmp`,
  `row_results_*`, `predictions_*`, `features_*`, and `data/test/` from being
  committed, then commits code/docs/tests only (no data/logs/checkpoints) and
  pushes non-force. Production deploy approval is **not** auto-approved.
- **Git push BLOCKED:** local commit `520f4c5` created; `git push origin main`
  returns **403 "Permission to urbiologicalpa/he-dapi-translator.git denied to
  urbiologicalpa"**. Read/clone with the same token works; write is denied. No
  alternate GitHub credential exists on host (`gh` absent; only `~/.github_pat`
  mode 600). **Owner action:** refresh the PAT with Contents: Read and write
  (fine-grained) or `repo` scope (classic), then `git push origin main`.
  Local `main` is now 3 commits ahead of `origin/main`.
- **Verification:** fast suite **241 passed, 1 skipped, 4 deselected** (17.30s)
  with `HE_DAPI_TEST_MEM_MB=3000 bash scripts/run_tests.sh -q`.

## 2026-12-08 08:33 UTC — R1-B COMPLETE; S3-042 R3A cached audit launch

- **R1-B final:** COMPLETE, n=630, identity EQUAL, FID **177.873841**, LPIPS
  **0.458424**. Result `docs/research/s4/reverse/r1b/r1b_20261207.json`
  SHA-256 `71451147b9e66e90e7a4149987dac3121955a70e9994c14b33f583f808eefaf8`;
  all 649 checksum entries verified. Peak LPIPS RSS 838.52 MiB <1 GiB.
  Measurement only; no quality threshold, promotion, or checkpoint selection.
- **R4:** S3-043 dry run found fail-closed gaps; S3-044 remediation complete.
  Independent focused 44/44 and full suite 176 passed. Protocol remains DRAFT;
  H1/readers/real unblinding unchanged.
- **R3A authorization:** fixed cached-only analysis, no model/image inference.
  No heavy job active. Preflight SAFE 08:32:48Z: SwapFree 1227 MB,
  MemAvailable 1609 MB, C: 16035 MB.
- **Frozen contract:** `docs/research/s4/reverse/r3a/PREP.md` SHA-256
  `25b8baa7d46f3d27a308e89fb462e86c367277d83553e11e2de759a1ab2485a7`;
  runner `scripts/research/s4_r3a.py` SHA-256
  `0739f8dcb5e1dacdaa3d0d7f76667fc5c4ed762035029a6a91c12315cb45d457`;
  launcher SHA-256 `34b3fc815d962a39737d199c6628fd188092376487bb73735f9edeea0d3f24e5`;
  rule `e45139930b4e70efe2d775a0c5ebccdf0a7556ae1a80c5075cbed5f7be5e5a68`.
- **Exact command:** `bash scripts/research/s4_r3a.sh --execute`
- **Bound result:** raw selected-generator val1024/63 cache is 0/63, so output
  must be `CACHE_INCOMPLETE` / `DO_NOT_PROMOTE`, limited to reproducible P0.5
  metrics/bootstrap and four P0.6 localization records. Human/image-only fields
  remain null; zero flags are not zero hallucination. No new inference.
- **Outputs:** `r3a_20261208.json`, per-image JSONL, run manifest, SHA256SUMS,
  execution log and supervisor time under `docs/research/s4/reverse/r3a/`.
  <=512 MiB, <=30 min, one fixed result; no resume/overwrite/altered retry.

## 2026-12-07 17:31 UTC — S3-039 reverse R1-B frozen CPU execution launch

- **Prior exits:** R1 INCONCLUSIVE (identity EQUAL; missing work directory);
  S3-041 ONNX operator diagnostic INCONCLUSIVE before ORT provenance; original
  reverse ONNX FAIL unchanged. No heavy job is active. Preflight SAFE 17:30:21Z:
  SwapFree 1561 MB, MemAvailable 1298 MB, C: 21039 MB.
- **Owner authorization:** fresh explicit approval for one R1-B <=12 h CPU run,
  sequential after S3-041. This is a distinct directory-initialization-only
  contract, not an R1 resume. No GPU/Kaggle/network/test945/publish/deploy.
- **Frozen contract:** `docs/research/s4/reverse/r1b/PREP.md` SHA-256
  `960f4646d5d71d62c5ff6a2f1f942fc737589c43d663c2057d4f122aa2566c16`;
  supervisor `scripts/research/s4_r1b.py` SHA-256
  `1eeea8a122abaead76adf861aed7ebab63aa5dbe48d085a1d08943d10e6f7f9b`;
  launcher `scripts/research/s4_r1b.sh` SHA-256
  `23b1ab7d9539f134cef128a048963d3630e400fdcf5e07ffa19e729da6fb4bfa`;
  implementation rule `1f90cd30d1a3c5c7c47807f3ebcedc86f4bb0d0e385e4c1468227140d568fafd`;
  frozen scientific runner and all inputs/metrics unchanged.
- **Exact command:** `bash scripts/research/s4_r1b.sh --execute`
- **Sole change:** create/validate `work_20261207` before identity/predict/FID/
  LPIPS workers. Four separate process groups, <=1 GiB RSS, <=12 h. Complete
  n=630 finite FID/LPIPS required or INCONCLUSIVE; no quality threshold.
- **Outputs:** separate `docs/research/s4/reverse/r1b/r1b_20261207*`, identity,
  predictions/features/per-image records, work records, phase logs/times,
  manifest and checksums in PREP. Nohup operational log
  `/tmp/opencode/s4_r1b_nohup.log`. No original R1 output is read or modified.
- **Stop/resume:** first fixed result or any implementation/hash/directory/row/
  metric/resource/worker/timeout failure. No resume, overwrite, altered retry,
  second R1-B run, threshold tuning, or checkpoint shopping.
- **PID/monitor:** launcher PID **140760**, supervisor PID 140806, Python parent
  PID 140808; started 17:30:47Z. Monitor `ps -p 140760 -o pid,etime,rss,cmd`
  and `pgrep -af s4_r1b`; nohup log `/tmp/opencode/s4_r1b_nohup.log`. After exit,
  verify result/hashes and update ledger/TRACKER. No automatic next run.

## 2026-12-07 14:22 UTC — S3-041 instrumented reverse ONNX operator diagnostic launch

- **Prior exits:** R1 closed INCONCLUSIVE (identity EQUAL; missing work
  directory); R1-B is owner-approved but queued. No heavy process is active.
  Preflight SAFE 14:21:20Z: SwapFree 1233 MB, MemAvailable 1297 MB, C: 13201 MB.
- **Owner authorization:** one instrumented same-checkpoint/fixture diagnostic,
  executing before R1-B. Original reverse ONNX FAIL is unchanged; this is not a
  parity retry, tolerance study, export fix, or model-quality test.
- **Frozen contract:** `docs/research/s4/product/onnx/operator/PREP.md` SHA-256
  `a623c834c71368bc4a5d674378325d6b81ec64bc85bb1dc3b157775e1355b6fd`;
  runner `scripts/research/s4_s041_onnx_operator.py` SHA-256
  `af467ffd5037478392db6f1fd8a0ec9c7686f24758faddb6b3623992f546e463`;
  rule `cb5e6189f75714571fca982f34a9f19b9e4ed5ba547cf5ce67d9ae43cd89fba9`.
- **Exact command:**
  `/usr/bin/time -v -o docs/research/s4/product/onnx/operator/time.txt timeout --signal=TERM --kill-after=30s 55m env PYTHONDONTWRITEBYTECODE=1 PYTHONHASHSEED=0 PYTHONPATH=.:packages/he-dapi/src CUDA_VISIBLE_DEVICES="" HF_HUB_OFFLINE=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 .venv/bin/python scripts/research/s4_s041_onnx_operator.py --execute > docs/research/s4/product/onnx/operator/execution.log 2>&1`
- **Protocol:** one explicit PyTorch capture, one instrumented export, one ORT
  run; nodes 0–21,23,25 compared in topological order with unchanged shape/
  FP32/finite/allclose/max/mean gates; original final outputs must reproduce
  bitwise. <=1 GiB RSS, <=55 min, ~430 MiB outputs. No second run.
- **Outputs:** `docs/research/s4/product/onnx/operator/result.json`, diagnostic
  ONNX, per-node arrays, execution log and time. `DIVERGENCE_LOCALIZED` only if
  all provenance/reproduction checks pass; otherwise INCONCLUSIVE.
- **Next:** verify operator finding, then launch owner-approved R1-B
  `bash scripts/research/s4_r1b.sh --execute` after its own entry/preflight.

## 2026-12-07 13:42 UTC — S3-038 reverse R1 frozen CPU execution launch

- **Prior exits:** P0-2 forward PASS/reverse FAIL; D-A-R closed INCONCLUSIVE
  after 9/63 rows. No heavy process is active. Preflight SAFE 13:41:45Z:
  SwapFree 1073 MB, MemAvailable 1618 MB, C: 12638 MB. No GPU/Kaggle/network/
  test945/publish/deploy.
- **Owner authorization:** one <=12 h R1 CPU/model-load window, sequential after
  D-A-R. Execution is via `nohup` so an interactive delegation cannot cancel it.
- **Frozen contract:** `docs/research/s4/reverse/r1/PREP.md` SHA-256
  `cc40c25341acddddcbca2d126f18e09f2e24867a681854190474ce3e7a47acc1`;
  runner `scripts/research/s4_r1.py` SHA-256
  `aeef02febaa93a8bdd53e4ad270878eb2c011a7f24c71bdc520f17d16c033715`;
  launcher `scripts/research/s4_r1.sh` SHA-256
  `7c12f6c4dc20e2114c0a6a9b3ce99f89e9075ea2e56cd39308728c5aac10d9cb`;
  science rule `4c4505fbe7c3f2039bb5eb0547fc7f14d1399b3bfb898879ef4d2d32c423033c`.
- **Exact command:** `bash scripts/research/s4_r1.sh --execute`
- **Protocol:** identity -> selected-generator predict all 630 rows -> FID ->
  LPIPS, four separate reaped process groups; metric weights local/offline;
  <=1 GiB job-tree RSS and <=12 h. Expected predictions ~1.85 GiB on disk;
  C: headroom remains above the 8192 MB gate.
- **Outputs:** `docs/research/s4/reverse/r1/r1_20261207.json`, identity JSON,
  predictions/features/per-image records, phase logs/times, run manifest and
  checksums listed in PREP. Nohup operational log `/tmp/opencode/s4_r1_nohup.log`.
- **Stop/resume:** first fixed result or any hash/row/metric/resource/worker/
  timeout failure; INCONCLUSIVE on technical stop. No resume, overwrite, altered
  retry, second run, threshold tuning, or checkpoint shopping.
- **PID/monitor:** launcher PID **133490**, supervisor PID 133530, Python parent
  PID 133532; started 13:42:14Z. Nohup log `/tmp/opencode/s4_r1_nohup.log`;
  phase logs under `docs/research/s4/reverse/r1/`. Monitor with
  `ps -p 133490 -o pid,etime,rss,cmd` and `pgrep -af s4_r1`. Next action after
  exit: verify result/hashes and update ledger/TRACKER; no automatic next run.

## 2026-12-07 13:25 UTC — S3-037 D-A-R closed INCONCLUSIVE; S3-038 R1 preparation

- **D-A-R final:** INCONCLUSIVE — interrupted technical stop, cause UNKNOWN.
  9/63 rows completed; row-90 detector cache is audit-only; aggregate control/
  oracle readouts N/A. No resume, altered retry, or partial extrapolation.
  Result `docs/research/s4/forward/dar/oracle_decode_20261205.json` SHA-256
  `004da7c1b06459e61d15020544e971071c2792116256036b349da0f11b3191d4`;
  report `DAR_RESULT.md` SHA-256
  `4805a5c02265345e220c2da117a43fff79796a4812e452c3b0a30a7eea36d509`.
  Peak job-tree RSS 978.10 MiB (<1 GiB). H-A remains unresolved.
- **P0-2:** forward ONNX PASS; reverse FAIL mandatory `np.allclose`; S3-036
  remains blocked for separate diagnosis. No reverse ONNX integration.
- **Now:** S3-038 reverse R1 selected-generator identity + direct full-val630
  perceptual provenance is in preparation. Owner already approved <=12 h CPU;
  execution still needs exact LIVE_STATE command and fresh SAFE preflight.
  No heavy job is active. GPU remains 4.36/9 T4h; H1 owner outreach remains a
  human action with protocol DRAFT and no candidate/signature.

## 2026-12-07 12:30 UTC — S3-037 D-A-R frozen CPU diagnostic launch

- **Recovered state:** P0-2 executed once on 2026-12-05: forward ONNX PASS;
  reverse FAIL (mandatory `np.allclose`), no retry; S3-036 remains blocked for a
  separate diagnosis. No P0-2/D-A-R/heavy process is active. D-A-R is independent
  and is the next owner-approved CPU job.
- **Authorization/host:** owner approved one <=12 h D-A-R window. host-safety-qa
  returned **GO** at 12:29Z; fresh preflight SAFE (MemAvailable ~1073 MB,
  SwapFree ~1642 MB, C: ~16.1 GB). No GPU/Kaggle/network/test945/promotion/git.
- **Frozen contract:** `docs/research/s4/forward/dar/PREP.md` SHA-256
  `56b7fcb08b49b7c44b8f1d9ef0e22f03329e968ab2f5b74bb73e96c8ac0c076c`;
  `scripts/research/s4_dar.py` SHA-256
  `9254f84b7e60874a02d6d1c8c23bdef311aa5d88c8f8f3e88358a18d4173b8d5`;
  `scripts/research/s4_dar.sh` SHA-256
  `f6b4a52335b018dc2f6e0b3f2950009f800e51c98e836d0d3fb3d25326fe17d1`;
  implementation rule `759b9daaa024c3d6a576e07dd382f63ce288fbd9f44bfb6e3bb268b9b8bc4d51`;
  original science rule `88805b0e…ba2b6` unchanged.
- **Exact command:** `bash scripts/research/s4_dar.sh --execute`.
  Generator, detector, and decode run in separate reaped processes; <=1 GiB
  job-tree RSS, <=20 min/row, <=12 h total. Only original row-0 cache
  `29309a2e…dcff` may be reused. Old stopped artifacts remain read-only.
- **Outputs:** new dated `oracle_decode_20261205.json`, per-image/GT JSONL,
  `.SHA256SUMS`, run manifest, execution JSONL, caches/generated/row-results/
  processes and supervisor time files under `docs/research/s4/forward/dar/`.
  All were absent before launch.
- **Stop/resume:** stop after the first fixed 63-row result or any hash/cache/
  control/parity/resource/worker/timeout failure. Technical stop = INCONCLUSIVE.
  **No resume, no overwrite, no altered retry, no second scientific run.**
- **Next:** verify result/hashes and update ledger. Reverse R1 (S3-038) may start
  only after D-A-R exits, a fresh host review, and its own exact LIVE_STATE entry.

## 2026-12-05 12:17 UTC — S3-036 P0-2 ONNX execution launch

- **Authorization:** owner approved sequential CPU jobs; P0-2 executes first.
  No other heavy job is active. Preflight SAFE 12:16:53Z: SwapFree 1704 MB,
  MemAvailable 1220 MB, C: 17105 MB. No GPU/Kaggle/network/publish/deploy/test945.
- **Frozen contract:** `docs/research/s4/product/onnx/PREP.md` SHA-256
  `ff6e5ea92b27b3e283579e826212be56db2a97e5f1571564ff3c7afdf57af6d7`;
  runner `scripts/research/s4_p02_onnx.py` SHA-256
  `bb8f9d4632955cd0456a13752706ab43b85a42cc15e685c957c4fe62b2797ccb`;
  rule SHA-256 `2da8aaab3057ec3dad0ee3edc1a7b463713a314a475fb2ebd8206b517e5932a8`.
  Forward SHA `849697d7…f8891a`; reverse SHA `8d275c83…f802c`; FP32 opset17,
  static 512px, max abs diff <=1e-5, mean abs <=1e-6, <=1024 MiB, <=55 min per
  direction and <=2 h total. Reverse starts only after forward PASS.
- **Forward exact command:**
  `/usr/bin/time -v -o docs/research/s4/product/onnx/he2dapi/time.txt timeout --signal=TERM --kill-after=30s 55m env PYTHONDONTWRITEBYTECODE=1 PYTHONHASHSEED=0 PYTHONPATH=.:packages/he-dapi/src CUDA_VISIBLE_DEVICES="" HF_HUB_OFFLINE=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 .venv/bin/python scripts/research/s4_p02_onnx.py --direction he2dapi --execute > docs/research/s4/product/onnx/he2dapi/execution.log 2>&1`
- **Reverse exact command (only after forward PASS):**
  `/usr/bin/time -v -o docs/research/s4/product/onnx/dapi2he/time.txt timeout --signal=TERM --kill-after=30s 55m env PYTHONDONTWRITEBYTECODE=1 PYTHONHASHSEED=0 PYTHONPATH=.:packages/he-dapi/src CUDA_VISIBLE_DEVICES="" HF_HUB_OFFLINE=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 .venv/bin/python scripts/research/s4_p02_onnx.py --direction dapi2he --execute > docs/research/s4/product/onnx/dapi2he/execution.log 2>&1`
- **Outputs:** per-direction `selected_fp32.onnx`, `result.json`, fixture/input
  and raw output NPYs, `execution.log`, `time.txt` under
  `docs/research/s4/product/onnx/`. Stop after first complete result per
  direction or any failure; no altered retry/resume. Forward failure blocks
  reverse. Partial/unbound ONNX is audit-only.
- **Next after completion:** record verdicts/hashes; if P0-2 closes, execute the
  already prepared D-A-R `bash scripts/research/s4_dar.sh --execute` only after
  a new LIVE_STATE entry and fresh SAFE preflight.

## 2026-12-05 10:59 UTC — Sprint 04 owner resource decisions; P0-2/D-A-R preparation

- **Owner decisions:** approve sequential P0-2 ONNX, D-A-R <=12 h, and reverse
  R1 <=12 h CPU jobs; retain GPU cap **9 T4h** (4.36 used); owner will lead
  pathologist outreach using `docs/review_protocol/H1_PATHOLOGIST_RECRUITMENT_PACK.md`.
  No GPU run, publication, production, H1 signature, or test945 is approved.
- **Completed:** S3-028 recruitment pack; S3-029 reverse baseline audit
  (Stage2.5b e20, DO_NOT_PROMOTE); S3-030 product audit; S3-031 budget scenarios;
  S3-032 integrated plan; S3-033 execution decision; S3-034 local bidirectional
  package/same-SHA repair (0.1.3 builds unpublished); S3-035 R2 parity PASS.
  Independent full suite **176 passed, 1 skipped, 4 deselected**.
- **Now preparing:** S3-036 exact selected-artifact ONNX export/parity and
  S3-037 separate-process D-A-R. Execution order is **P0-2 -> D-A-R -> R1**,
  one heavy job at a time, <=1 GiB job-tree RSS. Exact commands must be entered
  in LIVE_STATE before each execution. S3-038 R1 remains queued.
- **Preflight:** SAFE 10:59:30Z; SwapFree 1806 MB, MemAvailable 1146 MB,
  C: 17249 MB. Known corrupt ch2 checkpoint warning only.
- **H1:** owner accepted human outreach responsibility R0=2026-12-05. No
  candidate/contact/selection/signature exists; protocol remains DRAFT.
  Realistic H1 window 4–6 weeks, not an agent deliverable.

## 2026-12-05 03:20 UTC — Sprint 04 bidirectional product sprint launched

- Owner directed expanded scope: both forward and reverse product tracks,
  production hardening, research/production budget planning, and pathologist
  recruitment/H1 logistics. Plan: `docs/program/SPRINT-04_PLAN.md` SHA-256
  `0b2cd90719bf14570f0d0dea8411557731fadcea73f844f247256625584dd2b4`.
- **Preflight SAFE:** SwapFree 1904 MB, MemAvailable 1228 MB, C: 19071 MB free;
  no active training/GPU jobs. Known 0-byte ch2 checkpoint warning remains.
- Launched 0-GPU S3-028 (pathologist/H1 readiness), S3-029 (reverse evidence),
  S3-030 (bidirectional product/same-SHA/UAT), and S3-031 (budget scenarios).
  S3-032 integrated research plan and S3-033 PM execution gate follow.
- **No human approval is simulated:** protocol signature, pathologist selection/
  enrollment, test945, promotion, production deploy, and GPU spend remain gated.
  No external recruiter/reader contact or Kaggle push/pull is authorized by this
  launch. Current Stage 3 use remains 4.36/9 T4h.

## 2026-11-30 07:57 UTC — D-A INCONCLUSIVE; D-C repaired; legacy baseline complete

- **No active run/process.** S3-010, S3-023, S3-024, and S3-027 are done. GPU remains
  **4.36/9 T4h**; no Kaggle/GPU/test945/promotion/commit/push occurred. The only
  ready task is S2-006, which remains blocked on human H1 protocol approval.
- **D-A (S3-023): INCONCLUSIVE — technical/resource stop.** The single frozen
  run stopped after 1/63 rows at peak RSS 1285.9 MiB (>1 GiB). Row-0 parity
  passed; aggregate control/oracle readouts were not reached. Report:
  `docs/research/s2_diag/eval/da/ORACLE_DECODE_RESULT.md` SHA-256 `c40cf24e28…f789a7`.
  Do not extrapolate row 0 or rerun with altered code/science. The non-oracle
  decoder branch is not open.
- **D-C (S3-024): correctness repair complete.** `src/models/train_paired.py`
  now routes the existing `separation` target; no loss formula/config changed.
  Focused 16 passed; full fast suite **156 passed, 1 skipped, 4 deselected**.
  This is not model-efficacy evidence or authorization to retrain.
- **S3-027 baseline complete:** `docs/research/LEGACY_BASELINE_TECHNICAL_REPORT.md`
  SHA-256 `fd0cc639d7…050ce6f` and `docs/MODEL_CARD_LEGACY_ADDENDUM.md`
  SHA-256 `679e226654…879f1`. Legacy e200 remains control/default,
  non-promoted, non-clinical; H1/H4/H5 pending.
- **Adjudication:** `docs/research/S3_DA_ADJUDICATION.md` SHA-256
  `116212413c…ddf54`. S3-022 stays blocked: no full-gate directional prediction
  and no H8. Next model work requires a new evidence-backed pre-registration;
  current program branch is stop-and-report, not another arm.

## 2026-11-30 07:03 UTC — S3-023 D-A frozen CPU diagnostic launch

- **Task:** S3-023, one fixed 0-GPU pre-NMS oracle decode; owner eval-auditor.
  S3-009/S3-021 are done; S3-024 D-C wiring repair is done (16 focused tests
  passed). No GPU/Kaggle/test945/promotion is authorized.
- **Preflight:** SAFE at 07:03:33Z; SwapFree 1873 MB, MemAvailable 1397 MB,
  C: 17390 MB free. Known 0-byte ch2 checkpoint warning only; no active jobs.
- **Frozen rule:** `docs/research/s2_diag/research/HYPOTHESIS_MATRIX.md` §5,
  rule SHA-256 `88805b0e692092b25dc1d0ce2406b35a1b111450a61ad5c66d6f2abaf85ba2b6`.
  M2-CAL e5 checkpoint SHA-256
  `0d0d5e81bb712bf3d9d07e9325a0680789916f6b5b75520e461bf3f63af4a82b`;
  registered val1024 rows 0,10,...,620; generated p=0.5/NMS=0.3; frozen GT;
  identical raw candidates; no sweep or second scientific run.
- **Script:** `scripts/research/s2_oracle_decode.py` SHA-256
  `d39b71fd5bc70c9c4170c9d34bef4b234f81ec5a52abaf76aa8fe46d9d46bed3`.
  Preparation: `docs/research/s2_diag/eval/da/PREP.md` SHA-256
  `f31fa5ac9cfb3b9cc91673ba5bbcf5ff55518317f3d3b29e4e90115bb30d22b6`.
- **Exact command:**
  `PYTHONPATH=. PYTHONDONTWRITEBYTECODE=1 CUDA_VISIBLE_DEVICES="" OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 TF_NUM_INTRAOP_THREADS=1 TF_NUM_INTEROP_THREADS=1 /usr/bin/time -v /home/bikash/.venvs/he-dapi-eval/bin/python scripts/research/s2_oracle_decode.py --execute`
- **Outputs:** `docs/research/s2_diag/eval/da/oracle_decode_20261130.json`,
  `_per_image.jsonl`, `_gt_objects.jsonl`, `.SHA256SUMS`, and atomic row caches
  under `docs/research/s2_diag/eval/da/cache/`. Cache was empty; regeneration
  from the pinned inputs is required. Runtime/peak RSS UNKNOWN; target <=768
  MiB, hard stop 1 GiB.
- **Resume:** after a technical/resource stop only, rerun the identical command;
  validated atomic row caches may be reused. Hash/protocol/cache mismatch,
  control non-parity, RSS >1 GiB, or incomplete 63 rows = stop/INCONCLUSIVE.
  No altered-parameter retry. Stop after the first complete result.

## 2026-11-30 06:33 UTC — Sprint 02 diagnostics complete; host resource stop (S3-021)

- **No active training, Kaggle job, detector eval, or output pull.** Stage GPU
  remains **4.36/9 T4h**. No test945, promotion, claim upgrade, commit, or push.
- Completed and verified S3-014/015/016/017/019/020. Key findings: separation
  targets are dropped before the loss (H-C correctness defect); training target
  centres are **1.8366x** eval GT (H-B mismatch); M2-CAL-e5/p0.5 passes
  count/density/split/merge but fails F1, so the fixed **D-A oracle decode** is
  the next diagnostic. No arm predicts every gate-v2 item; **S3-022/H8 not
  justified**.
- Decision: `docs/research/S2_DECISION.md` SHA-256 `07575581c8…83140d`.
  Full-gate mechanism **INCONCLUSIVE**; legacy e200 remains control/default,
  not a release-approved model. Next sprint: `docs/program/SPRINT-03_PLAN.md`
  SHA-256 `59f9587098…22ffeb`.
- **Host stop:** preflight 2026-11-30T06:32Z **BLOCKED**, SwapFree **0 MB**,
  MemAvailable 1347 MB, C: 17645 MB free. Owner approved **R1 2 GiB swapfile**,
  but sudo requires interactive authentication; no host mutation was applied.
  Owner must run:
  `sudo fallocate -l 2G /swapfile && sudo chmod 600 /swapfile && sudo mkswap /swapfile && sudo swapon /swapfile`
  then `bash scripts/crash_guard.sh --preflight`. Do not run D-A/model loads or
  further tests until SwapFree recovers and the host envelope passes.
- S3-009 and S3-021 remain `blocked` only for this host closure. After SAFE
  preflight: close S3-009/S3-021, then execute frozen D-A once and the D-C
  wiring correctness probe under `docs/program/SPRINT-03_PLAN.md`.

## 2026-11-26 04:20 UTC — M2c-COUNT COMPLETE: DO_NOT_PROMOTE (S3-013)

- Kernel `bikasash/he-dapi-m2c-count-512` v1 **COMPLETE** 2026-11-25 14:54:29Z,
  4/4 epochs, **1934 s = 0.54 T4h**. Parent e6 + G/D/4ch aux/optimizers
  verified, `start_epoch 0`. Pulled to
  `/home/bikash/kaggle_m2c_output/checkpoints/he2dapi_m2c_count_512/`.
- Full-field 1024 prior object eval (63 patches, StarDist, bootstrap 2000):
  - e1 F1 .3493, count .3960, density .9154, split .0702, merge .0669, p99 41.08
  - e2 F1 .3442, count .4098, density .9195, split .0709, merge .0664, p99 44.41
  - e3 F1 .3428, count .3955, density .9225, split .0709, merge .0669, p99 42.65
  - e4 F1 .3494, count .4192, density .9184, split .0724, merge .0658, p99 42.76
- **Verdict: DO_NOT_PROMOTE.** Every epoch fails count/split/merge; p99 and
  blank pass; density passes. F1 now clears the gate but count error worsened
  vs e6 (.3277 → .3955–.4192) and absolute merges rose (4157 → 4368–4402;
  pred_count 58990 → 61856–62966), so this is not a denominator artifact.
  One-sided loss is not the count lever at fixed capacity/weight.
- Result: `docs/research/M2C_RESULT.md` SHA-256 `64084ba4…09f057`; JSONs
  e1 `a1cb0323`, e2 `ba4d1de2`, e3 `c9907012`, e4 `afa7485a`.
- Budget **4.36/9 T4h** (4.64 left). No extension, no test945, no promotion.
  Next is a human decision (H5 / stop-and-report) or a new pre-registration;
  do not auto-launch another mechanism.

## 2026-11-25 14:27 UTC — M2c-COUNT 0-GPU SCREEN FAILED; T4 ARM LAUNCHED (S3-013)

- **Human gate H7 approved 2026-11-23** by owner: one targeted M2c GPU arm,
  ≤2.0 T4h, gate v2 unchanged, no test945, no promotion. Pre-registration:
  `docs/M2C_LAUNCH.md` (SHA-256 computed below).
- **0-GPU screen (pre-registered, same val63 protocol):** control (raw M2b e6)
  reproduced the stored metrics exactly (0 delta on F1/count/density/split/
  merge/p99/blank); primary `alpha=0.5` e2+e6 blend = F1 **0.3353**, count
  **0.3472 (fail)**, density 0.9259, split **0.0699 (fail)**, merge
  **0.0647 (fail)**, p99 50.78, blank 0 → **SCREEN_FAIL** (descriptive blends
  also fail). `docs/research/M2C_SCREEN.md`,
  `docs/research/m2c/screen_result.json` `c294106d…dcf683`.
- **One change vs M2b:** symmetric `ForegroundMassLoss` → one-sided
  overprediction hinge (`count_loss_mode: one_sided`, same weight 2.0);
  everything else fixed; 4-epoch continuation from M2b e6 at lr 2e-6 cosine.
- **Implementation:** `src/models/losses.py` + `train_paired.py` (default
  remains `symmetric`, so M2b/M2 reproduce); `configs/hemit_dapi_m2c_count_512.yaml`
  SHA `19ad137b…`; runner `scripts/kaggle/train_m2c_count_512.py` SHA
  `db96eb5c…`; code bundle `.tmp_kaggle_code_m2c/code_bundle.zip` SHA
  `0bdf0d53…` (68 entries). Parent `bikasash/he-dapi-m2b-e6-seed`
  `checkpoint_epoch6.pt` SHA `27a7bb5e…`; runner verifies G+D+4ch aux_head+
  optimizers before training.
- **Verification:** focused 8 passed; full fast suite **148 passed, 1 skipped,
  4 deselected** (`HE_DAPI_TEST_MEM_MB=3200`); CPU smoke 4 steps loaded the e6
  parent (`start_epoch 0`), finite `instance`/`count` losses, val L1 0.0159 /
  SSIM 0.8490 (evidence only).
- **Preflight:** SAFE 2026-11-25 14:21Z (C: 16324 MB, SwapFree 622 MB,
  MemAvailable 1747 MB; known corrupt ch2 checkpoint warning only).
- **Launch:** kernel `bikasash/he-dapi-m2c-count-512` **v1 RUNNING** 14:22Z.
  Early log confirms parent verified, `[RESUME] ... start_epoch 0`, 4ch input,
  4-channel separation head, 63 val crops. T4, internet off, private.
- **Budget:** before run **3.82/9 T4h** used; planned ~0.5, hard stop 1.5, H7
  ceiling 2.0. Monitor PID `32748`, `logs/kaggle_m2c_monitor.log`; output pull
  target `/home/bikash/kaggle_m2c_output`.
- **Resume:** rerun the same kernel; reattach the e6 parent dataset and the
  code dataset version. **Stop:** 4 epochs or 1.5 T4h; NaN/blank/regression;
  count not improving by e2/e3; split/merge gate regression.
- **Gate v2 (unchanged):** F1 ≥0.3256, count ≤0.30, density ≥0.90, split
  ≤0.0640, merge ≤0.0627, p99 ≤80, blank 0; all 4 checkpoints reported; no
  threshold tuning, seed shopping, or extension. No test945, no promotion.

## 2026-11-23 07:07 UTC — M4 DATA AUDIT COMPLETE (S3-011); RELAUNCH AFTER REBOOT

- **Recovery check.** Boot changed `646fb3bb -> 2d982e2a` at 2026-11-23 05:57Z
  (clean reboot, not an OOM crash; report
  `logs/crash_reports/crash_20261123T055746Z.md`). `train_procs=0`; no Kaggle
  kernel was quota-killed — `he-dapi-m2b-sep-512` and `he-dapi-m2cal-512` both
  report `COMPLETE`. GPU budget unchanged **3.82/9 T4h**.
- **Interrupted task identified:** S3-011 (M4 data audit, 0 GPU) was
  `in_progress` with no artifacts; relaunched. Preflight at 06:01Z **SAFE**
  (C: 23573 MB, SwapFree 1024 MB, MemAvailable 2502 MB; one known corrupt
  ch2 checkpoint warning).
- **M4 audit executed CPU-only** (`scripts/research/audit_m4_data.py`,
  `run_m4_audit.sh`); `data/` read-only; no test945; no network; StarDist
  270 runs cached.
- **Registration provenance: PASS** (0 mismatches). Train 3717→3591 (126
  dropped, 2 groups), val 630/630; all source/out H5 SHA-256 match manifests;
  shifts JSONL 1:1 and contiguous; eval63 prior matches rows `0,10,…,620`.
  Val shift median 7.61 px, p90 12.89 px, 95.1% >2 px.
- **Label/detector noise: modest.** StarDist on GT DAPI deterministic 63/63;
  blur×gamma CV mean 3.31% (median 2.56%), i.e. ~9.4% of the 0.30 count gate.
  GT-DAPI vs H&E prior Dice 0.658, count ratio 0.60 (prior undercounts; the
  prior is a mask, not instance truth).
- **Errors are diffuse, not one corrupt source.** e2/e6 top-2 source groups
  contribute only 29.8%/29.5% of errors. Worst F1 groups
  `[12146,53552]` 0.230/0.228 and `[17118,50662]` 0.270/0.269.
- **Correlations.** e2 F1 vs `ncc_chosen` ρ=0.764 (p=0.0005); vs raw shift
  ρ=0.114 (p=0.370). Legacy count_error vs shift ρ=0.378 (p=0.0045). Raw
  registration is a secondary modifier; NCC is a tissue/stain proxy.
- **Verdict/recommendation:** labels, registration, and the StarDist evaluator
  are clean enough; the residual gate-v2 miss is the persistent model
  count-overprediction / split-merge trade-off. **Targeted M2c is justified
  narrowly** (one pre-registered count-calibration + separation change, same
  capacity, ≤2 T4h); **M3 capacity is not**. Gate v2 unchanged; no promotion.
- **Artifacts (SHA-256):** `docs/research/M4_DATA_AUDIT.md`
  `aa4c015f…f38bbad`; `docs/research/m4/manifest.json`
  `f3bed3e2…d4437bfeba`; audit script `2d328cd5…a5e864`; runner
  `0b39a8c2…7edab46`. Log `logs/research/m4_audit_20261123T0740Z.log`.
- **Ledger:** S3-011 → done; S3-012 (M3) → blocked; S3-013 (M2c
  pre-registration) added, **blocked on human GPU-spend approval**. GitHub PAT
  now returns API 200; push still pending explicit owner instruction.

## 2026-11-21 04:36 UTC — WORKPLAN ADDED; LOCAL COMMIT; PUSH BLOCKED

- `docs/program/WORKPLAN.md` added: 2026-11-21 → 2026-12-04 plan to close ~half
  of the remaining Stage 3 gap. New ledger tasks S3-007..S3-012 (commit/sync,
  M2b decision memo, host QA, claims sync, conditional M4, conditional M3).
- Local commit `cb984f3` "feat(stage3): sync M0-M2b code, docs, and launch
  artifacts" — 253 files, no data/logs/checkpoints, secret scan clean.
- **Push failed:** `~/.github_pat` returns GitHub API 401 Bad credentials.
  Refresh the PAT at `~/.github_pat`, then `git push origin main`.
- Agent bandwidth: eval-auditor busy (M2b eval pid 3648); 7 roles idle;
  review-coordinator blocked on H1; GPU 3.82/9 T4h used.
- LinkedIn: no product-performance claim; H5 pending. A research-tool/alpha
  post is the only defensible option after H5, limited to C2 and the
  synthetic/not-diagnostic disclaimer.

## 2026-11-21 04:16 UTC — M2b-SEP COMPLETE; OBJECT EVAL RUNNING

- Kernel `bikasash/he-dapi-m2b-sep-512` v1 **COMPLETE** 6/6 epochs at ~04:08Z.
  Stream time **2708 s = 0.75 T4h** (cap 1.5). No OOM/NaN.
- Output pulled after SAFE preflight to `/home/bikash/kaggle_m2b_output`:
  all six `checkpoint_epoch{1..6}.pt` (~82 MB each), best/last, shortlist.
- Pixel proxy (not the gate): best e4 score **0.0537** (L1 .0165, SSIM .8511,
  PSNR 31.72); e6 0.0568, e1 0.0655. Selection remains `PIXEL_SHORTLIST_NOT_FINAL`.
- **Eval launched 04:16Z**, pid **3648**: all 6 checkpoints, full-field
  registered val1024, `--num 630 --sample-stride 10 --patch-size 1024`,
  StarDist fluo, 1024 eval63 prior, bootstrap 2000. Outputs
  `docs/research/m2b/m2b_e{1..6}_fullprior_val1024.json`; logs
  `logs/m2b_eval/`. No test945, no promotion.
- Budget updated: **3.82/9 T4h used, 5.18 remaining**. Monitor pid 2192 exited
  normally after the pull.

## 2026-11-21 03:20 UTC — M2b-SEP LAUNCH AFTER WSL RESTART

- WSL restarted; `crash_guard --report` written, then **preflight SAFE**
  2026-11-21T03:17:16Z (C: 9771MB, SwapFree 1024MB, MemAvailable 2503MB).
  The 2026-11-20 swap blocker is cleared; the only warning is the known
  corrupt `kaggle_ch2_output/.../checkpoint_epoch14.pt`, unrelated.
- Verified staged artifacts: config `b4e79ae2…`, runner `de695b72…`, code
  bundle `99c37ef6…` (67 entries), seed dataset
  `bikasash/he-dapi-m1-e1-seed/checkpoint_epoch1.pt` (82,151,081 B).
- Uploaded new version of `bikasash/he-dapi-code-softprior` with the M2b
  bundle; confirmed `configs/hemit_dapi_m2b_sep_512.yaml` present in the
  version (03:19 UTC), no test945, no promotion.
- Launch: one T4 kernel `bikasash/he-dapi-m2b-sep-512`, 6 epochs, lr 5e-6,
  cap 1.5 T4h. Command:
  `KAGGLE_API_TOKEN="$(cat ~/.kaggle/api_token)" .venv/bin/kaggle kernels push -p .tmp_kaggle_kernel_m2b`
- Monitor: filtered log `logs/kaggle_m2b_monitor.log`; output pull target
  `/home/bikash/kaggle_m2b_output` only after COMPLETE and a second SAFE
  preflight. Stage 3 budget before run: 3.07/9 T4h used, 5.93 remaining.
- **Pushed 03:22Z:** kernel v1 `RUNNING`; monitor pid **2192**
  (`scripts/watch_kaggle_m2b.sh`). Do not push another GPU run until this exits.

## 2026-11-20 04:05 UTC — M2b PRE-REGISTERED/IMPLEMENTED; TOOLING ASSESSED; LAUNCH BLOCKED BY SWAP

- **M2b-SEP pre-registered:** `docs/M2B_LAUNCH.md`. One mechanism vs M2-CAL:
  a fourth train-only auxiliary channel supervised by **internal watershed
  interfaces** between adjacent DAPI instances. Existing M1 boundary target is
  only the outer contour, which explains why merge was not addressed.
- Code: `nuclei_aux_targets(..., return_separation=True)`,
  `AuxNucleiHead(separation=True)`, `InstanceNucleiLoss(separation_logit=...)`,
  `data.aux_separation`, `loss.instance_separation_weight`; all behind flags.
- Config `configs/hemit_dapi_m2b_sep_512.yaml` SHA `b4e79ae2…`; runner
  `scripts/kaggle/train_m2b_sep_512.py` SHA `de695b72…`; kernel metadata
  `scripts/kaggle/he-dapi-m2b-sep-512.metadata.json`; rebuilt code bundle
  `/tmp/opencode/m2b_code/code_bundle.zip` SHA `99c37ef6…` (67 entries). Seed
  remains M1/M2 e1 SHA `a6e1fc07…`.
- Verification: focused 6 passed; full fast suite **146 passed / 1 skipped /
  4 deselected**; real-data 1-step CPU smoke finite (`instance 2.3282`,
  `count 0.0853`), val L1 0.0166 / SSIM 0.8486. Smoke checkpoint is not a result.
- **micro-sam/OpenResearch assessment:** `docs/research/TOOLING_STRATEGY.md`.
  micro-sam is offline/secondary (D1 diagnostic, annotation/QC, conditional
  prior/target arms), **not** the frozen gate evaluator. OpenResearch CLI
  0.2.28 installed unmanaged at `$HOME/.local/openresearch-cli/orx`, telemetry
  off, thin OpenCode skill installed; used for literature, not Kaggle compute.
- **Preflight 2026-11-20T04:04:19Z: BLOCKED** — `SwapFree 264MB < 300MB`
  (C: 14826MB, MemAvailable 1945MB). Per AGENTS/crash_guard, **no Kaggle
  launch or output pull** until SAFE. No M2b kernel pushed; no GPU spent.
- Planned budget (not spent): M2b ≤1.5 T4h, D1 ≤0.25 T4h, conditional
  micro-sam prior/target ≤1.0 T4h each. Stage 3 remains **3.07/9 used,
  5.93 remaining**.
- Staged locally for launch: `.tmp_kaggle_code_m2b/code_bundle.zip` SHA
  `99c37ef6…` and `.tmp_kaggle_kernel_m2b/` (runner SHA `de695b72…`, kernel
  metadata `bikasash/he-dapi-m2b-sep-512`). Nothing uploaded/pushed.
- Next: free swap (reboot WSL or end the 968MB `opencode` process holding swap),
  rerun preflight, then upload the M2b code dataset version and launch one T4 run.

## 2026-11-19 07:40 UTC — M2-CAL COMPLETE; GATE FAIL; DO_NOT_PROMOTE

- User granted **full approval** for the next stage. M2 reprised as **M2-CAL**:
  one new variable, differentiable foreground-mass/count calibration, because
  M1 already contains centre/boundary supervision and its corrected residual
  failures on full-field prior e1 are count 0.3695, split 0.0714, merge 0.0665
  (the earlier 0.4830/0.0789 first-63 numbers were invalid).
- Pre-registration: `docs/M2_LAUNCH.md`. Gate v2 thresholds unchanged; primary
  decision uses the **full-field 1024 prior** on 63 registered eval indices
  (deployment-representative); 512 center-crop prior is secondary comparability.
- Recipe: 8 epochs, lr 1e-5 cosine, seed **M1 e1** (`a6e1fc07…`, 82,151,081 B),
  4ch prior input + instance5 + prior10 unchanged, `count_aux_weight 2.0`.
- Artifacts staged:
  - config `configs/hemit_dapi_m2cal_512.yaml` SHA `edec75da…`
  - code bundle `.tmp_kaggle_code_softprior/code_bundle.zip` SHA `80a1396e…`
  - runner `.tmp_kaggle_kernel_m2cal/train_m2cal_512.py` SHA `a2f59c70…`
  - seed dataset `.tmp_kaggle_seed_m2cal/` SHA `a6e1fc07…`
  - kernel metadata `scripts/kaggle/he-dapi-m2cal-512.metadata.json`
- Local verification: `ForegroundMassLoss` unit test; 2-step CPU smoke on real
  512 data executed the count branch (`count 6.6952` in smoke) and wrote
  checkpoints. No NaN.
- **Preflight SAFE** 2026-11-19T05:20:31Z. Code version + private seed dataset
  uploaded; kernel `bikasash/he-dapi-m2cal-512` v1 pushed 05:23 UTC and
  **COMPLETE** 8/8 epochs, **3568 s = 0.99 T4h** (cap 2). Output pulled
  `/home/bikash/kaggle_m2cal_output` (832 MB).
- **Critical eval-protocol correction:** the full-field prior H5 has 63
  populated rows at indices 0,10,…,620. The earlier `--num 63` (rows 0..62) run
  fed blank priors for 56/63 patches and was invalid. Correct protocol is
  `--h5 hemit_val_registered_1024.h5 --num 630 --sample-stride 10
  --patch-size 1024`. M1 table corrected in
  `docs/research/M1_SOFTPRIOR_RESULT.md`.
- **Correct M2 full-field results (val1024, stride 10, StarDist fluo):**
  best F1 e1 **0.3587** (pass), count **0.3695** (fail), density **0.9161**
  (pass), split **0.0714** (fail), merge **0.0665** (fail), p99 47.63, blank 0.
  Best count e5 **0.3382** but F1 **0.3107** (fail); split/merge pass there.
  No epoch passes all gate v2 thresholds. **DO_NOT_PROMOTE.**
- Directionally, within M2 the count loss lowers count .3695 → .3382 and split
  .0714 → .0602 by e5, but F1 falls .3587 → .3107; no checkpoint passes both.
- Result doc `docs/research/M2_CAL_RESULT.md` (SHA `5685c628…`); metrics
  `docs/research/m2/m2_e{1..8}_fullprior_val1024.json` and
  `m2_e{1,3,5}_centerprior_val1024.json`; manifest SHA `13e372d8…`.
- **Budget:** 0.99 T4h used; Stage 3 total **3.07/9**, remaining **5.93**.
  No test945, no promotion, no public claim, no commit.
- **CPU threshold diagnosis (user-selected next step):** GT fixed at StarDist
  default; generated-DAPI prob swept. e1 at prob 0.7: F1 0.399, count 0.202,
  density 0.955, split 0.0364, but merge **0.0884** (fail). e5 at 0.5: count
  0.284, split 0.0576, merge 0.0627, but F1 0.316 (fail). NMS 0.5–0.7 changes
  merge <0.01. **No fixed operating point passes; merge is not threshold-fixable.**
  Result `docs/research/M2_THRESHOLD_DIAGNOSIS.md` (SHA `4bec2aed…`); artifacts
  `threshold_diagnosis.json`, `threshold_nms_diagnosis.json`. CPU only, 0 T4h.
- **Recommendation:** stop threshold tuning; a merge-aware M2b is the only
  evidence-backed GPU option, otherwise freeze and keep legacy control.
- No test945, no promotion, no public claim, no commit.

## 2026-11-18 15:35 UTC — M1 COMPLETE; GATE FAIL; DO_NOT_PROMOTE

- **Kernel `bikasash/he-dapi-softprior-512` v1 COMPLETE.** 16/16 epochs;
  logs finished at 7475 s = **2.08 T4h** (cap 3). Seed e200 SHA
  `6789d7d2…`; config SHA `cd78afe8…`; 4-channel source, D `in_ch 5`,
  `warm_start_not_exact_control`.
- **Pixel best e14** (score 0.0502, L1 0.0159, SSIM 0.8629, n=63), but the
  pre-registered object re-rank covered all 16 checkpoints.
- **Evaluator bug found and fixed before scoring:** the 512 prior is a center
  crop of the 1024 field, not a downscale (corr 0.97 at offset 256,256). The
  first pass upscaled the prior and was discarded. `eval_nuclear --he-nuclei-h5`
  now center-pads; 15 tests pass. All 16 epochs were rerun with the fix.
- **Best object candidate e1:** micro F1 **0.3089** (+18.6% vs legacy 0.2605),
  count error **0.4340**, density r **0.7865**, split 0.0730, merge 0.0625,
  p99 36.56, blank 0. Checkpoint SHA `a6e1fc07…`; result SHA `aa4d9551…`.
- **Gate v2 FAIL:** F1 < 0.3256; density < 0.90; count > 0.30; split > 0.0640.
  Every epoch fails count (best 0.4340) and density (best 0.7865), so no
  checkpoint can pass. **DO_NOT_PROMOTE**; legacy remains the control.
- e1 edges F1-e12 (0.3011) by +2.6% but over-predicts count (974 vs 768 GT,
  +27%) and still misses the gate. Later epochs trade object F1 for pixel SSIM.
- **Full-field prior sensitivity (post-hoc, no threshold change):** a 63-patch
  1024 prior (SHA `0f44524c…`) lifts e1 to F1 **0.3480** and density
  **0.9125**, so F1/density/merge/p99/blank pass, but count **0.4830** and
  split **0.0789** still fail. **These first-63 numbers are invalid (blank
  priors); corrected values are in the 2026-11-19 M2 section above.** Verdict
  remains **DO_NOT_PROMOTE**; the remaining defects are count calibration and
  split rate, not prior coverage.
- Artifacts: `docs/research/M1_SOFTPRIOR_RESULT.md`,
  `docs/research/m1/sp1_e{1..16}_object_val1024.json`, `logs/m1/`,
  output pull `/home/bikash/kaggle_softprior_output` (1.5 GB).
- **Budget:** 2.08/3 M1 T4h used; Stage 3 total 2.08/9 T4h. No new GPU run
  launched. No test945, no promotion, no public claim, no commit.
- **Next:** diagnose prior-channel utilization and count calibration before
  any new paid arm; the next GPU step needs a fresh user decision.

## 2026-11-18 03:41 UTC — M0 COMPLETE; registered prior build RUNNING (CPU)

- **M0 control matrix complete** on the matched protocol (registered val1024,
  StarDist `2D_versatile_fluo`, 63 patches, bootstrap 2000). Local CPU only; no
  GPU, no Kaggle, no test945.
  - legacy e200: micro F1 **0.2605**, loc F1 0.3660, count 0.2951, density
    0.7905, split 0.0640, merge 0.0627, p99 40.78.
  - F1 e12: micro F1 **0.3011**, loc F1 0.4379, count 0.3164, density 0.8706,
    split 0.0776, merge 0.0802, p99 39.35.
  - Stage 2.5b e17: micro F1 **0.1863**, loc F1 0.3005, count 0.4150, density
    0.6113, split 0.0798, merge 0.0695, p99 28.65.
  - Gate v2 (pre-registered, 1.25x legacy) target **0.3256**. Both experimental
    models miss F1, density, count, split, merge. **DO_NOT_PROMOTE**; legacy
    remains the control/default.
  - Corrected story: the earlier "+94.3%" was e12-on-registered vs e12-on-old
    val, not vs legacy. Matched protocol: e12 is +15.6% F1 over legacy, with
    worse count/split/merge. Registration is still the first-order fix; the
    remaining gap is object separation/count calibration.
  - Artifacts: `docs/research/CONTROL_MATRIX.md`,
    `docs/research/control_matrix/*.json`, `SUMMARY.txt` SHA `f473dd03…`;
    gate v2 SHA `15497d67…` unchanged.
- **Registered H&E-nuclei prior build RUNNING** on CPU with the eval venv
  (StarDist/TF), val first then train, resumable:
  - PID **19965**, command
    `env PYTHON=$HOME/.venvs/he-dapi-eval/bin/python TF_NUM_INTRAOP_THREADS=2
    TF_NUM_INTEROP_THREADS=1 OMP_NUM_THREADS=2 WITH_VAL=1 bash
    scripts/data/build_registered_he_prior.sh`, log
    `logs/registered_he_prior/runner.log`.
  - Val prior **COMPLETE + VERIFIED**: 630/630 rows, 630/630 non-empty,
    SHA256 `b918c7052ccc9aa22bbbba0178a1248055aad9f1b5f1360add5bfe8252df4399`;
    manifest `docs/research/artifacts/hemit_val_registered_he_nuclei_512.manifest.json`
    (SHA `47e07f28…`).
  - Train prior **RUNNING** since 2026-11-18T03:56:55Z:
    `data/processed/hemit_train_registered_he_nuclei_512.h5` (3591 rows),
    ~2.2 h ETA, manifest under `docs/research/artifacts/`.
  - Measured ~3.6 s/patch after warm-up (2 patches took 3:37 including TF/model
    load); ETA ~4 h. RSS ~0.9 GB, preflight SAFE, no swap use.
  - Stop rules: OOM, preflight regression, row-count mismatch, or verify-only
    failure. Do not start M1 until both priors verify.
- **Prior-build abort + restart (04:12–04:31 UTC).** The first train pass
  aborted at row 798/799 with an uncatchable StarDist/Clipper
  `Coordinate outside allowed range` exception. Row 799 is near-blank
  (mean 254.8, std 3.8, ~99% pixels >=250), so `normalize(..., 1, 99.8)` had a
  zero denominator. Fixed by (a) using `safe_segment_nuclei_he`, (b) adding a
  percentile-contrast guard + clip inside `segment_nuclei_he`, and (c) flushing
  HDF5 before every progress write so a kill cannot leave silent holes.
  Crash report: `logs/crash_reports/crash_20261118T042824Z.md`. Progress was
  rolled back to the last guaranteed flush (849); resumed PID **53784** at
  04:31:12Z from row 850. Val prior was already complete and unaffected.
- **Registered priors COMPLETE (05:17 UTC).** Train 3591 rows, 98.08% non-empty
  (69 blank patches), **0 failed**, SHA256
  `1e7ff194f5580d5bfec2f92f524742f9ad3eb65c456b08531eb5fd1346e8a53b`;
  manifest `docs/research/artifacts/hemit_train_registered_he_nuclei_512.manifest.json`.
  Val remains 630/630 non-empty, SHA `b918c705…`. Row/shape checks pass
  (3591/630, 512x512).
- **M1 real-data CPU smoke PASSED (05:22 UTC).** 1 epoch / 1 step with the real
  registered train H5, both priors, and 2 val crops: 4-channel source, D `in_ch
  5`, seed expansion `warm_start_not_exact_control`, val L1 0.0135 / SSIM 0.8194.
  Smoke checkpoint is `/tmp/opencode/sp1_smoke` and is **not** a result. Code
  bundle rebuilt after the safe-segmenter fix: SHA
  `e8822ea6ecf4f6e3bb23c9cdd693c9f0c8c3d6094114e3d8be97acdc2211c18b`.
- **H3 approved 05:26 UTC; M1 LAUNCHED 09:05 UTC.** Private datasets uploaded:
  `bikasash/he-dapi-code-softprior` (SHA `e6b694d5…`), 
  `bikasash/hemit-dapi-registered-512` (train 2.87 GB + val 524 MB),
  `bikasash/hemit-he-nuclei-registered-512` (train/val priors), and the seed
  dataset with the exact `checkpoint_epoch200.pt`. Kernel
  `bikasash/he-dapi-softprior-512` version 1, T4, 16 epochs, cap 3 T4h.
  Monitor with `kaggle kernels logs` filtered; do not pull until complete.
- **M1 pre-launch checks:** full fast suite **141 passed / 1 skipped / 4
  deselected**; real-data CPU smoke passed; bundle/config/seed SHAs recorded in
  `docs/SP1_LAUNCH.md`; preflight SAFE.
- **Program OS active:** 9 role agents + orchestration skill + ledger
  (`docs/program/`), 141 fast tests passing. Human gates H1 (protocol), H3 (M1
  GPU), H4 (test945), H5 (release), H6 (commit) still pending.
- **No training, no Kaggle push/pull, no commit.** `test945` sealed.

## 2026-11-17 13:20 UTC — Sprint 1 agent orchestration (NO LAUNCH)

Sprint 1 built the agent-operated program OS and prepared four deliverables;
nothing was launched, pushed, trained, or committed. Host preflight **SAFE**
(C: 25.7 GB, swap 1024 MB); fast suite **140 passed / 1 skipped / 4 deselected**.

- **Exists:** `.opencode/agent/*.md` (9 role agents), `docs/program/*`,
  `scripts/program/pm.py`, `tests/test_program_ledger.py` (6 tests);
  `scripts/eval_control_matrix.sh` + `docs/M0_CONTROL_MATRIX_LAUNCH.md`
  (gate v2 SHA-256 `15497d67…`); prior builder extensions + 7 tests;
  4-channel soft-prior input + `docs/SP1_LAUNCH.md` (6 tests); review protocol
  v1 **DRAFT** + `P0_CHECKLIST.md` + 16 harness tests.
- **Blocked:** **H1** protocol approval, **H2** approve Kaggle CPU M0 eval,
  **H3** M1 launch after registered prior is built. M0/PREPARED,
  M1/PREPARED, no metric claimed.
- **Not done:** no training, no Kaggle push, no GPU spend, protocol still DRAFT
  with no sign-offs.

## 2026-11-17 12:35 UTC — Stage 3 blueprint proposed (NO LAUNCH)

- **State:** no active training or Kaggle kernel. Host preflight **SAFE** (C:
  25.7 GB, SwapFree 1024 MB, MemAvailable 2571 MB, `/tmp` 1884 MB; one warning:
  corrupt legacy `kaggle_ch2_output/.../dapi_pretrain/checkpoint_epoch14.pt`, do
  not load). Fast suite **112 passed, 4 deselected**. New WSL boot `c6b68db6`
  at 12:26 UTC after ~3 days down; previous boot ended 2026-11-14 19:59 UTC with
  no training process — no project crash.
- **Working tree:** 14 modified + 6 untracked files (registration audit, review
  harness, new configs) are **uncommitted**. No commit made; user approval
  pending.
- **Blueprint:** `docs/STAGE_3_BLUEPRINT.md` — M0 control matrix first (0 GPU),
  then M1 soft H&E-nuclei input prior (≤3 T4h), M2 centre/boundary/merge
  (≤3 T4h), M2b/M3 only with evidence; ≤9 T4h for the stage, one run at a time.
  Track P runs in parallel (protocol v1 is still DRAFT; no readers enrolled).
  Timeline 8 weeks with holidays buffered; `test945` stays sealed.
- **Two defects/gaps found while planning:**
  1. The +94.3% registered-val gain is single-arm: legacy e200 and Stage 2.5b
     e17 have **not** been scored on the same registered val 1024/StarDist
     protocol. Re-score them and re-freeze **gate v2** against the new legacy
     control before any training.
  2. `hemit_train_he_nuclei_512.h5` was built from the **unregistered**
     `hemit_train_1024.h5` (3717 rows); registered train is 3591 rows (2 corrupt
     groups dropped, 12 corrected). Rebuild
     `hemit_train_registered_he_nuclei_512.h5` with a 1:1 row assertion before M1.
- **Claims:** new `docs/CLAIMS.md` (C0–C5). No algorithm novelty claim for
  H&E→DAPI; the USP is the gated bidirectional workflow, registration-aware
  evaluation, segmentation-before-staining, and the assistive review harness.
- **Next:** user approves blueprint → commit pending stage work → M0 matrix →
  prior rebuild → M1 bundle + local smoke → protocol approval. No GPU, readers,
  test945, or public claim until the corresponding gate passes.

## 2026-11-14 16:55 UTC — Registered H5 + StarDist re-eval (COMPLETE, NO PROMOTE)

- **Builder:** `scripts/data/register_hemit_h5.py` now supports
  `--shift-mode per_patch`. It keeps the group-median shift as fallback; uses a
  per-patch shift only when NCC gain ≥0.02 and shift magnitude ≤64 px. Every
  chosen shift is written to `<out>.shifts.jsonl`; manifests record mode/stats.
- **Registered H5 (per-patch):**
  - `data/processed/hemit_val_registered_512.h5`
    sha256 `1718863ed52357b020056b7bbb061b50fd6a3d95f687a83bdea82a5518a27d56`
  - `data/processed/hemit_val_registered_1024.h5`
    sha256 `2f339c4cf2d17d3bd349492acd6bbd719a353a293191f15e93cd341cf762443a`
  - `data/processed/hemit_train_registered_512.h5`
    sha256 `f78d9a2f2bd609980d6edc721c39d40c5e92bf5700f96da50ccae88223c9bc61`
    (3717→3591; dropped 126 patches = 2 corrupt groups).
- **Residual after per-patch fix:** 512 median **0.20 px** (p90 0.34; 7.1% >2,
  4.8% >5; NCC 0.605→0.610). 1024 median **0.20 px** (p90 0.59; 4.8% >2, 0% >5;
  NCC 0.525→0.530). Low-NCC outliers are blank/edge patches; medians are fixed.
- **Re-eval on registered val, same e12 checkpoint, Otsu, 63 patches (1024):**
  micro F1 **0.2008** (was **0.1117** on original val with the same protocol;
  +79.7%), density r **0.9209** (0.9202), count error **0.2584** (0.2429),
  split **0.0941** (0.0921), merge **0.0939** (0.0917), p99 **39.35** (39.35).
  F1/density/count now clear their gate values on this proxy; split/merge are
  unchanged and remain above gate. **Not a full gate pass; StarDist re-eval below.**
- **Stage 2.5b** on the same registered 1024 val/Otsu: micro F1 **0.1193**,
  density 0.9002, count error 0.4297 → worse than e12. **512 registered** e12
  Otsu: F1 0.0689, density −0.116, count error 32.5 → 512 inference is not
  usable; 1024 is the evaluation resolution.
- **StarDist re-eval (same e12 checkpoint, registered val 1024, 63 patches):**
  micro F1 **0.3011** (was **0.1550** on original val; +94.3%), mean F1 0.2893,
  density r **0.8706** (was 0.8720), count error **0.3164** (was 0.2706),
  split **0.0776** (was 0.0969), merge **0.0802** (was 0.0922), p99 39.35.
  - Gate: F1 PASS (0.301 ≥0.166), p99 PASS; density FAIL (0.871 <0.90),
    count FAIL (0.316 >0.30), split FAIL (0.0776 >0.0737),
    merge FAIL (0.0802 >0.0759). **PROXY_ONLY, not AR-09.**
  - Interpretation: registration explains the F1 failure; the remaining gap is
    small and object-level (overprediction + boundary quality), not a data-pairing
    artifact. Do not promote.
- **Kaggle:** `bikasash/he-dapi-eval-registered-val-e12` v3 COMPLETE 16:45 UTC
  (CPU, TF 2.22, StarDist fluo). Result artifact:
  `docs/research/artifacts/e12_registered_val1024_stardist.json`
  sha256 `6d384e7c2937c2b8f42e7070d8b55ef43215f3e8d77d2799253e556c501d5493`.
- **Hygiene:** `scripts/qualitative_reverse.py` now reads DAPI from
  `mihc[...,2]` instead of the wrong 1024 `dapi` dataset. Builder + audit tests:
  **10 passed** (`tests/test_registration_audit.py`,
  `tests/test_register_hemit_h5.py`).
- Test945 untouched; no training launched.

## 2026-11-14 14:11 UTC — Data vs training bottleneck audit (COMPLETE, NO GPU)

- **Finding:** the val split is systematically misregistered, so the reported
  object gate is confounded. Raw 1024 pairs: val median shift **8.3 px** (90%
  >2 px; NCC 0.291→0.576 after shift), train **0.2 px**, test **0.1 px**.
  Train also has 12/59 groups misregistered; 2 groups are grossly mispaired
  (`[15769,56500]` ~209 px, `[15379,58805]` ~255 px; post-shift NCC ≤0.04).
- **Paired experiment (same `checkpoint_epoch12.pt`, prediction unchanged):**
  1024/Otsu 32 patches F1 **0.1122→0.2031** (+81%) after shifting GT DAPI;
  512/Otsu 63 patches F1 **0.0479→0.0687** (+43%). Corrected 1024/Otsu crosses
  the 0.166 gate, but the reported protocol uses StarDist (not installed
  locally), so this is **not a gate pass**.
- **Secondary:** train L1 0.0162→0.0127 while val L1 plateaus; pixel best e5 vs
  object best e12 → objective/selection gap. Published HEMIT U-Net DAPI
  SSIM 0.791 / Pearson 0.659 / PSNR 27.93; our Stage 2.5b 0.7771 / 0.5851 / 28.86.
- **Hazard:** 1024 H5 `dapi` dataset is the wrong channel (near-empty); loader
  correctly reads `mihc[...,2]`. `scripts/qualitative_reverse.py` still reads
  `f["dapi"]` and must be guarded.
- **Decision:** do **not** launch M1 yet. First build registered train/val H5
  (drop 2 corrupt groups, correct 10 train + 10 val groups), then re-run the same
  checkpoints on registered val with the same StarDist protocol. Test945 stays
  untouched.
- **Report/log:** `docs/research/DATA_VS_TRAINING_BOTTLENECK.md`,
  `docs/research/RESEARCH_LOG.md`, artifacts/hashes in `docs/research/artifacts/`.
  Audit tool `src/research/registration.py` + CLI; 5 tests pass. No model promoted.

## 2026-11-14 13:20 UTC — Next plan v0.3 + pathologist multi-agent review harness (NO RUN)

- **Why:** after the F1/maxpmx results, the next step is a pre-registered
  object-separation experiment plus a protocol-faithful human review. The user
  asked for both.
- **Plan:** `docs/NEXT_PLAN_V0_3.md` (model strengthening M1–M4 + pathologist
  review P0–P4). **No GPU launched yet; requires user approval.**
- **Harness:** `src/review/` + `scripts/review/run_multiagent_review.py`;
  fail-closed protocol, blinded pack builder, Delphi/cluster consensus,
  Fleiss/ICC/paired bootstrap, process audit. 16 new tests; full fast suite
  **111 passed, 1 skipped, 4 deselected**.
- **Draft protocol:** `docs/review_protocol/protocol.json` (status **DRAFT**;
  not approved; no readers enrolled). LLM agents are assistive only; human
  pathologists remain the reference standard.
- **Dry-run:** offline CLI wrote `review_summary.json`, `audit_log.jsonl`,
  `agent_trace.jsonl`; all pre-reads abstained, audit PASS, human gate PENDING.
- **Next:** user approval → approve protocol + recruit pathologists; build the
  soft-prior H5; launch M1 after preflight SAFE. No test945, no release.

## 2026-11-11 08:10–09:10 UTC — Tranche A2: H&E-nuclei prior distillation (COMPLETE, FAILED GATE)

- **Why:** Tranche A failed. Object-aware re-rank of every epoch (control e1/e2,
  instance e1–e3) found no checkpoint above the gate; post-hoc small-object,
  intensity, and blur filters did not fix it. The failure is concentrated in
  relatively lower-density val patches (count ratio ~1.29, count error ~0.41)
  while high-density patches are near-calibrated (ratio ~0.99, error ~0.12).
- **New evidence:** an independent StarDist `2D_versatile_he` detector on the
  H&E input at a **low prob_thresh** is a much stronger nuclei prior than the
  generated DAPI:
  - 0.05: micro F1 **0.2013**, count error **0.150**, density r **0.967**
  - 0.15: micro F1 **0.2066**, count error 0.245, density r 0.967
  - default 0.69: F1 0.158, count error 0.643.
  Gating the generated DAPI with the H&E prior (legacy, dilation 0, 0.05)
  gives F1 **0.1926**, count error 0.242, density r 0.943 — better than raw
  (F1 0.134, error 0.261) but still below the H&E prior itself. The generator
  adds appearance, not nuclear utility; the next step is to distill the prior
  into the generator, not to claim the gated hybrid as a generator pass.
- **Recipe (A2):** 4 epochs, 512px, batch 1 × grad-accum 8, ngf 64, lr 2e-5,
  seed legacy e200; L1 25, SSIM 10, GAN 1, nuclei Dice 2,
  `he_nuclei_weight 5` (Tversky α=0.7/β=0.3) + background suppression 1.0.
  Training-only prior; inference stays 3-channel H&E→DAPI.
- **Config:** `configs/hemit_dapi_heprior_512.yaml` SHA
  `f7737c80…d1`; code bundle `0df07f65…08cb` (241 KB).
- **Prior data:** `data/processed/hemit_train_he_nuclei_512.h5` (36 MB,
  SHA `995afc6d…aac69`), StarDist H&E at 0.05, 3586/3717 non-empty; 131 zero
  masks (skipped/empty) are ignored by the loss.
- **Kaggle:** kernel `bikasash/he-dapi-heprior-512` (v1 pushed 2026-11-11
  08:10 UTC; https://www.kaggle.com/code/bikasash/he-dapi-heprior-512);
  datasets `bikasash/he-dapi-code-tranche-a` (v3, extracted new code),
  `bikasash/hemit-he-nuclei-512` (36MB H5, ready),
  `bikasash/hemit-dapi-1024-ch0-macenko`,
  `bikasash/he-dapi-he2dapi-legacy512-seed`.
- **Output:** `/kaggle/working/checkpoints/he2dapi_heprior_512`.
- **Budget/stop:** 4 T4h cap; stop on OOM/NaN or if `he_nuclei` loss is flat
  after 2 epochs. No test945. Object-aware eval on val63/1024 after pull.
- **Resume:** rerun the same kernel; per-epoch checkpoints persist.
- **RESULT (COMPLETE 09:10 UTC): DO_NOT_PROMOTE.** Per-epoch val63/1024
  StarDist (best first): e3 F1 **0.1390**, count err **0.2795**, count ratio
  1.027, density r **0.777**, loc F1 0.2767, split 0.078 / merge 0.092;
  e1 0.1385 / 0.365 / 1.177 / 0.733; e2 0.1302 / 0.381 / 1.197 / 0.728;
  e4 0.1235 / 0.398 / 1.239 / 0.756. Legacy e200 remains 0.1328 / 0.268 /
  1.071 / 0.787. Best arm is +4.7% F1 vs legacy (target +25%), slightly worse
  count error, density r below 0.90, and bootstrap CIs overlap. The H&E prior
  loss **rose** 0.7426→0.7535→0.7568→0.7586, so the prior was not effectively
  distilled; pixel SSIM improved to 0.7818 (e3) but object utility did not.
  Mask/H&E alignment was spot-checked: 25/25 sampled prior foregrounds were
  darker in H&E than background (mean 0.468 vs 0.746), so this is not a
  misalignment artifact. Per-epoch JSONs: `docs/heprior/`; aggregate:
  `docs/heprior/results.json`. Checkpoints pulled to
  `/home/bikash/kaggle_out_heprior/checkpoints/he2dapi_heprior_512`.
- **Decision:** stop this recipe. The next GPU experiment requires a user
  decision: either one stronger prior-weight arm, or pivot to reverse Tranche B
  / Phase 0 human sign-off. User chose **A2b: stronger prior weight 20** on
  2026-11-11.
- **A2b launch (pushed 15:24 UTC):** `configs/hemit_dapi_heprior20_512.yaml`
  (only `he_nuclei_weight` 5→20, checkpoint dir `he2dapi_heprior20_512`);
  runner `scripts/kaggle/train_heprior20_512.py`; code bundle v4
  `e5b1f071…81acf2`; kernel `bikasash/he-dapi-heprior20-512` v1
  (https://www.kaggle.com/code/bikasash/he-dapi-heprior20-512). CPU 2-step
  smoke passed (`he_nuclei` 0.7885, G loss ~19). Preflight SAFE at 15:24 UTC
  (SwapFree 1024MB after `sudo swapon /dev/sdc`). No test945.
- **Output:** `/kaggle/working/checkpoints/he2dapi_heprior20_512`.
- **Stop rule:** stop if `he_nuclei` loss does not fall vs the A2 trend
  (0.7426→0.7586) or object F1 stays near 0.139; do not extend epochs.

## 2026-11-12 05:15 UTC — Tranche B R1 reverse information-ceiling LAUNCH (user-authorized)

- **Authorization:** user picked "Tranche B reverse R1" after the A2b gate fail.
  This is the workplan's Phase 2 next GPU experiment.
- **Preflight:** `bash scripts/crash_guard.sh --preflight` SAFE at 05:14 UTC
  (C: 20.6 GB, SwapFree 819 MB, MemAvailable 2155 MB); only the known zero-byte
  ch2 epoch-14 warning.
- **Code changes (all tests green: 93 passed, 1 skipped, 4 deselected):**
  `PairedHEMITDataset` supports `source_extra_channels` (+ `source_extra_shift`
  for the sham control) reading `mihc[ch]`; `prepare_pair` concatenates them to
  the dapi2he source; `train_paired` sizes G/D channels (D in_ch = source+target)
  and expands a 1-channel `--init-from` filter across extra channels;
  `eval_offline._load_generator` infers in/out channels from the state dict;
  `eval_nuclear` reverse accepts `--source-extra-channels` (incl. counterfactual).
- **Config:** `configs/hemit_dapi2he_r1_512.yaml` (512px, 4 epochs, batch 1 ×
  grad-accum 8, lr 3e-5, L1 50/SSIM 10/GAN 1, val 50).
- **Kernel:** `bikasash/he-dapi-tranche-b-r1-reverse-512` (private, T4, internet
  off), staged at `/home/bikash/kaggle_stage/tranche_b_r1/`; runner
  `scripts/kaggle/train_r1_reverse_512.py`. Code dataset
  `bikasash/he-dapi-code-r1` (ready; bundle 167 KB, 87 entries).
- **Arms (sequential, seeded from Stage 2.5b reverse e20; fresh optimizer/D):**
  `control` = DAPI only; `panck` = DAPI + `mihc[...,0]` panCK;
  `sham` = DAPI + panCK from index+1 (mismatched tissue). Outputs
  `/kaggle/working/checkpoints/dapi2he_r1_512_{control,panck,sham}`.
- **Gate:** nuclear location preservation, saturation/blank rate, hallucination
  counterfactual — not FID alone. Compare panck vs control vs sham; do not claim
  recovered H&E. No test945.
- **Budget/stop:** ~2–3 T4h total; stop on OOM/NaN or if no arm separates.
- **Resume:** rerun the same kernel (`R1_ARMS`/`R1_EPOCHS` env); per-arm
  per-epoch checkpoints persist in the output dir only if re-attached.
- **COMPLETE 06:36 UTC (all 3 arms, `ALL_ARMS_DONE`).** Pixel val was flat
  across arms: control best e2 (L1 0.1423/SSIM 0.5159/PSNR 16.19); panck e4
  (0.1422/0.4956/16.09); sham e1 (0.1481/0.5320/15.89). Pulled to
  `/home/bikash/kaggle_out_r1_reverse/checkpoints/dapi2he_r1_512_{control,panck,sham}`.
- **Reverse object gate RUNNING:** `scripts/eval_r1_reverse_epochs.sh`, PID
  `19045`, driver `logs/tranche_b_r1_eval_driver.log`, per-arm
  `logs/tranche_b_r1_eval/*.log`, JSONs `docs/tranche_b_r1/`. Evaluates e4 per
  arm at val63/1024, stride 10, counterfactual stride 10, bootstrap 2000; panck
  uses `--source-extra-channels 0`, sham adds `--source-extra-shift 1`.
  Reference: Stage2.5b e20 reverse location F1 0.5196, precision 0.992, recall
  0.3584, shift 1.50 px, counterfactual 7/7 (`docs/p0_5/reverse_stage25b_e20_1024.json`).
- **Control e4 result (val63/1024):** location F1 **0.5878** (precision 0.988,
  recall 0.422), GT-H&E location F1 0.606, median shift 1.50 px, blank 0.0,
  counterfactual 7/7 — but `mean_saturated_fraction` **0.0726** (vs 0.0002 for
  Stage2.5b e20), i.e. the 4-epoch 512 fine-tune destabilized brightness.
  JSON `docs/tranche_b_r1/reverse_control_e4_val63_1024.json`.
- **Panck eval aborted at patch 0** with a `ClipperLib::clipperException` from
  the StarDist H&E detector on the blank-input counterfactual (panck blank output
  is 99.85% saturated, std 0.62). This is a detector abort, not a model/config
  bug. Added `safe_segment_nuclei_he()` (returns empty labels for degenerate
  flat/saturated outputs) and used it for predictions + counterfactuals; tests
  **94 passed, 1 skipped, 4 deselected**. Eval relaunched 08:09 UTC (PID 24405),
  driver `logs/tranche_b_r1_eval_driver2.log`; control is skipped (JSON exists).
- **R1 RESULT (COMPLETE 08:25 UTC) — NO panCK INFORMATION GAIN; DO_NOT_PROMOTE.**
  val63/1024 reverse, e4 per arm (location F1 [95% CI], saturation, blank, cf):
  | arm | location F1 | 95% CI | saturated | blank | counterfactual |
  |---|---|---|---|---|---|
  | Stage2.5b e20 (ref) | 0.5196 | — | 0.0002 | 0.0 | 7/7 |
  | control (DAPI) | 0.5878 | 0.564–0.611 | **0.0726** | 0.0 | 7/7 |
  | panck (aligned) | **0.5952** | 0.572–0.620 | 0.0021 | 0.0 | 7/7 |
  | sham (index+1) | 0.5912 | 0.572–0.612 | 0.0085 | 0.0 | 7/7 |
  Panck beats sham by only 0.004 and all CIs overlap: a **mismatched** panCK
  channel matches the real aligned one, so the extra channel conveys no
  measurable H&E information. The ~0.52→0.59 gain over the seed is the extra
  4 fine-tune epochs (control shows it too), not panCK. Control also has 3/63
  patches >50% saturated (max 0.65) while panck/sham are clean — but sham is
  equally clean, so that is training variance, not information.
  Artifacts `docs/tranche_b_r1/` (`results.json` + per-arm JSON/jsonl);
  checkpoints `/home/bikash/kaggle_out_r1_reverse/checkpoints`.
- **Decision:** DAPI-only is the reverse information ceiling for the measured
  H&E morphology/rendering gate; do not ship an enhanced DAPI+panCK mode and do
  not label reverse as recovered H&E. No promotion, no extension, no test945.
  Next GPU spend needs a user decision (Phase 3 forward coverage vs Phase 0
  human sign-off); reverse stays a DAPI-conditioned H&E-like visualization.

## 2026-11-12 09:20 UTC — Tranche A3 forward LAUNCH (joint H&E-prior + instance)

- **Authorization:** user asked for the next bidirectional R&D job, no time
  pressure, no bypassing; this is the evidence-driven forward follow-up to A2b
  (merge/shape failure) and Tranche A (instance boundaries without count
  control). Contract: `docs/TRANCHE_A3_LAUNCH.md`.
- **Why this arm:** A2b fixed localization/count/density (loc F1 0.381, count
  error 0.251, density r 0.935, prior loss 0.3821→0.2486) but merged nuclei
  (merge 0.112–0.122) and lost IoU F1 (0.1139–0.1251). The Tranche A instance
  head improved boundaries but lost count calibration (F1 0.1333, count error
  0.401). A3 combines them; gate is pre-registered before launch.
- **Code/config:** added `configs/hemit_dapi_prior_instance_512.yaml` (prior 20
  + instance 5) and `configs/hemit_dapi_prior_instance10_512.yaml` (prior 10 +
  instance 5); runner `scripts/kaggle/train_a3_prior_instance_512.py`. CPU
  2-step smoke at 256/ngf64 passed: init-from loaded, `instance` and
  `he_nuclei` losses both logged, checkpoint/selection wrote. Fast suite
  **94 passed, 1 skipped, 4 deselected** (no code change since R1 except the
  safe HE segmenter; configs only).
- **Preflight:** `bash scripts/crash_guard.sh --preflight` SAFE at 09:07 UTC
  (C: 22.0 GB, SwapFree 412 MB, MemAvailable 2474 MB); one known warning
  (zero-byte ch2 epoch-14 artifact).
- **Code dataset:** `bikasash/he-dapi-code-a3` (94 KB bundle; `src/models`,
  `src/utils`, all configs; staged `/home/bikash/kaggle_stage/a3/code`).
- **Kernel:** `bikasash/he-dapi-tranche-a3-prior-instance-512` v1 (private, T4,
  internet off), <https://www.kaggle.com/code/bikasash/he-dapi-tranche-a3-prior-instance-512>,
  pushed 09:18 UTC, staged `/home/bikash/kaggle_stage/a3/`; attaches
  `he-dapi-code-a3`, `hemit-dapi-1024-ch0-macenko`, `hemit-he-nuclei-512`,
  `he-dapi-he2dapi-legacy512-seed`.
- **Arms (sequential, seeded legacy e200):** `prior20` and `prior10`, 4 epochs
  each, 512 px; outputs `/kaggle/working/checkpoints/he2dapi_prior_instance{20,10}_512`.
- **Gate:** val63/1024 StarDist fluo, micro F1 ≥ 0.166 with CI excluding no
  gain; count error ≤0.30; density r ≥0.90; split/merge not worse than legacy
  and merge below A2b 0.122; hard Dice not >0.02 below legacy; no blank or
  saturation regression. Training-only prior; no gated-hybrid claim. No test945.
- **Budget/stop:** ≈1 T4h (cap 4); stop on OOM/NaN or flat instance loss after
  2 epochs. Monitor `scripts/watch_kaggle_a3.sh` (PID 34846, log
  `logs/kaggle_a3_monitor.log`, 180 s poll); pull to
  `/home/bikash/kaggle_out_a3/`, then object eval to `docs/tranche_a3/`.
- **Resume:** rerun the same kernel with `A3_ARMS`/`A3_EPOCHS`; checkpoints
  persist only if the output is re-attached.
- **COMPLETE 10:28 UTC (`ALL_ARMS_DONE`, ~59 min GPU).** Pulled to
  `/home/bikash/kaggle_out_a3/checkpoints/he2dapi_prior_instance{20,10}_512`
  after preflight SAFE at 10:30 UTC.
- **Training/pixel val (512, val-50):** prior20 is anomalous — e1 L1 0.1597 /
  SSIM 0.5688 / PSNR 12.24, e4 0.1658 / 0.5865 / 11.89, while the prior loss
  fell 0.3819→0.2409 and instance 2.339→1.915. prior10 looks healthy — e4 L1
  0.0263 / SSIM 0.7443 / PSNR 29.26, he_nuclei 0.7343, instance 2.070. A 512
  L1 near 0.16 is a large appearance shift from the seed, so do not interpret
  pixel val; the pre-registered object gate decides.
- **Object eval RUNNING:** `scripts/eval_a3_epochs.sh`, PID 37048, driver
  `logs/tranche_a3_eval_driver.log`, per-epoch logs
  `logs/tranche_a3_eval/*.log`, JSONs `docs/tranche_a3/`. All 8 checkpoints
  (both arms e1–e4), val63/1024 stride 10, StarDist, bootstrap 2000.
  Added `safe_segment_nuclei_stardist()` so a collapsed flat prediction returns
  empty labels instead of aborting StarDist; tests **95 passed, 1 skipped,
  4 deselected**.
- **prior20 e1 object result (val63/1024): FAIL.** micro F1 **0.1022**, loc F1
  0.3417, count error 0.198, density r 0.893, split 0.028 / merge 0.096, blank
  0.0, but `mean_pred_p99` **253.6** (near-white saturated output); pixel val
  also collapsed (L1 0.1597/SSIM 0.5688/PSNR 12.24). It is below legacy micro
  F1 0.1328 and the 0.166 target, and fails the saturation guardrail. Stopped
  prior20 e2–e4; evaluated e1 only and recorded it as DO_NOT_PROMOTE.
- **prior10 eval RUNNING:** `scripts/eval_a3_prior10_epochs.sh`, driver
  `logs/tranche_a3_eval_driver2.log`, e1–e4 on val63/1024. prior10 pixel val was
  healthy (e4 L1 0.0263/SSIM 0.7443/PSNR 29.26), so this is the live arm.
- **A3 RESULT (COMPLETE 12:24 UTC) — DO_NOT_PROMOTE.**
  | arm | ep | micro F1 | loc F1 | count err | density r | split | merge | p99 |
  |---|---|---:|---:|---:|---:|---:|---:|---:|
  | legacy e200 | — | 0.1328 | 0.271 | 0.268 | 0.787 | 0.074 | 0.076 | 40.8 |
  | A2b (prior 20) | e4 | 0.1251 | 0.365 | 0.237 | 0.913 | 0.027 | 0.122 | 254.0 |
  | A3 prior20+inst | e1 | 0.1022 | 0.342 | 0.198 | 0.893 | 0.028 | 0.096 | 253.6 |
  | A3 prior10+inst | e1 | **0.1396** | 0.302 | 0.424 | 0.749 | 0.093 | 0.073 | 39.6 |
  | A3 prior10+inst | e4 | 0.1313 | 0.355 | 0.500 | 0.852 | 0.108 | 0.063 | 37.0 |
  Best arm is +5.1% over legacy (target +25%; bootstrap F1 0.1286, CI
  0.081–0.185 overlapping legacy); count error 0.424 and density r 0.749 fail.
  Instance supervision removed the A2b merge failure (merge 0.073 vs 0.122) but
  replaced it with over-splitting (0.093–0.108) and worse count calibration.
  prior20+instance collapsed pixel output (p99 253.6) and was stopped after e1.
  A2b (prior only) remains the better-balanced checkpoint but still fails.
  Artifacts `docs/tranche_a3/` (+ `results.json`); checkpoints
  `/home/bikash/kaggle_out_a3/checkpoints`. No test945.
- **Decision:** stop the A3 recipe. Per the workplan fork (F1/F2 fail → inspect
  data/eval before buying architecture), the next step is a **zero-GPU
  registration/labels/evaluator audit**: quantify H&E↔DAPI registration on
  train/val, inspect the H&E StarDist teacher (0.05) vs real-DAPI objects, and
  locate the count/shape failure before any further GPU spend. Reverse R2
  planning follows only after that audit (or a user decision to prioritize
  reverse instead). No promotion, no test945.

## 2026-11-12 03:15 UTC — A2b finished on Kaggle; object eval relaunched after reboot

- **Host:** WSL rebooted 2026-11-11 20:01:50 → 2026-11-12 03:10:02 UTC (clean
  poweroff, no crash/OOM line). New boot `036d84f3…`; preflight **SAFE** at
  03:14 UTC (C: 27.7 GB, SwapFree 1024 MB, MemAvailable 2596 MB); only the known
  zero-byte `kaggle_ch2_output/.../checkpoint_epoch14.pt` warning.
- **Training was not affected:** A2b ran on Kaggle and reached
  `KernelWorkerStatus.COMPLETE` at ~15:33 UTC on 2026-11-11; no local training
  process existed to lose.
- **A2b prior loss fell as intended:** `he_nuclei` 0.3821 → 0.2692 → 0.2557 →
  0.2486 (vs A2's rising 0.7426→0.7586), so the weight-20 arm did distill the
  prior. Pixel val: e3 best L1 0.1543 / SSIM 0.6119 / PSNR 12.38 (score 0.2514);
  e4 regressed to 0.1715 / 0.5742 / 11.66.
- **Pulled (filtered):** `/home/bikash/kaggle_out_heprior20/checkpoints/he2dapi_heprior20_512/`
  (per-epoch + best/last/generator + val_history/shortlist). SHA-256:
  e1 `6bf61b79…818e`, e2 `a05c76d1…ce55`, e3 `88b074bb…51b1`,
  e4 `3352dee3…088d`, best `0077c511…f70d`, last `1f4c0a0b…f1ace`.
- **Object eval COMPLETE** (PID 1857 exited `ALL_DONE`; driver
  `logs/heprior20_eval_driver.log`, per-epoch `logs/heprior20_eval/e*.log`,
  JSONs + `docs/heprior20/results.json`). val63/1024 StarDist, bootstrap 2000:
  | arm | micro F1 | F1 95% CI | count err | density r | location F1 | split/merge |
  |---|---|---|---|---|---|---|
  | legacy e200 | **0.1328** | — | 0.268 | 0.787 | 0.2710 | 0.078/0.093 |
  | A2b e1 | 0.0993 | 0.0661–0.1245 | 0.1977 | 0.891 | 0.3405 | 0.028/0.090 |
  | A2b e2 | 0.1087 | 0.0721–0.1377 | **0.1950** | 0.912 | 0.3530 | 0.027/0.097 |
  | A2b e3 | 0.1139 | 0.0741–0.1428 | 0.2508 | **0.935** | **0.3814** | 0.022/0.112 |
  | A2b e4 | **0.1251** | 0.0794–0.1586 | 0.2368 | 0.913 | 0.3647 | 0.027/0.122 |
- **Verdict: DO_NOT_PROMOTE — gate FAIL.** Best F1 (e4 0.1251) is below both the
  +25% target (0.166) and legacy 0.1328; all F1 CIs overlap legacy. However the
  weight-20 prior clearly shifted the generator the right way on
  count/calibration: count error 0.195–0.251 vs 0.268 and density r 0.89–0.935
  vs 0.787, location F1 +26–41% vs legacy. The remaining loss is mask
  extent/IoU (merge rate rises to 0.112–0.122 vs 0.093).
- **Decision:** stop prior-distillation GPU spend; do not extend epochs. No
  tests/launch until the user chooses the next path (reverse Tranche B, a
  merge/delineation-focused arm, or Phase 0 human sign-off). test945 untouched.

## 2026-11-09 08:12 UTC — Tranche A LAUNCH (user-authorized, GPU)

- **Authorization:** user explicitly instructed "launch according to plan" at
  08:0x UTC. Phase 0 human scoring remains unrecorded; this launch is treated as
  an explicit user override, not a Phase 0 exit.
- **Preflight:** `bash scripts/crash_guard.sh --preflight` SAFE at 08:06 UTC
  (C: 25.5 GB free; only the known optional ch2 epoch-14 artifact warns).
- **Kernel:** `bikasash/he-dapi-tranche-a-instance-512` v2 (private, T4,
  internet off), pushed 09:01 UTC after v1 failed at seed discovery,
  <https://www.kaggle.com/code/bikasash/he-dapi-tranche-a-instance-512>;
  staged at `/home/bikash/kaggle_stage/tranche_a/`.
- **v1 failure (08:58 UTC):** seed dataset exposes `checkpoint_last.pt`, not
  `checkpoint_epoch200.pt`; runner now accepts `checkpoint_last.pt` and prefers
  a path containing `legacy`. Code dataset version 2 SHA
  `a40a5eba…c66184b6`.
- **Monitor:** PID `9923`, `scripts/watch_kaggle_tranche_a.sh`, log
  `logs/kaggle_tranche_a_monitor.log` (120 s poll).
- **Runner:** `TRANCH_A_STAGE=both`, `TRANCH_A_EPOCHS=4` (control then instance).
- **Code dataset:** `bikasash/he-dapi-code-tranche-a` ready;
  `code_bundle.zip` SHA-256 `f1a5f2ea…38802b6` (140 KB, 65 entries).
- **Seed:** `bikasash/he-dapi-he2dapi-legacy512-seed` (epoch200 SHA-256
  `6789d7d2…4042aa`; `generator_last.pt` `849697d7…f8891a`).
- **Data:** `bikasash/hemit-dapi-1024-ch0-macenko` (loader reads `mihc[...,2]`).
- **Configs:** control `d35c6a13…fd2764`; instance `47a03ef6…e5a921`.
- **Outputs:** `/kaggle/working/checkpoints/he2dapi_control_512` and
  `/kaggle/working/checkpoints/he2dapi_instance_512`; pull locally after
  completion.
- **Budget/stop:** 8 T4h cap; stop on OOM/NaN, no object progress after 2
  epochs, or material Dice/pixel collapse. No test945.
- **Resume:** rerun the same kernel (per-epoch checkpoints persist) or locally
  resume `checkpoint_last.pt`.

## 2026-11-09 15:34 UTC — Tranche A COMPLETE: gate FAIL, do not promote

- **Kernel v2:** COMPLETE 14:06 UTC (both arms, 4 epochs each, ~54 min GPU).
- **Training (val-50 pixel):** control best e3 L1 0.0244 / SSIM 0.7830 /
  PSNR 29.77; instance e4 L1 0.0243 / SSIM 0.7769 / PSNR 29.80; instance loss
  2.2942 → 1.5033.
- **Object gate (val63/1024, StarDist 2D_versatile_fluo, bootstrap 2000):**
  legacy e200 micro F1 **0.1328**, loc F1 0.2710, count err 0.268, density r
  0.787. Control best 0.1225 / 0.2608 / 0.303 / 0.713. Instance 0.1333 /
  0.2795 / 0.401 / 0.720.
- **Decision:** **DO_NOT_PROMOTE.** Arm B beats Arm A on micro F1 (+8.8%
  relative) but is only +0.4% vs legacy (target +25%) and fails the count
  guardrails (density r 0.720 < 0.90; count error 0.401 vs 0.268). Bootstrap
  CIs overlap; the F1 gain is not established.
- **Artifacts:** `docs/tranche_a/results.json`, per-candidate
  `forward_*_val63_1024.json`/jsonl, generators under
  `/home/bikash/kaggle_out_tranche_a/checkpoints/`.
- **Next:** stop GPU spend per the launch contract. Needs a user decision on a
  different forward strategy (e.g., object-aware loss/selection or data-side
  fix); do not extend this recipe unchanged.

## Earlier 2026-11-09 — Arm B implemented and Tranche A prepared

- **At that time:** no job was running, no Kaggle push; host rebooted
  2026-11-09 06:44 UTC; `crash_guard --preflight` SAFE (C: ~31 GB free).
- **P0.1 in-domain UAT:** both manifest checkpoints ran with SHA checks;
  forward mean 10.87/p99 28, reverse mean 148.6/p99 242;
  `docs/p0_1_in_domain_uat.json`.
- **Evaluator agreement (val63 real DAPI):** Otsu proxy vs StarDist counts
  199.7 vs 200.2, Pearson **0.940**, 10px loc F1 **0.733**; forward F1≈0.13 is
  genuine model failure, not an evaluator ceiling.
  `docs/p0_3_detector_agreement_val63.json`.
- **Provenance:** `checkpoint_epoch200.pt` (SHA `6789d7d2…`) and
  `generator_last.pt` (manifest `849697d7…`) have identical 46/46 G tensors.
- **Arm B code:** `nuclei_aux_targets()` in `datasets.py`; `AuxNucleiHead` +
  `InstanceNucleiLoss` in `losses.py`; `train_paired.py` supports
  `--init-from` and saves `aux_head`/`optimH`. Fast suite **81 passed,
  4 deselected**; 2-epoch CPU smoke at 256/ngf16 logged `instance` and
  exported ONNX.
- **Artifacts:** `configs/hemit_dapi_control_512.yaml`,
  `configs/hemit_dapi_instance_512.yaml`, `scripts/kaggle/train_tranche_a.py`,
  launch contract `docs/TRANCHE_A_LAUNCH.md`.
- **Blocked:** Phase 0 human scoring (`docs/review_p0_3_detectors/scoring_sheet.csv`,
  `docs/p0_6/manual_review_sheet.csv`), GPU quota, explicit launch approval.
  test945 remains reserved.

---

## 0. RESOLVED — HEMIT channel audit (2026-10-23)

**ADR-014 is accepted and the corrected run is complete.** The raw HEMIT RGB
TIFF has **`ch2=DAPI` (blue), `ch0=panCK` (red), `ch1=CD3` (green)**. The legacy
512 model is the real DAPI model; the 1024 `ch0` forward/reverse models and
R-006 are panCK. See [`CHANNEL_AUDIT.md`](CHANNEL_AUDIT.md). The ch2 H5 rebuild
is verified; **do not launch any DAPI run from a `ch0` cache.** Corrected ch2
results are in §0.3 and [`RESULTS.md`](RESULTS.md).

### 0.1 Data correction (completed 2026-10-23 04:35 UTC)

- **Job:** rebuild 256px H5 with `dapi = mihc[...,2]` (DAPI blue), sequential
  val → test → train. Old wrong files renamed `*_256_ch0_invalid.h5`.
- **Command:**
  ```bash
  for s in val test train; do
    PYTHONPATH=. .venv/bin/python -m scripts.data.crop_hemit_h5 \
      --src data/processed/hemit_${s}_1024.h5 \
      --out data/processed/hemit_${s}_256.h5 \
      --size 256 --compression lzf
  done
  ```
- **PID:** `13311`; **log:** `logs/rebuild_256_ch2.log`.
- **Expected:** `hemit_{val,test,train}_256.h5` with attrs
  `dapi_channel=2`, `channel_order=panCK,CD3,DAPI`; sizes ~104MB / 148MB /
  596MB. Streaming, <2GB RAM.
- **Result:** DONE 04:35:46 UTC, exit 0. Verified val/test/train `dapi` is
  byte-identical to the center crop of `mihc[...,2]` (indices 0/17/629 on val),
  attrs `dapi_channel=2`; sizes 102MB/152MB/596MB. Old ch0 derivatives are
  preserved as `*_256_ch0_invalid.h5`.
- **Loader:** `PairedHEMITDataset` and `UnpairedDataset` now prefer
  `mihc[...,2]`, so the wrong 1024 `dapi` cache is ignored. Full suite:
  51 passed, 1 skipped.
- **Legacy re-verification:** 50-crop val on the legacy 512 checkpoint
  (SHA-256 `6789d7d2…4042aa`) gives FID 146.27, LPIPS 0.2468, PSNR 29.52,
  SSIM 0.7662, Pearson 0.5323, L1 0.0221; saved to
  `docs/metrics_dapi_512_legacy_val50.json`. This confirms it predicts DAPI.
- **Artifact proof (2026-10-23 10:53 UTC):** `hemit_{train,val}_512.h5["dapi"]`
  is array-equal to `mihc[...,2]`; public HF `he2dapi_unet_epoch169.pt`
  (SHA-256 `c87751…e2afdc`) has 46/46 generator tensors exactly equal to local
  `checkpoint_epoch169.pt["G"]`.
- **Next:** R-007 completed but is invalid for selection; paired U-Net remains
  default. Stage 2.5 (forward/reverse quality) is next after the quota reset.

---

## 0.2 COMPLETED corrected run — paired ch2 1024, both directions (2026-10-23 04:54–08:55 UTC)

- **Kernel:** `bikasash/he-dapi-paired-ch2-1024-both` v1
  (`/tmp/kaggle_kernel_paired_ch2_1024/`), GPU T4, private.
- **Push command:**
  ```bash
  KAGGLE_API_TOKEN="$(cat ~/.kaggle/api_token)" \
    .venv/bin/kaggle kernels push -p /tmp/kaggle_kernel_paired_ch2_1024
  ```
- **Data:** `bikasash/hemit-dapi-1024-ch0-macenko` (historical name; `mihc`
  intact, loader reads `mihc[...,2]`) + `bikasash/he-dapi-code-dapi-1024`
  v2026-10-23 04:53 (ADR-014 loader/both runner).
- **Plan:** `DAPI_DIRECTION=both`, `DAPI_STAGE=all`,
  `DAPI_PRETRAIN_EPOCHS=14`, `DAPI_FINETUNE_EPOCHS=2`,
  `DAPI_FINETUNE_STEPS=500`. Forward then reverse.
- **Outputs (kernel):** `/kaggle/working/checkpoints/dapi_{pretrain,finetune}/`,
  `/kaggle/working/checkpoints/dapi2he_{pretrain,finetune}/`.
- **Expected:** ~4–5 h; quota was **6.18 h remaining** at 04:45 UTC.
- **Stop rule:** if either direction exceeds ~2.4 h before fine-tune, cancel and
  keep the partial checkpoint; do not exhaust quota without a result.
- **Resume:** re-push the same kernel; `--resume auto` continues from the
  highest checkpoint if the output is reattached.
- **Local monitor:** PID `15902`, log `logs/kaggle_ch2_monitor.log`. The first
  output pull filled the 1.9GB `/tmp` tmpfs; checkpoints were re-pulled to
  `/home/bikash/kaggle_ch2_output`, log included.
- **Status:** `KernelWorkerStatus.COMPLETE` at 08:55 UTC; quota used ~27.3h,
  2.67h left. Both directions exit 0.
- **Verified from log:** CUDA T4, H5-only (`hemit_train_1024.h5` 11.52GB),
  `[DIRECTION] he2dapi` / `dapi2he`, `device cuda`; loader target confirmed
  against `mihc[...,2]` (MAE 0.0 vs ch2, corr 1.0 on val crop).
- **Caveats:** pretrain used 512 crops from the 1024 H5 (`patch 512 != file 1024`
  warning); DISTS was disabled (`use_dists` requires `dists_on_cpu: true`, a
  code/logic bug); no val-based checkpoint selection; only 500 fine-tune steps.
- **Canonical checkpoints** (copied into repo, gitignored):
  - `resources/models/checkpoints/he2dapi_ch2_1024/checkpoint_last.pt`
    SHA-256 `78b15ef57ef62555bcb645acca501340d6dd56348f4b17681a3b2e273952ebd5`
  - `resources/models/checkpoints/dapi2he_ch2_1024/checkpoint_last.pt`
    SHA-256 `5f930960c6fd5a0adb3beb40e1a4d1d1d239e24908b7d38c2012af8cba870f98`
- **Status docs:** `docs/metrics_ch2_1024_forward_val50.json`,
  `docs/metrics_ch2_1024_reverse_val50.json`,
  `docs/metrics_ch2_1024_{forward,reverse}_pretrain512_val50.json`.

---

## 0.3 Corrected ch2 1024 results (50 val crops, no full-split claim)

| Run | px | FID ↓ | LPIPS ↓ | PSNR | SSIM | Pearson | L1 ↓ | Dice |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Legacy 512 DAPI (200 ep) | 512 | **146.27** | **0.2468** | **29.52** | 0.7662 | 0.5323 | **0.0221** | — |
| ch2 forward pretrain | 512 | 184.73 | 0.4044 | 27.54 | 0.7431 | 0.2877 | 0.0296 | 0.0381 |
| ch2 forward fine-tune | 1024 | 215.38 | 0.3899 | 27.91 | **0.7733** | **0.5515** | 0.0250 | 0.0828 |
| ch2 reverse pretrain | 512 | 372.22 | 0.5908 | 15.13 | 0.4619 | 0.6448 | 0.1613 | — |
| ch2 reverse fine-tune | 1024 | **282.92** | **0.5317** | **15.42** | **0.4891** | **0.6644** | **0.1505** | — |
| panCK reverse (invalid DAPI) | 512 | 313.18 | 0.6051 | 13.25 | 0.4960 | 0.4634 | 0.2009 | — |

Both corrected directions are **valid but not release quality**. Forward does
not beat the 200-epoch legacy 512 model on FID/LPIPS/PSNR/L1; reverse improves on
the invalid panCK baseline but remains blurry/low-contrast (SSIM 0.489, PSNR
15.42). More 1024 fine-tuning is the next cheap test; do not promote or publish
these checkpoints.

---

## 0.4 INCIDENT — WSL VM termination, 2026-10-23 09:30 UTC

**Verdict: host disk ceiling, not a Python/OOM crash.**

- Boot `-1` (`e4c11b9f…`) ran 2026-10-22 15:17:19 → 2026-10-23 09:30:01 UTC and
  ended abruptly: the last journal line is the 09:30:01 cron entry, there is no
  shutdown target, and the next boot (`d4a60901…`, 09:37:20 UTC) logged
  `system.journal … corrupted or uncleanly shut down`.
- No Linux OOM line in boot `-1`; no Windows Kernel-Power 41 for this event.
  The WSL VM was terminated host-side.
- **Cause: Windows `C:` is full — 256 MB free at 09:52 UTC (475.5 GB volume).**
  The WSL `ext4.vhdx` is **166.9 GB (155.4 GiB)** and cannot grow. Writes that
  need new blocks fail with ENOSPC even though `df` inside WSL shows 821 GB
  free: that is the sparse vhdx's virtual maximum, not real disk.
- **Evidence chain:**
  - `logs/kaggle_ch2_monitor.log` ends at 08:55 with
    `[Errno 28] No space left on device`.
  - The first pull filled the 1.9 GB `/tmp` tmpfs; the re-pull to `/home` left
    `kaggle_ch2_output/checkpoints/dapi_pretrain/checkpoint_epoch14.pt` at
    **0 bytes** (09:08 UTC).
  - `crash_guard --preflight` at 09:52: `C: free 256 MB < 8192 MB` → BLOCKED.
- **Resolved 2026-10-23 10:37 UTC.** Removed only verified duplicates/caches:
  inside WSL 53.1 GB (`kaggle_dapi_1024` 16G; HEMIT/BCI/transplant/maxpmx/
  MHIST archives ~33G; invalid `*_256_ch0_invalid.h5` 0.85G; `~/.cache/uv`
  2.5G) and Windows safe caches 5.2 GB (pip 2.4G, Ollama updates 1.6G, Temp,
  SoftwareDistribution, browser caches, Downloaded Installations). **No
  checkpoint or extracted dataset was touched.** `C:` free rose **0.25 → 12.07
  GB** (9.7–12 GB while the Windows pagefile resizes). The `ext4.vhdx` still
  reports ~156 GB and was **not compacted**; the gain is from deleted
  files/caches and pagefile movement, so do not assume the vhdx shrank.
  `--preflight` now returns `RESULT: SAFE`.

**Loss audit — nothing scientifically important lost.**

| Artifact | State |
|---|---|
| Kaggle `bikasash/he-dapi-paired-ch2-1024-both` | **COMPLETE, exit 0, 08:55 UTC**; nothing to resume |
| Full Kaggle output | `/home/bikash/kaggle_ch2_output`, 2.2 GB, 33 files |
| Forward `he2dapi_ch2_1024/checkpoint_last.pt` | intact, SHA-256 `78b15ef5…52ebd5` (matches §0.2) |
| Reverse `dapi2he_ch2_1024/checkpoint_last.pt` | intact, SHA-256 `5f930960…ba870f98` (matches §0.2) |
| `dapi_pretrain/checkpoint_epoch14.pt` | **0 bytes / truncated** (optional epoch snapshot; `epoch13`, `checkpoint_last`, `generator_last` intact → no resume impact) |
| Local monitor PID 15902 | died with the VM (expected) |
| Code/docs | intact; working tree still uncommitted |

**Guard installed 2026-10-23 09:57 UTC** — `scripts/crash_guard.sh`:

- `--preflight`: hard gates (C: ≥ 8 GB, WSL root ≥ 4 GB, SwapFree ≥ 300 MB,
  MemAvailable ≥ 800 MB, no 0-byte checkpoints). Exit `2` = do not launch.
- `--sample`: 5-minute heartbeat (`logs/crash_reports/heartbeat.log`).
- `--boot-check`: writes a forensic report after any boot-id change.
- `--report`, `--watch PID`, `--install-cron`.
- `logs/boot_launch.sh`, `logs/keepalive_week.sh`, and
  `scripts/train_unpaired_safe.sh` now call `--preflight` and refuse to launch
  when it is red. Cron records heartbeats every 5 min and a boot report at
  reboot.
- **Hard rule: no training launch and no Kaggle output pull until
  `bash scripts/crash_guard.sh --preflight` exits 0.**

---

## 0.5 R-007 (Stage 2.3) — COMPLETE, INVALID FOR SELECTION

**Status: COMPLETE 2026-10-23 12:13 UTC, exit 0.** Kernel
`bikasash/he-dapi-cyclegan-ch2-256-r-007`, version 1. Training finished all 10
epochs (416–430 s/epoch; epoch 10 G 1.1104, D 0.4318). The result **cannot be
used for the Stage 2.4 decision**:

- The kernel eval command omitted `--metrics fid,lpips`, so
  `eval_cyclegan.json` has `val_FID: null` and `val_LPIPS: null`. The primary
  comparison metrics do not exist.
- The raw eval (`L1 0.3449`, `PSNR 8.45`, `SSIM 0.2215`, `Pearson -0.2984`)
  is also invalid: R-007's generator used `Tanh` output (`[-1,1]`) while
  `eval_offline` compared it directly with `[0,1]` targets. A 5-crop spot check
  with the correct denormalization gives PSNR 12.25 / SSIM 0.3698 / Pearson
  -0.2975, still far below the paired reference (15.45 / 0.4772). Even a valid
  re-eval would not be competitive.
- The run is only 10 epochs on 3,717 crops, so it is also undertrained relative
  to the paired baseline. It is a failed smoke run, not a fair architecture
  verdict.

**Artifacts:** archived invalid JSON `docs/metrics_cyclegan_ch2_256_r007_invalid.json`;
`cyclegan_G_last.pt` (SHA-256 `815023a0…9e4857`) and `generator_last.pt`
(SHA-256 `d5ef563e…39956f`) in
`/home/bikash/kaggle_r007_output/checkpoints/hemit_cyclegan_ch2_256/`.
The full output pull would have downloaded ten 289 MB epoch checkpoints; it was
stopped and a filtered pull fetched only the 91 MB needed artifacts.

**Code fixes applied after the run:** `ResnetGenerator` now ends in `Sigmoid`
so its `[0,1]` output matches the `[0,1]` losses/eval; the Kaggle kernel now
passes `--metrics fid,lpips`; regression tests pass (`43 passed, 3 deselected`).
Legacy `Tanh` CycleGAN checkpoints (R-006/R-007 and the old
`dapi2he/cyclegan_G_last.pt`) are not valid under the fixed code. The Kaggle
code dataset still contains the pre-fix copy; re-upload it before any future
CycleGAN run (none is planned).

**Decision:** R-007 is **inconclusive/invalid**; the paired U-Net remains the
default. Do not spend more GPU quota on CycleGAN. The next GPU spend is Stage
2.5 (longer 1024 paired schedule with val-based selection) after the
`2026-10-24 00:00 UTC` quota reset.

**Correct ch2 reference:** paired reverse `dapi2he_ch2_1024` at **256 px, 50
val crops** = **FID 285.29, LPIPS 0.5129, PSNR 15.45, SSIM 0.4772, L1 0.1548**
(`docs/metrics_ch2_1024_reverse_256_val50.json`). At **1024 px** the same
checkpoint gives FID 282.92 / LPIPS 0.5317 / SSIM 0.4891
(`docs/metrics_ch2_1024_reverse_val50.json`); do not mix resolutions. The old
`342.98 / 0.5904` reference is **ch0 panCK and must not be used**.

---

## 0.6 Stage 2.5 reverse — COMPLETE 2026-10-23 ~15:00 UTC (output pulled 2026-10-24)

**Status: COMPLETE (exit 0), 4/4 epochs.** The quota did not kill it; it ran
~2 h 2 min on a T4 and finished the full 4-epoch schedule. Output was pulled to
`/home/bikash/kaggle_out_stage25_reverse/` (518 MB) at 2026-10-24 03:00 UTC.

- **Result (training-time val, 50 crops):** L1 0.1520, PSNR 15.24,
  `SSIM` 0.2225. **Do not read 0.2225 as SSIM**: `validate()` used
  `SSIMLoss`, which returns 1-SSIM (or a cosine proxy when kornia is absent),
  so the best-checkpoint score was inverted. This is fixed in the 2026-10-24
  code bundle; the real SSIM/FID/LPIPS must come from `eval_offline`.
- **Checkpoints:** `checkpoint_best.pt` and `checkpoint_last.pt` are both
  epoch 3 (4th epoch) and have identical generator weights
  (G hash `a3afeab7…`); `checkpoint_best` SHA-256 `53c8d3e5…`, last
  `98b74b76…`. Epochs 1–4 are preserved locally.
- **Next:** run the Stage 2.5 eval kernel (val 630 + FID/LPIPS on 50 crops;
  test 945 is skipped because the 1024 Kaggle dataset has no test H5).

### 0.6.1 Original launch record (2026-10-23 12:56 UTC)

User approved using the remaining ~1.1 GPU-h because per-epoch checkpoints allow
resume after the quota reset. Datasets were uploaded and the training kernel was
pushed at 12:56 UTC.

- **Kernel:** `bikasash/he-dapi-paired-stage25-reverse` v1
  (https://www.kaggle.com/code/bikasash/he-dapi-paired-stage25-reverse).
- **Push command:**
  ```bash
  KAGGLE_API_TOKEN="$(cat ~/.kaggle/api_token)" \
    .venv/bin/kaggle kernels push -p /home/bikash/kaggle_stage/stage25_kernel
  ```
- **Datasets:** `bikasash/he-dapi-code-stage25` (code_bundle.zip, 60 KB) and
  `bikasash/he-dapi-dapi2he-ch2-1024-seed` (checkpoint_last.pt, 78.3 MB), both
  private and `ready`; plus the existing
  `bikasash/hemit-dapi-1024-ch0-macenko` H5 payload.
- **Outputs (kernel):** `/kaggle/working/checkpoints/dapi2he_quality/`:
  `checkpoint_epoch*.pt`, `checkpoint_last.pt`, `checkpoint_best.pt`,
  `generator_last.pt`, `generator_best.pt`.
- **Expected stop:** quota exhaustion after ~1–2 epochs; epoch 1 is saved at
  ~33 min, so a quota kill does not lose the run.
- **Resume (after reset):** pull only the output/checkpoints, create a private
  resume dataset (e.g. `bikasash/he-dapi-stage25-resume`), add it to the
  kernel's `dataset_sources`, and re-push the same kernel. The quality stage
  detects a quality checkpoint and continues from the next epoch instead of
  resetting to epoch 1. Run `bash scripts/crash_guard.sh --preflight` before
  pulling.
- **Monitor:** `kaggle kernels status bikasash/he-dapi-paired-stage25-reverse`;
  log-only pull:
  `kaggle kernels output ... -p /home/bikash/kaggle_stage25_logs --file-pattern '.*\.log$'`.

- **Seed:** `resources/models/checkpoints/dapi2he_ch2_1024/checkpoint_last.pt`,
  SHA-256 `5f930960…ba870f98` (epoch 1, direction `dapi2he`). Staged copy:
  `/home/bikash/kaggle_stage/stage25_seed/checkpoint_last.pt` (79 MB).
- **Config:** `configs/hemit_dapi2he_quality_1024.yaml` — 4 epochs, batch 1 ×
  grad-accum 8, lr 3e-5, fp32, GAN 3 / L1 50 / SSIM 10 / colour 20 / gradient
  25; DISTS off (offline VGG risk). Fixed validation: 50 crops from
  `hemit_val_1024.h5` every epoch.
- **Selection:** `score = val_L1 + 0.25 × (1 − val_SSIM)`; saves
  `checkpoint_best.pt` and `generator_best.pt` in addition to
  `checkpoint_last.pt`. Final FID/LPIPS on best and last; test 945 only once for
  the selected checkpoint.
- **Code changes:** `src/models/train_paired.py` gained `validate()`,
  `--val-h5/--val-num/--val-every`, and best-checkpoint saves;
  `src/models/losses.py` now moves VGG to the input device and the DISTS gate
  respects `dists_weight` on CUDA; `scripts/kaggle/eval_dapi_1024.py` now
  evaluates best/last with `--metrics fid,lpips --metric-num 50`.
  Tests: **44 passed, 3 deselected**.
- **Local staging (uploaded):**
  - code: `/home/bikash/kaggle_stage/stage25_code/` (~312 KB; `code_bundle.zip`
    + minimal `scripts/kaggle`)
  - seed: `/home/bikash/kaggle_stage/stage25_seed/` (79 MB)
  - training kernel: `/home/bikash/kaggle_stage/stage25_kernel/`
    (`bikasash/he-dapi-paired-stage25-reverse`)
  - eval kernel: `/home/bikash/kaggle_stage/stage25_eval/`
    (`bikasash/he-dapi-paired-stage25-eval`; uses the training kernel output)
- **Data:** existing `bikasash/hemit-dapi-1024-ch0-macenko` (historical name;
  loader reads `mihc[...,2]`).
- **Budget/stop:** ~14,868 microbatches (~1,859 optimizer steps). The 2026-10-23
  1024 fine-tune measured ~0.53 s/microbatch on the T4, so expect **~2.2 h
  training + ~0.5 h eval**; quota will stop this first attempt after ~1–2
  epochs. Stop at 4 h or on OOM/no-progress; keep partial checkpoints.
- **Eval (after training completes):**
  ```bash
  KAGGLE_API_TOKEN="$(cat ~/.kaggle/api_token)" \
    .venv/bin/kaggle kernels push -p /home/bikash/kaggle_stage/stage25_eval
  ```
  Run `bash scripts/crash_guard.sh --preflight` before any output pull. Do not
  launch while `SwapFree < 300 MB`.

## 0.7 Stage 2.5b forward — LAUNCHED 2026-10-24 03:10 UTC (long run)

**Why a new forward experiment, not the 4-epoch Stage 2.5 recipe.** The
2026-10-22 forward quality pass (panCK ch0, same 4-epoch colour/gradient recipe)
was a **negative result**: FID 77.14 → 89.32 at 512px, LPIPS 0.1407 → 0.1412,
PSNR 33.88 → 32.49, SSIM 0.728 → 0.664. Repeating that recipe on `ch2` would
spend quota on a known-bad loss mix. The forward direction is also the product's
primary direction, and its best checkpoint is still the **legacy 512 epoch-200**
model (FID 146.27 / SSIM 0.7662), while the corrected 1024 `ch2` model is
undertrained (FID 215.38) after only 2×500 fine-tune steps.

**Hypothesis H1:** a long, paper-aligned 1024 fine-tune seeded from the legacy
512 epoch-200 checkpoint beats both the 1024 `ch2` baseline and the legacy 512
model on val FID/LPIPS, without colour collapse.

- **Kernel:** `bikasash/he-dapi-paired-stage25b-forward` (private, T4,
  internet off). Staged at
  `/home/bikash/kaggle_stage/stage25b_forward/`.
- **Push command:**
  ```bash
  KAGGLE_API_TOKEN="$(cat ~/.kaggle/api_token)" \
    .venv/bin/kaggle kernels push -p /home/bikash/kaggle_stage/stage25b_forward
  ```
- **Datasets:** `bikasash/he-dapi-code-stage25` (new version 2026-10-24 03:05:
  real-SSIM validation, eval skips missing test, forward long config),
  `bikasash/he-dapi-he2dapi-legacy512-seed` (new, 78.3 MB, SHA-256
  `6789d7d2…4042aa` = `resources/models/checkpoints/he2dapi/checkpoint_epoch200.pt`),
  `bikasash/hemit-dapi-1024-ch0-macenko` (train/val H5; loader reads
  `mihc[...,2]`).
- **Config:** `configs/hemit_dapi_quality_1024.yaml` — 20 epochs, batch 1 ×
  grad-accum 8, lr 3e-5 (paper), fp32, GAN 1 / L1 50 / SSIM 10 / nuclei Dice 2,
  **colour 0 / gradient 0** (negative-result ablation), DISTS off. Fixed val:
  50 crops from `hemit_val_1024.h5` every epoch; `checkpoint_best.pt` selected
  by `L1 + 0.25*(1 - SSIM_skimage)`.
- **Compute:** ~1,802–1,881 s/epoch measured in Stage 2.5, so 20 epochs ≈
  **10 h**; fits one T4 session. Stop on OOM/no-progress; per-epoch checkpoints
  survive a quota stop.
- **Outputs:** `/kaggle/working/checkpoints/dapi_quality/` (epochs, last, best,
  generators). Pull after completion, then run the eval kernel on val 630 with
  FID/LPIPS (50 metric crops).
- **Gate:** val FID **and** LPIPS below the legacy 512 reference (146.27 /
  0.2468) and below the 1024 ch2 baseline (215.38 / 0.3899), with no visible
  colour collapse/hallucination. Otherwise record a negative result and keep
  the legacy 512 model as default.
- **Concurrent:** `bikasash/he-dapi-paired-stage25-eval` is pushed at the same
  time to evaluate the completed Stage 2.5 reverse checkpoints (val 630 +
  FID/LPIPS); the two runs use separate kernels. Monitor quota; total expected
  spend ≈ 10.5 GPU-h of the fresh weekly allowance.

## 0.8 M2 val630 validation — COMPLETE 2026-11-02 06:46 UTC

**Decision:** the next stage is product validation, not more GPU training. M1's
real-artifact signature gate passed on both manifest-pinned directions: actual
SHA-256, real HEMIT patch inference, output shape/mode, model ID/SHA headers, and
synthetic warning. The evaluator now fails closed on missing data/SHA mismatches,
writes per-image metrics/provenance, and computes deterministic source-prefix
cluster bootstrap CIs. Tests: **60 passed, 4 deselected**, plus **1 real-artifact
slow test passed**; two-image end-to-end eval smoke passed.

**Completion:** both directions exited normally; launcher 4038 and eval children
have exited. Both JSONL files contain exactly 630 rows / 10 source groups.
Forward: L1 0.02523, PSNR 29.23, SSIM 0.7389 (CI 0.7261–0.7510), Pearson
0.5072, pixel Dice 0.1526. Reverse: L1 0.10536, PSNR 17.60, SSIM 0.4672
(CI 0.4278–0.5078), Pearson 0.6906. Full CIs are in the output JSON and
`RESULTS.md`. No eval process remains; post-run preflight SAFE at 06:47 UTC
(C: 26.4GB, SwapFree 1023MB). **M2 quantitative val metric collection is done;
M2 biological review/UAT is not.**

- **Scope:** forward then reverse, sequential on CPU, **val630 only**. No test945,
  FID/LPIPS, training, Kaggle output pull, or model promotion.
- **Models:** forward `he2dapi/generator_last.pt` SHA-256
  `849697d73e9315a558d5963d1fa256e79fdaeefd1eb541017a1f196596f8891a`;
  reverse `dapi2he/generator_epoch20.pt` SHA-256
  `8d275c83bef894f431ade2c149dc43473c6dd9d2548c2eb4b1268a7f7dff802c`.
- **Inputs:** `data/processed/hemit_val_512.h5`, 630 rows, SHA-256
  `b2b7a382890a66c5e85f5a012d50b02850af14e6ea77c21346e697259ba8d201`;
  sorted filenames from `data/raw/hemit/extracted/val/{input,label}`. CIs are
  **source-prefix cluster bootstrap**, not patient-level.
- **Code/config identity:** `src/models/eval_offline.py` SHA-256
  `cb3511473a71e09c33acdde60c59a248693ab3f9b0536228709b8d715b475057`;
  `resources/models/manifest.json` SHA-256
  `b0c30d8961ab15064a85a7956a7af5d11d6625d6f0b0c457e7416db490a52915`.
  Bootstrap 10,000 resamples, seed `20261102`, patch 512, OMP/MKL 4 threads.
- **Log/PID:** `logs/m2_val630.log`, launcher/session PID **4038** in
  `logs/m2_val630.pid`; first child evaluator PID 4047. Preflight SAFE at 06:16
  (C: 21.8GB, SwapFree 1023MB; only the known optional zero-byte warning).
  Expected tens of minutes per direction; stop on OOM,
  SwapFree <300MB, or no progress for 20 minutes.
- **Outputs:** `docs/m2_{he2dapi,dapi2he}_val630.json` and
  `docs/m2_{he2dapi,dapi2he}_val630_per_image.jsonl`.
- **Launch/resume command from repo root** (resume reruns both read-only val
  directions and overwrites only their own M2 outputs):
  ```bash
  setsid nohup bash -lc '
    set -e
    echo $$ > logs/m2_val630.pid
    export PYTHONPATH=/home/bikash/he-dapi-translator
    export OMP_NUM_THREADS=4 MKL_NUM_THREADS=4
    .venv/bin/python -u -m src.models.eval_offline \
      --manifest resources/models/manifest.json \
      --checkpoint resources/models/checkpoints/he2dapi/generator_last.pt \
      --direction he2dapi --split val --h5 data/processed/hemit_val_512.h5 \
      --patch-size 512 --num 630 --provenance-root data/raw/hemit/extracted \
      --per-image-out docs/m2_he2dapi_val630_per_image.jsonl \
      --bootstrap 10000 --bootstrap-seed 20261102 --bootstrap-group source \
      --label m2-he2dapi-legacy512-epoch200 --target "DAPI ch2" \
      --out docs/m2_he2dapi_val630.json
    .venv/bin/python -u -m src.models.eval_offline \
      --manifest resources/models/manifest.json \
      --checkpoint resources/models/checkpoints/dapi2he/generator_epoch20.pt \
      --direction dapi2he --split val --h5 data/processed/hemit_val_512.h5 \
      --patch-size 512 --num 630 --provenance-root data/raw/hemit/extracted \
      --per-image-out docs/m2_dapi2he_val630_per_image.jsonl \
      --bootstrap 10000 --bootstrap-seed 20261102 --bootstrap-group source \
      --label m2-dapi2he-stage25b-epoch20 --target "H&E-like visualization" \
      --out docs/m2_dapi2he_val630.json
  ' >> logs/m2_val630.log 2>&1 < /dev/null &
  ```

## 0.9 M2 biological proxy + blinded GT review — COMPLETE 2026-11-02 07:41 UTC

**Completion (DeepSeek):** exit `0`; evaluator PID 7797 exited. Forward object
proxy completed 630 rows / 10 source groups and both blinded review packs have
16 cases each. Strict object F1 is **0.0636** (95% source-prefix CI
0.0499–0.0772), while count density correlation is **0.929** and mean counts are
close (GT 226.1 vs pred 214.0). The proxy does **not** pass a clinical utility
gate: translated DAPI preserves cell-density patterns but not nucleus-level
boundaries. Seven patches had <=2 predicted objects; several also had high pixel
SSIM, showing why object metrics were needed. No test945, training, or promotion.
Post-run preflight `SAFE` (C: ~22GB, SwapFree ~1.0GB).

**Why:** M2 val630 pixel metrics are complete, but object-level nuclear utility
and a blinded ground-truth review pack did not exist. No validated nuclei
detector is installed (`cellpose`/`stardist` absent), so this run uses a frozen
classical Otsu+watershed detector as an explicit **proxy only**. It does not
satisfy AR-09 or establish clinical utility.

**DeepSeek changes (reason):**
- `src/models/eval_nuclear.py` — new val-only object-level proxy and blinded
  A/B review-pack builder; needed to launch the next M2 gate without test945 or
  retraining. Detector is identical on GT and prediction; matching is
  one-to-one Hungarian at IoU >= 0.5.
- `src/models/eval_offline.py` — shared frozen-generator loader and
  caller-selected bootstrap metrics; needed so object metrics reuse the same
  10-source-prefix deterministic CIs instead of duplicating/altering the
  protocol.
- `tests/test_eval_nuclear.py` — regression tests for segmentation, object
  matching, 0–1 output scaling, blind determinism, and custom bootstrap.
- Documentation/tracker edits below are by **DeepSeek** to remove the stale
  `M2_VAL630_RUNNING` state and record the actual completed metrics/reasons.

**Verified GT:** `dapi == mihc[...,2]` on val samples; 630 rows, 512px, HEMIT;
DAPI uint8 range 1–98. Worst forward pixel L1 is index 190 (`0.048231`); best is
`0.002898`. Review cases are sampled evenly across all 630 rows.

**Scope:** forward object metrics on all val630; blinded review packs (16 cases
each direction) from the same val H5. **No test945, no training, no Kaggle, no
model promotion.** Review sheets show `Input | A | B`; A/B order is shuffled
per case and the separate `key.json` must not be opened before scoring.

**Artifacts:**
- `docs/m2_he2dapi_nuclear_object_val630.json`
- `docs/m2_he2dapi_nuclear_object_val630_per_image.jsonl`
- `docs/review_m2/{he2dapi,dapi2he}/contact_sheet.png`
- `docs/review_m2/{he2dapi,dapi2he}/cases/case_XX.png`
- `docs/review_m2/{he2dapi,dapi2he}/key.json`

**Identity:** manifest SHA-256
`b0c30d8961ab15064a85a7956a7af5d11d6625d6f0b0c457e7416db490a52915`;
val H5 SHA-256
`b2b7a382890a66c5e85f5a012d50b02850af14e6ea77c21346e697259ba8d201`;
`src/models/eval_nuclear.py` SHA-256
`fc48ec81bb022847543e042752ab079a0fe31ede75198145d92105a1fcbda432`;
forward checkpoint SHA-256 `849697d7…f8891a`; reverse `8d275c83…7dff802c`.
Tests: **66 passed, 4 deselected**; preflight `SAFE` at 07:15 UTC (C: 22.0GB,
SwapFree 1021MB; only the known unrelated truncated historical checkpoint).

**Log/PID:** launcher/session PID **7788** in `logs/m2_biological_proxy.pid`;
evaluator child PID **7797** ran 07:15–07:41 UTC and exited. Log
`logs/m2_biological_proxy.log`; exit `0` in `logs/m2_biological_proxy.exit`.
Runtime 26 min CPU; post-run preflight `SAFE`.

**Launch/resume command from repo root** (read-only; reruns overwrite only these
M2 proxy/review outputs):
```bash
setsid nohup bash -lc '
  set -e
  echo $$ > logs/m2_biological_proxy.pid
  export PYTHONPATH=/home/bikash/he-dapi-translator
  export OMP_NUM_THREADS=4 MKL_NUM_THREADS=4
  .venv/bin/python -u -m src.models.eval_nuclear \
    --mode both --num 630 \
    --manifest resources/models/manifest.json \
    --checkpoint resources/models/checkpoints/he2dapi/generator_last.pt \
    --reverse-checkpoint resources/models/checkpoints/dapi2he/generator_epoch20.pt \
    --h5 data/processed/hemit_val_512.h5 \
    --provenance-root data/raw/hemit/extracted \
    --per-image-out docs/m2_he2dapi_nuclear_object_val630_per_image.jsonl \
    --bootstrap 10000 --bootstrap-seed 20261102 \
    --out docs/m2_he2dapi_nuclear_object_val630.json \
    --review-dir docs/review_m2 --review-n 16 --review-seed 20261102
  echo $? > logs/m2_biological_proxy.exit
' >> logs/m2_biological_proxy.log 2>&1 < /dev/null &
```

## 0.10 M2 representative patch UAT — QUICK UAT COMPLETE; SERVER STOPPED 2026-11-03 05:30 UTC

**Next job selected from the tracker:** serve the production-built patch UI/API for
representative user UAT. Pathologist scoring of the blinded A/B packs remains a
human gate. **No training, test945 access, Kaggle job, output pull, or model
promotion is justified or launched.** The frontend production build completed
successfully before this record was written.

- **Session/PID:** session `m2_patch_uat`; server PID **1955**, recorded in
  `logs/m2_patch_uat.pid`.
- **Log:** `logs/m2_patch_uat.log`.
- **Code/config identity:** git `4311c60` plus the existing uncommitted working
  tree; manifest SHA-256
  `b0c30d8961ab15064a85a7956a7af5d11d6625d6f0b0c457e7416db490a52915`;
  built UI `src/frontend/dist/`.
- **Launch/resume command from repo root:**
  ```bash
  setsid nohup bash -lc '
    echo $$ > logs/m2_patch_uat.pid
    export PYTHONPATH=/home/bikash/he-dapi-translator
    export OMP_NUM_THREADS=2 MKL_NUM_THREADS=2
    exec .venv/bin/uvicorn src.backend.main:app --host 0.0.0.0 --port 8000
  ' >> logs/m2_patch_uat.log 2>&1 < /dev/null &
  ```
- **UAT URL:** `http://localhost:8000/`; API checks: `/health` and `/models`.
- **Stop command:** `kill "$(cat logs/m2_patch_uat.pid)"` after UAT, or on
  OOM/resource pressure. Resume with the launch command above.
- **Startup verification:** PID 1955 listened on port 8000; `/health` returned
  `ready:true` for both pinned models with matching SHAs, `/models` returned 200,
  and the built UI returned HTTP 200.
- **Quick-UAT outcome (user, 2026-11-03):** the example H&E and DAPI images were
  translated through the UI. User feedback: DAPI→H&E is promising but needs
  improvement; H&E→DAPI needs substantially more work. Outputs are
  `data/test/synthetic_{he2dapi,dapi2he}.png`. These are example-image/OOD UAT
  artifacts, **not HEMIT test945 or quantitative validation**. Server PID 1955
  was stopped cleanly at 05:30 UTC after the session.
- **Follow-up:** the improvement R&D and staged gates are in
  [`MODEL_IMPROVEMENT_WORKPLAN.md`](MODEL_IMPROVEMENT_WORKPLAN.md). GPU quota is
  exhausted; Phase 0 is CPU/no-GPU work. Do not launch training until Phase 0
  exits and quota is available.

## 1. Current stage

| Item | State (verified 2026-11-04 06:15 UTC) |
|---|---|
| Roadmap phase | **M1 real-artifact gate PASSED → M2 UAT done; Phase 0 no-GPU repair active** |
| Sub-stage | **P0.3 evaluator implemented; P0.4–P0.6 complete; manual detector review is the remaining Phase 0 human gate** |
| Primary compute | **None; UAT server PID 1955 stopped; no training/Kaggle process** |
| Primary run status | M2 val630/object proxy/quick UAT **COMPLETE**; P0.3 val63 StarDist baseline **COMPLETE** |
| **Primary run validity** | OOD UAT inputs; val630 Otsu F1 0.0636; StarDist val63 IoU F1 0.0728 but location F1 0.2418 and count error 26.2%. Reverse location F1 0.4815, recall 32.9%, counterfactual 7/7. No test945 access |
| Local CPU training | **STOPPED**; no training or Kaggle job launched; quota exhausted |
| Host safety | **GREEN — C: 27.7 GB free; SwapFree 1022 MB; preflight SAFE (1 corrupt-artifact warning) at 2026-11-04 05:49 UTC** |
| Next gate | Manual detector/atlas scoring (P0.3 + P0.6) → Phase 0 exit. Then Tranche A forward and Tranche B reverse only after new quota approval |

**No release: corrected baselines are undertrained; no model promotion.**
**Do not restart the local CPU run while swap free is below ~300MB.**

---

## 2. What is running / not running now (verified 2026-11-03 05:50 UTC)

### Running
- **No Kaggle training/eval, no local training, and no UAT server.** U-001
  completed and its filtered output was pulled; monitor PID `24414` exited. The
  patch-UAT server PID 1955 was stopped at 05:30 UTC after the quick session.
- **DeepSeek 2026-11-03:** quota is exhausted; the next work is the no-GPU Phase
  0 in `MODEL_IMPROVEMENT_WORKPLAN.md`, not a training launch.
- **Decision:** reject merged warm start. U-001 remains untested from scratch;
  do not launch another arm without a new explicit budget decision.
- **P0 patch landed (uncommitted):** backend fails closed on missing/SHA-mismatched
  weights, resolves both directions from `resources/models/manifest.json`,
  returns model ID/SHA headers, streams uploads with 64MB/16MP limits, and runs
  inference in one worker thread. `/translate/wsi` now returns 501 and the web
  UI no longer claims WSI. Ragged/small-image tiling and merge clipping fixed.
  HF epoch200 published 2026-10-28 (commit `30f820b5…`, SHA `849697d7…`), and
  package source 0.1.2 pins it. Remaining AR-03 gap: PyPI 0.1.2 republish.

### Stage 2.5 / 2.5b status
- **Stage 2.5 reverse:** COMPLETE (4/4 epochs). Output pulled to
  `/home/bikash/kaggle_out_stage25_reverse/`. Best == last (epoch 4); eval
  running.
- **Stage 2.5b forward:** launched 2026-10-24 03:10 UTC; expected ~10 h.
- **Code:** `validate()` now uses real skimage SSIM (fixes inverted best
  selection); eval skips a missing test split and dedupes best==last. Tests:
  **45 passed, 3 deselected**.
- **Datasets:** `bikasash/he-dapi-code-stage25` updated 03:05 UTC;
  `bikasash/he-dapi-he2dapi-legacy512-seed` created 03:07 UTC (ready).

### Completed — R-007 (invalid for selection)
- **Kaggle `bikasash/he-dapi-cyclegan-ch2-256-r-007` v1:** COMPLETE 12:13 UTC,
  exit 0, 10/10 epochs. Eval JSON has `val_FID`/`val_LPIPS` null because the
  kernel omitted `--metrics fid,lpips`; raw metrics are additionally invalid
  due the Tanh/[0,1] mismatch. See §0.5. Paired U-Net remains default.

### Completed — valid for DAPI
- **Kaggle `bikasash/he-dapi-paired-ch2-1024-both`:** COMPLETE 08:55 UTC,
  both directions exit 0, output pulled to `/home/bikash/kaggle_ch2_output`.
  See §0.2–0.3. This is the corrected ch2 baseline, not a release candidate.

### Completed — invalid for DAPI
- **Kaggle R-006:** `bikasash/he-dapi-cyclegan-hemit-dapi2he-256`
  - Status `COMPLETE` at 2026-10-22 18:55 UTC; 10 epochs, 929 steps/epoch,
    AMP, ~414s/epoch; exit 0.
  - Logs: `logs/kaggle_256_final.log`, `logs/kaggle_256_stdout.log`.
  - Output pulled: `cyclegan_G_last.pt` (45.5MB) and
    `eval_cyclegan.json` to `/tmp/k256_eval/`.
  - Training log verified H5-only: `HE: 0 files + H5 …`, `synthetic=False`,
    `device cuda`, `[AMP] mixed precision fp16`.
  - **Target is panCK (`ch0`), not DAPI.** Local 50-crop eval:
    FID 367.97, LPIPS 0.5948, PSNR 11.37, SSIM 0.2216, Pearson 0.1596.
    Do not use these as DAPI metrics. See [`CHANNEL_AUDIT.md`](CHANNEL_AUDIT.md).
  - Qualitative grid: `docs/qualitative_dapi2he/hemit_val_compare.png`
    (DAPI column is `ch0`/panCK; the CycleGAN output is generic nuclei).

### Cancelled
- **Kaggle (invalid):** `bikasash/he-dapi-cyclegan-hemit-dapi2he-1024`
  - Status `CANCEL_ACKNOWLEDGED` (confirmed 17:19 UTC). Earlier `RUNNING`
    readings were API lag; the user's UI check was correct.
  - Its metrics must not be used; see §4.

### Not running
- Local `train_unpaired` / `train_unpaired_safe.sh`: **none** (`pgrep` empty).
- Paired `train_paired`: **none** (long-finished; `logs/train_done.flag` present).
- Local auto-resume cron for unpaired: **removed** (only the original paired
  `boot_launch.sh` entries remain).
- Local unpaired checkpoint dir
  `resources/models/checkpoints/hemit_cyclegan_dapi2he_256/`: **empty**.
  The old `.../hemit_cyclegan_dapi2he_1024/cyclegan_G_last.pt` (Oct 22 14:52,
  30MB) is from an aborted run, has **no optimizer/D state**, and must **not**
  be resumed.

### Memory state at 10:44 UTC (after reboot)
```
Mem: 3807 total, 1557 used, 2250 available
Swap: 1024 total, 0 used, 1023 free
```
Swap recovered after the reboot and C: cleanup. There is still **no
passwordless sudo**; keep local 4-net training stopped and use Kaggle.

---

## 3. Crash history (what actually happened)

- Boot `-1` (journal boot ID `96a7469f…`) ran **14:38:37 → 15:10:18 UTC** and
  then WSL disappeared (host-side kill, no Linux OOM line in journal).
- `wiki/06-training/profile_unpaired.json` last entries:
  - `15:09:23` and `15:09:45` `cyclegan:start`
  - previous epochs ended with **`swap_free_mb: 0.0`**, RAM ~80–84%
- The crashing config (working tree at that time) was:
  - `batch_size: 2`, `grad_accum: 4`, `num_workers: 2`
  - `mixed_precision: true` (no-op on CPU)
  - 4 networks: 2× ResNet-9 generators + 2× PatchGAN discriminators
  - `he_root: data/raw/hemit` → **10,584 TIFFs**, including label/val/test
- Conclusion: batch 2 + two DataLoader worker copies + 4-net activations
  exceeded the 3.7GB WSL commit and the VM was killed by the host.
- The local run was restarted later with safe settings and reached step 50, but
  global swap hit **1023/1024MB**; it was stopped deliberately at 16:20 UTC to
  avoid a second crash.

---

## 4. Why the 14:25 Kaggle kernel is INVALID (evidence, not assumption)

The kernel itself ran, but the **code bundle it mounted is stale**.

- Code dataset: `bikasash/he-dapi-code-dapi-1024` (5,434,626 bytes,
  last updated `2026-10-22 14:23:48 UTC`).
- Local copy of the uploaded zip: `/home/bikash/kaggle_code/code_bundle.zip`
  (4.9MB, mtime `Oct 22 14:23`).
- Inside that zip:
  - `configs/cyclegan_hemit_dapi2he.yaml` uses
    `he_root: data/raw/hemit`,
    `dapi_root: data/processed/hemit_train_1024.h5`,
    `patch_size: 256`.
  - `data/examples/` **is included** in the zip (7 example PNGs).
  - `src/models/datasets.py` is the **pre-fix** version: it still has the
    `[None]*8` sentinel and the examples fallback before the H5 is resolved.
- Runtime consequence on Kaggle:
  - `data/raw/hemit` does not exist → `he_files` falls back to
    `data/examples/he_*.png` (2 images).
  - DAPI falls back to `data/examples/dapi_*.png` (3 images).
  - With the old 50/50 branch, **~50% of both domains come from those 2–3
    repeated example PNGs**, not HEMIT.
  - Reads are 1024px gzip chunks center-cropped to 256 → ~6s/step, ~15h run.
- **Decision:** cancel this session; do not report its metrics. It is a
  plumbing run at best and a contaminated comparison at worst.

---

## 5. Exact code/data changes made on 2026-10-22 (uncommitted)

Run `git status --short` to see them. Summary:

| File | Change | Why |
|---|---|---|
| `configs/cyclegan_hemit_dapi2he.yaml` | H5-only 256 paths, `he_root` = train/input, `batch_size: 1`, `grad_accum: 8`, `num_workers: 0`, `mixed_precision: false`, `grad_checkpoint: true`, checkpoint dir `..._256` | Prevent WSL OOM; keep effective batch 8; no label/val/test leakage |
| `src/models/datasets.py` | Explicit `he_h5`/`dapi_h5` is now authoritative: no root glob, no `data/examples` fallback, no synthetic sentinel | Stop 50% example-image sampling; make H5-only real |
| `src/models/train_unpaired.py` | ResBlock gradient checkpointing (`torch.utils.checkpoint`, `use_reentrant=False`); checkpoint hardlink (`checkpoint_last.pt` → latest epoch inode) | Cut activation RAM ~1GB and avoid a second 276MB write |
| `tests/test_datasets.py` | Added explicit-H5-authoritative regression test | Lock the fix |
| `scripts/train_unpaired_safe.sh` | New crash-safe local launcher: flock, cgroup `MemoryHigh=2200M/MemoryMax=2500M/SwapMax=128M`, auto-resume, fast-failure backoff | Never kill WSL again |
| `scripts/data/crop_hemit_h5.py` | New 1024→256 center-crop builder (LZF) | Fast 256 reads |
| `AGENTS.md` | Removed obsolete Kaggle **STAND DOWN**; documented `KAGGLE_API_TOKEN` usage | Reflect verified 2026-10-22 reality |
| `docs/LIVE_STATE.md` | This file | Crash-recovery source of truth |
| `scripts/status.sh` | One-shot status snapshot | Avoid assumptions |
| `scripts/kaggle/he-dapi-cyclegan-hemit-dapi2he-1024.*` | Pulled kernel + metadata, preserved for audit | Reproducibility |

Local artifacts:
- `data/processed/hemit_train_256.h5` — 596MB, 3,717 pairs (built 15:07 UTC)
- `data/processed/hemit_val_256.h5` — 104MB, 630 pairs (15:08 UTC)
- `data/processed/hemit_test_256.h5` — 148MB, 945 pairs (15:08 UTC)
- Labels (historical, **WRONG** — do not use): the 1024 H5 `dapi` is `ch0`,
  which the 2026-10-23 audit identifies as panCK. Correct mapping is
  `ch2=DAPI`, `ch0=panCK`, `ch1=CD3`. See `docs/CHANNEL_AUDIT.md`.

---

## 6. Exact commands

### Status
```bash
cd /home/bikash/he-dapi-translator
bash scripts/status.sh
```

### Kaggle status / logs / output
```bash
export KAGGLE_API_TOKEN="$(cat ~/.kaggle/api_token)"
.venv/bin/kaggle kernels status bikasash/he-dapi-cyclegan-hemit-dapi2he-1024
.venv/bin/kaggle kernels logs   bikasash/he-dapi-cyclegan-hemit-dapi2he-1024 | tail -100
.venv/bin/kaggle kernels output bikasash/he-dapi-cyclegan-hemit-dapi2he-1024 -p /tmp/k_hemit_out
```
Live logs are not available through the old API until the session exits; use the
Kaggle web page for live output.

### Cancel the invalid Kaggle session (manual, one click)
1. Open <https://www.kaggle.com/code/bikasash/he-dapi-cyclegan-hemit-dapi2he-1024>
2. Bottom-left **View Active Events** → three dots → **Stop Session**.
3. Confirm `kaggle kernels status …` no longer says `RUNNING`.

### Corrected GPU run (only after the invalid session is stopped)
**Staged and ready as of 2026-10-22 16:32 UTC:**

1. Code dataset **`bikasash/he-dapi-code-hemit-256`** (private, READY) contains
   `code_bundle.zip` (41.8KB, 22 files): fixed `src/models/datasets.py`, the
   T4 config `configs/cyclegan_hemit_dapi2he_kaggle.yaml`, and
   `scripts/data/crop_hemit_h5.py`. No `data/` and no `node_modules`.
2. New kernel script `scripts/kaggle/he-dapi-cyclegan-hemit-dapi2he-256.py`
   slices `hemit_{train,val}_1024.h5` from
   `bikasash/hemit-dapi-1024-ch0-macenko` to 256 LZF H5 **in-kernel** (no
   848MB upload), trains 10 epochs with batch 4 × accum 2 + AMP, then evals on
   `hemit_val_256.h5` (`--num 630`).
3. Staging folder `/tmp/kaggle_kernel_hemit256/` with
   `kernel-metadata.json` (id `bikasash/he-dapi-cyclegan-hemit-dapi2he-256`,
   T4, private).

**Push command (already executed 16:42 UTC; version 1 queued):**
```bash
export KAGGLE_API_TOKEN="$(cat ~/.kaggle/api_token)"
.venv/bin/kaggle kernels push -p /tmp/kaggle_kernel_hemit256
```
Expected runtime: ~10 min crop + ~40–60 min training + ~5 min eval.
Checkpoints/output: `/kaggle/working/checkpoints/hemit_cyclegan_dapi2he_256/`.

Suggested eval after training:
```bash
PYTHONPATH=. .venv/bin/python -m src.models.eval_offline \
  --checkpoint resources/models/checkpoints/hemit_cyclegan_dapi2he_256/cyclegan_G_last.pt \
  --direction dapi2he --h5 data/processed/hemit_val_256.h5 \
  --patch-size 256 --num 630 --label cyclegan-hemit-dapi2he-256 \
  --target 'H&E (HEMIT unpaired)' --out docs/metrics_dapi2he_cyclegan_hemit_256.json
```

### Local resume (only if Kaggle is dead AND swap free > 300MB)
```bash
cd /home/bikash/he-dapi-translator
free -m                      # check SwapFree
rm -f logs/unpaired_done.flag
MAX_STEPS=300 EPOCHS=10 setsid nohup bash scripts/train_unpaired_safe.sh \
  >> logs/train_unpaired.log 2>&1 < /dev/null &
```
The launcher fences the trainer in a 2.5GB cgroup. It does **not** fix global
swap pressure; do not start it on a box with full swap.

---

## 7. Known risks / unknowns (do not assume)

1. **Kaggle session is invalid** — see §4; cancel it.
2. **Kaggle live log** is not visible until exit; status `RUNNING` does not prove
   the config is correct (we proved it is wrong via the bundle zip).
3. **Swap is full** (1022/1024MB) with no passwordless sudo. Local training is
   unsafe until reboot or swap recovery.
4. **Working tree is uncommitted.** Do not run `git checkout --` on
   `configs/`, `src/models/datasets.py`, `src/models/train_unpaired.py`,
   `tests/test_datasets.py`.
5. **Kaggle token was echoed during auth debugging** on 2026-10-22. Rotate it in
   Kaggle account settings; keep the new value in `~/.kaggle/api_token` (600).
6. The local 256 H5 was built from the 1024 H5 with a center crop; it is not a
   native 256 acquisition. This matches the paired baseline crop policy.

---

## 8. Recovery checklist after a crash / reboot

1. `uptime` and `journalctl --list-boots | tail -3` → identify the dead boot.
2. `free -m` → if SwapFree < 300MB, do **not** start training.
3. `pgrep -af 'train_unpaired|train_paired'` → confirm what survived.
4. Read this file and `git status --short`.
5. Local unpaired checkpoints:
   `ls -lt resources/models/checkpoints/hemit_cyclegan_dapi2he_256/`.
6. Kaggle:
   `kaggle kernels status bikasash/he-dapi-cyclegan-hemit-dapi2he-256` and
   `...-1024` (expect `RUNNING`/`CANCEL_ACKNOWLEDGED` respectively).
7. If the Kaggle session finished, pull output and evaluate before launching
   anything new.
8. Update this file with the new state **before** the next launch.

---

## 9. Update log

- `2026-10-22 16:25 UTC` — Created. Recorded crash, invalid Kaggle run, local
  stop, exact changes, commands, and recovery steps.
- `2026-10-22 16:32 UTC` — Staged corrected run: code dataset
  `bikasash/he-dapi-code-hemit-256` READY; 256 kernel script/metadata staged in
  `/tmp/kaggle_kernel_hemit256/`; push blocked on stopping the invalid T4
  session.
- `2026-10-22 16:42 UTC` — Pushed corrected kernel version 1; status `QUEUED`
  behind the invalid 14:25 session. Git checkpoint `3a52ed8`.
- `2026-10-22 17:21 UTC` — Invalid 14:25 kernel confirmed `CANCEL_ACKNOWLEDGED`.
  v1/v2 of the corrected kernel exited in 6s because the wrapper lacked the
  `if __name__ == "__main__"` guard; added it, pushed v3, and confirmed
  `RUNNING` + GPU quota consumption. Added ADR-013.
- `2026-10-22 16:40 UTC` — Added `docs/PLAN.md` v2.0 (stages, gates, ADR log,
  run registry). Marked `WORKPLAN.md` v1.1 historical. Reconciled
  TRACKER/progress/README status. Invalid session still RUNNING; corrected run
  remains staged.
- `2026-10-23 09:52 UTC` — Crash forensics: WSL terminated 09:30:01 due to full
  Windows `C:` (256 MB free); `ext4.vhdx` 155.4 GiB could not grow. Loss audit:
  canonical ch2 checkpoints intact; one 0-byte `dapi_pretrain/checkpoint_epoch14.pt`.
  Added `scripts/crash_guard.sh` + cron heartbeat/boot reports and preflight
  fencing in `boot_launch.sh`, `keepalive_week.sh`, `train_unpaired_safe.sh`.
- `2026-10-23 09:59 UTC` — Evaluated corrected `dapi2he_ch2_1024` at 256 px/50
  val crops: FID 285.29, LPIPS 0.5129. This replaces the invalid ch0
  `342.98 / 0.5904` reference for R-007.
- `2026-10-23 10:00 UTC` — R-007 (`bikasash/he-dapi-cyclegan-ch2-256`, Stage
  2.3) staged at `/home/bikash/kaggle_stage/he-dapi-cyclegan-ch2-256`.
- `2026-10-23 10:37 UTC` — Host recovered: removed 53.1 GB of verified
  duplicates/archives/caches in WSL and 5.2 GB of Windows safe caches;
  `C:` free 0.25 → 12.07 GB, preflight `SAFE`. Checkpoints untouched.
- `2026-10-23 10:38 UTC` — Pushed R-007 v1 as
  `bikasash/he-dapi-cyclegan-ch2-256-r-007`; status `RUNNING`, quota 2.64 GPU-h.
  Monitor `logs/kaggle_r007_monitor.sh` polls every 2 min.
- `2026-10-23 12:13 UTC` — R-007 COMPLETE, exit 0; 10/10 epochs, 416–430 s/epoch.
  Eval JSON has no FID/LPIPS (kernel omitted `--metrics fid,lpips`), and raw
  metrics are invalid due Tanh/[0,1] mismatch. **INVALID for selection**; paired
  U-Net remains default. Filtered pull kept only 91 MB of artifacts.
- `2026-10-23 12:20 UTC` — Fixed `ResnetGenerator` to `Sigmoid` ([0,1] contract),
  added `--metrics fid,lpips` to the CycleGAN kernel, and fixed the backend
  reverse checkpoint (`dapi2he_ch2_1024/generator_last.pt`). Tests: 43 passed,
  3 deselected.
- `2026-10-23 12:41 UTC` — Preflight `SAFE` (C: 9.9 GB, SwapFree 894 MB); one
  warning remains for the known 0-byte
  `kaggle_ch2_output/checkpoints/dapi_pretrain/checkpoint_epoch14.pt` (optional
  epoch snapshot; no resume impact).
- `2026-10-23 12:45 UTC` — Stage 2.5 prepared: val-based best-checkpoint
  selection (`val_L1 + 0.25*(1-val_SSIM)` on 50 fixed 1024 crops), DISTS device
  fix, eval best/last with FID/LPIPS, and staged code/seed/kernel/eval dirs.
  No upload, no push, no GPU spent. Tests: **44 passed, 3 deselected**.
- `2026-10-23 12:54 UTC` — Preflight `SAFE` (C: 9.9 GB, SwapFree 895 MB) before
  the Stage 2.5 upload; known 0-byte optional epoch snapshot still warned.
- `2026-10-23 12:55 UTC` — Uploaded private datasets
  `bikasash/he-dapi-code-stage25` (code_bundle.zip) and
  `bikasash/he-dapi-dapi2he-ch2-1024-seed` (78.3 MB); both `ready`.
- `2026-10-23 12:56 UTC` — Pushed `bikasash/he-dapi-paired-stage25-reverse` v1;
  status `RUNNING`. Fixed the quality-stage resume path so a re-push continues
  from a quality `checkpoint_last.pt` instead of resetting to epoch 1.
- `2026-10-24 02:50 UTC` — Host reboot (new boot ID
  `b15d4b64…`); WSL was down since ~02:35, no crash report was generated.
  After boot: C: 14.0 GB free, SwapFree 1024 MB, no training process;
  preflight `SAFE`. No checkpoint loss.
- `2026-10-24 03:00 UTC` — Stage 2.5 reverse output pulled (518 MB) to
  `/home/bikash/kaggle_out_stage25_reverse/`. Confirmed best == last == epoch 4
  (G hash `a3afeab7…`); checkpoint_best SHA-256 `53c8d3e5…`, last `98b74b76…`.
- `2026-10-24 03:05 UTC` — Fixed `validate()` to use real skimage SSIM (the old
  `SSIMLoss` reported 1-SSIM and inverted best selection); eval now skips a
  missing test split and dedupes best==last. New regression test. Tests:
  **45 passed, 3 deselected**. Updated code dataset `he-dapi-code-stage25`
  (version 2026-10-24 03:05).
- `2026-10-24 03:07 UTC` — Created private dataset
  `bikasash/he-dapi-he2dapi-legacy512-seed` (78.3 MB, legacy epoch-200,
  SHA-256 `6789d7d2…4042aa`); `ready`.
- `2026-10-24 03:10 UTC` — Pushed `bikasash/he-dapi-paired-stage25b-forward`
  (20 epochs, lr 3e-5, no colour/grad, nuclei Dice, real-SSIM val selection)
  and `bikasash/he-dapi-paired-stage25-eval` (reverse val 630 + FID/LPIPS).
  Expected spend ≈10.5 GPU-h of the fresh weekly quota.
- `2026-10-24 03:21 UTC` — Staged the reverse control kernel
  `bikasash/he-dapi-paired-stage25b-reverse` at
  `/home/bikash/kaggle_stage/stage25b_reverse/`: 20 epochs, lr 3e-5, no
  colour/grad, nuclei Dice off, seeded from the corrected 1024 reverse
  baseline. New config `configs/hemit_dapi2he_1024_long.yaml`; code dataset
  updated with `DAPI_QUALITY_CONFIG` override (version 2026-10-24 03:21).
- `2026-10-24 03:52 UTC` — Stage 2.5 reverse local eval (n=50, 1024):
  **FID 284.27 / LPIPS 0.5221 / SSIM 0.5024 / PSNR 15.24 / L1 0.1520 /
  Pearson 0.6654** vs baseline **282.92 / 0.5317 / 0.4891 / 15.42 / 0.1505 /
  0.6644**. Mixed: LPIPS/SSIM improved, FID/L1/PSNR slightly worse; the
  colour/grad recipe is not a clear win and is not the bottleneck.
  JSON: `docs/metrics_stage25_reverse_best_val50_local_fid.json`.
  The Kaggle eval kernel hung ~55 min on the FID/LPIPS weight download and was
  cancelled; local eval used the cached weights instead.
- `2026-10-24 03:56 UTC` — Pushed Stage 2.5b reverse control
  `bikasash/he-dapi-paired-stage25b-reverse` v1 (RUNNING, ~10 h): 20 epochs,
  lr 3e-5, no colour/grad, nuclei Dice off, seeded from the corrected 1024
  reverse baseline. Config `configs/hemit_dapi2he_1024_long.yaml`; code dataset
  version 2026-10-24 03:22 adds `DAPI_QUALITY_CONFIG`. Monitor now watches both
  forward and reverse and pulls filtered best/last/generators/logs.
- `2026-10-24 08:05 UTC` — Live Kaggle snapshot (via
  `kaggle kernels logs -f <kernel>`, which works for running kernels):
  - forward: epoch **10/20** started; val best so far **epoch 1**
    (L1 0.0252 / SSIM 0.7656 / PSNR 28.68 / score 0.0838); later epochs
    oscillate (SSIM 0.736–0.758), train L1 still falling → mild overfit.
  - reverse: epoch **8/20** started; val best so far **epoch 4**
    (L1 0.1469 / SSIM 0.5136 / PSNR 15.71 / score 0.2685), already better
    than the 1024 reverse baseline (L1 0.1505 / SSIM 0.4891 / PSNR 15.42).
  - Both ~33–36 min/epoch; expected terminal ~14:00–16:00 UTC.
- `2026-10-24 13:12 UTC` — **Stage 2.5b forward COMPLETE** (20/20, exit 0).
  Best **epoch 17**: val L1 0.0237 / SSIM 0.7771 / PSNR 28.86 / Pearson
  0.5851 / Dice 0.2018 (score 0.0794). Local n=50 eval: **FID 169.53 /
  LPIPS 0.2706**. vs 1024 ch2 baseline (215.38 / 0.3899 / SSIM 0.7733 /
  Dice 0.0828) it improves every metric; vs legacy 512 (146.27 / 0.2468 /
  SSIM 0.7662 / Dice 0.1638) it wins SSIM/Pearson/Dice but loses
  FID/LPIPS/PSNR/L1. Caveat: legacy is 512, new is 1024. Output pulled to
  `/home/bikash/kaggle_out_stage25b_forward` (best SHA `3850b8ba…`).
  Preflight was briefly blocked at C: 8094 MB; removed 262 MB of >1-day
  Windows temp files, preflight SAFE, then pulled.
- `2026-10-24 14:48 UTC` — **Stage 2.5b reverse COMPLETE** (20/20, exit 0).
  Best **epoch 20** (final epoch): val L1 0.1447 / SSIM 0.5181 / PSNR 15.84
  (score 0.2651); epoch 19 had regressed to 0.2979. Output pulled to
  `/home/bikash/kaggle_out_stage25b_reverse` (best SHA `652438e1…`); FID/LPIPS
  eval running locally. Structural metrics already beat baseline
  (0.1505 / 0.4891 / 15.42) and Stage 2.5 (0.1520 / 0.5024 / 15.24).
- `2026-10-25 05:00 UTC` — Fair 1024 forward comparison: legacy 512
  checkpoint run at 1024 gives **FID 129.99 / LPIPS 0.2977 / PSNR 28.25 /
  SSIM 0.6562 / Pearson 0.5846 / L1 0.0289 / Dice 0.4315**; Stage 2.5b 1024
  is **169.53 / 0.2706 / 28.86 / 0.7771 / 0.5851 / 0.0237 / 0.2018**. Legacy
  wins FID and nuclei Dice; Stage 2.5b wins LPIPS/PSNR/SSIM/L1. **Legacy 512
  remains the forward default.** JSON:
  `docs/metrics_legacy512_at1024_val50_local.json`.

## Stage 2.5b reverse extension — launched 2026-10-26 04:10 UTC
- **Kernel:** `bikasash/he-dapi-paired-stage25b-reverse-ext` (private, GPU T4)
- **Purpose:** 10 more clean reverse epochs (21-30) from the epoch-20 best.
- **Seed dataset:** `bikasash/he-dapi-dapi2he-stage25b-best-seed`,
  `checkpoint_last.pt` SHA `652438e1906a61994c1af8db5e8f0932b91184f2722deacdf1c751fd360fd108`.
- **Config:** `configs/hemit_dapi2he_1024_long.yaml` (lr 3e-5, no colour/grad,
  nuclei Dice 0, val 50/epoch, batch 1 x grad_accum 8).
- **Command:** `kaggle kernels push -p /home/bikash/kaggle_stage/stage25b_reverse_ext`
- **Output:** `/kaggle/working/checkpoints/dapi2he_quality/`; local pull target
  `/home/bikash/kaggle_out_stage25b_reverse_ext`.
- **Monitor:** `logs/kaggle_stage25b_reverse_ext_monitor.sh` PID `46882`,
  log `logs/kaggle_stage25b_reverse_ext_monitor.log`.
- **Resume:** rerun the same kernel push (seed is fixed), or locally resume
  `checkpoint_best.pt` with `--epochs 30` using the runner args in
  `scripts/kaggle/train_dapi_1024.py`.

## Stage 2.5c forward soft-Dice probe — COMPLETE 2026-10-27 16:00 UTC
- **Kernel:** `bikasash/he-dapi-paired-stage25c-forward-dice` (private, T4,
  internet off); staged at `/home/bikash/kaggle_stage/stage25c_forward_dice/`.
- **Purpose:** resume the interrupted 2026-10-26 forward work. The old hard
  threshold made `NucleiDiceLoss` non-differentiable; use soft Dice (weight 10)
  for 4 epochs instead of spending quota on another L1/SSIM-only fine-tune.
- **Seed:** `bikasash/he-dapi-he2dapi-legacy512-seed`, legacy epoch 200 SHA-256
  `6789d7d2…4042aa` (1024 val-50 hard Dice 0.4315; Stage 2.5b dropped to 0.2018).
- **Data/code:** existing HEMIT train/val H5 dataset (loader reads DAPI
  `mihc[...,2]`) plus updated `bikasash/he-dapi-code-stage25` bundle.
  Config `configs/hemit_dapi_quality_1024_dice.yaml`, SHA-256
  `5edd8bb8823825be56ce8f655c1f3a1b94aee46b43d84e46fc26775cd486b2cf`;
  bundle `/home/bikash/kaggle_stage/stage25_code/code_bundle.zip`, SHA-256
  `53c273e544840ebbc1e8a49a3cbee79fc1ef08b15e38831715f71150d4c2dacd`.
- **Recipe:** 4 epochs, 1024px, batch 1 x grad-accum 8, lr 5e-5, fp32,
  GAN 1 / L1 50 / SSIM 10 / soft nuclei Dice 10 (threshold 0.1, temp 0.05),
  colour/grad/DISTS off, fixed 50-crop val every epoch. Expected ~2.3 h.
- **Validation:** 48 passed, 3 deselected. Eval keeps the historical
  hard-threshold Dice (`soft=False`) so metrics remain comparable.
- **Preflight:** SAFE 2026-10-27 13:39 UTC; C: 34.0 GB, SwapFree 1024 MB.
  Only the known optional zero-byte ch2 epoch-14 snapshot warns; no resume impact.
- **Launch:**
  ```bash
  KAGGLE_API_TOKEN="$(cat ~/.kaggle/api_token)" \
    .venv/bin/kaggle datasets version -p /home/bikash/kaggle_stage/stage25_code \
    -m "Stage 2.5c differentiable nuclei Dice probe"
  KAGGLE_API_TOKEN="$(cat ~/.kaggle/api_token)" \
    .venv/bin/kaggle kernels push -p /home/bikash/kaggle_stage/stage25c_forward_dice
  ```
- **Outputs:** `/kaggle/working/checkpoints/dapi_quality/`; local filtered pull
  `/home/bikash/kaggle_out_stage25c_forward_dice/` (all 4 epoch checkpoints plus
  best/last/generators/logs). Monitor script
  `logs/kaggle_stage25c_forward_dice_monitor.sh`; log
  `logs/kaggle_stage25c_forward_dice_monitor.log`; monitor PID `9831`.
- **Launch result:** code dataset uploaded and kernel v1 pushed 13:44 UTC;
  status `RUNNING` at 13:45 UTC. Live log confirms the Stage 2.5c config,
  `he2dapi`, legacy seed reset to epoch 0, 4 total epochs, and 50-crop val.
  Live training log: use `kaggle kernels logs -f` with the standard filtered
  epoch/val/error command; final log target `logs/kaggle_stage25c_final.log`.
- **Stop/rules:** stop on OOM, CUDA failure, no epoch progress, or quota stop;
  per-epoch checkpoints preserve partial work. Resume by attaching the quality
  output checkpoint as an input dataset and re-pushing with 4 total epochs.
- **Gate:** revised by the architecture review: compare every epoch with legacy
  at 1024; hard Dice should recover to at least 0.4315 with pre-registered
  non-inferiority, not merely exceed 0.2018. No promotion from this probe.
- **Completion:** Kaggle COMPLETE at 16:00:58 UTC; monitor PID 9831 exited after
  a preflight-safe filtered pull. All four epoch checkpoints and best/last are in
  `/home/bikash/kaggle_out_stage25c_forward_dice/checkpoints/dapi_quality/`.
  Composite-best is epoch 2 (training val L1 0.0261, SSIM 0.7517, PSNR 28.66,
  score 0.0882); epochs 3–4 did not improve the composite.
- **Offline evaluation:** COMPLETE for all four epochs (val-50 hard Dice, L1,
  SSIM, PSNR, Pearson; log `logs/stage25c_eval_all.log`). Dice by epoch:
  **0.4242 / 0.3724 / 0.3978 / 0.4133**. Epoch 1 is biological-best but remains
  below legacy 0.4315; composite-best epoch 2 misses the biological goal. See
  `docs/RESULTS.md` and `docs/metrics_stage25c_epoch{1,2,3,4}_val50.json`.
  **Decision: no extension, no FID/LPIPS spend, legacy remains default.**
  U-001 was subsequently run as a warm-start screen and rejected (see current
  run section above); no further GPU run is active.
- **Checkpoint SHA-256:** epoch1 `a7da1f58…2a65`, epoch2 `3efa1c83…92e5ca`,
  epoch3 `9dcf0d7c…b52e`, epoch4 `e2bc1208…9b74`, best `ad8a7bb7…9f56b`,
  last `d77289e9…3ff51`.
- **Post-run architecture review:** `docs/ARCHITECTURE_REVIEW.md` and
  `docs/MODEL_RESEARCH.md`. Before any further paired GPU training, fix the
  discriminator-gradient contamination and accumulation-tail correctness
  (AR-01 fixed and tested). U-001 was launched as a merged warm-start screen,
  failed, and is closed; separate models remain the default.
- `2026-11-03 05:10 UTC` — Built the production frontend and launched the
  representative patch UAT UI/API on port 8000 (PID 1955, log
  `logs/m2_patch_uat.log`). Health, model SHA, `/models`, and UI returned 200.
  No training or test945 access.
- `2026-11-03 05:30 UTC` — User completed the quick UAT and PID 1955 was stopped.
  User feedback: DAPI→H&E promising but improvable; H&E→DAPI needs substantially
  more work. Inputs were external/schematic OOD, not HEMIT; outputs are
  `data/test/synthetic_{he2dapi,dapi2he}.png`.
- `2026-11-03 05:52 UTC` — **DeepSeek** added the post-UAT model deep-research
  plan `docs/MODEL_IMPROVEMENT_WORKPLAN.md` and synchronized PLAN/TRACKER/
  progress/RESULTS/MODEL_RESEARCH. Reason: the forward bottleneck is nucleus
  instance fidelity, and the audit found no-GPU correctness gaps (OOD UAT
  inputs, missing true-SSIM backend, missing LR scheduler, RGB-DAPI luma,
  object-insensitive selection) that must be closed before a paid experiment.
  No training was launched; quota is exhausted.
- `2026-11-03 06:08 UTC` — **DeepSeek** completed Phase 0 P0.2/no-GPU. Fixed RGB
  DAPI preprocessing to use the blue channel instead of Rec.601 luma and kept
  grayscale parity; added a separate 0.5–99.5 percentile DAPI preview in the UI
  while preserving raw download. Corrected the manifest's stale reverse “luma”
  preprocessing string to `mihc[...,2]`. Same-patch val artifact: raw mean
  6.17/255, p99 26, max 43, window levels 1–29, proving dark≠empty. Tests: 78
  passed, 1 skipped, 4 deselected; real-artifact slow test passed; frontend
  production build passed. No training, Kaggle, test945, or model promotion.
- `2026-11-04 05:44 UTC` — **DeepSeek** reframed the workplan around the actual
  bidirectional USP: one validated H&E↔DAPI workflow, two direction-specific
  generators, independent gates. Reverse moved to Phase 2 ahead of forward
  coverage; a matched shared-architecture test is deferred until both directions
  pass. Added reverse metrics/hallucination gates and a bidirectional release
  gate. Current stage remains Phase 0, P0.2 complete; P0.3 is next. No training
  launched.
- `2026-11-04 06:15 UTC` — **DeepSeek** implemented P0.3 without touching the
  serving venv. Created isolated `~/.venvs/he-dapi-eval` (Python 3.11) pinned by
  `requirements-eval.txt` (`stardist 0.9.2`, `csbdeep 0.8.2`,
  `tensorflow-cpu 2.18.1`, `torch 2.15.0+cpu`). `eval_nuclear.py` now supports
  StarDist DAPI/H&E, split/merge, centroid error/shift, 10 px location F1,
  blank/registration flags, reverse location/saturation/hallucination metrics,
  and source-stratified sampling. Source-stratified val63 (every 10th patch, all
  10 sources): forward IoU F1 0.0728 (CI 0.0573–0.0893), location F1 0.2418,
  count error 26.2%, split/merge 6.1%/9.3%; reverse location F1 0.4815
  (0.4256–0.5355), precision 0.9618, recall 0.3294, median centroid distance
  1.64 px, blank inputs 7/7 passed. Generated
  `docs/review_p0_3_detectors/contact_sheet.png`; manual detector scoring is
  pending because the StarDist H&E model visibly misses nuclei. No training,
  Kaggle, test945, or promotion. Preflight SAFE at 05:49 UTC (C: 27.7 GB free,
  SwapFree 1022 MB); one known corrupt `kaggle_ch2_output` checkpoint warning.
- `2026-11-04 07:10 UTC` — **DeepSeek** completed P0.4 for `train_paired.py`.
  Replaced the missing-kornia L1/cosine SSIM proxy with a local Gaussian-window
  differentiable SSIM that matches skimage in tests and fails closed. Added
  per-epoch `linear_decay`/cosine/constant LR resolution, seeded training,
  config/data/code provenance in checkpoints, `val_history.jsonl`, and
  `selection_shortlist.json` with status `PIXEL_SHORTLIST_NOT_FINAL` (top-k
  pixel shortlist still requires P0.3 object re-rank). 20-step CPU smoke at
  256 px/ngf16/seed7 exited 0; LR decayed 1e-4→0; shortlist had 2 candidates.
  Fast suite 87 passed, 1 skipped, 4 deselected. `--max-steps` no longer writes
  `logs/train_done.flag`. No training/Kaggle/test945/promotion.
- `2026-11-04 13:55 UTC` — **DeepSeek** launched P0.5 candidate re-rank in the
  background, **no training/GPU/test945**. PID `43353`, script
  `/tmp/p0_5_candidates.sh`, runner log `logs/p0_5/runner.log`, status
  `docs/p0_5/status.txt`, per-candidate logs `logs/p0_5/*.log`. All candidates
  use the common val63 protocol at native 1024 (`sample_stride 10`), StarDist
  `2D_versatile_fluo` for forward, StarDist `2D_versatile_he` for reverse,
  bootstrap 2000. Candidate list: forward legacy epoch169/200 (epoch200 complete),
  Stage2.5b best, Stage2.5c epochs 1–4; reverse Stage2.5b epoch20, Stage2.5
  baseline, and corrected ch2-1024. `--allow-unmanifested` records
  `UNMANIFESTED_OR_MISMATCH` rather than failing closed. Preflight SAFE; C:
  23.6 GB free, SwapFree 442 MB, MemAvailable 2273 MB. The 512 protocol is not
  used for candidate comparison because dim 1024-trained outputs triggered a
  StarDist Clipper abort; the P0.3 512 numbers remain the separate baseline.
  Resume/monitor: `bash /tmp/p0_5_candidates.sh` is idempotent (skips completed
  JSONs); inspect `docs/p0_5/status.txt`.
- `2026-11-04 15:29 UTC` — **P0.5 COMPLETE**; runner exited 0. No candidate beats
  the defaults. Forward val63/1024: legacy e200 `0.1328` micro-F1, `0.2710`
  location F1, `0.268` count error, `0.787` density r; e169 `0.1348/0.2767/0.428/
  0.655`; Stage2.5c e3 best location `0.3147` but IoU `0.1153`, count error
  `0.511`; Stage2.5b `0.1018/0.2368/0.380/0.608`. **Keep legacy e200 forward.**
  Reverse: Stage2.5b e20 location F1 `0.5196`, precision `0.9920`, recall
  `0.3584`, median shift `1.50 px`, GT-H&E F1 `0.5716`, counterfactual `7/7`;
  Stage2.5 baseline `0.2961` and ch2 `0.2692`. **Keep Stage2.5b e20 reverse.**
  Artifacts `docs/p0_5/`; 10/10 candidate JSONs.
- `2026-11-04 15:35 UTC` — **P0.6 COMPLETE** for in-domain val63. Script
  `scripts/analyze_p0_6.py`; outputs `docs/p0_6/` (failure maps, atlases,
  8 case PNGs). Forward: 0 dark/blank, 0 registration, 0 merge flags at 0.15,
  1 possible background-invention; low density/H&E intensity drive count error
  (`0.511`/`0.530`). Reverse: 0 displacement >5 px, 0 saturation >=1%, 0 blank,
  0 GT-H&E-invention flag; high density and low H&E intensity are worst
  (location F1 `0.443`/`0.435`). OOD is not scored (only non-HEMIT quick UAT
  exists) and remains a documented gap. Manual adjudication of the atlases is
  still required. Fast suite 87 passed, 1 skipped, 4 deselected. No
  training/GPU/test945/promotion.
- `2026-11-04 15:40 UTC` — Added the Phase 0 human-gate packets:
  `docs/review_p0_3_detectors/scoring_sheet.csv` (48 panel rows) and
  `docs/p0_6/manual_review_sheet.csv` (8 worst-case rows), with short READMEs.
  These are scoring templates only; no scores have been entered. Phase 0 exit
  remains blocked on human adjudication and the OOD decision.
- `2026-11-04 16:15 UTC` — **Operational note:** `logs/train_done.flag` is a
  live cron guard, not scratch state. Deleting it makes `logs/boot_launch.sh`
  relaunch `train_paired` on the next 5-minute tick. At 07:10 and 16:15 this
  caused a no-op resume from epoch200 (`start_epoch=200`, `epochs=200`, zero
  epochs); it re-saved `generator_last.pt` with the **same** manifest SHA
  `849697d7…` and recreated the flag. No weights changed, no GPU. Leave the flag
  in place while the run is finished; its content is authoritative.
- `2026-11-09 07:00 UTC` — **P0.1 in-domain HEMIT UAT COMPLETE (no GPU).**
  Ran the two manifest checkpoints on the in-domain examples with file/model
  SHA verification and recorded preprocessing:
  `data/examples/hemit_he_example.png` → `data/test/p0_1_hemit_he2dapi.png`
  (forward, model SHA `849697d7…`, output mean 10.87/p99 28, expected raw-DAPI
  darkness); `data/examples/hemit_dapi_ch2_example.png` →
  `data/test/p0_1_hemit_dapi2he.png` (reverse, model SHA `8d275c83…`, output
  mean 148.6/p99 242). Record: `docs/p0_1_in_domain_uat.json`. This completes
  the missing in-domain half of P0.1; it is research UAT, not test945/clinical.
- `2026-11-09 07:02 UTC` — **Evaluator-trust check COMPLETE (no GPU).** On real
  DAPI val63 (stride 10, `hemit_val_512.h5`) the classical Otsu/watershed proxy
  and StarDist `2D_versatile_fluo` agree: mean counts 199.7 vs 200.2, count
  Pearson **0.940**, mean 10 px location F1 **0.733** (precision 0.769 /
  recall 0.717), median abs count diff 23. Interpretation: detector disagreement
  alone cannot explain the forward object F1 ≈ 0.13, so the forward failure is
  genuinely model mislocalization/shape, not only an evaluator ceiling.
  Record: `docs/p0_3_detector_agreement_val63.json`. This is automated support
  for the human scoring sheet, not a replacement for pathologist sign-off.
- `2026-11-09 07:05 UTC` — **Provenance check:** `checkpoint_epoch200.pt`
  (file SHA `6789d7d2…`) and `generator_last.pt` (manifest SHA `849697d7…`)
  have **identical G tensors** (46/46 equal); the SHA difference is only the
  serialized container/optimizer. P0.5's `UNMANIFESTED_OR_MISMATCH` for legacy
  e200 is therefore a file-identity annotation gap, not a different model.

## 2026-11-13 — data generalization audit + F1 schedule prep

- **maxpmx audit (no GPU, no test945).** `maxpmx/dataset_dapi-he` is a second
  paired H&E–DAPI cohort: 4,192 pairs, 512 px, Apache-2.0. Local processing:
  `data/processed/maxpmx_{train,val,test,512}.h5` (3,353/419/420 random split).
  Prefix audit: 2,478 first-token groups, but 2,470 are singletons; only 8
  slides contribute multiple patches (1830=583, 1996=275, 382=234, 191=161,
  380=156, 1329=143, 1443=134, 183=36). The packed split is therefore not
  source-disjoint for those 8 slides. Visual spot checks show aligned fields
  and some discordant/low-quality pairs. Do not train on the full cohort
  without a grouped split + registration/quality filter.
- **maxpmx zero-shot OOD screen.** Legacy forward e200 on 419 maxpmx val
  patches (512, Otsu proxy): micro F1 **0.0478**, location F1 **0.1925**,
  count error **2.378**, split 0.0134 / merge 0.0258, mean pred p99 **16.7**,
  blank 0. HEMIT reference: 0.1328 / 0.2710 / 0.268 / 0.0737 / 0.0759 / 40.8.
  Predictions are dark and object overlap collapses. Artifact
  `docs/maxpmx/legacy_forward_val_otsu.json`; audit `docs/MAXPMX_AUDIT.md`.
  This is an OOD signal, not proof maxpmx is unusable.
- **Other local sources.** `codex_512.h5` is tiny (35 pairs); MHIST (3,152) is
  H&E-only; BCI is H&E/IHC (not DAPI); AutoFluor is H&E/multi-channel examples;
  MoNuSeg is DAPI-only. None is a large clean paired H&E–DAPI training cohort.
  Use them for detector/encoder robustness, not the DAPI target.
- **F1 schedule-length experiment (superseded snapshot).**
  `configs/hemit_dapi_f1_schedule16_512.yaml` is the A3 prior10+instance5
  recipe with **16 epochs and cosine decay 2e-5→0** (only schedule changed).
  Runner `scripts/kaggle/train_f1_schedule16_512.py`; kernel metadata
  `scripts/kaggle/he-dapi-f1-schedule16-512.metadata.json`; contract
  `docs/F1_SCHEDULE_LAUNCH.md`; code bundle staged at
  `/home/bikash/kaggle_stage/f1/code/code_bundle.zip` (97 KB, 42 entries).
  Kaggle code dataset `bikasash/he-dapi-code-f1` uploaded and **ready** at
  ~06:52 UTC. At 07:02 UTC preflight passed and the kernel was launched; see
  the final result at 10:10 UTC: **DO_NOT_PROMOTE** (best e12). Output
  `/home/bikash/kaggle_out_f1/checkpoints/he2dapi_f1_schedule16_512`; eval
  `scripts/eval_f1_schedule16.sh`; monitor `scripts/watch_kaggle_f1.sh`.
  No test945.
- **Host safety blocker.** `bash scripts/crash_guard.sh --preflight` at
  06:17 UTC: `SwapFree 159 MB < 300 MB`, result **BLOCKED** (C: 17.2 GB free,
  MemAvailable 2.1 GB; known zero-byte ch2 warning). Per AGENTS, do not push
  the kernel or pull outputs until this passes. `sudo swapoff -a && sudo
  swapon -a` requires interactive sudo here; a host reboot also clears it.
- **Why 4 epochs before.** 4 was a pre-registered screening budget (≈1 T4h per
  A3 pair), not a claim that the model converged. A3's best arm peaked at e1
  and degraded under constant LR, so F1 now tests schedule length/LR decay
  before any new architecture or data mix.

## 2026-11-13 07:02 UTC — F1 LAUNCHED

- **Preflight:** SAFE at 07:02:20 UTC (C: 21.8 GB, SwapFree **1024 MB**,
  MemAvailable 1353 MB; known zero-byte ch2 warning only).
- **Code dataset:** `bikasash/he-dapi-code-f1` versioned (95 KB bundle); status
  ready.
- **Kernel:** `bikasash/he-dapi-f1-schedule16-512` **v1 pushed 07:02 UTC**;
  status `RUNNING`. URL:
  <https://www.kaggle.com/code/bikasash/he-dapi-f1-schedule16-512>.
- **Contract:** `docs/F1_SCHEDULE_LAUNCH.md`; T4, internet off, private.
- **Config/recipe:** `configs/hemit_dapi_f1_schedule16_512.yaml`; A3
  prior10+instance5, 16 epochs, cosine 2e-5→0, 512 px, batch1 × grad-accum8,
  seed legacy e200. Only the schedule changed from A3.
- **Output:** `/kaggle/working/checkpoints/he2dapi_f1_schedule16_512`;
  expected pull `/home/bikash/kaggle_out_f1/checkpoints/`.
- **Monitor:** PID `60220`, `scripts/watch_kaggle_f1.sh`, log
  `logs/kaggle_f1_monitor.log`, 180 s poll.
- **Resume:** rerun the same kernel with `F1_EPOCHS=16`; output persists only if
  the Kaggle output is re-attached.
- **Gate:** val63/1024 StarDist, micro F1 ≥0.166 with CI excluding no gain,
  count ≤0.30, density ≥0.90, split/merge not worse than legacy, mean p99 ≤80,
  no blank regression. Any miss = DO_NOT_PROMOTE. No test945.
- **Stop:** 16 epochs (~2 T4h, cap 3h); stop on OOM/NaN or flat object progress
  by e8. Do not extend without a new contract.

### 2026-11-13 07:21 UTC — F1 progress verified

- Kernel active; `kaggle kernels logs` without `-f` is blank for this session, but
  `kaggle kernels logs -f` streams correctly. Monitor restarted with PID **61189**
  (previous 60220 retired) and final log fetch now uses `-f`. At 07:41 UTC the
  monitor was replaced by PID **61688**, which also runs preflight before an
  automatic output pull on `COMPLETE`.
- **Epoch 1/16** complete: VAL L1 0.0273, SSIM 0.7298, PSNR 29.00, proxy score
  0.0948 (50 fixed crops). Checkpoint `checkpoint_epoch1.pt`,
  `checkpoint_best.pt`, `generator_best.pt` written.
- Train monitor at step ~2020: RAM ~2.8/32 GB, no OOM; effective batch 8.
- Epoch-1 proxy is **not** the object gate; StarDist val63 follows completion.

### 2026-11-13 07:31 UTC — F1 epochs 2–3

- Epoch 2: VAL L1 0.0259, SSIM 0.7433, PSNR 29.23, proxy **0.0901**.
- Epoch 3: VAL L1 0.0278, SSIM 0.7173, PSNR 28.88, proxy **0.0985**;
  `checkpoint_best.pt` advanced.
- Pace ~8 min/epoch; projected finish ~09:00–09:20 UTC. No OOM/NaN. Proxy is
  fixed-crop image loss only, not the object gate.

### 2026-11-13 08:01 UTC — F1 epochs 4–7

- Epoch 4: L1 0.0261, SSIM 0.7466, proxy 0.0894.
- Epoch 5: L1 0.0264, SSIM **0.7701**, proxy **0.0839** (new best).
- Epoch 6: L1 0.0267, SSIM 0.7474, proxy 0.0898.
- Epoch 7: L1 0.0295, SSIM 0.7060, proxy 0.1030; temporary proxy
  regression as cosine LR is still high. No OOM/NaN.
- Pace ~7 min/epoch after e4; projected finish ~09:05 UTC. Object gate still
  pending; do not interpret proxy as promotion evidence.

### 2026-11-13 08:29 UTC — F1 epochs 8–11

- e8: L1 0.0278, SSIM 0.7322, proxy 0.0948.
- e9: L1 0.0278, SSIM 0.7488, proxy 0.0906.
- e10: L1 0.0272, SSIM 0.7507, proxy 0.0896.
- e11: L1 0.0265, SSIM 0.7649, proxy 0.0852; best remains e5 0.0839.
- Still RUNNING, no OOM/NaN. Projected completion ~09:00 UTC. Object gate
  pending; image proxy is not promotion evidence.

### 2026-11-13 09:22 UTC — F1 training complete; e1 object eval

- Kernel `COMPLETE`; monitor preflight SAFE and pulled 18 files to
  `/home/bikash/kaggle_out_f1/checkpoints/he2dapi_f1_schedule16_512/`
  (epoch1–16, best/last, generator best/last; ~1.3 GB).
- Final proxy: e13 .0953, e14 .0897, e15 .0978, e16 .0923; **best proxy e5
  .0839**. Proxy never beat e5 after e5.
- **e1 val63/1024 object:** micro F1 **0.1400**, location F1 **0.2999**,
  count err **0.430** (fail ≤0.30), density r **0.744** (fail ≥0.90),
  split 0.0938, merge 0.0730, mean p99 39.6, blank 0.
  Bootstrap F1 0.1289 [0.0812, 0.1860]. Essentially A3 e1 (0.1396), as
  expected: epoch-1 LR is nearly unchanged.
- `gate_status=PROXY_ONLY_NOT_ACCEPTED_AS_AR-09`; this epoch is not a promote.
- Eval running PID 63483 for e1/e2/e4/e8/e12/e16, log
  `logs/f1_schedule16_eval.log`.

### 2026-11-13 10:10 UTC — F1 RESULT: DO_NOT_PROMOTE

- All six pre-registered checkpoints evaluated on val63/1024 StarDist.
- Micro F1 by epoch: e1 0.1400, e2 0.1269, e4 0.1319, e8 0.1371,
  **e12 0.1550**, e16 0.1496. Best = **e12** (+16.7% over legacy 0.1328).
- e12: loc F1 0.312, count err **0.271 (PASS ≤0.30)**, density r
  **0.872 (FAIL ≥0.90)**, split **0.097 (worse than 0.074)**, merge
  **0.092 (worse than 0.076)**, p99 39.3 (PASS), blank 0.
- Bootstrap F1 0.1446 [0.0945, 0.2038], overlapping legacy
  [0.0744, 0.1764].
- Decision: **DO_NOT_PROMOTE**. Schedule length was a real lever
  (4-epoch screen was under-trained for strict F1), but it does not meet the
  gate and shifts errors toward splits/merges; e16 regressed.
- Artifacts: `docs/f1_schedule16/results.json` + six epoch JSON/JSONL files;
  checkpoints `/home/bikash/kaggle_out_f1/checkpoints/he2dapi_f1_schedule16_512/`.
- Next hypothesis must target object separation/merge control, not simply more
  epochs. maxpmx remains OOD-only.

### 2026-11-13 10:11 UTC — maxpmx OOD check (F1 e12)

- Same 419 maxpmx val patches, Otsu proxy; result
  `docs/maxpmx/f1_e12_forward_val_otsu.json`.
- Micro F1 **0.0256** (legacy 0.0478), loc F1 0.2004 (0.1925), count error
  **0.989** (2.378), split/merge 0.0087/0.0220, p99 19.3, blank 0.
- Predicted mean count **113.8** vs GT 201.6 (legacy 152.2). The HEMIT-tuned
  checkpoint does **not** generalize better; strict F1 and count both fall.
- Interpretation: HEMIT-specific overfitting. maxpmx remains OOD-only; no
  promotion or training use.
