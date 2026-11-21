"""
datasets.py - PyTorch Datasets for paired (HEMIT) and unpaired (MHIST + DAPI) training
Supports:
  - PAIRED: HEMIT 1024->512 central crop, HDF5 or directory
  - UNPAIRED: separate HE and DAPI folders
  - Stain norm + augmentation (albumentations)
"""
from pathlib import Path
import numpy as np
try:
    import torch
    from torch.utils.data import Dataset
except ImportError:
    torch = None
    Dataset = object  # fallback stub for import-only testing

try:
    from PIL import Image
except ImportError:
    Image = None
try:
    import h5py
except ImportError:
    h5py = None

try:
    from scipy import ndimage as ndi
    from skimage.feature import peak_local_max
    from skimage.filters import threshold_otsu
    from skimage.segmentation import watershed
except ImportError:
    ndi = None
    peak_local_max = None
    threshold_otsu = None
    watershed = None


def nuclei_aux_targets(dapi, centre_sigma: float = 2.5,
                       peak_min_distance: int = 3,
                       fg_thresh: float | None = None,
                       return_separation: bool = False):
    """Build training-only nucleus targets from a real DAPI patch.

    Returns ``(foreground, centre_heatmap, boundary)`` as float32 arrays in
    ``[0, 1]`` with the same HxW shape as the input. The centre map is a Gaussian
    at each distance-transform peak (so merged nuclei can yield >1 centre); the
    boundary is a 1px morphological ring dilated by one pixel.

    When ``return_separation`` is true, a fourth array marks the **internal
    interfaces between adjacent watershed instances** (not the outer contour).
    This is the merge-aware target used by the M2b separation arm. These targets
    are used only by the auxiliary training head and are never required at
    inference.
    """
    if ndi is None or peak_local_max is None:
        raise RuntimeError("scipy/skimage are required for aux targets")
    arr = np.asarray(dapi)
    if arr.ndim == 3:
        arr = arr[..., 0]
    arr = arr.astype(np.float32)
    if arr.max() > 1.0:
        arr = arr / 255.0
    if fg_thresh is None:
        try:
            thr = float(threshold_otsu(arr))
        except Exception:
            thr = float(arr.mean() + arr.std())
        if not np.isfinite(thr) or thr <= 0:
            thr = float(arr.mean() + 0.5 * arr.std())
    else:
        thr = float(fg_thresh)
    fg = arr > thr
    if fg.any():
        fg = ndi.binary_opening(fg, structure=np.ones((2, 2), dtype=bool))
    dist = ndi.distance_transform_edt(fg) if fg.any() else np.zeros_like(arr)

    centre = np.zeros_like(arr, dtype=np.float32)
    if fg.any():
        try:
            peaks = peak_local_max(
                dist,
                min_distance=max(1, int(peak_min_distance)),
                threshold_abs=1.0,
                exclude_border=False,
            )
        except Exception:
            peaks = np.empty((0, 2), dtype=int)
        sigma = max(0.5, float(centre_sigma))
        radius = max(1, int(round(3 * sigma)))
        yy, xx = np.mgrid[-radius:radius + 1, -radius:radius + 1]
        gaussian = np.exp(-(xx ** 2 + yy ** 2) / (2 * sigma ** 2)).astype(np.float32)
        for y, x in peaks:
            y0 = max(0, int(y) - radius)
            y1 = min(arr.shape[0], int(y) + radius + 1)
            x0 = max(0, int(x) - radius)
            x1 = min(arr.shape[1], int(x) + radius + 1)
            gy0 = y0 - (int(y) - radius)
            gx0 = x0 - (int(x) - radius)
            centre[y0:y1, x0:x1] = np.maximum(
                centre[y0:y1, x0:x1],
                gaussian[gy0:gy0 + (y1 - y0), gx0:gx0 + (x1 - x0)],
            )

    boundary = np.zeros_like(arr, dtype=np.float32)
    if fg.any():
        eroded = ndi.binary_erosion(fg, iterations=1)
        boundary = ndi.binary_dilation(fg & ~eroded, iterations=1).astype(np.float32)

    if not return_separation:
        return fg.astype(np.float32), centre, boundary

    separation = np.zeros_like(arr, dtype=np.float32)
    if fg.any() and peaks.size and watershed is not None:
        markers = np.zeros(arr.shape, dtype=np.int32)
        for label_id, (y, x) in enumerate(peaks, start=1):
            markers[int(y), int(x)] = label_id
        labels = watershed(-dist, markers, mask=fg)
        internal = np.zeros(arr.shape, dtype=bool)
        internal[:, :-1] |= ((labels[:, :-1] > 0) & (labels[:, 1:] > 0) &
                             (labels[:, :-1] != labels[:, 1:]))
        internal[:, 1:] |= ((labels[:, 1:] > 0) & (labels[:, :-1] > 0) &
                            (labels[:, 1:] != labels[:, :-1]))
        internal[:-1, :] |= ((labels[:-1, :] > 0) & (labels[1:, :] > 0) &
                             (labels[:-1, :] != labels[1:, :]))
        internal[1:, :] |= ((labels[1:, :] > 0) & (labels[:-1, :] > 0) &
                            (labels[1:, :] != labels[:-1, :]))
        if internal.any():
            separation = ndi.binary_dilation(internal, iterations=1).astype(np.float32)
    return fg.astype(np.float32), centre, boundary, separation


