# he-dapi

![status](https://img.shields.io/badge/status-alpha%2Fbuilding-orange) ![PyPI](https://img.shields.io/pypi/v/he-dapi)

> ⚠️ **Alpha research software.** HEMIT stores **DAPI in `ch2`**; the pinned
> legacy 512 weights are the real H&E→DAPI model. Research demo only — not for
> clinical use. Reverse DAPI→H&E is not included in this package.

**H&E ↔ DAPI virtual staining toolkit — inference library + CLI (alpha; forward
baseline only).**

Intended product: one library/CLI for both H&E → DAPI and DAPI → H&E. The
current implementation exposes only the forward direction. The forward
checkpoint is the legacy 512 H&E→DAPI epoch200 model, pinned by SHA-256 and
downloaded automatically from the
[Hugging Face model repo](https://huggingface.co/urbiologicalpa/he-dapi-translator).

## Install
```bash
pip install he-dapi
# optional extras
pip install "he-dapi[wsi]"     # .svs/.tiff support
pip install "he-dapi[onnx]"    # ONNX Runtime
```

## CLI
```bash
he-dapi info
he-dapi translate -i he.png -o dapi.png -d he2dapi
```

## Python
```python
from he_dapi import translate, load_generator

pred = translate("he.png", direction="he2dapi")   # -> uint8 HxW numpy array
# or reuse a loaded model across calls:
model = load_generator("he2dapi")
pred  = translate("he.png", model=model)
```

Large images are processed in 512px tiles (stride 256) with overlap averaging.
Input is normalized to `[-1, 1]` (`uint8 / 127.5 - 1`); output is `[0, 1]`.

## Status
- `he2dapi` (paired Pix2Pix): **legacy 512 H&E→DAPI epoch200**, SHA-256
  `849697d7…f8891a`.
- `dapi2he`: not available in this package.
- Architecture: U-Net baseline, not the HEMIT dual-branch Swin/FMF model.
- Evaluation: internal 1024 val50 Dice 0.4315 / FID 129.99; not release
  quality. See the repository's `docs/RESULTS.md` and `docs/MODEL_CARD.md`.

## License
MIT. Research demonstration only — not validated for clinical use.
