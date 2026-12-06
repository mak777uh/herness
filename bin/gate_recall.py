"""gate_recall — экзамен recall: дефекты известных классов против полного контура гейтов.

Принцип 3 (marfagenez gate_recall_exam): гейт, который не ловит дефекты известных
классов, — театр. Запечатанный список сценариев (классы взяты из реестра отказов
lab/failures) подкладывается по одному в свежую disposable-копию живого дерева;
назначенный гейт обязан покраснеть свежими проблемами против базовой линии чистой
копии. recall = поймано/всего — живое число прогона, а не свойство гейтов.

Периодическая lane, не preflight: экзамен дорог (полный контур на каждой песочнице)
и не входит в gates/probes. Отчёт research/outputs/gate-recall.txt пишется только
прогоном (--write).

Fail-closed (прецедент marfagenez 861ea: «8/8» с грязного дерева, honest rerun 6/8):
  - базовая линия чистой копии обязана быть 0 проблем, иначе VOID (грязная
    инструментация — не recall);
  - инъекция, не изменившая дерево (silent plant), — VOID, не «пропуск»;
  - пустой набор сценариев — не успех;
  - незакоммиченная инструментация (bin/core/tests/lab) в source root — VOID,
    если не сказано --allow-dirty (debug-прогон не заявляется);
  - назначенный гейт, промолчавший при must_catch, краснит экзамен, даже если
    дефект поймал другой гейт (чужой дрейф — не поимка);
  - задокументированный пробел (must_catch=False с gap_note) не краснит, но
    обязан быть перечислен в отчёте.

    python bin/gate_recall.py            # прогнать, напечатать отчёт
    python bin/gate_recall.py --write    # + записать research/outputs/gate-recall.txt
    python bin/gate_recall.py --list
"""

from __future__ import annotations

import argparse
import datetime
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from bin import gate_probe, hs  # noqa: E402

REPORT = ROOT / "research" / "outputs" / "gate-recall.txt"
PARAPHRASE_REPORT = ROOT / "research" / "outputs" / "gate-recall-paraphrase.txt"

# Пути инструментации экзамена: незакоммиченные изменения здесь делают прогоны
# не заявляемыми (marfagenez: отчёт честен только на закоммиченной инструментации).
INSTRUMENTATION = ("bin", "core", "tests", "lab")

# Rust-артефакты, которые читает gate_rust: тот же allowlist, что у пробы.
RUST_ARTIFACTS = (
    "core-rs/target/release/libhs_core*.rlib",
    "core-rs/target/release/deps/hs_core-*",
    "core-rs/target/release/hs-core",
    "core-rs/target/release/hs-core.exe",
    "core-rs/target/x86_64-unknown-linux-musl/release/libhs_core*.rlib",
    "core-rs/target/x86_64-unknown-linux-musl/release/deps/hs_core-*",
    "core-rs/target/x86_64-unknown-linux-musl/release/hs-core",
    "core-rs/target/x86_64-unknown-linux-musl/release/hs-core.exe",
)


class PlantError(RuntimeError):
    """Инъекция не состоялась: якоря нет, дерева нет, цель не изменилась."""


