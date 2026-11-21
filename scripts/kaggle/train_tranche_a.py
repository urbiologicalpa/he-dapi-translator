#!/usr/bin/env python3
"""Kaggle T4 runner for Tranche A (Arm A control vs Arm B instance-aware).

Capped screen: 4 epochs per arm at 512px, seeded from the legacy forward
epoch200 generator. No test945 is read or evaluated.

Environment:
  TRANCH_A_STAGE   control | instance | both   (default: both)
  TRANCH_A_EPOCHS  epochs per arm              (default: 4)

Attach:
  bikasash/he-dapi-code-stage25            (or any bundle with this commit)
  bikasash/hemit-dapi-1024-ch0-macenko     (train/val H5; loader reads mihc[...,2])
  bikasash/he-dapi-he2dapi-legacy512-seed  (legacy epoch200 generator seed)
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

STAGE = os.environ.get("TRANCH_A_STAGE", "both").lower()
if STAGE not in {"control", "instance", "both"}:
    raise SystemExit(f"unknown TRANCH_A_STAGE={STAGE}")
EPOCHS = int(os.environ.get("TRANCH_A_EPOCHS", "4"))
ROOT = Path("/kaggle/working/he-dapi")
CKPT_ROOT = Path("/kaggle/working/checkpoints")
INPUT = Path("/kaggle/input")

ARMS = {
    "control": ("configs/hemit_dapi_control_512.yaml", "he2dapi_control_512"),
    "instance": ("configs/hemit_dapi_instance_512.yaml", "he2dapi_instance_512"),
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
    source = code / "code_bundle"
    if (source / "src/models/train_paired.py").exists():
        for item in source.iterdir():
            dst = ROOT / item.name
            if item.is_dir():
                shutil.copytree(item, dst, dirs_exist_ok=True)
            else:
                shutil.copy2(item, dst)
        print(f"copied {source} -> {ROOT}")
        return
    for item in code.iterdir():
        if item.name in {".git", "data", "resources", "logs", "code_bundle"}:
            continue
        dst = ROOT / item.name
        if item.is_dir():
            shutil.copytree(item, dst, dirs_exist_ok=True)
        else:
            shutil.copy2(item, dst)
    print(f"copied code {code} -> {ROOT}")


def link_data() -> None:
    matches = list(INPUT.rglob("hemit_train_1024.h5"))
    if not matches:
        print("FATAL: hemit_train_1024.h5 not found under /kaggle/input")
        sys.exit(2)
    src_dir = matches[0].parent
    dst_dir = ROOT / "data/processed"
    dst_dir.mkdir(parents=True, exist_ok=True)
    for name in ("hemit_train_1024.h5", "hemit_val_1024.h5"):
        src = src_dir / name
        dst = dst_dir / name
        if not src.exists():
            print(f"FATAL: missing {src}")
            sys.exit(2)
        if dst.exists() or dst.is_symlink():
            dst.unlink()
        dst.symlink_to(src)
        print(f"{name}: {src.stat().st_size / 1e9:.2f} GB")


def find_seed() -> Path:
    """Locate the legacy forward epoch200 generator checkpoint."""
    candidates = []
    for pattern in ("generator_last.pt", "checkpoint_epoch200.pt", "checkpoint_last.pt"):
        candidates.extend(INPUT.rglob(pattern))
    if not candidates:
        print("FATAL: attach bikasash/he-dapi-he2dapi-legacy512-seed")
        sys.exit(2)
    seed = sorted(candidates, key=lambda p: ("legacy" not in str(p).lower(), str(p)))[0]
    print("seed:", seed, f"{seed.stat().st_size / 1e6:.1f} MB")
    return seed


def train_arm(arm: str, seed: Path) -> None:
    config, tag = ARMS[arm]
    ckpt_dir = CKPT_ROOT / tag
    ckpt_dir.mkdir(parents=True, exist_ok=True)
    cmd = [
        sys.executable, "-m", "src.models.train_paired",
        "--config", config,
        "--init-from", str(seed),
        "--epochs", str(EPOCHS),
        "--checkpoint-dir", str(ckpt_dir),
        "--val-h5", str(ROOT / "data/processed/hemit_val_1024.h5"),
    ]
    print(f"=== ARM {arm} -> {ckpt_dir} ===", flush=True)
    rc = run(cmd).returncode
    if rc != 0:
        print(f"FATAL: arm {arm} exited {rc}", flush=True)
        sys.exit(rc)


def main() -> None:
    code = find_code()
    if code is None:
        print("FATAL: code bundle not found")
        sys.exit(2)
    install_code(code)
    link_data()
    seed = find_seed()
    arms = ["control", "instance"] if STAGE == "both" else [STAGE]
    for arm in arms:
        train_arm(arm, seed)
    print("DONE. Pull /kaggle/working/checkpoints/{he2dapi_control_512,he2dapi_instance_512}")


if __name__ == "__main__":
    main()
