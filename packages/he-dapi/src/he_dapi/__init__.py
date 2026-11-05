"""he_dapi — H&E <-> DAPI virtual staining (inference library)."""
from __future__ import annotations

from .model import (
    HF_REPO_ID,
    WEIGHT_FILES,
    WEIGHT_SHA256,
    UNetGenerator,
    build_model,
    load_generator,
    resolve_weights,
)
from .translate import translate, translate_to_file

__version__ = "0.1.2"

__all__ = [
    "__version__",
    "HF_REPO_ID",
    "WEIGHT_FILES",
    "WEIGHT_SHA256",
    "UNetGenerator",
    "build_model",
    "load_generator",
    "resolve_weights",
    "translate",
    "translate_to_file",
]