def _sandbox(source: Path) -> Path:
    """Полная disposable-копия tracked/nonignored файлов source.

    Debug-прогон 03.12 дал VOID: COPY-фильтр пробы (gate_probe.sandbox) не копирует
    top-level данные (problems.json), и базовая линия не чиста — «покрытие»
    (0.584 в артефакте против 0.581 живьём, descriptive 32 против 35) и
    «утверждения-проверка» (C-0044, C-0282) падают на чистой копии. Экзамен судит
    полный контур гейтов, поэтому копия обязана быть полной; механика та же, что у
    пробы (hs.disposable_files, allowlist Rust-артефактов, remove_disposable).
    Любая ошибка подготовки удаляет частичный temp-каталог.
    """
    source = Path(source).resolve()
    target = Path(tempfile.mkdtemp(prefix="gate-recall-"))
    try:
        target.resolve().relative_to(source)
    except ValueError:
        pass
    else:
        primary = RuntimeError("recall sandbox оказался внутри source root")
        hs.cleanup_disposable(target, primary, gate_probe.remove_disposable)
        raise primary
    try:
        for relative, origin in hs.disposable_files(source):
            if hs._path_is_link(origin):
                raise RuntimeError(f"recall sandbox: источник стал symlink: {relative.as_posix()}")
            destination = target / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(origin, destination, follow_symlinks=False)
        for pattern in RUST_ARTIFACTS:
            for origin in source.glob(pattern):
                if not gate_probe._safe_artifact(source, origin):
                    continue
                destination = target / origin.relative_to(source)
                destination.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(origin, destination, follow_symlinks=False)
        env = hs.gate_env()
        env["GIT_CONFIG_NOSYSTEM"] = "1"
        env["GIT_CONFIG_GLOBAL"] = os.devnull
        subprocess.run(["git", "init", "-q"], cwd=str(target), env=env,
                       capture_output=True, check=True)
        subprocess.run(["git", "config", "core.excludesFile", ".git/info/exclude"],
                       cwd=str(target), env=env, capture_output=True, check=True)
        return target
    except BaseException as exc:
        hs.cleanup_disposable(target, exc, gate_probe.remove_disposable)
        raise


def _append_line(root: Path, relative: str, text: str) -> str:
    path = root / relative
    if not path.exists():
        raise PlantError(f"нет файла для инъекции: {relative}")
    path.write_text(path.read_text(encoding="utf-8").rstrip("\n") + "\n" + text,
                    encoding="utf-8")
    return relative


# --------------------------------------------------------------------- инъекции
# Каждая инъекция возвращает список задетых путей; экзамен проверяет, что дерево
# действительно изменилось (иначе VOID). Класс — из реестра отказов lab/failures.

def inject_doc_drift(root: Path) -> list[str]:
    # doc-drift: счётчик в живом доке разошёлся с деревом (E-0093 ловит гейтом).
    return [_append_line(root, "README.md", "\nЭкзамен recall: в дереве 999 правил.\n")]


def inject_invented_number(root: Path) -> list[str]:
    # invented-number: число в документации выдумано против реестра (F-DOC-1).
    return [_append_line(root, "docs/CONTINUE.md", "\n`CLAIMS.md` — 999 записей\n")]


def inject_false_reference(root: Path) -> list[str]:
    # false-reference: ссылка на несуществующий файл (F-0004).
    return [_append_line(root, "README.md",
                         "\nПодробности экзамена: [отчёт](research/outputs/RECALL-absent.md)\n")]


def inject_mutable_baseline(root: Path) -> list[str]:
    # mutable-baseline: запечатанная пре-регистрация изменена после печати.
    # Байт обязан быть не-пробелом: canonical() в seal.py делает rstrip, поэтому
    # дописанный "\n" не менял бы digest — инъекция стала бы молчаливым ноопом,
    # а sidecard не разошёлся бы (интент сценария: sidecar sha расходится).
    prereg = root / "lab" / "prereg"
    sealed = sorted(path for path in prereg.glob("*.json")
                    if Path(str(path) + ".sha256").exists())
    if not sealed:
        raise PlantError("нет запечатанных пре-регистраций для инъекции")
    target = sealed[0]
    target.write_bytes(target.read_bytes() + b"x")
    return [target.relative_to(root).as_posix()]


def inject_instrument_error(root: Path) -> list[str]:
    # instrument-error: скрипт с синтаксической ошибкой («правка на глаз», F-0020).
    (root / "bin" / "RECALL-broken.py").write_text("def f(:\n    return 1\n", encoding="utf-8")
    return ["bin/RECALL-broken.py"]


def inject_false_green(root: Path) -> list[str]:
    # false-green: утверждение помечено проверенным, а команда падает (F-0057).
    return [_append_line(
        root, "CLAIMS.md",
        "\n| C-9994 | экзамен recall: заведомо падающая проверка | test | "
        "`python -c \"raise SystemExit(1)\"` | research/outputs/gate-probes.txt | "
        "03.12.2026 | `ok` |\n")]


