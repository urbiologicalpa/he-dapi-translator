# Operations runbook

Read this before any launch. The ledger is authoritative for task order; this
file is the command sequence. Never skip a human gate because a command works.

## 1. Invariants

- Run `bash scripts/crash_guard.sh --preflight` before any training launch or
  Kaggle output pull. Exit 2 = stop.
- No `--approve` on the `production` environment. Do not approve `cd-production`.
- No Kaggle push/pull and no GPU without explicit approval (H3 for M1).
- `test945` stays sealed (H4). Do not evaluate on it.
- No commit/push without H6.
- One paid run at a time. Stage cap 9 T4h; report at 7.2 h.
- Do not disturb a running `train_paired` job.
- Result JSONs are immutable. Add a new dated file; never overwrite.

## 2. Standup

```bash
python3 scripts/program/pm.py validate
python3 scripts/program/pm.py next
python3 scripts/program/pm.py board
python3 scripts/program/pm.py budget
bash scripts/crash_guard.sh --report   # after a reboot/crash
```

Read `docs/LIVE_STATE.md`, `docs/program/TASKS.json`, and the newest sprint log.
Do not re-derive state from training logs.

## 3. M0 control matrix (COMPLETE — do not rerun casually)

Artifacts: `docs/research/CONTROL_MATRIX.md`,
`docs/research/control_matrix/*.json`, `SUMMARY.txt`.

To reproduce on CPU:

```bash
PYTHON=$HOME/.venvs/he-dapi-eval/bin/python bash scripts/eval_control_matrix.sh
```

Gate v2 is pre-registered (SHA `15497d67…`). Do not change it after seeing M0
or M1 results. A change requires a new pre-registration and a stated reason.

## 4. Registered H&E-nuclei prior build (CPU, resumable)

Build val first (630 rows), then train (3591 rows):

```bash
bash scripts/crash_guard.sh --preflight
setsid nohup env \
  PYTHON=$HOME/.venvs/he-dapi-eval/bin/python \
  TF_NUM_INTRAOP_THREADS=2 TF_NUM_INTEROP_THREADS=1 OMP_NUM_THREADS=2 \
  WITH_VAL=1 bash scripts/data/build_registered_he_prior.sh \
  > logs/registered_he_prior/runner.log 2>&1 < /dev/null &
echo $! > logs/registered_he_prior/runner.pid
```

Monitor:

```bash
grep -E '^\[BUILD|^\[MASKS\]|^\[VERIFY|Error|Traceback' logs/registered_he_prior/runner.log | tail -5
ps -p "$(cat logs/registered_he_prior/runner.pid)" -o pid,etime,rss,%cpu,cmd
free -m | head -2
```

Resume after interruption: rerun the same command. The wrapper reads
`<out>.progress` and starts at `last+1`; completed outputs are skipped.

Verify:

```bash
$HOME/.venvs/he-dapi-eval/bin/python -m scripts.data.make_he_nuclei_masks \
  --src data/processed/hemit_val_registered_512.h5 \
  --out data/processed/hemit_val_registered_he_nuclei_512.h5 \
  --expected-rows 630 --verify-only
$HOME/.venvs/he-dapi-eval/bin/python -m scripts.data.make_he_nuclei_masks \
  --src data/processed/hemit_train_registered_512.h5 \
  --out data/processed/hemit_train_registered_he_nuclei_512.h5 \
  --expected-rows 3591 --verify-only
```

Stop if RSS approaches ~1.5 GB, swap is exhausted, preflight fails, or a row
count mismatches. Never use the old 3717-row unregistered prior.

## 5. M1 preparation (no launch)

1. Priors verified: val 630 + train 3591, manifests present.
2. Run `pytest -q` and confirm the 131-test baseline still passes.
3. Build the code bundle for `bikasash/he-dapi-code-softprior`; record its
   SHA-256 in `docs/SP1_LAUNCH.md` and the ledger evidence.
4. Confirm the registered H5 datasets (train/val + priors) row counts and
   SHA-256s. Do not mix in unregistered data.
5. Update `docs/SP1_LAUNCH.md` with the exact image, config hash, dataset
   versions, and stop rules.
6. Stop and request **H3** before any `kaggle datasets create/version` or
   `kaggle kernels push`.

## 6. M1 launch (only after H3)

```bash
bash scripts/crash_guard.sh --preflight
python3 scripts/program/pm.py budget
KAGGLE_API_TOKEN="$(cat ~/.kaggle/api_token)" kaggle kernels push -p <kernel-dir>
KAGGLE_API_TOKEN="$(cat ~/.kaggle/api_token)" kaggle kernels status bikasash/<kernel>
```

Monitor filtered (never dump full logs):

```bash
KAGGLE_API_TOKEN="$(cat ~/.kaggle/api_token)" kaggle kernels logs -f bikasash/<kernel> \
  | grep -E '\[Epoch|\[VAL\]|\[BEST\]|\[DONE\]|Error' | tail -20
```

Pull output only after completion and after a second preflight; record actual
T4h in `docs/program/KAGGLE_BUDGET.md` and the ledger.

## 7. Gate evaluation

Evaluate on registered val1024 with StarDist, grouped bootstrap, against gate
v2. Report:

- micro F1 and grouped CI;
- location F1, count error, density r, split, merge, p99, blank;
- pass/fail per item against the frozen thresholds;
- `DO_NOT_PROMOTE` unless every item passes.

No promotion, no public claim, no test945.

## 8. Legacy cron warning

`logs/boot_launch.sh` is inert because `logs/train_done.flag` exists. Do not
delete the flag or edit the crontab while the prior build or M1 is running.

## 9. Crash or reboot

```bash
bash scripts/crash_guard.sh --report
ls -t logs/crash_reports/ | head -1
pgrep -af 'train_paired|make_he_nuclei'
tail -5 logs/registered_he_prior/runner.log
```

If the prior build died, resume with the same command. If a checkpoint is
zero-byte or truncated, quarantine it and do not resume from it.
