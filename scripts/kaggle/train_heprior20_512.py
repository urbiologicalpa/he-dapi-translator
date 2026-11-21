#!/usr/bin/env python3
"""Kaggle T4 runner: stronger H&E-nuclei prior distillation (forward, 512px).

Capped screen: 4 epochs at 512px, seeded from the legacy forward epoch200
generator.  This is the A2b follow-up: he_nuclei_weight 20 (4x A2), all other
objectives unchanged.  No test945 is read or evaluated.

Environment:
  HEPRIOR20_EPOCHS  epochs (default: 4)

Attach:
  bikasash/he-dapi-code-tranche-a       (new code with HENucleiPriorLoss)
  bikasash/hemit-dapi-1024-ch0-macenko  (train/val H5; loader reads mihc[...,2])
  bikasash/he-dapi-he2dapi-legacy512-seed
  bikasash/hemit-he-nuclei-512          (precomputed H&E StarDist masks)
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

EPOCHS = int(os.environ.get("HEPRIOR20_EPOCHS", "4"))
ROOT = Path("/kaggle/working/he-dapi")
CKPT = Path("/kaggle/working/checkpoints/he2dapi_heprior20_512")
INPUT = Path("/kaggle/input")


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
    for pattern in ("generator_last.pt", "checkpoint_epoch200.pt", "checkpoint_last.pt"):
        candidates.extend(INPUT.rglob(pattern))
    if not candidates:
        print("FATAL: attach bikasash/he-dapi-he2dapi-legacy512-seed")
        sys.exit(2)
    seed = sorted(candidates, key=lambda p: ("legacy" not in str(p).lower(), str(p)))[0]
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
    CKPT.mkdir(parents=True, exist_ok=True)
    cmd = [
        sys.executable, "-m", "src.models.train_paired",
        "--config", "configs/hemit_dapi_heprior20_512.yaml",
        "--init-from", str(seed),
        "--epochs", str(EPOCHS),
        "--checkpoint-dir", str(CKPT),
        "--val-h5", str(ROOT / "data/processed/hemit_val_1024.h5"),
    ]
    rc = run(cmd).returncode
    if rc != 0:
        print(f"FATAL: heprior20 arm exited {rc}", flush=True)
        sys.exit(rc)
    print("DONE. Pull /kaggle/working/checkpoints/he2dapi_heprior20_512")


if __name__ == "__main__":
    main()
