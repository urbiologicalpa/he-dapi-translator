#!/usr/bin/env python3
"""S3-041: one instrumented reverse PyTorch/ONNX operator diagnostic.

Preparation/static checks do not execute this module's ``execute`` function. The
only authorized execution is the exact command in operator/PREP.md after PM/host
clearance. There is no resume, retry, exporter tuning, or alternate fixture.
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
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / "docs/research/s4/product/onnx"
OUT = BASE / "operator"
CHECKPOINT = ROOT / "resources/models/checkpoints/dapi2he/generator_epoch20.pt"
CHECKPOINT_SHA256 = "8d275c83bef894f431ade2c149dc43473c6dd9d2548c2eb4b1268a7f7dff802c"
FIXTURE = ROOT / "data/examples/hemit_dapi_ch2_example.png"
FIXTURE_SHA256 = "af0feb349fb43641b35a70c8f6220cccad37e8bcd4c3a4a193d69707f6991d7f"
FIXTURE_TENSOR_SHA256 = "e6604fd0b7f1ecdfa89d455de9a9dfbf4ec5685b715828af4cbf9e0a2a7ef3e7"
ORIGINAL_ONNX = BASE / "dapi2he/selected_fp32.onnx"
ORIGINAL_ONNX_SHA256 = "70450e01cbf413017d2230b405af2eff54a26cf7e76d6266505a69ed9fd1396b"
ORIGINAL_RESULT = BASE / "dapi2he/result.json"
ORIGINAL_RESULT_SHA256 = "b6926d7e800228fa3221841ef5d08d7f231f4b02d6a9b4c2ce125ddeadce0556"
ORIGINAL_INPUT = BASE / "dapi2he/fixture_input_fp32.npy"
ORIGINAL_INPUT_SHA256 = "633c0b1dfcb5573f8e48fb630bffee2f88a9b2551a4da6c6fe4dd6346e9a1f3e"
ORIGINAL_PYTORCH = BASE / "dapi2he/pytorch_output_fp32.npy"
ORIGINAL_PYTORCH_SHA256 = "9e683be5e069ec8109e3d34e1c2863744cf16bd921d01d48e6339cf956c4dbdc"
ORIGINAL_ORT = BASE / "dapi2he/onnx_output_fp32.npy"
ORIGINAL_ORT_SHA256 = "812aaed6dcfa2e5bf4b7687f50565fbbbe7ea327e831bd914c14955a50d722cf"
SOURCE_SHA256 = {
    "packages/he-dapi/src/he_dapi/model.py": "05353a7753a090c8bdc02686774c810e67040df9802e4df41119551f75c506f4",
    "packages/he-dapi/src/he_dapi/translate.py": "2d7bb614e5474b9026c2066f3adee08711e270bdd87e332fc23132edd2a7871a",
    "packages/he-dapi/src/he_dapi_release/__init__.py": "3df585e480d27a81179562f3bbe74d6da9409128db3231c391fb35769a478128",
    "resources/models/manifest.json": "3649bab71a45cfc77ff3e9a7bdd146eeeda69365c7f00620d097b6246be9727f",
    "scripts/research/s4_p02_onnx.py": "bb8f9d4632955cd0456a13752706ab43b85a42cc15e685c957c4fe62b2797ccb",
}
ATOL = 1e-6
RTOL = 1e-5
MAX_ABS_LIMIT = 1e-5
MEAN_ABS_LIMIT = 1e-6
RSS_LIMIT_MIB = 1024.0

# Exact existing ONNX tensor names. Nodes 22/24 are scalar Constants covered by
# byte-identical graph provenance, not runtime intermediate-output requests.
NODE_MAPPINGS = [
    {"node": 0, "tensor": "/enc1/enc1.0/Conv_output_0", "shape": [1, 64, 256, 256], "capture": "enc1[0]"},
    {"node": 1, "tensor": "/enc1/enc1.1/LeakyRelu_output_0", "shape": [1, 64, 256, 256], "capture": "enc1[1]"},
    {"node": 2, "tensor": "/enc2/enc2.0/Conv_output_0", "shape": [1, 128, 128, 128], "capture": "enc2[1](enc2[0]) fused-Conv counterpart"},
    {"node": 3, "tensor": "/enc2/enc2.2/LeakyRelu_output_0", "shape": [1, 128, 128, 128], "capture": "enc2[2]"},
    {"node": 4, "tensor": "/enc3/enc3.0/Conv_output_0", "shape": [1, 256, 64, 64], "capture": "enc3[1](enc3[0]) fused-Conv counterpart"},
    {"node": 5, "tensor": "/enc3/enc3.2/LeakyRelu_output_0", "shape": [1, 256, 64, 64], "capture": "enc3[2]"},
    {"node": 6, "tensor": "/enc4/enc4.0/Conv_output_0", "shape": [1, 512, 32, 32], "capture": "enc4[1](enc4[0]) fused-Conv counterpart"},
    {"node": 7, "tensor": "/enc4/enc4.2/LeakyRelu_output_0", "shape": [1, 512, 32, 32], "capture": "enc4[2]"},
    {"node": 8, "tensor": "/dec4/dec4.0/ConvTranspose_output_0", "shape": [1, 256, 64, 64], "capture": "dec4[0]"},
    {"node": 9, "tensor": "/dec4/dec4.1/BatchNormalization_output_0", "shape": [1, 256, 64, 64], "capture": "dec4[1]"},
    {"node": 10, "tensor": "/dec4/dec4.2/Relu_output_0", "shape": [1, 256, 64, 64], "capture": "dec4[2]"},
    {"node": 11, "tensor": "/Concat_output_0", "shape": [1, 512, 64, 64], "capture": "cat(d4,e3)"},
    {"node": 12, "tensor": "/dec3/dec3.0/ConvTranspose_output_0", "shape": [1, 128, 128, 128], "capture": "dec3[0]"},
    {"node": 13, "tensor": "/dec3/dec3.1/BatchNormalization_output_0", "shape": [1, 128, 128, 128], "capture": "dec3[1]"},
    {"node": 14, "tensor": "/dec3/dec3.2/Relu_output_0", "shape": [1, 128, 128, 128], "capture": "dec3[2]"},
    {"node": 15, "tensor": "/Concat_1_output_0", "shape": [1, 256, 128, 128], "capture": "cat(d3,e2)"},
    {"node": 16, "tensor": "/dec2/dec2.0/ConvTranspose_output_0", "shape": [1, 64, 256, 256], "capture": "dec2[0]"},
    {"node": 17, "tensor": "/dec2/dec2.1/BatchNormalization_output_0", "shape": [1, 64, 256, 256], "capture": "dec2[1]"},
    {"node": 18, "tensor": "/dec2/dec2.2/Relu_output_0", "shape": [1, 64, 256, 256], "capture": "dec2[2]"},
    {"node": 19, "tensor": "/Concat_2_output_0", "shape": [1, 128, 256, 256], "capture": "cat(d2,e1)"},
    {"node": 20, "tensor": "/dec1/dec1.0/ConvTranspose_output_0", "shape": [1, 3, 512, 512], "capture": "dec1[0]"},
    {"node": 21, "tensor": "/dec1/dec1.1/Tanh_output_0", "shape": [1, 3, 512, 512], "capture": "dec1[1]"},
    {"node": 23, "tensor": "/Add_output_0", "shape": [1, 3, 512, 512], "capture": "tanh+1"},
    {"node": 25, "tensor": "output", "shape": [1, 3, 512, 512], "capture": "add/2"},
]

RULE = (
    "S3-041-v1|direction=dapi2he|checkpoint_sha256=8d275c83bef894f431ade2c149dc43473c6dd9d2548c2eb4b1268a7f7dff802c|"
    "fixture_sha256=af0feb349fb43641b35a70c8f6220cccad37e8bcd4c3a4a193d69707f6991d7f|"
    "original_onnx_sha256=70450e01cbf413017d2230b405af2eff54a26cf7e76d6266505a69ed9fd1396b|"
    "preprocessing=grayscale_or_RGB_channel2_div255_mul2_minus1|patch=1x1x512x512_FP32|"
    "export=one_instrumented_opset17_dynamo_false_externaldata_false_constantfold_true_no_graph_edit|"
    "mapped_nodes=0-21,23,25|constant_nodes=22,24_static_byte_identity|"
    "comparison=SHA256_and_topological_shape_float32_finite_allclose_rtol1e-5_atol1e-6_maxabs1e-5_meanabs1e-6|"
    "first_divergence=first_mandatory_contract_failure|first_bitwise_difference=secondary_only|"
    "original_event_validity=bitwise_identical_new_and_saved_final_outputs_for_both_backends|"
    "one_export_one_pytorch_forward_one_ORT_run|no_resume_no_retry_no_fixture_or_checkpoint_shopping|"
    "RSS<=1024MiB|wall<=55m|CPU_one_thread|network=false|GPU=false|promotion=false"
)
RULE_SHA256 = "cb5e6189f75714571fca982f34a9f19b9e4ed5ba547cf5ce67d9ae43cd89fba9"


def _sha256_bytes(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _array_sha256(array: np.ndarray) -> str:
    return _sha256_bytes(np.ascontiguousarray(array).tobytes(order="C"))


def _atomic_json(path: Path, payload: dict) -> None:
    temporary = path.with_name(path.name + ".tmp")
    with temporary.open("x", encoding="utf-8") as handle:
        json.dump(payload, handle, indent=2, sort_keys=True)
        handle.write("\n")
    os.replace(temporary, path)


def _atomic_npy(path: Path, array: np.ndarray) -> None:
    temporary = path.with_name(path.name + ".tmp")
    with temporary.open("xb") as handle:
        np.save(handle, array, allow_pickle=False)
    os.replace(temporary, path)


def _compare_arrays(pytorch: np.ndarray, onnx: np.ndarray) -> dict:
    """Frozen comparator; synthetic unit checks may call this without runtimes."""
    record = {
        "pytorch_shape": list(pytorch.shape),
        "onnx_shape": list(onnx.shape),
        "pytorch_dtype": str(pytorch.dtype),
        "onnx_dtype": str(onnx.dtype),
        "pytorch_sha256": _array_sha256(pytorch),
        "onnx_sha256": _array_sha256(onnx),
        "pytorch_finite": bool(np.isfinite(pytorch).all()),
        "onnx_finite": bool(np.isfinite(onnx).all()),
        "allclose": None,
        "max_abs_diff": None,
        "mean_abs_diff": None,
    }
    same_shape_dtype = pytorch.shape == onnx.shape and pytorch.dtype == onnx.dtype == np.float32
    record["same_shape_float32"] = same_shape_dtype
    record["bitwise_equal"] = bool(same_shape_dtype and np.array_equal(pytorch, onnx))
    if same_shape_dtype:
        difference = np.abs(pytorch.astype(np.float64) - onnx.astype(np.float64))
        record["max_abs_diff"] = float(difference.max())
        record["mean_abs_diff"] = float(difference.mean())
        record["allclose"] = bool(np.allclose(pytorch, onnx, rtol=RTOL, atol=ATOL, equal_nan=False))
    record["pass"] = bool(
        same_shape_dtype
        and record["pytorch_finite"]
        and record["onnx_finite"]
        and record["allclose"]
        and record["max_abs_diff"] <= MAX_ABS_LIMIT
        and record["mean_abs_diff"] <= MEAN_ABS_LIMIT
    )
    return record


def _first_records(comparisons: list[dict]) -> tuple[dict | None, dict | None]:
    ordered = sorted(comparisons, key=lambda item: item["node"])
    first_bitwise = next((item for item in ordered if not item["bitwise_equal"]), None)
    first_contract = next((item for item in ordered if not item["pass"]), None)
    return first_bitwise, first_contract


def _current_rss_mib() -> float:
    with Path("/proc/self/status").open(encoding="utf-8") as handle:
        for line in handle:
            if line.startswith("VmRSS:"):
                return float(line.split()[1]) / 1024.0
    raise RuntimeError("VmRSS unavailable")


def _start_rss_watchdog() -> threading.Event:
    stopped = threading.Event()

    def watch() -> None:
        while not stopped.wait(0.25):
            if _current_rss_mib() > RSS_LIMIT_MIB:
                os.write(2, b"S3-041 STOP: RSS exceeded 1024 MiB\n")
                os.kill(os.getpid(), signal.SIGKILL)

    threading.Thread(target=watch, name="s041-rss-watchdog", daemon=True).start()
    return stopped


def _validate_static_identity() -> dict:
    if _sha256_bytes(RULE.encode("utf-8")) != RULE_SHA256:
        raise ValueError("S3-041 rule hash mismatch")
    observed_sources = {name: _sha256_file(ROOT / name) for name in SOURCE_SHA256}
    if observed_sources != SOURCE_SHA256:
        raise ValueError("pinned source/original-runner hash mismatch")
    required = {
        CHECKPOINT: CHECKPOINT_SHA256,
        FIXTURE: FIXTURE_SHA256,
        ORIGINAL_ONNX: ORIGINAL_ONNX_SHA256,
        ORIGINAL_RESULT: ORIGINAL_RESULT_SHA256,
        ORIGINAL_INPUT: ORIGINAL_INPUT_SHA256,
        ORIGINAL_PYTORCH: ORIGINAL_PYTORCH_SHA256,
        ORIGINAL_ORT: ORIGINAL_ORT_SHA256,
    }
    observed = {str(path.relative_to(ROOT)): _sha256_file(path) for path in required}
    expected = {str(path.relative_to(ROOT)): digest for path, digest in required.items()}
    if observed != expected:
        raise ValueError("checkpoint/fixture/original artifact hash mismatch")
    sidecar = json.loads(ORIGINAL_RESULT.read_text(encoding="utf-8"))
    if sidecar["source"]["checkpoint_sha256"] != CHECKPOINT_SHA256 or sidecar["onnx"]["sha256"] != ORIGINAL_ONNX_SHA256:
        raise ValueError("original sidecar identity binding mismatch")
    if sidecar["parity"]["rtol"] != RTOL or sidecar["parity"]["atol"] != ATOL:
        raise ValueError("original tolerance binding mismatch")
    return {"source_sha256": observed_sources, "input_artifact_sha256": observed}


def execute() -> int:
    result = {
        "schema_version": 1,
        "task": "S3-041",
        "rule": RULE,
        "rule_sha256": RULE_SHA256,
        "script_sha256": _sha256_file(Path(__file__).resolve()),
        "direction": "dapi2he",
        "verdict": "INCONCLUSIVE",
        "first_divergence_criterion": "lowest-index mapped ONNX node failing shape/FP32/finite/allclose/max/mean; bitwise mismatch is secondary",
        "original_p0_2_verdict": "FAIL_UNCHANGED",
        "promotion": False,
        "network": False,
        "test945": "sealed_not_accessed",
    }
    if not OUT.is_dir():
        raise FileNotFoundError(f"missing prepared output directory: {OUT}")
    allowed_initial = {"PREP.md", "execution.log", "time.txt"}
    initial_names = {path.name for path in OUT.iterdir()}
    if not initial_names <= allowed_initial:
        raise FileExistsError(f"unexpected pre-existing outputs; no resume: {sorted(initial_names)}")
    stopped = _start_rss_watchdog()
    try:
        result["identity"] = _validate_static_identity()
        import onnx
        import onnxruntime as ort
        import torch
        from PIL import Image
        from he_dapi.model import load_generator
        from he_dapi.translate import preprocess

        versions = {
            "python": sys.version.split()[0],
            "torch": torch.__version__,
            "onnx": onnx.__version__,
            "onnxruntime": ort.__version__,
            "numpy": np.__version__,
        }
        expected_versions = {
            "python": "3.14.4",
            "torch": "2.14.0+cpu",
            "onnx": "1.23.2",
            "onnxruntime": "1.31.0",
            "numpy": "2.5.3",
        }
        if versions != expected_versions:
            raise ValueError(f"runtime version mismatch: {versions}")
        result["environment"] = {**versions, "platform": platform.platform(), "device": "CPU", "threads": 1}
        torch.set_num_threads(1)
        torch.set_num_interop_threads(1)

        with Image.open(FIXTURE) as image:
            pixels = np.array(image)
        if pixels.shape != (512, 512) or pixels.dtype != np.uint8:
            raise ValueError("frozen reverse fixture pixels differ from contract")
        example = preprocess(pixels, "dapi2he")
        example_np = example.numpy().copy()
        if example_np.shape != (1, 1, 512, 512) or example_np.dtype != np.float32 or not np.isfinite(example_np).all():
            raise ValueError("fixture preprocessing shape/dtype/finite failure")
        if _array_sha256(example_np) != FIXTURE_TENSOR_SHA256:
            raise ValueError("normalized fixture tensor hash mismatch")
        original_input = np.load(ORIGINAL_INPUT, allow_pickle=False)
        if not np.array_equal(example_np, original_input):
            raise ValueError("fixture is not bitwise identical to original P0-2 input")
        del original_input
        _atomic_npy(OUT / "fixture_input_fp32.npy", example_np)

        class InstrumentedUNet(torch.nn.Module):
            """Same modules/operations; tuple exposes every non-Constant node output."""

            def __init__(self, source):
                super().__init__()
                self.enc1 = source.enc1
                self.enc2 = source.enc2
                self.enc3 = source.enc3
                self.enc4 = source.enc4
                self.dec4 = source.dec4
                self.dec3 = source.dec3
                self.dec2 = source.dec2
                self.dec1 = source.dec1

            def forward(self, x):
                n000 = self.enc1[0](x)
                n001 = self.enc1[1](n000)
                n002 = self.enc2[1](self.enc2[0](n001))
                n003 = self.enc2[2](n002)
                n004 = self.enc3[1](self.enc3[0](n003))
                n005 = self.enc3[2](n004)
                n006 = self.enc4[1](self.enc4[0](n005))
                n007 = self.enc4[2](n006)
                n008 = self.dec4[0](n007)
                n009 = self.dec4[1](n008)
                n010 = self.dec4[2](n009)
                n011 = torch.cat([n010, n005], 1)
                n012 = self.dec3[0](n011)
                n013 = self.dec3[1](n012)
                n014 = self.dec3[2](n013)
                n015 = torch.cat([n014, n003], 1)
                n016 = self.dec2[0](n015)
                n017 = self.dec2[1](n016)
                n018 = self.dec2[2](n017)
                n019 = torch.cat([n018, n001], 1)
                n020 = self.dec1[0](n019)
                n021 = self.dec1[1](n020)
                n023 = n021 + 1
                output = n023 / 2
                return (
                    n000, n001, n002, n003, n004, n005, n006, n007,
                    n008, n009, n010, n011, n012, n013, n014, n015,
                    n016, n017, n018, n019, n020, n021, n023, output,
                )

        model = load_generator("dapi2he", weights=CHECKPOINT, device="cpu", ngf=64)
        model.requires_grad_(False)
        if any(parameter.dtype != torch.float32 for parameter in model.parameters()):
            raise ValueError("selected generator is not FP32")
        diagnostic = InstrumentedUNet(model)
        diagnostic.requires_grad_(False)
        diagnostic.eval()
        (OUT / "pytorch").mkdir()
        with torch.no_grad():
            captures = diagnostic(example)
        if len(captures) != len(NODE_MAPPINGS):
            raise RuntimeError("PyTorch capture count differs from frozen mapping")
        for mapping, value in zip(NODE_MAPPINGS, captures):
            array = value.detach().cpu().numpy().copy()
            if list(array.shape) != mapping["shape"] or array.dtype != np.float32 or not np.isfinite(array).all():
                raise ValueError(f"PyTorch capture contract failure at node {mapping['node']}")
            _atomic_npy(OUT / "pytorch" / f"node_{mapping['node']:03d}.npy", array)
        torch_final = captures[-1].detach().cpu().numpy().copy()
        original_torch = np.load(ORIGINAL_PYTORCH, allow_pickle=False)
        torch_reproduced = bool(np.array_equal(torch_final, original_torch))
        result["original_final_reproduction"] = {"pytorch_bitwise": torch_reproduced}
        del original_torch, torch_final, captures
        if not torch_reproduced:
            raise RuntimeError("instrumented PyTorch final output is not bitwise identical; original-event localization unavailable")

        partial = OUT / "instrumented_fp32.onnx.partial"
        instrumented_path = OUT / "instrumented_fp32.onnx"
        torch.onnx.export(
            diagnostic,
            example,
            str(partial),
            input_names=["input"],
            output_names=None,
            opset_version=17,
            dynamic_axes=None,
            do_constant_folding=True,
            dynamo=False,
            external_data=False,
        )
        if not partial.is_file():
            raise RuntimeError("instrumented export did not create its output")
        allowed_during_export = initial_names | {
            "fixture_input_fp32.npy", "pytorch", "instrumented_fp32.onnx.partial",
        }
        if {path.name for path in OUT.iterdir()} != allowed_during_export:
            raise RuntimeError("external/unexpected export output detected")
        os.replace(partial, instrumented_path)
        del diagnostic, model, example
        gc.collect()

        original_model = onnx.load(str(ORIGINAL_ONNX), load_external_data=False)
        new_model = onnx.load(str(instrumented_path), load_external_data=False)
        onnx.checker.check_model(new_model, full_check=True)
        old_graph = original_model.graph
        new_graph = new_model.graph
        expected_output_names = {mapping["tensor"] for mapping in NODE_MAPPINGS}
        actual_output_names = {value.name for value in new_graph.output}
        provenance = {
            "same_26_node_protobuf_sequence": len(old_graph.node) == len(new_graph.node) == 26 and all(
                old.SerializeToString() == new.SerializeToString() for old, new in zip(old_graph.node, new_graph.node)
            ),
            "same_28_initializer_protobufs": len(old_graph.initializer) == len(new_graph.initializer) == 28 and all(
                old.SerializeToString() == new.SerializeToString() for old, new in zip(old_graph.initializer, new_graph.initializer)
            ),
            "same_input": len(new_graph.input) == 1 and old_graph.input[0].SerializeToString() == new_graph.input[0].SerializeToString(),
            "exact_declared_output_name_set": actual_output_names == expected_output_names,
            "opset17": any(item.domain == "" and item.version == 17 for item in new_model.opset_import),
            "no_external_initializers": all(item.data_location != onnx.TensorProto.EXTERNAL for item in new_graph.initializer),
        }
        old_output = old_graph.output[0].SerializeToString()
        provenance["original_output_value_info_preserved"] = any(
            value.name == "output" and value.SerializeToString() == old_output for value in new_graph.output
        )
        result["graph_provenance"] = provenance
        result["instrumented_onnx"] = {
            "path": str(instrumented_path.relative_to(ROOT)),
            "sha256": _sha256_file(instrumented_path),
            "size_bytes": instrumented_path.stat().st_size,
            "node_count": len(new_graph.node),
            "output_count": len(new_graph.output),
        }
        if not all(provenance.values()):
            raise RuntimeError("instrumented graph/name/weight provenance mismatch; no runtime comparison eligible")
        del original_model, new_model

        options = ort.SessionOptions()
        options.intra_op_num_threads = 1
        options.inter_op_num_threads = 1
        options.execution_mode = ort.ExecutionMode.ORT_SEQUENTIAL
        session = ort.InferenceSession(str(instrumented_path), sess_options=options, providers=["CPUExecutionProvider"])
        if session.get_providers() != ["CPUExecutionProvider"]:
            raise RuntimeError("unexpected ONNX Runtime providers")
        requested = [mapping["tensor"] for mapping in NODE_MAPPINGS]
        (OUT / "onnx").mkdir()
        onnx_values = session.run(requested, {"input": example_np})
        if len(onnx_values) != len(NODE_MAPPINGS):
            raise RuntimeError("ONNX capture count differs from frozen mapping")
        original_onnx_output = np.load(ORIGINAL_ORT, allow_pickle=False)
        onnx_reproduced = bool(np.array_equal(onnx_values[-1], original_onnx_output))
        result["original_final_reproduction"]["onnx_bitwise"] = onnx_reproduced
        comparisons = []
        for index, (mapping, onnx_array) in enumerate(zip(NODE_MAPPINGS, onnx_values)):
            _atomic_npy(OUT / "onnx" / f"node_{mapping['node']:03d}.npy", onnx_array)
            torch_array = np.load(OUT / "pytorch" / f"node_{mapping['node']:03d}.npy", mmap_mode="r", allow_pickle=False)
            comparison = _compare_arrays(torch_array, onnx_array)
            comparison.update({
                "node": mapping["node"],
                "onnx_tensor": mapping["tensor"],
                "pytorch_capture": mapping["capture"],
                "pytorch_npy": f"docs/research/s4/product/onnx/operator/pytorch/node_{mapping['node']:03d}.npy",
                "onnx_npy": f"docs/research/s4/product/onnx/operator/onnx/node_{mapping['node']:03d}.npy",
            })
            comparisons.append(comparison)
            onnx_values[index] = None
        result["comparisons"] = comparisons
        first_bitwise, first_contract = _first_records(comparisons)
        result["first_bitwise_difference_secondary"] = first_bitwise
        result["first_divergence"] = first_contract
        if not onnx_reproduced:
            raise RuntimeError("instrumented ONNX final output is not bitwise identical; original-event localization unavailable")
        if first_contract is None:
            raise RuntimeError("internal contradiction: original failing final outputs reproduced but no contract divergence")
        result["verdict"] = "DIVERGENCE_LOCALIZED"
        result["resource"] = {
            "self_peak_rss_mib": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0,
            "limit_mib": RSS_LIMIT_MIB,
        }
        result["resource"]["pass"] = result["resource"]["self_peak_rss_mib"] <= RSS_LIMIT_MIB
        if not result["resource"]["pass"]:
            result["verdict"] = "INCONCLUSIVE"
            result["error"] = "RSS resource gate failed"
    except Exception as error:
        result["verdict"] = "INCONCLUSIVE"
        result["error"] = {"type": type(error).__name__, "message": str(error)}
        result["first_divergence"] = None
    finally:
        stopped.set()
        if "resource" not in result:
            peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0
            result["resource"] = {"self_peak_rss_mib": peak, "limit_mib": RSS_LIMIT_MIB, "pass": peak <= RSS_LIMIT_MIB}
            if peak > RSS_LIMIT_MIB:
                result["verdict"] = "INCONCLUSIVE"
    _atomic_json(OUT / "result.json", result)
    print(json.dumps({
        "verdict": result["verdict"],
        "first_divergence_node": result.get("first_divergence", {}).get("node") if result.get("first_divergence") else None,
        "result": str((OUT / "result.json").relative_to(ROOT)),
        "self_peak_rss_mib": result["resource"]["self_peak_rss_mib"],
        "error": result.get("error"),
    }, sort_keys=True))
    return 0 if result["verdict"] == "DIVERGENCE_LOCALIZED" else 2


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--execute", action="store_true", help="required PM/owner execution gate")
    args = parser.parse_args()
    if not args.execute:
        parser.error("--execute is required; use only the exact operator/PREP.md command after PM clearance")
    raise SystemExit(execute())


if __name__ == "__main__":
    main()
