"""E-0116 JOURNAL-TYPED-R1: учёт асимметрий типизации журналов на мутантах.

RED TOOL-ABSENT @ ed4c4ad (research/outputs/JOURNAL-TYPED-R1-RED.txt):
на baseline прибор отсутствует, 15 асимметрий (4 производимых типа писателя
вне словаря проекции journal_event.TYPES, 7 вакансий словаря TYPES,
3 вакансии EVENT_TYPES реестра, нетипизированное поле event хост-журнала)
не учтены ничем. Здесь те же классы несоответствия на temp-корнях обязаны
дать предписанный rc: нелегализованная находка, устаревшая/битая/дублирующая
строка, неизвестный kind, отсутствие манифеста или источников — красные;
полное соответствие и тип в словаре без новой находки — зелёные.

Запуск: python tests/test_journal_typed.py
Windows и POSIX: без QEMU, сети, сборки. Мутанты — temp-корни с мини-деревом
(core/*.py писатель, bin/journal_event.py, bin/registry_state.py,
bin/host_journal.py, lab/tools/registry.events.jsonl, манифест).
"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AUDIT = ROOT / "bin" / "journal_typed.py"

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


# Мини-дерево: писатель core/loop_writer.py производит run/start, tool/call,
# run/end (в словаре) и novel/foo (вне словара); словарь TYPES держит вакансию
# ghost/type; EVENT_TYPES держит вакансию admitted; host_journal без словаря.
MINI_WRITER = (
    "class Journal:\n"
    "    def start(self, task, model):\n"
    '        return self._append("run/start", {"task": task})\n'
    "    def call(self, call_id, name, arguments):\n"
    '        return self._append("tool/call", {"call_id": call_id})\n'
    "    def result(self, payload):\n"
    '        return self._append("tool/result", payload)\n'
    "    def end(self, status):\n"
    '        return self._append("run/end", {"status": status})\n'
    "    def odd(self, payload):\n"
    '        journal.event("novel/foo", payload)\n'
)
MINI_JOURNAL_EVENT = (
    'SCHEMA = "host-journal-event-v1"\n'
    "TYPES = frozenset({\n"
    '    "run/start", "run/end", "tool/call", "tool/result", "ghost/type",\n'
    "})\n"
)
MINI_REGISTRY_STATE = (
    "EVENT_TYPES = (\n"
    '    "genesis",\n'
    '    "candidate",\n'
    '    "admitted",\n'
    ")\n"
)
MINI_HOST_JOURNAL = (
    "def _validate_event(event):\n"
    "    if not isinstance(event, str) or not event:\n"
    "        raise JournalError('event должен быть непустой строкой')\n"
    "    return event\n"
)
MINI_REGISTRY_EVENTS = [
    {"at": "2026-12-05T00:00:00Z", "body": {}, "type": "genesis"},
    {"at": "2026-12-05T00:00:01Z", "body": {}, "type": "candidate"},
]

# Находки мини-дерева: novel/foo производится писателем вне словаря проекции,
# ghost/type — вакансия словаря, admitted — вакансия реестра,
# host-journal-v2 — нетипизированное поле event хост-журнала.
MINI_FINDINGS = [
    ("run_type_untyped", "novel/foo"),
    ("dictionary_type_never_produced", "ghost/type"),
    ("registry_type_never_used", "admitted"),
    ("host_event_untyped", "host-journal-v2"),
]


def make_root(manifest_lines: list[str] | None = None, drop_manifest: bool = False,
              writer_text: str | None = MINI_WRITER) -> Path:
    tmp = Path(tempfile.mkdtemp(prefix="journal-typed-"))
    (tmp / "bin").mkdir(parents=True)
    (tmp / "core").mkdir(parents=True)
    (tmp / "lab" / "tools").mkdir(parents=True)
    if writer_text is not None:
        (tmp / "core" / "loop_writer.py").write_text(writer_text, encoding="utf-8")
    (tmp / "bin" / "journal_event.py").write_text(MINI_JOURNAL_EVENT, encoding="utf-8")
    (tmp / "bin" / "registry_state.py").write_text(MINI_REGISTRY_STATE, encoding="utf-8")
    (tmp / "bin" / "host_journal.py").write_text(MINI_HOST_JOURNAL, encoding="utf-8")
    (tmp / "lab" / "tools" / "registry.events.jsonl").write_text(
        "\n".join(json.dumps(e, ensure_ascii=False) for e in MINI_REGISTRY_EVENTS) + "\n",
        encoding="utf-8")
    if not drop_manifest:
        lines = manifest_lines if manifest_lines is not None else [entry(kind, key)
                                                                  for kind, key in MINI_FINDINGS]
        (tmp / "lab" / "journal-typed.jsonl").write_text("\n".join(lines) + "\n",
                                                         encoding="utf-8")
    return tmp


def entry(kind: str, key: str) -> str:
    return json.dumps({"key": key, "kind": kind, "reason": "синтетика suite E-0116",
                       "date": "2026-12-05"}, ensure_ascii=False)


def main() -> int:
    # 1. Полное соответствие находок манифесту — зелёное (4:4).
    rc, out = run_audit(make_root())
    check(rc == 0, f"соответствие 4:4 зелёное (rc={rc})")

    # 2. Нелегализованная находка: строка novel/foo удалена — красная.
    rc, out = run_audit(make_root(manifest_lines=[entry(k, key) for k, key in MINI_FINDINGS
                                                  if key != "novel/foo"]))
    check(rc != 0 and "нелегализованная" in out, "нелегализованная находка краснит")

    # 3. Устаревшая строка: легализованной находки на дереве нет — красная.
    rc, out = run_audit(make_root(manifest_lines=[entry(k, key) for k, key in MINI_FINDINGS]
                                  + [entry("run_type_untyped", "no-such-type")]))
    check(rc != 0 and "устаревшая" in out, "устаревшая строка манифеста краснит")

    # 4. Битая jsonl-строка манифеста — красная.
    rc, out = run_audit(make_root(manifest_lines=[entry(k, key) for k, key in MINI_FINDINGS]
                                  + ["{broken json"]))
    check(rc != 0 and "битая строка" in out, "битая строка манифеста краснит")

    # 5. Неизвестный kind — красный.
    rc, out = run_audit(make_root(manifest_lines=[entry(k, key) for k, key in MINI_FINDINGS]
                                  + [entry("magic", "anything")]))
    check(rc != 0 and "неизвестный kind" in out, "неизвестный kind краснит")

    # 6. Дублирующая строка манифеста — красная.
    rc, out = run_audit(make_root(manifest_lines=[entry(k, key) for k, key in MINI_FINDINGS]
                                  + [entry("run_type_untyped", "novel/foo")]))
    check(rc != 0 and "дублирующая" in out, "дублирующая строка краснит")

    # 7. Отсутствие манифеста — красное (асимметрии не учтены, fail-closed).
    rc, out = run_audit(make_root(drop_manifest=True))
    check(rc != 0 and "нет манифеста" in out, "отсутствие манифеста краснит")

    # 8. Отсутствие core-писателя — красное (fail-closed источники).
    rc, out = run_audit(make_root(writer_text=None))
    check(rc != 0 and ("core" in out or "писател" in out), "отсутствие core-писателя краснит")

    # 9. Новый производимый тип без строки манифеста — красный.
    extra = MINI_WRITER + (
        "    def extra(self, payload):\n"
        '        self._append("extra/one", payload)\n'
    )
    rc, out = run_audit(make_root(writer_text=extra))
    check(rc != 0 and "extra/one" in out, "новый производимый тип без строки краснит")

    # 10. Негативный контроль: тип, входящий в словарь и производимый
    # (tool/call уже в словаре), не требует строки и не краснит.
    same = MINI_WRITER + (
        "    def again(self, call_id, name, arguments):\n"
        '        return self._append("tool/call", {"call_id": call_id})\n'
    )
    rc, out = run_audit(make_root(writer_text=same))
    check(rc == 0, f"тип в словаре не требует строки (rc={rc})")

    passed = sum(1 for ok, _ in RESULTS if ok)
    for ok, message in RESULTS:
        print(f"{'ok' if ok else 'FAIL'}: {message}")
    print(f"пройдено: {passed} из {len(RESULTS)}")
    return 0 if passed == len(RESULTS) else 1


if __name__ == "__main__":
    sys.exit(main())