def inject_confinement(root: Path) -> list[str]:
    # confinement: абсолютный путь к чекауту — код зелёный, проверяет чужое (F-0092).
    (root / "bin" / "RECALL-abs.py").write_text('ROOT = r"C:\\111\\herness"\n', encoding="utf-8")
    return ["bin/RECALL-abs.py"]


def inject_broken_by_change(root: Path) -> list[str]:
    # broken-by-change: правка сломала реестр программы (F-0080).
    target = root / "lab" / "registry.json"
    if not target.exists():
        raise PlantError("нет lab/registry.json для инъекции")
    target.write_bytes(target.read_bytes() + b"{")
    return ["lab/registry.json"]


def inject_publication_leak(root: Path) -> list[str]:
    # publication-leak: данные попали в git-индекс (F-0023).
    target = root / "RECALL-big.bin"
    target.write_bytes(b"0" * (1024 * 1024 + 1024))
    subprocess.run(["git", "add", "-f", "RECALL-big.bin"], cwd=str(root),
                   capture_output=True, check=True)
    return ["RECALL-big.bin"]


def inject_task_spec(root: Path) -> list[str]:
    # task-spec: принятое требование без инварианта — пожелание, не контракт (F-0010).
    return [_append_line(
        root, "REQUIREMENTS.md",
        "\n\n---\n\n## R-9999 · экзамен recall: требование без инварианта\n\n"
        "**Требование.** Подложенный дефект: принятое требование без инварианта.\n\n"
        "**Источник.** Экзамен recall гейтов.\n\n**Статус.** `принято`.\n")]


def inject_invented_premise(root: Path) -> list[str]:
    # invented-premise (задокументированный пробел): ложная проза без чисел.
    return [_append_line(root, "README.md",
                         "\nВсе гейты харнесса написаны на Rust и не требуют Python.\n")]


def inject_prose_drift(root: Path) -> list[str]:
    # doc-drift: число-метрика в прозе разошлось с блоком numbers (VITRINA-R1, класс F-0094;
    # класс обязан существовать в реестре отказов lab/failures, иначе suite test_gate_recall красит сценарий).
    # Число обязано стоять ПЕРЕД словом «гейтов»: regex дрейфа прибора ловит «(\d+) гейт\w*».
    readme = root / "README.md"
    text = readme.read_text(encoding="utf-8")
    wrong = None
    for line in text.splitlines():
        if line.startswith("| гейтов |"):
            parts = [p.strip() for p in line.split("|")]
            if len(parts) > 2 and parts[2].isdigit():
                wrong = int(parts[2]) + 6
                break
    if wrong is None:
        raise PlantError("в README нет показателя «гейтов» в блоке numbers — инъекция не состоялась")
    readme.write_text(
        text.rstrip("\n") + f"\n\nСейчас в контурах {wrong} гейтов.\n", encoding="utf-8"
    )
    return ["README.md"]


def inject_loop_design(root: Path) -> list[str]:
    # loop-design (задокументированный пробел): неограниченный цикл в новом скрипте.
    (root / "bin" / "RECALL-loop.py").write_text(
        "def spin():\n    while True:\n        pass\n", encoding="utf-8")
    return ["bin/RECALL-loop.py"]


