#!/usr/bin/env python3
"""Read-only executor liveness report (round 27; OLD-001 shared-state caution).

Reads the board and local artifacts ONLY (no network, no DSH calls, no writes
unless --write is passed). A claimed task is reported active only if there is a
recent real observation (attempt log entry for the task or a closed assignment);
claim time alone is NOT proof that an executor turn is running.

Usage:
  python bin/executor_liveness_report.py --json
  python bin/executor_liveness_report.py --board lab/tasks/board.json --attempts lab/tasks/attempts.jsonl \
      --assignments lab/tasks/executor-assignments.jsonl --now 2026-12-19T22:00:00Z --stale 3600 --json
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.executor_liveness import summarize_claims  # noqa: E402
from core.task_protocol import TaskBoard  # noqa: E402


def _now() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def collect_observations(attempts_path: Path, assignments_path: Path) -> dict[str, list[str]]:
    """Real observations: attempt timestamps + closed assignment timestamps only."""
    obs: dict[str, list[str]] = {}
    if attempts_path.exists():
        for line in attempts_path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            try:
                d = json.loads(line)
            except ValueError:
                continue
            tid, at = d.get("task_id"), d.get("at")
            if isinstance(tid, str) and isinstance(at, str) and tid.strip() and at.strip():
                obs.setdefault(tid, []).append(at)
    if assignments_path.exists():
        for line in assignments_path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            try:
                d = json.loads(line)
            except ValueError:
                continue
            if d.get("event") == "closed":
                tid, at = d.get("task_id"), d.get("closed_at")
                if isinstance(tid, str) and isinstance(at, str) and tid.strip() and at.strip():
                    obs.setdefault(tid, []).append(at)
    return obs


def build_report(board_path: Path, attempts_path: Path, assignments_path: Path, *, now: str | None = None,
                 stale_seconds: float = 3600.0) -> dict:
    board = TaskBoard.load(board_path)
    obs = collect_observations(attempts_path, assignments_path)
    report = summarize_claims(board.tasks, observations_by_task=obs, now=now or _now(), stale_seconds=stale_seconds)
    report["source"] = {"board": str(board_path), "attempts": str(attempts_path), "assignments": str(assignments_path)}
    report["note"] = "claim is not proof of execution; only recent attempt/closed observations count as active"
    return report


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="read-only executor liveness report")
    ap.add_argument("--board", default=str(ROOT / "lab/tasks/board.json"))
    ap.add_argument("--attempts", default=str(ROOT / "lab/tasks/attempts.jsonl"))
    ap.add_argument("--assignments", default=str(ROOT / "lab/tasks/executor-assignments.jsonl"))
    ap.add_argument("--now", default=None)
    ap.add_argument("--stale", type=float, default=3600.0)
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    report = build_report(Path(a.board), Path(a.attempts), Path(a.assignments), now=a.now, stale_seconds=a.stale)
    if a.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        c = report["counts"]
        print(f"claimed={c['claimed_total']} active={c['active']} dead={c['dead']} at {report['at']}")
        for x in report["claims"]:
            print(f"{x['task_id']} owner={x['owner']} liveness={x['liveness']} reason={x['reason']}")
    return 0 if report["counts"]["dead"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
