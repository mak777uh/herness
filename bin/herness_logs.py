"""herness_logs — herness.event.v1 + spool JSONL/zstd + SQLite WAL/FTS5 (D-96/task-83).

Первая вертикаль: строгая схема/редакция (allowlist, canary-safe), JSONL-спул по
producer, zstd-сегменты (по возможности), горячий SQLite-индекс с FTS5, CLI
tail/search/stats/why_slow, авто-старт фонового индексатора, rotation/rebuild.

Границы: телеметрия НЕ доказательство (HSJ не меняется), history.jsonl — состояние
продукта (не лог), тел/CoT/ключей здесь нет. Неизвестное — null, не 0.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import threading
import time
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

SCHEMA = "herness.event.v1"
REDACTION_POLICY = "herness.redact.v1"

COMPONENTS = {"ui", "worker", "warm", "room", "bridge", "provider", "tool", "host", "logd"}
KINDS = {"ui", "worker", "warm", "run", "provider", "tool", "bridge", "policy", "system", "logs"}
SEVERITIES = {"debug", "info", "warn", "error", "fatal"}
OUTCOMES = {"ok", "error", "timeout", "cancelled", "unknown"}
BOUNDARIES = {
    "ui->worker", "worker->host", "host->qemu", "room->bridge", "bridge->provider",
    "provider->bridge", "room->tool", "host->disk", "local", "worker->room",
}
ERROR_CODES = {
    "WARM_BOOT_TIMEOUT", "WARM_COLD_FALLBACK", "ACCEPT_PREFLIGHT_FAILED",
    "ROOM_MANIFEST_MISMATCH", "BRIDGE_HTTP_TIMEOUT", "BRIDGE_HTTP_FORBIDDEN_HEADER",
    "PROVIDER_HTTP_4XX", "PROVIDER_HTTP_5XX", "PROVIDER_429", "PROVIDER_TIMEOUT",
    "BUDGET_EXHAUSTED", "UI_SEND_FAILED", "UI_RENDER_STALL", "UI_RESULT_LOST",
    "LOG_SCHEMA_INVALID", "LOG_REDACTION_DROP", "LOG_INDEX_LAG", "LOG_DISK_LOW",
    "ACCEPT_TIMEOUT", "RUN_UNKNOWN", "EVENT_INVALID",
}
# Статические msg-шаблоны: только они; пользовательский текст сюда не попадает.
STATIC_MSGS = {
    "ui send attempt", "ui send failed", "ask queued", "worker job start",
    "worker started", "ask first response", "result received", "result rendered",
    "ask finish", "focus lost", "focus restored", "warm ensure", "warm boot",
    "warm ping", "warm fallback", "warm idle stop", "preflight check",
    "run finished", "run started", "provider request finished",
    "bridge request finished", "event dropped", "logs indexer lag",
    "ask queued at room", "room run start", "room run end", "worker result",
}
ALLOWED_ATTR_KEYS = {
    "provider", "model", "http_status", "usage", "ttft_ms", "gen_ms",
    "speed_estimated", "requested_reasoning_effort", "effective_reasoning_effort",
    "boot_ms", "idle_sec", "exit_code", "preflight_ms", "queue_ms", "warm_ms",
    "provider_ms", "room_ms", "first_feedback_ms", "output_tokens",
    "reasoning_tokens", "visible_output_tokens", "cache_read_tokens",
    "cache_write_tokens", "input_tokens", "total_ms", "retry", "enqueue_ms",
    "worker_ms", "reasoning_effort", "status", "verdict", "parallel",
    "llm_calls", "manifest_problems", "stale", "kind",
}
USAGE_KEYS = {
    "input_tokens", "output_tokens", "total_tokens", "reasoning_tokens",
    "cache_read_tokens", "cache_write_tokens", "visible_output_tokens",
}
FORBIDDEN_KEYS = {
    "prompt", "answer", "display", "display_answer", "messages", "message", "body",
    "reasoning", "reasoning_content", "analysis", "thinking", "chain_of_thought",
    "cot", "content", "text", "query", "task_text", "stdout", "stderr", "stack",
    "stacktrace", "exception", "authorization", "cookie", "set-cookie", "token",
    "secret", "password", "passwd", "api_key", "apikey", "key", "env", "environ",
    "headers", "request", "response", "reply", "history", "user_message",
}
SAFE_STR_RE = re.compile(r"^[A-Za-z0-9_.:/+@=-]{0,64}$")
HEX32_RE = re.compile(r"^[0-9a-f]{32}$")
HEX16_RE = re.compile(r"^[0-9a-f]{16}$")
TIME_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{1,6})?Z$")
EVENT_RE = re.compile(r"^[a-z][a-z0-9_]*(?:\.[a-z0-9_]+)*$")
TASK_RE = re.compile(r"^[A-Za-z0-9_.:-]{1,84}$")
PRODUCER_RE = re.compile(r"^[A-Za-z0-9_.:-]+$")


def log_root() -> Path:
    env = os.environ.get("HERNESS_LOG_DIR") or os.environ.get("HERNESS_LOGS_DIR")
    if env:
        return Path(env)
    if os.name == "nt":
        base = Path(os.environ.get("LOCALAPPDATA") or Path.home() / "AppData" / "Local")
    else:
        base = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local" / "share")
    return base / "herness" / "logs" / "v1"


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"


def parse_ts(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


_BOOT_ID = uuid.uuid4().hex[:8]
_PROC_PRODUCERS: dict[str, str] = {}
_PROC_SEQ: dict[str, int] = {}
_PROC_LOCK = threading.Lock()


def _producer_id(component: str) -> str:
    key = component
    with _PROC_LOCK:
        if key not in _PROC_PRODUCERS:
            _PROC_PRODUCERS[key] = f"{component}:{os.getpid()}:{_BOOT_ID}"
        return _PROC_PRODUCERS[key]


def _next_seq(component: str) -> int:
    with _PROC_LOCK:
        _PROC_SEQ[component] = _PROC_SEQ.get(component, 0) + 1
        return _PROC_SEQ[component]


def _drop(root: Path, component: str, event: str, code: str) -> None:
    """Безопасный счётчик отброшенных событий: без содержимого/имён полей."""
    try:
        day = datetime.now(timezone.utc).strftime("%Y/%m/%d")
        path = root / "spool" / day / "_drops.jsonl"
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps({"ts": utc_now(), "component": component,
                                     "event": event, "code": code},
                                    ensure_ascii=False) + "\n")
            handle.flush()
    except OSError:
        pass


def validate_event(event: dict) -> list[str]:
    """Строгий allowlist-валидатор herness.event.v1. Возвращает список проблем."""
    problems: list[str] = []
    if not isinstance(event, dict):
        return ["event: не объект"]
    required = {
        "schema", "event_id", "ts", "seq", "producer_id", "trace_id", "span_id",
        "parent_span_id", "component", "kind", "severity", "cell_id", "session_id",
        "run_id", "task", "event", "msg", "duration_ms", "outcome", "error_code",
        "boundary", "args_digest", "attrs", "refs", "redaction",
    }
    allowed_top = required
    extra = set(event) - allowed_top
    missing = required - set(event)
    if extra:
        problems.append(f"лишние поля: {sorted(extra)}")
    if missing:
        problems.append(f"нет полей: {sorted(missing)}")
    if event.get("schema") != SCHEMA:
        problems.append("schema")
    eid = event.get("event_id")
    if not isinstance(eid, str) or not re.fullmatch(r"[0-9a-f]{16,64}", eid):
        problems.append("event_id")
    ts = event.get("ts")
    if not isinstance(ts, str) or not TIME_RE.match(ts):
        problems.append("ts (нужен UTC ...Z)")
    seq = event.get("seq")
    if not isinstance(seq, int) or isinstance(seq, bool) or seq < 0:
        problems.append("seq")
    producer = event.get("producer_id")
    if not isinstance(producer, str) or not PRODUCER_RE.match(producer) or len(producer) > 96:
        problems.append("producer_id")
    if not isinstance(event.get("trace_id"), str) or not HEX32_RE.match(event["trace_id"]):
        problems.append("trace_id (32 hex)")
    if not isinstance(event.get("span_id"), str) or not HEX16_RE.match(event["span_id"]):
        problems.append("span_id (16 hex)")
    parent = event.get("parent_span_id")
    if parent is not None and (not isinstance(parent, str) or not HEX16_RE.match(parent)):
        problems.append("parent_span_id (16 hex|null)")
    if event.get("component") not in COMPONENTS:
        problems.append("component")
    if event.get("kind") not in KINDS:
        problems.append("kind")
    if event.get("severity") not in SEVERITIES:
        problems.append("severity")
    cell = event.get("cell_id")
    if not isinstance(cell, str) or not re.fullmatch(r"[A-Za-z0-9_.-]{1,32}", cell):
        problems.append("cell_id")
    for field in ("session_id", "run_id"):
        val = event.get(field)
        if val is not None and (not isinstance(val, str) or not SAFE_STR_RE.match(val)):
            problems.append(field)
    task = event.get("task")
    if not isinstance(task, str) or not TASK_RE.match(task):
        problems.append("task (opaque id, не текст)")
    ev = event.get("event")
    if not isinstance(ev, str) or not EVENT_RE.match(ev) or len(ev) > 96:
        problems.append("event")
    msg = event.get("msg")
    if msg is not None and (not isinstance(msg, str) or msg not in STATIC_MSGS):
        problems.append("msg (только статический шаблон)")
    dur = event.get("duration_ms")
    if dur is not None and (not isinstance(dur, (int, float)) or isinstance(dur, bool) or dur < 0):
        problems.append("duration_ms")
    if event.get("outcome") not in OUTCOMES:
        problems.append("outcome")
    code = event.get("error_code")
    if code is not None and code not in ERROR_CODES:
        problems.append("error_code")
    if event.get("boundary") not in BOUNDARIES:
        problems.append("boundary")
    digest = event.get("args_digest")
    if not isinstance(digest, str) or not re.fullmatch(r"sha256:[0-9a-f]{64}", digest):
        problems.append("args_digest")
    attrs = event.get("attrs")
    if not isinstance(attrs, dict):
        problems.append("attrs")
    else:
        problems.extend(_validate_attrs(attrs, depth=0))
    refs = event.get("refs")
    if not isinstance(refs, list) or len(refs) > 8:
        problems.append("refs")
    else:
        for ref in refs:
            if not isinstance(ref, dict) or not isinstance(ref.get("kind"), str):
                problems.append("refs[]")
                break
            if ref["kind"] == "hsj":
                if not (isinstance(ref.get("run_id"), str) and isinstance(ref.get("seq"), int)):
                    problems.append("refs.hsj")
            elif ref["kind"] == "history":
                if not isinstance(ref.get("id"), str):
                    problems.append("refs.history")
            elif ref["kind"] == "blob":
                if not (isinstance(ref.get("sha256"), str) and isinstance(ref.get("bytes"), int)):
                    problems.append("refs.blob")
            else:
                problems.append("refs.kind")
                break
    red = event.get("redaction")
    if red != {"policy": REDACTION_POLICY, "class": "metadata"}:
        problems.append("redaction")
    try:
        size = len(json.dumps(event, ensure_ascii=False, separators=(",", ":")).encode("utf-8"))
        if size > 2048:
            problems.append(f"размер {size} > 2048")
    except (TypeError, ValueError):
        problems.append("json")
    return problems


def _validate_value(value, depth: int) -> list[str]:
    if depth > 2:
        return ["attrs: глубина >2"]
    if value is None or isinstance(value, bool):
        return []
    if isinstance(value, (int, float)):
        return []
    if isinstance(value, str):
        return [] if SAFE_STR_RE.match(value) and len(value) <= 64 else ["attrs: строка не по allowlist"]
    if isinstance(value, list):
        if len(value) > 8 or any(isinstance(v, (dict, list)) for v in value):
            return ["attrs: массив"]
        return []
    if isinstance(value, dict):
        out: list[str] = []
        for key, val in value.items():
            if key in FORBIDDEN_KEYS:
                out.append(f"attrs: запрещённое поле {key}")
                continue
            if depth == 0 and key == "usage":
                if not isinstance(val, dict):
                    out.append("attrs.usage")
                    continue
                for ukey, uval in val.items():
                    if ukey not in USAGE_KEYS:
                        out.append(f"attrs.usage.{ukey}: не allowlist")
                    elif uval is not None and (not isinstance(uval, (int, float)) or isinstance(uval, bool)):
                        out.append(f"attrs.usage.{ukey}: не число")
                continue
            if key not in ALLOWED_ATTR_KEYS:
                out.append(f"attrs.{key}: не allowlist")
                continue
            out.extend(_validate_value(val, depth + 1))
        return out
    return ["attrs: тип"]


def _validate_attrs(attrs: dict, depth: int = 0) -> list[str]:
    return _validate_value(attrs, depth)


def _args_digest(attrs: dict) -> str:
    canon = json.dumps(attrs, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return "sha256:" + hashlib.sha256(canon.encode("utf-8")).hexdigest()


def build_event(
    *,
    component: str,
    kind: str,
    event: str,
    msg: str | None = None,
    trace_id: str | None = None,
    span_id: str | None = None,
    parent_span_id: str | None = None,
    cell_id: str | None = None,
    session_id: str | None = None,
    run_id: str | None = None,
    task: str | None = None,
    duration_ms: float | None = None,
    outcome: str = "ok",
    error_code: str | None = None,
    boundary: str = "local",
    severity: str = "info",
    attrs: dict | None = None,
    refs: list | None = None,
) -> dict:
    trace = (trace_id or os.environ.get("HERNESS_TRACE_ID") or uuid.uuid4().hex).lower()
    span = (span_id or uuid.uuid4().hex[:16]).lower()
    producer = _producer_id(component)
    attrs = attrs or {}
    run_val = run_id or os.environ.get("HERNESS_RUN_ID") or None
    task_val = task or ("run:" + run_val if run_val else "adhoc")
    return {
        "schema": SCHEMA,
        "event_id": uuid.uuid4().hex,
        "ts": utc_now(),
        "seq": _next_seq(component),
        "producer_id": producer,
        "trace_id": trace,
        "span_id": span,
        "parent_span_id": parent_span_id,
        "component": component,
        "kind": kind,
        "severity": severity,
        "cell_id": cell_id or os.environ.get("HERNESS_CELL") or "herness",
        "session_id": session_id or os.environ.get("HERNESS_SESSION_ID") or None,
        "run_id": run_val,
        "task": task_val,
        "event": event,
        "msg": msg,
        "duration_ms": duration_ms,
        "outcome": outcome,
        "error_code": error_code,
        "boundary": boundary,
        "args_digest": _args_digest(attrs),
        "attrs": attrs,
        "refs": refs or [],
        "redaction": {"policy": REDACTION_POLICY, "class": "metadata"},
    }


def emit(
    *,
    component: str,
    kind: str,
    event: str,
    msg: str | None = None,
    root: Path | None = None,
    start_indexer: bool = True,
    **fields,
) -> dict | None:
    """Собрать, провалидировать и записать событие; при ошибке — drop-счётчик."""
    root = root or log_root()
    probe = fields.pop("probe", None)
    try:
        row = build_event(component=component, kind=kind, event=event, msg=msg, **fields)
    except Exception:  # noqa: BLE001
        _drop(root, component, event, "EVENT_INVALID")
        return None
    if probe is not None:
        # Канареечный зонд: запрещённые данные должны отвергаться валидатором.
        attrs = dict(row.get("attrs") or {})
        for key, value in probe.items():
            attrs[key] = value
        row["attrs"] = attrs
        row["args_digest"] = _args_digest(attrs)
    problems = validate_event(row)
    if problems:
        if os.environ.get("HERNESS_LOGS_DEBUG") == "1":
            print("herness_logs drop: " + "; ".join(problems), file=sys.stderr)
        _drop(root, component, event, "LOG_REDACTION_DROP" if any("запрещ" in p for p in problems)
              else "LOG_SCHEMA_INVALID")
        return None
    day = datetime.now(timezone.utc).strftime("%Y/%m/%d")
    safe_producer = re.sub(r"[^A-Za-z0-9_.-]", "_", row["producer_id"])
    path = root / "spool" / day / f"{safe_producer}.jsonl"
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n")
            handle.flush()
    except OSError:
        return None
    if start_indexer and os.environ.get("HERNESS_LOGS_NO_DAEMON") != "1":
        ensure_indexer(root)
    return row


# ------------------------------------------------------------------ storage/index

DB_SCHEMA = """
PRAGMA journal_mode=WAL;
PRAGMA synchronous=NORMAL;
PRAGMA busy_timeout=5000;