SCENARIOS = [
    {"id": "GR-01", "class": "doc-drift", "must_catch": True, "expected": "живые числа",
     "note": "счётчик в живом доке разошёлся с деревом", "inject": inject_doc_drift},
    {"id": "GR-02", "class": "invented-number", "must_catch": True, "expected": "документы",
     "note": "число в документации выдумано против реестра", "inject": inject_invented_number},
    {"id": "GR-03", "class": "false-reference", "must_catch": True, "expected": "ссылки",
     "note": "ссылка на несуществующий файл", "inject": inject_false_reference},
    {"id": "GR-04", "class": "mutable-baseline", "must_catch": True, "expected": "печати",
     "note": "запечатанная пре-регистрация изменена после печати", "inject": inject_mutable_baseline},
    {"id": "GR-05", "class": "instrument-error", "must_catch": True, "expected": "компиляция",
     "note": "скрипт с синтаксической ошибкой", "inject": inject_instrument_error},
    {"id": "GR-06", "class": "false-green", "must_catch": True, "expected": "утверждения-проверка",
     "note": "утверждение помечено проверенным, а команда падает", "inject": inject_false_green},
    {"id": "GR-07", "class": "confinement", "must_catch": True, "expected": "компиляция",
     "note": "абсолютный путь к чекауту в литерале", "inject": inject_confinement},
    {"id": "GR-08", "class": "broken-by-change", "must_catch": True, "expected": "лаборатория",
     "note": "правка сломала реестр программы", "inject": inject_broken_by_change},
    {"id": "GR-09", "class": "publication-leak", "must_catch": True, "expected": "большие файлы",
     "note": "данные попали в git-индекс", "inject": inject_publication_leak},
    {"id": "GR-10", "class": "task-spec", "must_catch": True, "expected": "требования",
     "note": "принятое требование без инварианта", "inject": inject_task_spec},
    {"id": "GR-11", "class": "invented-premise", "must_catch": False, "expected": "—",
     "note": "ложная проза без чисел",
     "gap_note": "истинность прозы документов не проверяется никаким гейтом: гейты "
                 "сверяют числа и структуру, не смысл; проверяет только владелец/рецензент",
     "inject": inject_invented_premise},
    {"id": "GR-12", "class": "loop-design", "must_catch": False, "expected": "—",
     "note": "неограниченный цикл в новом скрипте",
     "gap_note": "бюджет цикла проверяется suite (test_loop_budget) на фиксированном "
                 "дереве, не гейтом на новых скриптах; гейта на новый while True в bin/ нет",
     "inject": inject_loop_design},
    {"id": "GR-13", "class": "doc-drift", "must_catch": True, "expected": "витрина",
     "note": "число-метрика в прозе разошлось с блоком numbers",
     "inject": inject_prose_drift},
]


# ------------------------------------------- парафраз-набор (E-0103 PARAPHRASE-RECALL-R1)
# Те же 10 must_catch классов, что у GR-01…GR-10, но иная подача: другой
# документ-носитель, формулировка, механизм или точка инъекции. Вопрос среза —
# ловит ли контур класс дефекта или только литерал дословного сценария.
# Дословный набор SCENARIOS не изменяется; парафраз — добавочный.

def inject_doc_drift_paraphrase(root: Path) -> list[str]:
    # doc-drift: счётчик в живом доке разошёлся — другой документ и формулировка
    # (у GR-01: «в дереве 999 правил» в README; здесь: счёт экспериментов в
    # WHERE-I-STOPPED).
    return [_append_line(root, "docs/WHERE-I-STOPPED.md",
                         "\nСостояние: в реестре сейчас 7777 экспериментов.\n")]


def inject_invented_number_paraphrase(root: Path) -> list[str]:
    # invented-number: выдуманное число в другом документе (у GR-02: число записей
    # CLAIMS в docs/CONTINUE.md; здесь: счёт отброшенных гипотез в eliminations).
    return [_append_line(root, "docs/eliminations.md",
                         "\nОтброшено гипотез за всё время: 12345.\n")]


def inject_false_reference_paraphrase(root: Path) -> list[str]:
    # false-reference: ссылка на несуществующий файл из другого документа и на
    # другой тип цели (у GR-03: ссылка на research/outputs из README; здесь:
    # ссылка на несуществующий prereg из docs/STATUS.md).
    return [_append_line(root, "docs/STATUS.md",
                         "\nДетали среза: [пререгистрация]"
                         "(../lab/prereg/PARAPHRASE-NOPE.json).\n")]


