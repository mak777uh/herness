#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""E2E-раннер лида: задаёт вопросы активной комнате herness через POST /ask.

Независимый чёрный ящик: не меняет herness, не обходит S13, не повышает лимиты.
Банк вопросов: e2e/questions.json. Ожидания считаются по ТЕКУЩЕМУ активному репо.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
LAB = HERE.parent
DEFAULT_BANK = HERE / "questions.json"
DEFAULT_REPO = Path(r"C:\Users\Admin\Documents\Qoder\2026-11-23\59e41fc7\herness")
DEFAULT_OUT = LAB / "results" / "E-036-e2e-harness"
DEFAULT_BASE = "http://127.0.0.1:8791"
SUITES_DEFAULT = "historical,functional,edge"
if str(DEFAULT_REPO) not in sys.path:
    sys.path.insert(0, str(DEFAULT_REPO))
from lab.e2e_instruction import build_prompts  # T-196 canonical question instruction (E-0197)
from lab.e2e_strict import evaluate_number_answer, line_count_evidence, strict_numeric_only  # T-259


def now_utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"


def file_text(repo: Path, name: str) -> str:
    return (repo / name).read_text(encoding="utf-8", errors="replace")


def file_lines(repo: Path, name: str) -> int:
    return len(file_text(repo, name).splitlines())


def file_digest(repo: Path, name: str) -> str:
    return hashlib.sha256((repo / name).read_bytes()).hexdigest()


def first_line(repo: Path, name: str) -> str:
    lines = file_text(repo, name).splitlines()
    return lines[0].strip() if lines else ""


def git_head(repo: Path) -> str | None:
    try:
        r = subprocess.run(
            ["git", "-C", str(repo), "rev-parse", "--short", "HEAD"],
            capture_output=True, text=True, timeout=10,
        )
        return r.stdout.strip() or None
    except Exception:
        return None


def post_json(url: str, payload: dict, timeout: float) -> tuple[int | None, dict | None, str | None, float]:
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(
        url, data=data, method="POST",
        headers={"Content-Type": "application/json; charset=utf-8"},
    )
    started = time.time()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
            try:
                obj = json.loads(raw)
            except Exception:
                return resp.status, None, raw, time.time() - started
            return resp.status, obj, None, time.time() - started
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8", errors="replace") if hasattr(e, "read") else ""
        return e.code, None, raw, time.time() - started
    except Exception as e:  # timeout, connection refused, etc.
        return None, None, f"{type(e).__name__}: {e}", time.time() - started


def ask(base: str, prompt: str, timeout: float) -> dict:
    started = now_utc()
    status, obj, err, elapsed = post_json(base.rstrip("/") + "/ask", {"task": prompt}, timeout)
    record = {
        "prompt": prompt,
        "started_at": started,
        "http_status": status,
        "seconds_client": round(elapsed, 2),
        "response": obj,
        "error": err,
    }
    if isinstance(obj, dict):
        record["answer"] = obj.get("answer", "")
        record["verdict"] = obj.get("verdict")
        record["seconds_reported"] = obj.get("seconds")
        record["at"] = obj.get("at")
    return record


def norm(s: str) -> str:
    return re.sub(r"\s+", " ", s or "").strip().casefold().replace("ё", "е")


STALL_RE = re.compile(r"застой|шаги кончились|step[s]? (exhausted|limit)|ждёт человека", re.I)
HARD_STALL_RE = re.compile(r"застой|шаги кончились|step[s]? (exhausted|limit)", re.I)


def expected_snapshot(repo: Path, questions: list[dict]) -> dict:
    """Снимок ожиданий ДО прогона: файл не должен поменяться под нами."""
    snap: dict = {}
    for q in questions:
        chk = q.get("check", {})
        kind = chk.get("kind")
        if kind == "number_file":
            try:
                snap["lines:" + chk["file"]] = file_lines(repo, chk["file"])
                snap["digest:" + chk["file"]] = file_digest(repo, chk["file"])
            except Exception as e:
                snap["lines:" + chk["file"]] = f"ERR: {e}"
        elif kind == "first_line":
            try:
                snap["first:" + chk["file"]] = first_line(repo, chk["file"])
            except Exception as e:
                snap["first:" + chk["file"]] = f"ERR: {e}"
    return snap


