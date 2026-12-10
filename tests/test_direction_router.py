"""Conservative auto routing: exact grayscale only; chromatic needs explicit."""
import numpy as np
import pytest

from src.backend.direction import DirectionAmbiguityError, resolve_direction
from src.models.infer import detect_direction


def test_grayscale_routes_to_dapi2he():
    assert detect_direction(np.zeros((32, 32, 3), dtype=np.uint8)) == "dapi2he"
    assert detect_direction(np.zeros((32, 32), dtype=np.uint8)) == "dapi2he"
    assert detect_direction(np.zeros((32, 32, 1), dtype=np.uint8)) == "dapi2he"


def test_stained_image_routes_to_he2dapi():
    he = np.zeros((32, 32, 3), dtype=np.uint8)
    he[..., 0] = 210  # eosin/red
    he[..., 1] = 120
    he[..., 2] = 170  # haematoxylin/blue
    assert detect_direction(he) == "he2dapi"


def test_resolve_passthrough_and_auto():
    gray = np.zeros((16, 16, 3), dtype=np.uint8)
    assert resolve_direction("he2dapi", gray) == "he2dapi"
    assert resolve_direction("dapi2he", gray) == "dapi2he"
    assert resolve_direction("auto", gray) == "dapi2he"


def test_auto_chromatic_inputs_require_explicit_direction():
    blue = np.zeros((32, 32, 3), dtype=np.uint8)
    blue[8:24, 8:24, 2] = 255
    assert detect_direction(blue) == "he2dapi"  # legacy heuristic demonstration
    with pytest.raises(DirectionAmbiguityError, match="explicit direction"):
        resolve_direction("auto", blue)
    he = np.zeros((32, 32, 3), dtype=np.uint8)
    he[..., 0] = 210
    he[..., 1] = 120
    he[..., 2] = 170
    with pytest.raises(DirectionAmbiguityError, match="explicit direction"):
        resolve_direction("auto", he)
    assert resolve_direction("dapi2he", blue) == "dapi2he"
    assert resolve_direction("he2dapi", he) == "he2dapi"
