#!/usr/bin/env python3
"""PC-control vector tournament runner (safe v0).

Runs lab/pc-control-vectors/task_suite.json: fixed tasks across already-proven
herness vectors, collects verdict/latency/agent-bytes, writes results.json and
report.md. Hidden-desktop/temp/offline tasks run by default; requires_visible
tasks are skipped unless --include-visible is passed after the owner hands over
keyboard/mouse. This is a harness, not a new perception mechanism.
"""
from __future__ import annotations

import argparse
import json
import math
import statistics
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SUITE = ROOT / "lab" / "pc-control-vectors" / "task_suite.json"
VENV_PYTHON = Path.home() / "AppData" / "Local" / "Temp" / "av-dxcam-t624" / "venv" / "Scripts" / "python.exe"
if not VENV_PYTHON.exists():
    VENV_PYTHON = Path(__import__("os").environ.get("TEMP", "")) / "av-dxcam-t624" / "venv" / "Scripts" / "python.exe"

PASS_WORDS = {"PASS", "CONFIRMED", "VERIFIED", "OK"}
FAIL_WORDS = {"FAIL", "MISMATCH", "REFUTED"}


def _fmt_path(template: str, out_dir: Path, ts: str) -> Path:
    s = template.replace("{out}", str(out_dir)).replace("{root}", str(ROOT)).replace("{ts}", ts)
    p = Path(s)
    return p if p.is_absolute() else (ROOT / p)


def _resolve_cmd(cmd: list[str]) -> list[str]:
    if not cmd:
        return cmd
    exe = cmd[0]
    if exe == "python":
        return [sys.executable] + cmd[1:]
    if exe == "venv-python":
        return [str(VENV_PYTHON)] + cmd[1:]
    return cmd


def _load_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return None


def _stdout_json(text: str) -> Any:
    text = (text or "").strip()
    if not text:
        return None
    try:
        return json.loads(text)
    except Exception:
        pass
    for line in reversed(text.splitlines()):
        line = line.strip()
        if line.startswith("{") and line.endswith("}"):
            try:
                return json.loads(line)
            except Exception:
                continue
    return None


def _as_float(v: Any) -> float | None:
    return float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else None


def _metrics(results: list[Any], agent_bytes: int | None) -> dict[str, Any]:
    verdict = None
    confirmed = None
    ms = None
    detail: dict[str, Any] = {}
    for r in results:
        if not isinstance(r, dict):
            continue
        v = r.get("verdict")
        if isinstance(v, dict):
            detail["verdict_obj"] = {k: v.get(k) for k in ("verdict", "confirmed", "reason") if k in v}
            if verdict is None:
                verdict = v.get("verdict")
            if confirmed is None:
                confirmed = v.get("confirmed")
        elif isinstance(v, str) and verdict is None:
            verdict = v
        if confirmed is None:
            for k in ("confirmed", "dom_confirmed"):
                if isinstance(r.get(k), bool):
                    confirmed = r[k]
                    break
        if ms is None:
            for k in ("total_ms", "duration_ms", "ms", "rtt_ms"):
                f = _as_float(r.get(k))
                if f is not None:
                    ms = f
                    break
            tm = r.get("timings_ms")
            if isinstance(tm, dict):
                for k in ("total_after_action", "total_after", "total"):
                    f = _as_float(tm.get(k))
                    if f is not None:
                        ms = f
                        break
            for k in ("total_p50", "p50_ms"):
                f = _as_float(r.get(k))
                if f is not None:
                    ms = f
                    break
        if isinstance(r.get("confirmed"), int) and "confirmed_count" not in detail:
            detail["confirmed_count"] = r["confirmed"]
        if isinstance(r.get("elements"), int):
            detail["elements"] = r["elements"]
        if isinstance(r.get("data"), dict):
            detail["data_keys"] = sorted(r["data"].keys())[:12]
    out = {"verdict": verdict, "confirmed": confirmed, "ms": ms,
           "agent_bytes": agent_bytes,
           "tokens_est": (math.ceil(agent_bytes / 4) if agent_bytes else None)}
    out.update(detail)
    return out


def _status(*, skipped: bool, timed_out: bool, rc: int | None, metrics: dict[str, Any], has_results: bool, rc0_is_pass: bool = False) -> str:
    if skipped:
        return "SKIPPED"
    if timed_out:
        return "UNKNOWN"
    verdict = metrics.get("verdict")
    confirmed = metrics.get("confirmed")
    v = str(verdict).upper() if verdict is not None else ""
    if v in PASS_WORDS or confirmed is True:
        return "PASS"
    if v in FAIL_WORDS:
        return "FAIL"
    if rc == 0 and rc0_is_pass:
        return "PASS"
    if has_results:
        return "UNKNOWN"
    if rc == 0:
        return "PASS" if rc0_is_pass else "UNKNOWN"
    return "FAIL"


