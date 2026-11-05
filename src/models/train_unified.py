"""U-001 bidirectional pilot trainer.

One shared generator, two direction-specific discriminators. Directions are
alternated at the microbatch level and the generator steps once after both have
accumulated the same number of samples.
"""
from __future__ import annotations

import argparse
import gc
import math
import time
from pathlib import Path

import torch
import torch.nn as nn
import yaml
from torch.utils.data import DataLoader

from .datasets import PairedHEMITDataset
from .losses import ColorStatsLoss, GradientLoss, NucleiDiceLoss, SSIMLoss
from .train_paired import PatchGANDiscriminator, _scale_grads, prepare_pair, validate
from .unified import UnifiedUNetGenerator, merge_separate_generators

DIRECTIONS = ("he2dapi", "dapi2he")


def _losses(model_cfg: dict, device: torch.device) -> tuple[dict, dict]:
    loss_cfg = model_cfg.get("loss", {})
    use_nuclei = float(loss_cfg.get("nuclei_aux_weight", 0) or 0) > 0
    use_color = float(loss_cfg.get("color_weight", 0) or 0) > 0
    use_grad = float(loss_cfg.get("grad_weight", 0) or 0) > 0
    fns = {
        "ssim": SSIMLoss(),
        "nuclei": NucleiDiceLoss(
            thresh=float(loss_cfg.get("nuclei_thresh", 0.1)),
            temperature=float(loss_cfg.get("nuclei_temp", 0.05)),
        ) if use_nuclei else None,
        "color": ColorStatsLoss() if use_color else None,
        "grad": GradientLoss() if use_grad else None,
    }
    weights = {k: float(loss_cfg.get(f"{k}_weight", 0) or 0) for k in ("gan", "l1", "ssim", "nuclei", "color", "grad")}
    weights["gan"] = float(loss_cfg.get("gan_weight", 1.0))
    weights["l1"] = float(loss_cfg.get("l1_weight", 100.0))
    weights["ssim"] = float(loss_cfg.get("ssim_weight", 10.0))
    return {k: v for k, v in fns.items() if v is not None and weights.get(k, 0) > 0}, weights


def _adversarial_step(G, D, src, src01, target, direction, optimD, pending, accum):
    fake = G(src, direction)
    real_pair = torch.cat([src01, target], 1)
    fake_pair = torch.cat([src01, fake.detach()], 1)
    pred_real = D(real_pair)
    pred_fake = D(fake_pair)
    bce = nn.BCEWithLogitsLoss()
    loss_D = 0.5 * (bce(pred_real, torch.ones_like(pred_real)) + bce(pred_fake, torch.zeros_like(pred_fake)))
    loss_D.backward()
    pending += 1
    if pending == accum:
        _scale_grads(D, pending)
        optimD.step()
        optimD.zero_grad()
        pending = 0
    return fake, float(loss_D.item()), pending


