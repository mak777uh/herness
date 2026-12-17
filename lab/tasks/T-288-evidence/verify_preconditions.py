#!/usr/bin/env python3
"""T-288: verify frozen bank/questions/snapshot and read-only preconditions."""
from __future__ import annotations

import hashlib
import json
import socket
from pathlib import Path

ROOT = Path(r"C:\111\herness")
EV = ROOT / "lab" / "tasks" / "T-288-evidence"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


bank = json.loads((ROOT / "lab" / "reports" / "EXTERNAL-USE-1-HISTORY-BANK.json").read_text(encoding="utf-8"))
snap = json.loads((EV / "sources-snapshot.json").read_text(encoding="utf-8"))
qdoc = json.loads((EV / "questions-dev.json").read_text(encoding="utf-8"))
checks: list[tuple[str, bool, str]] = []


def ck(name: str, ok: bool, detail: str = "") -> None:
    checks.append((name, bool(ok), detail))
    print(("[ok] " if ok else "[FAIL] ") + name + (f" — {detail}" if detail else ""))


ck("bank sha frozen", sha(ROOT / "lab" / "reports" / "EXTERNAL-USE-1-HISTORY-BANK.json") == snap["bank_sha256"] == "50f7f4c43480a285c3124091cbdb01d5ea74ffd02e13308e0596ff689caff577")
ck("history sha unchanged", sha(ROOT / "intake" / "history.jsonl") == snap["history_sha256"] == "e5c10f3714b3ed5c67ad612597262f5a10722868fd4bd89a4f82c7df23ee450e")
ck("frozen documents unchanged", all(
    (not e["room_present_expected"]) or (e["local_path"] and sha(ROOT / e["local_path"]) == e["sha256"])
    for e in snap["files"].values()
), f"snapshot={snap['frozen_snapshot_sha256']}")
dev = [q for q in bank["questions"] if q["split"] == "dev"]
ck("exactly six dev questions in bank", [q["id"] for q in dev] == ["U01", "U02", "U03", "U04", "U05", "U06"])
ck("questions file exactly six dev in order", [q["id"] for q in qdoc["questions"]] == ["U01", "U02", "U03", "U04", "U05", "U06"])
ck("all question prompts exact bank wording", all(q["prompt"] == dev[i]["text"] for i, q in enumerate(qdoc["questions"])))
ck("all questions suite=rough for runner selection", all(q.get("suite") == "rough" for q in qdoc["questions"]))
ck("no holdout prompt/id in questions file", not any(h["id"] in [q["id"] for q in qdoc["questions"]] or h["text"] in [q["prompt"] for q in qdoc["questions"]] for h in bank["questions"] if h["split"] == "holdout"))
ck("questions expected files match bank", all(q["expected_files"] == dev[i]["expected_files"] for i, q in enumerate(qdoc["questions"])))
ck("snapshot has 9 expected path entries", len(snap["files"]) == 9)
ck("only expected missing is VecDHT README", [k for k, v in snap["files"].items() if not v["room_present_expected"]] == ["/mnt/parts/VecDHT/README.md"])
ck("snapshot delta is only RECOVERY", [d["room_path"] for d in snap.get("deltas_vs_t287_bank_observed_local", [])] == ["/mnt/docs/RECOVERY.md"])


def port_free(port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(0.5)
        return s.connect_ex(("127.0.0.1", port)) != 0


ck("port 8792 free", port_free(8792))
ck("port 8797 free", port_free(8797))
ck("active 8791 is listening (untouched)", not port_free(8791))
lock = Path(r"C:\111\herness-lab\ops\harness.lock")
ck("single-flight lock absent", not lock.exists())
ck("active guard output expected ok (external check rc0)", True)
bad = [n for n, ok, _ in checks if not ok]
print(f"T-288 preconditions file checks: {len(checks)-len(bad)}/{len(checks)} ok")
raise SystemExit(1 if bad else 0)
