#!/usr/bin/env python3
"""T-287: read-only verification of the history-sourced bank."""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

ROOT = Path(r"C:\111\herness")
BANK = ROOT / "lab" / "reports" / "EXTERNAL-USE-1-HISTORY-BANK.json"
MD = ROOT / "lab" / "reports" / "EXTERNAL-USE-1-HISTORY-BANK.md"
HIST = ROOT / "intake" / "history.jsonl"
ROOM = ROOT / "lab" / "room.json"

doc = json.loads(BANK.read_text(encoding="utf-8"))
md = MD.read_text(encoding="utf-8")
history_bytes = HIST.read_bytes()
history_sha = hashlib.sha256(history_bytes).hexdigest()
rows = [json.loads(line) for line in history_bytes.decode("utf-8").splitlines() if line.strip()]

checks: list[tuple[str, bool]] = []


def ck(name: str, ok: bool, detail: str = "") -> None:
    checks.append((name, bool(ok)))
    print(("[ok] " if ok else "[FAIL] ") + name + (f" — {detail}" if detail else ""))


qs = doc.get("questions", [])
ck("schema", doc.get("schema") == "herness.external-use-1.history-bank.v1")
ck("12 questions", len(qs) == 12, str(len(qs)))
ck("ids unique", len({q["id"] for q in qs}) == 12)
ck("texts distinct", len({q["text"] for q in qs}) == 12)
from collections import Counter
ck("split 6/6", Counter(q["split"] for q in qs) == {"dev": 6, "holdout": 6})
ck("types 4/4/2/2", Counter(q["type"] for q in qs) == {"single": 4, "cross": 4, "missing": 2, "ambiguous": 2})
ck("history sha matches bank snapshot", history_sha == doc["history_source"]["sha256"] == "e5c10f3714b3ed5c67ad612597262f5a10722868fd4bd89a4f82c7df23ee450e")
ck("history rows 41", len(rows) == 41 == doc["history_source"]["rows"])
ck("history unchanged by build", doc["history_source"].get("read_only_verified_unchanged") is True)
ck("source at/id present", all(q["source"].get("at") and q["source"].get("id") for q in qs))
ck("all source ids provenance present", all(q["source"].get("occurrences") for q in qs))
ck("verbatim exact wording", all(q["text"] == q["original_text"] for q in qs if q["provenance"] == "verbatim_history"))
ck("original text preserved for replacements", all(q.get("original_text") and q["original_text"] in [r.get("task") for r in rows] for q in qs))
ck("source row/at/id points at original row", all(
    rows[q["source"]["row"] - 1].get("task") == q["original_text"]
    and rows[q["source"]["row"] - 1].get("at") == q["source"]["at"]
    and rows[q["source"]["row"] - 1].get("id") == q["source"]["id"]
    for q in qs
))
ck("all 10 substantive prompt groups used", len({q["history_prompt_group"] for q in qs}) == 10)
ck("dev/holdout source groups disjoint", not (set(q["history_prompt_group"] for q in qs if q["split"] == "dev") & set(q["history_prompt_group"] for q in qs if q["split"] == "holdout")))
ck("no excluded/synthetic-probe text selected", all(q["text"] not in [r.get("task") for r in rows if len(str(r.get("task", ""))) <= 100] for q in qs))
ck("expected files nonempty", all(q["expected_files"] for q in qs))
ck("missing expected paths declared", all(q.get("expected_missing_files") is not None for q in qs))
ck("dev specs count 6", len(doc.get("dev_task_specs", [])) == 6)
ck("dev specs map exactly dev question ids", {s["question_id"] for s in doc["dev_task_specs"]} == {q["id"] for q in qs if q["split"] == "dev"})
ck("dev specs prompts match questions", all(s["prompt"] == next(q["text"] for q in qs if q["id"] == s["question_id"]) for s in doc["dev_task_specs"]))
ck("holdout absent from dev specs", not any(s["question_id"] in {q["id"] for q in qs if q["split"] == "holdout"} for s in doc["dev_task_specs"]))
ck("run plan not run", doc["run_plan"]["status"] == "not_run_in_T287")
ck("markdown has 12 ids and dev specs", all(q["id"] in md for q in qs) and all(s["spec_id"] in md for s in doc["dev_task_specs"]))

# Expected files against room manifest (read-only): root README/NOT-CLAIMED,
# docs copy (incl. docs/STATUS.md), lab/parts are not copied.
room = json.loads(ROOM.read_text(encoding="utf-8"))
copy = room.get("copy", {})
ck("room manifest copies README/NOT-CLAIMED/docs", all(k in copy for k in ("README.md", "NOT-CLAIMED.md", "docs")))


def room_present(room_path: str) -> bool:
    if room_path == "/mnt/README.md":
        return (ROOT / "README.md").is_file()
    if room_path == "/mnt/NOT-CLAIMED.md":
        return (ROOT / "NOT-CLAIMED.md").is_file()
    if room_path == "/mnt/STATUS.md":
        return (ROOT / "docs" / "STATUS.md").is_file()
    if room_path.startswith("/mnt/docs/"):
        return (ROOT / "docs" / room_path[len("/mnt/docs/"):]).is_file()
    return False  # lab/ and parts/ are not in room copy manifest


for q in qs:
    expected_present = [p for p in q["expected_files"] if room_present(p)]
    expected_absent = [p for p in q["expected_files"] if not room_present(p)]
    declared_absent = q.get("expected_missing_files", [])
    ck(f"{q['id']} expected file availability matches missing declaration",
       set(expected_absent) == set(declared_absent),
       f"present={expected_present} absent={expected_absent}")

# Verify no secret-looking material in bank text/originals.
patterns = [r"sk-[A-Za-z0-9_-]{12,}", r"gh[pousr]_[A-Za-z0-9]{20,}", r"AKIA[0-9A-Z]{16}",
            r"(?i)bearer\s+[A-Za-z0-9._-]{12,}", r"(?i)api[_-]?key\s*[:=]", r"(?i)password\s*[:=]",
            r"(?i)secret\s*[:=]", r"-----BEGIN [A-Z ]*PRIVATE KEY-----",
            r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"]
hits = [(q["id"], pat) for q in qs for pat in patterns if re.search(pat, q["text"] + "\n" + q.get("original_text", ""))]
ck("no secret-pattern hits", not hits, str(hits[:3]))

failed = [name for name, ok in checks if not ok]
print(f"T-287 bank verification: {len(checks) - len(failed)}/{len(checks)} ok; failed={len(failed)}")
raise SystemExit(1 if failed else 0)
