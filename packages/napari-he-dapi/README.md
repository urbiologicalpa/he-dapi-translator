# napari-he-dapi

![status](https://img.shields.io/badge/status-alpha%2Fbuilding-orange) ![PyPI](https://img.shields.io/pypi/v/napari-he-dapi)

> ⚠️ **Alpha research software.** HEMIT stores DAPI in `ch2`; the pinned legacy
> 512 `he2dapi` weights are the real H&E→DAPI model. `dapi2he` is not available.
> **Do not use for clinical work.** Research demo only.

A [napari](https://napari.org) plugin for **H&E ↔ DAPI virtual staining**, powered by
[`he-dapi`](https://pypi.org/project/he-dapi/).

Open an H&E image in napari, launch the widget from **Plugins → H&E <-> DAPI**,
pick the direction, and the predicted virtual stain appears as a new layer.

## Install
```bash
pip install napari-he-dapi
```

## Use
1. Open napari and load an H&E image (`File → Open`).
2. `Plugins → H&E <-> DAPI Virtual Staining → H&E <-> DAPI`.
3. Choose **direction** (`he2dapi`), click **Run virtual staining**.

Weights download automatically from
[`urbiologicalpa/he-dapi-translator`](https://huggingface.co/urbiologicalpa/he-dapi-translator).

## Status
`he2dapi` resolves the legacy 512 epoch200 DAPI checkpoint, pinned by SHA-256.
`dapi2he` is not available. See the repository's `docs/MODEL_CARD.md` for exact
limitations.

## License
MIT. Research demonstration only — not validated for clinical use.
