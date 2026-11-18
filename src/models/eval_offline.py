"""
eval_offline.py - Low-RAM read-only eval, NEVER disturbs running training.
Computes on any checkpoint: L1, PSNR, SSIM-loss(proxy), Dice(thresh 0.1), D-loss.
Usage:
  PYTHONPATH=. .venv/bin/python -m src.models.eval_offline --checkpoint resources/models/checkpoints/he2dapi/checkpoint_epoch53.pt --split val --num 30
Saves JSON to docs/metrics_eval.json when --save, or one labeled file with --out.
Low-RAM: batch 1, CPU, no_grad, SWMR, gc every 10, max_cache 4MB.
"""
import argparse
import json
import math
import gc
import hashlib
import subprocess
from contextlib import nullcontext
from pathlib import Path
from datetime import datetime, timezone

import numpy as np
import torch
import torch.nn as nn
from torch.utils.data import DataLoader
from skimage.metrics import structural_similarity


def _as_3ch(x: torch.Tensor) -> torch.Tensor:
    return x.repeat(1, 3, 1, 1) if x.shape[1] == 1 else x


def _sha256(path: str | Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _validate_h5(h5_path: str, num: int) -> None:
    """Fail closed instead of letting the dataset silently use dummy data."""
    import h5py

    path = Path(h5_path)
    if not path.is_file():
        raise FileNotFoundError(f"evaluation HDF5 not found: {path}")
    with h5py.File(path, "r") as handle:
        if "he" not in handle or ("mihc" not in handle and "dapi" not in handle):
            raise ValueError(f"evaluation HDF5 lacks HE/DAPI datasets: {path}")
        available = handle["he"].shape[0]
    if num <= 0 or num > available:
        raise ValueError(f"requested n={num}, but {path} contains {available} rows")


def _manifest_identity(manifest_path: str, checkpoint_path: str,
                       direction: str, patch_size: int,
                       allow_unmanifested: bool = False) -> dict:
    manifest = json.loads(Path(manifest_path).read_text())
    spec = manifest.get("models", {}).get(direction)
    actual_sha = _sha256(checkpoint_path)
    expected_sha = (spec or {}).get("sha256")
    expected_patch = (spec or {}).get("patch_size")
    sha_match = actual_sha == expected_sha
    patch_match = str(patch_size) == str(expected_patch)
    if not allow_unmanifested:
        if not spec:
            raise ValueError(f"{direction} is absent from manifest: {manifest_path}")
        if not sha_match:
            raise ValueError(
                f"checkpoint SHA-256 mismatch for {direction}: "
                f"expected {expected_sha}, got {actual_sha}"
            )
        if not patch_match:
            raise ValueError(
                f"patch size {patch_size} disagrees with manifest "
                f"patch_size={expected_patch} for {direction}"
            )
    identity = {
        "model_id": (spec or {}).get("model_id"),
        "revision": (spec or {}).get("revision"),
        "architecture": (spec or {}).get("architecture"),
        "preprocessing": (spec or {}).get("preprocessing"),
        "target_channel": (spec or {}).get("target_channel"),
        "quality_status": (spec or {}).get("quality_status"),
        "manifest": str(manifest_path),
        "checkpoint_sha256": actual_sha,
    }
    if allow_unmanifested:
        identity["manifest_status"] = (
            "VERIFIED" if sha_match and patch_match
            else "UNMANIFESTED_OR_MISMATCH"
        )
        identity["manifest_expected_sha256"] = expected_sha
        identity["manifest_expected_patch_size"] = expected_patch
        identity["evaluation_requested_patch_size"] = patch_size
    return identity


def _load_generator(checkpoint_path: str, direction: str, ngf: int = 64):
    """Load one frozen generator once for read-only evals.
    DeepSeek modification 2026-11-02: shared loader prevents object-level eval
    from reloading a checkpoint for every patch.
    """
    from src.models.train_paired import UNetGenerator

    ckpt = torch.load(checkpoint_path, map_location="cpu")
    if direction is None:
        direction = ckpt.get("config", {}).get("data", {}).get("direction", "he2dapi")
    if direction not in {"he2dapi", "dapi2he"}:
        raise ValueError(f"unknown direction: {direction}")
    state = ckpt.get("G", ckpt.get("generator", ckpt))
    if not isinstance(state, dict) or not state:
        raise ValueError(f"checkpoint has no generator state: {checkpoint_path}")
    is_unified = ckpt.get("model_type") == "u001" or any(
        str(k).startswith("enc1_he.") for k in state
    )
    in_ch, out_ch = (3, 1) if direction == "he2dapi" else (1, 3)
    first = state.get("enc1.0.weight")
    if first is not None and getattr(first, "ndim", 0) == 4:
        in_ch = int(first.shape[1])
    last = state.get("dec1.0.weight")
    if last is not None and getattr(last, "ndim", 0) == 4:
        # ConvTranspose2d weight is [in_channels, out_channels, kH, kW].
        out_ch = int(last.shape[1])
    if any(str(k).startswith("net.") for k in state):
        from src.models.train_unpaired import ResnetGenerator
        n_blocks = ckpt.get("config", {}).get("model", {}).get(
            "generator", {}
        ).get("n_blocks", 9)
        generator = ResnetGenerator(
            in_ch=in_ch, out_ch=out_ch, ngf=ngf, n_blocks=n_blocks
        )
    elif is_unified:
        from src.models.unified import UnifiedUNetGenerator
        generator = UnifiedUNetGenerator(ngf=ngf)
    else:
        generator = UNetGenerator(in_ch=in_ch, out_ch=out_ch, ngf=ngf)
    generator.load_state_dict(state)
    generator.eval()
    return generator, is_unified, ckpt, direction


def _load_provenance(provenance_root: str, split: str, num: int) -> list[dict]:
    """Recover sorted source filenames using the packer's deterministic order."""
    root = Path(provenance_root)
    input_dir = root / split / "input"
    label_dir = root / split / "label"
    files = sorted(input_dir.glob("*.tif"))
    if len(files) < num:
        raise ValueError(
            f"provenance has {len(files)} input TIFFs for {split}, expected at least {num}"
        )
    rows = []
    for index, path in enumerate(files[:num]):
        if "_patch_" not in path.name:
            raise ValueError(f"cannot recover source group from filename: {path.name}")
        if not (label_dir / path.name).is_file():
            raise ValueError(f"paired provenance label missing: {path.name}")
        rows.append({
            "index": index,
            "source_file": path.name,
            "group_id": path.name.split("_patch_", 1)[0],
        })
    return rows


def _cluster_bootstrap(rows: list[dict], resamples: int, seed: int,
                       group: str = "source",
                       metric_names: tuple[str, ...] | None = None) -> dict:
    """Percentile bootstrap over source-prefix clusters, never patient-level.
    DeepSeek modification 2026-11-02: accept caller-selected metrics so M2
    object-level F1/count CIs use the same deterministic grouping as pixel metrics.
    """
    if resamples <= 0:
        raise ValueError("bootstrap resamples must be positive")
    if not rows:
        raise ValueError("bootstrap requires per-image rows")
    grouped = group == "source" and all(row.get("group_id") for row in rows)
    group_ids = sorted({row["group_id"] if grouped else row["index"] for row in rows})
    indices_by_group = [
        np.array([
            i for i, row in enumerate(rows)
            if (row["group_id"] if grouped else row["index"]) == group_id
        ], dtype=np.int64)
        for group_id in group_ids
    ]
    if metric_names is None:
        metric_names = ("L1", "PSNR_dB", "SSIM", "Pearson", "Dice_thresh01")
    metric_names = tuple(metric_names)
    values = {
        name: np.array([
            np.nan if row.get(name) is None else row.get(name) for row in rows
        ], dtype=np.float64)
        for name in metric_names
    }
    rng = np.random.default_rng(seed)
    samples = {name: [] for name in metric_names}
    for _ in range(resamples):
        selected = rng.integers(0, len(indices_by_group), len(indices_by_group))
        indices = np.concatenate([indices_by_group[i] for i in selected])
        for name, array in values.items():
            finite = array[indices]
            finite = finite[np.isfinite(finite)]
            if finite.size:
                samples[name].append(float(finite.mean()))
    metrics = {}
    for name, array in values.items():
        observed = array[np.isfinite(array)]
        boot = np.array(samples[name], dtype=np.float64)
        if not observed.size or not boot.size:
            continue
        metrics[name] = {
            "mean": float(observed.mean()),
            "ci95": [float(v) for v in np.percentile(boot, [2.5, 97.5])],
            "bootstrap_sd": float(boot.std(ddof=1)) if boot.size > 1 else 0.0,
        }
    return {
        "resamples": resamples,
        "seed": seed,
        "group": group,
        "groups": len(group_ids),
        "scope": (
            "source-prefix cluster bootstrap; prefixes are not verified patient IDs"
            if grouped else "patch-level bootstrap; no source groups available"
        ),
        "metrics": metrics,
    }


def _git_revision() -> str | None:
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "HEAD"], text=True,
            stderr=subprocess.DEVNULL,
        ).strip()
    except Exception:
        return None


