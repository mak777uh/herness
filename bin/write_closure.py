#!/usr/bin/env python3
"""write_closure — учёт production-записей комнаты вне инструментных замыканий (E-0118 WRITE-CLOSURE-R1).

Трёхуровневая модель (TRANSITION-0001): A политика (доказуемо), B посредник
(доказуемо), C замыкание (измеряется). Замыкание инструментов измеряет
closure_probe (E-0114 R2): write/net-маркеры в телах fn tool_<name>\\w*
сверяются с объявленными замыканиями реестра. Но production-записи комнаты
ВНЕ инструментных тел не измеряет никто: журнал прогона (journal.rs:
open/append/quarantine), атомарный писатель под корнем write_beneath
(loopmod.rs, create_new + симлинк-отказ), обрезка оборванного хвоста
run_task_resume, инфраструктура main.rs (capabilities/export_journal/
journal_durability/init_mode) и релей моста (relay.rs). Recon 05.12
(baseline e82c67a): 10 инфра-функций, учёт 0 («дисциплина вместо
прибора», класс E-0115/E-0116/E-0117). Прибор превращает слепоту в данные:
каждая находка обязана иметь строку-легализацию {key, kind, reason, date}
в lab/write-closure.jsonl; каждая строка обязана соответствовать живой
находке.

Источники (единственные, без второй копии списков):
  - core-rs/src/*.rs: исполняемая комната — единственная поверхность
    среза (harness bin/*.py — хост-инструментарий, вне среза);
  - bin/closure_probe.py: WRITE_MARKERS — единственное определение
    «записи» в проекте (импорт модуля, отсутствие файла — провал);
  - lab/write-closure.jsonl: манифест легализаций.

Классификация маркер-строк: use-импорты исключены (не call-сайты);
тестовая поверхность — от #[cfg(test)] (admission/journal/loopmod) или
#[cfg(all(test, target_os = "linux"))] + «mod tests» (head.rs, составной
cfg-атрибут со словом test) до конца модуля; граница отслеживается
подсчётом фигурных скобок ПОСЛЕ вырезания строковых/символьных
литералов и комментариев (инцидент GREEN: непарная '}' в байтовой
строке admission.rs закрывала тест-модуль раньше времени);
инструментные тела fn tool_\\w*
исключены — их замыкания судит closure_probe (examined = все строки
реестра); остальное — находка infra_write с ключом «relpath|fn»
(стабильным к сдвигу строк).

Fail-closed в обе стороны: нелегализованная находка, устаревшая/битая/
дублирующая строка, неизвестный kind, отсутствие манифеста, отсутствие
core-rs/src или closure_probe, ноль write-маркеров на всей поверхности
(сломано определение) — провал, не вакуумный PASS; счётчики печатаются
явно. Прибор судит учёт call-сайтов, не исполнение: fsync-семантику,
атомарность и права держат CI-прогоны, HSJ2-кадры, verify_journal и
netns-джобы.

    python bin/write_closure.py                # живое дерево
    python bin/write_closure.py --root TMP     # мутанты на копиях

Область прибора (J-01/ADR-0063): domain: git; quantifier: ∀; empty: FAIL
(нет core-rs/src, нет closure_probe или ноль маркеров — провал;
знаменатель печатается явно).
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

MANIFEST_REL = "lab/write-closure.jsonl"
CORE_RS_REL = "core-rs/src"
CLOSURE_PROBE_REL = "bin/closure_probe.py"
REQUIRED_KEYS = ("key", "kind", "reason", "date")
KINDS = ("infra_write",)
KEY_SEP = "|"

FN_ANY_RE = re.compile(r"^\s*(?:pub(?:\(crate\))?\s+)?fn\s+(\w+)")
# Конвенции дерева: #[cfg(test)] (admission/journal/loopmod) и составные
# атрибуты #[cfg(all(test, target_os = "linux"))] + mod tests (head.rs);
# любой cfg-атрибут со словом test открывает тестовую поверхность.
TEST_MARKER_RE = re.compile(r"#\[cfg\(.*\btest\b.*\)\]|^\s*mod\s+tests\b")
USE_LINE_RE = re.compile(r"^\s*(?:pub\s+)?use\b")
def _norm_str_end(text: str, quote: int) -> int | None:
    """Конец обычного строкового литерала (байтовые b"…" — тот же синтаксис)."""
    i = quote + 1
    n = len(text)
    while i < n:
        if text[i] == "\\":
            i += 2
        elif text[i] == '"':
            return i + 1
        elif text[i] == "\n":
            return None  # обычные строки не живут на нескольких строках
        else:
            i += 1
    return None


def _char_lit_end(text: str, quote: int) -> int | None:
    """Конец символьного литерала 'x'/'\\n'; времена жизни 'a — не литерал."""
    i = quote + 1
    if i < len(text) and text[i] == "\\":
        i += 2
    if i < len(text) and text[i] == "'":
        return i + 1  # эскейп-случай: i уже стоит на закрывающей кавычке
    if i + 1 < len(text) and text[i + 1] == "'":
        return i + 2
    return None


