"""E-0119 RULE-GENESIS-R1: генезис правил и кодов отказа на мутантах.

RED TOOL-ABSENT @ 02a02bc (research/outputs/RULE-GENESIS-R1-RED.txt):
на baseline прибор отсутствует — 23 правила policy.json и 12 кодов
отказа core-rs (S1_SCHEMA, S5_POLICY_DRIFT, S6_CLOSURE_BREACH,
S10_NOT_FOUND, S11_NOT_REGULAR, S12_ENCODING, S13_TOOL_INACTIVE,
S14_ALREADY_EXISTS, K4_RESOURCE_LIMIT, K6_DATA_CLASS_UNKNOWN,
K6_SECRET_EGRESS, K11_ADMISSION_REQUIRED) не имеют размеченного
генезиса: никто не требует объяснять, реактивное правило (стена из
страха, трассируется к F-случаю) или конструктивное (граница из
понимания, выведено из объявленной функции ячейки), и никто не
проверяет, что реактивный исток — живой F-случай корпуса отказов.
Здесь те же классы несоответствия на temp-корнях обязаны дать
предписанный rc: нелегализованное правило/код, устаревшая строка,
битая строка, неизвестный subject/genesis, дублирующая строка,
реактивный исток без F-случая, конструктивное с F-origin,
отсутствие манифеста/policy.json/core-rs/src — красные; точное
соответствие 4:4 с исключением тест-кода — зелёное.

Запуск: python tests/test_rule_genesis.py
Windows и POSIX: без QEMU, сети, сборки. Мутанты — temp-корни с
мини-деревом (policy.json на 2 правила, core-rs/src/mini.rs с кодами
в production-функциях и приманкой в #[cfg(test)], корпус отказов из
одного F-0001, манифест lab/rule-genesis.jsonl на 4 строки); прибор
живой (ROOT/bin/rule_genesis.py), конвенции тест-регионов —
bin/write_closure.py (единственный источник, без второй копии).
"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AUDIT = ROOT / "bin" / "rule_genesis.py"

RESULTS: list[tuple[bool, str]] = []


def check(flag: bool, message: str) -> None:
    RESULTS.append((bool(flag), message))


def run_audit(root: Path) -> tuple[int, str]:
    # UTF-8 — контракт прибора на обеих платформах (cp1251-декодирование
    # родителя на Windows даёт mojibake и ложные FAIL русских подстрок).
    try:
        proc = subprocess.run([sys.executable, str(AUDIT), "--root", str(root)],
                              capture_output=True, timeout=120)
        return proc.returncode, (proc.stdout + proc.stderr).decode("utf-8", errors="replace")
    except (OSError, subprocess.SubprocessError) as exc:
        return 127, f"TOOL-ABSENT/ошибка запуска: {type(exc).__name__}: {exc}"


# Мини-дерево: два правила политики, два кода отказа в production-функциях
# (коды живут в строковых литералах — сырой регэксп), приманка S99_TEST_BAIT
# в #[cfg(test)]-регионе (исключается) и use-строка без кода.
MINI_RS = (
    "use std::fmt;\n"
    "\n"
    "fn refuse_schema(v: &str) -> String {\n"
    "    format!(\"S1_SCHEMA: неверная схема {}\", v)\n"
    "}\n"
    "\n"
    "fn refuse_limit(n: u64) -> String {\n"
    "    format!(\"K4_RESOURCE_LIMIT: потолок {}\", n)\n"
    "}\n"
    "\n"
    "#[cfg(test)]\n"
    "mod tests {\n"
    "    fn bait() -> String {\n"
    "        format!(\"S99_TEST_BAIT: приманка тест-региона\")\n"
    "    }\n"
    "}\n"
)

MINI_POLICY = {
    "version": 1,
    "principle": "запрет сильнее разрешения; неявных разрешений нет",
    "rules": [
        {"id": "mini-allow", "tool": "read", "subject": "agent", "action": "read",
         "resource": "file:/mnt/**", "effect": "allow", "level": "A",
         "why": "синтетика suite E-0119"},
        {"id": "mini-deny-write", "tool": "read", "subject": "agent", "action": "write",
         "resource": "file:/mnt/**", "effect": "deny", "level": "A",
         "why": "синтетика suite E-0119"},
    ],
}

MINI_FAILURE = "id: F-0001\ndate: 2026-12-06\nwhat: синтетический отказ suite E-0119\nclass: instrument-error\n"

# Базовые строки манифеста: правило конструктивное, правило реактивное (F-0001),
# код конструктивный, код реактивный (F-0001).
def entry(key: str, subject: str, genesis: str, origin: str) -> str:
    return json.dumps({"key": key, "subject": subject, "genesis": genesis,
                       "origin": origin, "reason": "синтетика suite E-0119",
                       "date": "2026-12-06"}, ensure_ascii=False)


BASE_LINES = [
    entry("mini-allow", "rule", "constructive", "объявленная функция ячейки"),
    entry("mini-deny-write", "rule", "reactive", "F-0001"),
    entry("S1_SCHEMA", "code", "constructive", "контракт схемы инструмента"),
    entry("K4_RESOURCE_LIMIT", "code", "reactive", "F-0001"),
]


def make_root(manifest_lines: list[str] | None = None, drop_manifest: bool = False,
              drop_policy: bool = False, drop_src: bool = False,
              drop_failures: bool = False) -> Path:
    tmp = Path(tempfile.mkdtemp(prefix="rule-genesis-"))
    # Конвенции тест-регионов обязаны лежать в temp-корне: прибор fail-closed
    # на отсутствие write_closure (единственный источник TEST_MARKER_RE,
    # _strip_literals, _brace_delta — без второй копии регэкспов).
    # mkdir с exist_ok: блоки policy/failures/manifest создают «lab»
    # независимо — без exist_ok второй mkdir даёт FileExistsError
    # (инцидент RED: первая печать f2c46b3e аннулирована перепечаткой).
    (tmp / "bin").mkdir(parents=True, exist_ok=True)
    shutil.copyfile(ROOT / "bin" / "write_closure.py", tmp / "bin" / "write_closure.py")
    if not drop_policy:
        (tmp / "lab" / "tools").mkdir(parents=True, exist_ok=True)
        (tmp / "lab" / "tools" / "policy.json").write_text(
            json.dumps(MINI_POLICY, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    if not drop_src:
        (tmp / "core-rs" / "src").mkdir(parents=True, exist_ok=True)
        (tmp / "core-rs" / "src" / "mini.rs").write_text(MINI_RS, encoding="utf-8")
    if not drop_failures:
        (tmp / "lab" / "failures").mkdir(parents=True, exist_ok=True)
        (tmp / "lab" / "failures" / "F-0001.md").write_text(MINI_FAILURE, encoding="utf-8")
    if not drop_manifest:
        (tmp / "lab").mkdir(parents=True, exist_ok=True)
        lines = manifest_lines if manifest_lines is not None else list(BASE_LINES)
        (tmp / "lab" / "rule-genesis.jsonl").write_text("\n".join(lines) + "\n",
                                                        encoding="utf-8")
    return tmp


def main() -> int:
    # 1. Полное соответствие находок манифесту — зелёное (2 правила + 2 кода
    # = 4:4), включая исключение тест-кода: приманка S99_TEST_BAIT в
    # #[cfg(test)] не требует строки (иначе была бы «нелегализованная»).
    rc, out = run_audit(make_root())
    check(rc == 0, f"соответствие 4:4 зелёное, тест-код исключён (rc={rc})")

    # 2. Нелегализованное правило: строка mini-allow удалена — красная.
    rc, out = run_audit(make_root(manifest_lines=[ln for ln in BASE_LINES
                                                  if '"mini-allow"' not in ln]))
    check(rc != 0 and "нелегализован" in out, "нелегализованное правило краснит")

    # 3. Нелегализованный код: новый код W1_GHOST_X в production-функции —
    # красный.
    root = make_root()
    (root / "core-rs" / "src" / "extra.rs").write_text(
        "fn refuse_ghost(v: &str) -> String {\n"
        "    format!(\"W1_GHOST_X: новый код {}\", v)\n"
        "}\n", encoding="utf-8")
    rc, out = run_audit(root)
    check(rc != 0 and "нелегализован" in out, "нелегализованный код краснит")

    # 4. Устаревшие строки: правило-призрак и код-призрак (нет на живой
    # поверхности) — обе красные.
    rc1, out1 = run_audit(make_root(manifest_lines=list(BASE_LINES)
                                    + [entry("mini-ghost", "rule", "constructive",
                                             "объявленная функция ячейки")]))
    rc2, out2 = run_audit(make_root(manifest_lines=list(BASE_LINES)
                                    + [entry("S77_GHOST", "code", "constructive",
                                             "контракт инструмента")]))
    check(rc1 != 0 and "устаревшая" in out1 and rc2 != 0 and "устаревшая" in out2,
          "устаревшая строка (правило и код) краснит")

    # 5. Битая jsonl-строка манифеста — красная.
    rc, out = run_audit(make_root(manifest_lines=list(BASE_LINES) + ["{broken json"]))
    check(rc != 0 and "битая строка" in out, "битая строка манифеста краснит")

    # 6. Неизвестный subject или genesis — красные.
    rc1, out1 = run_audit(make_root(manifest_lines=list(BASE_LINES)
                                    + [entry("mini-allow", "banana", "constructive",
                                             "объявленная функция ячейки")]))
    rc2, out2 = run_audit(make_root(manifest_lines=list(BASE_LINES)
                                    + [entry("mini-allow", "rule", "magical",
                                             "объявленная функция ячейки")]))
    check(rc1 != 0 and "неизвестный subject" in out1
          and rc2 != 0 and "неизвестный genesis" in out2,
          "неизвестный subject/genesis краснит")

    # 7. Дублирующая строка манифеста (тот же key+subject) — красная.
    rc, out = run_audit(make_root(manifest_lines=list(BASE_LINES)
                                  + [entry("mini-allow", "rule", "constructive",
                                           "объявленная функция ячейки")]))
    check(rc != 0 and "дублирующая" in out, "дублирующая строка краснит")

    # 8. Реактивный исток без F-случая: origin F-9999 не существует и корпус
    # отказов целиком удалён — оба красные (fail-closed исток).
    rc1, out1 = run_audit(make_root(manifest_lines=[
        ln.replace('"F-0001"', '"F-9999"') if '"mini-deny-write"' in ln else ln
        for ln in BASE_LINES]))
    rc2, out2 = run_audit(make_root(drop_failures=True))
    check(rc1 != 0 and "F-случая" in out1 and rc2 != 0 and "F-случая" in out2,
          "реактивный исток без живого F-случая краснит")

    # 9. Отсутствие манифеста — красное (fail-closed, не вакуумный PASS).
    rc, out = run_audit(make_root(drop_manifest=True))
    check(rc != 0 and "нет манифеста" in out, "отсутствие манифеста краснит")

    # 10. Отсутствие policy.json — красное (поверхность правил сломана).
    rc, out = run_audit(make_root(drop_policy=True))
    check(rc != 0 and "policy.json" in out, "отсутствие policy.json краснит")

    # 11. Отсутствие core-rs/src — красное (поверхность кодов сломана).
    rc, out = run_audit(make_root(drop_src=True))
    check(rc != 0 and "core-rs" in out, "отсутствие core-rs/src краснит")

    # 12. Конструктивное с F-origin: genesis constructive + origin F-0001 —
    # красная (классификация обязана быть непротиворечивой). Строка S1_SCHEMA
    # ЗАМЕНЯЕТСЯ, а не добавляется: добавленный дубликат ловится проверкой
    # дубликатов раньше origin-валидации и маскирует предписанный отказ.
    rc, out = run_audit(make_root(manifest_lines=[
        entry("S1_SCHEMA", "code", "constructive", "F-0001") if '"S1_SCHEMA"' in ln else ln
        for ln in BASE_LINES]))
    check(rc != 0 and "конструктивное" in out, "конструктивное с F-origin краснит")

    passed = sum(1 for ok, _ in RESULTS if ok)
    for ok, message in RESULTS:
        print(f"[{'ok' if ok else 'FAIL'}] {message}")
    print(f"итог: {passed}/{len(RESULTS)}")
    return 0 if passed == len(RESULTS) else 1


if __name__ == "__main__":
    sys.exit(main())
