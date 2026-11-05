# HEMIT data

## Source

- Dataset: [BianChang/HEMIT-DATASET](https://github.com/BianChang/HEMIT-DATASET)
- License: **CC BY 4.0**
- Task: paired H&E → multiplex immunohistochemistry (mIHC)
- Resolution: 1024 × 1024 native patches
- Pairs: **5,292** total

| Split | Pairs |
|---|---:|
| Train | 3,717 |
| Val | 630 |
| Test | 945 |

Raw layout:

```
data/raw/hemit/extracted/
├── train/
│   ├── input/   # H&E RGB TIFFs
│   └── label/   # mIHC RGB TIFFs, same filenames
├── val/
│   ├── input/
│   └── label/
└── test/
    ├── input/
    └── label/
```

## Channel order (critical)

HEMIT label TIFFs are RGB pseudo-colour composites, not three independent
grayscale marker planes:

| Channel | Marker | Use |
|---|---|---|
| `ch0` | **panCK** (red) | ablation target |
| `ch1` | CD3 (green) | not modelled |
| `ch2` | **DAPI** (blue) | H&E → DAPI target |

Evidence: nuclei morphology, correlation with H&E nuclei (ch2 0.578 vs ch0
0.296), the legacy 512 H5 (`dapi == mihc[...,2]`), and the HEMIT paper's colour
convention. The official `post_process.py` comment (`ch0 #dapi`) is inconsistent
with the raw pixels. See [`CHANNEL_AUDIT.md`](CHANNEL_AUDIT.md).

> **Prior bug (corrected).** The 1024/256 H5 `dapi` caches were built from
> `ch0` (panCK); the 256 H5 was rebuilt on 2026-10-23 from `mihc[...,2]`. The
> loader now prefers `mihc[...,2]`, so the wrong 1024 cache is ignored. The old
> 512 H5 used `ch2` and is DAPI data; it is not panCK.

## Build corrected data

Install the optional data dependencies:

```bash
uv pip install --python .venv/bin/python "torchstain==1.4.1" imagecodecs
# or: uv sync --extra data
```

Build all splits:

```bash
uv run --extra data python -m scripts.data.pack_hemit_1024 \
  --splits train val test \
  --patch-size 1024 \
  --compression gzip --compression-level 4
```

Smoke test without touching the full dataset:

```bash
uv run --extra data python -m scripts.data.pack_hemit_1024 \
  --splits val --limit 2 --out-dir /tmp/hemit_smoke
```

Outputs:

```
data/processed/hemit_train_1024.h5
data/processed/hemit_val_1024.h5
data/processed/hemit_test_1024.h5
```

Each file contains:

| Dataset | Shape | Meaning |
|---|---|---|
| `he` | `(N, 1024, 1024, 3)` uint8 | H&E, optionally Macenko-normalized |
| `mihc` | `(N, 1024, 1024, 3)` uint8 | raw mIHC channels |
| `dapi` | `(N, 1024, 1024)` uint8 | `mihc[..., 2]` |

Attributes include `patch_size`, `num_pairs`, `source`, `channel_order`,
`dapi_channel=2`, `macenko`, and `macenko_reference`. The current builder writes
this corrected cache; older 1024 H5 files have a stale ch0 cache, so the loader
always prefers raw `mihc[...,2]`.

Expected storage with gzip level 4 is about **10.4 GB total** (~7.3 GB train,
~1.2 GB val, ~1.85 GB test). This fits a Kaggle dataset while remaining
streamable from HDF5.

## Verification

```bash
python - <<'PY'
import h5py
with h5py.File("data/processed/hemit_val_1024.h5", "r") as f:
    print(f.attrs["channel_order"], f.attrs["dapi_channel"])
    assert (f["dapi"][0] == f["mihc"][0, ..., 2]).all()
    assert f.attrs["dapi_channel"] == 2
print("DAPI channel OK")
PY
```

Regression tests:

```bash
PYTHONPATH=. python -m pytest tests/test_hemit_channels.py -q
```

## Normalization and licensing

- Macenko normalization is applied to **H&E only** at pack time.
- The reference is `torchstain`'s default Macenko reference; record it in any
  experiment report.
- Keep HEMIT attribution and the CC BY 4.0 notice with redistributed data or
  weights. Do not commit raw data or H5 files to this repository.
