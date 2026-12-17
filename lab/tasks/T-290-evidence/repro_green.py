"""T-290 GREEN evidence: host finalization downgrades raw T-288 U03/U04 PASS/ok to FAIL/error."""
import json, sys
from pathlib import Path
ROOT = Path(r"C:\111\herness")
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from bin import answer_finalization as fin, user_message

T288 = ROOT / "lab/tasks/T-288-evidence"
out = {}
for u in ("U01", "U02", "U03", "U04", "U05", "U06"):
    row = json.loads((T288 / "per-question" / f"row-{u}.json").read_text(encoding="utf-8"))
    before_v = row.get("verdict"); before_k = row.get("kind")
    after_v, reason = fin.finalize_verdict(row.get("answer", ""), before_v, None)
    msg, after_k = user_message.human_message(row.get("answer", ""), after_v, False)
    out[u] = {"before": {"verdict": before_v, "kind": before_k},
              "after_finalization": {"verdict": after_v, "kind": after_k,
                                     "verdict_reason": reason, "user_message": msg[:140]},
              "answer_unchanged_chars": len(row.get("answer", ""))}
    print(u, before_v, before_k, "->", after_v, after_k, "reason=", (reason or {}).get("code"))
print(json.dumps(out, ensure_ascii=False, indent=2))
(Path(__file__).parent / "green-current.json").write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
