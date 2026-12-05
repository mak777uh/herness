"""E-0118 WRITE-CLOSURE-R1: учёт production-записей комнаты вне инструментных
замыканий на мутантах.

RED TOOL-ABSENT @ e82c67a (research/outputs/WRITE-CLOSURE-R1-RED.txt):
на baseline прибор отсутствует, 10 инфра-функций с записью вне tool-тел
(journal.rs open/append/quarantine, loopmod.rs write_beneath/run_task_resume,
main.rs capabilities/export_journal/journal_durability/init_mode,
relay.rs run) не учтены ничем: closure_probe судит только fn tool_\\w*-тела.
Здесь те же классы несоответствия на temp-корнях обязаны дать предписанный
rc: нелегализованная запись, устаревшая/битая/дублирующая строка, неизвестный
kind, отсутствие манифеста или core-rs/src — красные; записи в tool-телах,
тестах и use-импортах, пустой манифест при нулевых находках — зелёные.

Запуск: python tests/test_write_closure.py
Windows и POSIX: без QEMU, сети, сборки. Мутанты — temp-корни с мини-деревом
(core-rs/src/mini.rs, манифест lab/write-closure.jsonl); прибор живой
(ROOT/bin/write_closure.py), определение записи — closure_probe.WRITE_MARKERS.
"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AUDIT = ROOT / "bin" / "write_closure.py"

RESULTS: list[tuple[bool, str]] = []


def check(flag: bool, message: str) -> None:
    RESULTS.append((bool(flag), message))


def run_audit(root: Path) -> tuple[int, str]:
    # Выход прибора декодируется UTF-8 явно: на Windows дочерний python пишет
    # UTF-8 в пайп, а locale-декодирование родителя (cp1251) даёт mojibake и
    # ложные FAIL русских подстрок. UTF-8 — контракт прибора на обеих платформах.
    try:
        proc = subprocess.run([sys.executable, str(AUDIT), "--root", str(root)],
                              capture_output=True, timeout=120)
        return proc.returncode, (proc.stdout + proc.stderr).decode("utf-8", errors="replace")
    except (OSError, subprocess.SubprocessError) as exc:
        return 127, f"TOOL-ABSENT/ошибка запуска: {type(exc).__name__}: {exc}"


# Мини-дерево: use-импорт с маркером (исключён), tool-тело с записью
# (исключено — территория closure_probe), две инфра-функции с записью
# (находки), #[cfg(test)]-модуль с фикстурой (исключён).
MINI_RS = (
    "use std::fs::{self, OpenOptions};\n"
    "\n"
    "pub fn tool_write_in(arg: &str) -> Result<String, String> {\n"
    "    let mut file = std::fs::OpenOptions::new().write(true).create_new(true).open(arg)?;\n"
    "    file.write_all(b\"payload\")\n"
    "}\n"
    "\n"
    "fn infra_journal(path: &str, body: &[u8]) {\n"
    "    std::fs::write(path, body);\n"
    "}\n"
    "\n"
    "fn infra_relay(out: &mut Vec<u8>, buf: &[u8], n: usize) {\n"
    "    let _ = out.write_all(&buf[..n]);\n"
    "}\n"
    "\n"
    "#[cfg(test)]\n"
    "mod tests {\n"
    "    fn fixture(path: &str) {\n"
    "        std::fs::write(path, b\"x\");\n"
    "    }\n"
    "}\n"
)
# Мини-дерево без инфра-записей: tool-тело, тест и use-импорт — все исключены.
MINI_RS_CLEAN = (
    "use std::fs::{self, OpenOptions};\n"
    "\n"
    "pub fn tool_write_in(arg: &str) -> Result<String, String> {\n"
    "    let mut file = std::fs::OpenOptions::new().write(true).create_new(true).open(arg)?;\n"
    "    file.write_all(b\"payload\")\n"
    "}\n"
    "\n"
    "#[cfg(test)]\n"
    "mod tests {\n"
    "    fn fixture(path: &str) {\n"
    "        std::fs::write(path, b\"x\");\n"
    "    }\n"
    "}\n"
)

MINI_FINDINGS = [
    ("infra_write", "core-rs/src/mini.rs|infra_journal"),
    ("infra_write", "core-rs/src/mini.rs|infra_relay"),
]


def make_root(manifest_lines: list[str] | None = None, drop_manifest: bool = False,
              drop_src: bool = False, rs_text: str = MINI_RS) -> Path:
    tmp = Path(tempfile.mkdtemp(prefix="write-closure-"))
    # Определение записи обязано лежать в temp-корне: прибор fail-closed на
    # отсутствие closure_probe (инцидент GREEN: без копии все 10 сценариев
    # краснели, suite давал 2/10 из ожидаемо-красных). closure_probe при
    # исполнении вставляет свой корень в sys.path и делает
    # from bin import build_registry — зависимость копируется тоже.
    (tmp / "bin").mkdir(parents=True)
    shutil.copyfile(ROOT / "bin" / "closure_probe.py", tmp / "bin" / "closure_probe.py")
    shutil.copyfile(ROOT / "bin" / "build_registry.py", tmp / "bin" / "build_registry.py")
    if not drop_src:
        (tmp / "core-rs" / "src").mkdir(parents=True)
        (tmp / "core-rs" / "src" / "mini.rs").write_text(rs_text, encoding="utf-8")
    if not drop_manifest:
        (tmp / "lab").mkdir(parents=True)
        lines = manifest_lines if manifest_lines is not None else [entry(kind, key)
                                                                  for kind, key in MINI_FINDINGS]
        (tmp / "lab" / "write-closure.jsonl").write_text("\n".join(lines) + "\n",
                                                         encoding="utf-8")
    return tmp


def entry(kind: str, key: str) -> str:
    return json.dumps({"key": key, "kind": kind, "reason": "синтетика suite E-0118",
                       "date": "2026-12-05"}, ensure_ascii=False)


def main() -> int:
    # 1. Полное соответствие находок манифесту — зелёное (2:2).
    rc, out = run_audit(make_root())
    check(rc == 0, f"соответствие 2:2 зелёное (rc={rc})")

    # 2. Нелегализованная запись: строка infra_journal удалена — красная.
    rc, out = run_audit(make_root(manifest_lines=[entry(k, key) for k, key in MINI_FINDINGS
                                                  if key != "core-rs/src/mini.rs|infra_journal"]))
    check(rc != 0 and "нелегализованная" in out, "нелегализованная запись краснит")

    # 3. Устаревшая строка: функции на дереве нет — красная.
    rc, out = run_audit(make_root(manifest_lines=[entry(k, key) for k, key in MINI_FINDINGS]
                                  + [entry("infra_write", "core-rs/src/mini.rs|no_such_fn")]))
    check(rc != 0 and "устаревшая" in out, "устаревшая строка манифеста краснит")

    # 4. Битая jsonl-строка манифеста — красная.
    rc, out = run_audit(make_root(manifest_lines=[entry(k, key) for k, key in MINI_FINDINGS]
                                  + ["{broken json"]))
    check(rc != 0 and "битая строка" in out, "битая строка манифеста краснит")

    # 5. Неизвестный kind — красный.
    rc, out = run_audit(make_root(manifest_lines=[entry(k, key) for k, key in MINI_FINDINGS]
                                  + [entry("magic", "core-rs/src/mini.rs|infra_journal")]))
    check(rc != 0 and "неизвестный kind" in out, "неизвестный kind краснит")

    # 6. Дублирующая строка манифеста — красная.
    rc, out = run_audit(make_root(manifest_lines=[entry(k, key) for k, key in MINI_FINDINGS]
                                  + [entry("infra_write", "core-rs/src/mini.rs|infra_journal")]))
    check(rc != 0 and "дублирующая" in out, "дублирующая строка краснит")

    # 7. Отсутствие манифеста — красное (инфра-записи не учтены, fail-closed).
    rc, out = run_audit(make_root(drop_manifest=True))
    check(rc != 0 and "нет манифеста" in out, "отсутствие манифеста краснит")

    # 8. Отсутствие core-rs/src — красное (fail-closed поверхность: комната
    # без исходников не даёт вакуумный PASS).
    rc, out = run_audit(make_root(drop_src=True))
    check(rc != 0 and "core-rs" in out, "отсутствие core-rs/src краснит")

    # 9. Новая инфра-запись без строки манифеста — красная.
    root = make_root()
    (root / "core-rs" / "src" / "extra.rs").write_text(
        "fn infra_extra(path: &str) {\n"
        "    std::fs::write(path, b\"x\");\n"
        "}\n", encoding="utf-8")
    rc, out = run_audit(root)
    check(rc != 0 and "extra.rs" in out, "новая инфра-запись без строки краснит")

    # 10. Негативный контроль: записи в tool-телах, в #[cfg(test)]-модуле и в
    # use-импорте не требуют строки; пустой манифест при нулевых находках
    # (все записи исключены) — зелёный.
    rc, out = run_audit(make_root(manifest_lines=[], rs_text=MINI_RS_CLEAN))
    check(rc == 0, f"исключённые записи не требуют строки (rc={rc})")

    passed = sum(1 for ok, _ in RESULTS if ok)
    for ok, message in RESULTS:
        print(f"[{'ok' if ok else 'FAIL'}] {message}")
    print(f"итог: {passed}/{len(RESULTS)}")
    return 0 if passed == len(RESULTS) else 1


if __name__ == "__main__":
    sys.exit(main())