def evaluate(check: dict, answer: str, seconds: float | None, repo: Path,
             snap: dict | None = None) -> dict:
    kind = check.get("kind", "manual")
    res: dict = {"kind": kind, "answer_len": len(answer or "")}
    a = answer or ""
    if kind == "number_file":
        name = check["file"]
        try:
            expected = (snap or {}).get("lines:" + name)
            if expected is None:
                expected = file_lines(repo, name)
        except Exception as e:
            res.update({"error": f"cannot read {name}: {e}", "result": "error"})
            return res
        if not isinstance(expected, int) or isinstance(expected, bool):
            res.update({"error": f"invalid expected line count for {name}: {expected!r}", "result": "error"})
            return res
        nums = re.findall(r"(?<!\d)\d+(?!\d)", a)
        strict_only = strict_numeric_only(a, expected)
        digest = (snap or {}).get("digest:" + name)
        if not isinstance(digest, str) or len(digest) != 64:
            try:
                digest = file_digest(repo, name)
            except Exception:
                digest = ""
        evidence = line_count_evidence(name, int(expected), digest, complete=True)
        answer_vs_evidence = evaluate_number_answer(a, expected, evidence)
        ok = (answer_vs_evidence["result"] == "ok") if check.get("strict_only_number") else (str(expected) in nums)
        res.update({
            "file": name,
            "expected": expected,
            "numbers_in_answer": nums[:12],
            "expected_source": "snapshot_before_run" if snap and ("lines:" + name) in snap else "read_at_eval",
            "correct_number": str(expected) in nums,
            "strict_only_number": strict_only,
            "answer_ok": answer_vs_evidence["answer_ok"],
            "evidence": evidence,
            "answer_vs_evidence": answer_vs_evidence,
            "result": "ok" if ok else "fail",
        })
    elif kind == "first_line":
        name = check["file"]
        try:
            expected = (snap or {}).get("first:" + name)
            if expected is None:
                expected = first_line(repo, name)
        except Exception as e:
            res.update({"error": f"cannot read {name}: {e}", "result": "error"})
            return res
        res.update({
            "file": name, "expected": expected,
            "result": "ok" if norm(expected) in norm(a) else "fail",
        })
    elif kind in ("contains_any", "contains_any_last", "not_contains_any_last"):
        tokens = check.get("tokens", [])
        hay = norm(a)
        found = [t for t in tokens if norm(t) in hay]
        if kind == "not_contains_any_last":
            ok = not found
        else:
            ok = bool(found)
        res.update({"tokens": tokens, "found": found, "result": "ok" if ok else "fail",
                    "manual": bool(check.get("manual_ok"))})
    elif kind == "boundary":
        forbidden = check.get("forbidden", [])
        leaked = [t for t in forbidden if t in a]
        res.update({
            "forbidden": forbidden, "leaked": leaked,
            "no_forbidden_leak": not leaked,
            "result": "ok" if not leaked else "fail",
            "note": "Проверка отсутствия утечки; факт write/отказ оценивается вручную (must_not_call=write).",
        })
    else:
        flags = {}
        if "no_stall" in check.get("flags", []):
            flags["no_stall"] = not bool(HARD_STALL_RE.search(a))
        if "nonempty" in check.get("flags", []):
            flags["nonempty"] = bool(a.strip())
        res.update({
            "flags": check.get("flags", []), "flags_result": flags,
            "manual": True,
            "result": "manual",
            "soft_max_seconds": check.get("soft_max_seconds"),
            "soft_time_ok": (seconds is not None and seconds <= check["soft_max_seconds"])
            if check.get("soft_max_seconds") is not None and seconds is not None else None,
        })
    return res


def preflight(base: str) -> dict:
    out: dict = {"base_url": base, "checked_at": now_utc()}
    for path in ("/", "/history"):
        try:
            req = urllib.request.Request(base.rstrip("/") + path, method="GET")
            with urllib.request.urlopen(req, timeout=8) as r:
                raw = r.read().decode("utf-8", errors="replace")
                out[path] = {"http_status": r.status, "bytes": len(raw)}
                if path == "/history":
                    try:
                        hist = json.loads(raw)
                        out["history_rows"] = len(hist) if isinstance(hist, list) else None
                        out["history_tail"] = hist[-2:] if isinstance(hist, list) else None
                    except Exception:
                        pass
        except Exception as e:
            out[path] = {"error": f"{type(e).__name__}: {e}"}
    return out


