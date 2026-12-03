"""E-0098: карточка list (tool-card-v1) + матрица enforcement list по слоям.

W12 / EXT-33, преемник E-0095/E-0096: матрица enforcement покрывает второй
инструмент. Карточка list запечатана точными байтами; матрица сверяет её
лимиты с runtime loopmod.rs (LIST_LIMIT=100 + 8 негативных контролов
w12_list_*) и классифицирует каждый лимит: enforced_runtime (max_entries),
enforced_construction (строение кода tool_list_in), declarative (не
принуждаются — блокируют activation-утверждения). Секция head матрицы не
меняется: head-only дерево (без list.json) остаётся валидным — контракт
мини-дерева suite E-0095.

Fail-closed: дрейф карточки/константы/привязки, исчезнувший негативный
контроль, неизвестный/отсутствующий лимит — RED; карточка без runtime —
RED; грязная инструментация — VOID без --allow-dirty; отчёт только
--write при rc=0.

Запуск: python tests/test_list_card_matrix.py
Windows и POSIX: 10/10 без N/A. Сеть, QEMU, секреты и owner keys не используются.
"""

from __future__ import annotations

import hashlib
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

LIST_CARD_REL = "lab/tools/cards/list.json"
LIST_RUNTIME_REL = "core-rs/src/loopmod.rs"
LIST_CARD_SHA256 = "2cce4b7d33a8851e5a0c122dbd29484243bac9beb42c4b9b51d7ffe15589e661"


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
    from bin import enforcement_matrix  # noqa: PLC0415

    return enforcement_matrix


def git(base: Path, *arguments: str) -> None:
    subprocess.run(["git", *arguments], cwd=str(base), capture_output=True, check=False)


def build_tree(base: Path) -> None:
    """Мини-дерево: настоящие head.json/head.rs/loopmod.rs, list.json (если есть)
    и генераторы; инструмент — из живого дерева. Дерево коммитится: dirt-контроль
    инструмента требует чистый worktree.
    """
    (base / "lab" / "tools" / "cards").mkdir(parents=True)
    (base / "core-rs" / "src").mkdir(parents=True)
    (base / "bin").mkdir()
    (base / "research" / "outputs").mkdir(parents=True)
    shutil.copy(ROOT / "lab" / "tools" / "cards" / "head.json",
                base / "lab" / "tools" / "cards" / "head.json")
    shutil.copy(ROOT / "core-rs" / "src" / "head.rs",
                base / "core-rs" / "src" / "head.rs")
    shutil.copy(ROOT / LIST_RUNTIME_REL, base / LIST_RUNTIME_REL)
    if (ROOT / LIST_CARD_REL).is_file():
        shutil.copy(ROOT / LIST_CARD_REL, base / LIST_CARD_REL)
    for name in ("new_tool.py", "tool_card.py", "enforcement_matrix.py"):
        source = ROOT / "bin" / name
        if source.exists():
            shutil.copy(source, base / "bin" / name)
    git(base, "init", "-q")
    git(base, "add", "-A")
    git(base, "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-q", "-m", "init")


def list_card_path(base: Path) -> Path:
    return base / LIST_CARD_REL


def runtime_path(base: Path) -> Path:
    return base / LIST_RUNTIME_REL


def load_card(base: Path) -> dict:
    return json.loads(list_card_path(base).read_text(encoding="utf-8"))


def save_card(base: Path, data: dict) -> None:
    list_card_path(base).write_text(json.dumps(data, ensure_ascii=False, indent=1),
                                    encoding="utf-8")


