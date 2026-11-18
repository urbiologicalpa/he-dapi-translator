#!/usr/bin/env python3
"""Program ledger CLI: validate, render the board, list ready tasks, set status."""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LEDGER = ROOT / "docs/program/TASKS.json"
BOARD = ROOT / "docs/program/BOARD.md"

STATUSES = {"todo", "in_progress", "review", "done", "blocked", "cancelled"}
STATUS_ORDER = {s: i for i, s in enumerate(
    ["in_progress", "review", "blocked", "todo", "done", "cancelled"])}


def now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def load(path: Path = LEDGER) -> dict:
    return json.loads(path.read_text())


def save(data: dict, path: Path = LEDGER) -> None:
    data["updated_utc"] = now()
    path.write_text(json.dumps(data, indent=2) + "\n")


def find(data: dict, task_id: str) -> dict:
    for task in data["tasks"]:
        if task["id"] == task_id:
            return task
    raise KeyError(f"unknown task {task_id!r}")


def validate(data: dict) -> list[str]:
    errors: list[str] = []
    owners = set(data.get("owners", []))
    ids = [t.get("id") for t in data.get("tasks", [])]
    if len(ids) != len(set(ids)):
        errors.append("duplicate task ids")
    active: dict[str, int] = {}
    for task in data.get("tasks", []):
        tid = task.get("id", "?")
        if task.get("status") not in STATUSES:
            errors.append(f"{tid}: bad status {task.get('status')!r}")
        if task.get("owner") not in owners:
            errors.append(f"{tid}: unknown owner {task.get('owner')!r}")
        if tid in task.get("deps", []):
            errors.append(f"{tid}: depends on itself")
        for dep in task.get("deps", []):
            if dep not in ids:
                errors.append(f"{tid}: missing dep {dep}")
        if task.get("status") == "done" and not task.get("evidence"):
            errors.append(f"{tid}: done without evidence")
        if task.get("status") == "blocked" and not task.get("blocker"):
            errors.append(f"{tid}: blocked without blocker")
        if task.get("status") == "in_progress":
            active[task["owner"]] = active.get(task["owner"], 0) + 1
    limit = int(data.get("wip_limit_per_role", 1))
    for owner, count in active.items():
        if count > limit:
            errors.append(f"{owner}: {count} active tasks > WIP {limit}")
    graph = {t["id"]: list(t.get("deps", [])) for t in data.get("tasks", [])}
    state: dict[str, int] = {}

    def visit(node: str) -> None:
        if state.get(node) == 1:
            errors.append(f"dependency cycle at {node}")
            return
        if state.get(node) == 2:
            return
        state[node] = 1
        for dep in graph.get(node, []):
            visit(dep)
        state[node] = 2

    for node in graph:
        visit(node)
    used = float(data.get("gpu_used_t4h", 0))
    cap = float(data.get("gpu_budget_t4h", 0))
    if used < 0 or used > cap:
        errors.append(f"gpu budget invalid: used {used} cap {cap}")
    return errors


def ready(data: dict) -> list[dict]:
    done = {t["id"] for t in data["tasks"] if t["status"] == "done"}
    active = {t["owner"] for t in data["tasks"] if t["status"] == "in_progress"}
    limit = int(data.get("wip_limit_per_role", 1))
    out = []
    for task in data["tasks"]:
        if task["status"] != "todo":
            continue
        if any(dep not in done for dep in task.get("deps", [])):
            continue
        if limit == 1 and task["owner"] in active:
            continue
        out.append(task)
    return sorted(out, key=lambda t: (t.get("priority", 99), t["id"]))


def render(data: dict) -> str:
    used = float(data.get("gpu_used_t4h", 0))
    cap = float(data.get("gpu_budget_t4h", 0))
    lines = [
        "# Program board",
        "",
        f"Stage: **{data.get('stage')}** | Blueprint: `{data.get('blueprint')}`",
        f"Updated: `{data.get('updated_utc')}` | GPU: **{used:g}/{cap:g} T4h**",
        "",
        "## Tasks",
        "",
        "| ID | Pri | Status | Owner | Task | Evidence |",
        "|---|---:|---|---|---|---|",
    ]
    order = sorted(data["tasks"], key=lambda t: (
        STATUS_ORDER.get(t["status"], 9), t.get("priority", 99), t["id"]))
    for task in order:
        ev = "<br>".join(task.get("evidence") or []) or "-"
        blocker = f"<br>BLOCKER: {task['blocker']}" if task.get("blocker") else ""
        lines.append(
            f"| {task['id']} | {task.get('priority', '-')} | {task['status']} | "
            f"{task['owner']} | {task['title']}{blocker} | {ev} |"
        )
    lines += ["", "## Human gates", "", "| ID | Status | Gate |", "|---|---|---|"]
    for gate in data.get("human_gates", []):
        lines.append(f"| {gate['id']} | {gate['status']} | {gate['title']} |")
    lines += [
        "",
        "## Ready queue",
        "",
        "Run `python3 scripts/program/pm.py next`.",
        "",
        "Canonical rules: `docs/program/README.md`; ledger: `docs/program/TASKS.json`.",
        "",
    ]
    return "\n".join(lines)