class _InceptionFID:
    """Inception pool3 (2048-d) features for Frechet distance, torchvision only."""

    def __init__(self):
        from torchvision.models import inception_v3, Inception_V3_Weights
        self.model = inception_v3(weights=Inception_V3_Weights.IMAGENET1K_V1,
                                  transform_input=False, aux_logits=True)
        self.model.fc = nn.Identity()
        self.model.eval()

    @torch.no_grad()
    def features(self, x: torch.Tensor) -> np.ndarray:
        x = _as_3ch(x.float())
        x = torch.nn.functional.interpolate(x, size=(299, 299), mode="bilinear",
                                            align_corners=False)
        x = x * 2 - 1  # [0,1] -> [-1,1], the standard FID input range
        return self.model(x).cpu().numpy()


def _frechet_distance(a: np.ndarray, b: np.ndarray) -> float:
    from scipy.linalg import sqrtm
    mu1, mu2 = a.mean(0), b.mean(0)
    sigma1 = np.cov(a, rowvar=False)
    sigma2 = np.cov(b, rowvar=False)
    covmean = sqrtm(sigma1 @ sigma2)
    if np.iscomplexobj(covmean):
        covmean = covmean.real
    return float(((mu1 - mu2) ** 2).sum() + np.trace(sigma1 + sigma2 - 2 * covmean))


