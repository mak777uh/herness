"""E-0099: covered_tools guard'а [head] -> [head, list] (ACTIVATION-GUARD-COVERAGE-R1).

Преемник E-0096/E-0098: матрица enforcement покрывает два инструмента
(head 2/5/4, list 1/6/5), а guard E-0096 остаётся с плоской SEALED и
covered [head] — активный list объявлен "без матрицы" избыточно fail-closed.
Этот suite проверяет по-инструментную SEALED guard'а:

  1. tool_classifications {head, list} сверяются с соответствующими секциями
     матрицы при каждом прогоне; плоские поля равны head-классификации;
  2. скан activation-поверхностей использует декларативные токены СВОЕГО
     инструмента: output_bytes у head принуждается (не красит), у list
     декларативен (красит с цитатой); honest-маркер не красит;
  3. активный list с честным reason перестаёт быть "без матрицы";
  4. непокрытый инструмент (ghost) и covered-без-классификации — RED
     (регрессия защиты и fail-closed сохранены).

Fail-closed: битый registry.state.json — RED; грязная инструментация — VOID
без --allow-dirty; отчёт пишется только --write при rc=0. Матрица, гейты,
реестр инструментов не меняются: list остаётся quarantined, active решает
владелец, K9_proven не выдаётся.

Запуск: python tests/test_activation_guard_coverage.py
Windows и POSIX: 10/10 без N/A. Сеть, QEMU, секреты и owner keys не используются.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
from contextlib import contextmanager
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

RESULTS: list[tuple[bool, str]] = []

COVERED_LINE = '"covered_tools": ["head", "list"],'


def check(flag: bool, message: str) -> None:
    RESULTS.append((bool(flag), message))


@contextmanager
def step(message: str):
    """Одна проверка = ровно одна запись: исключение становится FAIL с текстом."""
    try:
        yield
    except Exception as exc:  # noqa: BLE001
        check(False, f"{message} ({type(exc).__name__}: {exc})")


def load_tool():
    from bin import activation_guard  # noqa: PLC0415

    return activation_guard


def git(base: Path, *arguments: str) -> None:
    subprocess.run(["git", *arguments], cwd=str(base), capture_output=True, check=False)


def build_tree(base: Path) -> None:
    """Мини-дерево: настоящий реестр, обе карточки, оба рантайма, матрица, guard.

    Дерево коммитится: dirt-контроль guard'а требует чистый worktree
    для прогонов без --allow-dirty.
    """
    (base / "lab" / "tools" / "cards").mkdir(parents=True)
    (base / "core-rs" / "src").mkdir(parents=True)
    (base / "bin").mkdir()
    (base / "research" / "outputs").mkdir(parents=True)
    shutil.copy(ROOT / "lab" / "tools" / "registry.state.json",
                base / "lab" / "tools" / "registry.state.json")
    shutil.copy(ROOT / "lab" / "tools" / "registry.events.jsonl",
                base / "lab" / "tools" / "registry.events.jsonl")
    shutil.copy(ROOT / "lab" / "tools" / "cards" / "head.json",
                base / "lab" / "tools" / "cards" / "head.json")
    shutil.copy(ROOT / "lab" / "tools" / "cards" / "list.json",
                base / "lab" / "tools" / "cards" / "list.json")
    shutil.copy(ROOT / "core-rs" / "src" / "head.rs", base / "core-rs" / "src" / "head.rs")
    shutil.copy(ROOT / "core-rs" / "src" / "loopmod.rs",
                base / "core-rs" / "src" / "loopmod.rs")
    for name in ("new_tool.py", "tool_card.py", "enforcement_matrix.py",
                 "activation_guard.py"):
        source = ROOT / "bin" / name
        if source.exists():
            shutil.copy(source, base / "bin" / name)
    git(base, "init", "-q")
    git(base, "add", "-A")
    git(base, "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-q", "-m", "init")


def state_path(base: Path) -> Path:
    return base / "lab" / "tools" / "registry.state.json"


def events_path(base: Path) -> Path:
    return base / "lab" / "tools" / "registry.events.jsonl"


def load_state(base: Path) -> dict:
    return json.loads(state_path(base).read_text(encoding="utf-8"))


def save_state(base: Path, data: dict) -> None:
    state_path(base).write_text(json.dumps(data, ensure_ascii=False, indent=1),
                                encoding="utf-8")


UTF8_ENV = {**os.environ, "PYTHONIOENCODING": "utf-8"}


def run_guard(base: Path, *extra: str) -> tuple[int, str]:
    proc = subprocess.run(
        [sys.executable, str(base / "bin" / "activation_guard.py"),
         "--root", str(base), "--allow-dirty", *extra],
        capture_output=True, text=True, cwd=str(base),
        encoding="utf-8", env=UTF8_ENV,
    )
    return proc.returncode, (proc.stdout or "") + (proc.stderr or "")


def set_active(base: Path, who: str, reason: str, originals: dict) -> None:
    state = load_state(base)
    state["active"] = [who]
    tools = state.get("tools") if isinstance(state.get("tools"), dict) else {}
    entry = tools.get(who) if isinstance(tools.get(who), dict) else {}
    entry["reason"] = reason
    tools[who] = entry
    state["tools"] = tools
    save_state(base, state)
    originals.setdefault("state", state_path(base).read_bytes())


def main() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp) / "tree"
        base.mkdir()
        tool = None
        with step("SEALED по-инструментная: covered [head, list], обе классификации == матрице"):
            tool = load_tool()
            matrix = tool.load_matrix(ROOT)
            sealed = tool.SEALED
            classes = sealed["tool_classifications"]
            head_ok = (
                sorted(classes["head"]["declarative"])
                == sorted(matrix.SEALED["classification"]["declarative"])
                and sorted(classes["head"]["enforced_runtime"])
                == sorted(matrix.SEALED["classification"]["enforced_runtime"])
                and sorted(sealed["declarative"])
                == sorted(classes["head"]["declarative"])
                and sorted(sealed["enforced_runtime"])
                == sorted(classes["head"]["enforced_runtime"])
            )
            list_cls = matrix.SEALED["list_card"]["classification"]
            list_ok = (
                sorted(classes["list"]["declarative"])
                == sorted(list_cls["declarative"])
                and sorted(classes["list"]["enforced_runtime"])
                == sorted(list_cls["enforced_runtime"])
            )
            check(
                sealed["covered_tools"] == ["head", "list"]
                and head_ok and list_ok
                and sealed["matrix_sections"]["head"] == "classification"
                and sealed["matrix_sections"]["list"] == "list_card.classification",
                f"covered {sealed['covered_tools']}; head {'ok' if head_ok else 'НЕ ок'}, "
                f"list {'ok' if list_ok else 'НЕ ок'}",
            )

        build_tree(base)
        orig_state = state_path(base).read_bytes()
        orig_events = events_path(base).read_bytes()
        orig_guard = (base / "bin" / "activation_guard.py").read_bytes()
        orig_matrix = (base / "bin" / "enforcement_matrix.py").read_bytes()

        with step("чистый прогон на живом дереве: rc=0, покрыты head и list"):
            rc, report = tool.run_audit(ROOT)
            check(
                rc == 0 and "проблем: 0" in report
                and "покрыты матрицей: head, list" in report,
                f"живой guard rc={rc}, 'покрыты матрицей: head, list' "
                f"{'есть' if 'покрыты матрицей: head, list' in report else 'НЕТ'}",
            )

        with step("активный list с честным reason -> rc=0 (снятие избыточного fail-closed)"):
            state = load_state(base)
            state["active"] = ["list"]
            state["tools"]["list"]["reason"] = (
                "list: max_entries принуждается runtime; "
                "wall_ms declarative, не принуждается")
            save_state(base, state)
            rc, report = run_guard(base)
            check(rc == 0 and "активных: 1" in report and "проблем: 0" in report,
                  f"active=['list'] честно -> rc={rc}")
            state_path(base).write_bytes(orig_state)

        with step("covered без классификации (ghost) -> rc=1 fail-closed"):
            guard_text = (base / "bin" / "activation_guard.py").read_text(encoding="utf-8")
            assert COVERED_LINE in guard_text, "нет строки covered в копии guard"
            patched = guard_text.replace(
                COVERED_LINE, '"covered_tools": ["head", "list", "ghost"],', 1)
            (base / "bin" / "activation_guard.py").write_text(patched, encoding="utf-8")
            rc, report = run_guard(base)
            check(rc != 0 and "ghost" in report,
                  f"covered c ghost без классификации -> rc={rc}")
            (base / "bin" / "activation_guard.py").write_bytes(orig_guard)

        with step("дрейф классификации list в матрице -> rc=1 'SEALED разошлась'"):
            matrix_text = (base / "bin" / "enforcement_matrix.py").read_text(encoding="utf-8")
            old_rt = '"enforced_runtime": ["max_entries"],'
            old_dc = '"declarative": ["wall_ms", "cpu_ms", "memory_bytes", "output_bytes",'
            assert old_rt in matrix_text and old_dc in matrix_text, "нет строк list-классификации"
            patched = matrix_text.replace(
                old_rt, '"enforced_runtime": ["max_entries", "wall_ms"],', 1).replace(
                old_dc, '"declarative": ["cpu_ms", "memory_bytes", "output_bytes",', 1)
            (base / "bin" / "enforcement_matrix.py").write_text(patched, encoding="utf-8")
            rc, report = run_guard(base)
            check(rc != 0 and "разошлась" in report,
                  f"дрейф list-классификации матрицы -> rc={rc}")
            (base / "bin" / "enforcement_matrix.py").write_bytes(orig_matrix)

        with step("скан по инструменту: output_bytes красит у list, не красит у head"):
            set_active(base, "list", "output_bytes принуждается слоем вывода", {})
            rc_list, report_list = run_guard(base)
            state_path(base).write_bytes(orig_state)
            set_active(base, "head", "output_bytes принуждается слоем вывода", {})
            rc_head, report_head = run_guard(base)
            state_path(base).write_bytes(orig_state)
            check(rc_list != 0 and "output_bytes" in report_list
                  and rc_head == 0 and "проблем: 0" in report_head,
                  f"list rc={rc_list} (цитата {'есть' if 'output_bytes' in report_list else 'НЕТ'}); "
                  f"head rc={rc_head}")

        with step("honest-маркер list не краснит"):
            set_active(base, "list",
                       "output_bytes declarative, не принуждается никаким слоем", {})
            rc, report = run_guard(base)
            check(rc == 0 and "проблем: 0" in report,
                  f"honest list -> rc={rc}")
            state_path(base).write_bytes(orig_state)

        with step("событие active list с output_bytes-как-принуждаемым и admission ghost"):
            event = {"schema": "herness-registry-event-v1", "seq": 99,
                     "tool_id": "list", "type": "active",
                     "body": {"reason": "output_bytes принуждается ядром"}}
            with events_path(base).open("a", encoding="utf-8") as handle:
                handle.write(json.dumps(event, ensure_ascii=False) + "\n")
            event2 = {"schema": "herness-registry-event-v1", "seq": 100,
                      "tool_id": "ghost", "type": "active",
                      "body": {"admission": {"test_only": False},
                               "reason": "production допуск"}}
            with events_path(base).open("a", encoding="utf-8") as handle:
                handle.write(json.dumps(event2, ensure_ascii=False) + "\n")
            rc, report = run_guard(base)
            check(rc != 0 and "output_bytes" in report and "ghost" in report
                  and "покрыты матрицей: head, list" in report,
                  f"события list/ghost -> rc={rc}")
            events_path(base).write_bytes(orig_events)

        with step("битый state -> rc=1, отчёт всё равно содержит покрытие"):
            state_path(base).write_text("{\"active\": [", encoding="utf-8")
            rc, report = run_guard(base)
            state_path(base).write_bytes(orig_state)
            check(rc != 0 and "registry.state" in report
                  and "покрыты матрицей: head, list" in report,
                  f"битый state -> rc={rc}")

        with step("dirty -> VOID rc=2 без отчёта; чистый --write пишет отчёт с покрытием"):
            report_file = base / "research" / "outputs" / "activation-guard.txt"
            (base / "bin" / "y.py").write_text("y = 1\n", encoding="utf-8")
            proc = subprocess.run(
                [sys.executable, str(base / "bin" / "activation_guard.py"),
                 "--root", str(base)],
                capture_output=True, text=True, cwd=str(base),
                encoding="utf-8", env=UTF8_ENV)
            rc_void = proc.returncode
            out_void = (proc.stdout or "") + (proc.stderr or "")
            void_no_write = not report_file.exists()
            (base / "bin" / "y.py").unlink()
            proc2 = subprocess.run(
                [sys.executable, str(base / "bin" / "activation_guard.py"),
                 "--root", str(base), "--write"],
                capture_output=True, text=True, cwd=str(base),
                encoding="utf-8", env=UTF8_ENV)
            written = (proc2.returncode == 0 and report_file.exists()
                       and "покрыты матрицей: head, list"
                       in report_file.read_text(encoding="utf-8"))
            check(rc_void == 2 and "VOID" in out_void and void_no_write and written,
                  f"VOID rc={rc_void} (отчёт {'не пишется' if void_no_write else 'пишется'}); "
                  f"чистый --write: {'ок' if written else 'НЕТ'}")

    failed = 0
    for flag, message in RESULTS:
        print(f"[{'ok' if flag else 'FAIL'}] {message}")
        failed += 0 if flag else 1
    print(f"проверок: {len(RESULTS)}; провалов: {failed}")
    return 0 if failed == 0 and len(RESULTS) == 10 else 1


if __name__ == "__main__":
    raise SystemExit(main())
