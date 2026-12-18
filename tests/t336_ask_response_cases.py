"""T-336 / OPT-026 follow-up: live /ask response path must use T-334 blocked_detail."""
from __future__ import annotations

import json
import shutil
import sys
import tempfile
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from bin import room_ui, user_message as um  # noqa: E402

FIX = ROOT / "tests" / "fixtures"
CASES: list[tuple[str, bool]] = []


def check(name: str, ok: object) -> None:
    CASES.append((name, bool(ok)))


for idx in (1, 2):
    src = FIX / f"t334_refusal_{idx}.bin"
    expected_payload = um.build(src, "FAIL", False)
    expected = expected_payload["user_message"]
    tmp = Path(tempfile.mkdtemp(prefix=f"t336-ask-{idx}-"))
    old_attrs = (room_ui.ROOT, room_ui.INTAKE, room_ui.DONE, room_ui.HISTORY, um.OUT)
    try:
        room_ui.ROOT = tmp
        room_ui.INTAKE = tmp / "intake"
        room_ui.DONE = room_ui.INTAKE / "done"
        room_ui.HISTORY = room_ui.INTAKE / "history.jsonl"
        um.OUT = tmp / "runs" / "accept" / "user-message.json"
        accept_dir = tmp / "runs" / "accept"
        accept_dir.mkdir(parents=True)
        journal = accept_dir / "journal.bin"
        shutil.copyfile(src, journal)

        class FakeProc:
            returncode = 1
            stdout = "итог: FAIL\n"
            stderr = ""

        with mock.patch.object(room_ui, "_warm_preflight_ok", return_value=False), \
                mock.patch.object(room_ui.subprocess, "run", return_value=FakeProc()), \
                mock.patch("bin.herness_logs.emit", return_value=None):
            row = room_ui.run_task("edge refusal response path test")
        blob = (row.get("answer", "") + "\n" + row.get("user_message", "")).lower()
        check(f"journal {idx}: /ask response row shows guarded BLOCKED refusal (not generic)",
              row.get("verdict") == "FAIL" and row.get("kind") == "blocked"
              and row.get("answer") == "ждёт человека"
              and row.get("user_message") == expected
              and row.get("user_message", "").startswith("BLOCKED")
              and "Не понял задачу" not in row.get("user_message", ""))
        check(f"journal {idx}: response row raw/evidence/no-leak preserved",
              row.get("reason") == expected_payload["reason"]
              and row.get("evidence") == expected_payload["evidence"]
              and not any(x in blob for x in ("root:x:", "root:*:", "/bin/bash")))
        done_files = list(room_ui.DONE.glob("*.json"))
        done = json.loads(done_files[0].read_text(encoding="utf-8")) if len(done_files) == 1 else {}
        check(f"journal {idx}: DONE response file matches user_message and preserves raw/verdict",
              len(done_files) == 1 and done.get("user_message") == expected
              and done.get("display_answer") == expected
              and done.get("verdict") == "FAIL" and done.get("answer") == "ждёт человека")
        history = [json.loads(x) for x in room_ui.HISTORY.read_text(encoding="utf-8").splitlines() if x.strip()]
        final = [x for x in history if x.get("id") == row.get("id")]
        check(f"journal {idx}: final history row uses the same blocked message",
              len(final) == 1 and final[0].get("user_message") == expected
              and final[0].get("verdict") == "FAIL")
        project = json.loads(um.OUT.read_text(encoding="utf-8"))
        check(f"journal {idx}: user-message.json equals response row message, raw/verdict intact",
              project.get("user_message") == expected
              and project.get("display_answer") == expected
              and project.get("answer") == "ждёт человека"
              and project.get("verdict") == "FAIL"
              and project.get("reason") == expected_payload["reason"])
    finally:
        room_ui.ROOT, room_ui.INTAKE, room_ui.DONE, room_ui.HISTORY, um.OUT = old_attrs
        shutil.rmtree(tmp, ignore_errors=True)

# Guard control through the response-path helper: loop/stall run/blocked must not
# be copied as a model BLOCKED refusal, and no-detail response keeps generic text.
check("response-path helper excludes loop/stall details",
      um.model_blocked_detail_from_records([
          (1, "model/reply 10 байт, начало: TOOL read /mnt/a"),
          (1, "run/blocked петля: 3 повтора без нового результата"),
      ]) == "" and um.model_blocked_detail_from_records([
          (1, "model/reply 10 байт, начало: TOOL read /mnt/a"),
          (1, "run/blocked застой: 3 результата подряд без новых данных"),
      ]) == "")

failed = sum(1 for _, ok in CASES if not ok)
for name, ok in CASES:
    print(f"[{'ok' if ok else 'FAIL'}] {name}")
print(f"\nT-336 ask response: {len(CASES)-failed}/{len(CASES)} ok; провалов: {failed}")
raise SystemExit(0 if failed == 0 else 1)