CREATE TABLE IF NOT EXISTS events (
  id INTEGER PRIMARY KEY,
  event_id TEXT NOT NULL UNIQUE,
  ts TEXT NOT NULL, trace_id TEXT NOT NULL, span_id TEXT NOT NULL,
  parent_span_id TEXT, component TEXT NOT NULL, kind TEXT NOT NULL,
  severity TEXT NOT NULL, cell_id TEXT NOT NULL, session_id TEXT, run_id TEXT,
  task TEXT, event TEXT NOT NULL, msg TEXT, duration_ms REAL,
  outcome TEXT NOT NULL, error_code TEXT, boundary TEXT,
  args_digest TEXT NOT NULL,
  provider TEXT, model TEXT, http_status INTEGER,
  input_tokens INTEGER, output_tokens INTEGER, reasoning_tokens INTEGER,
  visible_output_tokens INTEGER, cache_read_tokens INTEGER,
  ttft_ms REAL, gen_ms REAL, speed_estimated INTEGER,
  attrs_json TEXT, refs_json TEXT
);
CREATE INDEX IF NOT EXISTS idx_events_ts ON events(ts);
CREATE INDEX IF NOT EXISTS idx_events_trace ON events(trace_id);
CREATE INDEX IF NOT EXISTS idx_events_run ON events(run_id);
CREATE INDEX IF NOT EXISTS idx_events_severity_ts ON events(severity, ts);
CREATE INDEX IF NOT EXISTS idx_events_event_ts ON events(event, ts);
CREATE INDEX IF NOT EXISTS idx_events_component_ts ON events(component, ts);
CREATE INDEX IF NOT EXISTS idx_events_error_ts ON events(error_code, ts);

