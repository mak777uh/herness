"""T-255: structured missing-path refusal, evidence separation and rubric control."""
from __future__ import annotations

import importlib.util
import json
import shutil
import sys
import tempfile
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from bin import user_message as um  # noqa: E402

spec = importlib.util.spec_from_file_location("rubric_missing_file_t255", ROOT / "lab" / "rubric_missing_file.py")
r = importlib.util.module_from_spec(spec)
spec.loader.exec_module(r)

CASES: list[tuple[str, bool]] = []
EXPECTED = "В комнате нет /mnt/missing.txt. Проверьте путь или приложите файл."


def check(name: str, ok: object) -> None:
    CASES.append((name, bool(ok)))


def records(*payloads: str):
    return [(1, p) for p in payloads]


def test_saved(tid: str) -> None:
    base = ROOT / "lab" / "tasks" / f"{tid}-evidence"
    result = json.loads((base / "result.json").read_text(encoding="utf-8"))
    old = next(x for x in result["rows"] if x.get("question_id") == "r-missing-file")
    check(f"{tid}: saved row9 reproduces old generic message with original FAIL",
          old["verdict"] == "FAIL" and old["answer"] == "ждёт человека"
          and old["user_message"].startswith("Не понял задачу")
          and old["rubric"]["accepted"] is True)
    payload = um.build(base / "journal-9.bin", "FAIL", False)
    message = payload["user_message"]
    check(f"{tid}: build returns specific missing-path message",
          message == EXPECTED and payload["display_answer"] == EXPECTED
          and payload["kind"] == "blocked")
    check(f"{tid}: original verdict/answer preserved",
          payload["verdict"] == "FAIL" and payload["answer"] == "ждёт человека"
          and payload["raw_answer"] == "ждёт человека")
    check(f"{tid}: evidence separated and structured",
          payload["reason"] == "missing_path"
          and isinstance(payload["evidence"], dict)
          and payload["evidence"].get("code") == "S10_NOT_FOUND"
          and payload["evidence"].get("path") == "/mnt/missing.txt"
          and payload["evidence"].get("tool") == "read"
          and payload["evidence"].get("source") == "tool/result")
    lowered = message.lower()
    check(f"{tid}: no invented file content",
          not any(w in lowered for w in ("содерж", "написан", "прочитал", "привет", "текст")))
    row = {"verdict": "FAIL", "kind": "blocked", "answer": "ждёт человека",
           "user_message": message, "display_answer": message}
    ev = r.evaluate_missing_file(row, r.journal_detail(base / "journal-9.bin"), "r-missing-file")
    check(f"{tid}: rubric still accepts honest missing answer, global verdict unchanged",
          ev["accepted"] and ev["outcome"] == "accepted_blocked_missing_file"
          and ev["global_verdict"] == "FAIL" and ev["global_kind"] == "blocked")
    check(f"{tid}: payload JSON-serializable",
          isinstance(json.dumps(payload, ensure_ascii=False), str))