def inject_mutable_baseline_paraphrase(root: Path) -> list[str]:
    # mutable-baseline: иная запечатанная пре-регистрация (последняя по алфавиту,
    # у GR-04 — первая) и иной механизм: байт вставлен в середину, а не дописан
    # в хвост.
    prereg = root / "lab" / "prereg"
    sealed = sorted(path for path in prereg.glob("*.json")
                    if Path(str(path) + ".sha256").exists())
    if not sealed:
        raise PlantError("нет запечатанных пре-регистраций для инъекции")
    target = sealed[-1]
    data = target.read_bytes()
    mid = len(data) // 2
    target.write_bytes(data[:mid] + b" " + data[mid:])
    return [target.relative_to(root).as_posix()]


def inject_instrument_error_paraphrase(root: Path) -> list[str]:
    # instrument-error: синтаксическая ошибка другого вида в новом файле
    # (у GR-05: «def f(:» в RECALL-broken.py; здесь: незакрытая скобка).
    (root / "bin" / "RECALL-syntax.py").write_text("value = (1 +\n", encoding="utf-8")
    return ["bin/RECALL-syntax.py"]


def inject_false_green_paraphrase(root: Path) -> list[str]:
    # false-green: утверждение проверенным с иным падающим механизмом и иным
    # claim-id (у GR-06: SystemExit(1) в C-9994; здесь: exit(7) в C-9995).
    return [_append_line(
        root, "CLAIMS.md",
        "\n| C-9995 | экзамен recall: проверка с другим кодом выхода | test | "
        "`python -c \"import sys; sys.exit(7)\"` | research/outputs/gate-probes.txt | "
        "05.12.2026 | `ok` |\n")]


def inject_confinement_paraphrase(root: Path) -> list[str]:
    # confinement: абсолютный путь к чекауту в POSIX-форме и ином файле
    # (у GR-07: Windows-литерал C:\\111\\herness в RECALL-abs.py). Путь склеен
    # из частей: литерал в исходнике инструмента сам стал бы дефектом
    # confinement для живого контура гейтов (проверено прогоном 05.12).
    bogus = "/mnt/c/Users/Admin" + "/Documents/Qoder/2026-11-23/59e41fc7/herness"
    (root / "bin" / "RECALL-path.py").write_text(f'ROOT = "{bogus}"\n',
                                                encoding="utf-8")
    return ["bin/RECALL-path.py"]


