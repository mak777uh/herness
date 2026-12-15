"""E-0155 JOURNAL-USAGE-R1 (№9): числа структурой, не прозой.

RED на baseline c9757b9 (research/outputs/JOURNAL-USAGE-R1-RED.txt):
бюджет продолжения восстанавливался парсингом русской прозы —
split("потрачено ") внутри if let без else (loopmod.rs): смена
формулировки записи step давала молчаливый 0, и продолжение получало
удвоенный бюджет. Прогноз RED: ровно 2/7 rc=1 — зелёные на baseline
(3) регресс-контроль полного lib (его зелёность ДО правки и есть
предмет) и (6) типизация журнала (словарь писателя — core/*.py,
Rust-писатель вне контура E-0116); красные (1)(2) фильтры находят 0
новых тестов, (4) проза-парсер ещё в resume, (5) usage call-site нет,
(7) манифест 134 != 135.

GREEN: писатель кладёт ОБЕ записи на каждом шаге (проза — контракт
accept.py, F-MONEY-2; usage {\"step\":N,\"spent\":X} — типизированный
носитель), resume_state читает ТОЛЬКО usage и fail-closed (битый
JSON/нет полей/знак → Err «resume refused», не 0; шаги без usage →
Err — бюджет не удваивается молча), переименованная проза не меняет
resume (тест-дефект задачи №9). Плюс механика подписи кадра
owner-ключом core-rs/src/ownersig.rs (ed25519 без новых зависимостей;
ключ НЕ создаётся — №32 blocked, NC-019 остаётся правдой).

Запуск: python tests/test_journal_usage.py
Windows: Rust-контур через WSL (тот же контракт, что у manifest:
CLEAN из bin/rust_tests.py + CARGO_NET_OFFLINE + rustup run stable);
POSIX: cargo напрямую. Без QEMU, сети, сборки гостей. CLEAN выполняется
один раз перед первым cargo-вызовом (правки исходника между вызовами
suite не происходят); далее те же артефакты — DrvFs-ловушка (F-BUILD-1)
закрыта первым прогоном.
"""

from __future__ import annotations

import json
import hashlib
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from bin import rust_tests  # noqa: E402 — CLEAN и wsl_path: единственный источник

RESULTS: list[tuple[bool, str]] = []

EXPECTED_USAGE_TESTS = 5   # journal_usage_r1_* в loopmod.rs (фильтр — счёт = контракт)
EXPECTED_OWNERSIG_TESTS = 3 # ownersig_r1_* в ownersig.rs
EXPECTED_MANIFEST_PYTHON = 151


def check(flag: bool, message: str) -> None:
    RESULTS.append((bool(flag), message))


def run_cargo(root: Path, args: str, clean: bool, timeout: int = 900) -> tuple[int, str]:
    """Единый Rust-контур: CLEAN (DrvFs mtime) один раз + offline + rustup, как manifest."""
    core_wsl = rust_tests.wsl_path(root / "core-rs")
    prefix = f"{rust_tests.CLEAN} && " if clean else ""
    script = f"cd '{core_wsl}' && {prefix}CARGO_NET_OFFLINE=true rustup run stable cargo {args}"
    if sys.platform == "win32":
        command = ["wsl", "-d", "Ubuntu", "--exec", "bash", "-lc", script]
    else:
        command = ["bash", "-lc", script]
    try:
        proc = subprocess.run(command, capture_output=True, timeout=timeout)
        return proc.returncode, (proc.stdout + proc.stderr).decode("utf-8", errors="replace")
    except (OSError, subprocess.SubprocessError) as exc:
        return 127, f"CARGO-ABSENT/ошибка запуска: {type(exc).__name__}: {exc}"


