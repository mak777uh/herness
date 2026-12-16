"""T-235: recovery core E2E R1–R10 (host-level, temp only).

Helper для tests/test_contracts.py. Все стенды — temp; активные root/GUI/state/
history/keys не используются. R1–R10 — сценарии хоста/CLI; реальный UI/launcher/
QEMU в этом срезе не запускаются (это ограничение evidence, см. docs/RECOVERY.md).
"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.break_glass import break_glass_action, break_glass_status  # noqa: E402
from core.owner_auth import setup_owner_auth  # noqa: E402
from core.rescue import RescueError, rescue_list_lkg  # noqa: E402
from core.rescue_agent import diagnose, format_report  # noqa: E402
from core.watchdog import record_health, reset_watchdog, watchdog_status  # noqa: E402

CASES = []
PASS = "recovery-test-owner-passphrase-42"
WRONG = "wrong-owner-passphrase-000000"


def check(name, cond, detail=""):
    CASES.append((name, bool(cond), detail))


def _now() -> str:
    return "2026-12-16T18:40:00+03:00"


def _state() -> dict:
    return {
        "version": 2, "settings": {},
        "cells": [{"id": "main", "name": "Главная", "role": "lead", "parent": None,
                   "created_at": _now()}],
        "active_cell": "main",
        "sessions": [{"id": "main-default", "cell_id": "main", "title": "Главная",
                      "created_at": _now(), "updated_at": _now(), "file": "@root-history",
                      "goal": None, "archived": False}],
        "active_sessions": {"main": "main-default"}, "schedules": [], "continuous": {},
    }


def _ui(td: Path, name: str, *, auth: bool = True) -> Path:
    ui = td / name
    data = ui / "data"
    data.mkdir(parents=True, exist_ok=True)
    (data / "state.json").write_text(json.dumps(_state(), ensure_ascii=False) + "\n", encoding="utf-8")
    (data / "state.json.lkg").write_text(json.dumps(_state(), ensure_ascii=False) + "\n", encoding="utf-8")
    if auth:
        setup_owner_auth(ui, PASS)
    return ui


def _audit(ui: Path) -> str:
    path = ui / "data" / "rescue-audit.jsonl"
    return path.read_text(encoding="utf-8") if path.is_file() else ""


def _hash(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _root(td: Path, name: str, *, image: bytes | None = b"new", lkg: bytes | None = b"old") -> Path:
    root = td / name
    core = root / "core-rs"
    core.mkdir(parents=True)
    if image is not None:
        (core / "acc.img").write_bytes(image)
    if lkg is not None:
        (core / "acc.img.lkg").write_bytes(lkg)
    (root / "runs" / "accept").mkdir(parents=True)
    (root / "runs" / "accept" / "room-check.ok").write_text("ok\n", encoding="utf-8")
    (root / "intake").mkdir()
    (root / "intake" / "history.jsonl").write_text('{"row":"keep"}\n', encoding="utf-8")
    return root


def main() -> int:
    with tempfile.TemporaryDirectory() as td_str:
        td = Path(td_str)

        # R1: расширение/UI сломано → safe-mode → disable-all → manifest сохранён → нормальный режим.
        ui1 = _ui(td, "ui-r1")
        data1 = ui1 / "data"
        (data1 / "ui-modules").mkdir()
        (data1 / "ui-modules" / "m1.json").write_text('{"schema":"herness.ui-module.v1","id":"m1"}', encoding="utf-8")
        (data1 / "ui-modules" / "m2.json").write_text('{"schema":"herness.ui-module.v1","id":"m2"}', encoding="utf-8")
        enabled1 = data1 / "ui-modules-enabled.json"
        enabled1.write_text(json.dumps(["m1", "m2"]), encoding="utf-8")
        raw_state1 = (data1 / "state.json").read_bytes()
        before_m1 = (data1 / "ui-modules" / "m1.json").read_bytes()
        try:
            break_glass_action(ui1, "safe-mode-on", WRONG)
            wrong_ok = False
        except RescueError:
            wrong_ok = True
        check("R1: неверный owner-auth не включает safe-mode", wrong_ok
              and not (data1 / "safe-mode").exists()
              and '"result": "refused"' in _audit(ui1))
        break_glass_action(ui1, "safe-mode-on", PASS, reason="R1 тест сломанного модуля")
        st1 = break_glass_status(ui1)
        check("R1: safe-mode включён, root/state не тронуты",
              st1["safe_mode"]["enabled"] and (data1 / "state.json").read_bytes() == raw_state1)
        res1 = break_glass_action(ui1, "disable-all-extensions", PASS)
        check("R1: disable-all отключает включённые модули, манифесты целы",
              json.loads(enabled1.read_text(encoding="utf-8")) == []
              and (data1 / "ui-modules" / "m1.json").read_bytes() == before_m1
              and res1["result"]["changed"] is True)
        check("R1: disabled-список имеет LKG; audit содержит safe-mode/disable",
              (data1 / "ui-modules-enabled.json.lkg").is_file()
              and "break-glass.safe-mode-on" in _audit(ui1)
              and "break-glass.disable-all-extensions" in _audit(ui1))
        break_glass_action(ui1, "safe-mode-off", PASS)
        check("R1: owner снял safe-mode (host-level; UI/launcher не запускались)",
              not (data1 / "safe-mode").exists() and PASS not in _audit(ui1))

        # R2: битый state.json → restore-ui-state из LKG с backup; история/intake не тронуты; wrong auth отказ.
        ui2 = _ui(td, "ui-r2")
        data2 = ui2 / "data"
        lkg_state = _state()
        lkg_state["active_cell"] = "restored"
        (data2 / "state.json.lkg").write_text(json.dumps(lkg_state, ensure_ascii=False) + "\n", encoding="utf-8")
        (data2 / "state.json").write_text("{broken", encoding="utf-8")
        (data2 / "history-ish.txt").write_text("keep-history", encoding="utf-8")
        try:
            break_glass_action(ui2, "restore-ui-state", WRONG)
            r2wrong = False
        except RescueError:
            r2wrong = True
        check("R2: restore-ui-state при неверном auth отвергнут, state не изменён",
              r2wrong and (data2 / "state.json").read_text(encoding="utf-8") == "{broken")
        res2 = break_glass_action(ui2, "restore-ui-state", PASS)
        restored = json.loads((data2 / "state.json").read_text(encoding="utf-8"))
        backups = list(data2.glob("state.json.pre-restore-*"))
        check("R2: LKG восстановлен, backup создан, аудит есть",
              restored.get("active_cell") == "restored" and len(backups) == 1
              and backups[0].read_text(encoding="utf-8") == "{broken"
              and '"action": "restore-ui-state"' in _audit(ui2)
              and (data2 / "history-ish.txt").read_text(encoding="utf-8") == "keep-history"
              and res2["result"]["backup"] is not None)
        # rescue-agent увидит валидный state, а не будет утверждать поломку
        d2 = diagnose(td / "root-empty-r2", ui2) if (td / "root-empty-r2").exists() else diagnose(
            _root(td, "r2-root"), ui2)
        check("R2: rescue-agent видит валидный state (без ложной тревоги)",
              d2["ui_state"]["state_valid"] is True)

        # R3: watchdog: N fail → safe-mode; ok не снимает safe-mode/trigger; reset только owner-auth.
        ui3 = _ui(td, "ui-r3")
        data3 = ui3 / "data"
        for _ in range(2):
            w = record_health(ui3, False, reason="room health fail", fail_threshold=3, window_seconds=60)
        check("R3: до порога safe-mode не включён", w["failures"] == 2 and not w["triggered"]
              and not (data3 / "safe-mode").exists())
        w = record_health(ui3, False, reason="room health fail", fail_threshold=3, window_seconds=60)
        check("R3: на пороге 3 включён safe-mode и triggered", w["triggered"]
              and (data3 / "safe-mode").is_file() and w["safe_mode"]["enabled"])
        w = record_health(ui3, True, reason="health recovered")
        check("R3: успех сбрасывает счётчик, но не снимает safe-mode/trigger",
              w["failures"] == 0 and w["triggered"] and (data3 / "safe-mode").is_file())
        for _ in range(4):
            w = record_health(ui3, False, reason="still failing", fail_threshold=3, window_seconds=60)
        check("R3: повторные fail не перезапускают/не дублируют цикл; safe-mode остаётся",
              w["safe_mode"]["enabled"] and w["auto_restart"] is False)
        try:
            reset_watchdog(ui3, WRONG)
            r3wrong = False
        except RescueError:
            r3wrong = True
        check("R3: reset-watchdog без верного owner-auth отвергнут",
              r3wrong and watchdog_status(ui3)["triggered"] is True)
        reset_watchdog(ui3, PASS)
        check("R3: owner reset сбрасывает счётчик/trigger, но safe-mode не снимает",
              watchdog_status(ui3)["triggered"] is False
              and (data3 / "safe-mode").is_file())
        break_glass_action(ui3, "safe-mode-off", PASS)
        check("R3: break-glass safe-mode-off снимает флаг; audit без пароля",
              not (data3 / "safe-mode").exists() and PASS not in _audit(ui3))
        # CLI watchdog: record fail -> safe-mode; status; reset только owner-auth.
        ui3b = _ui(td, "ui-r3b")
        env3 = os.environ.copy()
        env3["HERNESS_OWNER_PASSPHRASE"] = PASS
        env3["PYTHONIOENCODING"] = "utf-8"
        wcli = str(ROOT / "bin" / "watchdog.py")
        p_rec = subprocess.run(
            [sys.executable, wcli, "record", "--ui-home", str(ui3b), "--result", "fail",
             "--threshold", "1", "--reason", "cli-test"],
            capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60, env=env3)
        p_wrong_reset = subprocess.run(
            [sys.executable, wcli, "reset", "--ui-home", str(ui3b)],
            capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60,
            env={**env3, "HERNESS_OWNER_PASSPHRASE": WRONG})
        p_status = subprocess.run(
            [sys.executable, wcli, "status", "--ui-home", str(ui3b), "--json"],
            capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60, env=env3)
        w3b = json.loads(p_status.stdout) if p_status.stdout.strip().startswith("{") else {}
        check("R3: watchdog CLI record fail→safe-mode, status JSON, reset без auth rc=2",
              p_rec.returncode == 0 and p_wrong_reset.returncode == 2
              and p_status.returncode == 0 and w3b.get("triggered") is True
              and (ui3b / "data" / "safe-mode").is_file()
              and PASS not in (p_rec.stdout + p_wrong_reset.stdout + p_wrong_reset.stderr + p_status.stdout))

        # R4: сломана комната (acc.img отсутствует, LKG есть) → rescue-agent диагностирует → restore-image.
        ui4 = _ui(td, "ui-r4")
        root4 = _root(td, "root-r4", image=None, lkg=b"good-lkg-image")
        (root4 / "intake" / "history.jsonl")  # exists
        d4 = diagnose(root4, ui4)
        check("R4: rescue-agent видит отсутствие acc.img и LKG, предлагает restore-image",
              d4["image"]["exists"] is False and d4["image_lkg"]["exists"] is True
              and any("restore-image" in s["hint"] for s in d4["suggestions"]))
        res4 = break_glass_action(ui4, "restore-image", PASS, root=root4)
        check("R4: restore-image восстановил acc.img из LKG, снял readiness-штамп",
              (root4 / "core-rs" / "acc.img").read_bytes() == b"good-lkg-image"
              and not (root4 / "runs" / "accept" / "room-check.ok").exists()
              and res4["result"]["stamp_removed"] is True)
        check("R4: rescue-agent после восстановления не предлагает restore-image",
              not any("restore-image" in s["hint"] for s in diagnose(root4, ui4)["suggestions"]))

        # R5: сеть/ключ/модель недоступны → rescue-agent всё равно работает (детерминированно, без модели).
        ui5 = _ui(td, "ui-r5", auth=False)
        root5 = _root(td, "root-r5", image=b"x", lkg=None)
        env5 = {k: v for k, v in os.environ.items()
                if not k.startswith(("HERNESS_", "OPENAI", "ANTHROPIC", "DEEPSEEK"))}
        env5["PYTHONIOENCODING"] = "utf-8"
        proc5 = subprocess.run(
            [sys.executable, str(ROOT / "bin" / "rescue_agent.py"), "diagnose",
             "--root", str(root5), "--ui-home", str(ui5), "--json"],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            timeout=60, env=env5)
        out5 = json.loads(proc5.stdout) if proc5.stdout.strip().startswith("{") else {}
        check("R5: rescue-agent работает без модели/ключей/сети, model_used=false",
              proc5.returncode == 0 and out5.get("model_used") is False
              and out5.get("network_used") is False and "deterministic" in out5.get("agent", ""),
              proc5.stderr)
        check("R5: rescue-agent подсказывает owner-auth setup, если он не настроен",
              any("owner-auth" in s["hint"] for s in out5.get("suggestions", [])))

        # R6: активный root / защищённые файлы: active-guard и неверный auth отвергают запись.
        ui6 = _ui(td, "ui-r6")
        root6 = _root(td, "root-r6", image=b"current-active", lkg=b"old-lkg")
        (root6 / ".git").mkdir()  # активный root по правилу active_guard (temp, не настоящий repo)
        (root6 / "intake" / "T-20261216T184000-active.json").write_text("{}", encoding="utf-8")
        image6 = root6 / "core-rs" / "acc.img"
        before6 = _hash(image6)
        try:
            break_glass_action(ui6, "restore-image", PASS, root=root6)
            r6guard = False
        except RescueError:
            r6guard = True
        check("R6: active-guard блокирует restore-image активного root",
              r6guard and _hash(image6) == before6
              and '"result": "refused"' in _audit(ui6))
        try:
            break_glass_action(ui6, "safe-mode-on", WRONG)
            r6wrong = False
        except RescueError:
            r6wrong = True
        check("R6: неверный auth не пишет safe-mode/не меняет root",
              r6wrong and not (ui6 / "data" / "safe-mode").exists()
              and _hash(image6) == before6 and PASS not in _audit(ui6))
        # rescue-agent read-only: хеши root не меняются
        before6_files = {p: _hash(p) for p in root6.rglob("*") if p.is_file()}
        diagnose(root6, ui6)
        after6_files = {p: _hash(p) for p in root6.rglob("*") if p.is_file()}
        check("R6: rescue-agent диагностика не меняет файлы root",
              before6_files == after6_files)

        # R7: owner break-glass без UI/комнаты/модели: CLI + owner-auth; repair + re-enable safe mode.
        ui7 = _ui(td, "ui-r7")
        data7 = ui7 / "data"
        (data7 / "ui-modules").mkdir()
        (data7 / "ui-modules" / "m7.json").write_text("{}", encoding="utf-8")
        (data7 / "ui-modules-enabled.json").write_text('["m7"]', encoding="utf-8")
        root7 = _root(td, "root-r7", image=b"bad-current", lkg=b"good-lkg")
        env7 = os.environ.copy()
        env7["HERNESS_OWNER_PASSPHRASE"] = PASS
        env7["PYTHONIOENCODING"] = "utf-8"
        bg = str(ROOT / "bin" / "break_glass.py")
        p_status = subprocess.run([sys.executable, bg, "status", "--ui-home", str(ui7),
                                   "--root", str(root7), "--json"], capture_output=True, text=True,
                                  encoding="utf-8", errors="replace", timeout=60, env=env7)
        p_wrong = subprocess.run([sys.executable, bg, "safe-mode-on", "--ui-home", str(ui7)],
                                 capture_output=True, text=True, encoding="utf-8", errors="replace",
                                 timeout=60, env={**env7, "HERNESS_OWNER_PASSPHRASE": WRONG})
        p_safe = subprocess.run([sys.executable, bg, "safe-mode-on", "--ui-home", str(ui7)],
                                capture_output=True, text=True, encoding="utf-8", errors="replace",
                                timeout=60, env=env7)
        p_disable = subprocess.run([sys.executable, bg, "disable-all-extensions", "--ui-home", str(ui7)],
                                   capture_output=True, text=True, encoding="utf-8", errors="replace",
                                   timeout=60, env=env7)
        p_image = subprocess.run([sys.executable, bg, "restore-image", "--root", str(root7),
                                  "--ui-home", str(ui7)], capture_output=True, text=True,
                                 encoding="utf-8", errors="replace", timeout=60, env=env7)
        p_off = subprocess.run([sys.executable, bg, "safe-mode-off", "--ui-home", str(ui7)],
                               capture_output=True, text=True, encoding="utf-8", errors="replace",
                               timeout=60, env=env7)
        check("R7: break-glass CLI работает без UI/комнаты/модели; неверный auth rc=2",
              p_status.returncode == 0 and p_wrong.returncode == 2
              and p_safe.returncode == 0 and p_disable.returncode == 0
              and p_image.returncode == 0 and p_off.returncode == 0,
              " | ".join(x.stderr[-200:] for x in (p_status, p_wrong, p_safe, p_disable, p_image, p_off)))
        check("R7: после repair enabled пуст, образ из LKG, safe-mode снят, пароль не в выводе/audit",
              json.loads((data7 / "ui-modules-enabled.json").read_text(encoding="utf-8")) == []
              and (root7 / "core-rs" / "acc.img").read_bytes() == b"good-lkg"
              and not (data7 / "safe-mode").exists()
              and PASS not in _audit(ui7)
              and PASS not in (p_status.stdout + p_wrong.stdout + p_wrong.stderr + p_safe.stdout
                               + p_disable.stdout + p_image.stdout + p_off.stdout))

        # R8: сломанное обновление → LKG-образ и backup; история/intake не теряются; нет LKG → отказ.
        ui8 = _ui(td, "ui-r8")
        root8 = _root(td, "root-r8", image=b"broken-update", lkg=b"last-good")
        history8 = (root8 / "intake" / "history.jsonl").read_text(encoding="utf-8")
        res8 = break_glass_action(ui8, "restore-image", PASS, root=root8)
        backups8 = list((root8 / "core-rs").glob("acc.img.pre-restore-*"))
        check("R8: LKG-откат образа, backup сломанного обновления, история/intake целы",
              (root8 / "core-rs" / "acc.img").read_bytes() == b"last-good"
              and len(backups8) == 1 and backups8[0].read_bytes() == b"broken-update"
              and (root8 / "intake" / "history.jsonl").read_text(encoding="utf-8") == history8
              and any(item["path"] == "core-rs/acc.img.lkg" for item in rescue_list_lkg(root8)))
        ui8b = _ui(td, "ui-r8b")
        root8b = _root(td, "root-r8b", image=b"current-no-lkg", lkg=None)
        raw8b = (root8b / "core-rs" / "acc.img").read_bytes()
        try:
            break_glass_action(ui8b, "restore-image", PASS, root=root8b)
            r8b = False
        except RescueError:
            r8b = True
        check("R8: при отсутствии LKG restore-image отказывает и не портит образ",
              r8b and (root8b / "core-rs" / "acc.img").read_bytes() == raw8b
              and '"result": "refused"' in _audit(ui8b))

        # R9: rescue-agent не получает новых прав: read-only, без shell/write; только owner-gated ремонт.
        ui9 = _ui(td, "ui-r9")
        root9 = _root(td, "root-r9", image=b"img", lkg=b"lkg")
        before9 = {p: _hash(p) for p in root9.rglob("*") if p.is_file()}
        before9ui = {p: _hash(p) for p in ui9.rglob("*") if p.is_file()}
        ser9 = diagnose(root9, ui9)
        after9 = {p: _hash(p) for p in root9.rglob("*") if p.is_file()}
        after9ui = {p: _hash(p) for p in ui9.rglob("*") if p.is_file()}
        src9 = (ROOT / "core" / "rescue_agent.py").read_text(encoding="utf-8")
        check("R9: rescue-agent read-only (root/ui не изменены, нет subprocess/socket/ writes)",
              before9 == after9 and before9ui == after9ui
              and ser9["read_only"] is True and "subprocess" not in src9
              and "socket" not in src9 and ".write_text" not in src9 and ".write_bytes" not in src9)
        try:
            break_glass_action(ui9, "restore-ui-state", WRONG)
            r9wrong = False
        except RescueError:
            r9wrong = True
        ui9_after = {p: _hash(p) for p in ui9.rglob("*") if p.is_file()
                     and p.name != "rescue-audit.jsonl"}
        check("R9: без owner-auth ремонт не выполняется; rescue-agent не даёт прав",
              r9wrong and before9ui == ui9_after and '"result": "refused"' in _audit(ui9))

        # R10: пользовательский шум/ошибка → полезный детерминированный ответ без raw/циклов;
        #      README/STATUS/релизы не затронуты (проверяем, что диагностика не пишет в docs).
        docs_before = {p: _hash(p) for p in (ROOT / "docs").glob("*.md")}
        d10 = diagnose(root9, ui9)
        report10 = format_report(d10)
        docs_after = {p: _hash(p) for p in (ROOT / "docs").glob("*.md")}
        check("R10: rescue-agent даёт человеческий отчёт без raw/циклов и не трогает docs",
              "rescue-agent" in report10 and "Как починить" in report10
              and "run/end" not in report10 and len(report10.splitlines()) < 40
              and docs_before == docs_after)
        check("R10: отчёт не содержит пароль/секрет",
              PASS not in report10 and PASS not in _audit(ui9))

    failed = sum(1 for _, ok, _ in CASES if not ok)
    for name, ok, detail in CASES:
        print(f"[{'ok' if ok else 'FAIL'}] {name}" + (f" :: {detail}" if not ok and detail else ""))
    print(f"\nT-235: {len(CASES) - failed}/{len(CASES)} ok; провалов: {failed}")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
