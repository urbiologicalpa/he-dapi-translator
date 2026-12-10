"""napari plugin widget: H&E <-> DAPI virtual staining."""
from __future__ import annotations

import numpy as np
from magicgui import magicgui
from napari.types import ImageData


# Reverse remains hidden until its pinned HF artifact is published. The repaired
# he-dapi API supports an exact local reverse checkpoint, but this widget has no
# local-artifact picker and must not offer a choice that fails by default.
DIRECTION_CHOICES = ["he2dapi"]


@magicgui(
    call_button="Run virtual staining",
    direction={"choices": DIRECTION_CHOICES, "label": "Direction"},
)
def translate(image: ImageData, direction: str = "he2dapi") -> ImageData:
    """Translate the active image with the he-dapi model.

    Returns a new layer with the predicted (virtual) stain.
    """
    from he_dapi import translate as _translate

    arr = np.asarray(image)
    if arr.dtype != np.uint8:
        arr = np.clip(arr, 0, 255).astype(np.uint8)
    return _translate(arr, direction=direction)
