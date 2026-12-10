#!/usr/bin/env python3
"""Kaggle T4 runner: M2c-COUNT one-sided count-overprediction follow-up.

One 4-epoch 512px continuation from the M2b-SEP e6 checkpoint (exact 4ch
resume, including G/D/aux_head/optimizers). M2b recipe is unchanged except the
foreground-mass count loss becomes a one-sided overprediction hinge
(count_loss_mode: one_sided). This is the only new mechanism in M2c.

Gate v2 (val63/1024, StarDist fluo, bootstrap 2000; no test945):
  micro F1 >= 0.3256, count error <= 0.30, density r >= 0.90,
  split/merge <= 0.0640/0.0627, p99 <= 80, no blank regression.
Any epoch that misses is DO_NOT_PROMOTE. Stop at e4; do not extend blindly.

Attach (planned, must exist before launch):
  bikasash/he-dapi-code-softprior
  bikasash/hemit-dapi-registered-512
  bikasash/hemit-he-nuclei-registered-512
  bikasash/he-dapi-m2b-e6-seed
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

EPOCHS = int(os.environ.get("SOFTPRIOR_EPOCHS", "4"))
ROOT = Path(os.environ.get("SOFTPRIOR_ROOT", "/kaggle/working/he-dapi"))
CKPT = Path(os.environ.get(
    "SOFTPRIOR_CKPT_DIR",
    "/kaggle/working/checkpoints/he2dapi_m2c_count_512",
))
INPUT = Path("/kaggle/input")
CONFIG = os.environ.get(
    "SOFTPRIOR_CONFIG", "configs/hemit_dapi_m2c_count_512.yaml"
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


def find_parent() -> Path:
    candidates = []
    roots = _dataset_dirs() or [INPUT]
    for root in roots:
        candidates.extend(root.rglob("checkpoint_epoch6.pt"))
    if not candidates:
        candidates.extend(INPUT.rglob("checkpoint_epoch6.pt"))
    if not candidates:
        print("FATAL: attach bikasash/he-dapi-m2b-e6-seed")
        sys.exit(2)
    parent = sorted(candidates, key=str)[0]
    import hashlib

    digest = hashlib.sha256(parent.read_bytes()).hexdigest()
    print("parent:", parent, f"{parent.stat().st_size / 1e6:.1f} MB",
          "sha256", digest)
    expected = os.environ.get("SOFTPRIOR_PARENT_SHA256", "")
    if expected and digest != expected:
        print(f"FATAL: parent sha256 {digest} != {expected}")
        sys.exit(2)
    return parent


def verify_parent(parent: Path) -> None:
    import torch

    ckpt = torch.load(str(parent), map_location="cpu")
    if not isinstance(ckpt, dict) or "G" not in ckpt:
        print(f"FATAL: parent has no G state: {parent}")
        sys.exit(2)
    if "aux_head" not in ckpt:
        print("FATAL: parent has no aux_head; separation head would be reinitialized")
        sys.exit(2)
    head = ckpt["aux_head"]
    out = head.get("net.4.weight")
    if out is None or out.shape[0] != 4:
        print(f"FATAL: parent aux_head is not the 4-channel M2b head: {head.keys()}")
        sys.exit(2)
    for key in ("optimG", "optimD", "optimH"):
        if key not in ckpt:
            print(f"FATAL: parent missing {key}; resume would be partial")
            sys.exit(2)
    print(f"[PARENT] G+D+aux_head(4ch)+optimizers verified in {parent}")


def main() -> None:
    code = find_code()
    if code is None:
        print("FATAL: code bundle not found")
        sys.exit(2)
    install_code(code)
    link_data()
    parent = find_parent()
    verify_parent(parent)
    val_h5 = ROOT / "data/processed" / VAL_H5
    CKPT.mkdir(parents=True, exist_ok=True)
    cmd = [
        sys.executable, "-m", "src.models.train_paired",
        "--config", CONFIG,
        "--resume", str(parent),
        "--resume-epoch", "0",
        "--epochs", str(EPOCHS),
        "--checkpoint-dir", str(CKPT),
        "--val-h5", str(val_h5),
    ]
    rc = run(cmd).returncode
    if rc != 0:
        print(f"FATAL: M2c-COUNT arm exited {rc}", flush=True)
        sys.exit(rc)
    print(f"[DONE] M2c-COUNT arm -> {CKPT}", flush=True)


if __name__ == "__main__":
    main()
