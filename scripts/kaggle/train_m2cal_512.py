#!/usr/bin/env python3
"""Kaggle T4 runner: M2-CAL count-calibrated soft-prior follow-up.

One 8-epoch 512px fine-tune from the M1 full-field-prior e1 checkpoint (exact
4ch load). M1 recipe is unchanged except a foreground-mass calibration loss
(count_aux_weight 2.0). This is the only new variable in M2.

Gate v2 (val63/1024, StarDist fluo, bootstrap 2000; no test945):
  micro F1 >= 0.3256 (25% over the matched legacy control 0.2605) with CI
  excluding no gain, count error <= 0.30, density r >= 0.90, split/merge not
  worse than legacy 0.0640/0.0627, no blank or saturation regression
  (mean p99 <= 80; legacy 40.8).
Any epoch that misses is DO_NOT_PROMOTE. Stop at e8; do not extend blindly.

Attach (planned, must exist before launch):
  bikasash/he-dapi-code-softprior
  bikasash/hemit-dapi-registered-512
  bikasash/hemit-he-nuclei-registered-512
  bikasash/he-dapi-m1-e1-seed
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

EPOCHS = int(os.environ.get("SOFTPRIOR_EPOCHS", "8"))
ROOT = Path(os.environ.get("SOFTPRIOR_ROOT", "/kaggle/working/he-dapi"))
CKPT = Path(os.environ.get(
    "SOFTPRIOR_CKPT_DIR",
    "/kaggle/working/checkpoints/he2dapi_m2cal_512",
))
INPUT = Path("/kaggle/input")
CONFIG = os.environ.get(
    "SOFTPRIOR_CONFIG", "configs/hemit_dapi_m2cal_512.yaml"
)
TRAIN_H5 = os.environ.get(
    "SOFTPRIOR_TRAIN_H5", "hemit_train_registered_512.h5"
)
VAL_H5 = os.environ.get(
    "SOFTPRIOR_VAL_H5", "hemit_val_registered_512.h5"
)
PRIOR_H5 = os.environ.get(
    "SOFTPRIOR_PRIOR_H5", "hemit_train_registered_he_nuclei_512.h5"
)
PRIOR_VAL_H5 = os.environ.get(
    "SOFTPRIOR_PRIOR_VAL_H5", "hemit_val_registered_he_nuclei_512.h5"
)
DATASET_SLUGS = [
    slug.strip()
    for slug in os.environ.get("SOFTPRIOR_DATASET_SLUGS", "").split(",")
    if slug.strip()
]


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


def _dataset_dirs() -> list[Path]:
    dirs = []
    for slug in DATASET_SLUGS:
        candidate = INPUT / slug.rstrip("/").split("/")[-1]
        if candidate.exists():
            dirs.append(candidate)
    return dirs


def _link(name: str, dst_dir: Path) -> Path:
    matches = []
    for root in _dataset_dirs():
        matches.extend(root.rglob(name))
    if not matches:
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
    if DATASET_SLUGS:
        print("dataset slugs (env):", ", ".join(DATASET_SLUGS))
    dst = ROOT / "data/processed"
    for name in (TRAIN_H5, VAL_H5, PRIOR_H5, PRIOR_VAL_H5):
        _link(name, dst)


def find_seed() -> Path:
    candidates = []
    roots = _dataset_dirs() or [INPUT]
    for root in roots:
        candidates.extend(root.rglob("checkpoint_epoch1.pt"))
    if not candidates:
        candidates.extend(INPUT.rglob("checkpoint_epoch1.pt"))
    if not candidates:
        print("FATAL: attach bikasash/he-dapi-m1-e1-seed")
        sys.exit(2)
    seed = sorted(candidates, key=str)[0]
    import hashlib

    digest = hashlib.sha256(seed.read_bytes()).hexdigest()
    print("seed:", seed, f"{seed.stat().st_size / 1e6:.1f} MB",
          "sha256", digest)
    expected = os.environ.get("SOFTPRIOR_SEED_SHA256", "")
    if expected and digest != expected:
        print(f"FATAL: seed sha256 {digest} != {expected}")
        sys.exit(2)
    return seed


def main() -> None:
    code = find_code()
    if code is None:
        print("FATAL: code bundle not found")
        sys.exit(2)
    install_code(code)
    link_data()
    seed = find_seed()
    val_h5 = ROOT / "data/processed" / VAL_H5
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
        print(f"FATAL: M2-CAL arm exited {rc}", flush=True)
        sys.exit(rc)
    print(f"[DONE] M2-CAL arm -> {CKPT}", flush=True)


if __name__ == "__main__":
    main()
