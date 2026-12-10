"""Conservative product direction resolution with explicit abstention."""
from __future__ import annotations

import numpy as np


class DirectionAmbiguityError(ValueError):
    """Chromatic auto input requires an explicit direction; no pixels are made."""


def resolve_direction(direction: str, image: np.ndarray) -> str:
    """Auto-route only exact grayscale DAPI; pass explicit directions through."""
    direction = (direction or "auto").lower()
    if direction == "auto":
        arr = np.asarray(image)
        grayscale = arr.ndim == 2 or (arr.ndim == 3 and arr.shape[2] == 1)
        replicated_gray = (
            arr.ndim == 3
            and arr.shape[2] >= 3
            and np.array_equal(arr[..., 0], arr[..., 1])
            and np.array_equal(arr[..., 1], arr[..., 2])
        )
        if grayscale or replicated_gray:
            return "dapi2he"
        raise DirectionAmbiguityError(
            "auto direction is ambiguous for chromatic input; "
            "choose explicit direction=he2dapi or direction=dapi2he"
        )
    if direction not in {"he2dapi", "dapi2he"}:
        raise ValueError(f"unknown direction: {direction}")
    return direction
