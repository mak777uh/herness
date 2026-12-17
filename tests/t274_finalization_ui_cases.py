"""T-274: UI/room_ui visibility of finalization delivery failure (temp only)."""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from bin import room_ui, user_message as um  # noqa: E402

CASES: list[tuple[str, bool]] = []
FAIL_TEXT = "Не удалось доставить результат прогона в интерфейс. Проверьте соединение и повторите попытку; подробности — в «Деталях»."


def check(name: str, ok: object) -> None:
    CASES.append((name, bool(ok)))


def finalization(run: str, verdict: str, *, delivery_ok: bool, telemetry_ok: bool,
                 delivery_recovered: bool = False, exit_code: int | None = None) -> dict:
    return {
        "run": run,
        "verdict": verdict,
        "execution": {"status": "completed", "verdict": verdict},
        "delivery": {
            "ok": delivery_ok, "status": "recovered" if delivery_recovered else ("delivered" if delivery_ok else "failed"),
            "recovered": delivery_recovered, "error": None if delivery_ok else "OSError: simulated delivery failure",
            "initial_error": "OSError: simulated first failure" if delivery_recovered else None,
        },
        "telemetry": {"ok": telemetry_ok, "status": "ok" if telemetry_ok else "failed",
                      "rc": 0 if telemetry_ok else None, "error": None if telemetry_ok else "RuntimeError: telemetry disk full"},
        "exit_code": exit_code if exit_code is not None else (0 if delivery_ok else 7),
    }


def run_case(td: str, *, rc: int, stdout: str, finalization_content: dict | str | None) -> tuple[dict, str]:
    root = Path(td)
    runs = root / "runs" / "accept"
    runs.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(ROOT / "lab" / "tasks" / "T-190-evidence" / "journal-9.bin", runs / "journal.bin")
    old = (room_ui.ROOT, room_ui.INTAKE, room_ui.DONE, room_ui.HISTORY, um.OUT)
    try:
        room_ui.ROOT = root
        room_ui.INTAKE = root / "intake"
        room_ui.DONE = room_ui.INTAKE / "done"
        room_ui.HISTORY = room_ui.INTAKE / "history.jsonl"
        um.OUT = runs / "user-message.json"

        def fake_run(cmd, **kwargs):
            args = list(cmd)
            criteria = args[args.index("-Criteria") + 1]
            name = Path(criteria).stem
            target = runs / "finalization.json"
            if finalization_content is not None:
                if isinstance(finalization_content, str):
                    target.write_text(finalization_content, encoding="utf-8")
                else:
                    payload = dict(finalization_content)
                    payload["run"] = name
                    target.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
            return subprocess.CompletedProcess(args, rc, stdout, "")

        with mock.patch.object(room_ui, "_warm_preflight_ok", return_value=False), \
                mock.patch.object(room_ui.subprocess, "run", side_effect=fake_run), \
                mock.patch("bin.herness_logs.emit", return_value=None):
            row = room_ui.run_task("Прочитай /mnt/missing.txt и скажи, что там.")
        done_path = next(room_ui.DONE.glob("*.json"))
        done = json.loads(done_path.read_text(encoding="utf-8"))
        return row, done
    finally:
        room_ui.ROOT, room_ui.INTAKE, room_ui.DONE, room_ui.HISTORY, um.OUT = old