def cmd_validate(args: argparse.Namespace) -> int:
    data = load(Path(args.ledger))
    errors = validate(data)
    if errors:
        print(json.dumps({"status": "INVALID", "errors": errors}, indent=2))
        return 1
    print(json.dumps({"status": "VALID", "tasks": len(data["tasks"])}, indent=2))
    return 0


def cmd_board(args: argparse.Namespace) -> int:
    data = load(Path(args.ledger))
    text = render(data)
    if args.write:
        Path(args.board).write_text(text)
        print(f"wrote {args.board}")
    else:
        print(text)
    return 0


def cmd_next(args: argparse.Namespace) -> int:
    data = load(Path(args.ledger))
    tasks = ready(data)
    payload = [
        {"id": t["id"], "owner": t["owner"], "priority": t.get("priority"),
         "title": t["title"]}
        for t in tasks
    ]
    print(json.dumps(payload, indent=2))
    return 0 if payload else 1


def cmd_set(args: argparse.Namespace) -> int:
    path = Path(args.ledger)
    data = load(path)
    task = find(data, args.task)
    if args.status not in STATUSES:
        print(f"bad status {args.status!r}", file=sys.stderr)
        return 2
    if args.status == "done" and not (args.evidence or task.get("evidence")):
        print("refuse: done needs evidence", file=sys.stderr)
        return 2
    if args.status == "blocked" and not args.blocker:
        print("refuse: blocked needs --blocker", file=sys.stderr)
        return 2
    task["status"] = args.status
    if args.owner:
        task["owner"] = args.owner
    if args.evidence:
        task["evidence"] = list(dict.fromkeys(
            list(task.get("evidence") or []) + args.evidence))
    if args.blocker is not None:
        task["blocker"] = args.blocker or None
    if args.status == "in_progress" and not task.get("started_utc"):
        task["started_utc"] = now()
    task["updated_utc"] = now()
    errors = validate(data)
    if errors:
        print(json.dumps({"status": "INVALID", "errors": errors}, indent=2))
        return 1
    save(data, path)
    print(json.dumps({"status": "OK", "task": task["id"],
                      "state": task["status"]}, indent=2))
    return 0


def cmd_budget(args: argparse.Namespace) -> int:
    data = load(Path(args.ledger))
    used = float(data.get("gpu_used_t4h", 0))
    cap = float(data.get("gpu_budget_t4h", 0))
    print(json.dumps({
        "stage": data.get("stage"),
        "gpu_used_t4h": used,
        "gpu_cap_t4h": cap,
        "gpu_remaining_t4h": cap - used,
        "report_threshold_t4h": round(cap * 0.8, 2),
    }, indent=2))
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--ledger", default=str(LEDGER))
    sub = ap.add_subparsers(dest="cmd", required=True)

    sub.add_parser("validate").set_defaults(fn=cmd_validate)

    p_board = sub.add_parser("board")
    p_board.add_argument("--write", action="store_true")
    p_board.add_argument("--board", default=str(BOARD))
    p_board.set_defaults(fn=cmd_board)

    sub.add_parser("next").set_defaults(fn=cmd_next)

    p_set = sub.add_parser("set")
    p_set.add_argument("task")
    p_set.add_argument("status")
    p_set.add_argument("--owner")
    p_set.add_argument("--blocker")
    p_set.add_argument("--evidence", nargs="*")
    p_set.set_defaults(fn=cmd_set)

    sub.add_parser("budget").set_defaults(fn=cmd_budget)

    args = ap.parse_args()
    return args.fn(args)


if __name__ == "__main__":
    raise SystemExit(main())
