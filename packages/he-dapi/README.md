# he-dapi

![status](https://img.shields.io/badge/status-alpha%2Fbuilding-orange) ![PyPI](https://img.shields.io/pypi/v/he-dapi)

> ⚠️ **Alpha research software.** HEMIT stores **DAPI in `ch2`**. Both selected
> artifacts are pinned independently by SHA-256. Research demo only — not for
> clinical use; reverse output is an H&E-like visualization, not recovered H&E.

**H&E ↔ DAPI virtual staining toolkit — inference library + CLI (alpha).**

The forward checkpoint is the legacy 512 H&E→DAPI epoch200 model. The selected
reverse checkpoint is Stage2.5b epoch20. Forward downloads automatically from
the [Hugging Face model repo](https://huggingface.co/urbiologicalpa/he-dapi-translator).
The reverse Hub filename is reserved as `dapi2he_unet_stage25b_epoch20.pt`, but
its upload is **not published**; until then reverse requires an explicit local
copy of the selected checkpoint. Local paths never bypass SHA verification.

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
he-dapi translate -i dapi.png -o he_like.png -d dapi2he \
  --weights resources/models/checkpoints/dapi2he/generator_epoch20.pt
```

## Python
```python
from he_dapi import translate, load_generator

pred = translate("he.png", direction="he2dapi")   # -> uint8 HxW numpy array
# or reuse a loaded model across calls:
model = load_generator("he2dapi")
pred  = translate("he.png", model=model)

reverse = translate(
    "dapi.png",
    direction="dapi2he",
    weights="resources/models/checkpoints/dapi2he/generator_epoch20.pt",
)  # -> uint8 HxWx3 H&E-like visualization
```

Large images are processed in 512px tiles (stride 256) with overlap averaging.
Forward RGB input is normalized with `uint8 / 127.5 - 1`. Reverse preserves
grayscale input and selects RGB channel 2 (blue), then applies `uint8 / 255 * 2
- 1`; it never uses RGB luma conversion. Every explicit local or downloaded
artifact must match the selected direction's full SHA-256 before loading.

Every array/file output is watermarked `SYNTHETIC — RESEARCH USE ONLY`.
`translate_with_provenance(...)` also returns the model ID/SHA, actual direction,
preprocessing, UTC timestamp, and canonical input/final-output pixel hashes.
`translate_to_file(...)` supports PNG and TIFF and embeds that JSON record;
other extensions fail closed. Injected models must carry the verified identity
attached by `load_generator`, and their direction must match the request.
Canonical pre-watermark output is checked for shape/dtype, finite `[0,255]`
values, and exact-uniform pixels. Failures raise `OutputQCError` with a
JSON-serializable `status=ABSTAINED` record and no pixels; file calls quarantine
only `<output>.abstention.json`. No statistical near-blank/saturation/OOD
threshold is applied.

## Status
- `he2dapi` (paired Pix2Pix): **legacy 512 H&E→DAPI epoch200**, SHA-256
  `849697d7…f8891a`.
- `dapi2he`: **Stage2.5b epoch20**, SHA-256 `8d275c83…f802c`; exact local
  artifact supported, Hub upload unpublished.
- Architecture: U-Net baseline, not the HEMIT dual-branch Swin/FMF model.
- Evaluation: internal 1024 val50 Dice 0.4315 / FID 129.99; not release
  quality. See the repository's `docs/RESULTS.md` and `docs/MODEL_CARD.md`.

## License
MIT. Research demonstration only — not validated for clinical use.