def _run_one(task: dict[str, Any], out_root: Path, ts: str, include_visible: bool) -> dict[str, Any]:
    tid = task["id"]
    task_out = out_root / tid
    task_out.mkdir(parents=True, exist_ok=True)
    rec: dict[str, Any] = {"id": tid, "group": task.get("group"), "vector": task.get("vector"),
                           "title": task.get("title"), "requires_visible": bool(task.get("requires_visible")),
                           "out_dir": str(task_out)}
    if task.get("requires_visible") and not include_visible:
        rec.update({"status": "SKIPPED", "reason": "requires_visible; pass --include-visible after owner handoff",
                    "metrics": {}})
        return rec
    cmd = _resolve_cmd([str(x).replace("{ts}", ts) for x in task.get("command", [])])
    cmd = [str(_fmt_path(x, task_out, ts)) if ("{out}" in x or "{root}" in x) else x for x in cmd]
    rec["command"] = cmd
    t0 = time.perf_counter()
    try:
        proc = subprocess.run(cmd, cwd=str(ROOT), text=True, encoding="utf-8",
                              errors="replace", capture_output=True,
                              timeout=float(task.get("timeout_s", 120)), stdin=subprocess.DEVNULL)
        rec["rc"] = proc.returncode
        rec["timed_out"] = False
        stdout, stderr = proc.stdout or "", proc.stderr or ""
    except subprocess.TimeoutExpired as e:
        rec["rc"] = None
        rec["timed_out"] = True
        stdout = e.stdout.decode("utf-8", "replace") if isinstance(e.stdout, bytes) else (e.stdout or "")
        stderr = e.stderr.decode("utf-8", "replace") if isinstance(e.stderr, bytes) else (e.stderr or "")
    except Exception as e:
        rec["rc"] = None
        rec["timed_out"] = False
        rec["error"] = f"{type(e).__name__}: {e}"
        stdout, stderr = "", ""
    rec["wall_ms"] = round((time.perf_counter() - t0) * 1000, 1)
    (task_out / "stdout.log").write_text(stdout, encoding="utf-8")
    (task_out / "stderr.log").write_text(stderr, encoding="utf-8")
    rec["stdout_tail"] = stdout[-1200:]
    rec["stderr_tail"] = stderr[-1200:]

    results: list[Any] = []
    if task.get("result_stdout"):
        j = _stdout_json(stdout)
        if j is not None:
            results.append(j)
    for rf in task.get("result_files", []):
        p = _fmt_path(rf, task_out, ts)
        j = _load_json(p)
        if j is not None:
            results.append(j)
        else:
            rec.setdefault("missing_result_files", []).append(str(p))
    agent_bytes = 0
    agent_files = []
    for af in task.get("agent_text_files", []):
        p = _fmt_path(af, task_out, ts)
        if p.exists():
            b = p.stat().st_size
            agent_bytes += b
            agent_files.append({"path": str(p), "bytes": b})
    metrics = _metrics(results, agent_bytes if agent_files else None)
    if agent_files:
        metrics["agent_files"] = agent_files
    rec["metrics"] = metrics
    rec["status"] = _status(skipped=False, timed_out=bool(rec.get("timed_out")), rc=rec.get("rc"),
                            metrics=metrics, has_results=bool(results),
                            rc0_is_pass=bool(task.get("rc0_is_pass")))
    return rec


def _median(vals: list[float]) -> float | None:
    vals = [v for v in vals if v is not None]
    return round(statistics.median(vals), 1) if vals else None