CREATE VIRTUAL TABLE IF NOT EXISTS events_fts USING fts5(
  event, error_code, component, msg,
  content='events', content_rowid='id', tokenize='unicode61'
);
CREATE TRIGGER IF NOT EXISTS events_ai AFTER INSERT ON events BEGIN
  INSERT INTO events_fts(rowid, event, error_code, component, msg)
  VALUES (new.id, new.event, new.error_code, new.component, new.msg);
END;
CREATE TRIGGER IF NOT EXISTS events_ad AFTER DELETE ON events BEGIN
  INSERT INTO events_fts(events_fts, rowid, event, error_code, component, msg)
  VALUES('delete', old.id, old.event, old.error_code, old.component, old.msg);
END;
"""


def _db_path(root: Path) -> Path:
    return root / "index" / "logs.sqlite3"


def _connect(root: Path) -> sqlite3.Connection:
    root.joinpath("index").mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(str(_db_path(root)), timeout=5, isolation_level=None)
    c.row_factory = sqlite3.Row
    c.executescript(DB_SCHEMA)
    return c


def _read_state(root: Path) -> dict:
    path = root / "index" / "state.json"
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def _write_state(root: Path, state: dict) -> None:
    path = root / "index" / "state.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f"{path.name}.tmp-{os.getpid()}")
    tmp.write_text(json.dumps(state, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(tmp, path)


def _insert_event(c: sqlite3.Connection, event: dict) -> bool:
    attrs = event.get("attrs") or {}
    usage = attrs.get("usage") if isinstance(attrs.get("usage"), dict) else {}
    try:
        cur = c.execute(
            """INSERT OR IGNORE INTO events(
                event_id, ts, trace_id, span_id, parent_span_id, component, kind,
                severity, cell_id, session_id, run_id, task, event, msg, duration_ms,
                outcome, error_code, boundary, args_digest, provider, model,
                http_status, input_tokens, output_tokens, reasoning_tokens,
                visible_output_tokens, cache_read_tokens, ttft_ms, gen_ms,
                speed_estimated, attrs_json, refs_json)
               VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (
                event["event_id"], event["ts"], event["trace_id"], event["span_id"],
                event.get("parent_span_id"), event["component"], event["kind"],
                event["severity"], event["cell_id"], event.get("session_id"),
                event.get("run_id"), event["task"], event["event"], event.get("msg"),
                event.get("duration_ms"), event["outcome"], event.get("error_code"),
                event["boundary"], event["args_digest"],
                attrs.get("provider"), attrs.get("model"), attrs.get("http_status"),
                usage.get("input_tokens") if usage else attrs.get("input_tokens"),
                usage.get("output_tokens") if usage else attrs.get("output_tokens"),
                usage.get("reasoning_tokens") if usage else attrs.get("reasoning_tokens"),
                attrs.get("visible_output_tokens"), attrs.get("cache_read_tokens"),
                attrs.get("ttft_ms"), attrs.get("gen_ms"),
                (1 if attrs.get("speed_estimated") else 0) if attrs.get("speed_estimated") is not None else None,
                json.dumps(attrs, ensure_ascii=False, sort_keys=True),
                json.dumps(event.get("refs") or [], ensure_ascii=False),
            ),
        )
        return cur.rowcount > 0
    except sqlite3.Error:
        return False