def main() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp) / "tree"
        base.mkdir()
        tool = None
        with step("инструмент и карточка существуют; SEALED list-секция полна"):
            tool = load_tool()
            section = tool.SEALED.get("list_card")
            ok = isinstance(section, dict)
            if ok:
                limits = section.get("card_limits", {})
                groups = section.get("classification", {})
                union = [item for group in groups.values() for item in group]
                controls = section.get("negative_controls", {}).get("max_entries", [])
                ok = (
                    len(limits) == 11
                    and sorted(union) == sorted(set(limits) | {"max_entries"})
                    and len(union) == len(set(union))
                    and len(groups.get("enforced_runtime", [])) == 1
                    and len(groups.get("enforced_construction", [])) == 6
                    and len(groups.get("declarative", [])) == 5
                    and len(controls) == 8
                    and section.get("runtime_consts") == {"LIST_LIMIT": 100}
                    and section.get("bindings") == [("outputs.entries.max", "LIST_LIMIT")]
                    and section.get("output_bounds") == {"entries": 100}
                    and (ROOT / LIST_CARD_REL).is_file()
                )
            check(
                ok,
                f"list-секция {'полна' if ok else 'отсутствует/неполна'}: "
                f"карточка в живом дереве "
                f"{'есть' if (ROOT / LIST_CARD_REL).is_file() else 'нет'}",
            )

        build_tree(base)
        orig_card = list_card_path(base).read_bytes() if list_card_path(base).is_file() else b""
        orig_runtime = runtime_path(base).read_bytes()

        with step("чистая матрица с list: rc=0, «проблем: 0», секция list, статусы 1/6/5"):
            rc, report = tool.run_audit(base)
            check(
                rc == 0 and "проблем: 0" in report
                and "карточка list" in report
                and "enforced_runtime: 1 (max_entries)" in report
                and "enforced_construction: 6 (max_bytes_read" in report
                and "declarative: 5 (wall_ms, cpu_ms, memory_bytes, output_bytes" in report
                and "привязки list: outputs.entries.max=LIST_LIMIT" in report,
                f"чистая матрица rc={rc}; list-секция "
                f"{'есть' if 'карточка list' in report else 'нет'}; проблем "
                f"{'0' if 'проблем: 0' in report else 'есть'}",
            )

        with step("дрейф карточки list → rc=1 (wall_ms)"):
            card = load_card(base)
            card["limits"]["wall_ms"] = 2000
            save_card(base, card)
            rc, report = tool.run_audit(base, allow_dirty=True)
            check(rc != 0 and "list: дрейф карточки: wall_ms" in report,
                  f"дрейф wall_ms list-карточки → rc={rc}")
            list_card_path(base).write_bytes(orig_card)

        with step("дрейф LIST_LIMIT в loopmod.rs → rc=1"):
            text = runtime_path(base).read_text(encoding="utf-8")
            runtime_path(base).write_text(
                text.replace("const LIST_LIMIT: usize = 100;",
                             "const LIST_LIMIT: usize = 101;", 1),
                encoding="utf-8")
            rc, report = tool.run_audit(base, allow_dirty=True)
            check(rc != 0 and "LIST_LIMIT" in report,
                  f"дрейф runtime LIST_LIMIT → rc={rc}")
            runtime_path(base).write_bytes(orig_runtime)

        with step("расхождение привязки outputs.entries.max↔LIST_LIMIT → rc=1"):
            card = load_card(base)
            for item in card["outputs"]:
                if item["name"] == "entries":
                    item["max"] = 50
            save_card(base, card)
            rc, report = tool.run_audit(base, allow_dirty=True)
            check(rc != 0 and "привязка разошлась" in report,
                  f"привязка entries↔LIST_LIMIT разошлась → rc={rc}")
            list_card_path(base).write_bytes(orig_card)

        with step("негативный контроль исчез из loopmod.rs → rc=1"):
            text = runtime_path(base).read_text(encoding="utf-8")
            runtime_path(base).write_text(
                text.replace("fn w12_list_101_reports_remainder_one(",
                             "fn removed_control(", 1),
                encoding="utf-8")
            rc, report = tool.run_audit(base, allow_dirty=True)
            check(rc != 0 and "w12_list_101_reports_remainder_one" in report,
                  f"негативный контроль удалён из loopmod.rs → rc={rc}")
            runtime_path(base).write_bytes(orig_runtime)

        with step("неизвестный и отсутствующий лимит list → rc=1 (fail-closed)"):
            card = load_card(base)
            card["limits"]["shards"] = 1
            save_card(base, card)
            rc_unknown, report_unknown = tool.run_audit(base, allow_dirty=True)
            list_card_path(base).write_bytes(orig_card)
            card = load_card(base)
            del card["limits"]["wall_ms"]
            save_card(base, card)
            rc_missing, report_missing = tool.run_audit(base, allow_dirty=True)
            list_card_path(base).write_bytes(orig_card)
            check(rc_unknown != 0 and "shards" in report_unknown
                  and rc_missing != 0
                  and "list: лимит карточки отсутствует: wall_ms" in report_missing,
                  f"неизвестный лимит rc={rc_unknown}, отсутствующий rc={rc_missing}")

        with step("head-only дерево: rc=0, секции list нет — контракт suite E-0095 сохранён"):
            if not orig_card:
                check(False,
                      "карточка list не скопирована в мини-дерево (в живом дереве "
                      "её нет) — контракт head-only не проверяем, RED")
            else:
                # rename, не unlink+write: recreate меняет mode файла
                # (DrvFs 777 -> umask 644) и git видит M при том же контенте
                backup = base.parent / "list-card-backup.json"
                list_card_path(base).rename(backup)
                rc, report = tool.run_audit(base, allow_dirty=True)
                rows = sum(1 for name in ("wall_ms", "max_bytes_read", "output_bytes")
                           if f"| {name} |" in report)
                check(rc == 0 and "карточка list" not in report and rows == 3
                      and "проблем: 0" in report,
                      f"head-only дерево rc={rc}; list-секции "
                      f"{'нет' if 'карточка list' not in report else 'есть'}")
                backup.rename(list_card_path(base))

        with step("живая карточка list: точные байты (sha256), tool_card.validate ok"):
            from bin import tool_card as tc  # noqa: PLC0415

            raw = (ROOT / LIST_CARD_REL).read_bytes()
            digest = hashlib.sha256(raw).hexdigest()
            card = json.loads(raw.decode("utf-8"))
            problems = tc.validate(card)
            check(digest == LIST_CARD_SHA256 and problems == [],
                  f"карточка list sha256={digest[:16]}…; проблем валидации "
                  f"{len(problems)}"
                  + (f"; первая: {problems[0]}" if problems else ""))

        with step("дерево не мутируется; dirt различает; VOID без --allow-dirty; отчёт без --write не пишется; секция list в отчёте"):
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
            (base / "bin" / "x.py").write_text("x = 1\n", encoding="utf-8")
            dirty_dirt = tool.instrumentation_dirt(base)
            rc_void, report_void = tool.run_audit(base)
            rc_dirty_ok, _ = tool.run_audit(base, allow_dirty=True)
            (base / "bin" / "x.py").unlink()
            report_file = base / "research" / "outputs" / "enforcement-matrix.txt"
            check(
                rc == 0 and snapshot == after
                and clean_dirt is None and dirty_dirt is not None
                and rc_void == 2 and "VOID" in report_void
                and rc_dirty_ok == 0
                and not report_file.exists()
                and "карточка list" in report,
                f"дерево не мутируется; dirt: чистое {clean_dirt!r}/грязное "
                f"{bool(dirty_dirt)}; VOID rc={rc_void}; отчёт без --write: "
                f"{'не пишется' if not report_file.exists() else 'пишется'}; "
                f"list-секция {'есть' if 'карточка list' in report else 'нет'}",
            )

    failed = 0
    for flag, message in RESULTS:
        print(f"[{'ok' if flag else 'FAIL'}] {message}")
        failed += 0 if flag else 1
    print(f"проверок: {len(RESULTS)}; провалов: {failed}")
    return 0 if failed == 0 and len(RESULTS) == 10 else 1


if __name__ == "__main__":
    raise SystemExit(main())