def _report_md(results: list[dict[str, Any]], suite_path: Path, out_dir: Path, include_visible: bool) -> str:
    lines = ["# PC-control vector tournament — v0 results", ""]
    lines.append(f"suite: `{suite_path.relative_to(ROOT)}`")
    lines.append(f"generated: {time.strftime('%Y-%m-%d %H:%M:%S')}")
    lines.append(f"include_visible: {include_visible}")
    lines.append("")
    lines.append("| group | task | vector | status | verdict | ms | agent_bytes | tokens_est | wall_ms |")
    lines.append("|---|---|---|---|---|---:|---:|---:|---:|")
    for r in results:
        m = r.get("metrics") or {}
        lines.append("| {group} | {id} | {vector} | {status} | {verdict} | {ms} | {ab} | {tok} | {wall} |".format(
            group=r.get("group") or "-", id=r.get("id"), vector=r.get("vector") or "-",
            status=r.get("status"), verdict=m.get("verdict") if m.get("verdict") is not None else "-",
            ms=m.get("ms") if m.get("ms") is not None else "-",
            ab=m.get("agent_bytes") if m.get("agent_bytes") is not None else "-",
            tok=m.get("tokens_est") if m.get("tokens_est") is not None else "-",
            wall=r.get("wall_ms") if r.get("wall_ms") is not None else "-"))
    lines.append("")
    lines.append("## By vector")
    lines.append("")
    lines.append("| vector | PASS | FAIL | UNKNOWN | SKIPPED | median_ms | agent_bytes_total |")
    lines.append("|---|---:|---:|---:|---:|---:|---:|")
    by_vec: dict[str, list[dict[str, Any]]] = {}
    for r in results:
        by_vec.setdefault(r.get("vector") or "-", []).append(r)
    for vec, rows in sorted(by_vec.items()):
        counts = {s: sum(1 for r in rows if r.get("status") == s) for s in ("PASS", "FAIL", "UNKNOWN", "SKIPPED")}
        ms_vals = [(r.get("metrics") or {}).get("ms") for r in rows]
        ab = sum((r.get("metrics") or {}).get("agent_bytes") or 0 for r in rows)
        lines.append(f"| {vec} | {counts['PASS']} | {counts['FAIL']} | {counts['UNKNOWN']} | {counts['SKIPPED']} | {_median(ms_vals)} | {ab} |")
    lines.append("")
    lines.append("Note: `tokens_est = ceil(agent_bytes/4)` is a size estimate, not tokenizer or comprehension evidence.")
    return "\n".join(lines) + "\n"


def _ensure_suite_notepad() -> None:
    """HANDOFF §7 step 1: гарантируем одно окно Блокнот, чтобы
    hidden-uia-native-read (и notepad-задачи) работали из чистого десктопа.
    Не критично при сбое — задачи сами создают окна через _ensure_notepad."""
    try:
        sys.path.insert(0, str(ROOT))
        from tools.av_desktop import HiddenDesktop
        hd = HiddenDesktop(auto_spawn=True, timeout=30)
        r = hd.windows()
        ws = ((r.get("data") or {}).get("windows") or []) if r.get("ok") else []
        nl = "блокнот"
        if not any(nl in str(w.get("name") or "").lower() for w in ws):
            hd.launch("notepad.exe")
            time.sleep(1.0)
    except Exception:
        pass


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--suite", type=Path, default=DEFAULT_SUITE)
    ap.add_argument("--out", type=Path, default=None)
    ap.add_argument("--include-visible", action="store_true",
                    help="run requires_visible tasks; only after owner hands over keyboard/mouse")
    ap.add_argument("--only", default=None, help="comma-separated task ids")
    args = ap.parse_args(argv)
    suite = json.loads(args.suite.read_text(encoding="utf-8"))
    ts = time.strftime("%Y%m%dT%H%M%S")
    out_dir = args.out or (ROOT / "lab" / "pc-control-vectors" / f"results-{ts}")
    out_dir.mkdir(parents=True, exist_ok=True)
    only = set(x for x in (args.only or "").split(",") if x)
    # гарантируем одно окно Блокнот (HANDOFF §7 step 1) для hidden-uia-native-read
    _ensure_suite_notepad()
    results = []
    for task in suite.get("tasks", []):
        if only and task.get("id") not in only:
            continue
        results.append(_run_one(task, out_dir, ts, args.include_visible))
        print(json.dumps({"id": task.get("id"), "status": results[-1]["status"],
                          "verdict": (results[-1].get("metrics") or {}).get("verdict"),
                          "ms": (results[-1].get("metrics") or {}).get("ms")}, ensure_ascii=False), flush=True)
    payload = {"schema": "herness.pc-control-vector-results.v0", "generated": ts,
               "suite": str(args.suite), "include_visible": bool(args.include_visible),
               "results": results}
    (out_dir / "results.json").write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")
    (out_dir / "report.md").write_text(_report_md(results, args.suite, out_dir, args.include_visible), encoding="utf-8")
    print(json.dumps({"out": str(out_dir), "tasks": len(results),
                      "pass": sum(1 for r in results if r.get("status") == "PASS"),
                      "fail": sum(1 for r in results if r.get("status") == "FAIL"),
                      "unknown": sum(1 for r in results if r.get("status") == "UNKNOWN"),
                      "skipped": sum(1 for r in results if r.get("status") == "SKIPPED")}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
