"""S3-035/R2 frozen DAPI preprocessing parity matrix (no model load)."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
from unittest import mock

import numpy as np
import pytest
import torch

from src.models.infer import to_dapi_uint8


ROOT = Path(__file__).resolve().parents[1]
R2_DIR = ROOT / "docs/research/s4/reverse/r2"
MANIFEST_PATH = R2_DIR / "fixture_manifest.json"
RULE_SHA256 = "7dbe63cbafc141cd0fce6073d71ce01fe567ae16acd65a268d52f906687f1f2c"
RULE = (
    "S3-032-R2-v1|selected_generator_sha256="
    "8d275c83bef894f431ade2c149dc43473c6dd9d2548c2eb4b1268a7f7dff802c|"
    "control=manifest_grayscale_preserved_and_RGB_blue_channel_2_normalized_to_minus1_plus1|"
    "change=input_container_encoding_only_on_identical_underlying_pixels|"
    "fixtures=grayscale_replicated_RGB_blue_only_RGB_and_luma_discordant_RGB|"
    "gate=bitwise_tensor_and_output_range_parity_for_equivalent_encodings_and_luma_discordance_detected|"
    "model_load=false|RSS<=512MiB|wall_stop=30min|budget=0_T4h|"
    "stop=one_fixed_fixture_matrix_or_technical_stop|test945=sealed"
)
EQUIVALENT = ("grayscale", "replicated_rgb", "blue_only_rgb")


def _sha256_bytes(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def _sha256_file(path: Path) -> str:
    return _sha256_bytes(path.read_bytes())


def _manifest_tensor(image: np.ndarray) -> torch.Tensor:
    """Mirror the two reverse preprocessing steps in src/models/infer.py."""
    dapi = to_dapi_uint8(image)
    return torch.from_numpy(dapi).unsqueeze(0).unsqueeze(0).float() / 255.0 * 2 - 1


def _tensor_record(tensor: torch.Tensor) -> dict:
    array = tensor.detach().cpu().numpy()
    return {
        "shape": list(array.shape),
        "dtype": str(array.dtype),
        "min": float(array.min()),
        "max": float(array.max()),
        "finite": bool(np.isfinite(array).all()),
        "tensor_bytes_sha256": _sha256_bytes(array.tobytes(order="C")),
    }


def _execute_matrix() -> dict:
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    assert _sha256_bytes(RULE.encode("utf-8")) == RULE_SHA256
    assert manifest["rule_sha256"] == RULE_SHA256
    assert manifest["rule"] == RULE
    for relative_path, expected_sha in manifest["source_sha256"].items():
        assert _sha256_file(ROOT / relative_path) == expected_sha

    records = {}
    tensors = {}
    selected_pixels = {}
    with mock.patch("torch.load", side_effect=AssertionError("model load forbidden in R2")):
        for name, fixture in manifest["fixtures"].items():
            image = np.asarray(fixture["data"], dtype=np.uint8)
            assert list(image.shape) == fixture["shape"]
            assert _sha256_bytes(image.tobytes(order="C")) == fixture["pixels_sha256"]
            tensor = _manifest_tensor(image)
            tensors[name] = tensor
            selected_pixels[name] = to_dapi_uint8(image)
            records[name] = _tensor_record(tensor)

    reference = tensors["grayscale"]
    for name in EQUIVALENT:
        assert np.array_equal(selected_pixels[name], selected_pixels["grayscale"])
    parity = {
        name: {
            "bitwise_tensor_equal_to_grayscale": bool(
                tensors[name].numpy().tobytes() == reference.numpy().tobytes()
            ),
            "shape_equal": tensors[name].shape == reference.shape,
            "dtype_equal": tensors[name].dtype == reference.dtype,
            "range_equal": (
                float(tensors[name].min()) == float(reference.min())
                and float(tensors[name].max()) == float(reference.max())
            ),
        }
        for name in EQUIVALENT[1:]
    }

    expected = torch.tensor(
        manifest["expected_grayscale_normalized"], dtype=torch.float32
    ).reshape(reference.shape)
    expected_parity = bool(expected.numpy().tobytes() == reference.numpy().tobytes())

    discordant = np.asarray(
        manifest["fixtures"]["luma_discordant_rgb"]["data"], dtype=np.uint8
    ).astype(np.float64)
    legacy_luma = np.rint(
        0.299 * discordant[..., 0]
        + 0.587 * discordant[..., 1]
        + 0.114 * discordant[..., 2]
    ).astype(np.uint8)
    blue = discordant[..., 2].astype(np.uint8)
    luma_tensor = _manifest_tensor(legacy_luma)
    discordance = {
        "luma_formula": "round(0.299*R + 0.587*G + 0.114*B), uint8",
        "input_luma_differs_from_blue": bool(np.any(legacy_luma != blue)),
        "input_luma_differing_pixels": int(np.count_nonzero(legacy_luma != blue)),
        "input_pixels": int(blue.size),
        "legacy_luma_tensor": _tensor_record(luma_tensor),
        "legacy_luma_tensor_bitwise_equal_to_manifest": bool(
            luma_tensor.numpy().tobytes()
            == tensors["luma_discordant_rgb"].numpy().tobytes()
        ),
        "manifest_channel2_tensor_bitwise_equal_to_grayscale": bool(
            tensors["luma_discordant_rgb"].numpy().tobytes()
            == reference.numpy().tobytes()
        ),
    }
    discordance["detected"] = bool(
        discordance["input_luma_differs_from_blue"]
        and not discordance["legacy_luma_tensor_bitwise_equal_to_manifest"]
    )

    matrix = {
        "schema_version": 1,
        "task": "S3-035 / R2",
        "rule_sha256": RULE_SHA256,
        "fixture_manifest_path": str(MANIFEST_PATH.relative_to(ROOT)),
        "fixture_manifest_sha256": _sha256_file(MANIFEST_PATH),
        "control": manifest["control"],
        "model_load": False,
        "test945": "sealed_not_accessed",
        "dropped_rows": 0,
        "non_empty_rate": float(np.count_nonzero(selected_pixels["grayscale"]) / 8),
        "fixtures": records,
        "equivalent_encoding_parity": parity,
        "expected_normalized_tensor_bitwise_equal": expected_parity,
        "luma_discordance": discordance,
    }
    matrix["verdict"] = "PASS" if (
        all(
            item["bitwise_tensor_equal_to_grayscale"]
            and item["shape_equal"]
            and item["dtype_equal"]
            and item["range_equal"]
            for item in parity.values()
        )
        and all(
            record["shape"] == [1, 1, 2, 4]
            and record["dtype"] == "float32"
            and record["min"] == -1.0
            and record["max"] == 1.0
            and record["finite"]
            for record in records.values()
        )
        and expected_parity
        and discordance["detected"]
        and discordance["manifest_channel2_tensor_bitwise_equal_to_grayscale"]
    ) else "FAIL"

    output = os.environ.get("R2_MATRIX_OUT")
    if output:
        output_path = (ROOT / output).resolve()
        assert output_path.parent == R2_DIR
        output_path.write_text(
            json.dumps(matrix, indent=2, sort_keys=True) + "\n", encoding="utf-8"
        )
    print("R2_MATRIX=" + json.dumps(matrix, sort_keys=True))
    return matrix


@pytest.fixture(scope="module")
def matrix() -> dict:
    return _execute_matrix()


def test_frozen_rule_and_source_identity(matrix: dict):
    assert matrix["rule_sha256"] == RULE_SHA256
    assert matrix["model_load"] is False
    assert matrix["test945"] == "sealed_not_accessed"


def test_equivalent_encodings_have_bitwise_tensor_parity(matrix: dict):
    assert all(
        all(item.values()) for item in matrix["equivalent_encoding_parity"].values()
    )
    assert matrix["expected_normalized_tensor_bitwise_equal"] is True


def test_shape_dtype_and_output_range_parity(matrix: dict):
    for record in matrix["fixtures"].values():
        assert record["shape"] == [1, 1, 2, 4]
        assert record["dtype"] == "float32"
        assert record["min"] == -1.0
        assert record["max"] == 1.0
        assert record["finite"] is True


def test_luma_discordance_is_not_silently_equal(matrix: dict):
    discordance = matrix["luma_discordance"]
    assert discordance["detected"] is True
    assert discordance["input_luma_differing_pixels"] == 8
    assert discordance["legacy_luma_tensor_bitwise_equal_to_manifest"] is False
    assert discordance["manifest_channel2_tensor_bitwise_equal_to_grayscale"] is True


def test_fixed_matrix_verdict(matrix: dict):
    assert matrix["verdict"] == "PASS"
    assert matrix["dropped_rows"] == 0
    assert matrix["non_empty_rate"] == 0.875
