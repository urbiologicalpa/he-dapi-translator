"""Build blinded, randomized reader packs and verify no leakage."""
from __future__ import annotations

import csv
import hashlib
import json
import random
import shutil
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable

from .protocol import sha256_obj

FORBIDDEN_PUBLIC_TOKENS = (
    "real",
    "synthetic",
    "synth",
    "ground_truth",
    "groundtruth",
    "prediction",
    "checkpoint",
    "model_id",
    "he2dapi",
    "dapi2he",
)

FORWARD_COLUMNS = [
    "rater_id",
    "session",
    "display_order",
    "case_uid",
    "slot",
    "nuclear_visibility_1to7",
    "separability_1to7",
    "count_estimate",
    "false_nuclei_0to5",
    "artifact_severity_1to5",
    "display_issue_yes_no",
    "confidence_1to3",
    "action",
    "free_text",
]

REVERSE_COLUMNS = [
    "rater_id",
    "session",
    "display_order",
    "case_uid",
    "slot",
    "nuclear_preservation_1to7",
    "morphology_plausibility_1to7",
    "hallucination_present_yes_no",
    "hallucination_type",
    "artifact_severity_1to5",
    "saturation_blank_yes_no",
    "confidence_1to3",
    "action",
    "free_text",
]

GENERIC_COLUMNS = [
    "rater_id",
    "session",
    "display_order",
    "case_uid",
    "slot",
    "direction",
    "task_scores_json",
    "action",
    "confidence_1to3",
    "evidence_refs",
    "free_text",
]


class PackError(RuntimeError):
    """Raised when a pack is malformed or leaks the key."""


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


@dataclass(frozen=True)
class CaseSpec:
    case_id: str
    group_id: str
    real: str
    synth: str
    stratum: str = ""
    direction: str = ""
    control_type: str = "in_domain"


def _normalise_case(raw: dict, index: int) -> CaseSpec:
    if not isinstance(raw, dict):
        raise PackError(f"manifest case {index} must be an object")
    case_id = raw.get("case_id", raw.get("id", f"case_{index:04d}"))
    group_id = raw.get("group_id", raw.get("group", case_id))
    real = raw.get("real_path", raw.get("real"))
    synth = raw.get("synth_path", raw.get("synth", raw.get("synthetic")))
    if not real or not synth:
        raise PackError(f"case {case_id!r} needs real_path and synth_path")
    return CaseSpec(
        case_id=str(case_id),
        group_id=str(group_id),
        real=str(real),
        synth=str(synth),
        stratum=str(raw.get("stratum", "")),
        direction=str(raw.get("direction", "")),
        control_type=str(raw.get("control_type") or "in_domain"),
    )


def load_manifest(path: str | Path) -> list[CaseSpec]:
    """Load a JSON list, a JSON object with `cases`, or a JSONL manifest."""
    path = Path(path)
    if not path.exists():
        raise PackError(f"manifest not found: {path}")
    text = path.read_text()
    raw_cases: Iterable[Any]
    try:
        parsed = json.loads(text)
    except json.JSONDecodeError:
        parsed = None
    if isinstance(parsed, list):
        raw_cases = parsed
    elif isinstance(parsed, dict):
        raw_cases = parsed.get("cases")
        if not isinstance(raw_cases, list):
            raise PackError("manifest object must contain a `cases` list")
    else:
        raw_cases = [json.loads(line) for line in text.splitlines() if line.strip()]
    cases = [_normalise_case(raw, i) for i, raw in enumerate(raw_cases)]
    if not cases:
        raise PackError("manifest is empty")
    ids = [case.case_id for case in cases]
    if len(ids) != len(set(ids)):
        raise PackError("manifest has duplicate case_id values")
    for case in cases:
        if Path(case.real).resolve() == Path(case.synth).resolve():
            raise PackError(f"case {case.case_id!r} has identical real/synth paths")
    return cases


def _write_csv(path: Path, columns: list[str], rows: list[dict]) -> None:
    with path.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow(row)