def index_pending(root: Path | None = None) -> dict:
    """Инкрементально проиндексировать завершённые строки спула. Возвращает счётчики."""
    root = root or log_root()
    root.joinpath("spool").mkdir(parents=True, exist_ok=True)
    state = _read_state(root)
    c = _connect(root)
    scanned = inserted = skipped = 0
    try:
        for path in sorted((root / "spool").rglob("*.jsonl")):
            if path.name == "_drops.jsonl":
                continue
            rel = str(path.relative_to(root))
            try:
                offset = int(state.get(rel, {}).get("offset", 0))
                size = path.stat().st_size
                if size < offset:
                    offset = 0
                with path.open("rb") as handle:
                    handle.seek(offset)
                    data = handle.read()
                if b"\n" not in data:
                    continue
                complete, _, _tail = data.rpartition(b"\n")
                consumed = len(complete) + 1
                for raw in complete.split(b"\n"):
                    if not raw.strip():
                        continue
                    scanned += 1
                    try:
                        event = json.loads(raw.decode("utf-8"))
                    except (ValueError, UnicodeDecodeError):
                        skipped += 1
                        continue
                    if validate_event(event):
                        skipped += 1
                        continue
                    if _insert_event(c, event):
                        inserted += 1
                state[rel] = {"offset": offset + consumed, "size": size}
            except OSError:
                continue
        _write_state(root, state)
    finally:
        c.close()
    return {"scanned": scanned, "inserted": inserted, "skipped": skipped}