def _raw_str_end(text: str, r_pos: int, quote: int) -> int | None:
    """Конец сырой строки r#*"…"Raw*# (в том числе многострочной)."""
    hashes = quote - r_pos - 1
    closer = '"' + "#" * hashes
    k = text.find(closer, quote + 1)
    return k + len(closer) if k != -1 else None


def _literal_span(text: str, i: int) -> int | None:
    """Индекс за концом литерала, начинающегося в i (None — литерала нет)."""
    c = text[i]
    if c == '"':
        return _norm_str_end(text, i)
    if c == "'":
        return _char_lit_end(text, i)
    if c == "r":
        j = i + 1
        while j < len(text) and text[j] == "#":
            j += 1
        if j < len(text) and text[j] == '"':
            return _raw_str_end(text, i, j)
        return None
    if c == "b" and i + 1 < len(text):
        nxt = text[i + 1]
        if nxt == '"':
            return _norm_str_end(text, i + 1)
        if nxt == "'":
            return _char_lit_end(text, i + 1)
        if nxt == "r":
            j = i + 2
            while j < len(text) and text[j] == "#":
                j += 1
            if j < len(text) and text[j] == '"':
                return _raw_str_end(text, i + 1, j)
    return None


def _strip_literals(text: str) -> str:
    """Код файла без литералов и комментариев (конечный автомат, не регэксп).

    Инциденты GREEN (baseline e82c67a) — все три ломали подсчёт фигурных
    скобок тест-модуля:
      - admission.rs:657 b",\\"min_epoch\\":1}" — непарная '}' в байтовом
        литерале закрывала тест-модуль на строке 657;
      - loopmod.rs:2342 r#"{"rules":[ … ]}"# — многострочная raw-строка:
        построчный стрип оставлял закрывающую '}' строки-терминатора;
      - класс b"r") — 'r' в конце обычного литерала при регэкспе r(#*)"
        давал ложное начало raw-строки, проглатывавшее код до следующей
        кавычки (13 ложных совпадений в admission.rs). Автомат вырезает
        литерал атомарно от его начала. Времена жизни ('a) литералами не
        считаются; маркеры записи ищутся только в коде — вхождение в
        литерале или комментарии не call-сайт.
    """
    out: list[str] = []
    i, n = 0, len(text)
    while i < n:
        c = text[i]
        if c == "/" and i + 1 < n and text[i + 1] == "/":
            j = text.find("\n", i)
            i = n if j == -1 else j
            continue
        if c == "/" and i + 1 < n and text[i + 1] == "*":
            j = text.find("*/", i + 2)
            i = n if j == -1 else j + 2
            continue
        prev = text[i - 1] if i else ""
        if not (prev.isalnum() or prev == "_"):
            end = _literal_span(text, i)
            if end is not None:
                i = end
                continue
        out.append(c)
        i += 1
    return "".join(out)


def _brace_delta(line: str) -> int:
    """Баланс фигурных скобок строки кода после file-level _strip_literals."""
    return line.count("{") - line.count("}")


