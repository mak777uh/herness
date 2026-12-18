"""T-335 / HP-42: audit calls semantics against journal, stream and historical rows."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from bin import accept, room_ui, telemetry  # noqa: E402

FIX = ROOT / "tests" / "fixtures"
CASES: list[tuple[str, bool]] = []


def check(name: str, ok: object) -> None:
    CASES.append((name, bool(ok)))


def jc(path: Path) -> dict:
    records, _tail, _problems = accept.parse_journal(path.read_bytes())
    out = {}
    for kind, _ in accept.events(records):
        out[kind] = out.get(kind, 0) + 1
    return out


def stream_counts(path: Path) -> dict:
    out = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        try:
            event = json.loads(line)
        except ValueError:
            continue
        t = event.get("type")
        out[t] = out.get(t, 0) + 1
    return out


# T-295 expected tool-round counts (normal/stalled rows).  T-335 audit: a normal
# PASS row can have one more model/reply/llm_start than calls: the final prose
# synthesis after the tool loop is a model reply, not a tool round.
EXPECTED = {"U01": 3, "U02": 9, "U03": 1, "U04": 3, "U05": 4, "U06": 12,
            "U07": 3, "U08": 3, "U09": 21, "U10": 7, "U11": 1, "U12": 11}
for label, base, rows in (
    ("T-288", ROOT / "lab/tasks/T-288-evidence/per-question", ["U01", "U02", "U03", "U04", "U05", "U06"]),
    ("T-292", ROOT / "lab/tasks/T-292-evidence/per-question", ["U07", "U08", "U09", "U10", "U11", "U12"]),
):
    for u in rows:
        j = base / f"journal-{u}.bin"
        s = base / f"stream-{u}.jsonl"
        counts = jc(j)
        sc = stream_counts(s)
        want = EXPECTED[u]
        model = counts.get("model/reply", 0)
        usage = counts.get("usage", 0)
        tools = counts.get("tool/call", 0)
        got_room = room_ui.aggregate_metrics(j).get("calls")
        got_tel = telemetry._usage_and_provider(j).get("calls")
        check(f"{label} {u}: existing row/room_ui/telemetry calls=%d preserved" % want,
              got_room == want and got_tel == want)
        check(f"{label} {u}: stream llm_start == journal model/reply ({model})",
              sc.get("llm_start", 0) == model)
        check(f"{label} {u}: calls == max(usage={usage}, tool/call={tools}) = {want}",
              max(usage, tools) == want)
        if model != want:
            check(f"{label} {u}: extra llm_start is final prose only (model=%d, calls=%d, tools=%d, usage=%d)" %
                  (model, want, tools, usage),
                  model == want + 1 and tools == want and usage == want)
        else:
            check(f"{label} {u}: no extra final-prose model/reply", model == want)

# T-334: refusal-only exception (no usage/tool) counts its one model reply;
# the direct-passwd tool path keeps calls=2 even though final prose makes 3 replies.
for idx, want, model in ((1, 1, 1), (2, 1, 1), (3, 2, 3)):
    j = FIX / f"t334_refusal_{idx}.bin"
    counts = jc(j)
    got_room = room_ui.aggregate_metrics(j).get("calls")
    got_tel = telemetry._usage_and_provider(j).get("calls")
    check(f"T-334 journal {idx}: refusal/direct calls={want} preserved (model/reply={model})",
          got_room == want and got_tel == want and counts.get("model/reply", 0) == model)
    if idx == 3:
        check("T-334 direct-passwd: final prose makes 3 model replies but calls=tool rounds=2",
              counts.get("tool/call", 0) == 2 and counts.get("usage", 0) == 2
              and counts.get("model/reply", 0) == 3)

# Static source audit: stream llm_start is a journal projection, not an
# independent HTTP-attempt counter; transport retries live in model.rs.
stream_src = (ROOT / "bin/stream_base.py").read_text(encoding="utf-8")
model_src = (ROOT / "core-rs/src/model.rs").read_text(encoding="utf-8")
check("stream llm_start is derived from model/reply only",
      'elif payload.startswith("model/reply "):' in stream_src
      and '_append({"type": "llm_start", "call": calls, "model": model})' in stream_src)
check("transport retries collapse into one completed model turn and unknown usage",
      "for attempt in 0..3" in model_src and "self.retried = true" in model_src
      and "if self.retried" in model_src and "self.usage = None" in model_src)

failed = sum(1 for _, ok in CASES if not ok)
for name, ok in CASES:
    print(f"[{'ok' if ok else 'FAIL'}] {name}")
print(f"\nT-335 calls semantics: {len(CASES)-failed}/{len(CASES)} ok; провалов: {failed}")
raise SystemExit(0 if failed == 0 else 1)
