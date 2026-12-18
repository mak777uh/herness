"""room_ui — окно с чатом для реальных задач.

Простой HTTP-сервер на stdlib: страница с полем ввода, историей и вердиктами.
Задача уходит в очередь `intake/`, прогоняется в комнате, ответ появляется в чате.

    python bin/room_ui.py --port 8791
    затем открыть http://127.0.0.1:8791
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import threading
import time
import uuid
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INTAKE = ROOT / "intake"
DONE = INTAKE / "done"
HISTORY = INTAKE / "history.jsonl"
_HISTORY_LOCK = threading.Lock()  # D-91: сериализация read-modify-replace истории

if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from bin import accept as accept_mod  # noqa: E402 — чтение HSJ3-журнала (D-47/task-25)
from bin import user_message as user_message_mod  # noqa: E402 — D-68 человекочитаемый ответ
from bin import answer_finalization as answer_finalization_mod  # noqa: E402 — T-290/BUG-024

PAGE = """<!doctype html>
<html lang="ru">
<head>
<meta charset="utf-8">
<title>herness — комната</title>
<style>
  :root { --bg:#0f1115; --panel:#171a21; --line:#262b36; --text:#e6e8ee; --dim:#8b93a7;
          --ok:#3fb950; --bad:#f85149; --unknown:#d29922; --accent:#4c8dff; }
  * { box-sizing:border-box; }
  body { margin:0; font:15px/1.5 -apple-system,Segoe UI,Roboto,sans-serif;
         background:var(--bg); color:var(--text); height:100vh; display:flex; flex-direction:column; }
  header { padding:14px 20px; border-bottom:1px solid var(--line); display:flex;
           align-items:center; gap:12px; background:var(--panel); }
  header h1 { font-size:16px; margin:0; font-weight:600; }
  header .status { font-size:12px; color:var(--dim); margin-left:auto; }
  #chat { flex:1; overflow-y:auto; padding:20px; display:flex; flex-direction:column; gap:14px; }
  .msg { max-width:min(820px,88%); padding:12px 14px; border-radius:12px; white-space:pre-wrap;
         word-wrap:break-word; }
  .user { align-self:flex-end; background:var(--accent); color:#fff; border-bottom-right-radius:4px; }
  .bot { align-self:flex-start; background:var(--panel); border:1px solid var(--line);
         border-bottom-left-radius:4px; }
  .meta { font-size:12px; color:var(--dim); margin-bottom:6px; }
  .verdict { display:inline-block; font-size:12px; font-weight:600; padding:2px 8px;
             border-radius:999px; margin-left:8px; }
  .PASS { background:rgba(63,185,80,.15); color:var(--ok); }
  .FAIL { background:rgba(248,81,73,.15); color:var(--bad); }
  .UNKNOWN { background:rgba(210,153,34,.15); color:var(--unknown); }
  .thinking { color:var(--dim); font-style:italic; }
  form { display:flex; gap:10px; padding:14px 20px; border-top:1px solid var(--line);
         background:var(--panel); }
  textarea { flex:1; resize:none; height:52px; padding:12px 14px; border-radius:10px;
             border:1px solid var(--line); background:var(--bg); color:var(--text);
             font:inherit; outline:none; }
  textarea:focus { border-color:var(--accent); }
  button { padding:0 22px; border:0; border-radius:10px; background:var(--accent); color:#fff;
           font:inherit; font-weight:600; cursor:pointer; }
  button:disabled { opacity:.5; cursor:default; }
  .empty { color:var(--dim); text-align:center; margin-top:40px; }
</style>
</head>
<body>
<header>
  <h1>herness — комната</h1>
  <span class="status" id="status">готов</span>
</header>
<div id="chat"><div class="empty">Задайте задачу — она выполнится в изолированной комнате.</div></div>
<form id="f">
  <textarea id="q" placeholder="Например: сколько строк в NOT-CLAIMED.md? Ответь только числом."></textarea>
  <button id="send" type="submit">Отправить</button>
</form>
<script>
const chat = document.getElementById('chat');
const q = document.getElementById('q');
const send = document.getElementById('send');
const status = document.getElementById('status');

function bubble(text, cls, verdict, seconds) {
  const d = document.createElement('div');
  d.className = 'msg ' + cls;
  if (verdict) {
    const meta = document.createElement('div');
    meta.className = 'meta';
    meta.innerHTML = 'комната · ' + (seconds ? seconds + ' с' : '');
    const v = document.createElement('span');
    v.className = 'verdict ' + verdict;
    v.textContent = verdict;
    meta.appendChild(v);
    d.appendChild(meta);
  }
  const body = document.createElement('div');
  body.textContent = text;
  d.appendChild(body);
  chat.appendChild(d);
  chat.scrollTop = chat.scrollHeight;
  return d;
}

q.addEventListener('keydown', e => {
  if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); document.getElementById('f').requestSubmit(); }
});

document.getElementById('f').addEventListener('submit', async e => {
  e.preventDefault();
  const task = q.value.trim();
  if (!task) return;
  q.value = '';
  bubble(task, 'user');
  const wait = bubble('выполняю в комнате…', 'bot thinking');
  send.disabled = true;
  status.textContent = 'выполняю';
  try {
    const r = await fetch('/ask', { method:'POST', headers:{'Content-Type':'application/json'},
                                    body: JSON.stringify({ task }) });
    const data = await r.json();
    wait.remove();
    bubble(data.answer || '(пусто)', 'bot', data.verdict, data.seconds);
  } catch (err) {
    wait.remove();
    bubble('ошибка связи: ' + err, 'bot', 'UNKNOWN');
  } finally {
    send.disabled = false;
    status.textContent = 'готов';
    q.focus();
  }
});

