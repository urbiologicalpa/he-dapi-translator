# HOST_GATE — Sprint 02 diagnostics (S3-009)

- Role: host-safety-qa; persisted by program-manager
- Generated: 2026-11-28 UTC
- Host: WSL2, 3807 MB RAM, 1024 MB swap, C: 476 GB
- Scope: 0 GPU, read-only host gate; no training, Kaggle pull, or host mutation

## Verdict

**BLOCKED** for training launch and Kaggle output pull.
CPU-only diagnostics are conditionally allowed at **<=768 MB RSS** (hard stop
1.0 GB) while `MemAvailable >=800 MB`. **S3-022 is NO-GO**: host gate, S3-021,
and H8 are all open.

The S3-009 ledger gate requires preflight SAFE, so S3-009 cannot be marked done
until swap remediation is approved and preflight passes.

## 1. Preflight

Command:

```bash
bash scripts/crash_guard.sh --preflight
```

Result at 2026-11-28T12:14:55Z (reproducing the 12:13Z reading):

```text
OK    C: free (real cap) 19400MB >= 8192MB
OK    WSL root (virtual) 848780MB >= 4096MB
FAIL  SwapFree           217MB < 300MB
OK    MemAvailable       1353MB >= 800MB
OK    /tmp free          1146MB
INFO  ext4.vhdx          155GB (C: free is the real ceiling)
WARN  checkpoint audit   corrupt/truncated artifacts exist
      /home/bikash/kaggle_ch2_output/checkpoints/dapi_pretrain/checkpoint_epoch14.pt
RESULT: BLOCKED (1 hard gate(s), 1 warning(s))
```

Exit status 2. Supporting snapshot at 12:15Z: memory 3807 MB total / 2482 used /
1325 available; swap 1024 total / 806 used / 217 free; no training processes;
C: 19 GB free (97% used). Current boot ID matches the last crash-report boot ID;
no reboot/crash since the last report.

## 2. Swap analysis and remediation

Swap is WSL-managed (`/dev/sdc`, 1 GiB). There is no `/swapfile`, `/swap.img`, or
`.wslconfig`. The 806 MB used swap is stale; no training or large python/node
process is resident. The largest resident process is opencode (~926 MB).
Freeing RAM alone does not reliably raise `SwapFree`.

No remediation was applied. All options below require human approval.

### R1 — add a reversible 2 GiB swapfile (recommended, immediate)

```bash
sudo fallocate -l 2G /swapfile
sudo chmod 600 /swapfile
sudo mkswap /swapfile
sudo swapon /swapfile
free -m && cat /proc/swaps
bash scripts/crash_guard.sh --preflight
# optional persistence:
echo '/swapfile none swap sw 0 0' | sudo tee -a /etc/fstab
```

Expected `SwapFree ~=2265 MB`, making preflight SAFE. Cost: about 2 GB on the
sparse WSL VHDX; C: free falls from ~19.4 to ~17.4 GB, still above the 8192 MB
gate. Reverse with `sudo swapoff /swapfile && sudo rm /swapfile`.

### R2 — raise WSL swap at the next planned shutdown

Create `C:\Users\HP\.wslconfig` with:

```ini
[wsl2]
swap=4GB
```

Then run `wsl --shutdown` from Windows. This clears stale swap and raises
capacity but interrupts running sessions.

### R3 — reclaim stale swap without adding capacity (riskier)

After closing idle sessions and only with enough RAM to page in ~806 MB:

```bash
sudo swapoff -a && sudo swapon -a
```

MemAvailable (~1.3 GB) makes this feasible but carries OOM risk. R1 is preferred.

## 3. Secret hygiene — PASS

`~/.github_pat`, `~/.hf_token`, `~/.pypi_token`, `~/.pypirc`, and
`~/.kaggle/api_token` are all mode 600; `~/.kaggle` is mode 700. No `.env` files
were found in the repo. A text scan for GitHub/HF/PyPI/Kaggle/OpenAI/Google token
shapes returned 0 hits. The `.git` object store was not scanned.

## 4. Fast test suite — PASS

Command run by host-safety-qa:

```bash
PYTHONPATH=. .venv/bin/python -m pytest -q
```

Result: **148 passed, 1 skipped, 4 deselected, 5 warnings in 16.46 s**, matching
the recorded baseline. `SwapFree` remained 217 MB before and after.

Limitation: the canonical `scripts/run_tests.sh` wrapper was outside the role's
allowed commands, so the 3200 MB address-space cap was not enforced. MemAvailable
at launch was 1326 MB (>1200 MB trigger); no OOM or swap growth occurred. Exact
peak RSS is UNKNOWN.

## 5. Memory envelope for diagnostics

- Target <=768 MB RSS per diagnostic process; hard stop 1.0 GB.
- Abort if MemAvailable <800 MB or SwapFree <200 MB.
- Do not load checkpoints/models >1 GB until R1 or R2 is complete.
- Documented inference peaks in `docs/benchmark_infer.json`: 673.2, 688.6, and
  932.1 MB.

## 6. Checkpoint and disk integrity — WARN

`kaggle_ch2_output/checkpoints/dapi_pretrain/checkpoint_epoch14.pt` is 0 bytes,
from the 2026-10-23 C:-full incident. Never load or resume it. Keep as evidence;
deletion requires human approval. Other checkpoint directories passed the audit.

Disk footprint: `resources/models/checkpoints` 16 GB, `kaggle_ch2_output` 2.2 GB,
`kaggle_m2c_output` 518 MB. C: is the binding disk constraint.

## 7. Budget cross-check

The board and ledger show **4.36/9 T4h** used, 4.64 remaining.
`docs/program/KAGGLE_BUDGET.md` is stale at 3.82 used / 5.18 remaining and must
be refreshed by the program manager. A <=1.5 T4h arm leaves exactly 3.14 T4h.

## 8. Requirements before S3-022

1. SwapFree >=300 MB via approved R1/R2, then preflight SAFE.
2. S3-021 consolidated decision done and H8 human approval recorded.
3. Pre-registration <=1.5 T4h with >=3.14 T4h reserve; budget ledger refreshed.
4. PM writes a LIVE_STATE run entry before launch (command, config SHA,
   checkpoint path, monitor, resume command).
5. Pull only after SAFE preflight and a C: headroom check.
6. Exclude the 0-byte ch2 epoch14 checkpoint from every resume/eval list.

## 9. Reproduction commands

```bash
bash scripts/crash_guard.sh --preflight
bash scripts/status.sh
free -m; df -h; uptime; pgrep -af train_
ls -l ~/.github_pat ~/.hf_token ~/.pypi_token ~/.pypirc ~/.kaggle/api_token
PYTHONPATH=. .venv/bin/python -m pytest -q
cat /proc/swaps
sha256sum docs/research/s2_diag/host/HOST_GATE.md
```
