"""T-500 prototype: typed tool-error codes + pure conditional tool policy.

Additive pure helpers derived from DSH experimental tool-error-codes/conditional-tools
guidance (2026-12). No runtime wiring: ToolRouter stays untouched; callers can
optionally use these to classify ToolOutput errors and filter exposed tools.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, Iterable, Mapping, Sequence

CODES = (
    "ok", "denied", "not_found", "invalid_args", "timeout", "policy",
    "unavailable", "cancelled", "internal", "unknown",
)


@dataclass(frozen=True)
class TypedToolError:
    code: str
    message: str = ""

    def as_dict(self) -> dict[str, Any]:
        return {"code": self.code, "message": self.message}


def classify_text(stderr_or_text: str) -> TypedToolError:
    """Best-effort deterministic classification of legacy raw error text."""
    text = (stderr_or_text or "").strip()
    low = text.lower()
    if not text:
        return TypedToolError("ok", "")
    if "unknown_tool" in low or "unknown tool" in low or "неизвестн" in low and "инструмент" in low:
        return TypedToolError("not_found", text[:300])
    if "timeout" in low or "timed out" in low or "таймаут" in low:
        return TypedToolError("timeout", text[:300])
    if "denied" in low or "forbidden" in low or "запрещен" in low or "permission" in low or "access" in low:
        return TypedToolError("denied", text[:300])
    if "policy" in low or "политик" in low or "not-allowed" in low or "not allowed" in low:
        return TypedToolError("policy", text[:300])
    if "invalid" in low or "bad " in low or "usage:" in low or "нужен" in low or "требу" in low or "неверн" in low:
        return TypedToolError("invalid_args", text[:300])
    if "not found" in low or "no such" in low or "не найден" in low:
        return TypedToolError("not_found", text[:300])
    if "unavailable" in low or "disabled" in low or "недоступ" in low:
        return TypedToolError("unavailable", text[:300])
    if "cancel" in low or "abort" in low:
        return TypedToolError("cancelled", text[:300])
    return TypedToolError("unknown", text[:300])


def classify_tool_output(output: Any) -> TypedToolError:
    """Given an object with .exit_code/.stderr/.stdout (like ToolOutput), return typed error.
    exit_code==0 -> ok regardless of text; non-zero with prefix markers is classified."""
    if getattr(output, "exit_code", 1) == 0:
        return TypedToolError("ok", "")
    raw = getattr(output, "stderr", b"") or b""
    out = getattr(output, "stdout", b"") or b""
    if isinstance(raw, (bytes, bytearray)):
        raw = raw.decode("utf-8", "replace")
    if isinstance(out, (bytes, bytearray)):
        out = out.decode("utf-8", "replace")
    # explicit typed marker emitted by ToolRouter paths
    for line in (raw + "\n" + out).splitlines():
        prefix = line.split(":", 1)[0].strip().upper()
        if prefix in ("UNKNOWN_TOOL",): return TypedToolError("not_found", line[:300])
        if prefix in ("DENIED", "PERMISSION_DENIED"): return TypedToolError("denied", line[:300])
        if prefix in ("INVALID_ARGS", "BAD_INPUT"): return TypedToolError("invalid_args", line[:300])
        if prefix in ("TIMEOUT",): return TypedToolError("timeout", line[:300])
        if prefix in ("POLICY", "REFUSED"): return TypedToolError("policy", line[:300])
    return classify_text(raw or out)


def error_for_unavailable(tool: str, reason: str) -> TypedToolError:
    return TypedToolError("unavailable", f"{tool}: {reason}"[:300])


@dataclass(frozen=True)
class ToolDescriptor:
    name: str
    requires: tuple[str, ...] = ()   # capability names all required to enable


@dataclass(frozen=True)
class ToolPolicy:
    """Conditional tool visibility: a tool appears only if all its required capabilities are enabled."""
    enabled_capabilities: tuple[str, ...] = ()

    def allows(self, tool: ToolDescriptor) -> bool:
        return all(cap in self.enabled_capabilities for cap in tool.requires)

    def visible(self, tools: Sequence[ToolDescriptor]) -> list[ToolDescriptor]:
        return [t for t in tools if self.allows(t)]

    def visible_names(self, tools: Sequence[ToolDescriptor]) -> list[str]:
        return [t.name for t in self.visible(tools)]


def conditional_dispatch(name: str, args: Mapping[str, Any], *, tools: Sequence[ToolDescriptor],
                         policy: ToolPolicy, runner: Callable[[str, Mapping[str, Any]], Any]) -> tuple[bool, Any]:
    """Returns (ran, result_or_TypedToolError). Hidden/absent tools are NOT invoked -> typed not_found/denied."""
    by_name = {t.name: t for t in tools}
    tool = by_name.get(name)
    if tool is None:
        return False, TypedToolError("not_found", f"unknown tool: {name}")
    if not policy.allows(tool):
        missing = [c for c in tool.requires if c not in policy.enabled_capabilities]
        return False, TypedToolError("denied", f"tool {name} requires capabilities: {', '.join(missing)}")
    return True, runner(name, args)
