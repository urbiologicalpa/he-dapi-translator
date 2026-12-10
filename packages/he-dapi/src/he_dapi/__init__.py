"""he_dapi — H&E <-> DAPI virtual staining (inference library)."""
from __future__ import annotations

from .model import (
    HF_REPO_ID,
    MODEL_IDS,
    WEIGHT_FILES,
    WEIGHT_SHA256,
    UNetGenerator,
    build_model,
    load_generator,
    resolve_weights,
)
from .translate import preprocess, translate, translate_to_file, translate_with_provenance

__version__ = "0.1.4"

__all__ = [
    "__version__",
    "HF_REPO_ID",
    "MODEL_IDS",
    "WEIGHT_FILES",
    "WEIGHT_SHA256",
    "UNetGenerator",
    "build_model",
    "load_generator",
    "resolve_weights",
    "preprocess",
    "translate",
    "translate_to_file",
    "translate_with_provenance",
]