def _copy_case_files(case: CaseSpec, uid: str, root: Path) -> tuple[str, str]:
    dest = root / "cases" / uid
    dest.mkdir(parents=True, exist_ok=True)
    a_suffix = Path(case.real).suffix or ".png"
    b_suffix = Path(case.synth).suffix or ".png"
    a_path = dest / f"A{a_suffix}"
    b_path = dest / f"B{b_suffix}"
    shutil.copy2(case.real, a_path)
    shutil.copy2(case.synth, b_path)
    return str(a_path.relative_to(root)), str(b_path.relative_to(root))


def _public_rows(cases: list[CaseSpec], direction: str) -> list[dict]:
    if direction not in {"he2dapi", "dapi2he", "both", "bidirectional"}:
        raise PackError(f"invalid direction: {direction}")
    mixed = direction in {"both", "bidirectional"}
    for case in cases:
        if case.direction and not mixed and case.direction != direction:
            raise PackError(
                f"case {case.case_id!r} direction {case.direction!r} does not match pack {direction!r}"
            )
    strata = sorted({case.stratum for case in cases if case.stratum})
    stratum_code = {value: f"S{i + 1:02d}" for i, value in enumerate(strata)}
    return [
        {
            "stratum_code": stratum_code.get(case.stratum, ""),
            "case": case,
        }
        for case in cases
    ]


def _columns_for(direction: str) -> list[str]:
    if direction == "he2dapi":
        return FORWARD_COLUMNS
    if direction == "dapi2he":
        return REVERSE_COLUMNS
    return GENERIC_COLUMNS