def _compress(data: bytes) -> bytes | None:
    try:
        import zstandard  # type: ignore  # noqa: PLC0415
        return zstandard.ZstdCompressor(level=3).compress(data)
    except Exception:  # noqa: BLE001
        pass
    if shutil.which("zstd"):
        try:
            return subprocess.run(["zstd", "-q", "-3", "-c"], input=data,
                                  capture_output=True, timeout=120).stdout
        except (OSError, subprocess.SubprocessError):
            return None
    return None


def _decompress(data: bytes) -> bytes | None:
    try:
        import zstandard  # type: ignore  # noqa: PLC0415
        return zstandard.ZstdDecompressor().decompress(data)
    except Exception:  # noqa: BLE001
        pass
    if shutil.which("zstd"):
        try:
            return subprocess.run(["zstd", "-q", "-d", "-c"], input=data,
                                  capture_output=True, timeout=120).stdout
        except (OSError, subprocess.SubprocessError):
            return None
    return None


def rotate(root: Path | None = None, max_bytes: int = 64 * 1024 * 1024,
           max_age_sec: float = 24 * 3600) -> dict:
    """Закрыть старые/большие спулы в zstd-сегменты + manifest (индекс уже прогнан)."""
    root = root or log_root()
    index_pending(root)
    now = time.time()
    rotated = 0
    events = 0
    for path in sorted((root / "spool").rglob("*.jsonl")):
        if path.name == "_drops.jsonl":
            continue
        st = path.stat()
        if st.st_size < max_bytes and now - st.st_mtime < max_age_sec:
            continue
        data = path.read_bytes()
        compressed = _compress(data)
        day = datetime.now(timezone.utc).strftime("%Y/%m/%d")
        seg_dir = root / "segments" / day
        seg_dir.mkdir(parents=True, exist_ok=True)
        if compressed is not None:
            seg = seg_dir / f"{path.stem}.jsonl.zst"
            seg.write_bytes(compressed)
            comp = "zstd-3"
            payload = compressed
        else:
            seg = seg_dir / f"{path.stem}.jsonl"
            seg.write_bytes(data)
            comp = "none"
            payload = data
        lines = [ln for ln in data.decode("utf-8", errors="replace").splitlines() if ln.strip()]
        ts_values = []
        for ln in lines:
            try:
                obj = json.loads(ln)
                if isinstance(obj.get("ts"), str):
                    ts_values.append(obj["ts"])
            except (ValueError, AttributeError):
                pass
        entry = {
            "segment": str(seg.relative_to(root)), "source": str(path.relative_to(root)),
            "sha256": hashlib.sha256(payload).hexdigest(), "bytes": len(payload),
            "events": len(lines), "compression": comp,
            "min_ts": min(ts_values) if ts_values else None,
            "max_ts": max(ts_values) if ts_values else None,
            "created_at": utc_now(),
        }
        manifest = root / "segments" / "manifest.jsonl"
        manifest.parent.mkdir(parents=True, exist_ok=True)
        with manifest.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(entry, ensure_ascii=False) + "\n")
        path.unlink(missing_ok=True)
        rotated += 1
        events += len(lines)
    state = _read_state(root)
    for rel in list(state):
        if not (root / rel).exists():
            state.pop(rel, None)
    _write_state(root, state)
    return {"segments": rotated, "events": events}


def rebuild(root: Path | None = None) -> dict:
    """Пересобрать индекс из спула + сегментов (индекс — производная)."""
    root = root or log_root()
    db = _db_path(root)
    db.parent.mkdir(parents=True, exist_ok=True)
    for suffix in ("", "-wal", "-shm"):
        Path(str(db) + suffix).unlink(missing_ok=True)
    state_path = root / "index" / "state.json"
    state_path.unlink(missing_ok=True)
    inserted = 0
    c = _connect(root)
    try:
        for seg in sorted((root / "segments").rglob("*.jsonl*")):
            if seg.name == "manifest.jsonl":
                continue
            data = _decompress(seg.read_bytes()) if seg.suffix == ".zst" else seg.read_bytes()
            if data is None:
                continue
            for ln in data.decode("utf-8", errors="replace").splitlines():
                try:
                    event = json.loads(ln)
                except ValueError:
                    continue
                if not validate_event(event) and _insert_event(c, event):
                    inserted += 1
    finally:
        c.close()
    res = index_pending(root)
    res["inserted"] += inserted
    return res


# ------------------------------------------------------------------ queries

