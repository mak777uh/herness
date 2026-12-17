import json
from pathlib import Path
lines = []
for label, d in [("old", "raw-old"), ("fresh", "raw-fresh")]:
    d = Path(__file__).resolve().parent / d
    result = json.loads((d / "result.json").read_text(encoding="utf-8"))
    row = next(x for x in result["rows"] if x["question_id"] == "r-missing-file")
    events = [json.loads(x) for x in (d / "stream-9.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()]
    tool_calls = [e for e in events if e.get("type") == "tool_call"]
    llm = [e.get("call") for e in events if e.get("type") == "llm_start"]
    lines.append(f"{label}: verdict={row.get('verdict')} kind={row.get('kind')} calls={row.get('calls')} seconds={row.get('seconds')} llm_start={llm} tool_calls={tool_calls}")
out = Path(__file__).resolve().parent / "r-missing-file-comparison.txt"
out.write_text("\n".join(lines) + "\n", encoding="utf-8")
print("\n".join(lines))