def build_pack(
    manifest: str | Path,
    out_dir: str | Path,
    seed: int,
    direction: str = "he2dapi",
    copy_files: bool = False,
    n_readers: int = 3,
    washout_days: int = 21,
) -> dict:
    """Build a blinded pack. `copy_files=True` removes original filenames."""
    if washout_days < 21:
        raise PackError("washout_days must be >= 21")
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    cases = load_manifest(manifest)
    if n_readers < 1:
        raise PackError("n_readers must be >= 1")
    if copy_files:
        (out_dir / "cases").mkdir(parents=True, exist_ok=True)

    rng = random.Random(seed)
    ordered = list(cases)
    rng.shuffle(ordered)
    public = _public_rows(ordered, direction)

    real_in_a = [True] * (len(ordered) // 2) + [False] * (len(ordered) - len(ordered) // 2)
    rng.shuffle(real_in_a)

    key_cases: list[dict] = []
    public_rows: list[dict] = []
    for index, (entry, real_first) in enumerate(zip(public, real_in_a), start=1):
        case = entry["case"]
        uid = f"{direction[:3].upper()}-{index:04d}"
        if copy_files:
            a_path, b_path = _copy_case_files(case, uid, out_dir)
        else:
            a_path = case.real if real_first else case.synth
            b_path = case.synth if real_first else case.real
        public_rows.append(
            {
                "case_uid": uid,
                "A": a_path,
                "B": b_path,
                "stratum_code": entry["stratum_code"],
            }
        )
        key_cases.append(
            {
                "case_uid": uid,
                "case_id": case.case_id,
                "group_id": case.group_id,
                "stratum": case.stratum,
                "control_type": case.control_type,
                "A": "real" if real_first else "synthetic",
                "B": "synthetic" if real_first else "real",
                "real_path": case.real,
                "synth_path": case.synth,
            }
        )

    _write_csv(
        out_dir / "cases.csv",
        ["case_uid", "A", "B", "stratum_code"],
        public_rows,
    )

    readers: list[dict] = []
    for i in range(1, n_readers + 1):
        first_slot = "A" if i % 2 == 1 else "B"
        second_slot = "B" if first_slot == "A" else "A"
        readers.append(
            {
                "rater_id": f"R{i:02d}",
                "role": "pathologist",
                "session_1_slot": first_slot,
                "session_2_slot": second_slot,
                "washout_days": washout_days,
                "session_1_utc": "",
                "session_2_utc": "",
            }
        )
    _write_csv(
        out_dir / "readers.csv",
        [
            "rater_id",
            "role",
            "session_1_slot",
            "session_2_slot",
            "washout_days",
            "session_1_utc",
            "session_2_utc",
        ],
        readers,
    )

    columns = _columns_for(direction)
    scoring_rows: list[dict] = []
    schedule_rows: list[dict] = []
    for reader in readers:
        for session in (1, 2):
            slot = reader[f"session_{session}_slot"]
            order = list(public_rows)
            rng.shuffle(order)
            for display_order, row in enumerate(order, start=1):
                schedule_rows.append(
                    {
                        "rater_id": reader["rater_id"],
                        "session": session,
                        "display_order": display_order,
                        "case_uid": row["case_uid"],
                        "slot": slot,
                        "image": row[slot],
                        "stratum_code": row["stratum_code"],
                    }
                )
                scoring_rows.append(
                    {
                        "rater_id": reader["rater_id"],
                        "session": session,
                        "display_order": display_order,
                        "case_uid": row["case_uid"],
                        "slot": slot,
                        **{column: "" for column in columns if column not in {"rater_id", "session", "display_order", "case_uid", "slot"}},
                    }
                )
    _write_csv(
        out_dir / "schedule.csv",
        ["rater_id", "session", "display_order", "case_uid", "slot", "image", "stratum_code"],
        schedule_rows,
    )
    _write_csv(out_dir / "scoring_sheet.csv", columns, scoring_rows)

    key = {
        "direction": direction,
        "seed": seed,
        "warning": "Sealed key. Do not open until all scoring is complete and locked.",
        "created_utc": utc_now(),
        "manifest_sha256": hashlib.sha256(Path(manifest).read_bytes()).hexdigest(),
        "manifest_payload_sha256": sha256_obj([case.__dict__ for case in cases]),
        "model_identity": {},
        "cases": key_cases,
    }
    (out_dir / "key.json").write_text(json.dumps(key, indent=2) + "\n")

    metadata = {
        "pack_id": f"{direction}-{seed}",
        "direction": direction,
        "seed": seed,
        "created_utc": utc_now(),
        "n_cases": len(cases),
        "n_readers": len(readers),
        "copy_files": copy_files,
        "washout_days": washout_days,
        "key_sha256": hashlib.sha256((out_dir / "key.json").read_bytes()).hexdigest(),
    }
    (out_dir / "pack.json").write_text(json.dumps(metadata, indent=2) + "\n")

    verify_blinding(out_dir)
    return metadata


def _read_csv(path: Path) -> list[dict]:
    if not path.exists():
        raise PackError(f"missing pack file: {path}")
    with path.open(newline="") as handle:
        return list(csv.DictReader(handle))


def verify_blinding(pack_dir: str | Path) -> dict:
    """Fail if reader-facing files contain the key or model identity."""
    pack_dir = Path(pack_dir)
    for name in ("cases.csv", "readers.csv", "schedule.csv", "scoring_sheet.csv"):
        _read_csv(pack_dir / name)
    key_path = pack_dir / "key.json"
    if not key_path.exists():
        raise PackError(f"missing sealed key: {key_path}")
    key = json.loads(key_path.read_text())
    model_identity = key.get("model_identity") or {}
    tokens = list(FORBIDDEN_PUBLIC_TOKENS)
    if isinstance(model_identity, dict):
        tokens.extend(str(value) for value in model_identity.values() if value)

    findings: list[dict] = []
    for name in ("cases.csv", "readers.csv", "schedule.csv", "scoring_sheet.csv"):
        for row_index, row in enumerate(_read_csv(pack_dir / name), start=1):
            for column, value in row.items():
                if column in {"free_text", "evidence_refs"}:
                    continue
                text = str(value).lower()
                for token in tokens:
                    token_text = str(token).lower()
                    if token_text and token_text in text:
                        findings.append(
                            {
                                "file": name,
                                "row": row_index,
                                "column": column,
                                "token": token_text,
                            }
                        )
    if findings:
        raise PackError(f"blinding check failed: {json.dumps(findings[:5])}")
    return {
        "status": "PASS",
        "case_uid_count": len(_read_csv(pack_dir / "cases.csv")),
        "reader_count": len(_read_csv(pack_dir / "readers.csv")),
        "key_sha256": hashlib.sha256(key_path.read_bytes()).hexdigest(),
    }