def _since_dt(value: str | None, default_hours: float) -> str:
    if value:
        return value if value.endswith("Z") else value + "Z"
    return (datetime.now(timezone.utc) - timedelta(hours=default_hours)).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"


def _compact(row: sqlite3.Row) -> dict:
    attrs = {}
    try:
        attrs = json.loads(row["attrs_json"] or "{}")
    except ValueError:
        attrs = {}
    return {
        "ts": row["ts"], "event": row["event"], "component": row["component"],
        "severity": row["severity"], "outcome": row["outcome"],
        "trace_id": row["trace_id"], "span_id": row["span_id"],
        "parent_span_id": row["parent_span_id"], "run_id": row["run_id"],
        "cell_id": row["cell_id"], "event_id": row["event_id"],
        "duration_ms": row["duration_ms"], "error_code": row["error_code"],
        "msg": row["msg"], "attrs": attrs,
    }


def tail(root: Path | None = None, since: str | None = None, until: str | None = None,
         component: str | None = None, severity: str | None = None,
         run_id: str | None = None, trace_id: str | None = None,
         limit: int = 50, index: bool = True) -> list[dict]:
    root = root or log_root()
    if index:
        index_pending(root)
    limit = max(1, min(int(limit), 200))
    since_ts = _since_dt(since, 6.0)
    sql = "SELECT * FROM events WHERE ts >= ?"
    args: list = [since_ts]
    if until:
        sql += " AND ts <= ?"
        args.append(until if until.endswith("Z") else until + "Z")
    if component:
        sql += " AND component = ?"
        args.append(component)
    if severity:
        sql += " AND severity = ?"
        args.append(severity)
    if run_id:
        sql += " AND run_id = ?"
        args.append(run_id)
    if trace_id:
        sql += " AND trace_id = ?"
        args.append(trace_id)
    sql += " ORDER BY ts ASC, id ASC LIMIT ?"
    args.append(limit)
    c = _connect(root)
    try:
        return [_compact(r) for r in c.execute(sql, args)]
    finally:
        c.close()


def search(root: Path | None = None, q: str = "", since: str | None = None,
           until: str | None = None, component: str | None = None,
           event: str | None = None, error_code: str | None = None,
           run_id: str | None = None, limit: int = 20,
           index: bool = True) -> dict:
    root = root or log_root()
    if index:
        index_pending(root)
    limit = max(1, min(int(limit), 50))
    tokens = re.findall(r"[A-Za-z0-9_]+", q)
    if not tokens:
        return {"hits": [], "count": 0, "approx": True, "query": q}
    match = " AND ".join(f'"{t}"' for t in tokens)
    since_ts = _since_dt(since, 24.0)
    sql = ("SELECT e.* FROM events e JOIN events_fts f ON e.id = f.rowid "
           "WHERE events_fts MATCH ? AND e.ts >= ?")
    args: list = [match, since_ts]
    if until:
        sql += " AND e.ts <= ?"
        args.append(until if until.endswith("Z") else until + "Z")
    if component:
        sql += " AND e.component = ?"
        args.append(component)
    if event:
        sql += " AND e.event = ?"
        args.append(event)
    if error_code:
        sql += " AND e.error_code = ?"
        args.append(error_code)
    if run_id:
        sql += " AND e.run_id = ?"
        args.append(run_id)
    sql += " ORDER BY e.ts DESC, e.id DESC LIMIT ?"
    args.append(limit)
    c = _connect(root)
    try:
        rows = [_compact(r) for r in c.execute(sql, args)]
        total = c.execute("SELECT COUNT(*) FROM events WHERE ts >= ?", (since_ts,)).fetchone()[0]
    finally:
        c.close()
    return {"hits": rows, "count": len(rows), "matched_total_approx": total,
            "approx": True, "query": q}


GROUP_BY = {"component", "event", "severity", "outcome", "error_code", "provider",
            "model", "cell_id", "kind"}
METRICS = {"count", "avg_ms", "max_ms", "p50_ms", "p95_ms"}


def stats(root: Path | None = None, since: str | None = None, until: str | None = None,
          group_by: str = "component", metric: str = "count",
          component: str | None = None, event: str | None = None,
          error_code: str | None = None, limit: int = 20,
          index: bool = True) -> dict:
    root = root or log_root()
    if index:
        index_pending(root)
    if group_by not in GROUP_BY or metric not in METRICS:
        raise ValueError("group_by/metric не allowlist")
    since_ts = _since_dt(since, 24.0)
    sql = f"SELECT {group_by} AS grp, COUNT(*) AS n, AVG(duration_ms) AS avg_ms, " \
          "MAX(duration_ms) AS max_ms FROM events WHERE ts >= ?"
    args: list = [since_ts]
    if until:
        sql += " AND ts <= ?"
        args.append(until if until.endswith("Z") else until + "Z")
    if component:
        sql += " AND component = ?"
        args.append(component)
    if event:
        sql += " AND event = ?"
        args.append(event)
    if error_code:
        sql += " AND error_code = ?"
        args.append(error_code)
    sql += f" GROUP BY {group_by} ORDER BY n DESC LIMIT ?"
    args.append(limit)
    c = _connect(root)
    try:
        groups = []
        approx = metric in ("p50_ms", "p95_ms")
        for row in c.execute(sql, args):
            entry = {group_by: row["grp"], "count": row["n"]}
            if metric == "count":
                entry["value"] = row["n"]
            elif metric == "avg_ms":
                entry["value"] = round(row["avg_ms"], 2) if row["avg_ms"] is not None else None
            elif metric == "max_ms":
                entry["value"] = row["max_ms"]
            else:
                q = (f"SELECT duration_ms FROM events WHERE ts >= ? AND {group_by} IS ? "
                     "AND duration_ms IS NOT NULL ORDER BY duration_ms")
                vals = [r[0] for r in c.execute(q, (since_ts, row["grp"]))]
                if vals:
                    idx = int((len(vals) - 1) * (0.5 if metric == "p50_ms" else 0.95))
                    entry["value"] = vals[max(0, min(idx, len(vals) - 1))]
                else:
                    entry["value"] = None
            groups.append(entry)
    finally:
        c.close()
    return {"since": since_ts, "group_by": group_by, "metric": metric,
            "groups": groups, "sampled": False, "quantile_approx": approx}


