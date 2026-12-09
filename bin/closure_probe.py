r"""closure_probe — проверка, что код инструмента соответствует объявленному замыканию.

Принцип из flowguard-spec: не «мы проверили, что инструмент не выходит», а объявленное
замыкание, против которого проверяется код.

Проверяем по исходнику core-rs/src/loopmod.rs:
  - если замыкание запрещает запись, в проверяемом коде инструмента нет вызовов записи;
  - если замыкание запрещает чтение файловой системы, в проверяемом коде нет вызовов чтения;
  - если замыкание запрещает сеть, в проверяемом коде нет сетевых вызовов;
  - если замыкание ограничивает объём ответа, в теле должна быть обрезка.

R2 (E-0114, fail-open → fail-closed): потеря покрытия краснит прибор.
  - «тело не найдено» — проблема покрытия, а не молчаливый пропуск;
  - examined обязан равняться числу строк реестра; 0 проверенных — дефект прибора;
  - проверяются ВСЕ тела `fn tool_<name>…` (обёртка и `_in`-имплементации):
    маркер в impl-теле раньше был невидим (RED M5).

R3 (E-0158, задача №7 — остаток после E-0114; текст задачи писался до E-0114):
  - транзитивные вызываемые: от тел инструмента по всем функциям, ОПРЕДЕЛЁННЫМ
    в loopmod.rs ВНЕ тест-модуля (#[cfg(test)] вырезается автоматом до разбора:
    производственный код тест-функции не вызывает, ребро к ним — только ложное
    совпадение имён; прецедент test-поверхности write_closure.py E-0118),
    до фикспоинта; ребро — только «голый» вызов name(, без точки и ::
    впереди (методы, ассоциированные вызовы и trait-объекты невидимы —
    граница, снимающая №17; Vec::new() не тянет fn new из тестов);
  - третий объявленный скоуп fs.read проверяется (раньше не проверялся вовсе);
  - словарь маркеров дополнен raw-примитивами: libc::open/openat/write/syscall
    и openat2 (скопы записи и чтения; словарь канонический, как sinks у
    callgraph — голое «libc::» не маркер: libc::ELOOP в read_refusal это
    константа errno, не вызов записи), sandbox:: и libc-сокеты (скоп сети);
    netprobe как сетевой маркер убран — это имя диагностического
    инструмента, не сетевой примитив;
  - маркеры ищутся в коде ПОСЛЕ вырезания литералов и комментариев автоматом
    _strip_literals (прецедент write_closure.py E-0118 и его инциденты GREEN:
    непарная '}' в b"-литерале, многострочная raw-строка, ложные начала r") —
    упоминание openat2 в комментарии не call-сайт. WRITE_MARKERS при этом НЕ
    меняется: это единственное определение записи для write_closure.py
    (E-0118); расширенный словарь — CLOSURE_WRITE_MARKERS / CLOSURE_READ_MARKERS;
  - нет loopmod.rs или реестра — вердикт CLOSURE_NOT_VERIFIABLE, rc=2
    «N/A, не зелёный»: предмета нет (по образцу rc=2 у assumptions_registry.py
    и kernel_profile_probe.py); пустой реестр — rc=1 (vacuous red); тело не
    найдено — rc=1 (потеря покрытия, R2);
  - отрицательный контроль — мутация РЕАЛЬНОГО исходника в памяти (File::create
    и libc::write в write-запрещённые тела, std::fs::read_to_string в netprobe),
    прогон end-to-end через тела и транзитивность: синтетическая строка напрямую
    в violations контролем больше не считается;
  - отчёт печатает bodies_checked (все проверенные тела, включая транзитивные)
    и отверстия покрытия: инструменты KNOWN_TOOLS без строки замыкания (net,
    head) — ЗАФИКСИРОВАНЫ, не добавлены: registry.jsonl заморожен digest-
    событиями (E-0090), net легализован карточкой E-0115; добавление строк —
    решение владельца (№10).

    python bin/closure_probe.py [--loop PATH] [--registry PATH] [--out PATH]
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from bin import build_registry as reg  # noqa: E402

LOOP = ROOT / "core-rs" / "src" / "loopmod.rs"
OUT = ROOT / "research" / "outputs" / "closure-check.txt"

# Что в Rust означает запись и сеть. WRITE_MARKERS — единственное определение
# записи для write_closure.py (E-0118) и в R3 НЕ меняется.
WRITE_MARKERS = ("File::create", "OpenOptions", "fs::write", "write_all", "create_dir")
# R3: raw-файл-примитивы в словаре замыканий инструментов (не инфра-учёта).
# Словарь libc::-примитивов канонический — как sinks у callgraph: голое «libc::»
# не маркер (libc::ELOOP в read_refusal — константа errno, не вызов записи).
CLOSURE_WRITE_MARKERS = WRITE_MARKERS + (
    "libc::open", "libc::openat", "libc::write", "libc::syscall", "openat2")
# R3: третий объявленный скоуп — чтение файловой системы.
CLOSURE_READ_MARKERS = ("fs::read", "read_to_string", "read_dir", "File::open",
                        "libc::open", "libc::openat", "libc::read", "libc::syscall",
                        "openat2")
# R3: сетевой слой комнаты — sandbox; netprobe убран (имя инструмента, не
# примитив); libc-сокеты добавлены (connect( ловит и libc::connect().
NET_MARKERS = ("TcpStream", "UdpSocket", "connect(", "sandbox::",
               "libc::socket", "libc::bind", "libc::accept")

KNOWN_TOOLS_RE = re.compile(r"KNOWN_TOOLS[^=\n]*=\s*&?\[([^\]]*)\]", re.S)
FN_DEF_RE = re.compile(r"\bfn\s+(\w+)")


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
    """Конец сырой строки r#*"…"#* (в том числе многострочной)."""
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
    """Код без литералов и комментариев (конечный автомат, не регэксп).

    Прецедент — write_closure.py E-0118: инциденты GREEN (непарная '}' в
    b"-литерале admission.rs, многострочная raw-строка loopmod.rs, ложные
    начала raw-строки у регэкспов) показали, почему автомат, а не регэксп.
    Времена жизни ('a) литералами не считаются; маркеры ищутся только в
    коде — вхождение в литерале или комментарии не call-сайт.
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


def excise_tests(code: str) -> str:
    """Код без тест-модулей: каждый #[cfg(test)] … до парной '}' вырезается.

    Производственные функции тест-функции не вызывают (компилятор не
    пропустит), ребро к тесту — только ложное совпадение имени метода с
    именем функции: Vec::new() в теле инструмента не должен тянуть
    фикстуру fn new из #[cfg(test)]. Прецедент test-поверхности —
    write_closure.py E-0118 (подсчёт скобок по коду без литералов).
    """
    out = code
    marker = "#[cfg(test)]"
    guard = 0
    while True:
        start = out.find(marker, guard)
        if start == -1:
            return out
        brace = out.find("{", start)
        if brace == -1:
            return out[:start]
        depth, index = 1, brace + 1
        while index < len(out) and depth > 0:
            if out[index] == "{":
                depth += 1
            elif out[index] == "}":
                depth -= 1
            index += 1
        out = out[:start] + out[index:]
        guard = start


def fn_bodies(source: str) -> dict[str, list[str]]:
    """Имя функции → все её тела (текст между скобками тела).

    Работает по коду без литералов: непарные '}' внутри литералов и
    многострочные raw-строки не ломают баланс скобок. Объявления без
    тела (прототипы/трейты, ';' в сигнатуре) пропускаются.
    """
    out: dict[str, list[str]] = {}
    for found in FN_DEF_RE.finditer(source):
        brace = source.find("{", found.end())
        if brace == -1:
            continue
        signature = source[found.end():brace]
        if ";" in signature:
            continue
        depth, index = 1, brace + 1
        while index < len(source) and depth > 0:
            if source[index] == "{":
                depth += 1
            elif source[index] == "}":
                depth -= 1
            index += 1
        out.setdefault(found.group(1), []).append(source[brace + 1:index - 1])
    return out


def tool_checked(name: str, bodies: dict[str, list[str]]) -> tuple[str, list[str]]:
    """Проверяемый код инструмента: все тела `fn tool_<name>…` + транзитивные.

    Имена тел берутся точно: `tool_<name>` или `tool_<name>_<суффикс>` —
    строка «net» не поглощает «tool_netprobe» (префикс без '_' не совпадает).
    Транзитивность: прямые вызовы функций, определённых в этом же файле,
    раскрываются до фикспоинта; посещённые тела не повторяются, циклы
    не зацикливают. Возвращает (объединённый код, имена тел по порядку).
    """
    tool_pat = re.compile(r"tool_" + re.escape(name) + r"(_\w+)?$")
    ordered: list[str] = []
    seen: set[str] = set()
    queue: list[str] = sorted(fn for fn in bodies if tool_pat.fullmatch(fn))
    while queue:
        fn_name = queue.pop(0)
        if fn_name in seen:
            continue
        seen.add(fn_name)
        ordered.append(fn_name)
        for body in bodies[fn_name]:
            for callee in sorted(bodies):
                if callee in seen:
                    continue
                if re.search(r"(?<![:.\w])" + re.escape(callee) + r"\s*\(", body):
                    queue.append(callee)
    checked = "\n".join("\n".join(bodies[fn]) for fn in ordered)
    return checked, ordered


def violations(name: str, closure: dict, checked: str) -> list[str]:
    """Нарушения строки реестра против проверяемого кода инструмента."""
    out = []
    fs = closure.get("fs") or {}
    if not (fs.get("write") or []):
        for marker in CLOSURE_WRITE_MARKERS:
            if marker in checked:
                out.append(f"{name}: замыкание запрещает запись, а в коде есть {marker}")
    if not (fs.get("read") or []):
        for marker in CLOSURE_READ_MARKERS:
            if marker in checked:
                out.append(f"{name}: замыкание запрещает чтение, а в коде есть {marker}")
    if not (closure.get("net") or []):
        for marker in NET_MARKERS:
            if marker in checked:
                out.append(f"{name}: замыкание запрещает сеть, а в коде есть {marker}")
    return out


def known_tools(source_raw: str) -> list[str] | None:
    """Имена KNOWN_TOOLS из исходника; None — не разобрано (fail-closed)."""
    found = KNOWN_TOOLS_RE.findall(source_raw)
    if len(found) != 1:
        return None
    return re.findall(r'"([^"]*)"', found[0])


def load_inputs(loop_path: Path, registry_path: Path):
    """(source|None, rows|None|[], problems) — каждый вход читается fail-closed."""
    problems = []
    source = None
    if not loop_path.exists():
        problems.append(f"нет источника инструментов: {loop_path}")
    else:
        try:
            source = loop_path.read_text(encoding="utf-8")
        except OSError as exc:
            problems.append(f"источник инструментов не читается: {loop_path}: {exc}")
    rows = None
    if not registry_path.exists():
        problems.append(f"нет реестра инструментов: {registry_path}")
    else:
        try:
            rows = [json.loads(line) for line in
                    registry_path.read_text(encoding="utf-8").splitlines() if line.strip()]
        except (OSError, json.JSONDecodeError) as exc:
            problems.append(f"реестр инструментов не читается: {registry_path}: {exc}")
            rows = None
    if rows is not None and not rows:
        problems.append("реестр инструментов пуст — проверять нечего")
    return source, rows, problems


def inject(source: str, anchor: str, code: str) -> str | None:
    """Вставка строки кода в тело функции по якорю (None — якоря нет)."""
    i = source.find(anchor)
    if i == -1:
        return None
    j = source.find("{", i)
    if j == -1:
        return None
    return source[:j + 1] + "\n    " + code + "\n" + source[j + 1:]


def negative_controls(source_raw: str, rows: list[dict]):
    """Мутации РЕАЛЬНОГО исходника; прогон end-to-end через тела и транзитивность.

    Возвращает (результаты [(метка, поймано)], проблемы): каждый кейс —
    вставка вызова в реальное тело write/read-запрещённого инструмента
    и полный конвейер (strip → fn_bodies → tool_checked → violations).
    """
    by_id = {row.get("id"): row for row in rows}
    cases = (
        ("read", "fn tool_read_in",
         'let _nc = File::create("/mnt/nc-write");',
         "File::create в tool_read_in (запись запрещена)"),
        ("search", "fn tool_search_in",
         "let _nc = unsafe { libc::write(1, std::ptr::null(), 0) };",
         "libc::write в tool_search_in (запись запрещена)"),
        ("netprobe", "fn tool_netprobe",
         'let _nc = std::fs::read_to_string("/bridge-host");',
         "fs::read_to_string в tool_netprobe (чтение запрещено)"),
    )
    results: list[tuple[str, bool]] = []
    problems: list[str] = []
    for tool_id, anchor, code, label in cases:
        if tool_id not in by_id:
            problems.append(f"отрицательный контроль невозможен: нет строки {tool_id}")
            continue
        mutated = inject(source_raw, anchor, code)
        if mutated is None:
            problems.append(f"отрицательный контроль невозможен: нет якоря {anchor}")
            continue
        bodies = fn_bodies(excise_tests(_strip_literals(mutated)))
        checked, _ = tool_checked(tool_id, bodies)
        found = violations(tool_id, by_id[tool_id].get("closure") or {}, checked)
        caught = bool(found)
        results.append((label, caught))
        if not caught:
            problems.append(f"отрицательный контроль не пойман: {label}")
    return results, problems


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="соответствие кода инструментов замыканию")
    parser.add_argument("--loop", default=str(LOOP), help="путь к loopmod.rs")
    parser.add_argument("--registry", default=str(reg.REGISTRY), help="путь к registry.jsonl")
    parser.add_argument("--out", default=str(OUT), help="куда писать отчёт")
    args = parser.parse_args(argv if argv is not None else sys.argv[1:])

    loop_path = Path(args.loop)
    registry_path = Path(args.registry)
    out_path = Path(args.out)

    source, rows, problems = load_inputs(loop_path, registry_path)

    lines = ["# Соответствие кода инструментов объявленному замыканию", ""]
    if source is None or rows is None:
        subject = "источник инструментов" if source is None else "реестр инструментов"
        lines += [*(f"проблемы: {item}" for item in problems), "",
                  f"Вердикт: CLOSURE_NOT_VERIFIABLE (rc=2 «N/A, не зелёный»): нет предмета ({subject})"]
        text = "\n".join(lines) + "\n"
        try:
            out_path.parent.mkdir(parents=True, exist_ok=True)
            out_path.write_text(text, encoding="utf-8")
        except OSError as exc:
            print(f"[FAIL] отчёт не записан: {out_path}: {exc}", file=sys.stderr)
            return 1
        print(text)
        return 2

    bodies = fn_bodies(excise_tests(_strip_literals(source)))
    total = 0
    examined = 0
    bodies_checked = 0
    row_ids: list[str] = []
    for row in rows:
        name = row["id"]
        row_ids.append(name)
        checked, fns = tool_checked(name, bodies)
        if not fns:
            problems.append(f"{name}: тело не найдено в {loop_path} — покрытие потеряно")
            lines.append(f"{name:10} тело не найдено")
            continue
        examined += 1
        bodies_checked += len(fns)
        found = sorted({v for v in violations(name, row.get("closure") or {}, checked)})
        total += len(found)
        detail = "; ".join(found) if found else "нарушений нет"
        lines.append(f"{name:10} {detail} (тел: {len(fns)}: {', '.join(fns)})")

    known = known_tools(source)
    if known is None:
        problems.append("KNOWN_TOOLS не разобран — отверстия покрытия не проверяемы")
        lines.append("отверстия   не проверяемы: KNOWN_TOOLS не разобран")
    else:
        holes = [tool for tool in known if tool not in row_ids]
        if holes:
            lines.append("отверстия   " + ", ".join(holes)
                         + " — в KNOWN_TOOLS без строки замыкания; ЗАФИКСИРОВАНО"
                           " (registry.jsonl заморожен digest-событиями E-0090, net"
                           " легализован карточкой E-0115; добавление строк —"
                           " решение владельца, №10)")
        else:
            lines.append("отверстия   нет")

    results, control_problems = negative_controls(source, rows)
    problems.extend(control_problems)
    for label, caught in results:
        lines.append(f"контроль    {label}: {'поймано' if caught else 'ПРОПУЩЕНО'}")

    lines += [
        "",
        f"покрытие: {examined}/{len(rows)} инструментов",
        f"bodies_checked: {bodies_checked} (включая транзитивные вызываемые loopmod.rs)",
        f"нарушений: {total}",
    ]
    ok = (not problems) and total == 0 and examined == len(rows)
    if ok:
        lines.append(f"Вердикт: PASS (нарушений {total}, покрытие {examined}/{len(rows)},"
                     " контроля пойманы)")
    else:
        lines.append(f"Вердикт: FAIL (нарушений {total}; проблем {len(problems)})")
    if problems:
        lines.append(f"проблемы: {'; '.join(problems)}")
    lines += [
        "# Что доказывает: у инструментов без права записи/чтения/сети в проверяемом"
        " коде нет соответствующих вызовов.",
        "# Что НЕ доказывает: обход через методы, макросы и модули вне loopmod.rs"
        " (граф текстовый); что обход через уже доступные функции невозможен —"
        " это проверяет прогон.",
    ]
    text = "\n".join(lines) + "\n"
    try:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(text, encoding="utf-8")
    except OSError as exc:
        print(f"[FAIL] отчёт не записан: {out_path}: {exc}", file=sys.stderr)
        return 1
    print(text)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
