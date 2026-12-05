"""E-0095: enforcement_matrix — единая матрица enforcement карточки head по слоям.

W12 / EXT-33: каждый лимит карточки либо реально принуждается и измеряется слоем
(runtime-константа + негативный контроль в head.rs), либо помечен declarative и
блокирует activation-утверждения, цитирующие его как принуждаемый. Общий timeout
инструмента не выдаётся за wall_ms: упоминание wall_ms/cpu_ms/max_open_fds в bin/
вне allowlist — RED. Потолок физической сверки MAX_HASH_BYTES обязан укладываться
в memory_bytes карточки.

Fail-closed границы: неизвестный лимит карточки — RED (не игнорируется);
отсутствующий лимит — RED; дрейф значения карточки или runtime-константы — RED;
расхождение привязки карточка↔runtime — RED; исчезнувший негативный контроль —
RED; незакоммиченная инструментация (bin/core/tests/lab) — VOID без --allow-dirty
(debug-прогон не заявляется); отчёт пишется только --write.

Запуск: python tests/test_enforcement_matrix.py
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
    from bin import enforcement_matrix  # noqa: PLC0415

    return enforcement_matrix


def git(base: Path, *arguments: str) -> None:
    subprocess.run(["git", *arguments], cwd=str(base), capture_output=True, check=False)


def build_tree(base: Path) -> None:
    """Мини-дерево: настоящие карточка, head.rs и генераторы; инструмент — если есть.

    Дерево коммитится: dirt-контроль инструмента требует чистый worktree.
    """
    (base / "lab" / "tools" / "cards").mkdir(parents=True)
    (base / "core-rs" / "src").mkdir(parents=True)
    (base / "bin").mkdir()
    (base / "research" / "outputs").mkdir(parents=True)
    shutil.copy(ROOT / "lab" / "tools" / "cards" / "head.json",
                base / "lab" / "tools" / "cards" / "head.json")
    shutil.copy(ROOT / "core-rs" / "src" / "head.rs", base / "core-rs" / "src" / "head.rs")
    for name in ("new_tool.py", "tool_card.py", "enforcement_matrix.py"):
        source = ROOT / "bin" / name
        if source.exists():
            shutil.copy(source, base / "bin" / name)
    git(base, "init", "-q")
    git(base, "add", "-A")
    git(base, "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-q", "-m", "init")


def card_path(base: Path) -> Path:
    return base / "lab" / "tools" / "cards" / "head.json"


def head_path(base: Path) -> Path:
    return base / "core-rs" / "src" / "head.rs"


def load_card(base: Path) -> dict:
    return json.loads(card_path(base).read_text(encoding="utf-8"))


def save_card(base: Path, data: dict) -> None:
    card_path(base).write_text(json.dumps(data, ensure_ascii=False, indent=1),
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
    with robust_temp_dir("em-") as tmp:
        base = Path(tmp) / "tree"
        base.mkdir()
        tool = None
        with step("инструмент bin/enforcement_matrix.py существует; запечатанная матрица полна"):
            tool = load_tool()
            limits = set(tool.SEALED["card_limits"])
            groups = tool.SEALED["classification"]
            union = [item for group in groups.values() for item in group]
            check(
                len(limits) == 11
                and sorted(union) == sorted(limits)
                and len(union) == len(set(union))
                and len(tool.SEALED["runtime_consts"]) == 6
                and all(tool.SEALED["negative_controls"].get(key)
                        for key in ("max_bytes_read", "output_bytes", "MAX_HASH_BYTES")),
                f"инструмент существует; {len(limits)} лимитов, разбиение "
                f"{ {key: len(value) for key, value in groups.items()} } без пересечений; "
                f"констант runtime {len(tool.SEALED['runtime_consts'])}",
            )

        build_tree(base)
        orig_card = card_path(base).read_bytes()
        orig_head = head_path(base).read_bytes()

        with step("чистая матрица: rc=0, 11 лимитов, статусы 2/5/4, declarative перечислены"):
            rc, report = tool.run_audit(base)
            rows = sum(1 for name in tool.SEALED["card_limits"]
                       if f"| {name} |" in report)
            check(
                rc == 0 and "проблем: 0" in report and rows == 11
                and "enforced_runtime: 2" in report
                and "enforced_construction: 5" in report
                and "declarative: 4 (wall_ms" in report
                and "привязки:" in report and "потолок: MAX_HASH_BYTES" in report
                and "OS-принуждение" in report,
                f"чистая матрица rc={rc}, строк лимитов {rows}, проблем "
                f"{'0' if 'проблем: 0' in report else 'есть'}",
            )

        with step("дрейф значения карточки → rc=1 (line_count)"):
            card = load_card(base)
            for item in card["inputs"]:
                if item["name"] == "line_count":
                    item["max"] = 201
            save_card(base, card)
            rc, report = tool.run_audit(base, allow_dirty=True)
            check(rc != 0 and "line_count" in report,
                  f"дрейф карточки line_count → rc={rc}")
            card_path(base).write_bytes(orig_card)

        with step("дрейф константы runtime → rc=1 (MAX_LINES)"):
            text = head_path(base).read_text(encoding="utf-8")
            head_path(base).write_text(
                text.replace("pub const MAX_LINES: usize = 200;",
                             "pub const MAX_LINES: usize = 201;", 1),
                encoding="utf-8")
            rc, report = tool.run_audit(base, allow_dirty=True)
            check(rc != 0 and "MAX_LINES" in report,
                  f"дрейф runtime MAX_LINES → rc={rc}")
            head_path(base).write_bytes(orig_head)

        with step("расхождение привязки карточка↔runtime → rc=1 (OUTPUT_BYTES)"):
            card = load_card(base)
            card["limits"]["output_bytes"] = 4096
            save_card(base, card)
            rc, report = tool.run_audit(base, allow_dirty=True)
            check(rc != 0 and "OUTPUT_BYTES" in report,
                  f"привязка output_bytes↔OUTPUT_BYTES разошлась → rc={rc}")
            card_path(base).write_bytes(orig_card)

        with step("потолок: memory_bytes < MAX_HASH_BYTES → rc=1"):
            card = load_card(base)
            card["limits"]["memory_bytes"] = 1048576
            save_card(base, card)
            rc, report = tool.run_audit(base, allow_dirty=True)
            check(rc != 0 and "MAX_HASH_BYTES" in report,
                  f"потолок пробит (memory_bytes 1 MiB < 8 MiB) → rc={rc}")
            card_path(base).write_bytes(orig_card)

        with step("неизвестный и отсутствующий лимит → rc=1 (fail-closed)"):
            card = load_card(base)
            card["limits"]["shards"] = 1
            save_card(base, card)
            rc_unknown, report_unknown = tool.run_audit(base, allow_dirty=True)
            card_path(base).write_bytes(orig_card)
            card = load_card(base)
            del card["limits"]["wall_ms"]
            save_card(base, card)
            rc_missing, report_missing = tool.run_audit(base, allow_dirty=True)
            card_path(base).write_bytes(orig_card)
            check(rc_unknown != 0 and "shards" in report_unknown
                  and rc_missing != 0 and "wall_ms" in report_missing,
                  f"неизвестный лимит rc={rc_unknown}, отсутствующий rc={rc_missing}")

        with step("негативный контроль исчез из runtime → rc=1"):
            text = head_path(base).read_text(encoding="utf-8")
            head_path(base).write_text(
                text.replace("fn byte_cap_never_exceeds_limit(",
                             "fn removed_control(", 1),
                encoding="utf-8")
            rc, report = tool.run_audit(base, allow_dirty=True)
            check(rc != 0 and "byte_cap_never_exceeds_limit" in report,
                  f"негативный контроль удалён из head.rs → rc={rc}")
            head_path(base).write_bytes(orig_head)

        with step("wall_ms вне allowlist → rc=1; allowlist не красит"):
            shim = base / "bin" / "timeout_shim.py"
            shim.write_text("TIMEOUT = 120  # wall_ms enforcement\n", encoding="utf-8")
            rc, report = tool.run_audit(base, allow_dirty=True)
            shim.unlink()
            rc_clean, report_clean = tool.run_audit(base, allow_dirty=True)
            check(rc != 0 and "timeout_shim" in report
                  and rc_clean == 0 and "проблем: 0" in report_clean,
                  f"подделка wall_ms в timeout_shim.py → rc={rc}; без неё rc={rc_clean}")

        with step("живое дерево не мутируется; dirt-контроль; отчёт только --write"):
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
                and not report_file.exists(),
                f"дерево не мутируется; dirt: чистое {clean_dirt!r}/грязное "
                f"{bool(dirty_dirt)}; грязная инструментация → VOID rc={rc_void}; "
                f"отчёт без --write: {'не пишется' if not report_file.exists() else 'пишется'}",
            )

    failed = 0
    for flag, message in RESULTS:
        print(f"[{'ok' if flag else 'FAIL'}] {message}")
        failed += 0 if flag else 1
    print(f"проверок: {len(RESULTS)}; провалов: {failed}")
    return 0 if failed == 0 and len(RESULTS) == 10 else 1


if __name__ == "__main__":
    raise SystemExit(main())