def why_slow(root: Path | None = None, trace_id: str | None = None,
             run_id: str | None = None, threshold_ms: float | None = None,
             limit: int = 120) -> dict:
    root = root or log_root()
    index_pending(root)
    c = _connect(root)
    try:
        if not trace_id and not run_id:
            row = c.execute(
                "SELECT trace_id, run_id FROM events WHERE event IN ('accept.run.end','ui.ask.finish') "
                "AND (outcome='error' OR outcome='timeout' OR duration_ms >= ?) "
                "ORDER BY ts DESC LIMIT 1", (threshold_ms or 4000,)).fetchone()
            if row is None:
                row = c.execute("SELECT trace_id, run_id FROM events ORDER BY ts DESC LIMIT 1").fetchone()
            if row is not None:
                trace_id = row["trace_id"]
                run_id = run_id or row["run_id"]
        if trace_id:
            rows = c.execute("SELECT * FROM events WHERE trace_id = ? ORDER BY ts, id LIMIT ?",
                             (trace_id, limit)).fetchall()
        elif run_id:
            rows = c.execute("SELECT * FROM events WHERE run_id = ? ORDER BY ts, id LIMIT ?",
                             (run_id, limit)).fetchall()
        else:
            rows = []
    finally:
        c.close()
    events = [_compact(r) for r in rows]
    stages = [e for e in events if e["duration_ms"] is not None]
    stages.sort(key=lambda e: e["duration_ms"], reverse=True)
    total = sum(e["duration_ms"] for e in stages)
    dominant = stages[0] if stages else None
    names = {e["event"] for e in events}
    expected = ["ui.ask.send_attempt", "ui.ask.queued", "worker.job.start",
                "warm.ensure", "accept.preflight", "accept.run.end", "bridge.http.end",
                "provider.completion", "ui.ask.finish"]
    missing = [name for name in expected if name not in names]
    usage = {}
    for e in events:
        attrs = e.get("attrs") or {}
        if isinstance(attrs.get("usage"), dict):
            usage.update({k: v for k, v in attrs["usage"].items() if v is not None})
        for key in ("provider_ms", "room_ms", "first_feedback_ms", "ttft_ms", "gen_ms"):
            if key in attrs and attrs[key] is not None:
                usage[key] = attrs[key]
    verdict = "unknown"
    if dominant is not None and total > 0:
        verdict = dominant["event"]
    return {
        "trace_id": trace_id, "run_id": run_id, "event_count": len(events),
        "duration_sum_ms": round(total, 2),
        "dominant": {"event": dominant["event"], "component": dominant["component"],
                     "duration_ms": dominant["duration_ms"]} if dominant else None,
        "dominant_is": verdict,
        "stages": [{"event": e["event"], "component": e["component"],
                    "duration_ms": e["duration_ms"], "outcome": e["outcome"],
                    "error_code": e["error_code"], "msg": e["msg"]} for e in stages],
        "missing_stages": missing,
        "usage": usage,
        "events": events,
        "limits": "1 trace, <=120 spans; телеметрия не доказательство (HSJ отдельно)",
    }


# ------------------------------------------------------------------ auto indexer

def _pid_alive(pid: int) -> bool:
    try:
        if os.name == "nt":
            import ctypes  # noqa: PLC0415
            handle = ctypes.windll.kernel32.OpenProcess(0x1000, False, pid)
            if not handle:
                return False
            ctypes.windll.kernel32.CloseHandle(handle)
            return True
        os.kill(pid, 0)
        return True
    except Exception:  # noqa: BLE001
        return False


def ensure_indexer(root: Path | None = None) -> bool:
    """Авто-старт фонового индексатора (один на root); не блокирует запрос."""
    if os.environ.get("HERNESS_LOGS_NO_DAEMON") == "1" or os.environ.get("HERNESS_LOGS_DAEMON") == "1":
        return False
    root = root or log_root()
    pid_file = root / "index" / "indexer.pid"
    try:
        if pid_file.exists():
            data = json.loads(pid_file.read_text(encoding="utf-8"))
            if isinstance(data, dict) and _pid_alive(int(data.get("pid", 0))):
                return False
    except (OSError, ValueError):
        pass
    pid_file.parent.mkdir(parents=True, exist_ok=True)
    cmd = [sys.executable, str(Path(__file__).resolve()), "index", "--root", str(root),
           "--watch", "--idle-exit", "120"]
    kwargs: dict = {"stdout": subprocess.DEVNULL, "stderr": subprocess.DEVNULL}
    env = os.environ.copy()
    env["HERNESS_LOGS_DAEMON"] = "1"
    if os.name == "nt":
        kwargs["creationflags"] = 0x00000008 | 0x08000000  # DETACHED_PROCESS|CREATE_NO_WINDOW
    else:
        kwargs["start_new_session"] = True
    try:
        proc = subprocess.Popen(cmd, env=env, **kwargs)
        pid_file.write_text(json.dumps({"pid": proc.pid, "started": utc_now()}), encoding="utf-8")
        return True
    except (OSError, subprocess.SubprocessError):
        return False