def run_python(script: str) -> tuple[int, str]:
    try:
        proc = subprocess.run([sys.executable, script], cwd=ROOT, capture_output=True,
                              timeout=200)
        return proc.returncode, (proc.stdout + proc.stderr).decode("utf-8", errors="replace")
    except (OSError, subprocess.SubprocessError) as exc:
        return 127, f"ошибка запуска: {type(exc).__name__}: {exc}"


def failures_of(output: str) -> int:
    """Сумма failed по всем строкам «test result:»."""
    return sum(int(m.group(1)) for m in re.finditer(r"test result: .*?(\d+) failed", output))


def passed_of(output: str) -> int:
    matched = re.search(r"test result: ok\. (\d+) passed", output)
    return int(matched.group(1)) if matched else 0


def main() -> int:
    loopmod = (ROOT / "core-rs" / "src" / "loopmod.rs").read_text(encoding="utf-8")

    # 1. Фильтрованный прогон: ровно 5 journal_usage_r1-тестов, 0 провалено.
    #    CLEAN здесь: первый cargo-вызов после правки исходника обязан пересобрать.
    rc, out = run_cargo(ROOT, "test --release --lib journal_usage_r1 -- --test-threads=1", clean=True)
    passed = passed_of(out)
    check(rc == 0 and passed == EXPECTED_USAGE_TESTS and failures_of(out) == 0,
          f"journal_usage_r1-тестов {passed}/{EXPECTED_USAGE_TESTS}, провалено {failures_of(out)} (rc={rc})")

    # 2. Механика подписи кадра: ровно 3 ownersig_r1-теста (тот же бинарь, без пересборки).
    rc, out = run_cargo(ROOT, "test --release --lib ownersig_r1 -- --test-threads=1", clean=False)
    passed = passed_of(out)
    check(rc == 0 and passed == EXPECTED_OWNERSIG_TESTS and failures_of(out) == 0,
          f"ownersig_r1-тестов {passed}/{EXPECTED_OWNERSIG_TESTS}, провалено {failures_of(out)} (rc={rc})")

    # 3. Полный lib-прогон: старые тесты не сломаны (на baseline этот же прогон зелёный —
    #    регрессия здесь была бы потерей). Существующие фикстуры обновлены по контракту.
    rc, out = run_cargo(ROOT, "test --release --lib -- --test-threads=1", clean=False, timeout=1200)
    check(rc == 0 and failures_of(out) == 0,
          f"полный lib-прогон без провалов (rc={rc}, failed={failures_of(out)})")

    # 4. Статика: проза больше не носитель — парсера split("потрачено ") в коде нет.
    check('split("потрачено ")' not in loopmod,
          "resume не парсит прозу: split(\"потрачено \") удалён из loopmod.rs")

    # 5. Статика: писатель кладёт ОБЕ записи (проза — контракт accept.py, F-MONEY-2),
    #    decode_event знает «usage» (иначе неизвестное событие ломает порядок журнала).
    check('record(&mut journal, &mut events, "usage"' in loopmod
          and '"usage" => "usage"' in loopmod
          and "потрачено {spent:.8}" in loopmod,
          "писатель: проза step + типизированная usage вместе, decode_event знает usage")

    # 6. Типизация журналов (E-0116): словарь писателя — call-сайты core/*.py;
    #    новый тип «usage» пишет Rust — прибор обязан оставаться зелёным без
    #    легализации (если увидит асимметрию — красный, решение отдельным срезом).
    rc, out = run_python("bin/journal_typed.py")
    check(rc == 0 and "вердикт: PASS" in out,
          f"типизация журналов PASS — Rust-писатель вне словаря core/*.py (rc={rc})")

    # 7. Контракт манифеста: suite зарегистрирован, минимум проверок совпадает,
