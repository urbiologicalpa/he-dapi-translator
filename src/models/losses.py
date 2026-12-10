"""
losses.py - Composite losses for virtual staining
  - L1, SSIM, DISTS (perceptual, from FLIM paper), GAN, Cycle, NCE (CUT), Nuclei Dice
"""
import torch
import torch.nn as nn
import torch.nn.functional as F

class SSIMLoss(nn.Module):
    """Differentiable structural similarity loss (1 - SSIM).

    DeepSeek 2026-11-04: the previous fallback was an L1/cosine proxy, so the
    ``ssim_weight`` did not apply SSIM at all when kornia was absent. This is a
    local Gaussian-window implementation with no optional dependency; it fails
    closed on non-finite input or images smaller than the window.
    """

    def __init__(self, window_size: int = 11, sigma: float = 1.5,
                 data_range: float = 1.0):
        super().__init__()
        if window_size < 1 or window_size % 2 == 0:
            raise ValueError("window_size must be a positive odd integer")
        if sigma <= 0:
            raise ValueError("sigma must be positive")
        if data_range <= 0:
            raise ValueError("data_range must be positive")
        self.window_size = int(window_size)
        self.sigma = float(sigma)
        self.data_range = float(data_range)
        coords = torch.arange(self.window_size, dtype=torch.float32)
        coords = coords - self.window_size // 2
        gaussian = torch.exp(-(coords ** 2) / (2.0 * self.sigma ** 2))
        gaussian = gaussian / gaussian.sum()
        kernel = torch.outer(gaussian, gaussian)
        self.register_buffer("kernel", kernel.view(1, 1, *kernel.shape))

    def _window(self, tensor: torch.Tensor) -> torch.Tensor:
        channels = tensor.shape[1]
        return self.kernel.to(device=tensor.device, dtype=tensor.dtype).repeat(
            channels, 1, 1, 1
        )

    def forward(self, pred: torch.Tensor, target: torch.Tensor) -> torch.Tensor:
        if pred.shape != target.shape:
            raise ValueError(f"SSIM shape mismatch: {pred.shape} vs {target.shape}")
        if pred.ndim != 4:
            raise ValueError(f"SSIM expects BxCxHxW, got {pred.shape}")
        if pred.shape[-2] < self.window_size or pred.shape[-1] < self.window_size:
            raise ValueError(
                f"SSIM input {pred.shape[-2:]} smaller than window "
                f"{self.window_size}"
            )
        if not torch.isfinite(pred).all() or not torch.isfinite(target).all():
            raise ValueError("SSIM input contains non-finite values")
        pred = pred.float()
        target = target.float()
        kernel = self._window(pred)
        conv = lambda value: F.conv2d(value, kernel, groups=pred.shape[1])
        mu_pred = conv(pred)
        mu_target = conv(target)
        sigma_pred = conv(pred * pred) - mu_pred * mu_pred
        sigma_target = conv(target * target) - mu_target * mu_target
        sigma_cross = conv(pred * target) - mu_pred * mu_target
        sigma_pred = sigma_pred.clamp_min(0)
        sigma_target = sigma_target.clamp_min(0)
        c1 = (0.01 * self.data_range) ** 2
        c2 = (0.03 * self.data_range) ** 2
        numerator = (2 * mu_pred * mu_target + c1) * (2 * sigma_cross + c2)
        denominator = (
            (mu_pred * mu_pred + mu_target * mu_target + c1)
            * (sigma_pred + sigma_target + c2)
        )
        ssim_map = numerator / denominator
        return 1.0 - ssim_map.mean()

class DISTSLoss(nn.Module):
    """
    DISTS loss placeholder - full impl needs VGG features.
    Falls back to LPIPS-like L2 on normalized features if torchvision VGG available.
    From: FLIM->H&E paper (Nature npj Imaging 2024) uses DISTS for texture.
    """
    def __init__(self):
        super().__init__()
        self._vgg = None
        try:
            import torchvision.models as models
            vgg = models.vgg16(weights="DEFAULT").features[:16].eval()
            for p in vgg.parameters(): p.requires_grad=False
            self._vgg = vgg
        except Exception:
            pass

    def forward(self, pred, target):
        # pred/target: BxCxHxW in [-1,1] or [0,1] -> normalize to [0,1]
        pred01 = (pred+1)/2 if pred.min() < 0 else pred
        target01 = (target+1)/2 if target.min() < 0 else target
        if self._vgg is None:
            return F.l1_loss(pred01, target01)
        if next(self._vgg.parameters()).device != pred.device:
            self._vgg.to(pred.device)
        # VGG features
        # Normalize with ImageNet stats
        mean = torch.tensor([0.485,0.456,0.406], device=pred.device).view(1,3,1,1)
        std = torch.tensor([0.229,0.224,0.225], device=pred.device).view(1,3,1,1)
        # Handle grayscale target (1ch) -> repeat to 3ch
        if pred01.shape[1]==1:
            pred01 = pred01.repeat(1,3,1,1)
        if target01.shape[1]==1:
            target01 = target01.repeat(1,3,1,1)
        pred_n = (pred01 - mean) / std
        target_n = (target01 - mean) / std
        f_pred = self._vgg(pred_n)
        f_target = self._vgg(target_n)
        return F.mse_loss(f_pred, f_target)