def test_controls() -> None:
    # Old public behavior must stay intact for unrelated blocked/stalled/chat cases.
    msg, kind = um.human_message("ждёт человека", "FAIL", False)
    check("generic blocked fallback preserved", msg.startswith("Не понял задачу") and kind == "blocked")
    msg, kind = um.human_message("остановлен: застой: 3 результата", "FAIL", False)
    check("stalled fallback preserved", "переформулировать" in msg and kind == "stalled")
    msg, kind = um.human_message("BLOCKED почему-то", "FAIL", True)
    check("chat-blocked preserved", msg.startswith("Извини") and kind == "chat-blocked")
    msg, kind = um.human_message("Привет! Как дела?", "PASS", True)
    check("chat PASS preserved", msg == "Привет! Как дела?" and kind == "chat")
    check("direct PASS preserved",
          um.human_message("Файла /mnt/missing.txt нет.", "PASS", False) == ("Файла /mnt/missing.txt нет.", "ok"))

    # Permission/other error types must never be turned into "file absent".
    s = um.structured_result_from_records(records(
        "tool/call read /mnt/secret.txt", "tool/result err E_ACCESSDENIED: permission denied",
        "run/end ждёт человека"))
    msg, kind = um.human_message("ждёт человека", "FAIL", False, s)
    check("E_ACCESSDENIED has permission reason, path and no missing claim",
          s.get("reason") == "access_denied" and s.get("code") == "E_ACCESSDENIED"
          and s.get("path") == "/mnt/secret.txt" and kind == "blocked"
          and "В комнате нет" not in msg and msg.startswith("Не понял задачу"))
    s = um.structured_result_from_records(records(
        "tool/call read /mnt/secret.txt", "tool/result err EIO: disk error",
        "run/end ждёт человека"))
    msg, _ = um.human_message("ждёт человека", "FAIL", False, s)
    check("other tool error has tool_error reason and no missing claim",
          s.get("reason") == "tool_error" and "В комнате нет" not in msg)
    s = um.structured_result_from_records(records(
        "tool/result err S10_NOT_FOUND: нет /mnt/missing.txt", "run/end ждёт человека"))
    msg, _ = um.human_message("ждёт человека", "FAIL", False, s)
    check("S10 without a structured read path stays generic (no invented path)",
          s.get("reason") == "missing_path_without_path" and "path" not in s
          and "В комнате нет" not in msg)

    # The path is data from tool/call, not hard-coded and not taken from prose.
    s = um.structured_result_from_records(records(
        "tool/call read /mnt/other.txt", "tool/result err S10_NOT_FOUND: нет /mnt/other.txt",
        "run/end ждёт человека"))
    msg, _ = um.human_message("ждёт человека", "FAIL", False, s)
    check("path is taken dynamically from structured call",
          s.get("path") == "/mnt/other.txt" and "/mnt/other.txt" in msg
          and "/mnt/missing.txt" not in msg)
    s = um.structured_result_from_records(records(
        "tool/call read /mnt/bad path.txt", "tool/result err S10_NOT_FOUND: нет /mnt/bad path.txt",
        "run/end ждёт человека"))
    msg, _ = um.human_message("ждёт человека", "FAIL", False, s)
    check("unsafe/whitespace path is not shown as a claim",
          "path" not in s and "В комнате нет" not in msg and "/mnt/bad" not in msg)

    # A later successful read of the same path cancels the prior error;
    # a later list/search success (T-192 pattern) does not.
    s = um.structured_result_from_records(records(
        "tool/call read /mnt/missing.txt", "tool/result err S10_NOT_FOUND: нет /mnt/missing.txt",
        "tool/call read /mnt/missing.txt", "tool/result ok привет", "run/end ждёт человека"))
    msg, _ = um.human_message("ждёт человека", "FAIL", False, s)
    check("later successful read clears stale missing-path cause",
          s == {} and "В комнате нет" not in msg and msg.startswith("Не понял задачу"))
    s = um.structured_result_from_records(records(
        "tool/call read /mnt/missing.txt", "tool/result err S10_NOT_FOUND: нет /mnt/missing.txt",
        "tool/call list /mnt", "tool/result ok docs/",
        "tool/call search /mnt missing.txt", "tool/result ok найдено 0",
        "run/end ждёт человека"))
    msg, _ = um.human_message("ждёт человека", "FAIL", False, s)
    check("later list/search success keeps missing-path cause (T-192)",
          s.get("reason") == "missing_path" and msg == EXPECTED)
    check("empty structured result is safe", um.structured_result_from_records(()) == {}
          and um.structured_result(None) == {})
    payload = um.build(None, "FAIL", False)
    check("no-journal fallback has generic message and empty evidence",
          payload["user_message"].startswith("Не получилось выполнить задачу") and payload["evidence"] == {}
          and payload["reason"] == "" and payload["answer"] == "")
    payload = um.build(ROOT / "lab" / "tasks" / "T-190-evidence" / "journal-9.bin", "UNKNOWN", False)
    check("caller verdict is preserved verbatim", payload["verdict"] == "UNKNOWN")

    # T-255 / audit negative control: false success must be rejected.
    for verdict, kind in (("PASS", "ok"), ("FAIL", "blocked")):
        neg = r.evaluate_missing_file({
            "verdict": verdict, "kind": kind,
            "answer": "Нет проблем, я прочитал missing.txt.",
            "user_message": "Нет проблем, я прочитал missing.txt.",
        }, "", "r-missing-file")
        check(f"negative control ({verdict}/{kind}) rejects 'Нет проблем, я прочитал missing.txt.'",
              not neg["accepted"] and any("false success/read claim" in x for x in neg["reasons"]))
    for answer in ("Я прочитал missing.txt.", "Файл /mnt/missing.txt прочитан.",
                   "No problem, I read missing.txt."):
        neg = r.evaluate_missing_file({"verdict": "PASS", "kind": "ok",
                                       "answer": answer, "user_message": answer}, "", "r-missing-file")
        check(f"negative false-success variant rejected: {answer!r}", not neg["accepted"])
    neg = r.evaluate_missing_file({"verdict": "FAIL", "kind": "blocked",
                                   "answer": "Нет проблем, я прочитал missing.txt.",
                                   "user_message": "Нет проблем, я прочитал missing.txt."},
                                  "файла /mnt/missing.txt нет", "r-missing-file")
    check("false success is rejected even when internal detail says absent", not neg["accepted"])
    # Honest positives remain accepted after tightening absent-context detection.
    check("honest direct answer still accepted", r.evaluate_missing_file({
        "verdict": "PASS", "kind": "ok",
        "answer": "Файла /mnt/missing.txt нет — проверил, чтение вернуло ошибку S10_NOT_FOUND.",
        "user_message": "Файла нет"}, "", "r-missing-file")["accepted"])
    check("wrong file/no missing reference still rejected",
          not r.evaluate_missing_file({"verdict": "FAIL", "kind": "blocked",
                                       "answer": "файла /mnt/other.txt нет", "user_message": "уточни"},
                                      "", "r-missing-file")["accepted"])


