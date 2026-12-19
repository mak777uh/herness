"""D-92/T-131: lead-cycle — общая проверка готовности herness в каждом цикле.

    python bin/lead_cycle.py --root <root> --lab <lab> --ui-repo <ui-repo>
    python bin/lead_cycle.py --root <root> --lab <lab> --ui-repo <ui-repo> --deep --json

Проверяет: root fast (при провале — deep и обновление штампа), check_lab,
check_plan, доску, процесс активного GUI, свежесть deployed UI, последний E2E,
новые файлы coordination/inbox. Пишет lab/ops/LEAD-CYCLE.md/.json; exit 1 при fail.
Ничего не меняет, кроме отчёта, readiness-штампа и состояния coordination;
новых агентов/LLM не запускает.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT_DEFAULT = Path(__file__).resolve().parents[1]
LAB_DEFAULT = ROOT_DEFAULT.parent / "herness-lab"
CLI_DEFAULT = Path(os.environ.get("HERNESS_CLI") or (Path.home() / "herness-ui" / "herness-cli.exe"))
UI_REPO_DEFAULT = Path(os.environ.get("HERNESS_UI_REPO") or (Path.home() / "herness-ui-rs"))
UI_EXE_DEFAULT = Path(os.environ.get("HERNESS_UI_EXE") or (Path.home() / "herness-ui" / "herness-ui.exe"))

if str(ROOT_DEFAULT) not in sys.path:
    sys.path.insert(0, str(ROOT_DEFAULT))

from core.lead_cycle import Check, render_markdown, summarize  # noqa: E402
from core.task_protocol import TaskBoard, TaskProtocolError  # noqa: E402
from core.coordination import sync as coordination_sync  # noqa: E402


def _run(args: list[str], cwd: Path | None = None, timeout: int = 120) -> tuple[int, str]:
    try:
        proc = subprocess.run(
            args, cwd=str(cwd) if cwd else None, capture_output=True, text=True,
            encoding="utf-8", errors="replace", timeout=timeout,
        )
        text = (proc.stdout or "") + ("\n" + proc.stderr if proc.stderr else "")
        return proc.returncode, text.strip()[-1200:]
    except (OSError, subprocess.SubprocessError) as error:
        return 127, str(error)


def _last_line(text: str) -> str:
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    return lines[-1] if lines else ""


def _git_count(root: Path) -> int | None:
    rc, out = _run(["git", "-C", str(root), "status", "--porcelain"], timeout=20)
    if rc != 0:
        return None
    return len([line for line in out.splitlines() if line.strip()])


def _check_ui(args, checks: list[Check], root: Path) -> None:
    # Активный GUI: только процесс, без вмешательства.
    if os.name == "nt":
        rc, out = _run(["tasklist", "/FI", "IMAGENAME eq herness-ui.exe", "/NH"], timeout=15)
        found = rc == 0 and "herness-ui.exe" in out.lower()
        checks.append(Check("ui-process", found, "warn" if not found else "info",
                            "herness-ui.exe запущен" if found else "herness-ui.exe не найден"))
    else:
        checks.append(Check("ui-process", True, "info", "не Windows — процесс не проверялся"))

    repo = Path(args.ui_repo)
    exe = Path(args.ui_exe)
    if not repo.is_dir():
        checks.append(Check("ui-deploy", True, "info", f"UI repo не найден: {repo}"))
        return
    if not exe.is_file():
        checks.append(Check("ui-deploy", False, "fail", f"deployed exe не найден: {exe}"))
        return
    rc, head_out = _run(["git", "-C", str(repo), "log", "-1", "--format=%h"], timeout=20)
    if rc != 0 or not head_out.strip():
        checks.append(Check("ui-deploy", True, "info", "не удалось определить UI HEAD"))
        return
    # Свежесть — по исходникам, а не по времени коммита: коммит может быть
    # сделан после сборки того же содержимого (false positive был в T-135).
    sources = [repo / "Cargo.toml", repo / "Cargo.lock"]
    src_dir = repo / "src"
    if src_dir.is_dir():
        sources.extend(src_dir.rglob("*.rs"))
    source_times = []
    for path in sources:
        try:
            if path.is_file():
                source_times.append(path.stat().st_mtime)
        except OSError:
            pass
    if not source_times:
        checks.append(Check("ui-deploy", True, "info", "не удалось определить время исходников UI"))
        return
    source_ts = max(source_times)
    exe_ts = int(exe.stat().st_mtime)
    stale = source_ts > exe_ts + 2
    checks.append(Check(
        "ui-deploy", not stale, "fail" if stale else "info",
        f"UI HEAD {head_out.strip()} · "
        f"source {datetime.fromtimestamp(source_ts, timezone.utc).isoformat()} · "
        f"exe {datetime.fromtimestamp(exe_ts, timezone.utc).isoformat()} · "
        + ("STALE — нужен build/deploy" if stale else "deployed актуален"),
    ))


_UI_WORDS = re.compile(
    r"(?i)(?:\bui\b|\bgui\b|интерфейс|оболочк|сайдбар|модал|кнопк|экран|"
    r"goal.?map|карт\w* целей|входящ)"
)


def _check_ui_impact(root: Path, checks: list[Check]) -> None:
    """D-136: automatic UI-impact check at task add/claim/close.

    Old tasks (loaded without the field) are "legacy". New tasks default to
    "unknown" and block the lead cycle until the creator says yes/no and why.
    A "yes" task must carry ui_evidence when closed PASS/PARTIAL (enforced in
    Task.validate). A "no" declaration whose text clearly mentions the shell is
    surfaced for human review rather than silently trusted.
    """
    try:
        board = TaskBoard.load(root / "lab" / "tasks" / "board.json")
    except (OSError, ValueError, TaskProtocolError):
        return  # the mandatory "board" check reports the load error
    unknown = [task.id for task in board.tasks if task.ui_impact == "unknown"]
    if unknown:
        checks.append(Check(
            "ui-impact", False, "fail",
            "не оценено влияние на интерфейс (ui_impact): " + ", ".join(unknown[:20])
            + (" …" if len(unknown) > 20 else ""),
        ))
    else:
        active_yes = [task.id for task in board.tasks if task.ui_impact == "yes"
                      and task.status not in ("done", "blocked")]
        checks.append(Check(
            "ui-impact", True, "info",
            f"ui_impact оценён: yes-активных {len(active_yes)}; done-yes с evidence "
            f"{sum(1 for t in board.tasks if t.ui_impact == 'yes' and t.status == 'done' and t.ui_evidence)}",
        ))
    suspects = [
        task.id for task in board.tasks
        if task.ui_impact == "no" and task.kind in ("build", "fix")
        and _UI_WORDS.search(" ".join((task.title, task.goal, task.acceptance)))
    ]
    if suspects:
        checks.append(Check(
            "ui-impact-suspect", False, "warn",
            "ui_impact=no, но текст похож на UI — проверить: " + ", ".join(suspects[:20]),
        ))


def _last_e2e(lab: Path) -> tuple[str | None, float | None]:
    best: tuple[float, Path] | None = None
    for path in (lab / "results" / "E2E-PERIODIC").glob("*/result.json"):
        try:
            mtime = path.stat().st_mtime
        except OSError:
            continue
        if best is None or mtime > best[0]:
            best = (mtime, path)
    if best:
        return best[1].parent.name, best[0]
    return None, None


def _check_coordination(root: Path, lab: Path, checks: list[Check], write: bool) -> None:
    """Новые файлы coordination/inbox — только регистрация; не исполнять и не отвечать."""
    try:
        result = coordination_sync(root=root, lab=lab, write=write)
    except (OSError, ValueError) as error:
        checks.append(Check("coordination", False, "warn", f"sync: {error}"))
        return
    detail = (
        f"inbox {result['total']} · new {len(result['new'])} · "
        f"changed {len(result['changed'])}"
    )
    if result["warnings"]:
        checks.append(Check("coordination", True, "warn", detail + f" · warnings {len(result['warnings'])}"))
    else:
        checks.append(Check("coordination", True, "info", detail))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="lead-cycle: общая проверка готовности herness")
    parser.add_argument("--root", default=str(ROOT_DEFAULT))
    parser.add_argument("--lab", default=str(LAB_DEFAULT))
    parser.add_argument("--cli", default=str(CLI_DEFAULT))
    parser.add_argument("--ui-repo", default=str(UI_REPO_DEFAULT))
    parser.add_argument("--ui-exe", default=str(UI_EXE_DEFAULT))
    parser.add_argument("--deep", action="store_true", help="запускать deep даже при успешном fast")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--no-write", action="store_true", help="не писать отчёт (для проверки)")
    args = parser.parse_args(argv)
    root = Path(args.root).resolve()
    lab = Path(args.lab).resolve()
    checks: list[Check] = []

    cli = Path(args.cli)
    if not cli.is_file():
        found = shutil.which("herness-cli")
        if found:
            cli = Path(found)
    if not cli.is_file():
        checks.append(Check("root", False, "fail", f"herness-cli не найден: {args.cli}"))
    else:
        fast_rc, fast_out = _run([str(cli), "--root", str(root), "--check", "--fast"], cwd=root, timeout=90)
        if fast_rc == 0:
            checks.append(Check("root", True, "info", "fast ok · " + _last_line(fast_out)))
            if args.deep:
                deep_rc, deep_out = _run([str(cli), "--root", str(root), "--check", "--deep"], cwd=root, timeout=180)
                checks.append(Check("root-deep", deep_rc == 0, "fail" if deep_rc != 0 else "info",
                                    _last_line(deep_out)))
        else:
            deep_rc, deep_out = _run([str(cli), "--root", str(root), "--check", "--deep"], cwd=root, timeout=180)
            if deep_rc == 0:
                checks.append(Check("root", True, "info", "fast не нашёл штампа; deep вылечил и обновил штамп"))
            else:
                checks.append(Check("root", False, "fail", _last_line(deep_out) or f"fast rc={fast_rc}"))

    for name, script in (("check_lab", "check_lab.py"), ("check_plan", "check_plan.py")):
        path = lab / "checks" / script
        if not path.is_file():
            checks.append(Check(name, False, "fail", f"нет {path}"))
            continue
        rc, out = _run([sys.executable, str(path)], cwd=lab, timeout=180)
        checks.append(Check(name, rc == 0, "fail" if rc != 0 else "info", _last_line(out)))

    try:
        board = TaskBoard.load(root / "lab" / "tasks" / "board.json")
        board.validate()
        counts = {
            "total": len(board.tasks),
            "done": sum(1 for t in board.tasks if t.status == "done"),
            "active": sum(1 for t in board.tasks if t.status in ("claimed", "running", "review")),
            "open": sum(1 for t in board.tasks if t.status == "open"),
            "blocked": sum(1 for t in board.tasks if t.status == "blocked"),
        }
        checks.append(Check("board", True, "info", json.dumps(counts, ensure_ascii=False)))
        if counts["active"] > 2:
            checks.append(Check("board-active", False, "warn",
                                f"активных задач больше двух: {counts['active']} (лимит 1/агент)"))
    except (OSError, ValueError, TaskProtocolError) as error:
        checks.append(Check("board", False, "fail", f"доска: {error}"))

    _check_ui(args, checks, root)
    _check_ui_impact(root, checks)

    e2e_stamp, e2e_ts = _last_e2e(lab)
    if e2e_stamp:
        age_h = (datetime.now(timezone.utc).timestamp() - e2e_ts) / 3600.0
        checks.append(Check("e2e", age_h <= 2.0, "warn" if age_h > 2.0 else "info",
                            f"последний {e2e_stamp}, {age_h:.1f} ч назад"))
    else:
        checks.append(Check("e2e", False, "warn", "нет записей E2E-PERIODIC"))

    try:
        import subprocess as _sp, json as _js
        _ap = _sp.run([sys.executable, str(root / "bin" / "executor_autodispatch.py")], cwd=str(root), capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30)
        if _ap.returncode == 0:
            _aj = _js.loads(_ap.stdout.strip().splitlines()[-1]) if _ap.stdout.strip() else {}
            _as = _aj.get("assigned", [])
            if _as:
                checks.append(Check("executor-autodispatch", True, "info", "назначено исполнителям: " + ", ".join(f"{x.get('executor')}->{x.get('task_id')}" for x in _as) + " (lead должен вызвать send_message с prompt из outbox)"))
            else:
                checks.append(Check("executor-autodispatch", True, "info", "новых назначений нет (исполнители busy или очередь пуста)"))
        else:
            checks.append(Check("executor-autodispatch", False, "warn", "executor_autodispatch rc=" + str(_ap.returncode) + ": " + (_ap.stderr or _ap.stdout)[-200:]))
    except Exception as _exc:
        checks.append(Check("executor-autodispatch", False, "warn", f"executor_autodispatch: {_exc}"))


    import importlib.util as _iu
    _spec = _iu.spec_from_file_location("_audit_watch", root / "bin" / "audit_watch.py")
    _mod = _iu.module_from_spec(_spec); _spec.loader.exec_module(_mod)
    _audits = _mod.scan(root)
    _registered = _mod._tasks_by_ref(board)
    _pending = [x for x in _audits if x["ref"] not in _registered]
    if _pending:
        checks.append(Check("external-audit-pending", False, "fail",
                            "новые файлы external-audits: " +
                            ", ".join(x["name"] for x in _pending) + " — run python bin/audit_watch.py register"))
    else:
        checks.append(Check("external-audit-pending", True, "info",
                            f"external-audits: {len(_audits)} файл(ов), все зарегистрированы"))


    dirty = _git_count(root)
    checks.append(Check("tree", True, "info", "git dirty: " + ("?" if dirty is None else str(dirty))))

    _check_coordination(root, lab, checks, write=not args.no_write)

    generated_at = datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")
    result = summarize(checks)
    result["generated_at"] = generated_at
    result["root"] = str(root)
    result["lab"] = str(lab)

    if not args.no_write:
        ops = lab / "ops"
        ops.mkdir(parents=True, exist_ok=True)
        (ops / "LEAD-CYCLE.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        (ops / "LEAD-CYCLE.md").write_text(
            render_markdown(result, generated_at, str(root), str(lab)), encoding="utf-8"
        )

    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(f"LEAD-CYCLE: {'OK' if result['ok'] else 'FAIL'} · проверок {result['total']} · "
              f"fail {len(result['failures'])} · warn {len(result['warnings'])}")
        for check in result["checks"]:
            if not check["ok"]:
                print(f"  [{check['severity']}] {check['id']}: {check['detail']}")
        print(f"отчёт: {lab / 'ops' / 'LEAD-CYCLE.md'}")
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
