#!/usr/bin/env python3
"""Kaggle T4 runner: Tranche A3 joint H&E-prior + instance supervision.

Two matched 4-epoch forward (H&E -> DAPI) arms at 512px, seeded from the legacy
epoch-200 generator (fresh optimizer/D/aux head):

  prior20  H&E-nuclei prior weight 20 + instance aux weight 5
  prior10  H&E-nuclei prior weight 10 + instance aux weight 5

Hypothesis (pre-registered): A2b (prior 20) fixed location/count/density but
merged nuclei and lost IoU-F1; Tranche A's instance head improved boundaries
but lost count calibration. Combining them should recover IoU-F1 without losing
the prior's count calibration.

Gate (val63/1024, StarDist fluo, bootstrap 2000; no test945):
  micro F1 >= 0.166 (25% relative over legacy 0.1328) with CI excluding no gain,
  count error <= 0.30, density r >= 0.90, split/merge not worse than legacy,
  hard Dice no more than 0.02 below legacy, no blank increase.
Any arm that misses is DO_NOT_PROMOTE. Stop after this recipe; do not extend
epochs or repeat unchanged.

Environment:
  A3_ARMS     comma list (default: prior20,prior10)
  A3_EPOCHS   epochs per arm (default: 4)

Attach:
  bikasash/he-dapi-code-a3
  bikasash/hemit-dapi-1024-ch0-macenko
  bikasash/hemit-he-nuclei-512
  bikasash/he-dapi-he2dapi-legacy512-seed
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

EPOCHS = int(os.environ.get("A3_EPOCHS", "4"))
ARMS = [a.strip() for a in os.environ.get(
    "A3_ARMS", "prior20,prior10").split(",") if a.strip()]
ROOT = Path("/kaggle/working/he-dapi")
CKPT_ROOT = Path("/kaggle/working/checkpoints")
INPUT = Path("/kaggle/input")

ARM_ARGS = {
    "prior20": {
        "config": "configs/hemit_dapi_prior_instance_512.yaml",
        "ckpt": "he2dapi_prior_instance20_512",
    },
    "prior10": {
        "config": "configs/hemit_dapi_prior_instance10_512.yaml",
        "ckpt": "he2dapi_prior_instance10_512",
    },
}


def run(cmd, cwd=ROOT):
    print("+", " ".join(str(c) for c in cmd), flush=True)
    return subprocess.run([str(c) for c in cmd], cwd=str(cwd))


def find_code() -> Path | None:
    print("INPUT top:", [p.name for p in sorted(INPUT.glob("*"))])
    matches = list(INPUT.rglob("src/models/train_paired.py"))
    if matches:
        root = matches[0].parents[2]
        print("found code root", root)
        return root
    bundles = list(INPUT.rglob("code_bundle.zip"))
    if bundles:
        print("found bundle", bundles[0])
        return bundles[0].parent
    if Path("src/models/train_paired.py").exists():
        return Path.cwd()
    return None


def install_code(code: Path) -> None:
    ROOT.mkdir(parents=True, exist_ok=True)
    bundle = code / "code_bundle.zip"
    if bundle.exists():
        with zipfile.ZipFile(bundle) as zf:
            zf.extractall(ROOT)
        print(f"extracted {bundle} -> {ROOT}")
        return
    for name in ("src", "configs"):
        src = code / name
        if not src.exists():
            continue
        dst = ROOT / name
        if dst.exists():
            shutil.rmtree(dst)
        shutil.copytree(src, dst)
    print(f"copied code {code} -> {ROOT}")


def _link(name: str, dst_dir: Path) -> Path:
    matches = list(INPUT.rglob(name))
    if not matches:
        print(f"FATAL: {name} not found under /kaggle/input")
        sys.exit(2)
    src = matches[0]
    dst_dir.mkdir(parents=True, exist_ok=True)
    dst = dst_dir / name
    if dst.exists() or dst.is_symlink():
        dst.unlink()
    dst.symlink_to(src)
    print(f"{name}: {src.stat().st_size / 1e9:.2f} GB")
    return dst


def link_data() -> None:
    dst = ROOT / "data/processed"
    _link("hemit_train_1024.h5", dst)
    _link("hemit_val_1024.h5", dst)
    _link("hemit_train_he_nuclei_512.h5", dst)


def find_seed() -> Path:
    candidates = []
    for pattern in ("checkpoint_last.pt", "checkpoint_epoch200.pt",
                    "checkpoint_best.pt", "generator_last.pt"):
        candidates.extend(INPUT.rglob(pattern))
    if not candidates:
        print("FATAL: attach bikasash/he-dapi-he2dapi-legacy512-seed")
        sys.exit(2)
    seed = sorted(
        candidates,
        key=lambda p: (
            "legacy" not in str(p).lower(),
            "last" not in p.name,
            str(p),
        ),
    )[0]
    print("seed:", seed, f"{seed.stat().st_size / 1e6:.1f} MB")
    return seed


def main() -> None:
    code = find_code()
    if code is None:
        print("FATAL: code bundle not found")
        sys.exit(2)
    install_code(code)
    link_data()
    seed = find_seed()
    val_h5 = ROOT / "data/processed/hemit_val_1024.h5"
    for arm in ARMS:
        if arm not in ARM_ARGS:
            print(f"FATAL: unknown arm {arm!r}; choose from {sorted(ARM_ARGS)}")
            sys.exit(2)
        spec = ARM_ARGS[arm]
        ckpt = CKPT_ROOT / spec["ckpt"]
        ckpt.mkdir(parents=True, exist_ok=True)
        cmd = [
            sys.executable, "-m", "src.models.train_paired",
            "--config", spec["config"],
            "--init-from", str(seed),
            "--epochs", str(EPOCHS),
            "--checkpoint-dir", str(ckpt),
            "--val-h5", str(val_h5),
        ]
        rc = run(cmd).returncode
        if rc != 0:
            print(f"FATAL: arm {arm} exited {rc}", flush=True)
            sys.exit(rc)
        print(f"[DONE] arm {arm} -> {ckpt}", flush=True)
    print("ALL_ARMS_DONE. Pull /kaggle/working/checkpoints")


if __name__ == "__main__":
    main()