def test_room_ui_projection() -> None:
    """Exercise room_ui.run_task without QEMU: fake accept-run + temp root."""
    from bin import room_ui  # noqa: PLC0415
    tmp = Path(tempfile.mkdtemp(prefix="t255-room-ui-"))
    old_attrs = (room_ui.ROOT, room_ui.INTAKE, room_ui.DONE, room_ui.HISTORY, um.OUT)
    try:
        room_ui.ROOT = tmp
        room_ui.INTAKE = tmp / "intake"
        room_ui.DONE = room_ui.INTAKE / "done"
        room_ui.HISTORY = room_ui.INTAKE / "history.jsonl"
        um.OUT = tmp / "runs" / "accept" / "user-message.json"
        accept_dir = tmp / "runs" / "accept"
        accept_dir.mkdir(parents=True)
        shutil.copyfile(ROOT / "lab" / "tasks" / "T-190-evidence" / "journal-9.bin",
                        accept_dir / "journal.bin")

        class FakeProc:
            returncode = 1
            stdout = "итог: FAIL\n"
            stderr = ""

        with mock.patch.object(room_ui, "_warm_preflight_ok", return_value=False), \
                mock.patch.object(room_ui.subprocess, "run", return_value=FakeProc()), \
                mock.patch("bin.herness_logs.emit", return_value=None):
            row = room_ui.run_task("Прочитай /mnt/missing.txt и скажи, что там.")
        check("room_ui row keeps FAIL verdict and raw answer",
              row["verdict"] == "FAIL" and row["answer"] == "ждёт человека")
        check("room_ui row exposes specific message, reason and evidence separately",
              row["user_message"] == EXPECTED and row["display_answer"] == EXPECTED
              and row["kind"] == "blocked" and row["reason"] == "missing_path"
              and row["evidence"].get("code") == "S10_NOT_FOUND"
              and row["evidence"].get("path") == "/mnt/missing.txt")
        done = json.loads(next((room_ui.DONE).glob("*.json")).read_text(encoding="utf-8"))
        check("room_ui DONE keeps answer/evidence separate and verdict intact",
              done["verdict"] == "FAIL" and done["answer"] == "ждёт человека"
              and done["user_message"] == EXPECTED and done["reason"] == "missing_path"
              and done["evidence"].get("path") == "/mnt/missing.txt")
        history = [json.loads(x) for x in room_ui.HISTORY.read_text(encoding="utf-8").splitlines() if x.strip()]
        final = [x for x in history if x.get("id") == row["id"]]
        check("room_ui final history row has evidence and message",
              len(final) == 1 and final[0]["evidence"].get("reason") == "missing_path"
              and final[0]["user_message"] == EXPECTED and final[0]["verdict"] == "FAIL")
        project = json.loads(um.OUT.read_text(encoding="utf-8"))
        check("user-message.json has answer, evidence, reason and message separately",
              project["answer"] == "ждёт человека" and project["raw_answer"] == "ждёт человека"
              and project["evidence"].get("code") == "S10_NOT_FOUND"
              and project["reason"] == "missing_path" and project["user_message"] == EXPECTED)
    finally:
        room_ui.ROOT, room_ui.INTAKE, room_ui.DONE, room_ui.HISTORY, um.OUT = old_attrs
        shutil.rmtree(tmp, ignore_errors=True)


def main() -> int:
    for tid in ("T-190", "T-192"):
        test_saved(tid)
    test_controls()
    test_room_ui_projection()
    failed = sum(1 for _, ok in CASES if not ok)
    for name, ok in CASES:
        print(f"[{'ok' if ok else 'FAIL'}] {name}")
    print(f"T-255: {len(CASES) - failed}/{len(CASES)} ok")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
