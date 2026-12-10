#!/usr/bin/env python3
"""S3-038/R1: process-isolated selected-generator provenance diagnostic.

Preparation modes never deserialize a checkpoint/metric model or read a registered
image row.  Execution is available only through the frozen launcher after host
clearance.  There is no quality threshold, checkpoint choice, resume, or retry.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import platform
import signal
import subprocess
import sys
import time
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "docs/research/s4/reverse/r1"
DATE = "20261207"
NROWS = 630
RSS_LIMIT_MIB = 1024.0
INTERNAL_WALL_SECONDS = 11 * 3600 + 59 * 60
SELECTED = ROOT / "resources/models/checkpoints/dapi2he/generator_epoch20.pt"
CONTAINER = Path("/home/bikash/kaggle_out_stage25b_reverse/checkpoints/dapi2he_quality/checkpoint_best.pt")
H5 = ROOT / "data/processed/hemit_val_512.h5"
MANIFEST = ROOT / "resources/models/manifest.json"
INCEPTION_WEIGHTS = Path("/home/bikash/.cache/torch/hub/checkpoints/inception_v3_google-0cc3c7bd.pth")
ALEX_WEIGHTS = Path("/home/bikash/.cache/torch/hub/checkpoints/alexnet-owt-7be5be79.pth")
LPIPS_WEIGHTS = ROOT / ".venv/lib/python3.14/site-packages/lpips/weights/v0.1/alex.pth"
LPIPS_MODULE = ROOT / ".venv/lib/python3.14/site-packages/lpips/lpips.py"
LPIPS_NETWORKS = ROOT / ".venv/lib/python3.14/site-packages/lpips/pretrained_networks.py"
MODEL_MODULE = ROOT / "packages/he-dapi/src/he_dapi/model.py"
EVAL_MODULE = ROOT / "src/models/eval_offline.py"
RUNNER = ROOT / "scripts/research/s4_r1.py"
LAUNCHER = ROOT / "scripts/research/s4_r1.sh"
SELECTED_SHA = "8d275c83bef894f431ade2c149dc43473c6dd9d2548c2eb4b1268a7f7dff802c"
CONTAINER_SHA = "652438e1906a61994c1af8db5e8f0932b91184f2722deacdf1c751fd360fd108"
H5_SHA = "b2b7a382890a66c5e85f5a012d50b02850af14e6ea77c21346e697259ba8d201"
MANIFEST_SHA = "3649bab71a45cfc77ff3e9a7bdd146eeeda69365c7f00620d097b6246be9727f"
INCEPTION_SHA = "0cc3c7bd75056d25e46cba549dc184522069b81e9787eff6df84f397bd52a5ef"
ALEX_SHA = "7be5be791159472b1fbf3c69796f7cb30dca7ad8466c2df70058c37116cdee02"
LPIPS_SHA = "df73285e35b22355a2df87cdb6b70b343713b667eddbda73e1977e0c860835c0"
RULE_SHA256 = "4c4505fbe7c3f2039bb5eb0547fc7f14d1399b3bfb898879ef4d2d32c423033c"
RULE = "S3-032-R1-v1|selected_generator_sha256=8d275c83bef894f431ade2c149dc43473c6dd9d2548c2eb4b1268a7f7dff802c|container_sha256=652438e1906a61994c1af8db5e8f0932b91184f2722deacdf1c751fd360fd108|change=none_measurement_only|identity_control=exact_generator_state_dict_keys_shapes_dtypes_and_tensor_values|perceptual_protocol=selected_generator_direct_val630_512_H5_b2b7a382890a66c5e85f5a012d50b02850af14e6ea77c21346e697259ba8d201|metrics=FID_LPIPS_with_frozen_implementations_and_streaming_features|gate=identity_reported_and_630_complete_no_null_or UNKNOWN_perceptual_fields|RSS<=1GiB|wall_stop=12h|budget=0_T4h|stop=identity_phase_then_one_fixed_perceptual_result_or_technical_stop|test945=sealed"
STATIC_SHA256 = {
    SELECTED: SELECTED_SHA,
    CONTAINER: CONTAINER_SHA,
    H5: H5_SHA,
    MANIFEST: MANIFEST_SHA,
    INCEPTION_WEIGHTS: INCEPTION_SHA,
    ALEX_WEIGHTS: ALEX_SHA,
    LPIPS_WEIGHTS: LPIPS_SHA,
    MODEL_MODULE: "05353a7753a090c8bdc02686774c810e67040df9802e4df41119551f75c506f4",
    EVAL_MODULE: "860133f90a08aea91a8b2b3177fb24c8238bfcd0ef99161a3631cc7f4117b3d2",
    LPIPS_MODULE: "780d09b907cb9b661e0ae28b2d163ddfba92f9e870d7feba34d4790cc6590658",
    LPIPS_NETWORKS: "6a27f714c51796db466e86bebba6a617c1bfc4d566f3a1756497629c1248686e",
}
VERSIONS = {
    "torch": "2.14.0+cpu", "torchvision": "0.29.0+cpu", "lpips": "0.1.4",
    "numpy": "2.5.3", "scipy": "1.18.1", "h5py": "3.16.0",
}
FINAL_RESULT = OUT / f"r1_{DATE}.json"
IDENTITY_RESULT = OUT / f"identity_{DATE}.json"
FEATURES = OUT / f"features_{DATE}.npz"
PER_IMAGE = OUT / f"r1_{DATE}_per_image.jsonl"
RUN_MANIFEST = OUT / f"run_manifest_{DATE}.json"
SHA_SUMS = OUT / f"r1_{DATE}.SHA256SUMS"
PREDICTIONS = OUT / f"predictions_{DATE}"
WORK = OUT / f"work_{DATE}"
PHASES = ("identity", "predict", "fid", "lpips")


def utcnow() -> str:
    return datetime.now(timezone.utc).isoformat()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(4 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def sha256_array(array) -> str:
    import numpy as np
    return hashlib.sha256(np.ascontiguousarray(array).tobytes(order="C")).hexdigest()


def atomic_json(path: Path, payload: dict) -> None:
    if path.exists():
        raise FileExistsError(path)
    temporary = path.with_name(path.name + ".tmp")
    with temporary.open("x", encoding="utf-8") as handle:
        json.dump(payload, handle, indent=2, sort_keys=True, allow_nan=False)
        handle.write("\n")
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(temporary, path)


def atomic_npy(path: Path, array) -> None:
    import numpy as np
    if path.exists():
        raise FileExistsError(path)
    temporary = path.with_name(path.name + ".tmp")
    with temporary.open("xb") as handle:
        np.save(handle, array, allow_pickle=False)
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(temporary, path)


def read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def read_jsonl(path: Path) -> list[dict]:
    with path.open(encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def output_paths() -> list[Path]:
    paths = [FINAL_RESULT, IDENTITY_RESULT, FEATURES, PER_IMAGE, RUN_MANIFEST,
             SHA_SUMS, PREDICTIONS, WORK]
    for phase in PHASES:
        paths.extend([OUT / f"{phase}_{DATE}.json", OUT / f"{phase}_{DATE}.log",
                      OUT / f"{phase}_{DATE}.time"])
    paths.extend([WORK / "prediction_records.jsonl", WORK / "feature_records.jsonl",
                  WORK / "lpips_records.jsonl"])
    return paths


def assert_outputs_absent() -> None:
    present = [str(path) for path in output_paths() if path.exists()]
    present.extend(str(path) for path in OUT.glob(f"*_{DATE}.tmp"))
    if present:
        raise FileExistsError(f"R1 output/resume refused: {sorted(present)}")
    # The frozen shell command creates its own log/time files before Python starts;
    # the launcher proves those two paths were absent before redirection.
    allowed = {"PREP.md", f"execution_{DATE}.log", f"supervisor_{DATE}.time"}
    unexpected = [p.name for p in OUT.iterdir() if p.name not in allowed]
    if unexpected:
        raise FileExistsError(f"unexpected R1 output entries: {sorted(unexpected)}")


def check_static_inputs() -> dict:
    if hashlib.sha256(RULE.encode("utf-8")).hexdigest() != RULE_SHA256:
        raise ValueError("R1 canonical rule SHA mismatch")
    if platform.python_version() != "3.14.4" or Path(sys.executable) != ROOT / ".venv/bin/python":
        raise RuntimeError(f"unfrozen interpreter: {sys.executable} {platform.python_version()}")
    from importlib import metadata, util
    for module, expected in VERSIONS.items():
        if util.find_spec(module) is None or metadata.version(module) != expected:
            raise RuntimeError(f"dependency mismatch: {module}, expected {expected}")
    observed = {str(path): sha256_file(path) for path in STATIC_SHA256}
    expected = {str(path): digest for path, digest in STATIC_SHA256.items()}
    if observed != expected:
        raise ValueError(f"pinned input/source SHA mismatch: {observed}")
    manifest = read_json(MANIFEST)["models"]["dapi2he"]
    if (manifest["sha256"] != SELECTED_SHA or manifest["patch_size"] != 512
            or manifest["architecture"] != "unet-ngf64"
            or manifest["preprocessing"] != "DAPI mihc[...,2] uint8 / 255 * 2 - 1 (grayscale preserved; RGB uses blue channel)"):
        raise ValueError("selected manifest contract mismatch")
    return {
        "rule_sha256": RULE_SHA256,
        "input_and_source_sha256": observed,
        "dependency_versions": VERSIONS,
        "interpreter": str(Path(sys.executable).resolve()),
        "python_version": platform.python_version(),
        "manifest_model": manifest,
        "metric_weight_files": {
            "inception_v3_google": str(INCEPTION_WEIGHTS),
            "alexnet_owt": str(ALEX_WEIGHTS),
            "lpips_v0.1_alex": str(LPIPS_WEIGHTS),
        },
    }


def check_h5_metadata() -> None:
    import h5py
    with h5py.File(H5, "r") as handle:
        if set(("he", "mihc")) - set(handle.keys()):
            raise ValueError("val512 H5 lacks he/mihc")
        for name in ("he", "mihc"):
            dataset = handle[name]
            if dataset.shape != (NROWS, 512, 512, 3) or dataset.dtype.name != "uint8":
                raise ValueError(f"unexpected H5 {name}: {dataset.shape} {dataset.dtype}")


def generator_state(obj, source: str):
    if isinstance(obj, dict) and "G" in obj:
        state = obj["G"]
    elif isinstance(obj, dict) and "generator" in obj:
        state = obj["generator"]
    elif source == "selected" and isinstance(obj, dict):
        state = obj
    else:
        raise ValueError(f"{source} has no generator state dict")
    if not isinstance(state, dict) or not state:
        raise ValueError(f"{source} generator state is empty/not a dict")
    return state


def tensor_sha256(tensor) -> str:
    return sha256_array(tensor.detach().cpu().contiguous().numpy())


def compare_state_dicts(selected: dict, container: dict) -> dict:
    import torch
    selected_keys, container_keys = set(selected), set(container)
    records = []
    all_equal = selected_keys == container_keys
    for key in sorted(selected_keys & container_keys):
        left, right = selected[key], container[key]
        if not isinstance(left, torch.Tensor) or not isinstance(right, torch.Tensor):
            raise TypeError(f"non-tensor generator entry: {key}")
        shape_equal = tuple(left.shape) == tuple(right.shape)
        dtype_equal = left.dtype == right.dtype
        values_equal = bool(torch.equal(left, right)) if shape_equal and dtype_equal else False
        all_equal = all_equal and shape_equal and dtype_equal and values_equal
        records.append({
            "key": key, "selected_shape": list(left.shape), "container_shape": list(right.shape),
            "selected_dtype": str(left.dtype), "container_dtype": str(right.dtype),
            "shape_equal": shape_equal, "dtype_equal": dtype_equal,
            "values_equal": values_equal,
            "selected_tensor_sha256": tensor_sha256(left),
            "container_tensor_sha256": tensor_sha256(right),
        })
    return {
        "identity": "EQUAL" if all_equal else "NOT_EQUAL",
        "selected_key_count": len(selected_keys), "container_key_count": len(container_keys),
        "selected_only_keys": sorted(selected_keys - container_keys),
        "container_only_keys": sorted(container_keys - selected_keys),
        "common_key_tensors": records,
        "comparison": "exact key set, shape, dtype, and torch.equal tensor values; hashes are contiguous CPU C-order tensor bytes",
    }


def worker_identity() -> None:
    static = check_static_inputs()
    import torch
    torch.set_num_threads(1)
    torch.set_num_interop_threads(1)
    selected_obj = torch.load(SELECTED, map_location="cpu", weights_only=False)
    container_obj = torch.load(CONTAINER, map_location="cpu", weights_only=False)
    comparison = compare_state_dicts(generator_state(selected_obj, "selected"),
                                     generator_state(container_obj, "container"))
    comparison.update({
        "task": "S3-038/R1", "created_utc": utcnow(), "rule_sha256": RULE_SHA256,
        "selected_path": str(SELECTED), "selected_sha256": SELECTED_SHA,
        "container_path": str(CONTAINER), "container_sha256": CONTAINER_SHA,
        "source_binding": static, "tensor_deserialization": "trusted exact-SHA local files; torch.load weights_only=False; CPU",
    })
    atomic_json(IDENTITY_RESULT, comparison)


def real_and_input(handle, index: int):
    import numpy as np
    import torch
    he = handle["he"][index]
    mihc = handle["mihc"][index]
    dapi = np.ascontiguousarray(mihc[..., 2])
    he_normalized = torch.from_numpy(np.ascontiguousarray(he)).permute(2, 0, 1).float() / 127.5 - 1.0
    # Match eval_offline exactly: dataset normalization first, then (he + 1) / 2.
    real = ((he_normalized + 1.0) / 2.0).numpy().copy()
    source = torch.from_numpy(dapi).unsqueeze(0).unsqueeze(0).float() / 255.0 * 2.0 - 1.0
    return dapi, source, real


def validate_h5_and_open():
    import h5py
    check_h5_metadata()
    return h5py.File(H5, "r", rdcc_nbytes=4 * 1024 * 1024, rdcc_nslots=10007)


def prediction_record_path() -> Path:
    return WORK / "prediction_records.jsonl"


def worker_predict() -> None:
    check_static_inputs()
    import numpy as np
    import torch
    from he_dapi.model import UNetGenerator
    torch.set_num_threads(1)
    torch.set_num_interop_threads(1)
    selected_obj = torch.load(SELECTED, map_location="cpu", weights_only=False)
    model = UNetGenerator(in_ch=1, out_ch=3, ngf=64)
    model.load_state_dict(generator_state(selected_obj, "selected"), strict=True)
    model.eval().requires_grad_(False)
    PREDICTIONS.mkdir(parents=True, exist_ok=False)
    with validate_h5_and_open() as handle, prediction_record_path().open("x", encoding="utf-8") as sink:
        for index in range(NROWS):
            dapi, source, real = real_and_input(handle, index)
            with torch.no_grad():
                prediction = model(source)[0].detach().cpu().numpy().copy()
            if prediction.shape != (3, 512, 512) or prediction.dtype != np.float32 or not np.isfinite(prediction).all():
                raise ValueError(f"invalid prediction at row {index}")
            path = PREDICTIONS / f"row_{index:06d}.npy"
            atomic_npy(path, prediction)
            record = {
                "index": index, "selected_generator_sha256": SELECTED_SHA,
                "dapi_uint8_sha256": sha256_array(dapi),
                "input_float32_sha256": sha256_array(source.numpy()),
                "real_float32_sha256": sha256_array(real),
                "prediction_sha256": sha256_array(prediction),
                "prediction_file": str(path.relative_to(ROOT)),
                "prediction_shape": [3, 512, 512], "prediction_dtype": "float32",
            }
            sink.write(json.dumps(record, sort_keys=True, allow_nan=False) + "\n")
            sink.flush()
            if (index + 1) % 10 == 0:
                print(f"[R1 predict] {index + 1}/{NROWS}", flush=True)
    atomic_json(OUT / f"predict_{DATE}.json", {
        "phase": "predict", "status": "COMPLETE", "n": NROWS,
        "selected_generator_sha256": SELECTED_SHA, "h5_sha256": H5_SHA,
        "records": str(prediction_record_path().relative_to(ROOT)),
        "created_utc": utcnow(),
    })


def load_inception():
    import torch
    from torchvision.models import inception_v3
    model = inception_v3(weights=None, transform_input=False, aux_logits=True)
    state = torch.load(INCEPTION_WEIGHTS, map_location="cpu", weights_only=True)
    model.load_state_dict(state, strict=True)
    model.fc = torch.nn.Identity()
    model.eval().requires_grad_(False)
    return model


def inception_features(model, image):
    import torch
    with torch.no_grad():
        batch = torch.from_numpy(image).unsqueeze(0)
        batch = torch.nn.functional.interpolate(batch, size=(299, 299), mode="bilinear", align_corners=False)
        return model(batch * 2.0 - 1.0)[0].cpu().numpy().copy()


def frechet_distance(real, fake) -> float:
    """Frozen eval_offline formula: scipy sqrtm(sigma_real @ sigma_fake)."""
    import numpy as np
    from scipy.linalg import sqrtm
    mu1, mu2 = real.mean(0), fake.mean(0)
    sigma1, sigma2 = np.cov(real, rowvar=False), np.cov(fake, rowvar=False)
    covmean = sqrtm(sigma1 @ sigma2)
    if np.iscomplexobj(covmean):
        covmean = covmean.real
    value = float(((mu1 - mu2) ** 2).sum() + np.trace(sigma1 + sigma2 - 2 * covmean))
    if not math.isfinite(value):
        raise ValueError("non-finite FID")
    return value


def checked_prediction(record: dict, index: int):
    import numpy as np
    if record["index"] != index or record["selected_generator_sha256"] != SELECTED_SHA:
        raise ValueError(f"prediction record mismatch at row {index}")
    path = ROOT / record["prediction_file"]
    prediction = np.load(path, allow_pickle=False)
    if (prediction.shape != (3, 512, 512) or prediction.dtype != np.float32
            or sha256_array(prediction) != record["prediction_sha256"]):
        raise ValueError(f"prediction array/hash mismatch at row {index}")
    return prediction


def worker_fid() -> None:
    check_static_inputs()
    import gc
    import numpy as np
    import torch
    torch.set_num_threads(1)
    torch.set_num_interop_threads(1)
    records = read_jsonl(prediction_record_path())
    if len(records) != NROWS:
        raise ValueError("FID requires 630 streamed prediction records")
    model = load_inception()
    real_features = np.empty((NROWS, 2048), dtype=np.float32)
    fake_features = np.empty((NROWS, 2048), dtype=np.float32)
    feature_records_path = WORK / "feature_records.jsonl"
    with validate_h5_and_open() as handle, feature_records_path.open("x", encoding="utf-8") as sink:
        for index, record in enumerate(records):
            prediction = checked_prediction(record, index)
            _, _, real = real_and_input(handle, index)
            if sha256_array(real) != record["real_float32_sha256"]:
                raise ValueError(f"real hash mismatch at row {index}")
            real_feature = inception_features(model, real)
            fake_feature = inception_features(model, prediction)
            if real_feature.shape != (2048,) or fake_feature.shape != (2048,):
                raise ValueError(f"FID feature shape mismatch at row {index}")
            real_features[index], fake_features[index] = real_feature, fake_feature
            row = {"index": index, "real_feature_sha256": sha256_array(real_feature),
                   "fake_feature_sha256": sha256_array(fake_feature)}
            sink.write(json.dumps(row, sort_keys=True) + "\n")
            sink.flush()
            if (index + 1) % 10 == 0:
                print(f"[R1 FID] {index + 1}/{NROWS}", flush=True)
    del model
    gc.collect()
    fid = frechet_distance(real_features, fake_features)
    temporary = FEATURES.with_name(FEATURES.name + ".tmp")
    with temporary.open("xb") as handle:
        np.savez(handle, indices=np.arange(NROWS, dtype=np.int64),
                 real=real_features, fake=fake_features)
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(temporary, FEATURES)
    atomic_json(OUT / f"fid_{DATE}.json", {
        "phase": "fid", "status": "COMPLETE", "n": NROWS, "FID": fid,
        "implementation": "torchvision InceptionV3 IMAGENET1K_V1 pool3/fc Identity; 299x299 bilinear align_corners=False; [0,1]->[-1,1]; eval_offline scipy sqrtm formula",
        "inception_weights_sha256": INCEPTION_SHA,
        "features": str(FEATURES.relative_to(ROOT)), "features_sha256": sha256_file(FEATURES),
        "feature_dtype": "float32", "feature_shape_per_image": [2048],
        "small_n_limitation": "630 samples for 2048-dimensional covariance; descriptive diagnostic only",
        "created_utc": utcnow(),
    })


def load_lpips():
    import torch
    import lpips
    from torchvision.models import alexnet
    metric = lpips.LPIPS(net="alex", version="0.1", pretrained=True, pnet_rand=True,
                         model_path=str(LPIPS_WEIGHTS), verbose=False)
    trunk = alexnet(weights=None)
    trunk.load_state_dict(torch.load(ALEX_WEIGHTS, map_location="cpu", weights_only=True), strict=True)
    metric.net.slice1 = trunk.features[:2]
    metric.net.slice2 = trunk.features[2:5]
    metric.net.slice3 = trunk.features[5:8]
    metric.net.slice4 = trunk.features[8:10]
    metric.net.slice5 = trunk.features[10:12]
    metric.eval().requires_grad_(False)
    return metric


def worker_lpips() -> None:
    check_static_inputs()
    import numpy as np
    import torch
    torch.set_num_threads(1)
    torch.set_num_interop_threads(1)
    records = read_jsonl(prediction_record_path())
    if len(records) != NROWS:
        raise ValueError("LPIPS requires 630 streamed prediction records")
    metric = load_lpips()
    values = np.empty(NROWS, dtype=np.float64)
    lpips_records_path = WORK / "lpips_records.jsonl"
    with validate_h5_and_open() as handle, lpips_records_path.open("x", encoding="utf-8") as sink:
        for index, record in enumerate(records):
            prediction = checked_prediction(record, index)
            _, _, real = real_and_input(handle, index)
            if sha256_array(real) != record["real_float32_sha256"]:
                raise ValueError(f"real hash mismatch at row {index}")
            with torch.no_grad():
                fake_tensor = torch.from_numpy(prediction).unsqueeze(0) * 2.0 - 1.0
                real_tensor = torch.from_numpy(real).unsqueeze(0) * 2.0 - 1.0
                value = float(metric(fake_tensor, real_tensor).item())
            if not math.isfinite(value):
                raise ValueError(f"non-finite LPIPS at row {index}")
            values[index] = value
            sink.write(json.dumps({"index": index, "LPIPS": value}, sort_keys=True, allow_nan=False) + "\n")
            sink.flush()
            if (index + 1) % 10 == 0:
                print(f"[R1 LPIPS] {index + 1}/{NROWS}", flush=True)
    atomic_json(OUT / f"lpips_{DATE}.json", {
        "phase": "lpips", "status": "COMPLETE", "n": NROWS,
        "LPIPS": float(values.mean()), "implementation": "lpips 0.1.4 LPIPS(net=alex,version=0.1,spatial=False), ImageNet AlexNet trunk; inputs [0,1]->[-1,1], normalize=False",
        "alexnet_weights_sha256": ALEX_SHA, "lpips_linear_weights_sha256": LPIPS_SHA,
        "created_utc": utcnow(),
    })


def current_rss_mib(pid: int) -> int | float:
    try:
        for line in Path(f"/proc/{pid}/status").read_text().splitlines():
            if line.startswith("VmRSS:"):
                return int(line.split()[1])
    except (FileNotFoundError, ProcessLookupError):
        pass
    return 0


def descendants(root_pid: int) -> set[int]:
    parents = {}
    for entry in Path("/proc").iterdir():
        if not entry.name.isdigit():
            continue
        try:
            fields = (entry / "stat").read_text().split()
            parents[int(entry.name)] = int(fields[3])
        except (FileNotFoundError, ProcessLookupError, IndexError, ValueError):
            continue
    found, frontier = {root_pid}, [root_pid]
    while frontier:
        parent = frontier.pop()
        children = [pid for pid, ppid in parents.items() if ppid == parent and pid not in found]
        found.update(children)
        frontier.extend(children)
    return found


def job_tree_rss_kib(root_pid: int) -> int:
    return sum(current_rss_mib(pid) for pid in descendants(root_pid))


def time_max_rss_kib(path: Path) -> int:
    for line in path.read_text(encoding="utf-8").splitlines():
        if "Maximum resident set size (kbytes):" in line:
            return int(line.rsplit(" ", 1)[1])
    raise ValueError(f"GNU time RSS missing: {path}")


def run_phase(phase: str, deadline: float) -> dict:
    log_path = OUT / f"{phase}_{DATE}.log"
    time_path = OUT / f"{phase}_{DATE}.time"
    command = ["/usr/bin/time", "-v", "-o", str(time_path), str(ROOT / ".venv/bin/python"),
               str(RUNNER), "--worker", phase]
    environment = os.environ.copy()
    environment["S4_R1_INTERNAL"] = DATE
    started = time.monotonic()
    peak_kib = 0
    stop_reason = None
    with log_path.open("xb") as log:
        process = subprocess.Popen(command, cwd=ROOT, env=environment, stdout=log,
                                   stderr=subprocess.STDOUT, start_new_session=True)
        try:
            while process.poll() is None:
                peak_kib = max(peak_kib, job_tree_rss_kib(os.getpid()))
                if peak_kib > RSS_LIMIT_MIB * 1024:
                    stop_reason = f"job-tree RSS>{RSS_LIMIT_MIB} MiB"
                    os.killpg(process.pid, signal.SIGKILL)
                    break
                if time.monotonic() >= deadline:
                    stop_reason = "internal wall deadline"
                    os.killpg(process.pid, signal.SIGTERM)
                    time.sleep(2)
                    if process.poll() is None:
                        os.killpg(process.pid, signal.SIGKILL)
                    break
                time.sleep(0.25)
            returncode = process.wait()
        finally:
            if process.poll() is None:
                os.killpg(process.pid, signal.SIGKILL)
                process.wait()
    peak_kib = max(peak_kib, job_tree_rss_kib(os.getpid()))
    external_rss = time_max_rss_kib(time_path) + current_rss_mib(os.getpid())
    peak_kib = max(peak_kib, external_rss)
    if external_rss > RSS_LIMIT_MIB * 1024 and stop_reason is None:
        stop_reason = f"GNU-time worker RSS + parent>{RSS_LIMIT_MIB} MiB"
    if returncode != 0 and stop_reason is None:
        stop_reason = f"{phase} worker exit {returncode}"
    record = {"phase": phase, "wall_seconds": time.monotonic() - started,
              "worker_exit": returncode, "peak_job_tree_rss_mib": peak_kib / 1024.0,
              "gnu_time_maxrss_plus_parent_mib": external_rss / 1024.0,
              "stop_reason": stop_reason or "NONE"}
    if stop_reason:
        raise RuntimeError(json.dumps(record))
    print(f"[R1 phase] {json.dumps(record)}", flush=True)
    return record


def write_sha_sums() -> None:
    targets = [RUNNER, LAUNCHER, RUN_MANIFEST, IDENTITY_RESULT, FEATURES,
               PER_IMAGE, FINAL_RESULT]
    targets.extend(OUT / f"{phase}_{DATE}.{suffix}" for phase in PHASES for suffix in ("json", "log", "time"))
    targets.extend(sorted(PREDICTIONS.glob("*.npy")))
    lines = []
    for path in targets:
        if path.is_file():
            lines.append(f"{sha256_file(path)}  {path.relative_to(ROOT)}")
    temporary = SHA_SUMS.with_name(SHA_SUMS.name + ".tmp")
    with temporary.open("x", encoding="utf-8") as handle:
        handle.write("\n".join(lines) + "\n")
    os.replace(temporary, SHA_SUMS)


def merge_complete(identity: dict, resources: list[dict], static: dict, started: str) -> None:
    prediction_records = read_jsonl(WORK / "prediction_records.jsonl")
    feature_records = read_jsonl(WORK / "feature_records.jsonl")
    lpips_records = read_jsonl(WORK / "lpips_records.jsonl")
    if not (len(prediction_records) == len(feature_records) == len(lpips_records) == NROWS):
        raise ValueError("final merge requires exactly 630 records per phase")
    merged = []
    for index, (prediction, features, lpips_row) in enumerate(zip(prediction_records, feature_records, lpips_records)):
        if prediction["index"] != index or features["index"] != index or lpips_row["index"] != index:
            raise ValueError(f"non-contiguous/misaligned row {index}")
        value = lpips_row["LPIPS"]
        if value is None or not math.isfinite(value):
            raise ValueError(f"missing/non-finite LPIPS at row {index}")
        merged.append({**prediction, **features, **lpips_row})
    temporary = PER_IMAGE.with_name(PER_IMAGE.name + ".tmp")
    with temporary.open("x", encoding="utf-8") as handle:
        for row in merged:
            handle.write(json.dumps(row, sort_keys=True, allow_nan=False) + "\n")
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(temporary, PER_IMAGE)
    fid_summary = read_json(OUT / f"fid_{DATE}.json")
    lpips_summary = read_json(OUT / f"lpips_{DATE}.json")
    fid, lpips_value = fid_summary["FID"], lpips_summary["LPIPS"]
    if identity["identity"] not in {"EQUAL", "NOT_EQUAL"}:
        raise ValueError("identity is not resolved")
    if fid is None or lpips_value is None or not math.isfinite(fid) or not math.isfinite(lpips_value):
        raise ValueError("null/non-finite direct perceptual metric")
    result = {
        "task": "S3-038/reverse-R1", "status": "COMPLETE", "created_utc": utcnow(),
        "started_utc": started, "rule": RULE, "rule_sha256": RULE_SHA256,
        "identity": identity["identity"], "identity_artifact": str(IDENTITY_RESULT.relative_to(ROOT)),
        "identity_artifact_sha256": sha256_file(IDENTITY_RESULT),
        "split": "unregistered HEMIT val512 direct all rows 0..629; no val50 transfer or cross-registration comparison",
        "n": NROWS, "FID": fid, "LPIPS": lpips_value,
        "selected_generator": str(SELECTED), "selected_generator_sha256": SELECTED_SHA,
        "container_used_for_identity_only": str(CONTAINER), "container_sha256": CONTAINER_SHA,
        "h5": str(H5.relative_to(ROOT)), "h5_sha256": H5_SHA,
        "preprocessing": "DAPI mihc[...,2] uint8 -> float32 NCHW /255*2-1; real HE uint8 -> float32 CHW /127.5-1 then (x+1)/2 exactly as eval_offline; no augmentation/crop/resize",
        "fid": fid_summary, "lpips": lpips_summary,
        "prediction_stream": str(PREDICTIONS.relative_to(ROOT)),
        "prediction_count": len(list(PREDICTIONS.glob("*.npy"))),
        "feature_artifact": str(FEATURES.relative_to(ROOT)), "feature_artifact_sha256": sha256_file(FEATURES),
        "per_image_artifact": str(PER_IMAGE.relative_to(ROOT)), "per_image_sha256": sha256_file(PER_IMAGE),
        "static_binding": static, "resources": resources,
        "quality_assessment": "NOT_ASSESSED_MEASUREMENT_ONLY_NO_THRESHOLD_OR_CHECKPOINT_SELECTION",
        "small_n_limitation": "FID/LPIPS are full-val630 diagnostics; 2048-d FID covariance remains small-n; no pathology/reference-standard claim",
    }
    if result["prediction_count"] != NROWS:
        raise ValueError("final prediction count is not 630")
    atomic_json(FINAL_RESULT, result)


def finalize_inconclusive(reason: str, resources: list[dict], started: str) -> None:
    if not IDENTITY_RESULT.exists():
        atomic_json(IDENTITY_RESULT, {
            "task": "S3-038/R1", "identity": "TECHNICAL_UNKNOWN", "created_utc": utcnow(),
            "selected_sha256": SELECTED_SHA, "container_sha256": CONTAINER_SHA,
            "reason": reason, "rule_sha256": RULE_SHA256,
        })
    if not FINAL_RESULT.exists():
        atomic_json(FINAL_RESULT, {
            "task": "S3-038/reverse-R1", "status": "INCONCLUSIVE", "created_utc": utcnow(),
            "started_utc": started, "reason": reason, "rule_sha256": RULE_SHA256,
            "identity": read_json(IDENTITY_RESULT)["identity"], "resources": resources,
            "resume": "FORBIDDEN", "altered_retry": "FORBIDDEN",
            "quality_assessment": "NOT_ASSESSED_MEASUREMENT_ONLY",
        })


def host_gate() -> None:
    values = {}
    for line in Path("/proc/meminfo").read_text().splitlines():
        key, rest = line.split(":", 1)
        values[key] = int(rest.strip().split()[0])
    if values["MemAvailable"] < 800 * 1024 or values["SwapFree"] < 300 * 1024:
        raise RuntimeError("host memory/swap below frozen launch gate")


def execute() -> int:
    assert_outputs_absent()
    host_gate()
    static = check_static_inputs()
    started = utcnow()
    deadline = time.monotonic() + INTERNAL_WALL_SECONDS
    atomic_json(RUN_MANIFEST, {
        "task": "S3-038/reverse-R1", "created_utc": started, "exact_command": "bash scripts/research/s4_r1.sh --execute",
        "interpreter": str(ROOT / ".venv/bin/python"), "runner_sha256": sha256_file(RUNNER),
        "launcher_sha256": sha256_file(LAUNCHER), "static_binding": static,
        "sequence": list(PHASES), "n": NROWS, "rss_limit_mib": RSS_LIMIT_MIB,
        "external_wall_cap_seconds": 12 * 3600, "internal_wall_stop_seconds": INTERNAL_WALL_SECONDS,
        "outputs": [str(path.relative_to(ROOT)) for path in output_paths()],
        "stop": "first complete fixed result or any technical/hash/resource/wall failure; no resume or altered retry",
        "network": False, "gpu": False, "kaggle": False, "test945": "SEALED_NOT_ACCESSED",
    })
    resources = []
    try:
        for phase in PHASES:
            resources.append(run_phase(phase, deadline))
        observed = {str(path): sha256_file(path) for path in (SELECTED, CONTAINER, H5)}
        if observed != {str(SELECTED): SELECTED_SHA, str(CONTAINER): CONTAINER_SHA, str(H5): H5_SHA}:
            raise ValueError("scientific input changed during execution")
        identity = read_json(IDENTITY_RESULT)
        merge_complete(identity, resources, static, started)
        write_sha_sums()
        print(f"[R1 COMPLETE] {FINAL_RESULT}", flush=True)
        return 0
    except Exception as exc:
        reason = str(exc)
        finalize_inconclusive(reason, resources, started)
        write_sha_sums()
        print(f"[R1 INCONCLUSIVE] {reason}", file=sys.stderr, flush=True)
        return 3


def self_test() -> int:
    import numpy as np
    import torch
    assert hashlib.sha256(RULE.encode()).hexdigest() == RULE_SHA256
    left = {"a": torch.tensor([1.0], dtype=torch.float32), "b": torch.zeros((2, 2), dtype=torch.float64)}
    same = {"a": left["a"].clone(), "b": left["b"].clone()}
    assert compare_state_dicts(left, same)["identity"] == "EQUAL"
    changed = {"a": left["a"].clone(), "b": left["b"].clone()}
    changed["a"][0] = 2
    assert compare_state_dicts(left, changed)["identity"] == "NOT_EQUAL"
    assert compare_state_dicts(left, {"a": left["a"]})["identity"] == "NOT_EQUAL"
    assert compare_state_dicts(left, {"a": left["a"], "b": left["b"].float()})["identity"] == "NOT_EQUAL"
    he = np.arange(12, dtype=np.uint8).reshape(1, 2, 2, 3)
    mihc = np.zeros_like(he)
    mihc[..., 2] = 7
    dapi, source, real = real_and_input({"he": he, "mihc": mihc}, 0)
    expected_he = torch.from_numpy(he[0]).permute(2, 0, 1).float() / 127.5 - 1.0
    assert np.array_equal(real, ((expected_he + 1.0) / 2.0).numpy())
    assert torch.equal(source, torch.full((1, 1, 2, 2), 7.0 / 255.0 * 2.0 - 1.0))
    assert np.array_equal(dapi, np.full((2, 2), 7, dtype=np.uint8))
    rng = np.random.default_rng(7)
    features = rng.normal(size=(12, 4)).astype(np.float32)
    assert abs(frechet_distance(features, features.copy())) < 1e-8
    assert frechet_distance(features, features + 1.0) > 0
    assert sha256_array(np.arange(4, dtype=np.uint8)) == hashlib.sha256(bytes(range(4))).hexdigest()
    assert INTERNAL_WALL_SECONDS < 12 * 3600 and NROWS == 630
    print("SELF_TEST PASS: rule, exact identity equality/inequality, manifest/eval preprocessing, synthetic FID, hashes, frozen caps; checkpoint_loads=0 metric_model_loads=0 registered_rows_read=0")
    return 0


def verify_only() -> int:
    static = check_static_inputs()
    check_h5_metadata()
    assert_outputs_absent()
    print(json.dumps({
        "status": "INPUT_HASHES_AND_H5_METADATA_VERIFIED_NO_MODEL_OR_ROW_LOAD",
        "rule_sha256": RULE_SHA256, "n": NROWS,
        "offline_weights": static["metric_weight_files"], "outputs_absent": True,
    }, sort_keys=True))
    return 0


def main() -> int:
    parser = argparse.ArgumentParser()
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--self-test", action="store_true")
    group.add_argument("--verify-only", action="store_true")
    group.add_argument("--execute", action="store_true")
    group.add_argument("--worker", choices=PHASES)
    args = parser.parse_args()
    if args.self_test:
        return self_test()
    if args.verify_only:
        return verify_only()
    if args.execute:
        return execute()
    if os.environ.get("S4_R1_INTERNAL") != DATE:
        raise RuntimeError("workers are internal to the single frozen supervisor")
    return {"identity": worker_identity, "predict": worker_predict,
            "fid": worker_fid, "lpips": worker_lpips}[args.worker]() or 0


if __name__ == "__main__":
    raise SystemExit(main())
