"""Tests for the he-dapi inference library + CLI."""
import numpy as np
import pytest


def _verified(model, direction):
    from he_dapi_release import MODEL_IDS, PREPROCESSING, WEIGHT_SHA256

    model._he_dapi_provenance = {
        "direction": direction,
        "model_id": MODEL_IDS[direction],
        "model_sha256": WEIGHT_SHA256[direction],
        "preprocessing": PREPROCESSING[direction],
    }
    return model


def test_version():
    import he_dapi

    assert he_dapi.__version__


def test_as_rgb_uint8_accepts_array_and_pil():
    from PIL import Image

    from he_dapi.translate import _as_rgb_uint8

    arr = (np.random.rand(20, 30, 3) * 255).astype(np.uint8)
    assert _as_rgb_uint8(arr).shape == (20, 30, 3)

    gray = (np.random.rand(20, 30) * 255).astype(np.uint8)
    assert _as_rgb_uint8(gray).shape == (20, 30, 3)

    assert _as_rgb_uint8(Image.fromarray(arr)).shape == (20, 30, 3)


def test_build_model_forward():
    torch = pytest.importorskip("torch")
    from he_dapi import build_model

    model = build_model("he2dapi").eval()
    with torch.no_grad():
        out = model(torch.randn(1, 3, 64, 64))
    assert tuple(out.shape) == (1, 1, 64, 64)
    assert 0.0 <= float(out.min()) and float(out.max()) <= 1.0


@pytest.mark.parametrize("h,w", [(96, 128), (100, 130)])
def test_translate_synthetic(h, w):
    pytest.importorskip("torch")
    from he_dapi import build_model, translate

    model = _verified(build_model("he2dapi"), "he2dapi")
    img = (np.random.rand(h, w, 3) * 255).astype(np.uint8)
    pred = translate(img, model=model)
    assert pred.dtype == np.uint8
    assert pred.shape == (h, w)  # padding is cropped back to the input size


def test_cli_info(capsys):
    from he_dapi.cli import main

    assert main(["info"]) == 0
    out = capsys.readouterr().out
    assert "he-dapi" in out
    assert "he2dapi" in out


def test_published_weights_are_sha_pinned():
    from he_dapi import WEIGHT_FILES, WEIGHT_SHA256

    assert WEIGHT_FILES == {
        "he2dapi": "he2dapi_unet_epoch200.pt",
        "dapi2he": "dapi2he_unet_stage25b_epoch20.pt",
    }
    assert WEIGHT_SHA256["he2dapi"] == (
        "849697d73e9315a558d5963d1fa256e79fdaeefd1eb541017a1f196596f8891a"
    )
    assert WEIGHT_SHA256["dapi2he"] == (
        "8d275c83bef894f431ade2c149dc43473c6dd9d2548c2eb4b1268a7f7dff802c"
    )


def test_direction_preprocessing_and_r2_parity():
    torch = pytest.importorskip("torch")
    from PIL import Image

    from he_dapi import preprocess

    gray = np.array([[0, 255], [64, 128]], dtype=np.uint8)
    replicated = np.repeat(gray[..., None], 3, axis=2)
    blue_only = np.zeros_like(replicated)
    blue_only[..., 2] = gray
    discordant = np.zeros_like(replicated)
    discordant[..., 0] = 255
    discordant[..., 2] = gray

    expected = torch.from_numpy(gray).float()[None, None] / 255.0 * 2.0 - 1.0
    for image in (
        gray,
        gray[..., None],
        replicated,
        blue_only,
        discordant,
        Image.fromarray(gray),
        Image.fromarray(blue_only),
    ):
        tensor = preprocess(image, "dapi2he")
        assert tensor.shape == (1, 1, 2, 2)
        assert torch.equal(tensor, expected)
    luma = np.rint(
        0.299 * discordant[..., 0]
        + 0.587 * discordant[..., 1]
        + 0.114 * discordant[..., 2]
    ).astype(np.uint8)
    assert not torch.equal(preprocess(luma, "dapi2he"), expected)

    forward = preprocess(replicated, "he2dapi")
    assert forward.shape == (1, 3, 2, 2)
    assert torch.equal(
        forward,
        torch.from_numpy(replicated).permute(2, 0, 1).float()[None] / 127.5 - 1.0,
    )


def test_reverse_translation_preserves_gray_and_returns_rgb():
    torch = pytest.importorskip("torch")
    from he_dapi import translate

    class ReverseStub:
        def __call__(self, tensor):
            assert tensor.shape[1] == 1
            _, _, height, width = tensor.shape
            base = torch.tensor([0.25, 0.5, 0.75])[None, :, None, None].expand(
                1, 3, height, width
            )
            return base + torch.linspace(0, 0.1, width)[None, None, None, :]

    gray = np.arange(20 * 22, dtype=np.uint8).reshape(20, 22)
    result = translate(
        gray, direction="dapi2he", model=_verified(ReverseStub(), "dapi2he")
    )
    assert result.shape == (20, 22, 3)
    assert result.dtype == np.uint8
    assert np.all(result[0, 0] == [63, 127, 191])
    assert np.any(result[-1] != result[0, 0])


def test_reverse_tiled_translation_averages_all_channels():
    torch = pytest.importorskip("torch")
    from he_dapi import translate

    class ReverseStub:
        def __call__(self, tensor):
            _, _, height, width = tensor.shape
            base = torch.full((1, 3, height, width), 0.5)
            return base + torch.linspace(0, 0.1, width)[None, None, None, :]

    blue = np.zeros((20, 24, 3), dtype=np.uint8)
    blue[..., 2] = 200
    result = translate(
        blue,
        direction="dapi2he",
        model=_verified(ReverseStub(), "dapi2he"),
        tile=16,
        stride=8,
    )
    assert result.shape == (20, 24, 3)
    assert np.all(result[0, 0] == 127)
    assert np.any(result[-1] != result[0, 0])
