"""T-161: owner answers written by the UI are readable by Python backend/CLI.

UI-format: `{type:"answer", card_id, call_id, state, answers, answered_at,
actor:"owner", delivery}`; history-only cards may precede it with a `card`
event. Python `state=skipped` has no top-level `skipped` flag — must still read.
"""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.ask_user import QuestionCardStore

CHECKS = []


def check(name, condition, detail=""):
    CHECKS.append((name, bool(condition), "" if condition else str(detail)[:300]))


def append(path: Path, value: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(value, ensure_ascii=False) + "\n")


def main():
    td = Path(tempfile.mkdtemp(prefix="herness-ask-ui-cases-"))
    store = QuestionCardStore(td)
    card = store.create_card([
        {"id": "q1", "prompt": "Выбор?", "options": [{"label": "A"}, {"label": "B"}]},
        {"id": "q2", "prompt": "Свой ответ?", "allow_custom": True},
    ], task_id="T-161")
    # Shape written by Rust UI submit_answer (owner event; delivery + callId).
    delivery = {"kind": "answer_to_pending_question", "tool": "ask_user",
                "callId": card["call_id"], "card_id": card["card_id"],
                "answers": [{"id": "q1", "selected": ["B"], "custom": "", "skipped": False},
                            {"id": "q2", "selected": [], "custom": "custom-ok", "skipped": False}],
                "answered_at": "unix-1797448965", "actor": "owner"}
    append(store.path, {"type": "answer", "card_id": card["card_id"], "call_id": card["call_id"],
                        "state": "answered", "answers": delivery["answers"],
                        "answered_at": delivery["answered_at"], "actor": "owner",
                        "delivery": delivery})
    got = store.list_cards()
    check("Python store reads UI owner answer by card_id",
          len(got) == 1 and got[0]["state"] == "answered" and got[0]["call_id"] == card["call_id"])
    check("selected + custom preserved", got[0]["answers"][0]["selected"] == ["B"]
          and got[0]["answers"][1]["custom"] == "custom-ok")
    pending = store.pending_deliveries()
    check("Python backend reads delivery/callId/card_id",
          len(pending) == 1 and pending[0]["callId"] == card["call_id"]
          and pending[0]["card_id"] == card["card_id"])

    # Skip from UI/Python has state=skipped; top-level skipped may be absent (Python store).
    skip_card = store.create_card([{"id": "q3", "prompt": "Пропуск?", "options": ["Да", "Нет"]}])
    append(store.path, {"type": "answer", "card_id": skip_card["card_id"],
                        "call_id": skip_card["call_id"], "state": "skipped",
                        "answers": [{"id": "q3", "selected": [], "custom": "", "skipped": True}],
                        "answered_at": "2026-12-16T22:00:00+00:00", "actor": "owner"})
    skipped = store.get(skip_card["card_id"])
    check("Python store: state=skipped without top-level skipped → skipped",
          skipped is not None and skipped["state"] == "skipped")

    # History-only card: UI appends card event before answer; Python reads both.
    hist = td / "history-root"
    hp = hist / "lab/ask-user/cards.jsonl"
    hist_card = {"card_id": "qcard-history", "call_id": "ask-history", "state": "open",
                 "owner_only": True, "answers": [],
                 "questions": [{"id": "q", "prompt": "History?", "options": [{"label": "X"}],
                                "multi_select": False, "allow_custom": True}]}
    append(hp, {"type": "card", "card": hist_card})
    append(hp, {"type": "answer", "card_id": "qcard-history", "call_id": "ask-history",
                "state": "answered",
                "answers": [{"id": "q", "selected": ["X"], "custom": "", "skipped": False}],
                "answered_at": "unix-1", "actor": "owner"})
    read = QuestionCardStore(hist).get("qcard-history")
    check("history-only UI card event + answer readable in Python",
          read is not None and read["state"] == "answered")

    cli = subprocess.run(
        [sys.executable, str(ROOT / "bin/ask_user_cards.py"), "--root", str(td), "list", "--all"],
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30,
    )
    try:
        rows = json.loads(cli.stdout or "[]")
    except ValueError:
        rows = []
    check("CLI list --all exits 0 and shows call_id/card_id/state",
          cli.returncode == 0 and len(rows) == 2
          and any(r.get("call_id") == card["call_id"] and r.get("state") == "answered" for r in rows)
          and any(r.get("card_id") == skip_card["card_id"] and r.get("state") == "skipped" for r in rows), cli.stderr)

    passed = sum(1 for _, ok, _ in CHECKS if ok)
    failed = [name for name, ok, _ in CHECKS if not ok]
    for name, ok, detail in CHECKS:
        print(("OK  " if ok else "FAIL") + " " + name + ((" :: " + detail) if not ok and detail else ""))
    print(f"T-161 ask-ui-python: {passed}/{len(CHECKS)} checks passed")
    return 0 if not failed else 1


if __name__ == "__main__":
    raise SystemExit(main())
