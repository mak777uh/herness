#!/usr/bin/env python3
"""Auto-dispatch loop bridge for DSH lead (T-432).
Runs subagent_pulse --all --json, appends an outbox event to
lab/tasks/executor-autodispatch.jsonl and prints a compact list of executor
assignments + host reminders. It cannot call DSH send_message itself; the lead
wake/session reads the outbox and delivers `send_message(executor, prompt)`.
Exit 0 on success, 1 on error. Idempotent: pulse returns busy for active executors.
"""
from __future__ import annotations
import json, subprocess, sys, datetime
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
PY = sys.executable
OUTBOX = ROOT / "lab/tasks/executor-autodispatch.jsonl"

def run_pulse(args=("--all", "--json")):
    p = subprocess.run([PY, str(ROOT/"bin/subagent_pulse.py"), *args], cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if p.returncode != 0:
        print(p.stderr[-1000:] or p.stdout[-1000:], file=sys.stderr); return None
    try: return json.loads(p.stdout)
    except json.JSONDecodeError:
        print("pulse returned non-JSON output", file=sys.stderr); return None

def main():
    result = run_pulse()
    if result is None: return 1
    now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    rows = result.get("executors", [])
    pending = []
    for row in rows:
        ex = row.get("executor"); assigned = bool(row.get("assigned")); task = row.get("task_id"); aid = row.get("assignment_id"); prompt = row.get("prompt") or row.get("message") or ""
        if assigned and not row.get("duplicate"):
            pending.append({"at": now, "event": "assigned", "executor": ex, "task_id": task, "assignment_id": aid, "needs_lead_send_message": True})
        elif assigned and row.get("duplicate"):
            pending.append({"at": now, "event": "duplicate_busy", "executor": ex, "task_id": task})
        else:
            pending.append({"at": now, "event": row.get("reason", "busy_or_none"), "executor": ex, "task_id": task})
    with OUTBOX.open("a", encoding="utf-8") as fh:
        for r in pending: fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    assigned = [r for r in rows if r.get("assigned") and not r.get("duplicate")]
    print(json.dumps({"at": now, "pulse": {k: result.get(k) for k in ("assigned","reason") if k in result}, "assigned": [{"executor": r.get("executor"), "task_id": r.get("task_id"), "assignment_id": r.get("assignment_id")} for r in assigned], "note": "lead must send_message(executor, prompt) for each assigned row; outbox appended"}, ensure_ascii=False))
    return 0

if __name__ == "__main__": raise SystemExit(main())
