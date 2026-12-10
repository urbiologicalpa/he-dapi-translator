#!/usr/bin/env python3
"""S3-041 preparation-only AST/hash/synthetic checks; never loads a model."""
from __future__ import annotations

import ast
import hashlib
import importlib.util
import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
RUNNER = ROOT / "scripts/research/s4_s041_onnx_operator.py"
EXPECTED_RUNNER_SHA256 = "af467ffd5037478392db6f1fd8a0ec9c7686f24758faddb6b3623992f546e463"


def sha(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> None:
    assert sha(RUNNER) == EXPECTED_RUNNER_SHA256, "runner SHA changed; refreeze PREP/static checker"
    source = RUNNER.read_text(encoding="utf-8")
    tree = ast.parse(source, filename=str(RUNNER))
    spec = importlib.util.spec_from_file_location("s041_prep_only", RUNNER)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)  # top-level stdlib/NumPy only; execute() is not called
    assert module._sha256_bytes(module.RULE.encode("utf-8")) == module.RULE_SHA256
    assert [item["node"] for item in module.NODE_MAPPINGS] == list(range(22)) + [23, 25]
    assert len({item["tensor"] for item in module.NODE_MAPPINGS}) == 24
    assert module.NODE_MAPPINGS[-4]["node"] == 20
    assert module.NODE_MAPPINGS[-3]["node"] == 21
    assert module.NODE_MAPPINGS[-2]["node"] == 23
    assert module.NODE_MAPPINGS[-1]["node"] == 25
    assert (module.RTOL, module.ATOL, module.MAX_ABS_LIMIT, module.MEAN_ABS_LIMIT) == (1e-5, 1e-6, 1e-5, 1e-6)
    assert module.RSS_LIMIT_MIB == 1024.0

    exports = [
        node for node in ast.walk(tree)
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
        and node.func.attr == "export" and isinstance(node.func.value, ast.Attribute)
        and node.func.value.attr == "onnx"
    ]
    assert len(exports) == 1
    keywords = {item.arg: ast.literal_eval(item.value) for item in exports[0].keywords}
    assert keywords == {
        "input_names": ["input"], "output_names": None, "opset_version": 17,
        "dynamic_axes": None, "do_constant_folding": True,
        "dynamo": False, "external_data": False,
    }
    assert "torch.load(" not in source, "checkpoint loading must remain pinned load_generator strict path"
    assert "onnx.save(" not in source and "graph.output.add" not in source, "no post-export graph edit"

    required = {
        module.CHECKPOINT: module.CHECKPOINT_SHA256,
        module.FIXTURE: module.FIXTURE_SHA256,
        module.ORIGINAL_ONNX: module.ORIGINAL_ONNX_SHA256,
        module.ORIGINAL_RESULT: module.ORIGINAL_RESULT_SHA256,
        module.ORIGINAL_INPUT: module.ORIGINAL_INPUT_SHA256,
        module.ORIGINAL_PYTORCH: module.ORIGINAL_PYTORCH_SHA256,
        module.ORIGINAL_ORT: module.ORIGINAL_ORT_SHA256,
    }
    for path, expected in required.items():
        assert sha(path) == expected, f"identity mismatch: {path}"
    for name, expected in module.SOURCE_SHA256.items():
        assert sha(ROOT / name) == expected, f"source mismatch: {name}"

    # Synthetic comparator tests only: no checkpoint, model, ONNX session, or image.
    base = np.full((1, 1, 2, 2), 0.5, dtype=np.float32)
    same = module._compare_arrays(base, base.copy())
    assert same["pass"] and same["bitwise_equal"] and same["max_abs_diff"] == 0.0
    changed = base.copy()
    changed[0, 0, 0, 0] += np.float32(2e-5)
    failed = module._compare_arrays(base, changed)
    assert not failed["pass"] and not failed["bitwise_equal"] and not failed["allclose"]
    wrong_shape = module._compare_arrays(base, np.zeros((1, 1), dtype=np.float32))
    assert not wrong_shape["pass"] and wrong_shape["allclose"] is None
    comparisons = [dict(same, node=20), dict(failed, node=21), dict(same, node=23)]
    first_bitwise, first_contract = module._first_records(comparisons)
    assert first_bitwise["node"] == 21 and first_contract["node"] == 21
    assert module._first_records([dict(same, node=0)])[0] is None

    allowed = {"PREP.md", "execution.log", "time.txt"}
    assert module.OUT.is_dir() and {p.name for p in module.OUT.iterdir()} <= allowed, "execution outputs already exist"
    print(json.dumps({
        "status": "PASS",
        "runner_sha256": sha(RUNNER),
        "rule_sha256": module.RULE_SHA256,
        "mapped_nodes": [item["node"] for item in module.NODE_MAPPINGS],
        "synthetic_comparator": "PASS",
        "model_or_checkpoint_deserialization": False,
        "onnxruntime_or_torch_executed": False,
        "execution_outputs_absent": True,
    }, sort_keys=True))


if __name__ == "__main__":
    main()