def load_markers(root: Path) -> tuple[str, ...]:
    """WRITE_MARKERS из bin/closure_probe.py — единственное определение записи."""
    import importlib.util

    path = root / CLOSURE_PROBE_REL
    spec = importlib.util.spec_from_file_location("wc_closure_probe", path)
    if spec is None or spec.loader is None:
        raise ValueError(f"{CLOSURE_PROBE_REL}: не загружается как модуль")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    markers = getattr(module, "WRITE_MARKERS", None)
    if not isinstance(markers, (tuple, list)) or not markers:
        raise ValueError(f"{CLOSURE_PROBE_REL}: WRITE_MARKERS пуст/отсутствует")
    return tuple(str(m) for m in markers)


def scan_findings(root: Path, markers: tuple[str, ...]) -> tuple[set[tuple[str, str]], dict]:
    """Живые находки: {(kind, «relpath|fn»), …} + счётчики классификации.

    Тестовая поверхность: от строки с #[cfg(test)] или «mod tests» до
    закрытия модуля (подсчёт фигурных скобок строки); инструментные тела
    fn tool_\\w* и use-импорты исключены.
    """
    findings: set[tuple[str, str]] = set()
    stats: dict = {"files": 0, "marker_lines": 0, "excluded_use": 0,
                   "excluded_tool": 0, "excluded_test": 0, "findings": 0}
    src_dir = root / CORE_RS_REL
    for path in sorted(src_dir.rglob("*.rs")):
        rel = path.relative_to(root).as_posix()
        stats["files"] += 1
        text = path.read_text(encoding="utf-8", errors="replace")
        # file-level: литералы и комментарии вырезаются автоматом до
        # построчного прохода (см. _strip_literals).
        lines = _strip_literals(text).splitlines()
        current_fn: str | None = None
        in_test = False
        test_depth = 0
        test_pending = False
        for line in lines:
            if in_test:
                if any(marker in line for marker in markers):
                    stats["marker_lines"] += 1
                    stats["excluded_test"] += 1
                test_depth += _brace_delta(line)
                if test_depth > 0:
                    continue
                in_test = False
                continue
            if test_pending:
                # ждали открывающую скобку тестового модуля
                if "{" in line:
                    in_test = True
                    test_depth = _brace_delta(line)
                    test_pending = False
                    if test_depth > 0:
                        continue
                    in_test = False
                elif TEST_MARKER_RE.search(line):
                    continue  # последовательные атрибуты
                else:
                    test_pending = False
            match = FN_ANY_RE.match(line)
            if match:
                current_fn = match.group(1)
            if TEST_MARKER_RE.search(line):
                test_pending = True
                continue
            if not any(marker in line for marker in markers):
                continue
            stats["marker_lines"] += 1
            if USE_LINE_RE.match(line):
                stats["excluded_use"] += 1
            elif current_fn and current_fn.startswith("tool_"):
                stats["excluded_tool"] += 1
            else:
                findings.add(("infra_write", f"{rel}{KEY_SEP}{current_fn or '<нет-fn>'}"))
    return findings, stats


def load_manifest(path: Path) -> tuple[set[tuple[str, str]], list[str]]:
    """Строки манифеста -> ({(kind, key), …}, проблемы парсинга)."""
    entries: set[tuple[str, str]] = set()
    problems: list[str] = []
    name = path.name
    for lineno, line in enumerate(path.read_text(encoding="utf-8", errors="replace")
                                  .splitlines(), 1):
        if not line.strip():
            continue
        try:
            obj = json.loads(line)
        except json.JSONDecodeError as exc:
            problems.append(f"{name}:{lineno}: битая строка манифеста: {exc.msg}")
            continue
        if not isinstance(obj, dict) or any(k not in obj or not str(obj[k]).strip()
                                           for k in REQUIRED_KEYS):
            problems.append(f"{name}:{lineno}: строка без обязательных непустых полей {REQUIRED_KEYS}")
            continue
        if obj["kind"] not in KINDS:
            problems.append(f"{name}:{lineno}: неизвестный kind {obj['kind']!r}")
            continue
        key = (obj["kind"], obj["key"])
        if key in entries:
            problems.append(f"{name}:{lineno}: дублирующая строка ({obj['kind']}, {obj['key']})")
            continue
        entries.add(key)
    return entries, problems