async function loadHistory() {
  try {
    const r = await fetch('/history');
    const rows = await r.json();
    if (!rows.length) return;
    chat.innerHTML = '';
    for (const row of rows) {
      bubble(row.task, 'user');
      bubble(row.answer || '(пусто)', 'bot', row.verdict, row.seconds);
    }
  } catch (e) {}
}
loadHistory();
</script>
</body>
</html>
"""


def append_history(row: dict) -> None:
    INTAKE.mkdir(parents=True, exist_ok=True)
    with HISTORY.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(row, ensure_ascii=False) + "\n")


def make_pending_row(ident: str, task: str, asked_at: str) -> dict:
    """D-91: pending-строка появляется в history сразу при старте прогона (и видна в UI)."""
    return {
        "id": ident,
        "task": task,
        "display": task,
        "answer": "",
        "verdict": "PENDING",
        "pending": True,
        "at": asked_at,
        "asked_at": asked_at,
        "kind": "pending",
        "seconds": None,
    }


def upsert_history(row: dict) -> None:
    """D-91: атомарный upsert по id (temp + os.replace, под lock); без дубля.

    Старые строки (включая legacy без id) сохраняются как есть; при совпадении id
    строка заменяется на месте; если id не найден — дописывается в конец.
    """
    ident = str(row.get("id") or "")
    with _HISTORY_LOCK:
        INTAKE.mkdir(parents=True, exist_ok=True)
        raw_lines = HISTORY.read_text(encoding="utf-8").splitlines() if HISTORY.exists() else []
        out: list[str] = []
        replaced = False
        merged = dict(row)
        for line in raw_lines:
            if not line.strip():
                continue
            if ident and not replaced:
                try:
                    old = json.loads(line)
                except ValueError:
                    out.append(line)
                    continue
                if isinstance(old, dict) and str(old.get("id") or "") == ident:
                    if not merged.get("asked_at") and old.get("asked_at"):
                        merged["asked_at"] = old["asked_at"]
                    out.append(json.dumps(merged, ensure_ascii=False))
                    replaced = True
                    continue
            out.append(line)
        if not replaced:
            out.append(json.dumps(merged, ensure_ascii=False))
        tmp = HISTORY.with_name(f"{HISTORY.name}.tmp-{os.getpid()}-{threading.get_ident()}")
        tmp.write_text("\n".join(out) + "\n", encoding="utf-8")
        os.replace(tmp, HISTORY)


def _existing_history_ids() -> set[str]:
    if not HISTORY.exists():
        return set()
    ids: set[str] = set()
    for line in HISTORY.read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            row = json.loads(line)
        except ValueError:
            continue
        if isinstance(row, dict) and row.get("id"):
            ids.add(str(row["id"]))
    return ids


def recover_pending_intake() -> list[str]:
    """D-91: pending intake T-*.json (например, «шалом» после гибели воркера) поднять в
    history как pending-строку, без дублей; сами intake-файлы не удаляются."""
    if not INTAKE.is_dir():
        return []
    known = _existing_history_ids()
    added: list[str] = []
    for path in sorted(INTAKE.glob("T-*.json")):
        ident = path.stem
        if ident in known:
            continue
        try:
            criteria = json.loads(path.read_text(encoding="utf-8"))
            task = str(criteria.get("task") or "").strip()
            mtime = datetime.fromtimestamp(path.stat().st_mtime).isoformat(timespec="seconds")
        except (OSError, ValueError, AttributeError):
            continue
        if not task:
            continue
        row = make_pending_row(ident, task, mtime)
        row["recovered"] = True
        upsert_history(row)
        known.add(ident)
        added.append(ident)
    return added


STALE_PENDING_SEC = 300  # D-96/task-82: pending старше 5 мин без активного воркера — stale
ORPHAN_RECOVERY_ENV = "HERNESS_ORPHAN_RECOVERY"


def _orphan_recovery_enabled(cli_flag: bool = False) -> bool:
    """T-281: opt-in only; default OFF unless CLI flag or env == '1'."""
    return bool(cli_flag) or os.environ.get(ORPHAN_RECOVERY_ENV) == "1"


def run_orphan_recovery_hook(*, cli_flag: bool = False, root: Path | None = None) -> dict:
    """Opt-in startup hook: recover orphan pending intake after history upsert.

    Calls T-280 recover_orphans(apply=True), which applies its own active guard
    (live worker / young intake / fresh stream) and never calls a model.  Any
    failure is reported and swallowed so startup is not broken; default OFF.
    """
    if not _orphan_recovery_enabled(cli_flag):
        return {"enabled": False, "applied": False, "recovered": 0, "skipped": 0}
    try:
        from core.orphan_recovery import recover_orphans
        result = recover_orphans(root or ROOT, apply=True)
        result["enabled"] = True
        return result
    except Exception as exc:  # noqa: BLE001 — hook must not block the window
        print(f"orphan recovery hook failed: {type(exc).__name__}: {exc}", file=sys.stderr)
        return {"enabled": True, "applied": True, "recovered": 0,
                "error": f"{type(exc).__name__}: {exc}"}


def _pending_is_active() -> bool:
    """Есть ли свежий intake/незавершённый stream (тогда старый pending ещё может быть в работе)."""
    now = time.time()
    if INTAKE.is_dir():
        for path in INTAKE.glob("T-*.json"):
            try:
                if now - path.stat().st_mtime < STALE_PENDING_SEC:
                    return True
            except OSError:
                continue
    stream = ROOT / "runs" / "accept" / "stream.jsonl"
    if stream.exists():
        try:
            if now - stream.stat().st_mtime < 120:
                lines = stream.read_text(encoding="utf-8", errors="replace").splitlines()
                last = None
                for line in lines:
                    if line.strip():
                        try:
                            last = json.loads(line)
                        except ValueError:
                            pass
                if last and last.get("type") != "done":
                    return True
        except OSError:
            pass
    return False


def read_history(limit: int = 50) -> list[dict]:
    # D-91: pending intake поднимается в history и при /history (после рестарта/сбоя).
    try:
        recover_pending_intake()
    except OSError:
        pass
    if not HISTORY.exists():
        return []
    rows = []
    active = _pending_is_active()
    for line in HISTORY.read_text(encoding="utf-8").splitlines()[-limit:]:
        try:
            row = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(row, dict) and row.get("pending") is True and not active:
            at = row.get("at") or row.get("asked_at") or ""
            age = None
            try:
                parsed = datetime.fromisoformat(str(at).replace("Z", "+00:00"))
                if parsed.tzinfo is None:
                    parsed = parsed.astimezone()
                age = (datetime.now().astimezone() - parsed).total_seconds()
            except (ValueError, TypeError):
                age = None
            row = dict(row)
            row["stale"] = bool(age is not None and age > STALE_PENDING_SEC)
            if row["stale"]:
                row["state"] = "stale"
                row["stale_age_s"] = int(age)
            else:
                row["state"] = "pending"
        rows.append(row)
    return rows


def metrics_from_usage_payloads(payloads: list[str], tool_calls: int = 0,
                                model_replies: int = 0) -> dict:
    """Canonical metrics из usage-событий журнала (D-47/task-25).

    Суммирует usage-поля записей с metrics; неизвестное — None, не 0.
    context_* и model — последнего вызова; cache_percent — суммарный
    cache_read / billed_input учтённых вызовов.
    """
    empty = {
        "calls": 0,
        "usage": None,
        "cached_tokens": None,
        "cache_percent": None,
        "cache_hit_rate": None,
        "context_used_tokens": None,
        "context_used_pct": None,
        "context_window": None,
        "tokens_per_second": None,
        "speed_estimated": None,
        "model": None,
        "allowance": None,
        "allowance_unknown": None,
    }
    calls = 0
    usage_seen = False
    totals = {"input_tokens": 0, "output_tokens": 0, "cache_read_tokens": 0,
              "cache_write_tokens": 0, "reasoning_tokens": 0}
    known = {"cache_read": False, "cache_write": False, "reasoning": False, "total": False}
    total_sum = 0
    context_used = None
    context_pct = None
    context_window = None
    model = None
    allow_sum = 0.0
    allow_known = False
    allow_unknown = False
    last_speed = None
    last_speed_estimated = None
    for payload in payloads:
        if not payload.startswith("usage "):
            continue
        try:
            obj = json.loads(payload[len("usage "):])
        except json.JSONDecodeError:
            continue
        metrics = obj.get("metrics") if isinstance(obj, dict) else None
        if not isinstance(metrics, dict):
            continue
        calls += 1
        usage = metrics.get("usage")
        if isinstance(usage, dict):
            usage_seen = True
            totals["input_tokens"] += int(usage.get("input_tokens") or 0)
            totals["output_tokens"] += int(usage.get("output_tokens") or 0)
            if usage.get("cache_read_tokens") is not None:
                known["cache_read"] = True
                totals["cache_read_tokens"] += int(usage["cache_read_tokens"])
            if usage.get("cache_write_tokens") is not None:
                known["cache_write"] = True
                totals["cache_write_tokens"] += int(usage["cache_write_tokens"])
            if usage.get("reasoning_tokens") is not None:
                known["reasoning"] = True
                totals["reasoning_tokens"] += int(usage["reasoning_tokens"])
            if usage.get("total_tokens") is not None:
                known["total"] = True
                total_sum += int(usage["total_tokens"])
        if metrics.get("context_used_tokens") is not None:
            context_used = int(metrics["context_used_tokens"])
        if metrics.get("context_used_pct") is not None:
            context_pct = float(metrics["context_used_pct"])
        if metrics.get("context_window") is not None:
            context_window = int(metrics["context_window"])
        if isinstance(metrics.get("model"), str) and metrics["model"]:
            model = metrics["model"]
        if metrics.get("tokens_per_second") is not None:
            last_speed = float(metrics["tokens_per_second"])
            last_speed_estimated = bool(metrics.get("speed_estimated"))
        allowance = metrics.get("allowance")
        if isinstance(allowance, (int, float)) and not isinstance(allowance, bool):
            allow_sum += float(allowance)
            allow_known = True
        elif allowance is None:
            allow_unknown = True
    tool_calls = max(0, int(tool_calls or 0))
    model_replies = max(0, int(model_replies or 0))
    # T-334: a BLOCKED/safety refusal has a model/reply but neither usage nor
    # tool/call. Count that model round only when there is no usage/tool
    # accounting at all; normal/stalled rows retain the T-295 semantics.
    if calls == 0 and tool_calls == 0 and model_replies == 0:
        return empty
    usage_out = None
    cache_percent = None
    if usage_seen:
        billed = (totals["input_tokens"] + totals["cache_read_tokens"]
                  + totals["cache_write_tokens"])
        usage_out = {
            "input_tokens": totals["input_tokens"],
            "output_tokens": totals["output_tokens"],
            "total_tokens": total_sum if known["total"] else None,
            "cache_read_tokens": totals["cache_read_tokens"] if known["cache_read"] else None,
            "cache_write_tokens": totals["cache_write_tokens"] if known["cache_write"] else None,
            "reasoning_tokens": totals["reasoning_tokens"] if known["reasoning"] else None,
            "estimated": False,
            "billed_input": billed,
            "total": total_sum if known["total"] else billed + totals["output_tokens"],
        }
        if known["cache_read"] and billed > 0:
            rate = totals["cache_read_tokens"] / billed
            usage_out["cache_hit_rate"] = round(rate, 6)
            cache_percent = round(rate * 100.0, 1)
        else:
            usage_out["cache_hit_rate"] = None
    tps = last_speed
    speed_estimated = last_speed_estimated
    return {
        # BUG-026/T-295: stalled runs break after tool/call+tool/result but before
        # the post-step usage event; never report fewer than the actual tool rounds.
        "calls": max(calls, tool_calls, model_replies),
        "usage": usage_out,
        "cached_tokens": totals["cache_read_tokens"] if known["cache_read"] else None,
        "cache_percent": cache_percent,
        "cache_hit_rate": usage_out.get("cache_hit_rate") if usage_out else None,
        "context_used_tokens": context_used,
        "context_used_pct": context_pct,
        "context_window": context_window,
        "tokens_per_second": round(tps, 1) if tps is not None else None,
        "speed_estimated": speed_estimated,
        "model": model,
        "allowance": round(allow_sum, 8) if allow_known else None,
        "allowance_unknown": allow_unknown or not allow_known,
    }


def aggregate_metrics(journal: Path) -> dict:
    """Метрики прогона из usage-событий HSJ3-журнала."""
    if not journal.exists():
        return metrics_from_usage_payloads([])
    try:
        records, _tail, _problems = accept_mod.parse_journal(journal.read_bytes())
    except Exception:  # noqa: BLE001 — битый журнал не должен ронять ответ
        return metrics_from_usage_payloads([])
    payloads = [payload for kind, payload in records
                if kind == 1 and isinstance(payload, str) and payload.startswith("usage ")]
    tool_calls = sum(
        1 for kind, payload in records
        if kind == 1 and isinstance(payload, str) and payload.startswith("tool/call ")
    )
    model_replies = sum(
        1 for kind, payload in records
        if kind == 1 and isinstance(payload, str) and payload.startswith("model/reply ")
    )
    refusal_model_replies = model_replies if (not payloads and tool_calls == 0) else 0
    return metrics_from_usage_payloads(payloads, tool_calls=tool_calls,
                                       model_replies=refusal_model_replies)


def answer_from_journal(journal: Path) -> str:
    """Полный run/end (включая многострочный chat-ответ), а не только первая строка."""
    if not journal.exists():
        return ""
    try:
        records, _tail, _problems = accept_mod.parse_journal(journal.read_bytes())
    except Exception:  # noqa: BLE001 — битый журнал не должен ронять ответ
        return ""
    answers = [
        payload[len("run/end "):]
        for kind, payload in records
        if kind == 1 and isinstance(payload, str) and payload.startswith("run/end ")
    ]
    return answers[-1].strip() if answers else ""


def actions_from_journal(journal: Path) -> list[dict]:
    """D-81: свёрнутый «Действия» для истории/`done` — только метаданные, без reasoning.

    Формат tolerant для herness-ui: kind Model|Tool, title, args?, status, call?; битый
    журнал не роняет ответ (пустой список). args инструмента ≤120 символов.
    """
    if not journal.exists():
        return []
    try:
        records, _tail, _problems = accept_mod.parse_journal(journal.read_bytes())
    except Exception:  # noqa: BLE001
        return []
    model = "deepseek-v4.1-flash"
    calls = 0
    result: list[dict] = []
    pending_tool: dict | None = None
    for kind, payload in records:
        if kind != 1:
            continue
        if payload.startswith("usage "):
            try:
                data = json.loads(payload[len("usage "):])
                found = ((data.get("metrics") or {}).get("model") or "")
                if found:
                    model = found
            except (ValueError, AttributeError):
                pass
        elif payload.startswith("model/reply "):
            calls += 1
            result.append({"kind": "Model", "title": model, "status": "Done", "call": calls})
        elif payload.startswith("tool/call "):
            rest = payload[len("tool/call "):].strip()
            name, _, args = rest.partition(" ")
            args = args.strip()
            if name in ("todo_write", "ask_user"):
                pending_tool = None
                continue
            if len(args) > 120:
                args = args[:120] + "…"
            pending_tool = {"kind": "Tool", "title": name, "status": "Running"}
            if args:
                pending_tool["args"] = args
            result.append(pending_tool)
        elif payload.startswith("tool/result "):
            if pending_tool is not None:
                pending_tool["status"] = "Done" if payload[len("tool/result "):].startswith("ok") else "Failed"
                pending_tool = None
    return result


def ask_cards_from_records(records) -> list[dict]:
    """T-160: карточки вопросов и ответы из журнала → история/UI (tolerant)."""
    cards: dict[str, dict] = {}
    for kind, payload in records:
        if kind != 1 or not isinstance(payload, str):
            continue
        try:
            if payload.startswith("ask/card "):
                data = json.loads(payload[len("ask/card "):])
                if isinstance(data, dict) and data.get("card_id"):
                    cards[data["card_id"]] = dict(data)
            elif payload.startswith("ask/answer "):
                data = json.loads(payload[len("ask/answer "):])
                cid = data.get("card_id")
                if cid in cards and isinstance(data, dict):
                    cards[cid]["answers"] = data.get("answers", [])
                    cards[cid]["state"] = "skipped" if data.get("skipped") else "answered"
                    cards[cid]["answered_at"] = data.get("answered_at")
                    cards[cid]["delivery"] = data
        except (ValueError, TypeError):
            continue
    return list(cards.values())


def ask_cards_from_journal(journal: Path) -> list[dict]:
    if not journal.exists():
        return []
    try:
        records, _tail, _problems = accept_mod.parse_journal(journal.read_bytes())
    except Exception:  # noqa: BLE001
        return []
    return ask_cards_from_records(records)


def todos_from_records(records) -> list[dict]:
    """T-152: последний валидный `todo/write` журнала → проекция `todos` для чата.

    Whole-list: каждое событие заменяет список. Битый/невалидный план не ломает
    историю и не затирает последний валидный; план не является evidence.
    """
    from core.plan_state import PlanError, validate_todos

    last: list[dict] = []
    for kind, payload in records:
        if kind != 1 or not isinstance(payload, str) or not payload.startswith("todo/write "):
            continue
        try:
            data = json.loads(payload[len("todo/write "):])
            if isinstance(data, dict):
                last = validate_todos(data.get("todos"))
        except (ValueError, PlanError, TypeError):
            continue
    return last


def todos_from_journal(journal: Path) -> list[dict]:
    if not journal.exists():
        return []
    try:
        records, _tail, _problems = accept_mod.parse_journal(journal.read_bytes())
    except Exception:  # noqa: BLE001 — битый журнал не должен ронять историю
        return []
    return todos_from_records(records)


def parse_accept_status(stdout: str) -> tuple[str, dict | None]:
    """T-254: keep the verdict code separate from its structured reason.

    Accepts the new `итог: UNKNOWN` + `причина: {json}` lines and remains
    compatible with legacy `итог: UNKNOWN (description)` text.
    """
    verdict = "UNKNOWN"
    reason: dict | None = None
    legacy_detail = ""
    for line in (stdout or "").splitlines():
        stripped = line.strip()
        if stripped.startswith("итог:"):
            raw = stripped.split(":", 1)[1].strip()
            parts = raw.split(None, 1)
            if parts:
                verdict = parts[0]
                if len(parts) > 1:
                    legacy_detail = parts[1].strip()
        elif stripped.startswith("причина:"):
            raw = stripped.split(":", 1)[1].strip()
            try:
                parsed = json.loads(raw)
                if isinstance(parsed, dict):
                    reason = parsed
            except (ValueError, TypeError):
                pass
    if reason is None and legacy_detail:
        reason = {"code": verdict, "stage": "accept", "detail": legacy_detail}
    return verdict, reason


DELIVERY_FAILURE_TEXT = (
    "Не удалось доставить результат прогона в интерфейс. Проверьте соединение и "
    "повторите попытку; подробности — в «Деталях»."
)
FINALIZATION_FAILURE_CODE = "FINALIZATION_FAILURE"


def _read_finalization(root: Path | None = None, run_id: str = "",
                       since: float | None = None) -> dict | None:
    """Read fresh structured <root>/runs/accept/finalization.json (tolerant)."""
    path = (root or ROOT) / "runs" / "accept" / "finalization.json"
    try:
        if since is not None and path.stat().st_mtime + 2.0 < since:
            return None
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(data, dict):
        return None
    if run_id and data.get("run") and data.get("run") != run_id:
        return None
    return data


def inspect_finalization(root: Path | None, run_id: str, since: float | None,
                         returncode: int | None, stdout: str,
                         verdict_hint: str = "") -> dict:
    """T-274: map structured finalization / exit7 to display-safe UI fields.

    finalization.json is authoritative when it has delivery.ok. Missing or
    corrupt file falls back to exit7 or FINALIZATION_FAILURE in stdout reason.
    Telemetry-only failure (delivery.ok=true, telemetry.ok=false) is NOT a
    delivery failure and never produces a delivery-error diagnostic/message.
    """
    data = _read_finalization(root, run_id, since)
    _parsed_verdict, stdout_reason = parse_accept_status(stdout or "")
    reason = stdout_reason if isinstance(stdout_reason, dict) else {}
    result = {
        "delivery_failed": False,
        "telemetry_failed": False,
        "recovered": False,
        "verdict": None,
        "source": "",
        "diagnostic": None,
    }
    if data is not None:
        ev = data.get("execution") if isinstance(data.get("execution"), dict) else {}
        v = data.get("verdict") or ev.get("verdict")
        if isinstance(v, str) and v.strip():
            result["verdict"] = v.strip()
        delivery = data.get("delivery") if isinstance(data.get("delivery"), dict) else {}
        telemetry = data.get("telemetry") if isinstance(data.get("telemetry"), dict) else {}
        if isinstance(telemetry.get("ok"), bool):
            result["telemetry_failed"] = telemetry.get("ok") is False
        if isinstance(delivery.get("ok"), bool):
            result["source"] = "finalization.json"
            result["recovered"] = delivery.get("recovered") is True
            result["delivery_failed"] = delivery.get("ok") is False
            if result["delivery_failed"]:
                effective = verdict_hint.strip() or result["verdict"] or "—"
                status = str(delivery.get("status") or "failed")
                err = str(delivery.get("error") or "").replace("\n", " ").replace("\r", " ")[:300]
                diag = (
                    f"Доставка ответа не подтверждена: {FINALIZATION_FAILURE_CODE} "
                    f"(exit={returncode if returncode is not None else '?'}; источник: finalization.json; "
                    f"delivery={status}; recovered={'true' if result['recovered'] else 'false'}). "
                    f"Исходный вердикт сохранён: {effective}."
                )
                if err:
                    diag += f" Ошибка доставки: {err}"
                result["diagnostic"] = diag
            return result
    # No valid structured delivery.ok: fallback to explicit exit7 / reason code.
    code = reason.get("code") if isinstance(reason, dict) else ""
    if returncode == 7 or code == FINALIZATION_FAILURE_CODE:
        result["delivery_failed"] = True
        result["source"] = "stdout_reason" if code == FINALIZATION_FAILURE_CODE else "exit_code"
        effective = verdict_hint.strip() or result["verdict"] or "—"
        result["diagnostic"] = (
            f"Доставка ответа не подтверждена: {FINALIZATION_FAILURE_CODE} "
            f"(exit={returncode if returncode is not None else '?'}; источник: {result['source']}; "
            "finalization.json отсутствует, повреждён или не содержит delivery.ok). "
            f"Исходный вердикт сохранён: {effective}."
        )
    return result


def run_task(task: str, timeout: int = 420, enqueued_at: float | None = None,
             reasoning_effort: str = "", trace_id: str = "") -> dict:
    """Задача в очередь, прогон в комнате, ответ обратно."""
    if enqueued_at is None:
        enqueued_at = time.time()
    trace_id = trace_id or uuid.uuid4().hex

    def _emit(event: str, msg: str, outcome: str = "ok", duration_ms: float | None = None,
              error_code: str | None = None, run_id: str | None = None) -> None:
        try:
            from bin import herness_logs as _logs  # noqa: PLC0415
            _logs.emit(component="room", kind="run", event=event, msg=msg, trace_id=trace_id,
                       run_id=run_id, cell_id=os.environ.get("HERNESS_CELL", "herness"),
                       duration_ms=duration_ms, outcome=outcome, error_code=error_code,
                       boundary="local", start_indexer=False)
        except Exception:  # noqa: BLE001
            pass
    INTAKE.mkdir(parents=True, exist_ok=True)
    DONE.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%dT%H%M%S")
    # D-91: уникальный id (имя intake); pending-строка пишется ДО запуска прогона.
    name = f"T-{stamp}-{uuid.uuid4().hex[:8]}"
    asked_at = datetime.now().isoformat(timespec="seconds")
    # D-69: классификатора-ворот нет. Любое сообщение идёт агенту одним путём; модель сама
    # решает, нужны ли инструменты. Прямой ответ без tool/call принимается как direct
    # (allow_direct), а после инструментов — как раньше с claim/anchored.
    criteria = {
        "task": task,
        "require_status": "done",
        "allow_direct": True,
        "max_steps": 24,
        "max_allowance": 0.1,
        "must_not_call": ["write"],
        "tools": ["search", "list", "read"],
    }
    path = INTAKE / f"{name}.json"
    path.write_text(json.dumps(criteria, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    # D-91/BUG-018: сообщение видно в /history и после закрытия окна/гибели процесса.
    upsert_history(make_pending_row(name, task, asked_at))

    started = time.time()
    child_env = os.environ.copy()
    child_env["HERNESS_ENQUEUED_AT"] = str(enqueued_at)
    child_env["HERNESS_TRACE_ID"] = trace_id
    child_env["HERNESS_RUN_ID"] = name
    child_env["HERNESS_CELL"] = os.environ.get("HERNESS_CELL", "herness")
    # D-56 speed: реальный интерпретатор вместо WindowsApps-шима; accept-run
    # использует его для быстрых Python-вызовов тёплого пути.
    child_env["HERNESS_PYTHON"] = sys.executable
    if _warm_preflight_ok():
        child_env["HERNESS_WARM_PREFLIGHT_OK"] = "1"
    else:
        child_env.pop("HERNESS_WARM_PREFLIGHT_OK", None)
    if reasoning_effort:
        child_env["HS_REASONING_EFFORT"] = reasoning_effort
    _emit("ui.ask.queued", "ask queued", run_id=name)
    _emit("worker.job.start", "worker started", run_id=name)
    _emit("room.run.start", "room run start", run_id=name)
    proc = subprocess.run(
        ["pwsh", "-NoProfile", "-File", str(ROOT / "core-rs" / "accept-run.ps1"),
         "-Mode", "loop-bridge", "-Kernel", "vmlinuz-own-hardened2", "-Net",
         "-TimeoutSec", str(timeout), "-Criteria", str(path.relative_to(ROOT)), "-Task", task],
        capture_output=True, text=True, encoding="utf-8", errors="replace", cwd=str(ROOT),
        env=child_env,
    )
    _emit("room.run.end", "room run end",
          outcome="ok" if proc.returncode == 0 else "error",
          duration_ms=float((time.time() - started) * 1000), run_id=name)
    verdict, verdict_reason = parse_accept_status(proc.stdout or "")
    finalization = inspect_finalization(
        ROOT, name, started, proc.returncode, proc.stdout or "",
        "" if verdict == "UNKNOWN" else verdict,
    )
    if verdict == "UNKNOWN" and finalization.get("verdict"):
        verdict = str(finalization["verdict"])
    answer = ""
    if verdict == "UNKNOWN" and proc.returncode != 0:
        # BUG-015: ранний отказ accept-run (например, комната не совпала с манифестом)
        # без разобранной строки «итог:» — это FAIL, а не UNKNOWN; причина — в stdout.
        verdict = "FAIL"
    elif verdict == "UNKNOWN" and proc.returncode == 0:
        verdict = "PASS"
    delivery_failed = bool(finalization.get("delivery_failed"))

    # Ответ агента лежит в журнале событием run/end: accept-run печатает вердикт,
    # но не текст ответа. Читаем журнал, иначе в чате будет пусто при PASS.
    # BUG-015: журнал от прошлой задачи (старше начала прогона) не подставляем.
    journal = ROOT / "runs" / "accept" / "journal.bin"
    metrics = metrics_from_usage_payloads([])
    fresh_journal = journal.exists() and journal.stat().st_mtime >= started - 0.5
    actions: list[dict] = []
    todos: list[dict] = []
    ask_cards: list[dict] = []
    if fresh_journal:
        answer = answer_from_journal(journal)
        actions = actions_from_journal(journal)
        todos = todos_from_journal(journal)
        ask_cards = ask_cards_from_journal(journal)
        if not answer:
            raw = journal.read_bytes().decode("utf-8", errors="replace")
            found = re.search(r"run/end ([^\x00\x06\n]+)", raw)
            if found:
                answer = found.group(1).strip()
        # D-47/task-25: canonical usage/cache/context из usage-событий журнала.
        metrics = aggregate_metrics(journal)
    seconds = round(time.time() - started, 1)
    structured = user_message_mod.structured_result(journal if fresh_journal else None)
    verdict, verdict_reason = answer_finalization_mod.finalize_verdict(
        answer, verdict, verdict_reason,
    )
    _emit("ui.ask.finish", "ask finish",
          outcome="ok" if verdict == "PASS" and not delivery_failed else "error",
          duration_ms=float((time.time() - enqueued_at) * 1000), run_id=name)
    blocked_detail = user_message_mod.model_blocked_detail(journal if fresh_journal else None)
    if blocked_detail:
        shown = user_message_mod.human_message(answer, verdict, False, structured, blocked_detail)
    else:
        shown = user_message_mod.human_message(answer, verdict, False, structured)
    message, kind = shown
    diagnostic = finalization.get("diagnostic") if delivery_failed else None
    if delivery_failed:
        message = DELIVERY_FAILURE_TEXT
        kind = "delivery-failed"
        if not verdict_reason:
            verdict_reason = {"code": FINALIZATION_FAILURE_CODE, "stage": "delivery", "retry": False}
    else:
        try:
            user_message_mod.write(journal if fresh_journal else None, verdict, False)
        except OSError:
            pass

    (DONE / path.name).write_text(
        json.dumps({**criteria, "verdict": verdict, "answer": answer, "metrics": metrics,
                    "verdict_reason": verdict_reason,
                    "user_message": message, "display_answer": message, "kind": kind,
                    "reason": structured.get("reason", ""), "evidence": structured,
                    "diagnostic": diagnostic, "delivery_failed": delivery_failed,
                    "actions": actions, "todos": todos, "ask_cards": ask_cards},
                   ensure_ascii=False, indent=1) + "\n",
        encoding="utf-8")

    row = {"id": name, "task": task, "display": message, "answer": answer,
           "user_message": message, "display_answer": message, "kind": kind,
           "reason": structured.get("reason", ""), "evidence": structured,
           "diagnostic": diagnostic, "delivery_failed": delivery_failed,
           "verdict": verdict, "verdict_reason": verdict_reason,
           "pending": False, "seconds": seconds, "at": asked_at,
           "asked_at": asked_at, "metrics": metrics,
           "usage": metrics.get("usage"), "cached_tokens": metrics.get("cached_tokens"),
           "cache_percent": metrics.get("cache_percent"), "actions": actions, "todos": todos, "ask_cards": ask_cards}
    # D-91: атомарно заменяем pending-строку финальной (без дубля); если финальная
    # запись не удалась — pending и intake остаются для восстановления, не теряем ответ.
    try:
        upsert_history(row)
        path.unlink(missing_ok=True)
    except OSError as exc:  # noqa: BLE001 — история не должна ронять выдачу ответа
        print(f"room_ui: history upsert failed: {exc}", file=sys.stderr)
    return row


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args) -> None:  # noqa: D401 — тишина в консоли
        return

    def _send(self, code: int, body: bytes, ctype: str) -> None:
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:  # noqa: N802
        if self.path in ("/", "/index.html"):
            self._send(200, PAGE.encode("utf-8"), "text/html; charset=utf-8")
        elif self.path == "/history":
            self._send(200, json.dumps(read_history(), ensure_ascii=False).encode("utf-8"),
                       "application/json; charset=utf-8")
        else:
            self._send(404, b"not found", "text/plain")

    def do_POST(self) -> None:  # noqa: N802
        if self.path != "/ask":
            self._send(404, b"not found", "text/plain")
            return
        length = int(self.headers.get("Content-Length", "0"))
        raw = self.rfile.read(length).decode("utf-8", "replace")
        try:
            task = json.loads(raw).get("task", "").strip()
        except json.JSONDecodeError:
            task = ""
        if not task:
            self._send(400, json.dumps({"error": "пустая задача"}).encode("utf-8"),
                       "application/json; charset=utf-8")
            return
        try:
            parsed = json.loads(raw)
            effort = str((parsed or {}).get("reasoning_effort") or "").strip().lower()
        except (ValueError, AttributeError):
            effort = ""
        if effort not in ("low", "medium", "high"):
            effort = ""
        import time as _time  # noqa: PLC0415
        enqueued = _time.time()
        row = run_task(task, enqueued_at=enqueued, reasoning_effort=effort)
        self._send(200, json.dumps(row, ensure_ascii=False).encode("utf-8"),
                   "application/json; charset=utf-8")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="окно с чатом для реальных задач")
    parser.add_argument("--port", type=int, default=8791)
    parser.add_argument("--orphan-recovery", action="store_true",
                        help="T-281 opt-in: recover dead-worker orphan at startup (also HERNESS_ORPHAN_RECOVERY=1); default OFF")
    args = parser.parse_args(argv if argv is not None else sys.argv[1:])
    # D-67: тёплый QEMU+hs-core поднимается ДО первого запроса (prestart), не лениво.
    if os.environ.get("HERNESS_WARM_PRESTART", "1") != "0" and os.environ.get("HS_COLD") != "1":
        try:
            from bin import warm_room
            ping = warm_room.ensure_daemon()
            if ping:
                print(f"тёплая комната: ready (boot {ping.get('boot_ms')} мс, "
                      f"daemon {ping.get('daemon_pid')})")
                # T-175: warm QEMU touch acc.img mtime; do the existing preflight
                # verification here (after prestart, before serving) so first ask
                # does not pay a duplicate ~1.1s WSL loop-mount. If check fails,
                # accept-run still enforces its own preflight.
                _refresh_room_stamp_after_prestart()
            else:
                print("тёплая комната: prestart не удался — будет честный холодный fallback")
        except Exception as exc:  # noqa: BLE001 — prestart не должен мешать окну
            print(f"тёплая комната: prestart не удался ({type(exc).__name__}) — fallback")
    # D-91: pending intake (например, «шалом») поднимаем в history при старте.
    try:
        recovered = recover_pending_intake()
        if recovered:
            print(f"pending intake восстановлены в истории: {', '.join(recovered)}")
    except OSError as exc:
        print(f"pending intake recovery failed: {exc}", file=sys.stderr)
    # T-281: opt-in orphan recovery only AFTER pending history upsert and BEFORE
    # creating/serving the HTTP server. Default off; failures never block startup.
    recovery = run_orphan_recovery_hook(cli_flag=args.orphan_recovery)
    if recovery.get("enabled"):
        print(f"orphan recovery: recovered={len(recovery.get('recovered') or [])}, "
              f"skipped={len(recovery.get('skipped') or [])}")
    server = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    print(f"окно: http://127.0.0.1:{args.port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nостановлено")
    return 0


def _room_stamp_fresh() -> bool:
    stamp = ROOT / "runs" / "accept" / "room-check.ok"
    try:
        stamp_mtime = stamp.stat().st_mtime
    except OSError:
        return False
    for source in ("core-rs/acc.img", "README.md", "lab/room.json", "docs"):
        path = ROOT / source
        if not path.exists():
            continue
        if path.is_file():
            if path.stat().st_mtime > stamp_mtime:
                return False
        else:
            for item in path.rglob("*"):
                if item.is_file() and item.stat().st_mtime > stamp_mtime:
                    return False
    return True


def _warm_preflight_ok() -> bool:
    """T-185: room_ui verifies the stamp in-process immediately before spawn;
    accept-run may skip its duplicate freshness subprocess only on this token."""
    if os.environ.get("HERNESS_WARM_PRESTART", "1") == "0" or os.environ.get("HS_COLD") == "1":
        return False
    try:
        from bin import build_room
        return bool(build_room.stamp_fresh())
    except Exception:  # noqa: BLE001 — no token on any doubt; accept-run keeps its preflight
        return False


def _refresh_room_stamp_after_prestart() -> None:
    if _room_stamp_fresh():
        return
    try:
        import subprocess

        env = os.environ.copy()
        runtime = os.environ.get("HERNESS_RUNTIME_ROOT", "")
        if not runtime:
            import shutil
            cmd = shutil.which("python.cmd")
            if cmd:
                runtime = str(Path(cmd).parent)
        runtime_path = Path(runtime) if runtime else None
        if runtime_path and runtime_path.is_dir():
            env["PATH"] = str(runtime_path) + os.pathsep + env.get("PATH", "")
            env["PYTHONPATH"] = str(runtime_path) + (
                os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else ""
            )
        proc = subprocess.run(
            [sys.executable, str(ROOT / "bin" / "build_room.py"), "--check"],
            cwd=str(ROOT), capture_output=True, text=True, encoding="utf-8",
            errors="replace", timeout=90, env=env,
        )
        if proc.returncode == 0:
            print("prestart preflight: образ проверен, штамп обновлён")
        else:
            print(f"prestart preflight: build_room --check rc={proc.returncode} — первый ask проверит снова")
    except Exception as exc:  # noqa: BLE001 — preflight не должен мешать окну
        print(f"prestart preflight не выполнен ({type(exc).__name__}): первый ask проверит снова")


if __name__ == "__main__":
    sys.exit(main())