def watch(root: Path, idle_exit: float = 120.0) -> int:
    idle = 0.0
    while True:
        res = index_pending(root)
        if res["inserted"] or res["scanned"]:
            idle = 0.0
        else:
            idle += 0.5
            if idle >= idle_exit:
                break
        time.sleep(0.5)
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="herness.event.v1 logs")
    parser.add_argument("--root", default=None)
    sub = parser.add_subparsers(dest="cmd", required=True)
    p_emit = sub.add_parser("emit")
    p_emit.add_argument("--component", required=True)
    p_emit.add_argument("--kind", default="system")
    p_emit.add_argument("--event", required=True)
    p_emit.add_argument("--msg", default=None)
    p_emit.add_argument("--trace", default=None)
    p_emit.add_argument("--span", default=None)
    p_emit.add_argument("--parent-span", default=None)
    p_emit.add_argument("--cell", default=None)
    p_emit.add_argument("--session", default=None)
    p_emit.add_argument("--run", default=None)
    p_emit.add_argument("--task", default=None)
    p_emit.add_argument("--duration-ms", type=float, default=None)
    p_emit.add_argument("--outcome", default="ok")
    p_emit.add_argument("--error-code", default=None)
    p_emit.add_argument("--boundary", default=None)
    p_emit.add_argument("--severity", default="info")
    p_emit.add_argument("--attrs", default="{}")
    p_emit.add_argument("--no-indexer", action="store_true")
    p_emit.add_argument("--probe", default=None, help="JSON forbidden-key canary probe (test)")
    p = sub.add_parser("index")
    p.add_argument("--watch", action="store_true")
    p.add_argument("--idle-exit", type=float, default=120.0)
    sub.add_parser("rotate")
    p = sub.add_parser("rebuild")
    p = sub.add_parser("tail")
    p.add_argument("--since", default=None)
    p.add_argument("--until", default=None)
    p.add_argument("--component", default=None)
    p.add_argument("--severity", default=None)
    p.add_argument("--run", default=None)
    p.add_argument("--trace", default=None)
    p.add_argument("--limit", type=int, default=50)
    p = sub.add_parser("search")
    p.add_argument("--q", default="")
    p.add_argument("--since", default=None)
    p.add_argument("--until", default=None)
    p.add_argument("--component", default=None)
    p.add_argument("--event", default=None)
    p.add_argument("--error-code", default=None)
    p.add_argument("--run", default=None)
    p.add_argument("--limit", type=int, default=20)
    p = sub.add_parser("stats")
    p.add_argument("--since", default=None)
    p.add_argument("--until", default=None)
    p.add_argument("--group-by", default="component")
    p.add_argument("--metric", default="count")
    p.add_argument("--component", default=None)
    p.add_argument("--event", default=None)
    p.add_argument("--error-code", default=None)
    p.add_argument("--limit", type=int, default=20)
    p = sub.add_parser("why_slow")
    p.add_argument("--trace", default=None)
    p.add_argument("--run", default=None)
    p.add_argument("--threshold-ms", type=float, default=None)
    args = parser.parse_args(argv)
    root = Path(args.root) if args.root else log_root()
    if args.cmd == "emit":
        try:
            attrs = json.loads(args.attrs)
        except ValueError:
            return 2
        row = emit(component=args.component, kind=args.kind, event=args.event,
                   msg=args.msg, root=root, trace_id=args.trace, span_id=args.span,
                   parent_span_id=args.parent_span, cell_id=args.cell, session_id=args.session,
                   run_id=args.run, task=args.task, duration_ms=args.duration_ms,
                   outcome=args.outcome, error_code=args.error_code,
                   boundary=args.boundary or os.environ.get("HERNESS_LOG_BOUNDARY") or "local",
                   severity=args.severity, attrs=attrs,
                   start_indexer=not args.no_indexer)
        return 0 if row is not None else 1
    if args.cmd == "index":
        if args.watch:
            return watch(root, args.idle_exit)
        print(json.dumps(index_pending(root), ensure_ascii=False))
        return 0
    if args.cmd == "rotate":
        print(json.dumps(rotate(root), ensure_ascii=False))
        return 0
    if args.cmd == "rebuild":
        print(json.dumps(rebuild(root), ensure_ascii=False))
        return 0
    if args.cmd == "tail":
        print(json.dumps(tail(root, since=args.since, until=args.until,
                              component=args.component, severity=args.severity,
                              run_id=args.run, trace_id=args.trace, limit=args.limit),
                         ensure_ascii=False))
        return 0
    if args.cmd == "search":
        print(json.dumps(search(root, q=args.q, since=args.since, until=args.until,
                                component=args.component, event=args.event,
                                error_code=args.error_code, run_id=args.run,
                                limit=args.limit), ensure_ascii=False))
        return 0
    if args.cmd == "stats":
        print(json.dumps(stats(root, since=args.since, until=args.until,
                               group_by=args.group_by, metric=args.metric,
                               component=args.component, event=args.event,
                               error_code=args.error_code, limit=args.limit),
                         ensure_ascii=False))
        return 0
    if args.cmd == "why_slow":
        print(json.dumps(why_slow(root, trace_id=args.trace, run_id=args.run,
                                  threshold_ms=args.threshold_ms), ensure_ascii=False))
        return 0
    return 2


if __name__ == "__main__":
    sys.exit(main())