class PairedHEMITDataset(Dataset):
    """
    Paired H&E <-> DAPI dataset. OPTIMIZED for 3.7GB RAM CPU box.
    - Lazy HDF5 per-worker (not shared), SWMR, no preload
    - LRU: re-open on fork, close on del, avoid fd leak
    - Chunk cache 4MB (not default 1MB) to amortize H5 lzf decompress
    - Supports subsampling via indices attr for low-RAM debug
    Sources: HDF5 (from prepare_patches.py) or directory with paired files.
    Returns: dict {he: Tensor CxHxW float [-1,1], dapi: Tensor 1xHxW float [0,1], name}
    With ``he_nuclei_as_input`` the HE tensor is 4xHxW (RGB + prior, prior in [-1,1]).
    """
    def __init__(self, h5_path: str = None, root_dir: str = None, split: str = "train",
                 patch_size: int = 512, stain_norm: str = "none", augment: bool = True,
                 augmentation: dict = None, max_cache_mb: int = 4, indices=None,
                 aux_targets: bool = False, aux_centre_sigma: float = 2.5,
                 aux_peak_min_distance: int = 3, aux_fg_thresh: float | None = None,
                 aux_separation: bool = False,
                 he_nuclei_h5: str | None = None,
                 he_nuclei_as_input: bool = False,
                 source_extra_channels: list[int] | None = None,
                 source_extra_shift: int = 0):
        self.patch_size = patch_size
        self.augment = augment
        self.augmentation = augmentation or {}
        self.stain_norm = stain_norm
        self.aux_targets = bool(aux_targets)
        self.aux_centre_sigma = float(aux_centre_sigma)
        self.aux_peak_min_distance = int(aux_peak_min_distance)
        self.aux_fg_thresh = aux_fg_thresh
        self.aux_separation = bool(aux_separation)
        self.h5_path = h5_path
        self.he_nuclei_h5 = he_nuclei_h5
        self.he_nuclei_as_input = bool(he_nuclei_as_input)
        self.source_extra_channels = (
            [int(c) for c in source_extra_channels]
            if source_extra_channels else None
        )
        self.source_extra_shift = int(source_extra_shift or 0)
        self._h5_total = None
        self.root_dir = Path(root_dir) if root_dir else None
        self._h5 = None
        self._h5_path = None
        self._he_nuclei_h5 = None
        self._he_nuclei_path = he_nuclei_h5
        self._files = []  # fallback
        self._normalizer = None
        self.max_cache_mb = max_cache_mb
        self.indices = indices  # optional subset for low-RAM smoke
        if stain_norm != "none":
            try:
                from src.utils.stain_norm import get_normalizer
                # Fit on first example if needed - lazy
                self._normalizer_name = stain_norm
            except Exception:
                self._normalizer_name = None

        if h5_path and Path(h5_path).exists():
            self._h5_path = h5_path
            if h5py:
                # use SWMR + chunk cache + no single-writer lock, safe for num_workers>0
                with h5py.File(h5_path,"r", libver="latest", swmr=True, rdcc_nbytes=max_cache_mb*1024*1024, rdcc_nslots=10007) as f:
                    n_total = f["he"].shape[0]
                    self._h5_total = int(n_total)
                    self.n = len(indices) if indices is not None else n_total
                    # verify patch_size matches file
                    file_patch = f.attrs.get("patch_size", patch_size)
                    if file_patch != patch_size:
                        print(f"[WARN] Requested patch {patch_size} != file patch {file_patch}, will center-crop/resize on load. Prefer matching config.")
            else:
                # npz fallback
                data = np.load(h5_path)
                self.n = len(data)
        elif root_dir and Path(root_dir).exists():
            # Scan for PNGs
            self._files = list(Path(root_dir).rglob("*.png"))
            self.n = len(self._files)
            if self.n==0:
                # Use examples as dummy
                self._files = list(Path("data/examples").glob("*.png"))
                self.n = max(1, len(self._files))
            if indices is not None:
                self._files = [self._files[i % len(self._files)] for i in indices]
                self.n = len(self._files)
        else:
            print(f"[WARN] Paired dataset not found: h5={h5_path}, root={root_dir}. Using synthetic dummy.")
            # Honor a requested subset (e.g. --dummy indices=range(4)); __getitem__
            # maps through self.indices, so __len__ must match its size.
            self.n = len(indices) if indices is not None else 8
            self._h5_path = None
            self._files = []

        self._validate_he_nuclei_input()

        # Augmentation pipeline (optional, needs albumentations)
        self._alb = None
        if augment:
            try:
                import albumentations as A
                aug = self.augmentation
                transforms = []
                if aug.get("hflip", 0.5) > 0:
                    transforms.append(A.HorizontalFlip(p=aug.get("hflip", 0.5)))
                if aug.get("vflip", 0.5) > 0:
                    transforms.append(A.VerticalFlip(p=aug.get("vflip", 0.5)))
                if aug.get("rotate90", 0.3) > 0:
                    transforms.append(A.RandomRotate90(p=aug.get("rotate90", 0.3)))
                jitter = aug.get("color_jitter")
                if jitter:
                    params = dict(jitter) if isinstance(jitter, dict) else {}
                    transforms.append(A.ColorJitter(**params, p=aug.get("color_jitter_p", 0.3)))
                affine = aug.get("affine")
                if affine:
                    params = dict(affine) if isinstance(affine, dict) else {}
                    transforms.append(A.Affine(**params, p=aug.get("affine_p", 0.3)))
                targets = {"he_nuclei": "mask"}
                for i in range(len(self.source_extra_channels or [])):
                    targets[f"source_extra_{i}"] = "mask"
                self._alb = A.Compose(
                    transforms, additional_targets=targets
                ) if transforms else None
            except ImportError:
                self._alb = None

    def _validate_he_nuclei_input(self):
        """Fail closed when the prior is requested as an input but cannot be used."""
        if not self.he_nuclei_as_input:
            return
        if not self._he_nuclei_path:
            raise RuntimeError("he_nuclei_as_input requires he_nuclei_h5")
        if not Path(self._he_nuclei_path).exists():
            raise RuntimeError(
                f"he_nuclei_as_input requested but prior H5 is missing: "
                f"{self._he_nuclei_path}"
            )
        if self._h5_path is None or not h5py:
            raise RuntimeError(
                "he_nuclei_as_input requires paired HDF5 data (not directory "
                "or synthetic fallback)"
            )
        with h5py.File(self._he_nuclei_path, "r") as prior:
            if "he_nuclei" not in prior:
                raise RuntimeError(
                    f"he_nuclei_as_input requested but {self._he_nuclei_path} "
                    "has no 'he_nuclei' dataset"
                )
            prior_rows = int(prior["he_nuclei"].shape[0])
        if self._h5_total is None or prior_rows != int(self._h5_total):
            raise RuntimeError(
                "he_nuclei row mismatch: prior has "
                f"{prior_rows} rows, paired H5 has {self._h5_total}"
            )

    def _get_h5(self):
        """Lazy per-worker open, handles fork. Call inside __getitem__."""
        if self._h5 is None and self._h5_path and h5py:
            try:
                self._h5 = h5py.File(self._h5_path, "r", libver="latest", swmr=True, rdcc_nbytes=self.max_cache_mb*1024*1024, rdcc_nslots=10007)
            except Exception:
                # fallback no swmr
                self._h5 = h5py.File(self._h5_path, "r")
        return self._h5

    def _get_he_nuclei_h5(self):
        if (self._he_nuclei_h5 is None and self._he_nuclei_path
                and h5py and Path(self._he_nuclei_path).exists()):
            self._he_nuclei_h5 = h5py.File(
                self._he_nuclei_path, "r", libver="latest", swmr=True,
                rdcc_nbytes=self.max_cache_mb*1024*1024, rdcc_nslots=10007,
            )
        return self._he_nuclei_h5

    def __del__(self):
        try:
            if self._h5 is not None:
                self._h5.close()
            if self._he_nuclei_h5 is not None:
                self._he_nuclei_h5.close()
        except Exception:
            pass

    def __len__(self): return self.n

    def __getitem__(self, idx):
        # map subset indices
        real_idx = self.indices[idx] if self.indices is not None else idx
        extras = []
        crop_box = None
        he_source_shape = None
        # Load HE/DAPI as uint8 HWC
        if self._h5_path and Path(self._h5_path).exists() and h5py:
            h5f = self._get_h5()
            he = h5f["he"][real_idx]  # HxWx3 uint8
            he_source_shape = tuple(he.shape[:2])
            # HEMIT raw RGB storage: ch0=panCK (red), ch1=CD3 (green),
            # ch2=DAPI (blue). Prefer mihc[...,2] over the stored `dapi`
            # cache, because pre-audit 1024 H5 files cached the wrong ch0.
            mihc = None
            if "mihc" in h5f:
                mihc = h5f["mihc"][real_idx]
                dapi = mihc[...,2] if mihc.ndim==3 else mihc
            elif "dapi" in h5f:
                dapi = h5f["dapi"][real_idx]  # HxW or HxWx3 (ch2 in legacy 512)
            else:
                dapi = h5f["he"][real_idx][...,0]  # fallback
            if dapi.ndim==3:
                dapi = dapi[...,0]  # take first channel
            extras = []
            if self.source_extra_channels:
                if mihc is None or mihc.ndim != 3:
                    raise RuntimeError(
                        "source_extra_channels requires an H5 'mihc' dataset "
                        f"with shape HxWxC (got {None if mihc is None else mihc.shape})"
                    )
                if self.source_extra_shift:
                    total = self._h5_total or mihc.shape[0]
                    src_idx = (real_idx + self.source_extra_shift) % total
                    extra_src = h5f["mihc"][src_idx]
                else:
                    extra_src = mihc
                for ch in self.source_extra_channels:
                    extras.append(extra_src[..., ch])
            if he.shape[0] != self.patch_size or he.shape[1] != self.patch_size:
                h, w = he.shape[:2]
                if h >= self.patch_size and w >= self.patch_size:
                    y0 = (h - self.patch_size) // 2
                    x0 = (w - self.patch_size) // 2
                    crop_box = (y0, x0)
                    he = he[y0:y0+self.patch_size, x0:x0+self.patch_size]
                    dapi = dapi[y0:y0+self.patch_size, x0:x0+self.patch_size]
                    extras = [e[y0:y0+self.patch_size, x0:x0+self.patch_size]
                              for e in extras]
                elif Image is not None:
                    size = (self.patch_size, self.patch_size)
                    he = np.array(Image.fromarray(he).resize(size))
                    dapi = np.array(Image.fromarray(dapi).resize(size))
                    extras = [np.array(Image.fromarray(e).resize(size))
                              for e in extras]
        elif self._files:
            # Directory mode: heuristic pairing or single file
            p = self._files[idx % len(self._files)]
            he = np.array(Image.open(p).convert("RGB"))
            # Try find corresponding DAPI in examples
            dapi_p = Path("data/examples/dapi_example.png")
            if dapi_p.exists():
                dapi = np.array(Image.open(dapi_p).convert("L"))
            else:
                dapi = np.zeros((he.shape[0], he.shape[1]), dtype=np.uint8)
            # Resize to patch_size
            if he.shape[0]!=self.patch_size:
                he = np.array(Image.fromarray(he).resize((self.patch_size,self.patch_size)))
                dapi = np.array(Image.fromarray(dapi).resize((self.patch_size,self.patch_size)))
        else:
            # Synthetic
            rng = np.random.default_rng(idx)
            he = rng.integers(0,255,(self.patch_size,self.patch_size,3),dtype=np.uint8)
            dapi = rng.integers(0,255,(self.patch_size,self.patch_size),dtype=np.uint8)

        if self.source_extra_channels and not extras:
            raise RuntimeError(
                "source_extra_channels requested but no 'mihc' channels were "
                "loaded; refusing to train on a silently missing input channel"
            )

        # Optional H&E-nuclei prior (precomputed at the same center crop).
        he_nuclei = None
        if self._he_nuclei_path:
            h5n = self._get_he_nuclei_h5()
            if h5n is not None and "he_nuclei" in h5n:
                he_nuclei = h5n["he_nuclei"][real_idx]
                if he_nuclei.ndim == 3:
                    he_nuclei = he_nuclei[..., 0]
                if self.he_nuclei_as_input:
                    if (he_nuclei.shape[0] != self.patch_size
                            or he_nuclei.shape[1] != self.patch_size):
                        if (crop_box is not None and he_source_shape is not None
                                and tuple(he_nuclei.shape[:2]) == he_source_shape):
                            y0, x0 = crop_box
                            he_nuclei = he_nuclei[
                                y0:y0+self.patch_size, x0:x0+self.patch_size]
                        else:
                            raise RuntimeError(
                                "he_nuclei_as_input shape mismatch: prior "
                                f"{tuple(he_nuclei.shape[:2])} cannot be aligned "
                                f"to {self.patch_size}px source {he_source_shape}"
                            )
                elif he_nuclei.shape[0] != self.patch_size or he_nuclei.shape[1] != self.patch_size:
                    h, w = he_nuclei.shape[:2]
                    if h >= self.patch_size and w >= self.patch_size:
                        y0 = (h - self.patch_size) // 2
                        x0 = (w - self.patch_size) // 2
                        he_nuclei = he_nuclei[y0:y0+self.patch_size, x0:x0+self.patch_size]
                    elif Image is not None:
                        he_nuclei = np.array(Image.fromarray(he_nuclei).resize(
                            (self.patch_size, self.patch_size)))
                he_nuclei = he_nuclei.astype(np.float32)
                if he_nuclei.max() > 1.0:
                    he_nuclei = he_nuclei / 255.0
                if self.he_nuclei_as_input and (
                        he_nuclei.shape[0] != self.patch_size
                        or he_nuclei.shape[1] != self.patch_size):
                    raise RuntimeError(
                        "he_nuclei_as_input prior shape mismatch after crop: "
                        f"{tuple(he_nuclei.shape[:2])} != "
                        f"({self.patch_size}, {self.patch_size})"
                    )

        if self.he_nuclei_as_input and he_nuclei is None:
            raise RuntimeError(
                "he_nuclei_as_input requested but no prior was loaded; "
                "refusing to silently substitute zeros"
            )

        # Stain norm (HE only)
        if self._normalizer is not None:
            try:
                he = self._normalizer.transform(he)
            except Exception:
                pass

        # Augment (apply same transform to HE, DAPI, and optional nuclei prior)
        if self._alb and he.shape[:2]==dapi.shape[:2]:
            try:
                # albumentations needs paired transform: use same for both
                kwargs = {"image": he, "mask": dapi}
                if he_nuclei is not None:
                    kwargs["he_nuclei"] = he_nuclei
                for i, extra in enumerate(extras):
                    kwargs[f"source_extra_{i}"] = extra
                transformed = self._alb(**kwargs)
                he = transformed["image"]
                dapi = transformed["mask"]
                if he_nuclei is not None:
                    he_nuclei = transformed["he_nuclei"]
                extras = [transformed[f"source_extra_{i}"]
                          for i in range(len(extras))]
            except Exception:
                pass

        if self.he_nuclei_as_input and he_nuclei.shape[:2] != he.shape[:2]:
            raise RuntimeError(
                "he_nuclei_as_input shape mismatch after augmentation: "
                f"prior {tuple(he_nuclei.shape[:2])} != HE {tuple(he.shape[:2])}"
            )

        # Training-only instance targets (forward direction). Never required at
        # inference; kept in the batch so the aux head can consume them.
        aux = {}
        if self.aux_targets:
            targets = nuclei_aux_targets(
                dapi,
                centre_sigma=self.aux_centre_sigma,
                peak_min_distance=self.aux_peak_min_distance,
                fg_thresh=self.aux_fg_thresh,
                return_separation=self.aux_separation,
            )
            fg, centre, boundary = targets[:3]
            aux = {"fg": fg, "centre": centre, "boundary": boundary}
            if self.aux_separation:
                aux["separation"] = targets[3]

        # To tensor: HE [-1,1], DAPI [0,1]
        if torch is None:
            # Return numpy arrays if torch not installed (for lightweight testing)
            he_out = (
                np.concatenate([he, he_nuclei[..., None]], axis=2)
                if self.he_nuclei_as_input else he
            )
            out = {"he": he_out, "dapi": dapi, "name": f"pair_{idx}"}
            out.update(aux)
            if he_nuclei is not None:
                out["he_nuclei"] = he_nuclei
            if extras:
                out["source_extra"] = np.stack(extras, axis=0)
            return out
        he_rgb = torch.from_numpy(np.ascontiguousarray(he)).permute(2,0,1).float() / 127.5 - 1.0
        if self.he_nuclei_as_input:
            prior_in = (torch.from_numpy(np.ascontiguousarray(he_nuclei))
                        .unsqueeze(0).float() * 2.0 - 1.0)
            he_t = torch.cat([he_rgb, prior_in], dim=0)  # 4xHxW
        else:
            he_t = he_rgb  # 3xHxW
        dapi_t = torch.from_numpy(dapi).unsqueeze(0).float() / 255.0  # 1xHxW
        out = {"he": he_t, "dapi": dapi_t, "name": f"pair_{idx}"}
        for key, value in aux.items():
            out[key] = torch.from_numpy(value).unsqueeze(0).float()
        if he_nuclei is not None:
            out["he_nuclei"] = torch.from_numpy(he_nuclei).unsqueeze(0).float()
        if extras:
            out["source_extra"] = torch.from_numpy(
                np.stack(extras, axis=0)
            ).float() / 255.0
        return out