def evaluate(checkpoint_path: str, split: str = "val", num: int = 30,
             h5_path: str = None, patch_size: int = 512, ngf: int = 64,
             data_root: str = "data/raw/hemit", direction: str = None,
             metrics: list[str] | None = None, metric_num: int = 50,
             manifest_path: str = None, provenance_root: str = None,
             per_image_out: str = None, bootstrap: int = 0,
             bootstrap_seed: int = 20261102, bootstrap_group: str = "source"):
    from src.models.train_paired import PatchGANDiscriminator
    from src.models.datasets import PairedHEMITDataset
    from src.models.losses import SSIMLoss, NucleiDiceLoss

    h5_map = {
        "val": "data/processed/hemit_val_512.h5",
        "train": "data/processed/hemit_train_512.h5",
        "test": "data/processed/hemit_test_512.h5",
    }
    h5_path = h5_path or h5_map.get(split, h5_map["val"])
    _validate_h5(h5_path, num)
    provenance = _load_provenance(provenance_root, split, num) if provenance_root else None
    G, is_unified, ckpt, direction = _load_generator(
        checkpoint_path, direction, ngf
    )
    file_epoch = ckpt.get("epoch", 0) + 1 if isinstance(ckpt, dict) and "epoch" in ckpt else 0
    train_gloss = float(ckpt.get("loss", 0)) if isinstance(ckpt, dict) else 0.0
    identity = (
        _manifest_identity(manifest_path, checkpoint_path, direction, patch_size)
        if manifest_path else {}
    )
    D = None
    if isinstance(ckpt, dict) and "D" in ckpt:
        D = PatchGANDiscriminator(in_ch=4)
        D.load_state_dict(ckpt["D"])
        D.eval()

    ds = PairedHEMITDataset(
        h5_path=h5_path, root_dir=data_root, patch_size=patch_size,
        augment=False, indices=range(num), max_cache_mb=4,
    )
    loader = DataLoader(ds, batch_size=1, shuffle=False, num_workers=0)
    ssim_fn = SSIMLoss()
    # Keep the reported metric comparable across runs: training uses a soft
    # threshold for gradients, but eval Dice is the original hard-threshold Dice.
    dice_fn = NucleiDiceLoss(thresh=0.1, soft=False)
    l1_fn = nn.L1Loss()
    mse_fn = nn.MSELoss()
    bce = nn.BCEWithLogitsLoss()

    wanted = {m.strip().lower() for m in (metrics or []) if m}
    fid = None
    if "fid" in wanted:
        try:
            fid = _InceptionFID()
        except Exception as exc:  # offline kernel without pretrained weights
            print(f"[METRICS] FID unavailable ({exc}); skipping")
            wanted.discard("fid")
    lpips_fn = None
    if "lpips" in wanted:
        try:
            import lpips  # noqa: F401
            lpips_fn = lpips.LPIPS(net="alex")
        except Exception as exc:  # optional dependency / offline weights
            print(f"[METRICS] LPIPS unavailable ({exc}); skipping")
            wanted.discard("lpips")
    fid_real: list[np.ndarray] = []
    fid_fake: list[np.ndarray] = []
    lpips_vals: list[float] = []
    metric_seen = 0

    L1 = SE_PSNR = SS = DICE = DL = 0.0
    SSIM_REAL = PEARSON = 0.0
    PEARSON_N = 0
    n = 0
    rows: list[dict] = []
    if per_image_out:
        per_image_path = Path(per_image_out)
        per_image_path.parent.mkdir(parents=True, exist_ok=True)
        sink = per_image_path.open("w")
    else:
        sink = nullcontext(None)
    with sink as per_image_handle, torch.no_grad():
        for b in loader:
            he = b["he"]
            dapi = b["dapi"]
            if direction == "he2dapi":
                src, src01, real = he, (he + 1) / 2, dapi
            else:
                src, src01, real = dapi * 2 - 1, dapi, (he + 1) / 2
            fake = G(src, direction) if is_unified else G(src)
            l1 = l1_fn(fake, real).item()
            mse = mse_fn(fake, real).item()
            psnr = 10 * math.log10(1 / max(mse, 1e-12))
            L1 += l1
            SE_PSNR += psnr
            SS += ssim_fn(fake, real).item()
            fake_np = fake[0].detach().cpu().numpy()
            real_np = real[0].detach().cpu().numpy()
            if metric_seen < metric_num:
                if fid is not None:
                    fid_real.append(fid.features(real))
                    fid_fake.append(fid.features(fake))
                if lpips_fn is not None:
                    lp = lpips_fn(_as_3ch(fake * 2 - 1), _as_3ch(real * 2 - 1))
                    lpips_vals.append(float(lp.item()))
                metric_seen += 1
            if fake_np.shape[0] == 1:
                ssim = float(structural_similarity(real_np[0], fake_np[0], data_range=1.0))
            else:
                ssim = float(structural_similarity(real_np, fake_np, data_range=1.0, channel_axis=0))
            SSIM_REAL += ssim
            corr = float(np.corrcoef(real_np.ravel(), fake_np.ravel())[0, 1])
            if np.isfinite(corr):
                PEARSON += corr
                PEARSON_N += 1
            dice = None
            if direction == "he2dapi":
                dice = 1 - dice_fn(fake, real).item()
                DICE += dice
            if D is not None:
                rp = torch.cat([src01, real], 1)
                fp = torch.cat([src01, fake], 1)
                pr = D(rp)
                pf = D(fp)
                DL += ((bce(pr, torch.ones_like(pr)) + bce(pf, torch.zeros_like(pf))) * 0.5).item()
            row = {
                "index": n,
                "source_file": provenance[n]["source_file"] if provenance else None,
                "group_id": provenance[n]["group_id"] if provenance else None,
                "prediction_sha256": hashlib.sha256(
                    np.ascontiguousarray(fake_np).tobytes()
                ).hexdigest(),
                "L1": l1,
                "PSNR_dB": psnr,
                "SSIM": ssim,
                "Pearson": corr if np.isfinite(corr) else None,
                "Dice_thresh01": dice,
            }
            rows.append(row)
            if per_image_handle:
                per_image_handle.write(json.dumps(row) + "\n")
            n += 1
            if n % 10 == 0:
                gc.collect()
                if per_image_handle:
                    per_image_handle.flush()
                print(f"[EVAL] {direction} {n}/{num}", flush=True)
            del he, dapi, src, src01, real, fake
    gc.collect()
    if n != num:
        raise RuntimeError(f"evaluation incomplete: requested {num} rows, evaluated {n}")
    result = {
        "checkpoint": str(checkpoint_path),
        "checkpoint_sha256": _sha256(checkpoint_path),
        "file_epoch": file_epoch,
        "split": split,
        "direction": direction,
        "resolution": patch_size,
        "n": n,
        "h5": str(h5_path),
        "h5_sha256": _sha256(h5_path),
        "git_revision": _git_revision(),
        "train_G_loss": round(train_gloss, 4),
        "val_L1": round(L1 / n, 4),
        "val_PSNR_dB": round(SE_PSNR / n, 2),
        "val_SSIM": round(SSIM_REAL / n, 4),
        "val_Pearson": round(PEARSON / PEARSON_N, 4) if PEARSON_N else None,
        "val_SSIM_loss": round(SS / n, 4),
        "ssim_backend": "local_gaussian_11_sigma1.5",
        "val_Dice_thresh01": round(DICE / n, 4) if direction == "he2dapi" else None,
        "val_D_loss": round(DL / n, 4) if D is not None else None,
        "val_FID": (round(_frechet_distance(np.concatenate(fid_real),
                                           np.concatenate(fid_fake)), 2)
                    if len(fid_real) >= 2 else None),
        "val_LPIPS": round(float(np.mean(lpips_vals)), 4) if lpips_vals else None,
        "metric_n": metric_seen,
        "per_image_out": str(per_image_out) if per_image_out else None,
        "note": "SSIM/Pearson are per-image skimage/numpy; Dice thresh 0.1; D-loss is null for generator-only checkpoints",
        "evaluated": datetime.now(timezone.utc).isoformat(),
    }
    result.update(identity)
    if provenance:
        result["provenance"] = {
            "root": str(provenance_root),
            "source_groups": len({row["group_id"] for row in provenance}),
            "scope": "sorted source filenames; source prefixes are not verified patient IDs",
        }
    if bootstrap:
        result["bootstrap"] = _cluster_bootstrap(
            rows, bootstrap, bootstrap_seed, bootstrap_group
        )
    return result


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--checkpoint", type=str, required=True)
    ap.add_argument("--split", type=str, default="val")
    ap.add_argument("--num", type=int, default=30)
    ap.add_argument("--save", action="store_true", help="append to docs/metrics_eval.json")
    ap.add_argument("--out", type=str, default=None, help="write a single labeled result JSON to this path")
    ap.add_argument("--label", type=str, default=None, help="experiment label, e.g. panck-ch2-ablation")
    ap.add_argument("--target", type=str, default=None, help="target definition, e.g. 'DAPI ch2' or 'panCK ch0'")
    ap.add_argument("--h5", type=str, default=None, help="override HDF5 path")
    ap.add_argument("--patch-size", type=int, default=512)
    ap.add_argument("--ngf", type=int, default=64)
    ap.add_argument("--data-root", type=str, default="data/raw/hemit")
    ap.add_argument("--direction", type=str, default=None, choices=["he2dapi", "dapi2he"])
    ap.add_argument("--metrics", type=str, default="", help="extra metrics, e.g. fid,lpips")
    ap.add_argument("--metric-num", type=int, default=50, help="images used for FID/LPIPS")
    ap.add_argument("--manifest", type=str, default=None, help="verify model identity, SHA, and patch size")
    ap.add_argument("--provenance-root", type=str, default=None, help="HEMIT extracted root with SPLIT/input and SPLIT/label")
    ap.add_argument("--per-image-out", type=str, default=None, help="write per-image metrics as JSONL")
    ap.add_argument("--bootstrap", type=int, default=0, help="cluster-bootstrap resamples (0 disables)")
    ap.add_argument("--bootstrap-seed", type=int, default=20261102)
    ap.add_argument("--bootstrap-group", choices=["source", "patch"], default="source")
    args = ap.parse_args()
    res = evaluate(args.checkpoint, args.split, args.num, h5_path=args.h5,
                   patch_size=args.patch_size, ngf=args.ngf, data_root=args.data_root,
                   direction=args.direction,
                   metrics=[m for m in args.metrics.split(",") if m],
                   metric_num=args.metric_num, manifest_path=args.manifest,
                   provenance_root=args.provenance_root, per_image_out=args.per_image_out,
                   bootstrap=args.bootstrap, bootstrap_seed=args.bootstrap_seed,
                   bootstrap_group=args.bootstrap_group)
    if args.label:
        res["label"] = args.label
    if args.target:
        res["target"] = args.target
    print(json.dumps(res, indent=2))
    if args.out:
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(res, indent=2) + "\n")
        print(f"[SAVED] {out}")
    elif args.save:
        out = Path("docs/metrics_eval.json")
        hist = []
        if out.exists():
            try:
                hist = json.loads(out.read_text())
            except Exception:
                hist = []
        hist = [h for h in hist if not (h.get("checkpoint") == res["checkpoint"] and h.get("split") == res["split"] and h.get("n") == res["n"])]
        hist.append(res)
        hist.sort(key=lambda h: h.get("file_epoch", 0))
        out.write_text(json.dumps(hist, indent=2))
        print(f"[SAVED] {out} ({len(hist)} entries)")


if __name__ == "__main__":
    main()
