#!/usr/bin/env python3
"""Kaggle T4 runner: F1 schedule-length test for forward H&E -> DAPI.

One 16-epoch 512px fine-tune from the legacy epoch-200 generator using the
best A3 recipe (H&E-nuclei prior weight 10 + instance aux weight 5) and cosine
LR decay. This isolates schedule length/LR decay from the 4-epoch A3 screen.

Gate (val63/1024, StarDist fluo, bootstrap 2000; no test945):
  micro F1 >= 0.166 (25% relative over legacy 0.1328) with CI excluding no gain,
  count error <= 0.30, density r >= 0.90, split/merge not worse than legacy,
  no blank or saturation regression (mean p99 <= 80; legacy 40.8).
Any epoch that misses is DO_NOT_PROMOTE. Stop at e16; do not extend blindly.

Attach:
  bikasash/he-dapi-code-f1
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

EPOCHS = int(os.environ.get("F1_EPOCHS", "16"))
ROOT = Path("/kaggle/working/he-dapi")
CKPT = Path("/kaggle/working/checkpoints/he2dapi_f1_schedule16_512")
INPUT = Path("/kaggle/input")
CONFIG = "configs/hemit_dapi_f1_schedule16_512.yaml"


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
    CKPT.mkdir(parents=True, exist_ok=True)
    cmd = [
        sys.executable, "-m", "src.models.train_paired",
        "--config", CONFIG,
        "--init-from", str(seed),
        "--epochs", str(EPOCHS),
        "--checkpoint-dir", str(CKPT),
        "--val-h5", str(val_h5),
    ]
    rc = run(cmd).returncode
    if rc != 0:
        print(f"FATAL: F1 arm exited {rc}", flush=True)
        sys.exit(rc)
    print(f"[DONE] F1 arm -> {CKPT}", flush=True)


if __name__ == "__main__":
    main()