class NucleiDiceLoss(nn.Module):
    """
    Auxiliary nuclei segmentation loss: threshold DAPI at thresh -> binary mask,
    compute Dice between real vs fake DAPI.

    The prediction mask uses a soft threshold (sigmoid) so the loss is
    differentiable. The previous hard ``> thresh`` mask had zero gradient almost
    everywhere, so ``nuclei_aux_weight`` could not preserve nuclei Dice.
    """
    def __init__(self, thresh=0.1, smooth=1e-5, temperature=0.05, soft=True):
        super().__init__()
        self.thresh = thresh
        self.smooth = smooth
        self.temperature = temperature
        self.soft = soft

    def forward(self, fake_dapi, real_dapi):
        # fake/real: Bx1xHxW in [0,1]
        pred_mask = (torch.sigmoid((fake_dapi - self.thresh) / self.temperature)
                     if self.soft else (fake_dapi > self.thresh).float())
        true_mask = (real_dapi > self.thresh).float()
        intersection = (pred_mask * true_mask).sum(dim=(1,2,3))
        union = pred_mask.sum(dim=(1,2,3)) + true_mask.sum(dim=(1,2,3))
        dice = (2*intersection + self.smooth) / (union + self.smooth)
        return 1 - dice.mean()


class ColorStatsLoss(nn.Module):
    """Match per-channel mean/std so H&E stain colour/contrast is not washed out."""

    def forward(self, pred, target):
        mean_loss = F.l1_loss(pred.mean(dim=(2, 3)), target.mean(dim=(2, 3)))
        std_loss = F.l1_loss(pred.std(dim=(2, 3), unbiased=False),
                             target.std(dim=(2, 3), unbiased=False))
        return mean_loss + std_loss


class GradientLoss(nn.Module):
    """L1 on horizontal/vertical image gradients; discourages blurred outputs."""

    def forward(self, pred, target):
        dx = F.l1_loss(pred[:, :, :, 1:] - pred[:, :, :, :-1],
                       target[:, :, :, 1:] - target[:, :, :, :-1])
        dy = F.l1_loss(pred[:, :, 1:, :] - pred[:, :, :-1, :],
                       target[:, :, 1:, :] - target[:, :, :-1, :])
        return dx + dy


class AuxNucleiHead(nn.Module):
    """Train-only head that predicts nucleus foreground/centre/boundary logits.

    It is applied to the generated DAPI patch and discarded at inference, so the
    shipped generator architecture and checkpoint keys are unchanged. With
    ``separation=True`` a fourth channel predicts the internal interfaces
    between adjacent nuclei for the M2b merge-aware arm.
    """

    def __init__(self, in_ch: int = 1, hidden: int = 16,
                 separation: bool = False):
        super().__init__()
        self.separation = bool(separation)
        self.net = nn.Sequential(
            nn.Conv2d(in_ch, hidden, 3, padding=1), nn.ReLU(inplace=True),
            nn.Conv2d(hidden, hidden, 3, padding=1), nn.ReLU(inplace=True),
            nn.Conv2d(hidden, 4 if self.separation else 3, 1),
        )

    def forward(self, x):
        out = self.net(x)
        if self.separation:
            return out[:, 0:1], out[:, 1:2], out[:, 2:3], out[:, 3:4]
        return out[:, 0:1], out[:, 1:2], out[:, 2:3]


