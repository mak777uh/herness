"""T-460 / web_search Q18: live smoke gate + offline record/replay harness helper (pure, no network).

The gate is affirmative-only:
  live smoke is ALLOWED only when BOTH `HERNESS_WEB_SMOKE=1` is set AND the CLI
  passed `--allow-live`; otherwise -> skip with explicit recorded reason.
There is NEVER an automatic fallback to a live network call when replay is
missing/corrupt: the harness raises typed GateRefusal instead.

Modules:
  * LiveGate / check_live_gate(argv, env) -> GateDecision(allowed, reason, env_set, flag_set)
  * RunRecorder: records transport calls (url, response bytes -> JSONL) offline;
  * ReplayTransport: serves ONLY recorded responses; missing rec -> GateRefusal("replay-missing");
  * equality helper record_then_replay(...) proving StubTransport output == replay output;
  * TestResult record: {status: passed|skipped, reason}
"""
from __future__ import annotations

import hashlib
import json
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Iterable

SCHEMA = "herness.web-test-gate.v1"
LIVE_ENV = "HERNESS_WEB_SMOKE"
LIVE_VALUE = "1"
LIVE_FLAG = "--allow-live"


class GateRefusal(Exception):
    """Typed refusal: live call not allowed or replay data missing/corrupt."""

    def __init__(self, code: str, message: str):
        super().__init__(f"{code}: {message}")
        self.code = code
        self.message = message

    def as_dict(self) -> dict[str, str]:
        return {"code": self.code, "message": self.message}


@dataclass(frozen=True)
class GateDecision:
    allowed: bool
    reason: str
    env_set: bool
    flag_set: bool
    skipped: bool = False
    skip_reason: str = ""
    status: str = "passed"   # passed | skipped

    def as_dict(self) -> dict[str, Any]:
        return {"schema": SCHEMA, "allowed": self.allowed, "reason": self.reason,
                "env_set": self.env_set, "flag_set": self.flag_set,
                "skipped": self.skipped, "skip_reason": self.skip_reason, "status": self.status}


def check_live_gate(argv: Iterable[str], env: dict[str, str] | None = None, *,
                    flag: str = LIVE_FLAG, env_var: str = LIVE_ENV) -> GateDecision:
    """Decide whether a live smoke test may run. Never touches the network."""
    environment = os.environ if env is None else env
    args = list(argv or [])
    env_set = str(environment.get(env_var, "")) == LIVE_VALUE
    flag_set = flag in args
    if env_set and flag_set:
        return GateDecision(True, "live-smoke-allowed", env_set, flag_set, skipped=False, status="passed")
    missing: list[str] = []
    if not env_set:
        missing.append(f"{env_var}=1")
    if not flag_set:
        missing.append(flag)
    reason = "live-smoke-skipped: missing " + " and ".join(missing)
    return GateDecision(False, reason, env_set, flag_set, skipped=True, skip_reason=reason, status="skipped")


def require_live_or_skip(argv: Iterable[str], env: dict[str, str] | None = None) -> GateDecision:
    d = check_live_gate(argv, env)
    if not d.allowed:
        return d
    # allowed: the caller performs the live call only after explicit opt-in; this helper never calls network
    return d


@dataclass
class Recorder:
    path: Path
    entries: list[dict[str, Any]] = field(default_factory=list)

    def add(self, url: str, response: bytes, *, status: int = 200, content_type: str = "text/html",
            charset: str = "utf-8", peer: str = "127.0.0.1") -> None:
        if not isinstance(response, (bytes, bytearray)):
            raise GateRefusal("bad-record", "response must be bytes")
        entry = {"schema": SCHEMA, "url": url, "status": status, "content_type": content_type,
                 "charset": charset, "peer": peer, "body_b64": __import__("base64").b64encode(bytes(response)).decode("ascii"),
                 "sha256": hashlib.sha256(bytes(response)).hexdigest()}
        self.entries.append(entry)


