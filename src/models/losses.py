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