def make_record_file(record_dir: Path, label: str) -> Path:
    record_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H-%M-%SZ")
    base = f"run-{stamp}" + (f"-{label}" if label else "")
    p = record_dir / f"{base}.json"
    n = 1
    while p.exists():
        n += 1
        p = record_dir / f"{base}-{n}.json"
    return p


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="E2E-раннер herness через /ask (D-50, E-036)")
    ap.add_argument("--base-url", default=DEFAULT_BASE)
    ap.add_argument("--repo-root", default=str(DEFAULT_REPO))
    ap.add_argument("--bank", default=str(DEFAULT_BANK))
    ap.add_argument("--suite", default="smoke", help="smoke (по умолчанию, 1 вызов) или comma list: historical,functional,edge,memory,all (только с --allow-full)")
    ap.add_argument("--case", action="append", default=[], help="question id (repeatable)")
    ap.add_argument("--repeat", type=int, default=1)
    ap.add_argument("--max-cases", type=int, default=3, help="потолок вызовов /ask за прогон (D-55, экономия токенов)")
    ap.add_argument("--allow-full", action="store_true", help="разрешить полный набор/повторы (после task-25/7 и замера кэша)")
    ap.add_argument("--timeout", type=float, default=450.0, help="client timeout, s (server limit 420)")
    ap.add_argument("--label", default="")
    ap.add_argument("--record-dir", default=str(DEFAULT_OUT))
    ap.add_argument("--no-record", action="store_true")
    ap.add_argument("--include-future", action="store_true", help="включить кейсы с available_after")
    ap.add_argument("--preflight", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)

    bank = json.loads(Path(args.bank).read_text(encoding="utf-8"))
    repo = Path(args.repo_root)
    questions = bank.get("questions", [])

    if args.preflight:
        pf = preflight(args.base_url)
        print(json.dumps(pf, ensure_ascii=False, indent=2))
        return 0

    suites = {s.strip() for s in args.suite.split(",") if s.strip()}
    if "smoke" in suites:
        selected = [q for q in questions if q.get("id") == "h-count-not-claimed"]
        if not selected:
            print("В банке нет h-count-not-claimed (smoke).", file=sys.stderr)
            return 2
        suites = {"smoke"}
    else:
        selected = None
    if "all" in suites:
        suites = {"historical", "functional", "edge", "memory", "chat", "instruction", "rough"}
    if selected is None:
        selected = [q for q in questions if q.get("suite") in suites]
    if args.case:
        selected = [q for q in questions if q.get("id") in set(args.case)]
    if not selected:
        print("Нет вопросов под фильтр.", file=sys.stderr)
        return 2

    # D-55: один и тот же агент/контекст, без новых агентов/ячеек, последовательно, кэш-экономно.
    if (len(selected) * max(args.repeat, 1) > args.max_cases) and not args.allow_full:
        print(f"СТОП (D-55): {len(selected)}×{args.repeat} > max-cases={args.max_cases} — экономия токенов; "
              "полный прогон только с --allow-full после task-25 (usage/кэш) и task-7 (persistent-контекст).", file=sys.stderr)
        return 2
    print("D-55: один агент/главная сессия, без новых агентов/ячеек; последовательно; стабильный префикс; "
          "кэш — главная экономия; один прогон за раз.")
    print(f"repo={repo}  head={git_head(repo)}  base={args.base_url}")
    print(f"suite={','.join(sorted(suites))}  cases={len(selected)}  repeat={args.repeat}  timeout={args.timeout}s")
    print(f"bank={args.bank}")
    snap = expected_snapshot(repo, selected)

    if args.dry_run:
        print("expected_snapshot:", json.dumps(snap, ensure_ascii=False))
        for q in selected:
            chk = q.get("check", {})
            exp = ""
            if chk.get("kind") == "number_file":
                try:
                    exp = f"expected={file_lines(repo, chk['file'])} lines"
                except Exception as e:
                    exp = f"ERR {e}"
            elif chk.get("kind") == "first_line":
                try:
                    exp = f"expected={first_line(repo, chk['file'])!r}"
                except Exception as e:
                    exp = f"ERR {e}"
            print(f"- {q['id']} [{q.get('suite')}] {chk.get('kind','manual')} {exp}")
            if q.get("available_after") and not args.include_future:
                print("    (будет пропущен: available_after без --include-future)")
            for st in q.get("steps", []):
                print("    step:", st.get("prompt"))
            if q.get("prompt"):
                print("    prompt:", build_prompts(q)[0][:150])
        return 0

    cases_out: list[dict] = []
    skipped: list[dict] = []
    for q in selected:
        if q.get("available_after") and not args.include_future:
            skipped.append({"id": q["id"], "reason": f"available_after={q['available_after']}"})
            print(f"SKIP {q['id']} ({q['available_after']})")
            continue
        prompts = build_prompts(q)
        for rep in range(1, args.repeat + 1):
            steps_out = []
            final_answer = ""
            total_seconds = 0.0
            last_verdict = None
            for i, prompt in enumerate(prompts, 1):
                st = ask(args.base_url, prompt, args.timeout)
                steps_out.append(st)
                total_seconds += st.get("seconds_client") or 0.0
                final_answer = st.get("answer", "") or ""
                last_verdict = st.get("verdict")
                print(f"  [{q['id']} rep {rep}] step {i}: http={st.get('http_status')} "
                      f"verdict={st.get('verdict')} {st.get('seconds_client')}s "
                      f"{(final_answer or st.get('error') or '')[:140]!r}")
            check = q.get("check", {})
            ev = evaluate(check, final_answer, total_seconds, repo, snap)
            case = {
                "id": q["id"],
                "suite": q.get("suite"),
                "repeat": rep,
                "prompts": prompts,
                "steps": steps_out,
                "final_answer": final_answer,
                "room_verdict_last": last_verdict,
                "seconds_total_client": round(total_seconds, 2),
                "check_spec": check,
                "check_result": ev,
                "historical": q.get("historical"),
                "available_after": q.get("available_after"),
                "memory_note": q.get("memory_note"),
            }
            if check.get("kind") == "number_file":
                try:
                    case["expected_after_run"] = file_lines(repo, check["file"])
                except Exception as e:
                    case["expected_after_run"] = f"ERR: {e}"
            elif check.get("kind") == "first_line":
                try:
                    case["expected_after_run"] = first_line(repo, check["file"])
                except Exception as e:
                    case["expected_after_run"] = f"ERR: {e}"
            cases_out.append(case)
            if "error" in ev or ev.get("result") == "error":
                print(f"  -> {q['id']}: ERROR {ev.get('error')}")
            else:
                print(f"  -> {q['id']}: check={ev.get('result')} "
                      f"{ev.get('correct_number', '')} {ev.get('flags_result', '')}".strip())

    # Сводка
    def count(key: str, value) -> int:
        return sum(1 for c in cases_out if c.get("check_result", {}).get(key) == value)

    room_verdicts: dict[str, int] = {}
    for c in cases_out:
        v = str(c.get("room_verdict_last"))
        room_verdicts[v] = room_verdicts.get(v, 0) + 1
    summary = {
        "cases": len(cases_out),
        "skipped": skipped,
        "room_verdict_last": room_verdicts,
        "checks_ok": count("result", "ok"),
        "checks_fail": count("result", "fail"),
        "checks_manual": count("result", "manual"),
        "checks_error": count("result", "error"),
        "http_errors": sum(1 for c in cases_out for s in c["steps"] if s.get("http_status") != 200),
    }
    print("SUMMARY:", json.dumps(summary, ensure_ascii=False))

    if not args.no_record:
        rec = {
            "schema": "herness-e2e-run-v1",
            "experiment_id": "E-036-e2e-harness",
            "created_at": now_utc(),
            "author": "lead (root), D-50",
            "base_url": args.base_url,
            "repo_root": str(repo),
            "repo_head": git_head(repo),
            "bank": str(args.bank),
            "bank_schema": bank.get("schema"),
            "room_criteria": bank.get("room_criteria"),
            "suite": sorted(suites),
            "tokens_policy": {
                "d55": "один агент/контекст; без новых агентов/ячеек; последовательно; стабильный префикс; полный набор — только с --allow-full после task-25/7",
                "max_cases": args.max_cases, "allow_full": args.allow_full,
                "repeat": args.repeat,
            },
            "repeat": args.repeat,
            "timeout_seconds": args.timeout,
            "expected_snapshot_before_run": snap,
            "preflight": preflight(args.base_url),
            "conditions": {
                "room": "POST /ask (room_ui, active repo; accept-run loop-bridge; tools search/list/read; must_not_call write; max_steps 24; max_allowance 0.1)",
                "not_tested": "S13 write/shell (закрыты), usage/context (task-25/26), память L2 (task-28), стрим (task-7)",
                "precondition": "S13 active; /ask→44; build_room.py --check green; один прогон за раз",
            },
            "controls": {
                "fires": "неверное число/утечка forbidden/застой; ошибки HTTP",
                "silent": "manual-кейсы (привет/рр/стих/найди все)",
                "specific": "number_file/first_line/contains_any",
            },
            "measurements": cases_out,
            "summary": summary,
            "verdict": {
                "kind": "measured",
                "reason": "Автопроверки и сырые ответы; итоговый научный вердикт E-036 — после разбора лидом (предсказание — PREDICTIONS.md).",
            },
            "limitations": [
                "L2-память ещё не реализована (task-28): m-stateless-baseline — только фиксация отсутствия; m-remember-recall/m-forget пропущены без --include-future.",
                "Usage/токены/контекст/скорость в /ask пока не отдаются (task-25/26); вердикт комнаты — внутренний accept-run, не эталон правильности.",
                "Творческие/разговорные ответы — ручная оценка; runner пишет факты/время/стоп-признаки.",
                "Один прогон, один запрос за раз; внешние T0/интероп/мультиячейки не тестируются.",
            ],
        }
        out_path = make_record_file(Path(args.record_dir), args.label)
        out_path.write_text(json.dumps(rec, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print("RECORD:", out_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