class UnpairedDataset(Dataset):
    """
    Unpaired dataset: separate HE and DAPI domains. OPTIMIZED for low RAM: file list only, no image preload, LRU open.
    Returns: dict {he: Tensor, dapi: Tensor} randomly sampled from each domain.
    For CUT/CycleGAN: X = DAPI, Y = HE
    """
    def __init__(self, he_root: str, dapi_root: str, patch_size: int = 256, augment: bool = True,
                 cache_size: int = 32, he_h5: str | None = None, dapi_h5: str | None = None):
        self.he_root = Path(he_root) if he_root else Path("data/raw/mhist")
        self.dapi_root = Path(dapi_root) if dapi_root else Path("data/raw/hemit/dapi")
        self.patch_size = patch_size
        self.augment = augment
        self.cache_size = cache_size
        self._he_cache = {}  # lru for decoded images if reused (not in random mode much)
        self._dapi_cache = {}

        # An explicitly supplied H5 is authoritative: do NOT also glob the root
        # or fall back to data/examples. Otherwise a config that says "H5-only"
        # silently mixes in example/other-split images (and HEMIT labels).
        self._he_h5 = str(he_h5) if he_h5 and Path(he_h5).exists() else None
        self._dapi_h5 = str(dapi_h5) if dapi_h5 and Path(dapi_h5).exists() else None
        if self._he_h5:
            print(f"[Unpaired] HE source HDF5 {self._he_h5}")
        if self._dapi_h5:
            print(f"[Unpaired] DAPI source HDF5 {self._dapi_h5}")

        if self._he_h5:
            self.he_files = []
        else:
            self.he_files = list(self.he_root.rglob("*.png")) + list(self.he_root.rglob("*.jpg")) + list(self.he_root.rglob("*.tif*")) if self.he_root.exists() else []
        if self._dapi_h5:
            self.dapi_files = []
        else:
            self.dapi_files = list(self.dapi_root.rglob("*.png")) + list(self.dapi_root.rglob("*.jpg")) + list(self.dapi_root.rglob("*.tif*")) if self.dapi_root.exists() else []

        if self._dapi_h5 is None and not self.dapi_files:
            # try HDF5 DAPI source (hemit_*.h5)
            for cand in [Path("data/processed/hemit_train_512.h5"), Path("data/processed/maxpmx_train_512.h5")]:
                if cand.exists():
                    self._dapi_h5 = str(cand)
                    print(f"[Unpaired] DAPI fallback to HDF5 {cand} (no pngs in {self.dapi_root})")
                    break
        if self._he_h5 is None and not self.he_files:
            self.he_files = list(Path("data/examples").glob("he_*.png"))
        if self._dapi_h5 is None and not self.dapi_files:
            self.dapi_files = list(Path("data/examples").glob("dapi_*.png"))
        # also support H5 for HE (mhist_*.h5) if there are only a few PNGs
        if self._he_h5 is None and len(self.he_files) < 10:
            for cand in [Path("data/processed/mhist_512.h5"), Path("data/processed/mhist_256.h5")]:
                if cand.exists():
                    self._he_h5 = str(cand)
                    print(f"[Unpaired] HE fallback to HDF5 {cand}")
                    break
        # Keep only real paths. The old ``[None]*8`` sentinel made the 50/50
        # H5-vs-files branch fall through to random noise on 50% of samples
        # whenever the Kaggle bundle had no data/examples PNGs.
        self._he_real_files = [str(p) for p in self.he_files if p]
        self._dapi_real_files = [str(p) for p in self.dapi_files if p]
        self._he_synthetic = not self._he_real_files and not self._he_h5
        self._dapi_synthetic = not self._dapi_real_files and not self._dapi_h5
        self._he_n = self._h5_length(self._he_h5, "he")
        self._dapi_n = self._h5_length(self._dapi_h5, "dapi")
        print(f"[Unpaired] HE: {len(self._he_real_files)} files {(' + H5 '+self._he_h5) if self._he_h5 else ''}, DAPI: {len(self._dapi_real_files)} files {(' + H5 '+self._dapi_h5) if self._dapi_h5 else ''} (low-RAM: no preload)")
        if self._he_synthetic:
            print("[Unpaired] WARNING HE domain has no files/H5 -> synthetic noise")
        if self._dapi_synthetic:
            print("[Unpaired] WARNING DAPI domain has no files/H5 -> synthetic noise")
        self._he_h5_handle = None
        self._dapi_h5_handle = None

    @staticmethod
    def _h5_length(path, key):
        if not path or h5py is None:
            return 0
        try:
            with h5py.File(path, "r") as f:
                return int(f[key].shape[0]) if key in f else int(f["he"].shape[0])
        except Exception:
            return 0

    def __len__(self):
        n = max(len(self._he_real_files), len(self._dapi_real_files), self._he_n, self._dapi_n)
        if n == 0 and (self._he_synthetic or self._dapi_synthetic):
            return 8  # dummy/smoke fallback when no real source exists at all
        return n

    def _fit_patch(self, arr):
        """Random/center crop native patches; resize only as a last resort.

        The paired baseline center-crops 1024 -> 256. Resizing the full WSI
        patch instead changes the object scale and confounds the comparison.
        """
        h, w = arr.shape[:2]
        p = self.patch_size
        if h == p and w == p:
            return arr
        if h >= p and w >= p:
            if self.augment:
                y = np.random.randint(0, h - p + 1)
                x = np.random.randint(0, w - p + 1)
            else:
                y = (h - p) // 2
                x = (w - p) // 2
            return arr[y:y + p, x:x + p]
        return np.array(Image.fromarray(arr).resize((p, p)))

    def _get_he_h5(self):
        if self._he_h5 and self._he_h5_handle is None and h5py:
            self._he_h5_handle = h5py.File(self._he_h5, "r", libver="latest", swmr=True, rdcc_nbytes=4*1024*1024)
        return self._he_h5_handle
    def _get_dapi_h5(self):
        if self._dapi_h5 and self._dapi_h5_handle is None and h5py:
            self._dapi_h5_handle = h5py.File(self._dapi_h5, "r", libver="latest", swmr=True, rdcc_nbytes=4*1024*1024)
        return self._dapi_h5_handle
    def _close_h5(self):
        """Close per-process handles (h5py objects are not picklable)."""
        for attr in ("_he_h5_handle", "_dapi_h5_handle"):
            h = getattr(self, attr, None)
            if h is not None:
                try:
                    h.close()
                except Exception:
                    pass
                setattr(self, attr, None)

    def __del__(self):
        self._close_h5()

    def __getitem__(self, idx):
        rng_idx_he = idx % len(self._he_real_files) if self._he_real_files else 0
        # Load HE - prefer H5 if available and random use it periodically to avoid PNG decompress spike
        he = None
        if self._he_h5 and (not self._he_real_files or np.random.rand() < 0.5):  # H5 is the only source when no PNGs
            h5f = self._get_he_h5()
            if h5f is not None:
                ri = np.random.randint(0, h5f["he"].shape[0])
                he = h5f["he"][ri]
                he = self._fit_patch(he)
        if he is None:
            he_p = self._he_real_files[rng_idx_he] if self._he_real_files else None
            if he_p and Path(he_p).exists():
                he = np.array(Image.open(he_p).convert("RGB"))
                he = self._fit_patch(he)
            else:
                he = np.random.randint(0,255,(self.patch_size,self.patch_size,3),dtype=np.uint8)
        # Load DAPI - similarly H5 path
        dapi = None
        if self._dapi_h5 and (not self._dapi_real_files or np.random.rand() < 0.5):
            h5f = self._get_dapi_h5()
            if h5f is not None:
                n_h5 = h5f["mihc"].shape[0] if "mihc" in h5f else (h5f["dapi"].shape[0] if "dapi" in h5f else h5f["he"].shape[0])
                ri = np.random.randint(0, n_h5)
                if "mihc" in h5f:
                    # HEMIT RGB: ch0=panCK, ch1=CD3, ch2=DAPI. Prefer ch2
                    # even if the H5 carries a wrong pre-audit `dapi` cache.
                    dapi = h5f["mihc"][ri]
                    dapi = dapi[...,2] if dapi.ndim==3 else dapi
                elif "dapi" in h5f:
                    dapi = h5f["dapi"][ri]
                    if dapi.ndim==3: dapi = dapi[...,0]
                else:
                    dapi = h5f["he"][ri][...,0]
                dapi = self._fit_patch(dapi)
        if dapi is None:
            rng_idx_dapi = np.random.randint(0, len(self._dapi_real_files)) if self._dapi_real_files else 0
            dapi_p = self._dapi_real_files[rng_idx_dapi] if self._dapi_real_files else None
            if dapi_p and Path(dapi_p).exists():
                dapi = np.array(Image.open(dapi_p).convert("L"))
                dapi = self._fit_patch(dapi)
            else:
                dapi = np.random.randint(0,255,(self.patch_size,self.patch_size),dtype=np.uint8)

        if torch is None:
            return {"he": he, "dapi": dapi}
        he_t = torch.from_numpy(he).permute(2,0,1).float() / 127.5 - 1.0
        dapi_t = torch.from_numpy(dapi).unsqueeze(0).float() / 255.0
        return {"he": he_t, "dapi": dapi_t}
