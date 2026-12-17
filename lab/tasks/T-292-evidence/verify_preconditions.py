#!/usr/bin/env python3
"""T-292: verify frozen holdout snapshot/questions and temp-only preconditions."""
from __future__ import annotations

import hashlib
import json
import socket
from pathlib import Path

ROOT = Path(r"C:\111\herness")
EV = ROOT / "lab" / "tasks" / "T-292-evidence"


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


bank = json.loads((ROOT / "lab" / "reports" / "EXTERNAL-USE-1-HISTORY-BANK.json").read_text(encoding="utf-8"))
snap = json.loads((EV / "sources-snapshot.json").read_text(encoding="utf-8"))
qdoc = json.loads((EV / "questions-holdout.json").read_text(encoding="utf-8"))
hold = [q for q in bank["questions"] if q["split"] == "holdout"]
dev = [q for q in bank["questions"] if q["split"] == "dev"]
checks: list[tuple[str, bool, str]] = []


def ck(name: str, ok: bool, detail: str = "") -> None:
    checks.append((name, bool(ok), detail))
    print(("[ok] " if ok else "[FAIL] ") + name + (f" — {detail}" if detail else ""))


ck("bank sha frozen", sha(ROOT / "lab/reports/EXTERNAL-USE-1-HISTORY-BANK.json") == snap["bank_sha256"] == "50f7f4c43480a285c3124091cbdb01d5ea74ffd02e13308e0596ff689caff577")
ck("history sha unchanged", sha(ROOT / "intake/history.jsonl") == snap["history_sha256"] == "e5c10f3714b3ed5c67ad612597262f5a10722868fd4bd89a4f82c7df23ee450e")
ck("T-288 frozen snapshot unchanged", sha(ROOT / "lab/tasks/T-288-evidence/sources-snapshot.json") == snap["t288_snapshot_file_sha256"])
ck("frozen documents unchanged", all(
    (not e["room_present_expected"]) or (e["local_path"] and sha(ROOT / e["local_path"]) == e["sha256"])
    for e in snap["files"].values()
), f"snapshot={snap['frozen_snapshot_sha256']}")
ck("all overlapping files equal T-288 frozen hashes", all(
    (not e["t288_frozen_sha256"]) or e["t288_frozen_match"] is True
    for e in snap["files"].values()
))
ck("only expected missing are lab ISSUES/board", sorted(p for p, e in snap["files"].items() if not e["room_present_expected"]) == ["/mnt/lab/ISSUES.md", "/mnt/lab/tasks/board.json"])
ck("only delta is documented RECOVERY", [d["room_path"] for d in snap.get("deltas_vs_t287_bank_snapshot", [])] == ["/mnt/docs/RECOVERY.md"])
ck("exactly six holdout questions in bank", [q["id"] for q in hold] == ["U07", "U08", "U09", "U10", "U11", "U12"])
ck("questions file exactly six holdout in order", [q["id"] for q in qdoc["questions"]] == ["U07", "U08", "U09", "U10", "U11", "U12"])
ck("all prompts exact bank wording", all(q["prompt"] == hold[i]["text"] for i, q in enumerate(qdoc["questions"])))
ck("all questions suite=rough", all(q.get("suite") == "rough" for q in qdoc["questions"]))
ck("no dev prompt/id in questions file", not any(d["id"] in [q["id"] for q in qdoc["questions"]] or d["text"] in [q["prompt"] for q in qdoc["questions"]] for d in dev))
ck("questions expected files match bank", all(q["expected_files"] == hold[i]["expected_files"] for i, q in enumerate(qdoc["questions"])))
ck("snapshot has 10 expected path entries", len(snap["files"]) == 10)
ck("HEAD is caa8fdd8", snap["git_head"].startswith("caa8fdd8"))
ck("T-290 host finalization file present", (ROOT / "bin/answer_finalization.py").is_file())


def port_free(port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(0.5)
        return s.connect_ex(("127.0.0.1", port)) != 0


ck("port 8792 free", port_free(8792))
ck("port 8797 free", port_free(8797))
ck("active 8791 listening (untouched)", not port_free(8791))
ck("single-flight lock absent", not Path(r"C:\111\herness-lab\ops\harness.lock").exists())
bad = [n for n, ok, _ in checks if not ok]
print(f"T-292 preconditions file checks: {len(checks)-len(bad)}/{len(checks)} ok")
raise SystemExit(1 if bad else 0)