#    пин синхронен (count == 151; STALE_134=0 проверяется bump-ом среза).
    data = json.loads((ROOT / "tests" / "test-manifest.json").read_text(encoding="utf-8"))
    entries = {e.get("id"): e for e in data.get("python", [])}
    entry = entries.get("test_journal_usage.py")
    count = len(data.get("python", []))
    check(entry is not None and entry.get("runner") == "custom-main"
          and entry.get("minimum_checks") == 7 and entry.get("path") == "tests/test_journal_usage.py"
          and count == EXPECTED_MANIFEST_PYTHON,
          f"манифест знает suite (minimum_checks 7, python {count}/{EXPECTED_MANIFEST_PYTHON})")

    # 8. D-47/task-25: bridge usage_summary нормализует расход провайдеров
    #    (DeepSeek/OpenAI/Anthropic/OpenCode/Alibaba; нет выдуманных ключей/нулей).
    from bin import bridge as bridge_mod
    from bin import room_ui as room_ui_mod
    summary_fn = getattr(bridge_mod, "usage_summary", None)
    def _sum(usage):
        return summary_fn(json.dumps({"usage": usage}).encode("utf-8")) if callable(summary_fn) else {}
    deepseek = _sum({"prompt_tokens": 100, "completion_tokens": 20, "prompt_cache_hit_tokens": 80,
                     "prompt_cache_miss_tokens": 20, "total_tokens": 120,
                     "completion_tokens_details": {"reasoning_tokens": 5}})
    openai = _sum({"prompt_tokens": 50, "completion_tokens": 10,
                   "prompt_tokens_details": {"cached_tokens": 40}})
    anthropic = _sum({"input_tokens": 30, "output_tokens": 5,
                      "cache_read_input_tokens": 70, "cache_creation_input_tokens": 10})
    opencode = _sum({"prompt_tokens": 100, "completion_tokens": 5,
                     "opencode": {"allowance": 0.002, "tokens": {"cache_read": 64}}})
    alibaba = _sum({"prompt_tokens": 10, "completion_tokens": 4, "total_tokens": 14,
                    "completion_tokens_details": {"reasoning_tokens": 4}})
    check(callable(summary_fn)
          and deepseek.get("cache_read") == 80 and deepseek.get("reasoning") == 5
          and "allowance" not in deepseek
          and openai.get("cache_read") == 40
          and anthropic.get("cache_read") == 70 and anthropic.get("cache_write") == 10
          and opencode.get("allowance") == 0.002 and opencode.get("cache_read") == 64
          and "cache_read" not in alibaba and alibaba.get("reasoning") == 4,
          "bridge usage_summary: DeepSeek/OpenAI/Anthropic/OpenCode/Alibaba, без выдуманных нулей")

    # 9. D-47/task-25: room_ui агрегирует metrics из usage-событий; без usage — null, не 0.
    agg = getattr(room_ui_mod, "metrics_from_usage_payloads", None)
    payload = "usage " + json.dumps({
        "step": 1, "spent": 0.0,
        "metrics": {
            "model": "qwen",
            "usage": {"input_tokens": 20, "output_tokens": 20, "total_tokens": 120,
                      "cache_read_tokens": 80, "cache_write_tokens": None,
                      "reasoning_tokens": 5, "estimated": False, "billed_input": 100,
                      "total": 120, "cache_hit_rate": 0.8},
            "wall_ms": 1000, "ttft_ms": None, "gen_ms": None,
            "tokens_per_second": 20.0, "speed_estimated": True,
            "context_window": 1000, "context_used_tokens": 100, "context_used_pct": 10.0,
            "cache_hit_rate": 0.8, "allowance": 0.002,
        },
    }, ensure_ascii=False)
    empty = agg(["usage " + json.dumps({"step": 1, "spent": 0.1})]) if callable(agg) else {}
    metrics = agg([payload]) if callable(agg) else {}
    check(callable(agg)
          and metrics.get("calls") == 1 and metrics.get("cached_tokens") == 80
          and metrics.get("cache_percent") == 80.0
          and metrics.get("context_used_pct") == 10.0
          and metrics.get("tokens_per_second") == 20.0
          and metrics.get("speed_estimated") is True
          and metrics.get("model") == "qwen"
          and (metrics.get("usage") or {}).get("input_tokens") == 20
          and empty.get("usage") is None and empty.get("cached_tokens") is None
          and empty.get("cache_percent") is None and empty.get("calls") == 0,
          "room_ui metrics: usage/cached_tokens/cache%/context% из журнала; без usage — null, не 0")

    # 10. D-47/task-25: статика: loopmod пишет metrics в usage; prompt_cache_key/CallMetrics в model.
    model_rs = (ROOT / "core-rs" / "src" / "model.rs").read_text(encoding="utf-8")
    check("metrics_json" in loopmod and "CallMetrics" in loopmod
          and "prompt_cache_key" in model_rs and "CallMetrics" in model_rs
          and "from_usage" in loopmod,
          "loopmod: metrics в usage-событии; model.rs: prompt_cache_key/CallMetrics")

    # 11. D-69: классификатор-ворота убран; один путь агента, allow_direct в критериях.
    room_src = (ROOT / "bin/room_ui.py").read_text(encoding="utf-8")
    check("is_simple_chat" not in room_src
          and "allow_direct" in room_src
          and '"chat": True' not in room_src,
          "D-69: is_simple_chat/chat-ворота убраны из room_ui; критерий allow_direct")
    # D-68: человекочитаемый ответ без фальсификации verdict.
    from bin import user_message as human_mod  # noqa: PLC0415
    blocked_msg, blocked_kind = human_mod.human_message("ждёт человека", "FAIL", False)
    stalled_msg, stalled_kind = human_mod.human_message("остановлен: застой: 3 результата", "FAIL", False)
    chat_blocked, chat_kind = human_mod.human_message("BLOCKED почему-то", "FAIL", True)
    chat_ok, chat_ok_kind = human_mod.human_message("Привет! Как дела?", "PASS", True)
    check("Не понял задачу" in blocked_msg and blocked_kind == "blocked"
          and "переформулировать" in stalled_msg and stalled_kind == "stalled"
          and chat_blocked.startswith("Извини") and chat_kind == "chat-blocked"
          and chat_ok == "Привет! Как дела?" and chat_ok_kind == "chat",
          "D-68: blocked/застой/chat-blocked → человеческий текст; PASS → ответ как есть")

    # 12. T37.2: warm-клиент не обходит хостовое свидетельство (host_run/host_session → cold 10).
    import os  # noqa: PLC0415
    import tempfile  # noqa: PLC0415

    warm_mod = None
    try:
        from bin import warm_room as warm_mod  # noqa: PLC0415
    except Exception:  # noqa: BLE001
        warm_mod = None
    if warm_mod is not None:
        with tempfile.TemporaryDirectory() as td:
            crit = Path(td) / "criteria.json"
            crit.write_text(json.dumps({
                "task": "привет", "chat": True, "tools": [],
                "host_run": "accept-x", "host_session": "s",
            }, ensure_ascii=False), encoding="utf-8")
            out = Path(td) / "journal.bin"
            env = os.environ.copy()
            env["HS_TASK"] = "привет"
            env["HERNESS_WARM_PORT"] = "65533"  # заведомо свободный/недоступный порт
            proc = subprocess.run(
                [sys.executable, "bin/warm_room.py", "--ask", "--criteria", str(crit),
                 "--out", str(out), "--seconds", "5"],
                cwd=ROOT, env=env, capture_output=True, text=True, encoding="utf-8",
                errors="replace", timeout=30,
            )
            check(proc.returncode == 10 and "host_run" in proc.stdout and not out.exists(),
                  "warm: критерий с host_run/host_session не идёт тёплым путём (холодный fallback)")
    else:
        check(False, "warm_room.py импортируется")
    # 13. T37.2: поток базовых событий stream.jsonl (run_start/phase/done, без фальшивого ttft).
    with tempfile.TemporaryDirectory() as td:
        stream = Path(td) / "stream.jsonl"
        env = os.environ.copy()
        env["HERNESS_STREAM_FILE"] = str(stream)
        first = subprocess.run(
            [sys.executable, "bin/stream_base.py", "start", "--id", "T-check"],
            cwd=ROOT, env=env, capture_output=True, text=True, timeout=30,
        )
        second = subprocess.run(
            [sys.executable, "bin/stream_base.py", "done", "--verdict", "PASS", "--seconds", "1.2"],
            cwd=ROOT, env=env, capture_output=True, text=True, timeout=30,
        )
        rows = [json.loads(line) for line in stream.read_text(encoding="utf-8").splitlines() if line.strip()]
        types = [row.get("type") for row in rows]
        check(first.returncode == 0 and second.returncode == 0
              and types == ["run_start", "phase", "done"]
              and all("ttft" not in row and "ttft_ms" not in row for row in rows)
              and rows[-1].get("verdict") == "PASS",
              "stream_base: run_start/phase/done без фальшивого ttft; usage только при журнале")
    # 14. T37.2: протокол warm расходится с hs-core только общей константой (маркер/режим).
    main_rs = (ROOT / "core-rs/src/main.rs").read_text(encoding="utf-8")
    warm_rs = (ROOT / "bin/warm_room.py").read_text(encoding="utf-8")
    check(warm_mod is not None and warm_mod.MARKER == "@@T37@@"
          and "if mode_text == \"warm-bridge\"" in main_rs
          and "\"@@T37@@\"" in main_rs and "@@T37@@" in warm_rs
          and warm_mod.BASE_TOOLS == ["search", "list", "read"],
          "warm-bridge: маркер/режим/allowlist согласованы между hs-core и warm_room")

    # 15. D-67: warm prestart до ввода + stream run_start ДО проверки комнаты/LLM.
    warm_src = (ROOT / "bin/warm_room.py").read_text(encoding="utf-8")
    room_src2 = (ROOT / "bin/room_ui.py").read_text(encoding="utf-8")
    accept_src = (ROOT / "core-rs/accept-run.ps1").read_text(encoding="utf-8")
    early = accept_src.index("stream_base.py") < accept_src.index("build_room.py --check")
    check("--prestart" in warm_src and "warm_room.ensure_daemon" in room_src2
          and early and "user_message.py" in accept_src,
          "D-67: warm prestart при старте room_ui; stream run_start до проверки комнаты; user_message в accept-run")

    # 16. D-81/task-57: stream events из журнала — llm_start/tool_call/tool_result, без reasoning/секретов.
    with tempfile.TemporaryDirectory() as td:
        stream = Path(td) / "stream.jsonl"
        journal = Path(td) / "journal.bin"

        def _frame(seq: int, kind: int, payload: str, prev: bytes) -> tuple[bytes, bytes]:
            body = payload.encode("utf-8")
            head = len(body).to_bytes(4, "little") + seq.to_bytes(8, "little")
            crc = int.from_bytes(hashlib.sha256(head + prev + bytes([kind]) + body).digest()[:4], "little")
            return len(body).to_bytes(4, "little") + seq.to_bytes(8, "little") + crc.to_bytes(4, "little") \
                + bytes([kind]) + body, crc.to_bytes(4, "little")

        data = b"HSJ3" + (3).to_bytes(4, "little")
        prev = b"\x00\x00\x00\x00"
        for seq, text in enumerate([
            "run/start task: test",
            "model/reply 4 байт, начало: hi",
            "tool/call list /mnt",
            "tool/result ok list: total=1",
            "model/reply 4 байт, начало: ok",
            "run/end done",
        ], 1):
            frame, prev = _frame(seq, 1, text, prev)
            data += frame
        journal.write_bytes(data)
        env = os.environ.copy()
        env["HERNESS_STREAM_FILE"] = str(stream)
        proc = subprocess.run(
            [sys.executable, "bin/stream_base.py", "events", "--journal", str(journal), "--model", "test-model"],
            cwd=ROOT, env=env, capture_output=True, text=True, timeout=30,
        )
        rows = [json.loads(line) for line in stream.read_text(encoding="utf-8").splitlines() if line.strip()]
        types = [row.get("type") for row in rows]
        check(proc.returncode == 0 and types == ["llm_start", "tool_call", "tool_result", "llm_start"]
              and rows[0].get("model") == "test-model" and rows[0].get("call") == 1
              and rows[1].get("name") == "list" and rows[1].get("args") == "/mnt"
              and rows[2].get("ok") is True and rows[3].get("call") == 2
              and all("reasoning" not in row and "secret" not in row for row in rows),
              "D-81: stream events llm_start/tool_call/tool_result из журнала (args≤120, без reasoning)")
    accept_src2 = (ROOT / "core-rs/accept-run.ps1").read_text(encoding="utf-8")
    check("stream_base.py events" in accept_src2 or "$streamScript events" in accept_src2,
          "D-81: accept-run пишет tool/llm-события в stream.jsonl до done")

    # 17. D-90/BUG-017: guard против пересборки активного root во время прогона/intake.
    import os  # noqa: PLC0415
    import time  # noqa: PLC0415
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        (root / ".git").mkdir()
        (root / "intake").mkdir()
        (root / "runs" / "accept").mkdir(parents=True)
        pending = root / "intake" / "T-fresh.json"
        pending.write_text("{}", encoding="utf-8")
        (root / "runs" / "accept" / "stream.jsonl").write_text(
            '{"type": "run_start", "id": "T"}\n', encoding="utf-8")
        fresh = subprocess.run([sys.executable, "bin/active_guard.py", "--root", str(root)],
                               cwd=ROOT, capture_output=True, text=True, timeout=30)
        old = time.time() - 3600
        os.utime(pending, (old, old))
        (root / "runs" / "accept" / "stream.jsonl").write_text('{"type": "done"}\n', encoding="utf-8")
        stale = subprocess.run([sys.executable, "bin/active_guard.py", "--root", str(root)],
                               cwd=ROOT, capture_output=True, text=True, timeout=30)
        (root / ".git").rmdir()
        temp_root = subprocess.run([sys.executable, "bin/active_guard.py", "--root", str(root)],
                                   cwd=ROOT, capture_output=True, text=True, timeout=30)
        check(fresh.returncode == 1 and stale.returncode == 0 and temp_root.returncode == 0
              and "pending intake" in fresh.stderr,
              "D-90: active_guard блокирует свежий intake/незавершённый stream, пропускает старый/temp-root")

    # 18. D-91/BUG-018: pending history сразу, recovery pending intake, финальный upsert, crash/concurrent.
    import threading  # noqa: PLC0415
    from bin import room_ui as room_mod  # noqa: PLC0415
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        (root / "core-rs").mkdir()
        intake = root / "intake"
        intake.mkdir()
        saved = (room_mod.ROOT, room_mod.INTAKE, room_mod.DONE, room_mod.HISTORY)
        original_run = room_mod.subprocess.run
        try:
            room_mod.ROOT = root
            room_mod.INTAKE = intake
            room_mod.DONE = intake / "done"
            room_mod.HISTORY = intake / "history.jsonl"
            # (a) pending intake старого «шалом» поднимается один раз и не удаляется
            old_intake = intake / "T-20261215T173846-aa9b010f.json"
            old_intake.write_text(json.dumps({"task": "шалом"}, ensure_ascii=False), encoding="utf-8")
            added1 = room_mod.recover_pending_intake()
            added2 = room_mod.recover_pending_intake()
            rows = room_mod.read_history(limit=100)
            old_rows = [r for r in rows if r.get("id") == "T-20261215T173846-aa9b010f"]
            recovery_ok = (added1 == ["T-20261215T173846-aa9b010f"] and added2 == []
                           and old_intake.exists() and len(old_rows) == 1
                           and old_rows[0].get("verdict") == "PENDING"
                           and old_rows[0].get("pending") is True and old_rows[0].get("task") == "шалом")
            # (b) run_task: pending виден во время run, финал заменяет без дубля
            seen = {}

            def fake_run(*args, **kwargs):
                seen["during"] = room_mod.read_history(limit=100)
                return room_mod.subprocess.CompletedProcess(args[0] if args else [], 0, "итог: PASS\n", "")

            room_mod.subprocess.run = fake_run
            row = room_mod.run_task("привет")
            room_mod.subprocess.run = original_run
            during_pending = any(r.get("task") == "привет" and r.get("verdict") == "PENDING"
                                 and r.get("pending") is True for r in seen.get("during", []))
            final_rows = [r for r in room_mod.read_history(limit=100) if r.get("id") == row.get("id")]
            final_ok = (len(final_rows) == 1 and final_rows[0].get("verdict") == "PASS"
                        and final_rows[0].get("pending") is False and "id" in final_rows[0]
                        and final_rows[0].get("asked_at"))
            # (c) crash: pending остаётся, intake не удалён, recovery не дублирует
            def crash_run(*args, **kwargs):
                raise RuntimeError("crash-sim")

            room_mod.subprocess.run = crash_run
            crashed = False
            try:
                room_mod.run_task("упадёт")
            except RuntimeError:
                crashed = True
            room_mod.subprocess.run = original_run
            crash_rows = [r for r in room_mod.read_history(limit=100)
                          if r.get("task") == "упадёт" and r.get("verdict") == "PENDING"]
            crash_files = list(intake.glob("T-*.json"))
            crash_ok = crashed and len(crash_rows) == 1 and len(crash_files) >= 2
            # (d) concurrent upsert одного id: одна строка, валидный JSON
            def worker(i):
                room_mod.upsert_history({"id": "T-conc", "task": "x", "answer": str(i),
                                         "verdict": "PASS", "pending": False, "at": "now"})

            threads = [threading.Thread(target=worker, args=(i,)) for i in range(6)]
            for th in threads:
                th.start()
            for th in threads:
                th.join()
            conc = [r for r in room_mod.read_history(limit=100) if r.get("id") == "T-conc"]
            conc_ok = len(conc) == 1 and conc[0].get("verdict") == "PASS"
            check(recovery_ok and during_pending and final_ok and crash_ok and conc_ok,
                  "D-91: pending виден сразу/во время run; recovery «шалом» без дубля; финал upsert; crash оставляет pending; concurrent lock")
        finally:
            room_mod.subprocess.run = original_run
            room_mod.ROOT, room_mod.INTAKE, room_mod.DONE, room_mod.HISTORY = saved

    # 19. D-96/task-83: herness_logs (schema/redaction/canary/spool/FTS5/rotate/rebuild) — helper без
    # отдельной suite, чтобы не менять manifest-пины 151; выполняется здесь и блокирует CI.
    import subprocess as _subprocess  # noqa: PLC0415
    _logs_proc = _subprocess.run(
        [sys.executable, str(Path(__file__).with_name("herness_logs_cases.py"))],
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=180)
    check(_logs_proc.returncode == 0 and "18/18" in (_logs_proc.stdout or ""),
          "D-96/task-83: herness_logs 18/18 (schema/canary/spool/FTS5/why_slow/zstd rotate/rebuild)")

    passed_count = sum(1 for ok_flag, _ in RESULTS if ok_flag)
    for ok_flag, message in RESULTS:
        print(f"[{'ok' if ok_flag else 'FAIL'}] {message}")
    print(f"итог: {passed_count}/{len(RESULTS)}")
    return 0 if passed_count == len(RESULTS) else 1


if __name__ == "__main__":
    sys.exit(main())
