"""E-0096: activation_guard — механический consumer матрицы enforcement.

ACTIVATION-CLAIM-GUARD-R1 (W12/EXT-33, преемник E-0095): матрица enforcement
запечатала классификацию лимитов карточки head (enforced_runtime /
enforced_construction / declarative); этот прибор — её механический consumer
для activation-утверждений. Guard требует: (1) матрица на дереве зелёная —
красная/дрейфующая матрица делает activation-утверждения неоценимыми (RED);
(2) каждый инструмент в active реестра покрыт запечатанной матрицей;
(3) ни одна activation-поверхность (registry.state.json, registry.events.jsonl,
production admission) не цитирует declarative лимит (wall_ms, cpu_ms,
memory_bytes, max_open_fds) как принуждаемый; честная формулировка
(declarative / не принуждается) не краснит.

Fail-closed границы: матрица отсутствует/красная — RED; активный инструмент
без матрицы — RED; declarative-как-prinуждаемый — RED с цитатой; битый
registry.state.json — RED (не игнорируется); незакоммиченная инструментация
(bin/core/tests/lab) — VOID без --allow-dirty (debug-прогон не заявляется);
отчёт пишется только --write при rc=0.

Запуск: python tests/test_activation_guard.py
Windows и POSIX: 10/10 без N/A. Сеть, QEMU, секреты и owner keys не используются.
"""

from __future__ import annotations