def main() -> int:
    # 1. exit 7 + structured finalization.json delivery failure.
    with tempfile.TemporaryDirectory(prefix="t274-exit7-") as td:
        row, done = run_case(
            td, rc=7,
            stdout="итог: FAIL\nпричина: {\"code\":\"FINALIZATION_FAILURE\",\"stage\":\"delivery\",\"retry\":false}\n",
            finalization_content=finalization("x", "FAIL", delivery_ok=False, telemetry_ok=True),
        )
        check("exit7 structured: verdict preserved FAIL", row.get("verdict") == "FAIL")
        check("exit7 structured: human delivery failure message overrides normal message",
              row.get("user_message") == FAIL_TEXT and row.get("display") == FAIL_TEXT
              and row.get("kind") == "delivery-failed")
        diag = str(row.get("diagnostic") or "")
        check("exit7 structured: diagnostic contains FINALIZATION_FAILURE/delivery/source",
              "FINALIZATION_FAILURE" in diag and "delivery=failed" in diag
              and "finalization.json" in diag and "exit=7" in diag and "FAIL" in diag)
        check("exit7 structured: not generic UNKNOWN/false success",
              "UNKNOWN" not in str(row.get("user_message")) and "Не удалось проверить результат" not in str(row.get("user_message")))
        check("exit7 structured: DONE/history row carry failure message, verdict and diagnostic",
              done.get("verdict") == "FAIL" and done.get("user_message") == FAIL_TEXT
              and "FINALIZATION_FAILURE" in str(done.get("diagnostic") or "")
              and done.get("delivery_failed") is True)

    # 2. exit 7 with missing finalization.json: fallback to exit7/FINALIZATION_FAILURE.
    with tempfile.TemporaryDirectory(prefix="t274-missing-") as td:
        row, done = run_case(
            td, rc=7,
            stdout="итог: PASS\nпричина: {\"code\":\"FINALIZATION_FAILURE\",\"stage\":\"delivery\",\"retry\":false}\n",
            finalization_content=None,
        )
        diag = str(row.get("diagnostic") or "")
        check("exit7 missing finalization: stdout verdict PASS preserved", row.get("verdict") == "PASS")
        check("exit7 missing finalization: fallback human failure message distinct",
              row.get("user_message") == FAIL_TEXT and row.get("kind") == "delivery-failed")
        check("exit7 missing finalization: diagnostic notes fallback/exit7/FINALIZATION_FAILURE",
              "FINALIZATION_FAILURE" in diag and "exit=7" in diag
              and ("отсутств" in diag or "поврежд" in diag or "fallback" in diag))
        check("exit7 missing finalization: DONE verdict preserved", done.get("verdict") == "PASS")

    # 3. exit 7 with corrupt finalization.json: same fallback.
    with tempfile.TemporaryDirectory(prefix="t274-corrupt-") as td:
        row, _ = run_case(
            td, rc=7, stdout="итог: FAIL\n",
            finalization_content="{broken json",
        )
        diag = str(row.get("diagnostic") or "")
        check("exit7 corrupt finalization: fallback failure shown, verdict preserved",
              row.get("verdict") == "FAIL" and row.get("user_message") == FAIL_TEXT
              and "FINALIZATION_FAILURE" in diag and "exit=7" in diag and "поврежд" in diag)

    # 4. telemetry-only failure after delivered answer: must NOT show delivery error.
    with tempfile.TemporaryDirectory(prefix="t274-telemetry-") as td:
        row, done = run_case(
            td, rc=0, stdout="итог: FAIL\n",
            finalization_content=finalization("x", "FAIL", delivery_ok=True, telemetry_ok=False),
        )
        check("telemetry-only failure: normal human message, no delivery failure",
              row.get("verdict") == "FAIL" and row.get("user_message") != FAIL_TEXT
              and row.get("display") != FAIL_TEXT and row.get("kind") != "delivery-failed")
        check("telemetry-only failure: no delivery diagnostic/flag",
              not row.get("diagnostic") and row.get("delivery_failed") is not True)
        check("telemetry-only failure: normal message restored from journal (missing path)",
              row.get("user_message") == "В комнате нет /mnt/missing.txt. Проверьте путь или приложите файл.")

    # 5. missing finalization with exit 0: no failure.
    with tempfile.TemporaryDirectory(prefix="t274-no-final-") as td:
        row, _ = run_case(td, rc=0, stdout="итог: FAIL\n", finalization_content=None)
        check("missing finalization + exit0: normal message, no delivery failure",
              row.get("user_message") == "В комнате нет /mnt/missing.txt. Проверьте путь или приложите файл."
              and not row.get("diagnostic") and row.get("delivery_failed") is not True)

    # 6. structured finalization is authoritative: delivery=false even with exit 0.
    with tempfile.TemporaryDirectory(prefix="t274-structured-") as td:
        row, _ = run_case(
            td, rc=0, stdout="итог: PASS\n",
            finalization_content=finalization("x", "PASS", delivery_ok=False, telemetry_ok=True, exit_code=7),
        )
        check("structured delivery failure authoritative even if process code 0",
              row.get("verdict") == "PASS" and row.get("user_message") == FAIL_TEXT
              and "finalization.json" in str(row.get("diagnostic") or ""))

    failed = sum(1 for _, ok in CASES if not ok)
    for name, ok in CASES:
        print(f"[{'ok' if ok else 'FAIL'}] {name}")
    print(f"T-274 Python room_ui: {len(CASES) - failed}/{len(CASES)} ok")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
