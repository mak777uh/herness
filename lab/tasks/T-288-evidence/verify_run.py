#!/usr/bin/env python3
"""T-288: verify preserved six-row run against frozen inputs (read-only)."""
from __future__ import annotations

import hashlib
import json
from datetime import datetime
from pathlib import Path

ROOT = Path(r"C:\111\herness")
EV = ROOT / "lab" / "tasks" / "T-288-evidence"
RUN = EV / "raw-dev" / "20261217-175353"
bank = json.loads((ROOT / "lab" / "reports" / "EXTERNAL-USE-1-HISTORY-BANK.json").read_text(encoding="utf-8"))
dev = [q for q in bank["questions"] if q["split"] == "dev"]
snap = json.loads((EV / "sources-snapshot.json").read_text(encoding="utf-8"))
res = json.loads((RUN / "result.json").read_text(encoding="utf-8-sig"))
rows = res.get("rows") or []
tel_rows = [json.loads(line) for line in (RUN / "telemetry.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]
tel_by_run = {str(t.get("run")): t for t in tel_rows}
checks: list[tuple[str, bool, str]] = []


def ck(name: str, ok: bool, detail: str = "") -> None:
    checks.append((name, bool(ok), detail))
    print(("[ok] " if ok else "[FAIL] ") + name + (f" — {detail}" if detail else ""))


ck("six rows exactly", len(rows) == 6, str(len(rows)))
ck("row ids U01..U06 in order", [r.get("question_id") for r in rows] == [q["id"] for q in dev])
ck("every prompt exact frozen bank wording", all(r.get("task") == dev[i]["text"] for i, r in enumerate(rows)))
ck("prompt hashes match frozen snapshot", all(
    hashlib.sha256(str(rows[i].get("task", "")).encode("utf-8")).hexdigest() == snap["per_question"][q["id"]]["prompt_sha256"]
    for i, q in enumerate(dev)
))
ck("all calls <= 24 budget", all(int(r.get("calls") or 0) <= 24 for r in rows), str([r.get("calls") for r in rows]))
ck("all seconds <= 420 budget", all(float(r.get("seconds") or 0) <= 420 for r in rows), str([r.get("seconds") for r in rows]))
ck("all rows delivered (delivery_failed false)", all(r.get("delivery_failed") is False for r in rows))
ck("all rows have nonempty raw answer", all(str(r.get("answer") or "").strip() for r in rows))
ck("telemetry matches rows", all(str((r.get("telemetry") or {}).get("run")) in tel_by_run for r in rows))
our_tel_ids = {str((r.get("telemetry") or {}).get("run")) for r in rows}
ck("six T-288 run ids in telemetry", len(our_tel_ids) == 6 and all(x in tel_by_run for x in our_tel_ids), str(len(our_tel_ids)))
ck("telemetry file has six T-288 rows plus retained pre-existing rows", len(tel_rows) == 9 and len(tel_by_run) == 9, f"lines={len(tel_rows)}; preexisting={len(tel_by_run)-len(our_tel_ids)}")
ck("telemetry fields consistent with result rows (finished_at timezone normalized)", all(
    all((tel_by_run.get(str((r.get("telemetry") or {}).get("run"))) or {}).get(k) == v
        for k, v in (r.get("telemetry") or {}).items() if k != "finished_at")
    and datetime.fromisoformat(str((r.get("telemetry") or {}).get("finished_at")).replace("Z", "+00:00"))
        == datetime.fromisoformat(str((tel_by_run.get(str((r.get("telemetry") or {}).get("run"))) or {}).get("finished_at")).replace("Z", "+00:00"))
    for r in rows
))
for i, r in enumerate(rows, 1):
    sp = RUN / f"stream-{i}.jsonl"
    jp = RUN / f"journal-{i}.bin"
    events = [json.loads(line) for line in sp.read_text(encoding="utf-8").splitlines() if line.strip()] if sp.exists() else []
    run_ids = {e.get("id") for e in events if e.get("type") == "run_start"}
    tel_run = str((r.get("telemetry") or {}).get("run"))
    ck(f"{r.get('question_id')} stream exists/id matches telemetry", sp.exists() and bool(run_ids) and tel_run in run_ids, f"run={tel_run}; stream_ids={sorted(run_ids)}")
    ck(f"{r.get('question_id')} journal nonempty", jp.exists() and jp.stat().st_size > 0, str(jp.stat().st_size if jp.exists() else 0))
    ck(f"{r.get('question_id')} stream has done event", any(e.get("type") == "done" for e in events), f"last={events[-1].get('type') if events else None}")

ck("frozen docs unchanged after", all(
    (not e["room_present_expected"]) or hashlib.sha256((ROOT / e["local_path"]).read_bytes()).hexdigest() == e["sha256"]
    for e in snap["files"].values()
))
ck("bank unchanged after", hashlib.sha256((ROOT / "lab/reports/EXTERNAL-USE-1-HISTORY-BANK.json").read_bytes()).hexdigest() == snap["bank_sha256"])
ck("history unchanged after", hashlib.sha256((ROOT / "intake/history.jsonl").read_bytes()).hexdigest() == snap["history_sha256"])
ck("lock released", not Path(r"C:\111\herness-lab\ops\harness.lock").exists())
ck("raw temp root removed", not Path(str(res.get("root", ""))).exists())
ck("six per-question answer files present", all((EV / "per-question" / f"answer-{q['id']}.txt").exists() for q in dev))
ck("six per-question stream files present", all((EV / "per-question" / f"stream-{q['id']}.jsonl").exists() for q in dev))
ck("six per-question journal files present", all((EV / "per-question" / f"journal-{q['id']}.bin").exists() for q in dev))

bad = [n for n, ok, _ in checks if not ok]
print(f"T-288 run verification: {len(checks)-len(bad)}/{len(checks)} ok; failed={len(bad)}")
print("raw rows summary:")
for r in rows:
    print(f"  {r.get('question_id')}: verdict={r.get('verdict')} kind={r.get('kind')} calls={r.get('calls')} seconds={r.get('seconds')} http_seconds={r.get('http_seconds')} answer_chars={len(str(r.get('answer') or ''))} first_feedback_ms={r.get('first_feedback_ms')}")
raise SystemExit(1 if bad else 0)
