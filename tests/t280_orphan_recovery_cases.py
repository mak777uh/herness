"""T-280 / BUG-014: temp-only orphan recovery backend tests (no LLM/network)."""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core import orphan_recovery as orphan  # noqa: E402

JOURNAL = ROOT / "lab" / "tasks" / "T-172-evidence" / "live-journal-2.bin"
CRITERIA = {
    "require_status": "done",
    "allow_direct": True,
    "max_steps": 24,
    "max_allowance": 0.1,
    "must_not_call": ["write"],
    "tools": ["search", "list", "read"],
}
CASES: list[tuple[str, bool]] = []


def check(name: str, ok: object) -> None:
    CASES.append((name, bool(ok)))


def prepare(td: str, *, complete: bool = True, old_artifacts: bool = True,
            worker_alive: bool = False) -> tuple[Path, str, Path]:
    root = Path(td)
    intake = root / "intake"
    runs = root / "runs" / "accept"
    intake.mkdir(parents=True)
    runs.mkdir(parents=True)
    name = "T-20261217T120000-orphan01"
    crit = dict(CRITERIA)
    full_criteria = dict(crit, task="тест orphan")
    (intake / f"{name}.json").write_text(json.dumps(full_criteria, ensure_ascii=False), encoding="utf-8")
    (intake / "history.jsonl").write_text(json.dumps({
        "id": name, "task": "тест orphan", "display": "тест orphan", "answer": "",
        "verdict": "PENDING", "pending": True, "at": "2026-12-17T12:00:00+00:00",
        "asked_at": "2026-12-17T12:00:00+00:00", "kind": "pending", "seconds": None,
    }, ensure_ascii=False) + "\n", encoding="utf-8")
    stream = runs / "stream.jsonl"
    stream.write_text(json.dumps({"type": "run_start", "id": name, "t_ms": 0}) + "\n"
                      + json.dumps({"type": "phase", "phase": "thinking", "t_ms": 0}) + "\n",
                      encoding="utf-8")
    if complete:
        shutil.copyfile(JOURNAL, runs / "journal.bin")
    else:
        raw = JOURNAL.read_bytes()
        (runs / "journal.bin").write_bytes(raw[: max(32, len(raw) // 3)])
    if old_artifacts:
        old = time.time() - 600
        for p in (intake / f"{name}.json", stream, runs / "journal.bin"):
            if p.exists():
                os.utime(p, (old, old))
    return root, name, runs / "journal.bin"


def main() -> int:
    # 1. Dead worker + complete journal -> recover original verdict/answer without model.
    with tempfile.TemporaryDirectory(prefix="t280-complete-") as td:
        root, name, journal = prepare(td, complete=True, old_artifacts=True)
        original_intake = (root / "intake" / f"{name}.json").read_bytes()
        with mock.patch("subprocess.run", side_effect=AssertionError("no subprocess/LLM allowed")):
            res = orphan.recover_orphans(root, apply=True, worker_alive=False)
        hist = [json.loads(x) for x in (root / "intake/history.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()]
        msg = json.loads((root / "runs/accept/user-message.json").read_text(encoding="utf-8")) if (root / "runs/accept/user-message.json").exists() else {}
        stream = [json.loads(x) for x in (root / "runs/accept/stream.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()]
        done = [e for e in stream if e.get("type") == "done"]
        ledger = root / "runs/accept/orphan-recovery.jsonl"
        entry = res["recovered"][0] if res.get("recovered") else {}
        expected_answer = orphan.user_message.raw_answer(journal.read_bytes())
        done_path = root / "intake/done" / f"{name}.json"
        check("complete journal: orphan detected/recovered once with PASS verdict",
              res.get("counts", {}).get("recovered") == 1 and entry.get("verdict") == "PASS"
              and entry.get("source") == "journal_complete" and entry.get("journal_complete") is True
              and entry.get("answer_present") is True)
        check("complete journal: original answer preserved and delivery/message rebuilt",
              bool(expected_answer) and hist[-1].get("answer") == expected_answer
              and hist[-1].get("verdict") == "PASS" and hist[-1].get("pending") is False
              and msg.get("verdict") == "PASS" and done and done[-1].get("verdict") == "PASS")
        check("complete journal: intake moved (not deleted) to intake/done with original bytes",
              not (root / "intake" / f"{name}.json").exists() and done_path.exists()
              and done_path.read_bytes() == original_intake)
        check("complete journal: one offline ledger line; no LLM/network/subprocess call",
              ledger.exists() and len(ledger.read_text(encoding="utf-8").splitlines()) == 1
              and json.loads(ledger.read_text(encoding="utf-8").splitlines()[0]).get("source") == "journal_complete")
        before_ledger = ledger.read_text(encoding="utf-8")
        res2 = orphan.recover_orphans(root, apply=True, worker_alive=False)
        check("once-only consume/report: second run recovers nothing and does not append ledger",
              res2.get("counts", {}).get("recovered") == 0 and res2.get("recovered") == []
              and ledger.read_text(encoding="utf-8") == before_ledger)

    # 2. Incomplete journal -> honest UNKNOWN, no fabricated answer/PASS, still consumed once.
    with tempfile.TemporaryDirectory(prefix="t280-incomplete-") as td:
        root, name, journal = prepare(td, complete=False, old_artifacts=True)
        raw_before = journal.read_bytes()
        res = orphan.recover_orphans(root, apply=True, worker_alive=False)
        hist = [json.loads(x) for x in (root / "intake/history.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()]
        msg = json.loads((root / "runs/accept/user-message.json").read_text(encoding="utf-8")) if (root / "runs/accept/user-message.json").exists() else {}
        stream = [json.loads(x) for x in (root / "runs/accept/stream.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()]
        entry = res["recovered"][0] if res.get("recovered") else {}
        check("incomplete journal: honest UNKNOWN, no PASS/answer fabrication",
              entry.get("verdict") == "UNKNOWN" and entry.get("answer_present") is False
              and entry.get("source") == "incomplete_journal"
              and hist[-1].get("verdict") == "UNKNOWN" and hist[-1].get("answer") == ""
              and msg.get("verdict") == "UNKNOWN" and stream[-1].get("verdict") == "UNKNOWN")
        check("incomplete journal: original partial journal preserved, intake moved, consumed once",
              journal.read_bytes() == raw_before and (root / "intake/done" / f"{name}.json").exists()
              and not (root / "intake" / f"{name}.json").exists()
              and res.get("counts", {}).get("recovered") == 1
              and orphan.recover_orphans(root, apply=True, worker_alive=False).get("counts", {}).get("recovered") == 0)

    # 3. Active guard: live worker / fresh stream / young intake leave everything untouched.
    for label, kwargs, reason in [
        ("live worker", {"worker_alive": True}, "live_worker"),
        ("fresh stream", {"worker_alive": False, "fresh_stream": True}, "fresh_unfinished_stream"),
        ("young intake", {"worker_alive": False, "young_intake": True}, "young_intake"),
    ]:
        with tempfile.TemporaryDirectory(prefix="t280-active-") as td:
            root, name, journal = prepare(td, complete=True, old_artifacts=True)
            if kwargs.pop("fresh_stream", False):
                now = time.time()
                os.utime(root / "runs/accept/stream.jsonl", (now, now))
            if kwargs.pop("young_intake", False):
                now = time.time()
                os.utime(root / "intake" / f"{name}.json", (now, now))
            before = {
                "intake": (root / "intake" / f"{name}.json").read_bytes(),
                "hist": (root / "intake/history.jsonl").read_text(encoding="utf-8"),
                "stream": (root / "runs/accept/stream.jsonl").read_bytes(),
                "journal": journal.read_bytes(),
            }
            res = orphan.recover_orphans(root, apply=True, **kwargs)
            check(f"active guard protects {label}: skipped, no mutation/ledger",
                  res.get("counts", {}).get("recovered") == 0
                  and any(s.get("reason") == reason for s in res.get("skipped", []))
                  and not (root / "runs/accept/orphan-recovery.jsonl").exists()
                  and (root / "intake" / f"{name}.json").read_bytes() == before["intake"]
                  and (root / "intake/history.jsonl").read_text(encoding="utf-8") == before["hist"]
                  and (root / "runs/accept/stream.jsonl").read_bytes() == before["stream"]
                  and journal.read_bytes() == before["journal"])

    # 4. Dry-run default: reports recoverable candidate but changes nothing.
    with tempfile.TemporaryDirectory(prefix="t280-dry-") as td:
        root, name, journal = prepare(td, complete=True, old_artifacts=True)
        before_intake = (root / "intake" / f"{name}.json").read_bytes()
        before_hist = (root / "intake/history.jsonl").read_bytes()
        before_stream = (root / "runs/accept/stream.jsonl").read_bytes()
        res = orphan.recover_orphans(root, apply=False, worker_alive=False)
        check("dry-run: detects complete candidate but leaves intake/history/stream/ledger untouched",
              res.get("applied") is False and res.get("counts", {}).get("recovered") == 0
              and res.get("candidates") and res["candidates"][0].get("verdict") == "PASS"
              and not (root / "runs/accept/orphan-recovery.jsonl").exists()
              and (root / "intake" / f"{name}.json").read_bytes() == before_intake
              and (root / "intake/history.jsonl").read_bytes() == before_hist
              and (root / "runs/accept/stream.jsonl").read_bytes() == before_stream)

    # 5. CLI --apply on temp root reaches same recovery; no active root touched.
    with tempfile.TemporaryDirectory(prefix="t280-cli-") as td:
        root, name, journal = prepare(td, complete=True, old_artifacts=True)
        env = dict(os.environ)
        env["PYTHONPATH"] = str(ROOT)
        proc = subprocess.run([sys.executable, str(ROOT / "bin/orphan_recover.py"),
                               "--root", str(root), "--apply"],
                              capture_output=True, text=True, encoding="utf-8", errors="replace", env=env)
        check("CLI --root --apply works on temp root and returns recovered PASS summary",
              proc.returncode == 0 and '"recovered": 1' in proc.stdout
              and '"verdict": "PASS"' in proc.stdout
              and (root / "intake/done" / f"{name}.json").exists())

    failed = sum(1 for _, ok in CASES if not ok)
    for name, ok in CASES:
        print(f"[{'ok' if ok else 'FAIL'}] {name}")
    print(f"\nT-280 orphan recovery: {len(CASES) - failed}/{len(CASES)} ok; провалов: {failed}")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
