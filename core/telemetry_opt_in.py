"""T-478 / ORCA adoption (not PostHog): local-only zero-PII opt-in counters (pure, no network, no disk).

Disabled by default. Enabled ONLY with explicit env HERNESS_TELEMETRY=1 (exact "1";
"true"/"yes"/"0"/absent -> disabled). Never imports/imports PostHog or any SDK;
nothing leaves the process — snapshot() returns a plain dict for local inspection.

Event names must match a conservative allowlist (ALWAYS_ALLOWED_EVENTS + custom
allowlist passed to the counter). Unknown names are ignored, never stored.
Only integer counters per event are kept; property values are NOT stored at all
(no URLs, no args, no messages, no user identifiers). If a caller passes
sensitive keys (email, token, password, url, path, query, args, prompt, ...),
they are dropped and counted in `dropped_property_keys` (a set of key names only).
"""
from __future__ import annotations

import os
import re
import threading
from typing import Any, Iterable, Mapping

SCHEMA = "herness.telemetry-opt-in.v1"
ENV_VAR = "HERNESS_TELEMETRY"
ALWAYS_ALLOWED_EVENTS = frozenset({
    "session.start", "session.end", "task.claimed", "task.completed", "task.failed",
    "tool.call", "tool.error", "refusal", "hook.denied", "hook.error",
    "provider.retry", "provider.error", "scratch.edit.denied", "cache.hit", "cache.miss",
})
_EVENT_RE = re.compile(r"^[a-z][a-z0-9_.-]{1,63}$")
_SENSITIVE_KEY_RE = re.compile(r"(?i)(email|token|password|passwd|secret|key|url|uri|path|file|query|args|argument|prompt|message|text|body|user|name|ip|cookie|header|phone|auth|credential)")


def is_enabled(env: Mapping[str, str] | None = None) -> bool:
    environment = os.environ if env is None else env
    return str(environment.get(ENV_VAR, "")) == "1"


def sanitize_event_name(name: Any) -> str | None:
    if not isinstance(name, str) or not _EVENT_RE.match(name):
        return None
    return name


class TelemetryCounters:
    """Thread-safe local counters; disabled instance records nothing."""

    def __init__(self, *, enabled: bool | None = None, env: Mapping[str, str] | None = None,
                 allowed_events: Iterable[str] | None = None, max_distinct: int = 200):
        self._enabled = is_enabled(env) if enabled is None else bool(enabled)
        self._lock = threading.Lock()
        self._allowed = frozenset(ALWAYS_ALLOWED_EVENTS) | frozenset(a for a in (allowed_events or ()) if sanitize_event_name(a))
        self._counts: dict[str, int] = {}
        self._ignored_events = 0
        self._dropped_sensitive_keys: set[str] = set()   # key NAMES only — never values
        self._records_ignored_disabled = 0
        self.max_distinct = max_distinct

    @property
    def enabled(self) -> bool:
        return self._enabled

    def record(self, event: str, properties: Mapping[str, Any] | None = None, *, count: int = 1) -> bool:
        """Record one event occurrence. Returns True if counted. Values of properties are never stored."""
        if not self._enabled:
            self._records_ignored_disabled += 1
            return False
        name = sanitize_event_name(event)
        if isinstance(count, bool) or not isinstance(count, int):
            return False
        n = count
        if n <= 0:
            return False
        if name is None or name not in self._allowed:
            with self._lock:
                self._ignored_events += 1
            return False
        if properties is not None:
            if not isinstance(properties, Mapping):
                return False
            for k in properties.keys():
                if _SENSITIVE_KEY_RE.search(str(k)):
                    with self._lock:
                        self._dropped_sensitive_keys.add(str(k)[:60])
        with self._lock:
            if name not in self._counts and len(self._counts) >= self.max_distinct:
                self._ignored_events += 1
                return False
            self._counts[name] = self._counts.get(name, 0) + n
        return True

    def snapshot(self) -> dict[str, Any]:
        with self._lock:
            return {"schema": SCHEMA, "enabled": self._enabled, "counters": dict(sorted(self._counts.items())),
                    "ignored_events": self._ignored_events, "records_ignored_disabled": self._records_ignored_disabled,
                    "dropped_sensitive_key_names": sorted(self._dropped_sensitive_keys),
                    "allowed_events": sorted(self._allowed)}

    def reset(self) -> None:
        with self._lock:
            self._counts.clear(); self._ignored_events = 0; self._records_ignored_disabled = 0; self._dropped_sensitive_keys.clear()


def make_counters(env: Mapping[str, str] | None = None, **kw: Any) -> TelemetryCounters:
    return TelemetryCounters(env=env, **kw)
