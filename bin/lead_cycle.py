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
import hashlib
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
from core.task_protocol import TaskBoard, WIP_STATUSES, TaskProtocolError  # noqa: E402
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


# T-422 (F-35/F-36): честная оценка E2E-результатов. mtime больше не является
# единственным критерием: кандидат обязан иметь content-verdict/run identity/свежесть,
# а свежий FAIL (или неподтверждённый/неизвестный результат) НЕ даёт зелёного цикла.
E2E_FRESH_HOURS = 2.0
# Основные имена результатов; прочие *result*.json (aborted-result и т.п.) оцениваются наравне.
def _e2e_results(lab: Path) -> list[Path]:
    out = []
    base = lab / "results" / "E2E-PERIODIC"
    if not base.is_dir():
        return out
    for path in base.glob("*/*.json"):
        name = path.name.lower()
        if "user-message" in name:
            continue
        if "result" in name:
            out.append(path)
    return out


def _e2e_file_identity(path: Path) -> dict:
    """Идентичность прогона из содержимого: stamp/run_id/trace_id и стабильный digest."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception as e:
        return {"ok": False, "error": f"json не прочитан: {e}", "path": str(path), "name": path.name, "stamp_dir": path.parent.name, "stamp": path.parent.name}
    if not isinstance(data, dict):
        return {"ok": False, "error": "result.json не объект", "path": str(path), "name": path.name, "stamp_dir": path.parent.name, "stamp": path.parent.name}
    stamp = str(data.get("stamp") or path.parent.name)
    run_id = str(data.get("run_id") or data.get("run") or data.get("result_id") or "")
    if not run_id:
        # fallback: stamp + первый row run/trace (формальная идентичность прогона)
        for r in (data.get("rows") or []):
            t = r.get("telemetry") or {}
            run_id = str(t.get("run") or t.get("trace_id") or r.get("run_id") or "")
            if run_id:
                break
    sha = hashlib.sha256(path.read_bytes()).hexdigest()
    return {"ok": True, "data": data, "stamp": stamp, "run_id": run_id, "sha256": sha,
            "path": str(path), "name": path.name, "stamp_dir": path.parent.name}


def _e2e_verdict(ident: dict, now: float) -> dict:
    """Оценка одного результата: status/verdict, строки, свежесть, согласованность."""
    if not ident.get("ok"):
        return {"ok": False, "severity": "fail", "reason": "unreadable", "ident": ident}
    data = ident["data"]
    path = Path(ident["path"])
    try:
        mtime = path.stat().st_mtime
    except OSError:
        return {"ok": False, "severity": "fail", "reason": "stat failed", "ident": ident}
    age_h = max(0.0, (now - mtime) / 3600.0)
    fresh = age_h <= E2E_FRESH_HOURS
    raw_status = str(data.get("status") or "").strip().upper()
    raw_verdict = str(data.get("verdict") or "").strip().upper()
    rows = data.get("rows") or []
    row_verdicts = [str(r.get("verdict") or "").strip().upper() for r in rows if isinstance(r, dict)]
    row_kinds = [str(r.get("kind") or "").strip().lower() for r in rows if isinstance(r, dict)]
    reasons = []
    ok = True
    # aborted / explicit non-success status
    if raw_status.startswith("ABORT") or raw_status in ("FAIL", "FAILED", "ERROR") or raw_verdict in ("FAIL", "FAILED", "ERROR"):
        ok = False
        reasons.append(f"status={raw_status or raw_verdict}")
    elif raw_verdict and raw_verdict not in ("PASS", "OK"):
        ok = False
        reasons.append(f"verdict={raw_verdict}")
    # rows must exist for a meaningful run
    if not rows:
        ok = False
        reasons.append("нет строк (rows=0)")
    for idx, r in enumerate(rows):
        rv = row_verdicts[idx] if idx < len(row_verdicts) else ""
        rk = row_kinds[idx] if idx < len(row_kinds) else ""
        if rv and rv not in ("PASS", "OK"):
            ok = False
            reasons.append(f"row {idx}: verdict={rv}")
        if rk and rk not in ("ok",):
            ok = False
            reasons.append(f"row {idx}: kind={rk}")
        if bool(r.get("delivery_failed")) is True:
            ok = False
            reasons.append(f"row {idx}: delivery_failed")
    # content vs file identity: stamp mismatch
    if ident["stamp"] and ident["stamp"] != ident["stamp_dir"] and data.get("stamp"):
        ok = False
        reasons.append("stamp не совпадает с каталогом")
    if raw_verdict == "" and raw_status == "":
        # старые e2e-результаты без глобального verdict: доверяем только строкам с PASS;
        # без строк это уже отмечено выше
        if rows and all(v in ("PASS", "OK") for v in row_verdicts if v):
            reasons.append("нет глобального verdict — оценено по строкам")
    return {"ok": ok, "fresh": fresh, "age_h": age_h, "mtime": mtime, "verdict": raw_verdict or raw_status or "unknown",
            "rows": len(rows), "reasons": reasons, "ident": ident}


def _e2e_overall(lab: Path) -> dict:
    """T-422: единая честная сводка E2E: свежий FAIL → незелёный; неподтверждённый/старый → degraded."""
    now = datetime.now(timezone.utc).timestamp()
    idents = []
    for p in _e2e_results(lab):
        idents.append(_e2e_file_identity(p))
    evaluated = [_e2e_verdict(i, now) for i in idents]
    if not evaluated:
        return {"status": "not_run", "fresh": False, "degraded": True, "ok": False, "results": [],
                "reason": "нет результатов E2E-PERIODIC"}
    # свежие результаты приоритетны; среди них FAIL имеет приоритет над PASS
    fresh = [e for e in evaluated if e.get("fresh")]
    pool = fresh if fresh else evaluated
    # детерминированный tie-break: сначала ok=False, затем самые новые, затем path
    # mtime для битых/нечитаемых неизвестен — берём их первыми по пути, свежесть оцениваем по каталогу результата
    for e in evaluated:
        if e.get("reason") == "unreadable":
            try:
                e["mtime"] = Path(e["ident"].get("path", "")).stat().st_mtime
                e["fresh"] = max(0.0, (now - e["mtime"]) / 3600.0) <= E2E_FRESH_HOURS
                e["age_h"] = max(0.0, (now - e["mtime"]) / 3600.0)
            except OSError:
                e["fresh"] = False
    fresh = [e for e in evaluated if e.get("fresh")]
    pool = fresh if fresh else evaluated
    pool_sorted = sorted(pool, key=lambda e: (1 if e.get("ok") else 0, e.get("mtime", 0.0), e.get("ident", {}).get("path", "")))
    chosen = pool_sorted[-1] if pool_sorted and all(e.get("ok") for e in pool_sorted) else pool_sorted[0]
    any_fail = any(not e.get("ok") for e in evaluated if e.get("ident", {}).get("ok"))
    fresh_fail = any(not e.get("ok") for e in fresh)
    fresh_ok = [e for e in fresh if e.get("ok")]
    unreadable_fresh = [e for e in fresh if not e.get("ok") and e.get("reason") == "unreadable"]
    if fresh_fail:
        status = "fail"
    elif fresh_ok and not unreadable_fresh:
        status = "ok"
    elif unreadable_fresh:
        # битый/нечитаемый result.json рядом со старым PASS — не доказательство зелёного прогона
        status = "fail"
    elif any_fail:
        status = "stale_fail"
    else:
        status = "stale"
    # Дополнительно: если во всех результатах нет глобального verdict/абсорбирован rows-оценкой
    return {"status": status, "fresh": bool(fresh), "degraded": status != "ok", "ok": status == "ok",
            "chosen": chosen, "results": evaluated, "fresh_count": len(fresh), "total": len(evaluated),
            "fresh_fail": fresh_fail, "stale_fail": any_fail and not fresh_fail,
            "identities": [{"stamp": i.get("stamp"), "run_id": i.get("run_id"), "sha256": i.get("sha256"), "path": i.get("path")} for i in idents if i.get("ok")]}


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
            # T-421/F-34: shared WIP classes (claimed/running/review/submitted/verified/needs_revision)
            "active": sum(1 for t in board.tasks if t.status in WIP_STATUSES),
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
    # T-422 (F-36 / wide audit §12.11): lead_cycle — не release gate; зелёный цикл не означает
    # «задеплоено/принято». Явно фиксируем, что фактический release channel/artifact не проверялись.
    checks.append(Check("release-channel", False, "warn",
                        "release gate НЕ проверен: lead_cycle оценивает локальное дерево/артефакты, а не фактический release channel/artifact; accepted≠integrated≠released"))

    # T-422 (F-35/F-36): E2E оценивается по СОДЕРЖИМОМУ (verdict/строки/идентичность/свежесть); свежий
    # FAIL/abort/пустой результат — fail (не зелёный), старый PASS — warn (не «свежая» проверка).
    e2e = _e2e_overall(lab)
    if e2e["status"] == "ok":
        chosen = e2e.get("chosen") or {}
        ident = chosen.get("ident", {})
        checks.append(Check("e2e", True, "info",
                            f"свежий PASS: {ident.get('stamp_dir')}/{ident.get('name')} run={ident.get('run_id') or '?'} sha256={str(ident.get('sha256'))[:12]} {chosen.get('age_h', 0):.1f} ч назад, строк {chosen.get('rows')}"))
    elif e2e["status"] == "fail":
        chosen = e2e.get("chosen") or {}
        ident = chosen.get("ident", {})
        checks.append(Check("e2e", False, "fail",
                            f"свежий результат не PASS: {ident.get('stamp_dir')}/{ident.get('name')} status={chosen.get('verdict')} reasons={'; '.join(chosen.get('reasons') or [])[:240]}"))
    elif e2e["status"] == "stale_fail":
        chosen = e2e.get("chosen") or {}
        ident = chosen.get("ident", {})
        checks.append(Check("e2e", False, "warn",
                            f"только старый/неподтверждённый FAIL: {ident.get('stamp_dir')}/{ident.get('name')} reasons={'; '.join(chosen.get('reasons') or [])[:200]}"))
    elif e2e["status"] == "stale":
        chosen = e2e.get("chosen") or {}
        ident = chosen.get("ident", {})
        checks.append(Check("e2e", False, "warn", f"последний {ident.get('stamp_dir')}/{ident.get('name')} устарел ({chosen.get('age_h', 0):.1f} ч назад > {E2E_FRESH_HOURS:.0f} ч) — не свежая проверка"))
    else:
        checks.append(Check("e2e", False, "warn", "нет результатов E2E-PERIODIC (not_run)"))

    try:
        import subprocess as _sp, json as _js
        _ap = _sp.run([sys.executable, str(root / "bin" / "executor_autodispatch.py")], cwd=str(root), capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60)
        if _ap.returncode == 0:
            _aj = _js.loads(_ap.stdout.strip().splitlines()[-1]) if _ap.stdout.strip() else {}
            _as = _aj.get("assigned", [])
            _ap_note = ""
            if (_aj.get("autopool") or {}).get("claimed"):
                _ap_note = " + автопул claim (см. autopool_claimed в outbox)"
            if _as:
                checks.append(Check("executor-autodispatch", True, "info", "назначено исполнителям: " + ", ".join(f"{x.get('executor')}->{x.get('task_id')}" for x in _as) + " (lead должен вызвать send_message с prompt из outbox)" + _ap_note))
            else:
                checks.append(Check("executor-autodispatch", True, "info", "новых назначений нет (исполнители busy или очередь пуста)" + _ap_note))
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
        print(f"LEAD-CYCLE: {result.get('status') or ('OK' if result['ok'] else 'FAIL')} · проверок {result['total']} · "
              f"fail {len(result['failures'])} · warn {len(result['warnings'])}")
        for check in result["checks"]:
            if not check["ok"]:
                print(f"  [{check['severity']}] {check['id']}: {check['detail']}")
        print(f"отчёт: {lab / 'ops' / 'LEAD-CYCLE.md'}")
    # T-422: зелёный только при отсутствии fail и warn (DEGRADED не выдаём за готово)
    return 0 if result.get("green", result["ok"]) else 1


if __name__ == "__main__":
    sys.exit(main())