def train_joint(G, D_he, D_dapi, loader, optimG, opts, device, losses, weights,
                accum=8, max_steps=None):
    G.train()
    D_he.train()
    D_dapi.train()
    optimG.zero_grad()
    for opt in opts.values():
        opt.zero_grad()
    pending_d = {"he2dapi": 0, "dapi2he": 0}
    pending_g = {"he2dapi": 0, "dapi2he": 0}
    sums = {"g": 0.0, "d": 0.0, "gan": 0.0, "l1": 0.0, "ssim": 0.0, "nuclei": 0.0}
    seen = 0

    for step, (batch_f, batch_r) in enumerate(zip(loader, loader)):
        if max_steps is not None and step >= max_steps:
            break
        for direction, batch in (("he2dapi", batch_f), ("dapi2he", batch_r)):
            he = batch["he"].to(device)
            dapi = batch["dapi"].to(device)
            src, src01, target = prepare_pair({"he": he, "dapi": dapi}, direction)
            D = D_he if direction == "he2dapi" else D_dapi
            try:
                fake, d_loss, pending_d[direction] = _adversarial_step(
                    G, D, src, src01, target, direction, opts[direction],
                    pending_d[direction], accum,
                )
                flags = [p.requires_grad for p in D.parameters()]
                for p in D.parameters():
                    p.requires_grad_(False)
                pred = D(torch.cat([src01, fake], 1))
                gan = nn.BCEWithLogitsLoss()(pred, torch.ones_like(pred))
                l1 = nn.L1Loss()(fake, target)
                total = weights["gan"] * gan + weights["l1"] * l1
                parts = {"gan": float(gan.item()), "l1": float(l1.item())}
                if "ssim" in losses:
                    ssim = losses["ssim"](fake, target)
                    total = total + weights["ssim"] * ssim
                    parts["ssim"] = float(ssim.item())
                if "nuclei" in losses:
                    nuclei = losses["nuclei"](fake, target)
                    total = total + weights["nuclei"] * nuclei
                    parts["nuclei"] = float(nuclei.item())
                (0.5 * total).backward()
                pending_g[direction] += 1
                for p, flag in zip(D.parameters(), flags):
                    p.requires_grad_(flag)
                sums["g"] += 0.5 * float(total.item())
                sums["d"] += d_loss
                for key, value in parts.items():
                    sums[key] += value
                seen += 1
            finally:
                del he, dapi, src, src01, target
        if all(pending_g[d] == accum for d in DIRECTIONS):
            _scale_grads(G, accum)
            optimG.step()
            optimG.zero_grad()
            pending_g = {d: 0 for d in DIRECTIONS}
        if (step + 1) % 20 == 0:
            gc.collect()
            print(f"[STEP {step + 1}] g {sums['g'] / max(1, seen):.4f} d {sums['d'] / max(1, seen):.4f}", flush=True)

    for direction in DIRECTIONS:
        if pending_d[direction]:
            D = D_he if direction == "he2dapi" else D_dapi
            _scale_grads(D, pending_d[direction])
            opts[direction].step()
            opts[direction].zero_grad()
        if pending_g[direction]:
            _scale_grads(G, pending_g[direction])
            optimG.step()
            optimG.zero_grad()
    denom = max(1, seen)
    return {k: v / denom for k, v in sums.items()}, seen


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="configs/u001_512_warmstart.yaml")
    ap.add_argument("--seed-forward", default=None)
    ap.add_argument("--seed-reverse", default=None)
    ap.add_argument("--h5", default=None)
    ap.add_argument("--val-h5", default=None)
    ap.add_argument("--checkpoint-dir", default=None)
    ap.add_argument("--epochs", type=int, default=None)
    ap.add_argument("--max-steps", type=int, default=None)
    ap.add_argument("--batch-size", type=int, default=None)
    ap.add_argument("--grad-accum", type=int, default=None)
    ap.add_argument("--dummy", action="store_true")
    ap.add_argument("--eval-initial", action="store_true")
    args = ap.parse_args()

    cfg = yaml.safe_load(Path(args.config).read_text()) if Path(args.config).exists() else {}
    data_cfg = cfg.get("data", {})
    train_cfg = cfg.get("training", {})
    model_cfg = cfg.get("model", {})
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    patch = 64 if args.dummy else int(data_cfg.get("patch_size", 512))
    h5 = args.h5 or data_cfg.get("processed", "data/processed/hemit_train_1024.h5")
    val_h5 = args.val_h5 or train_cfg.get("val_h5", "data/processed/hemit_val_1024.h5")
    ckpt_dir = Path(args.checkpoint_dir or train_cfg.get("checkpoint_dir", "resources/models/checkpoints/u001"))
    ckpt_dir.mkdir(parents=True, exist_ok=True)
    epochs = 1 if args.dummy else int(args.epochs or train_cfg.get("epochs", 2))
    batch_size = args.batch_size or (1 if args.dummy else int(train_cfg.get("batch_size", 2)))
    accum = args.grad_accum or int(train_cfg.get("grad_accum", 4))
    val_num = int(train_cfg.get("val_num", 50))
    indices = range(4) if args.dummy else None

    if args.dummy:
        train_ds = PairedHEMITDataset(h5_path="", patch_size=patch, augment=False, indices=indices)
        val_ds = None
    else:
        train_ds = PairedHEMITDataset(
            h5_path=h5, patch_size=patch, augment=bool(data_cfg.get("augment", False)),
            indices=indices, max_cache_mb=int(train_cfg.get("max_cache_mb", 16)),
        )
        val_ds = PairedHEMITDataset(
            h5_path=val_h5, patch_size=patch, augment=False, indices=range(val_num),
            max_cache_mb=4,
        )
    train_loader = DataLoader(train_ds, batch_size=batch_size, shuffle=True, num_workers=0 if args.dummy else int(train_cfg.get("num_workers", 2)))
    val_loader = DataLoader(val_ds, batch_size=1, shuffle=False, num_workers=0) if val_ds else None

    if args.seed_forward and args.seed_reverse:
        fwd = torch.load(args.seed_forward, map_location="cpu")
        rev = torch.load(args.seed_reverse, map_location="cpu")
        G = merge_separate_generators(fwd, rev)
        print(f"[U001] warm start forward={args.seed_forward} reverse={args.seed_reverse}")
    else:
        G = UnifiedUNetGenerator()
    G = G.to(device)
    print(f"[U001] generator params {G.parameter_count():,} device {device}")
    D_he = PatchGANDiscriminator(in_ch=4).to(device)
    D_dapi = PatchGANDiscriminator(in_ch=4).to(device)
    lr = float(train_cfg.get("lr", 3e-5))
    optimG = torch.optim.Adam(G.parameters(), lr=lr, betas=(0.5, 0.999))
    opts = {
        "he2dapi": torch.optim.Adam(D_he.parameters(), lr=lr, betas=(0.5, 0.999)),
        "dapi2he": torch.optim.Adam(D_dapi.parameters(), lr=lr, betas=(0.5, 0.999)),
    }
    losses, weights = _losses(model_cfg, device)
    print(f"[U001] losses {sorted(losses)} weights {weights}")

    initial_metrics = None
    if args.eval_initial and val_loader is not None:
        initial_metrics = {
            "he2dapi": validate(G, val_loader, device, "he2dapi", include_dice=True),
            "dapi2he": validate(G, val_loader, device, "dapi2he"),
        }
        print(f"[INIT VAL] fwd {initial_metrics['he2dapi']} | rev {initial_metrics['dapi2he']}", flush=True)

    best_combined = float("inf")
    for epoch in range(epochs):
        started = time.time()
        summary, seen = train_joint(
            G, D_he, D_dapi, train_loader, optimG, opts, device, losses, weights,
            accum=accum, max_steps=args.max_steps,
        )
        metrics = {}
        if val_loader is not None:
            metrics["he2dapi"] = validate(G, val_loader, device, "he2dapi", include_dice=True)
            metrics["dapi2he"] = validate(G, val_loader, device, "dapi2he")
            combined = 0.5 * (metrics["he2dapi"]["score"] + metrics["dapi2he"]["score"])
            metrics["combined_score"] = combined
            print(f"[VAL] ep {epoch + 1} fwd L1 {metrics['he2dapi']['l1']:.4f} "
                  f"SSIM {metrics['he2dapi']['ssim']:.4f} Dice {metrics['he2dapi'].get('dice', float('nan')):.4f} | "
                  f"rev L1 {metrics['dapi2he']['l1']:.4f} SSIM {metrics['dapi2he']['ssim']:.4f} | "
                  f"combined {combined:.4f}", flush=True)
            if combined < best_combined:
                best_combined = combined
        ckpt = {
            "epoch": epoch,
            "model_type": "u001",
            "G": G.state_dict(),
            "D": D_he.state_dict(),
            "D_he": D_he.state_dict(),
            "D_dapi": D_dapi.state_dict(),
            "optimG": optimG.state_dict(),
            "optimD_he": opts["he2dapi"].state_dict(),
            "optimD_dapi": opts["dapi2he"].state_dict(),
            "loss": summary["g"],
            "loss_detail": summary,
            "val": metrics,
            "initial_val": initial_metrics,
            "val_score": metrics.get("combined_score"),
            "config": cfg,
            "seeds": {"forward": args.seed_forward, "reverse": args.seed_reverse},
        }
        torch.save(ckpt, ckpt_dir / f"checkpoint_epoch{epoch + 1}.pt")
        torch.save(ckpt, ckpt_dir / "checkpoint_last.pt")
        if metrics.get("combined_score", float("inf")) <= best_combined:
            torch.save(ckpt, ckpt_dir / "checkpoint_best.pt")
            torch.save(G.state_dict(), ckpt_dir / "generator_best.pt")
        torch.save(G.state_dict(), ckpt_dir / "generator_last.pt")
        print(f"[EPOCH {epoch + 1}/{epochs}] {time.time() - started:.1f}s seen {seen} "
              f"g {summary['g']:.4f} d {summary['d']:.4f} -> {ckpt_dir}", flush=True)


if __name__ == "__main__":
    main()
