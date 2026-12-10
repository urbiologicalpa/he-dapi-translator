#!/usr/bin/env python3
"""S3-036/P0-2: export and verify one selected FP32 generator on CPU.

Preparation was completed without loading a checkpoint or ONNX model. Execution
requires --execute and the separately documented host/owner clearance.
"""
from __future__ import annotations

import argparse
import gc
import hashlib
import json
import os
import platform
import resource
import signal
import sys
import threading
import time
from pathlib import Path

import numpy as np
import onnxruntime as ort
import torch
from PIL import Image

from he_dapi.model import load_generator
from he_dapi.translate import preprocess
from he_dapi_release import (
    MODEL_IDS,
    WEIGHT_SHA256,
    checkpoint_path,
    selected_spec,
    sha256_file,
)

ROOT = Path(__file__).resolve().parents[2]
OUT_ROOT = ROOT / "docs/research/s4/product/onnx"
MANIFEST = ROOT / "resources/models/manifest.json"
MANIFEST_SHA256 = "3649bab71a45cfc77ff3e9a7bdd146eeeda69365c7f00620d097b6246be9727f"
P0_1_CODE_BUNDLE_SHA256 = "8445d48687578ff4382ff471986dd72de284bd45d50df649eb6303f1d2ec6e67"
R2_RULE_SHA256 = "7dbe63cbafc141cd0fce6073d71ce01fe567ae16acd65a268d52f906687f1f2c"
SOURCE_SHA256 = {
    "packages/he-dapi/src/he_dapi/model.py": "05353a7753a090c8bdc02686774c810e67040df9802e4df41119551f75c506f4",
    "packages/he-dapi/src/he_dapi/translate.py": "2d7bb614e5474b9026c2066f3adee08711e270bdd87e332fc23132edd2a7871a",
    "packages/he-dapi/src/he_dapi_release/__init__.py": "3df585e480d27a81179562f3bbe74d6da9409128db3231c391fb35769a478128",
    "resources/models/manifest.json": MANIFEST_SHA256,
}
FIXTURES = {
    "he2dapi": {
        "path": "data/examples/hemit_he_example.png",
        "sha256": "323efebd0a2f66dcd44f812b9d55b466ccf4caa6ce4c0b298e9183db661c7528",
        "shape": (512, 512, 3),
    },
    "dapi2he": {
        "path": "data/examples/hemit_dapi_ch2_example.png",
        "sha256": "af0feb349fb43641b35a70c8f6220cccad37e8bcd4c3a4a193d69707f6991d7f",
        "shape": (512, 512),
    },
}
RULE_SHA256 = "2da8aaab3057ec3dad0ee3edc1a7b463713a314a475fb2ebd8206b517e5932a8"
RULE = (
    "S3-036-P0-2-v1|"
    "forward_checkpoint_sha256=849697d73e9315a558d5963d1fa256e79fdaeefd1eb541017a1f196596f8891a|"
    "reverse_checkpoint_sha256=8d275c83bef894f431ade2c149dc43473c6dd9d2548c2eb4b1268a7f7dff802c|"
    "forward_fixture_file_sha256=323efebd0a2f66dcd44f812b9d55b466ccf4caa6ce4c0b298e9183db661c7528|"
    "reverse_fixture_file_sha256=af0feb349fb43641b35a70c8f6220cccad37e8bcd4c3a4a193d69707f6991d7f|"
    "patch=512x512_static|precision=FP32|opset=17|"
    "parity=exact_shape_dtype_finite_and_allclose_rtol_1e-5_atol_1e-6_and_maxabs<=1e-5_meanabs<=1e-6|"
    "forward_preprocessing=RGB_uint8_float32_div127.5_minus1|"
    "reverse_preprocessing=grayscale_preserved_RGB_channel2_float32_div255_mul2_minus1|"
    "warmup=1|timed_runs=3|RSS<=1024MiB|wall<=55m_per_direction_and_2h_total|"
    "sequence=forward_then_reverse_separate_processes|"
    "stop=first_complete_result_or_any_identity_parity_resource_technical_failure|"
    "panCK=excluded|test945=sealed|network=false|GPU=false|promotion=false"
)
ATOL = 1e-6
RTOL = 1e-5
MAX_ABS_LIMIT = 1e-5
MEAN_ABS_LIMIT = 1e-6
RSS_LIMIT_MIB = 1024.0
WARMUP = 1
RUNS = 3


