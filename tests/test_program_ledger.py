"""Tests for the program ledger CLI (no GPU, no network)."""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "program_pm", ROOT / "scripts/program/pm.py")
PM = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(PM)


def _ledger(tmp_path: Path, **overrides) -> Path:
    data = json.loads((ROOT / "docs/program/TASKS.json").read_text())
    data.update(overrides)
    path = tmp_path / "TASKS.json"
    path.write_text(json.dumps(data))
    return path


def test_repo_ledger_is_valid() -> None:
    assert PM.validate(PM.load(ROOT / "docs/program/TASKS.json")) == []


def test_duplicate_ids_rejected(tmp_path: Path) -> None:
    path = _ledger(tmp_path)
    data = json.loads(path.read_text())
    data["tasks"].append(dict(data["tasks"][0]))
    assert PM.validate(data)


def test_cycle_rejected() -> None:
    data = PM.load(ROOT / "docs/program/TASKS.json")
    data["tasks"][0]["deps"] = ["S1-002"]
    data["tasks"][1]["deps"] = ["S1-001"]
    assert any("cycle" in e for e in PM.validate(data))


def test_done_requires_evidence() -> None:
    data = PM.load(ROOT / "docs/program/TASKS.json")
    task = data["tasks"][0]
    task["status"] = "done"
    task["evidence"] = []
    assert any("without evidence" in e for e in PM.validate(data))


def test_ready_respects_deps_and_wip() -> None:
    data = PM.load(ROOT / "docs/program/TASKS.json")
    for task in data["tasks"]:
        task["status"] = "done"
    data["tasks"][0]["status"] = "todo"
    data["tasks"][1]["status"] = "todo"
    data["tasks"][1]["deps"] = [data["tasks"][0]["id"]]
    ids = [t["id"] for t in PM.ready(data)]
    assert data["tasks"][0]["id"] in ids
    assert data["tasks"][1]["id"] not in ids


def test_next_owner_not_double_booked() -> None:
    data = PM.load(ROOT / "docs/program/TASKS.json")
    for task in data["tasks"]:
        task["status"] = "todo"
        task["deps"] = []
    data["tasks"][0]["status"] = "in_progress"
    owner = data["tasks"][0]["owner"]
    ready = PM.ready(data)
    assert all(t["owner"] != owner for t in ready)
