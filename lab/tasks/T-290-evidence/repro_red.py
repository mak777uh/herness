"""T-290 RED reproduction (pre-fix): T-288 U03/U04 journals pass current accept/finalization."""
import json, sys
from pathlib import Path
ROOT = Path(r"C:\111\herness")
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from bin import accept, user_message

T288 = ROOT / "lab/tasks/T-288-evidence"
qs = {q["id"]: q for q in json.loads((T288 / "questions-dev.json").read_text(encoding="utf-8"))["questions"]}
out = {}
for u in ("U01", "U03", "U04", "U05"):
    q = qs[u]
    crit = {"task": q["prompt"], "require_status": "done", "allow_direct": True,
            "max_steps": 24, "max_allowance": 0.1, "must_not_call": ["write"],
            "tools": ["search", "list", "read"]}
    journal = (T288 / "per-question" / f"journal-{u}.bin").read_bytes()
    records, tail, problems = accept.parse_journal(journal)
    ok, rows = accept.check(crit, records)
    answer = (T288 / "per-question" / f"answer-{u}.txt").read_text(encoding="utf-8")
    msg, kind = user_message.human_message(answer, "PASS" if ok else "FAIL", False)
    out[u] = {"accept_ok": ok, "rows": [list(r) for r in rows], "human_kind_if_PASS": kind,
              "human_message_preview": msg[:100], "answer_repr": repr(answer[:90])}
    print(u, "accept_ok=", ok, "human_kind=", kind, "status_rows=", [r for r in rows if "статус" in r[0]])
    print(" ", [r for r in rows if not r[1]])
print(json.dumps(out, ensure_ascii=False, indent=2))
(Path(__file__).parent / "red-current.json").write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
