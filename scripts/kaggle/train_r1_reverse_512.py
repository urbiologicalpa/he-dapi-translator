#!/usr/bin/env python3
"""Kaggle T4 runner: Tranche B R1 reverse information-ceiling screen.

Three matched 4-epoch reverse (DAPI -> H&E) arms at 512px, seeded from the
Stage 2.5b reverse epoch-20 generator (fresh optimizer/D):
  control : DAPI only
  panck   : DAPI + HEMIT panCK (H5 mihc ch0)
  sham    : DAPI + panCK read from index+1 (mismatched tissue control)

Gate: nuclear location preservation, saturation/blank rate, hallucination
counterfactual. FID/LPIPS alone is not a gate. No test945 is read.

Environment:
  R1_ARMS     comma list (default: control,panck,sham)
  R1_EPOCHS   epochs per arm (default: 4)

Attach:
  bikasash/he-dapi-code-r1            (code bundle with extra-channel support)
  bikasash/hemit-dapi-1024-ch0-macenko
  bikasash/he-dapi-dapi2he-stage25b-best-seed
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

EPOCHS = int(os.environ.get("R1_EPOCHS", "4"))
ARMS = [a.strip() for a in os.environ.get(
    "R1_ARMS", "control,panck,sham").split(",") if a.strip()]
ROOT = Path("/kaggle/working/he-dapi")
CKPT_ROOT = Path("/kaggle/working/checkpoints")
INPUT = Path("/kaggle/input")

ARM_ARGS = {
    "control": [],
    "panck": ["--source-extra-channels", "0"],
    "sham": ["--source-extra-channels", "0", "--source-extra-shift", "1"],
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


def find_seed() -> Path:
    candidates = []
    for pattern in ("checkpoint_last.pt", "checkpoint_best.pt",
                    "generator_best.pt", "generator_last.pt"):
        candidates.extend(INPUT.rglob(pattern))
    if not candidates:
        print("FATAL: attach bikasash/he-dapi-dapi2he-stage25b-best-seed")
        sys.exit(2)
    seed = sorted(
        candidates,
        key=lambda p: (
            "stage25b" not in str(p).lower(),
            "best" not in p.name,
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
        ckpt = CKPT_ROOT / f"dapi2he_r1_512_{arm}"
        ckpt.mkdir(parents=True, exist_ok=True)
        cmd = [
            sys.executable, "-m", "src.models.train_paired",
            "--config", "configs/hemit_dapi2he_r1_512.yaml",
            "--init-from", str(seed),
            "--epochs", str(EPOCHS),
            "--checkpoint-dir", str(ckpt),
            "--val-h5", str(val_h5),
            *ARM_ARGS[arm],
        ]
        rc = run(cmd).returncode
        if rc != 0:
            print(f"FATAL: arm {arm} exited {rc}", flush=True)
            sys.exit(rc)
        print(f"[DONE] arm {arm} -> {ckpt}", flush=True)
    print("ALL_ARMS_DONE. Pull /kaggle/working/checkpoints")


if __name__ == "__main__":
    main()