def save_records(path: str | Path, entries: Iterable[dict[str, Any]]) -> int:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    lines: list[str] = []
    for e in entries:
        if e.get("schema") != SCHEMA or not e.get("url") or not isinstance(e.get("body_b64"), str):
            raise GateRefusal("bad-record", "record missing schema/url/body_b64")
        body = __import__("base64").b64decode(e["body_b64"].encode("ascii"))
        if hashlib.sha256(body).hexdigest() != str(e.get("sha256", "")):
            raise GateRefusal("bad-record", "record sha256 mismatch")
        lines.append(json.dumps(e, ensure_ascii=False, sort_keys=True))
    # validate everything BEFORE opening the target (no partial record file on refusal)
    with target.open("w", encoding="utf-8") as handle:
        for line in lines:
            handle.write(line + "\n")
    return len(lines)


def load_records(path: str | Path) -> dict[str, bytes]:
    target = Path(path)
    if not target.exists():
        raise GateRefusal("replay-missing", f"record file not found: {target}")
    out: dict[str, bytes] = {}
    try:
        lines = target.read_text(encoding="utf-8").splitlines()
    except OSError as exc:
        raise GateRefusal("replay-corrupt", str(exc)) from exc
    for lineno, line in enumerate(lines, 1):
        if not line.strip():
            continue
        try:
            e = json.loads(line)
            if e.get("schema") != SCHEMA or not e.get("url"):
                raise ValueError("missing schema/url")
            body = __import__("base64").b64decode(e["body_b64"].encode("ascii"))
        except Exception as exc:  # noqa: BLE001
            raise GateRefusal("replay-corrupt", f"{target}:{lineno}: {exc}") from exc
        if hashlib.sha256(body).hexdigest() != e.get("sha256"):
            raise GateRefusal("replay-tampered", f"{target}:{lineno}: sha256 mismatch")
        out[str(e["url"])] = body
    return out


class ReplayTransport:
    """Offline transport: serves ONLY recorded bytes; never falls back to network."""

    def __init__(self, records: dict[str, bytes]):
        self.records = dict(records)
        self.calls: list[str] = []

    def fetch(self, url: str) -> bytes:
        self.calls.append(url)
        if url not in self.records:
            raise GateRefusal("replay-missing", f"no recorded response for {url}; refusing (no live fallback)")
        return self.records[url]


def record_then_replay(responder: Callable[[str], bytes], urls: Iterable[str], path: str | Path) -> dict[str, Any]:
    """Record responses from a local stub (NO network) and replay them; compare byte equality."""
    url_list = list(urls)
    rec = Recorder(Path(path))
    for u in url_list:
        rec.add(u, responder(u))
    save_records(path, rec.entries)
    replayed = ReplayTransport(load_records(path))
    equal = True
    details = []
    for u in url_list:
        original = responder(u)
        got = replayed.fetch(u)
        same = original == got
        equal = equal and same
        details.append({"url": u, "equal": same, "bytes": len(got)})
    return {"equal": equal, "count": len(url_list), "path": str(path), "details": details,
            "replayed_calls": list(replayed.calls)}


def run_live_or_skip(argv: Iterable[str], live_fn: Callable[[], Any], env: dict[str, str] | None = None, *,
                     record: dict[str, Any] | None = None) -> dict[str, Any]:
    """Test harness split: default = skip with recorded reason (never calls live_fn).

    When both env and --allow-live present (explicit owner opt-in), invokes
    `live_fn` (the only place a real smoke call may occur).  If `record` is
    provided, status/reason are appended to it.
    """
    decision = check_live_gate(argv, env)
    result: dict[str, Any] = {"schema": SCHEMA, "gate": decision.as_dict(), "status": decision.status,
                              "reason": decision.reason, "executed": False}
    if not decision.allowed:
        result["skipped"] = True
        if record is not None:
            record.setdefault("runs", []).append({"status": "skipped", "reason": decision.reason})
        return result
    result["skipped"] = False
    result["executed"] = True
    try:
        value = live_fn()
        result["value"] = value
        result["status"] = "passed"
    except Exception as exc:  # noqa: BLE001
        result["status"] = "failed"
        result["reason"] = f"live-failed: {type(exc).__name__}: {str(exc)[:120]}"
    if record is not None:
        record.setdefault("runs", []).append({"status": result["status"], "reason": result["reason"]})
    return result