def audit(root: Path, manifest_rel: str = MANIFEST_REL) -> tuple[list[str], dict]:
    """Проблемы соответствия манифеста живым находкам + отчёт со счётчиками."""
    root = Path(root).resolve()
    stats: dict = {"files": 0, "marker_lines": 0, "excluded_use": 0,
                   "excluded_tool": 0, "excluded_test": 0,
                   "findings": 0, "entries": 0}
    problems: list[str] = []
    manifest_path = root / manifest_rel
    if not manifest_path.exists():
        problems.append(f"{manifest_rel}: нет манифеста легализаций — "
                        f"инфра-записи комнаты не учтены (fail-closed)")
    src_dir = root / CORE_RS_REL
    if not src_dir.is_dir() or not list(src_dir.rglob("*.rs")):
        problems.append(f"{CORE_RS_REL}: исходники комнаты отсутствуют — "
                        f"прибор не может судить (fail-closed)")
    if not (root / CLOSURE_PROBE_REL).exists():
        problems.append(f"{CLOSURE_PROBE_REL}: источник определения записи отсутствует — "
                        f"прибор не может судить (fail-closed)")
    if problems:
        return problems, stats
    try:
        markers = load_markers(root)
    except Exception as exc:  # noqa: BLE001
        problems.append(f"{CLOSURE_PROBE_REL}: определение записи не читается: "
                        f"{type(exc).__name__}: {exc}")
        return problems, stats
    findings, stats = scan_findings(root, markers)
    stats["findings"] = len(findings)
    if not stats["marker_lines"]:
        problems.append(f"{CORE_RS_REL}: write-маркеры не найдены ни в одной строке — "
                        f"определение записи не работает (fail-closed)")
        return problems, stats
    declared, manifest_problems = load_manifest(manifest_path)
    stats["entries"] = len(declared)
    problems += manifest_problems
    for kind, key in sorted(findings - declared):
        problems.append(f"нелегализованная находка: {kind} {key} — "
                        f"production-запись вне инструментных замыканий без строки манифеста")
    for kind, key in sorted(declared - findings):
        problems.append(f"устаревшая строка манифеста: {kind} {key} — "
                        f"такой находки на дереве нет")
    return problems, stats


def problems(root: Path, manifest_rel: str = MANIFEST_REL) -> list[str]:
    """Гейт-поверхность: только список проблем (пустой = зелёный)."""
    probs, _stats = audit(root, manifest_rel)
    return probs


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="аудит production-записей комнаты вне инструментных замыканий (E-0118 WRITE-CLOSURE-R1)")
    parser.add_argument("--root", default=".", help="корень дерева (по умолчанию текущий)")
    parser.add_argument("--manifest", default=MANIFEST_REL, help="путь манифеста относительно root")
    args = parser.parse_args(argv)
    try:
        probs, stats = audit(Path(args.root), args.manifest)
    except Exception as exc:  # noqa: BLE001
        print(f"аудит недоступен: {type(exc).__name__}: {exc}")
        print("вердикт: FAIL")
        return 1
    print(f"файлов core-rs/src: {stats['files']}")
    print(f"строк с write-маркерами: {stats['marker_lines']}")
    print(f"исключено (use-импорты): {stats['excluded_use']}")
    print(f"исключено (tool-тела, территория closure_probe): {stats['excluded_tool']}")
    print(f"исключено (тестовая поверхность): {stats['excluded_test']}")
    print(f"находок инфра-записей: {stats['findings']}")
    print(f"строк манифеста: {stats['entries']}")
    for line in probs:
        print(f"[FAIL] {line}")
    print("вердикт: FAIL" if probs else "вердикт: PASS")
    return 1 if probs else 0


if __name__ == "__main__":
    sys.exit(main())