class InstanceNucleiLoss(nn.Module):
    """Instance-aware auxiliary supervision for H&E -> DAPI.

    Foreground and boundary use BCE + soft Dice; the centre heatmap uses a
    positive-weighted focal BCE because it is sparse. Targets come from
    ``datasets.nuclei_aux_targets`` and are detached.
    """

    def __init__(self, fg_weight: float = 1.0, centre_weight: float = 1.0,
                 boundary_weight: float = 0.5, separation_weight: float = 1.0,
                 gamma: float = 2.0, pos_weight: float = 4.0,
                 smooth: float = 1e-5):
        super().__init__()
        self.fg_weight = float(fg_weight)
        self.centre_weight = float(centre_weight)
        self.boundary_weight = float(boundary_weight)
        self.separation_weight = float(separation_weight)
        self.gamma = float(gamma)
        self.pos_weight = float(pos_weight)
        self.smooth = float(smooth)

    def _dice(self, prob: torch.Tensor, target: torch.Tensor) -> torch.Tensor:
        dims = (1, 2, 3)
        intersection = (prob * target).sum(dim=dims)
        union = prob.sum(dim=dims) + target.sum(dim=dims)
        return 1.0 - ((2.0 * intersection + self.smooth) /
                      (union + self.smooth)).mean()

    def _focal_bce(self, logit: torch.Tensor, target: torch.Tensor) -> torch.Tensor:
        bce = F.binary_cross_entropy_with_logits(logit, target, reduction="none")
        prob = torch.sigmoid(logit)
        pt = prob * target + (1.0 - prob) * (1.0 - target)
        focal = (1.0 - pt).clamp_min(0.0) ** self.gamma
        weight = 1.0 + self.pos_weight * target
        return (bce * focal * weight).mean()

    def forward(self, fg_logit, centre_logit, boundary_logit, aux: dict,
                separation_logit=None):
        fg = aux["fg"].float()
        centre = aux["centre"].float()
        boundary = aux["boundary"].float()
        fg_loss = (F.binary_cross_entropy_with_logits(fg_logit, fg) +
                   self._dice(torch.sigmoid(fg_logit), fg))
        centre_loss = self._focal_bce(centre_logit, centre)
        boundary_loss = (F.binary_cross_entropy_with_logits(boundary_logit, boundary) +
                         self._dice(torch.sigmoid(boundary_logit), boundary))
        total = (self.fg_weight * fg_loss +
                 self.centre_weight * centre_loss +
                 self.boundary_weight * boundary_loss)
        if separation_logit is not None and "separation" in aux:
            separation = aux["separation"].float()
            separation_loss = (
                F.binary_cross_entropy_with_logits(separation_logit, separation) +
                self._dice(torch.sigmoid(separation_logit), separation)
            )
            total = total + self.separation_weight * separation_loss
        return total


class ForegroundMassLoss(nn.Module):
    """Differentiable count/density calibration for generated DAPI.

    Matches the soft foreground mass of the prediction to the real-DAPI
    foreground mass per patch. Directly penalises the systematic over-prediction
    seen in M1 without changing the backbone or inference path.
    """

    def __init__(self, thresh: float = 0.1, temperature: float = 0.05,
                 eps: float = 1e-4, mode: str = "symmetric"):
        super().__init__()
        if mode not in {"symmetric", "one_sided"}:
            raise ValueError(f"unknown ForegroundMassLoss mode: {mode}")
        self.thresh = float(thresh)
        self.temperature = float(temperature)
        self.eps = float(eps)
        self.mode = str(mode)

    def forward(self, fake_dapi: torch.Tensor, fg: torch.Tensor) -> torch.Tensor:
        pred = torch.sigmoid((fake_dapi - self.thresh) / self.temperature)
        pred_mass = pred.mean(dim=(1, 2, 3))
        gt_mass = fg.float().mean(dim=(1, 2, 3))
        diff = pred_mass - gt_mass
        if self.mode == "one_sided":
            diff = torch.clamp(diff, min=0.0)
        else:
            diff = diff.abs()
        return (diff / (gt_mass + self.eps)).mean()


class HENucleiPriorLoss(nn.Module):
    """Distill the H&E StarDist nuclei prior into the generated DAPI.

    The forward generator over-predicts nuclei in lower-density regions.  The
    H&E input has a stronger, count-calibrated nuclei prior (StarDist
    ``2D_versatile_he`` at a low threshold).  This loss uses a Tversky index
    with a higher false-positive weight plus a background-suppression term, so
    the generator is pushed to put DAPI signal at H&E nuclei and keep it dark
    elsewhere.  The prior is training-only; inference stays 3-channel H&E -> DAPI.
    """

    def __init__(self, alpha: float = 0.7, beta: float = 0.3,
                 bg_weight: float = 1.0, dilate: int = 5,
                 smooth: float = 1e-5):
        super().__init__()
        self.alpha = float(alpha)
        self.beta = float(beta)
        self.bg_weight = float(bg_weight)
        self.dilate = int(dilate)
        self.smooth = float(smooth)

    def forward(self, pred: torch.Tensor, prior: torch.Tensor) -> torch.Tensor:
        p = pred.clamp(0.0, 1.0)
        m = prior.float()
        if m.dim() == 3:
            m = m.unsqueeze(1)
        dims = (1, 2, 3)
        valid = m.sum(dim=dims) > 0
        if not bool(valid.any()):
            return torch.zeros((), device=p.device, dtype=p.dtype)
        tp = (p * m).sum(dim=dims)
        fp = (p * (1.0 - m)).sum(dim=dims)
        fn = ((1.0 - p) * m).sum(dim=dims)
        tversky = (tp + self.smooth) / (
            tp + self.alpha * fp + self.beta * fn + self.smooth
        )
        tversky_loss = (1.0 - tversky)[valid].mean()
        if self.bg_weight > 0 and self.dilate > 0:
            k = 2 * self.dilate + 1
            dilated = F.max_pool2d(m, kernel_size=k, stride=1, padding=self.dilate)
            bg = (p * (1.0 - dilated)).mean(dim=dims)[valid].mean()
        else:
            bg = torch.zeros((), device=p.device, dtype=p.dtype)
        return tversky_loss + self.bg_weight * bg