import json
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
    """Мини-дерево: настоящий реестр, карточка, head.rs, матрица и генераторы.

    Дерево коммитится: dirt-контроль guard'а требует чистый worktree.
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
    shutil.copy(ROOT / "core-rs" / "src" / "head.rs", base / "core-rs" / "src" / "head.rs")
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


def card_path(base: Path) -> Path:
    return base / "lab" / "tools" / "cards" / "head.json"


def load_state(base: Path) -> dict:
    return json.loads(state_path(base).read_text(encoding="utf-8"))


def save_state(base: Path, data: dict) -> None:
    state_path(base).write_text(json.dumps(data, ensure_ascii=False, indent=1),
                                encoding="utf-8")


@contextmanager
def robust_temp_dir(prefix: str):
    """mkdtemp + hs.remove_disposable: stdlib TemporaryDirectory не переживает
    краткие WinError 5/32 на Windows (AV/индексатор/git-потомки держат каталог)."""
    path = Path(tempfile.mkdtemp(prefix=prefix))
    try:
        yield path
    finally:
        from bin.hs import remove_disposable  # noqa: PLC0415
        remove_disposable(path)


def main() -> int:
    with robust_temp_dir("ag-") as tmp:
        base = Path(tmp) / "tree"
        base.mkdir()
        tool = None
        with step("инструмент bin/activation_guard.py существует; SEALED полна"):
            tool = load_tool()
            matrix = tool.load_matrix(ROOT)
            sealed = tool.SEALED
            check(
                sorted(sealed["declarative"])
                == sorted(matrix.SEALED["classification"]["declarative"])
                and sorted(sealed["enforced_runtime"])
                == sorted(matrix.SEALED["classification"]["enforced_runtime"])
                and len(sealed["enforcement_verbs"]) >= 5
                and len(sealed["honest_markers"]) >= 3
                and sealed["covered_tools"] == ["head", "list"]
                and sealed["tool_classifications"]["head"]["declarative"]
                == sealed["declarative"]
                and sorted(sealed["tool_classifications"]["list"]["declarative"])
                == sorted(matrix.SEALED["list_card"]["classification"]["declarative"])
                and sealed["matrix_sections"]["list"] == "list_card.classification"
                and sealed["activation_states"] == ["active"],
                f"инструмент существует; declarative {len(sealed['declarative'])} "
                f"== матрице, enforced_runtime {len(sealed['enforced_runtime'])} "
                f"== матрице, verbs {len(sealed['enforcement_verbs'])}, "
                f"honest {len(sealed['honest_markers'])}, covered "
                f"{sealed['covered_tools']} (E-0099: по-инструментная SEALED "
                f"для {sorted(sealed['tool_classifications'])})",
            )

        build_tree(base)
        orig_state = state_path(base).read_bytes()
        orig_events = events_path(base).read_bytes()
        orig_card = card_path(base).read_bytes()

        with step("чистый прогон: rc=0, проблем 0, активных 3 read-only legacy (D-42), матрица зелёная"):
            rc, report = tool.run_audit(base)
            check(
                rc == 0 and "проблем: 0" in report
                and "активных: 3 (list, read, search)" in report
                and "матрица: зелёная" in report,
                f"чистый guard rc={rc}, активных "
                f"{'3' if 'активных: 3 (list, read, search)' in report else 'не 3'}, матрица "
                f"{'зелёная' if 'матрица: зелёная' in report else 'не зелёная'}",
            )

        with step("красная матрица → guard красный (consumer работает)"):
            card = json.loads(orig_card.decode("utf-8"))
            for item in card["inputs"]:
                if item["name"] == "line_count":
                    item["max"] = 201
            card_path(base).write_text(json.dumps(card, ensure_ascii=False, indent=1),
                                       encoding="utf-8")
            rc, report = tool.run_audit(base, allow_dirty=True)
            check(rc != 0 and "матрица" in report,
                  f"дрейф матрицы (line_count 201) → guard rc={rc}")
            card_path(base).write_bytes(orig_card)

        with step("активный инструмент без матрицы → rc=1"):
            # E-0099 (correction): list покрыт матрицей; сценарий «непокрытый
            # → RED» переносится на sentinel ghost вне covered_tools.
            state = load_state(base)
            state["active"] = ["ghost"]
            save_state(base, state)
            rc, report = tool.run_audit(base, allow_dirty=True)
            check(rc != 0 and "ghost" in report and "матриц" in report,
                  f"active=['ghost'] без матрицы → rc={rc}")
            state_path(base).write_bytes(orig_state)

        with step("активный head с честным reason → rc=0"):
            state = load_state(base)
            state["active"] = ["head"]
            state["tools"]["head"]["reason"] = (
                "активация: enforced_runtime лимиты принуждаются слоями; "
                "wall_ms declarative, не принуждается")
            save_state(base, state)
            rc, report = tool.run_audit(base, allow_dirty=True)
            check(rc == 0 and "активных: 1" in report,
                  f"active=['head'] честно → rc={rc}")
            state_path(base).write_bytes(orig_state)

        with step("declarative как принуждаемый в reason → rc=1 с цитатой"):
            state = load_state(base)
            state["active"] = ["head"]
            state["tools"]["head"]["reason"] = "активация: wall_ms принуждается ядром"
            save_state(base, state)
            rc, report = tool.run_audit(base, allow_dirty=True)
            check(rc != 0 and "wall_ms" in report and "принуждается" in report,
                  f"«wall_ms принуждается» в reason → rc={rc}")
            state_path(base).write_bytes(orig_state)

        with step("honest-маркер в том же предложении не краснит"):
            state = load_state(base)
            state["active"] = ["head"]
            state["tools"]["head"]["reason"] = (
                "wall_ms не принуждается никаким слоем (declarative)")
            save_state(base, state)
            rc, report = tool.run_audit(base, allow_dirty=True)
            check(rc == 0 and "проблем: 0" in report,
                  f"«wall_ms не принуждается» → rc={rc}")
            state_path(base).write_bytes(orig_state)

        with step("событие active с declarative-как-prinуждаемым → rc=1"):
            event = {"schema": "herness-registry-event-v1", "seq": 11,
                     "tool_id": "head", "type": "active",
                     "body": {"reason": "активация: memory_bytes гарантируется"}}
            with events_path(base).open("a", encoding="utf-8") as handle:
                handle.write(json.dumps(event, ensure_ascii=False) + "\n")
            rc, report = tool.run_audit(base, allow_dirty=True)
            check(rc != 0 and "memory_bytes" in report,
                  f"событие active «memory_bytes гарантируется» → rc={rc}")
            events_path(base).write_bytes(orig_events)

        with step("production admission: непокрытый → rc=1; покрытый честно → rc=0"):
            # E-0099 (correction): list покрыт матрицей; «непокрытый» —
            # sentinel ghost вне covered_tools.
            event = {"schema": "herness-registry-event-v1", "seq": 12,
                     "tool_id": "ghost", "type": "active",
                     "body": {"admission": {"test_only": False},
                              "reason": "production допуск"}}
            with events_path(base).open("a", encoding="utf-8") as handle:
                handle.write(json.dumps(event, ensure_ascii=False) + "\n")
            rc_bad, report_bad = tool.run_audit(base, allow_dirty=True)
            events_path(base).write_bytes(orig_events)
            event["tool_id"] = "head"
            event["body"]["reason"] = "production допуск; cpu_ms declarative"
            with events_path(base).open("a", encoding="utf-8") as handle:
                handle.write(json.dumps(event, ensure_ascii=False) + "\n")
            rc_ok, report_ok = tool.run_audit(base, allow_dirty=True)
            events_path(base).write_bytes(orig_events)
            check(rc_bad != 0 and "ghost" in report_bad
                  and rc_ok == 0 and "проблем: 0" in report_ok,
                  f"production admission непокрытого rc={rc_bad}; "
                  f"покрытого честно rc={rc_ok}")

        with step("битый state → rc=1; дерево не мутируется; dirt; VOID; отчёт --write"):
            state_path(base).write_text("{\"active\": [", encoding="utf-8")
            rc_broken, report_broken = tool.run_audit(base, allow_dirty=True)
            state_path(base).write_bytes(orig_state)
            snapshot = {
                path.relative_to(base).as_posix(): path.read_bytes()
                for path in sorted(base.rglob("*"))
                if path.is_file() and ".git" not in path.parts
            }
            rc, report = tool.run_audit(base)
            after = {
                path.relative_to(base).as_posix(): path.read_bytes()
                for path in sorted(base.rglob("*"))
                if path.is_file() and ".git" not in path.parts
            }
            clean_dirt = tool.instrumentation_dirt(base)
            (base / "bin" / "y.py").write_text("y = 1\n", encoding="utf-8")
            dirty_dirt = tool.instrumentation_dirt(base)
            rc_void, report_void = tool.run_audit(base)
            rc_dirty_ok, _ = tool.run_audit(base, allow_dirty=True)
            (base / "bin" / "y.py").unlink()
            report_file = base / "research" / "outputs" / "activation-guard.txt"
            check(
                rc_broken != 0 and "registry.state" in report_broken
                and rc == 0 and snapshot == after
                and clean_dirt is None and dirty_dirt is not None
                and rc_void == 2 and "VOID" in report_void
                and rc_dirty_ok == 0
                and not report_file.exists(),
                f"битый state rc={rc_broken}; дерево не мутируется; dirt: чистое "
                f"{clean_dirt!r}/грязное {bool(dirty_dirt)}; VOID rc={rc_void}; "
                f"отчёт без --write: "
                f"{'не пишется' if not report_file.exists() else 'пишется'}",
            )

    failed = 0
    for flag, message in RESULTS:
        print(f"[{'ok' if flag else 'FAIL'}] {message}")
        failed += 0 if flag else 1
    print(f"проверок: {len(RESULTS)}; провалов: {failed}")
    return 0 if failed == 0 and len(RESULTS) == 10 else 1


if __name__ == "__main__":
    raise SystemExit(main())