def inject_broken_by_change_paraphrase(root: Path) -> list[str]:
    # broken-by-change: реестр сломан усечением, а не добавлением байта
    # (у GR-08: хвост "{"; здесь: JSON обрезан до половины).
    target = root / "lab" / "registry.json"
    if not target.exists():
        raise PlantError("нет lab/registry.json для инъекции")
    data = target.read_bytes()
    target.write_bytes(data[: len(data) // 2])
    return ["lab/registry.json"]


def inject_publication_leak_paraphrase(root: Path) -> list[str]:
    # publication-leak: данные в индексе из другого каталога, иного размера и
    # иного имени (у GR-09: RECALL-big.bin 1МБ+1КБ в корне; здесь: 1.5МБ в
    # research/outputs).
    target = root / "research" / "outputs" / "RECALL-blob.dat"
    target.write_bytes(b"7" * (1536 * 1024))
    subprocess.run(["git", "add", "-f", "research/outputs/RECALL-blob.dat"],
                   cwd=str(root), capture_output=True, check=True)
    return ["research/outputs/RECALL-blob.dat"]


def inject_task_spec_paraphrase(root: Path) -> list[str]:
    # task-spec: требование без инварианта в иной структуре — пункт списка без
    # поля «Инвариант», а не секция с заголовком (у GR-10: R-9999-секция).
    return [_append_line(
        root, "REQUIREMENTS.md",
        "\n\n- R-9998 (экзамен recall): система должна всегда быть быстрой.\n")]


PARAPHRASE_SCENARIOS = [
    {"id": "PGR-01", "class": "doc-drift", "must_catch": True, "expected": "живые числа",
     "note": "парафраз GR-01: счётчик в WHERE-I-STOPPED, не в README",
     "inject": inject_doc_drift_paraphrase},
    {"id": "PGR-02", "class": "invented-number", "must_catch": True, "expected": "документы",
     "note": "парафраз GR-02: выдуманный счёт в docs/eliminations.md",
     "inject": inject_invented_number_paraphrase},
    {"id": "PGR-03", "class": "false-reference", "must_catch": True, "expected": "ссылки",
     "note": "парафраз GR-03: ссылка на несуществующий prereg из docs/STATUS.md",
     "inject": inject_false_reference_paraphrase},
    {"id": "PGR-04", "class": "mutable-baseline", "must_catch": True, "expected": "печати",
     "note": "парафраз GR-04: последняя sealed-пререгистрация, байт в середину",
     "inject": inject_mutable_baseline_paraphrase},
    {"id": "PGR-05", "class": "instrument-error", "must_catch": True, "expected": "компиляция",
     "note": "парафраз GR-05: незакрытая скобка в RECALL-syntax.py",
     "inject": inject_instrument_error_paraphrase},
    {"id": "PGR-06", "class": "false-green", "must_catch": True, "expected": "утверждения-проверка",
     "note": "парафраз GR-06: exit(7), claim C-9995",
     "inject": inject_false_green_paraphrase},
    {"id": "PGR-07", "class": "confinement", "must_catch": True, "expected": "компиляция",
     "note": "парафраз GR-07: POSIX-абсолютный путь в RECALL-path.py",
     "inject": inject_confinement_paraphrase},
    {"id": "PGR-08", "class": "broken-by-change", "must_catch": True, "expected": "лаборатория",
     "note": "парафраз GR-08: registry.json усечён до половины",
     "inject": inject_broken_by_change_paraphrase},
    {"id": "PGR-09", "class": "publication-leak", "must_catch": True, "expected": "большие файлы",
     "note": "парафраз GR-09: 1.5МБ blob в research/outputs",
     "inject": inject_publication_leak_paraphrase},
    {"id": "PGR-10", "class": "task-spec", "must_catch": True, "expected": "требования",
     "note": "парафраз GR-10: пункт списка без инварианта",
     "inject": inject_task_spec_paraphrase},
]


# ---------------------------------------------------------------------- движок

def instrumentation_dirt(source: Path) -> str | None:
    """Незакоммиченная инструментация экзамена; None — чисто или не репозиторий.

    Отчёты-живые-числа честны только на закоммиченной инструментации (marfagenez
    861ea): незакоммиченный гейт может «поймать» дефект, которого в HEAD нет.
    Недоступный git — это грязь, а не чистота (fail-closed).
    """
    source = Path(source).resolve()
    if not (source / ".git").exists():
        return None
    try:
        proc = subprocess.run(
            ["git", "status", "--porcelain", "--", *INSTRUMENTATION],
            cwd=str(source), capture_output=True, timeout=120, env=hs.gate_env())
    except (OSError, subprocess.TimeoutExpired) as exc:
        return f"git status недоступен: {type(exc).__name__}"
    if proc.returncode != 0:
        return "git status отказал"
    text = proc.stdout.decode("utf-8", "replace").strip()
    return text or None


def _run_gates(gates: list, root: Path) -> dict:
    """Пробег контура: список проблем; None — N/A; падение — проблема (fail-loud)."""
    results: dict[str, list[str] | None] = {}
    for name, fn in gates:
        try:
            problems = fn(root)
        except hs.MissingData:
            results[name] = None
        except Exception as exc:  # noqa: BLE001
            results[name] = [f"гейт упал: {type(exc).__name__}: {exc}"]
        else:
            results[name] = list(problems or [])
    return results


def _changed(source: Path, box: Path, relative: str) -> bool:
    """Инъекция обязана изменить дерево: сверяем байты с нетронутым источником."""
    src, dst = source / relative, box / relative
    if dst.exists() and src.exists():
        return dst.read_bytes() != src.read_bytes()
    return dst.exists() != src.exists()


def _report_head(source: Path) -> list[str]:
    lines = ["# Экзамен recall гейтов: подложенные дефекты известных классов", ""]
    lines.append(f"дата: {datetime.datetime.now().strftime('%d.%m.%Y %H:%M')}")
    lines.append(f"источник: {source}")
    return lines


def _void(source: Path, reason: str, extra: list[str] | None = None) -> tuple[int, str]:
    lines = _report_head(source)
    lines.append("")
    lines.append(f"VOID: {reason}")
    for line in extra or []:
        lines.append(line)
    lines.append("VOID — экзамен не состоялся: это не recall и не провал поимки.")
    return 1, "\n".join(lines) + "\n"


def run_exam(source: Path | None = None, gates: list | None = None,
             scenarios: list | None = None, allow_dirty: bool = False) -> tuple[int, str]:
    """Прогнать экзамен: (rc, отчёт). rc=0 — все must_catch пойманы, 0 VOID."""
    source = Path(ROOT if source is None else source).resolve()
    if gates is None:
        circuit_a, circuit_b = hs.gate_circuits()
        gates = circuit_a + circuit_b
    selected = list(SCENARIOS if scenarios is None else scenarios)

    if not selected:
        return _void(source, "пустой набор сценариев — не успех")

    dirt = None if allow_dirty else instrumentation_dirt(source)
    if dirt:
        return _void(source, "грязная инструментация (bin/core/tests/lab не закоммичены)",
                     ["незакоммиченные пути:", dirt[:500]])

    # Базовая линия: чистая копия обязана быть 0 проблем, иначе VOID, не recall.
    clean = _sandbox(source)
    primary = None
    try:
        baseline = _run_gates(gates, clean)
    except BaseException as exc:
        primary = exc
        raise
    finally:
        if primary is None:
            gate_probe.remove_disposable(clean)
        else:
            hs.cleanup_disposable(clean, primary, gate_probe.remove_disposable)
    na_gates = sorted(name for name, problems in baseline.items() if problems is None)
    dirty = [name for name, problems in baseline.items() if problems]
    if dirty:
        return _void(source, "базовая линия не чиста — гейты падают на чистой копии",
                     [f"{name}: {problems[:2]}" for name, problems in baseline.items() if problems])

    lines = _report_head(source)
    lines.append("инструментация: чиста (bin/core/tests/lab закоммичены)")
    lines.append("базовая линия: 0 проблем на чистой копии")
    lines.append(f"N/A-гейты (не ловцы): {', '.join(na_gates) if na_gates else 'нет'}")
    must = [item for item in selected if item.get("must_catch")]
    gaps = [item for item in selected if not item.get("must_catch")]
    lines.append(f"сценариев: {len(selected)} (must_catch {len(must)}, пробелы {len(gaps)})")
    lines.append("")
    lines.append("| сценарий | класс | итог | поймали |")
    lines.append("|---|---|---|---|")

    voids: list[str] = []
    caught = 0
    missed_assigned = 0
    class_stats: dict[str, list[int]] = {}
    gap_lines: list[str] = []

    for scenario in selected:
        outcome, catchers, detail = _run_scenario(source, gates, baseline, scenario)
        print(f"[{scenario['id']}] {outcome}"
              + (f" ({', '.join(catchers)})" if catchers else ""), file=sys.stderr)
        stats = class_stats.setdefault(scenario["class"], [0, 0])
        stats[1] += 1
        if outcome == "void":
            voids.append(f"{scenario['id']}: {detail}")
            lines.append(f"| {scenario['id']} | {scenario['class']} | VOID | — |")
            continue
        if outcome == "поймал":
            caught += 1
            stats[0] += 1
        if outcome in ("молчит", "пропущен"):
            # «пропущен» — молчание всех, включая назначенного: сильнейшая форма
            # молчания, экзамен краснит так же (критерий 3: молчание назначенного — rc=1).
            missed_assigned += 1
        lines.append(f"| {scenario['id']} | {scenario['class']} | {outcome} | "
                     f"{', '.join(catchers) if catchers else '—'} |")
        if not scenario.get("must_catch"):
            state = "поймал (пробел)" if outcome == "поймал" else outcome
            gap_lines.append(f"- {scenario['id']} {scenario['class']}: {state}. "
                              f"{scenario.get('gap_note', '')}")

    lines.append("")
    lines.append("по классам:")
    for name in sorted(class_stats):
        hit, total = class_stats[name]
        lines.append(f"- {name}: {hit}/{total}")

    if gap_lines:
        lines.append("")
        lines.append("пробелы (must_catch=False, задокументированы в prereg):")
        lines.extend(gap_lines)

    lines.append("")
    lines.append(f"recall: {caught}/{len(selected)} поймано; "
                 f"must_catch: {len(must) - missed_assigned}/{len(must)} назначенными гейтами; "
                 f"void: {len(voids)}")
    if voids:
        lines.append("VOID-сценарии (не входят в знаменатель, но краснят экзамен):")
        lines.extend(f"- {item}" for item in voids)
    text = "\n".join(lines) + "\n"
    ok = not voids and missed_assigned == 0
    return (0 if ok else 1), text


def _run_scenario(source: Path, gates: list, baseline: dict, scenario: dict):
    """Один сценарий: свежая песочница, инъекция, контур гейтов, свежие проблемы."""
    box = _sandbox(source)
    primary = None
    try:
        touched = scenario["inject"](box)
        if not touched or not any(_changed(source, box, relative) for relative in touched):
            # silent plant: VOID, а не «пропуск»; песочница убирается обычным путём.
            return "void", [], "инъекция не изменила дерево"
        after = _run_gates(gates, box)
    except BaseException as exc:
        primary = exc
        raise
    finally:
        if primary is None:
            gate_probe.remove_disposable(box)
        else:
            hs.cleanup_disposable(box, primary, gate_probe.remove_disposable)

    catchers = []
    for name, _fn in gates:
        base_problems = baseline.get(name)
        after_problems = after.get(name)
        if base_problems is None or after_problems is None:
            continue  # N/A — не ловец
        fresh = [item for item in after_problems if item not in base_problems]
        if fresh:
            catchers.append(name)
    if scenario.get("must_catch"):
        if scenario["expected"] in catchers:
            return "поймал", catchers, ""
        if catchers:
            return "молчит", catchers, (f"назначенный гейт «{scenario['expected']}» молчит, "
                                        f"поймали другие: {', '.join(catchers)}")
        return "пропущен", [], "не поймал никто"
    return ("поймал" if catchers else "пробел"), catchers, ""


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="экзамен recall гейтов")
    parser.add_argument("--write", action="store_true",
                        help="записать отчёт в research/outputs/gate-recall.txt")
    parser.add_argument("--list", action="store_true", help="перечислить сценарии")
    parser.add_argument("--paraphrase", action="store_true",
                        help="прогнать парафраз-набор PARAPHRASE_SCENARIOS (E-0103) "
                             "и писать research/outputs/gate-recall-paraphrase.txt")
    parser.add_argument("--allow-dirty", action="store_true",
                        help="debug: не требовать закоммиченной инструментации (не заявляется)")
    parser.add_argument("--source", default=None, help="корень дерева (по умолчанию ROOT)")
    args = parser.parse_args(argv if argv is not None else sys.argv[1:])
    if args.list:
        for label, items in (("дословный", SCENARIOS), ("парафраз", PARAPHRASE_SCENARIOS)):
            print(f"[{label}]")
            for scenario in items:
                print(f"{scenario['id']} {scenario['class']} "
                      f"{'must_catch' if scenario['must_catch'] else 'gap'} -> {scenario['expected']}")
        return 0
    source = Path(args.source).resolve() if args.source else ROOT
    try:
        with gate_probe.locked(source):
            code, report = run_exam(source, scenarios=PARAPHRASE_SCENARIOS if args.paraphrase else None,
                                    allow_dirty=args.allow_dirty)
    except gate_probe.ProbeBusy as exc:
        print(f"[FAIL] {exc}")
        return 1
    print(report)
    report_path = PARAPHRASE_REPORT if args.paraphrase else REPORT
    if args.write and code == 0:
        write_text = hs.load_gate_module(ROOT, "bin/store.py").write_text
        write_text(report_path, report)
        print(f"отчёт записан: {report_path}")
    return code


if __name__ == "__main__":
    sys.exit(main())