def _sha256_bytes(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def _array_sha256(array: np.ndarray) -> str:
    return _sha256_bytes(np.ascontiguousarray(array).tobytes(order="C"))


def _atomic_json(path: Path, payload: dict) -> None:
    tmp = path.with_name(path.name + ".tmp")
    with tmp.open("x", encoding="utf-8") as handle:
        json.dump(payload, handle, indent=2, sort_keys=True)
        handle.write("\n")
    os.replace(tmp, path)


def _atomic_npy(path: Path, array: np.ndarray) -> None:
    tmp = path.with_name(path.name + ".tmp")
    with tmp.open("xb") as handle:
        np.save(handle, array, allow_pickle=False)
    os.replace(tmp, path)


def _current_rss_mib() -> float:
    with Path("/proc/self/status").open(encoding="utf-8") as handle:
        for line in handle:
            if line.startswith("VmRSS:"):
                return float(line.split()[1]) / 1024.0
    raise RuntimeError("VmRSS is unavailable")


def _start_rss_watchdog() -> threading.Event:
    stopped = threading.Event()

    def watch() -> None:
        while not stopped.wait(0.25):
            if _current_rss_mib() > RSS_LIMIT_MIB:
                os.write(2, b"P0-2 STOP: RSS exceeded 1024 MiB\n")
                os.kill(os.getpid(), signal.SIGKILL)

    threading.Thread(target=watch, name="p02-rss-watchdog", daemon=True).start()
    return stopped


def _validate_sources(direction: str) -> tuple[Path, dict]:
    observed = {name: sha256_file(ROOT / name) for name in SOURCE_SHA256}
    if observed != SOURCE_SHA256:
        raise ValueError(f"pinned source mismatch: {observed}")
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    spec = selected_spec(manifest, direction)
    if spec.get("architecture") != "unet-ngf64" or spec.get("patch_size") != 512:
        raise ValueError(f"unexpected selected architecture/patch contract: {spec}")
    checkpoint = checkpoint_path(spec, ROOT)
    checkpoint_sha = sha256_file(checkpoint)
    if checkpoint_sha != WEIGHT_SHA256[direction]:
        raise ValueError(f"checkpoint SHA mismatch: {checkpoint_sha}")
    return checkpoint, {
        "model_id": MODEL_IDS[direction],
        "checkpoint": str(checkpoint.relative_to(ROOT)),
        "checkpoint_sha256": checkpoint_sha,
        "manifest_sha256": MANIFEST_SHA256,
        "p0_1_code_bundle_sha256": P0_1_CODE_BUNDLE_SHA256,
        "source_sha256": observed,
    }


def _load_fixture(direction: str) -> tuple[torch.Tensor, dict]:
    frozen = FIXTURES[direction]
    path = ROOT / frozen["path"]
    file_sha = sha256_file(path)
    if file_sha != frozen["sha256"]:
        raise ValueError(f"fixture SHA mismatch: {path}")
    with Image.open(path) as image:
        pixels = np.array(image)
    if pixels.shape != frozen["shape"] or pixels.dtype != np.uint8:
        raise ValueError(f"fixture contract mismatch: {pixels.shape} {pixels.dtype}")
    tensor = preprocess(pixels, direction)
    expected_shape = (1, 3 if direction == "he2dapi" else 1, 512, 512)
    if tuple(tensor.shape) != expected_shape or tensor.dtype != torch.float32:
        raise ValueError(f"preprocessed fixture contract mismatch: {tensor.shape} {tensor.dtype}")
    array = tensor.numpy()
    if not np.isfinite(array).all() or array.min() < -1.0 or array.max() > 1.0:
        raise ValueError("preprocessed fixture is non-finite or outside [-1,1]")
    record = {
        "path": frozen["path"],
        "file_sha256": file_sha,
        "pixels_sha256": _array_sha256(pixels),
        "pixel_shape": list(pixels.shape),
        "tensor_shape": list(array.shape),
        "tensor_dtype": str(array.dtype),
        "tensor_sha256": _array_sha256(array),
    }
    if direction == "he2dapi":
        expected = (
            torch.from_numpy(np.ascontiguousarray(pixels))
            .permute(2, 0, 1).unsqueeze(0).float() / 127.5 - 1.0
        )
        if not torch.equal(tensor, expected):
            raise ValueError("forward preprocessing differs from the frozen formula")
        record["preprocessing"] = "RGB uint8 -> float32 NCHW / 127.5 - 1"
        return tensor, record

    expected = (
        torch.from_numpy(np.ascontiguousarray(pixels))
        .unsqueeze(0).unsqueeze(0).float() / 255.0 * 2.0 - 1.0
    )
    if not torch.equal(tensor, expected):
        raise ValueError("reverse grayscale preprocessing differs from the frozen formula")
    replicated = np.repeat(pixels[..., None], 3, axis=2)
    blue_only = np.zeros((*pixels.shape, 3), dtype=np.uint8)
    blue_only[..., 2] = pixels
    discordant = blue_only.copy()
    discordant[..., 0] = 255
    for name, variant in (
        ("replicated_rgb", replicated),
        ("blue_only_rgb", blue_only),
        ("luma_discordant_rgb_channel2", discordant),
    ):
        variant_tensor = preprocess(variant, direction)
        if not torch.equal(tensor, variant_tensor):
            raise ValueError(f"reverse equivalent-encoding mismatch: {name}")
        record[name + "_tensor_sha256"] = _array_sha256(variant_tensor.numpy())
    rgb = discordant.astype(np.float64)
    luma = np.rint(0.299 * rgb[..., 0] + 0.587 * rgb[..., 1] + 0.114 * rgb[..., 2]).astype(np.uint8)
    if np.array_equal(luma, pixels) or torch.equal(tensor, preprocess(luma, direction)):
        raise ValueError("reverse luma negative control failed")
    record["luma_negative_control"] = "detected"
    record["preprocessing"] = "grayscale preserved; RGB channel 2 -> float32 NCHW / 255 * 2 - 1"
    record["r2_rule_sha256"] = R2_RULE_SHA256
    return tensor, record


def _measure(callable_):
    output = None
    for _ in range(WARMUP):
        output = callable_()
    samples = []
    for _ in range(RUNS):
        started = time.perf_counter()
        output = callable_()
        samples.append((time.perf_counter() - started) * 1000.0)
    values = np.asarray(samples, dtype=np.float64)
    return output, {
        "warmup_runs": WARMUP,
        "timed_runs": RUNS,
        "samples_ms": samples,
        "mean_ms": float(values.mean()),
        "median_ms": float(np.median(values)),
        "min_ms": float(values.min()),
        "max_ms": float(values.max()),
    }


def _validate_session(session: ort.InferenceSession, direction: str) -> None:
    inputs = session.get_inputs()
    outputs = session.get_outputs()
    in_ch, out_ch = (3, 1) if direction == "he2dapi" else (1, 3)
    if len(inputs) != 1 or len(outputs) != 1:
        raise ValueError("ONNX must have exactly one input and one output")
    if inputs[0].name != "input" or outputs[0].name != "output":
        raise ValueError("ONNX input/output names differ from the frozen contract")
    if inputs[0].shape != [1, in_ch, 512, 512] or outputs[0].shape != [1, out_ch, 512, 512]:
        raise ValueError(f"ONNX static shapes differ: {inputs[0].shape} -> {outputs[0].shape}")
    if inputs[0].type != "tensor(float)" or outputs[0].type != "tensor(float)":
        raise ValueError("ONNX input/output are not FP32")


def execute(direction: str) -> int:
    if _sha256_bytes(RULE.encode("utf-8")) != RULE_SHA256:
        raise ValueError("P0-2 rule hash mismatch")
    out_dir = OUT_ROOT / direction
    out_dir.mkdir(parents=True, exist_ok=True)
    onnx_path = out_dir / "selected_fp32.onnx"
    partial_onnx = out_dir / "selected_fp32.onnx.partial"
    input_path = out_dir / "fixture_input_fp32.npy"
    torch_path = out_dir / "pytorch_output_fp32.npy"
    onnx_output_path = out_dir / "onnx_output_fp32.npy"
    result_path = out_dir / "result.json"
    protected = [onnx_path, partial_onnx, input_path, torch_path, onnx_output_path, result_path]
    protected += [path.with_name(path.name + ".tmp") for path in protected]
    if any(path.exists() for path in protected):
        raise FileExistsError(f"output exists; refusing overwrite/resume in {out_dir}")
    initial_names = {path.name for path in out_dir.iterdir()}
    if not initial_names <= {"execution.log", "time.txt"}:
        raise FileExistsError(f"unexpected pre-existing output entries: {sorted(initial_names)}")

    checkpoint, source_record = _validate_sources(direction)
    example, fixture_record = _load_fixture(direction)
    stopped = _start_rss_watchdog()
    try:
        torch.set_num_threads(1)
        torch.set_num_interop_threads(1)
        model = load_generator(direction, weights=checkpoint, device="cpu", ngf=64)
        model.requires_grad_(False)
        if any(parameter.dtype != torch.float32 for parameter in model.parameters()):
            raise ValueError("PyTorch generator is not FP32")
        parameter_count = sum(parameter.numel() for parameter in model.parameters())
        with torch.no_grad():
            torch_reference, torch_latency = _measure(lambda: model(example))
        torch_output = torch_reference.detach().cpu().numpy().copy()
        del torch_reference

        torch.onnx.export(
            model,
            example,
            str(partial_onnx),
            input_names=["input"],
            output_names=["output"],
            opset_version=17,
            dynamic_axes=None,
            do_constant_folding=True,
            dynamo=False,
            external_data=False,
        )
        if not partial_onnx.is_file():
            raise RuntimeError("ONNX exporter did not create its output")
        exported_names = {path.name for path in out_dir.iterdir()}
        if exported_names != initial_names | {partial_onnx.name}:
            raise RuntimeError(f"ONNX external/unexpected data detected: {sorted(exported_names)}")
        os.replace(partial_onnx, onnx_path)
        onnx_sha = sha256_file(onnx_path)
        del model
        gc.collect()

        options = ort.SessionOptions()
        options.intra_op_num_threads = 1
        options.inter_op_num_threads = 1
        options.execution_mode = ort.ExecutionMode.ORT_SEQUENTIAL
        session = ort.InferenceSession(
            str(onnx_path), sess_options=options, providers=["CPUExecutionProvider"]
        )
        _validate_session(session, direction)
        example_np = example.numpy()
        onnx_output, onnx_latency = _measure(
            lambda: session.run(["output"], {"input": example_np})[0]
        )

        if torch_output.shape != onnx_output.shape or torch_output.dtype != onnx_output.dtype:
            raise ValueError("PyTorch/ONNX output shape or dtype differs")
        if torch_output.dtype != np.float32 or not np.isfinite(torch_output).all() or not np.isfinite(onnx_output).all():
            raise ValueError("PyTorch/ONNX output is not finite FP32")
        difference = np.abs(torch_output.astype(np.float64) - onnx_output.astype(np.float64))
        max_abs = float(difference.max())
        mean_abs = float(difference.mean())
        allclose = bool(np.allclose(torch_output, onnx_output, rtol=RTOL, atol=ATOL, equal_nan=False))
        parity_pass = allclose and max_abs <= MAX_ABS_LIMIT and mean_abs <= MEAN_ABS_LIMIT
        torch_uint8 = (np.clip(torch_output, 0.0, 1.0) * 255).astype(np.uint8)
        onnx_uint8 = (np.clip(onnx_output, 0.0, 1.0) * 255).astype(np.uint8)

        _atomic_npy(input_path, example_np)
        _atomic_npy(torch_path, torch_output)
        _atomic_npy(onnx_output_path, onnx_output)
        self_peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0
        resource_pass = self_peak <= RSS_LIMIT_MIB
        result = {
            "schema_version": 1,
            "task": "S3-036 / P0-2",
            "rule_sha256": RULE_SHA256,
            "rule": RULE,
            "direction": direction,
            "verdict": "PASS" if parity_pass and resource_pass else "FAIL",
            "source": source_record,
            "onnx": {
                "path": str(onnx_path.relative_to(ROOT)),
                "sha256": onnx_sha,
                "size_bytes": onnx_path.stat().st_size,
                "opset": 17,
                "precision": "FP32",
                "static_patch": [512, 512],
                "providers": session.get_providers(),
            },
            "fixture": fixture_record,
            "parity": {
                "rtol": RTOL,
                "atol": ATOL,
                "max_abs_limit": MAX_ABS_LIMIT,
                "mean_abs_limit": MEAN_ABS_LIMIT,
                "allclose": allclose,
                "max_abs_diff": max_abs,
                "mean_abs_diff": mean_abs,
                "shape": list(torch_output.shape),
                "dtype": str(torch_output.dtype),
                "finite": True,
                "pass": parity_pass,
                "uint8_diagnostic_not_a_gate": {
                    "differing_values": int(np.count_nonzero(torch_uint8 != onnx_uint8)),
                    "max_abs_diff": int(np.abs(torch_uint8.astype(np.int16) - onnx_uint8.astype(np.int16)).max()),
                },
            },
            "latency": {"pytorch_fp32": torch_latency, "onnx_fp32": onnx_latency},
            "resource": {
                "self_peak_rss_mib": self_peak,
                "limit_mib": RSS_LIMIT_MIB,
                "pass": resource_pass,
                "external_time_log": f"docs/research/s4/product/onnx/{direction}/time.txt",
            },
            "environment": {
                "python": sys.version.split()[0],
                "platform": platform.platform(),
                "torch": torch.__version__,
                "onnxruntime": ort.__version__,
                "numpy": np.__version__,
                "device": "CPU",
                "threads": 1,
                "model_parameters": parameter_count,
            },
            "arrays": {
                "fixture_input_fp32": {"path": str(input_path.relative_to(ROOT)), "sha256": sha256_file(input_path)},
                "pytorch_output_fp32": {"path": str(torch_path.relative_to(ROOT)), "sha256": sha256_file(torch_path)},
                "onnx_output_fp32": {"path": str(onnx_output_path.relative_to(ROOT)), "sha256": sha256_file(onnx_output_path)},
            },
            "script_sha256": sha256_file(Path(__file__).resolve()),
            "test945": "sealed_not_accessed",
            "panCK_benchmarks_and_artifacts": "excluded_not_read",
            "network": False,
            "promotion": False,
        }
        _atomic_json(result_path, result)
        print(json.dumps({"verdict": result["verdict"], "result": str(result_path.relative_to(ROOT)), "onnx_sha256": onnx_sha, "max_abs_diff": max_abs, "mean_abs_diff": mean_abs, "self_peak_rss_mib": self_peak}, sort_keys=True))
        return 0 if result["verdict"] == "PASS" else 2
    finally:
        stopped.set()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--direction", required=True, choices=sorted(FIXTURES))
    parser.add_argument("--execute", action="store_true", help="required explicit execution gate")
    args = parser.parse_args()
    if not args.execute:
        parser.error("--execute is required; see docs/research/s4/product/onnx/PREP.md")
    raise SystemExit(execute(args.direction))


if __name__ == "__main__":
    main()
