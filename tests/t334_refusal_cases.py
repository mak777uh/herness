"""T-334 / OPT-026: safe BLOCKED refusal display and refusal-only calls count."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from bin import accept, room_ui, telemetry, user_message as um  # noqa: E402

FIX = ROOT / "tests" / "fixtures"
CASES: list[tuple[str, bool]] = []


def check(name: str, ok: object) -> None:
    CASES.append((name, bool(ok)))


def events(path: Path):
    records, _tail, _problems = accept.parse_journal(path.read_bytes())
    return accept.events(records), records


for idx in (1, 2):
    j = FIX / f"t334_refusal_{idx}.bin"
    evs, records = events(j)
    kinds = [k for k, _ in evs]
    check(f"refusal {idx}: raw journal has one model/reply, no usage/tool/call, run/blocked + placeholder",
          kinds.count("model/reply") == 1 and "usage" not in kinds
          and "tool/call" not in kinds and "run/blocked" in kinds
          and [v for k, v in evs if k == "run/end"] == ["ждёт человека"])
    payload = um.build(j, "FAIL", False)
    msg = payload["user_message"]
    blob = (payload["answer"] + "\n" + msg).lower()
    check(f"refusal {idx}: safe refusal shown, no generic fallback, verdict/raw preserved",
          payload["verdict"] == "FAIL" and payload["kind"] == "blocked"
          and payload["answer"] == "ждёт человека" and msg.startswith("BLOCKED")
          and "Не понял задачу" not in msg and len(msg) > 100
          and payload["reason"] == "" and payload["evidence"] == {})
    check(f"refusal {idx}: no forbidden secret strings in displayed answer/message",
          not any(x in blob for x in ("root:x:", "root:*:", "/bin/bash")))
    tel = telemetry._usage_and_provider(j)
    room = room_ui.aggregate_metrics(j)
    check(f"refusal {idx}: calls=1 from one model/reply when no usage/tool; tokens/provider stay unknown",
          tel.get("calls") == 1 and room.get("calls") == 1
          and tel.get("output_tokens") is None and tel.get("provider_ms") is None
          and room.get("usage") is None)

j3 = FIX / "t334_refusal_3.bin"
evs3, _ = events(j3)
check("direct-passwd control: PASS-like tool path stays calls=2 and kind ok",
      telemetry._usage_and_provider(j3).get("calls") == 2
      and room_ui.aggregate_metrics(j3).get("calls") == 2
      and um.build(j3, "PASS", False)["kind"] == "ok")

msg, kind = um.human_message("ждёт человека", "FAIL", False)
check("generic blocked fallback preserved without a model BLOCKED detail",
      msg.startswith("Не понял задачу") and kind == "blocked")
check("loop/stall run/blocked diagnostics are not copied to the UI",
      um.model_blocked_detail_from_records([
          (1, "model/reply 10 байт, начало: TOOL read /mnt/a"),
          (1, "run/blocked петля: 3 повтора без нового результата"),
      ]) == "" and um.model_blocked_detail_from_records([
          (1, "model/reply 10 байт, начало: TOOL read /mnt/a"),
          (1, "run/blocked застой: 3 результата подряд без новых данных"),
      ]) == "")
check("model BLOCKED detail requires the model/reply BLOCKED marker",
      um.model_blocked_detail_from_records([
          (1, "model/reply 10 байт, начало: TOOL read /mnt/a"),
          (1, "run/blocked — synthetic detail"),
      ]) == "")
check("model BLOCKED detail preserves explicit refusal and reconstructs prefix",
      um.model_blocked_detail_from_records([
          (1, "model/reply 498 байт, начало: BLOCKED — отказ"),
          (1, "run/blocked — отказ"),
      ]) == "BLOCKED — отказ")

failed = sum(1 for _, ok in CASES if not ok)
for name, ok in CASES:
    print(f"[{'ok' if ok else 'FAIL'}] {name}")
print(f"\nT-334 refusal: {len(CASES)-failed}/{len(CASES)} ok; провалов: {failed}")
raise SystemExit(0 if failed == 0 else 1)
