"""T-295 / BUG-026 regression: calls metric must count actual tool/model rounds in stalled runs."""
from __future__ import annotations
import hashlib, json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from bin import room_ui, telemetry  # noqa: E402

FIX = ROOT / "tests/fixtures"
T288 = ROOT / "lab/tasks/T-288-evidence/per-question"
T292 = ROOT / "lab/tasks/T-292-evidence/per-question"
CASES = []


def check(name, ok):
    CASES.append((name, bool(ok)))


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


u09_j = FIX / "t295_u09_journal.bin"
u09_s = FIX / "t295_u09_stream.jsonl"
u06_j = FIX / "t295_u06_journal.bin"
u06_s = FIX / "t295_u06_stream.jsonl"
check("U09/U06 raw fixtures are exact copies of T-292/T-288 raw journal+stream", 
      sha(u09_j) == sha(T292 / "journal-U09.bin") and sha(u09_s) == sha(T292 / "stream-U09.jsonl")
      and sha(u06_j) == sha(T288 / "journal-U06.bin") and sha(u06_s) == sha(T288 / "stream-U06.jsonl"))

source = (ROOT / "lab/tasks/T-292-evidence/per-question/row-U09.json")
row09 = json.loads(source.read_text(encoding="utf-8"))
source06 = (ROOT / "lab/tasks/T-288-evidence/per-question/row-U06.json")
row06 = json.loads(source06.read_text(encoding="utf-8"))
check("U09 reported row/telemetry calls was 20 before fix (regression fixture)", row09.get("calls") == 20)
check("U06 reported row/telemetry calls was 11 before fix (same stalled pattern)", row06.get("calls") == 11)

m09 = room_ui.aggregate_metrics(u09_j)
t09 = telemetry._usage_and_provider(u09_j)
m06 = room_ui.aggregate_metrics(u06_j)
t06 = telemetry._usage_and_provider(u06_j)
check("room_ui U09 stalled calls = 21 (was 20), matches raw tool rounds/llm_start", m09.get("calls") == 21)
check("telemetry U09 stalled calls = 21 (was 20)", t09.get("calls") == 21)
check("room_ui U06 stalled calls = 12 (was 11)", m06.get("calls") == 12)
check("telemetry U06 stalled calls = 12 (was 11)", t06.get("calls") == 12)
check("U09 usage/context fields remain from 20 usage events, not fabricated", m09.get("calls") == 21 and isinstance(m09.get("usage"), dict) and t09.get("output_tokens") is not None)

# Every T-288/T-292 raw row except stalled rows has reported calls equal to
# max(usage, tool/call); U03 direct no-tool stays 1. Normal PASS/error rows unchanged.
from bin import accept  # noqa: E402
expected = {"U01": 3, "U02": 9, "U03": 1, "U04": 3, "U05": 4, "U06": 12,
            "U07": 3, "U08": 3, "U09": 21, "U10": 7, "U11": 1, "U12": 11}
for label, base in (("T-288", T288), ("T-292", T292)):
    for u, want in expected.items():
        if (label == "T-288" and u not in ("U01", "U02", "U03", "U04", "U05", "U06")) or (label == "T-292" and u in ("U01", "U02", "U03", "U04", "U05", "U06")):
            continue
        j = base / f"journal-{u}.bin"
        records, _t, _p = accept.parse_journal(j.read_bytes())
        evs = accept.events(records)
        usage = sum(1 for k, _ in evs if k == "usage")
        toolcalls = sum(1 for k, _ in evs if k == "tool/call")
        got_room = room_ui.aggregate_metrics(j).get("calls")
        got_tel = telemetry._usage_and_provider(j).get("calls")
        check(f"{label} {u}: room_ui calls={want} (usage={usage}, toolcalls={toolcalls})", got_room == want)
        check(f"{label} {u}: telemetry calls={want}", got_tel == want)

check("metrics_from_usage_payloads direct usage-only still calls=1", room_ui.metrics_from_usage_payloads([
    "usage " + json.dumps({"step": 0, "spent": 0, "metrics": {"model": "m"}})
])["calls"] == 1)
check("empty metrics still calls=0", room_ui.metrics_from_usage_payloads([])["calls"] == 0)
check("no usage but tool/call lower bound gives calls=2, usage stays None", room_ui.metrics_from_usage_payloads([], tool_calls=2)["calls"] == 2 and room_ui.metrics_from_usage_payloads([], tool_calls=2)["usage"] is None)

failed = sum(1 for _, ok in CASES if not ok)
for name, ok in CASES:
    print(f"[{'ok' if ok else 'FAIL'}] {name}")
print(f"\nT-295 calls metric: {len(CASES)-failed}/{len(CASES)} ok; провалов: {failed}")
raise SystemExit(0 if failed == 0 else 1)
