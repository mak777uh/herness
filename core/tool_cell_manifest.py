"""T-480 / ORCA follow-up C: tool-cell capability manifest v1 + execution profiles (pure, NOT wired).

Adopted (clean-room) from stablyai/orca docs/reference/plugin-manifest.md ideas (T-469):
execution profiles ordered least→most authority, strict unknown-key validation, capabilities
declared up-front, version gate (engines-equivalent = manifest_version), secrets denied to
untrusted profiles. Adapted to Herness tool cells (triad.tool_cells.ToolCell/ToolMap) via a
registration helper that only builds an in-memory ToolMap copy (no runtime wiring).

ManifestProfile enum: data | declarative | sandboxed-ui | trusted-worker
Profiles allow only operations with authority <= profile:
  data           — pure data ops (normalize, extract, metrics)        — no secrets
  declarative    — planning/commands (plan_query, evaluate)           — no secrets
  sandboxed-ui   — UI-ish read-only panels (render, screenshot)        — no secrets
  trusted-worker — full operations incl. fetch/search/exec/file-write  — secrets allowed
Capabilities vocabulary (declared, subset allowed by profile):
  data.read, data.normalize, data.metrics, query.plan, query.evaluate,
  ui.render, ui.screenshot, web.fetch, web.search, code.exec, file.read, file.write,
  terminal.send, agent.launch
  - terminal.send only allowed in trusted-worker (as in Orca).
  - secrets=True only allowed in trusted-worker (data/declarative/sandboxed-ui -> refused).
Strict validation: unknown top-level/nested keys refused; bad ids refused; limits positive ints;
capabilities must be from vocabulary, non-empty unique; trust ∈ untrusted_cell|agent_local;
trusted-worker requires trust=agent_local (untrusted_cell cannot be trusted-worker);
cell kind ∈ ToolCell kinds. `to_tool_cell()` and `register_manifest(tool_map, manifest) -> ToolMap`
produce a ToolCell (kind derived) for triad.tool_cells; no I/O, no runtime wiring.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Mapping

SCHEMA = "herness.tool-cell-manifest.v1"
MANIFEST_VERSION = 1


class ManifestProfile(str, Enum):
    DATA = "data"
    DECLARATIVE = "declarative"
    SANDBOXED_UI = "sandboxed-ui"
    TRUSTED_WORKER = "trusted-worker"


PROFILES = tuple(p.value for p in ManifestProfile)
_PROFILE_ORDER = {p.value: i for i, p in enumerate(ManifestProfile)}
CAPABILITY_VOCAB = frozenset({
    "data.read", "data.normalize", "data.metrics", "query.plan", "query.evaluate",
    "ui.render", "ui.screenshot", "web.fetch", "web.search", "code.exec",
    "file.read", "file.write", "terminal.send", "agent.launch",
})
_PROFILE_MAX_LEVEL = {"data": 0, "declarative": 1, "sandboxed-ui": 2, "trusted-worker": 3}
_CAPABILITY_LEVEL = {
    "data.read": 0, "data.normalize": 0, "data.metrics": 0,
    "query.plan": 1, "query.evaluate": 1,
    "ui.render": 2, "ui.screenshot": 2,
    "web.fetch": 3, "web.search": 3, "code.exec": 3, "file.read": 3, "file.write": 3,
    "terminal.send": 3, "agent.launch": 3,
}
TRUST_VALUES = ("untrusted_cell", "agent_local")
_ID_RE = re.compile(r"^[a-z][a-z0-9-]{1,63}$")
_ALLOWED_TOP = {"schema", "manifest_version", "cell_id", "version", "execution_profile", "capabilities", "limits", "trust", "description", "secrets"}
_ALLOWED_LIMITS = {"max_calls", "max_bytes", "ttl_s"}
ALLOWED_TOP_KEYS = frozenset(_ALLOWED_TOP)
ALLOWED_LIMIT_KEYS = frozenset(_ALLOWED_LIMITS)


class ManifestError(ValueError):
    def __init__(self, code: str, message: str):
        super().__init__(f"{code}: {message}")
        self.code = code; self.message = message

    def as_dict(self) -> dict[str, str]:
        return {"code": self.code, "message": self.message}


@dataclass(frozen=True)
class Limits:
    max_calls: int = 3
    max_bytes: int = 64 * 1024
    ttl_s: int = 3600

    def as_dict(self) -> dict[str, int]:
        return {"max_calls": self.max_calls, "max_bytes": self.max_bytes, "ttl_s": self.ttl_s}


@dataclass(frozen=True)
class CapabilityManifest:
    cell_id: str
    version: int = 1
    execution_profile: str = "data"
    capabilities: tuple[str, ...] = ()
    limits: Limits = field(default_factory=Limits)
    trust: str = "untrusted_cell"
    description: str = ""
    secrets: bool = False
    manifest_version: int = MANIFEST_VERSION
    schema: str = SCHEMA

    def as_dict(self) -> dict[str, Any]:
        return {"schema": self.schema, "manifest_version": self.manifest_version, "cell_id": self.cell_id,
                "version": self.version, "execution_profile": self.execution_profile,
                "capabilities": list(self.capabilities), "limits": self.limits.as_dict(), "trust": self.trust,
                "description": self.description, "secrets": self.secrets}

    def to_tool_cell(self) -> Any:
        from triad.tool_cells import ToolCell
        validate_manifest(self)
        kind = _kind_for(self.cell_id, self.capabilities)
        return ToolCell(name=self.cell_id, kind=kind, trust=self.trust, capabilities=tuple(self.capabilities),
                        max_result_bytes=int(self.limits.max_bytes), max_calls=int(self.limits.max_calls), shared=False)


def _kind_for(cell_id: str, capabilities: tuple[str, ...]) -> str:
    from triad.tool_cells import CELL_KINDS
    cid = cell_id.lower()
    for cand in ("web", "browser", "code", "files", "search", "compute"):
        if cid.startswith(cand):
            return cand
    joined = " ".join(capabilities)
    if "web." in joined or "file." in joined: return "web"
    if "code." in joined: return "code"
    if "terminal." in joined: return "code"
    if "query." in joined or "data." in joined: return "search"
    if "ui." in joined: return "browser"
    return CELL_KINDS[-1] if "compute" in CELL_KINDS else CELL_KINDS[0]


def validate_manifest(manifest: CapabilityManifest | Mapping[str, Any]) -> CapabilityManifest:
    """Validate raw dict or manifest; returns normalized CapabilityManifest or raises ManifestError."""
    m: CapabilityManifest
    if isinstance(manifest, CapabilityManifest):
        m = manifest
    elif isinstance(manifest, Mapping):
        unknown = set(manifest.keys()) - _ALLOWED_TOP
        if unknown:
            raise ManifestError("unknown-key", f"unknown manifest keys: {sorted(unknown)}")
        try:
            limits_raw = manifest.get("limits", {})
            if not isinstance(limits_raw, Mapping):
                raise ManifestError("bad-limits", "limits must be a mapping")
            unk = set(limits_raw.keys()) - _ALLOWED_LIMITS
            if unk:
                raise ManifestError("unknown-key", f"unknown limits keys: {sorted(unk)}")
            for k, v in limits_raw.items():
                if isinstance(v, bool) or not isinstance(v, int):
                    raise ManifestError("bad-limits", f"limits.{k} must be positive int")
            lim = Limits(**{k: int(v) for k, v in limits_raw.items()})
            caps = manifest.get("capabilities", ())
            if not isinstance(caps, (list, tuple)):
                raise ManifestError("bad-capabilities", "capabilities must be a list")
            m = CapabilityManifest(cell_id=manifest.get("cell_id", ""), version=int(manifest.get("version", 1)),
                                   execution_profile=str(manifest.get("execution_profile", "")),
                                   capabilities=tuple(str(c) for c in caps), limits=lim,
                                   trust=str(manifest.get("trust", "untrusted_cell")),
                                   description=str(manifest.get("description", "")),
                                   secrets=bool(manifest.get("secrets", False)),
                                   manifest_version=int(manifest.get("manifest_version", MANIFEST_VERSION)),
                                   schema=str(manifest.get("schema", SCHEMA)))
        except ManifestError:
            raise
        except (TypeError, ValueError) as exc:
            raise ManifestError("bad-field", str(exc)) from exc
    else:
        raise ManifestError("bad-input", "manifest must be CapabilityManifest or mapping")
    if m.manifest_version != MANIFEST_VERSION:
        raise ManifestError("unsupported-manifest-version", f"manifest_version must be {MANIFEST_VERSION}")
    if m.schema != SCHEMA:
        raise ManifestError("bad-schema", f"schema must be {SCHEMA}")
    if not isinstance(m.cell_id, str) or not _ID_RE.match(m.cell_id):
        raise ManifestError("bad-cell-id", f"invalid cell_id {m.cell_id!r}")
    if isinstance(m.version, bool) or not isinstance(m.version, int) or m.version < 1:
        raise ManifestError("bad-version", "version must be int >= 1")
    if m.execution_profile not in PROFILES:
        raise ManifestError("bad-profile", f"execution_profile must be one of {PROFILES}")
    if m.trust not in TRUST_VALUES:
        raise ManifestError("bad-trust", f"trust must be one of {TRUST_VALUES}")
    if m.trust == "agent_local" and m.execution_profile == "untrusted_cell":
        raise ManifestError("bad-profile", "unreachable")
    if m.execution_profile == "trusted-worker" and m.trust != "agent_local":
        raise ManifestError("profile-trust-mismatch", "trusted-worker requires trust=agent_local (untrusted_cell cannot request full authority)")
    if not isinstance(m.description, str) or len(m.description) > 500:
        raise ManifestError("bad-description", "description must be str <=500")
    caps = m.capabilities
    if not caps:
        raise ManifestError("empty-capabilities", "capabilities must be non-empty")
    if len(set(caps)) != len(caps):
        raise ManifestError("duplicate-capability", "capabilities must be unique")
    max_level = _PROFILE_MAX_LEVEL[m.execution_profile]
    for c in caps:
        if c not in CAPABILITY_VOCAB:
            raise ManifestError("unknown-capability", f"unknown capability {c!r}")
        if _CAPABILITY_LEVEL[c] > max_level:
            raise ManifestError("capability-outside-profile", f"capability {c!r} exceeds profile {m.execution_profile!r}")
        if c == "terminal.send" and m.execution_profile != "trusted-worker":
            raise ManifestError("terminal-requires-trusted-worker", "terminal.send requires trusted-worker")
    if m.secrets and m.execution_profile != "trusted-worker":
        raise ManifestError("secrets-not-allowed", f"secrets=True is not allowed in profile {m.execution_profile!r}")
    lim = m.limits
    for fld in ("max_calls", "max_bytes", "ttl_s"):
        v = getattr(lim, fld)
        if isinstance(v, bool) or not isinstance(v, int) or v <= 0:
            raise ManifestError("bad-limits", f"limits.{fld} must be positive int")
    if lim.max_calls > 10_000 or lim.max_bytes > 10_000_000 or lim.ttl_s > 86_400:
        raise ManifestError("limits-too-large", "limits exceed sane maxima")
    return m


def register_manifest(tool_map: Any, manifest: CapabilityManifest | Mapping[str, Any]) -> Any:
    """Return a NEW ToolMap with the manifest's cell registered (pure copy; no runtime wiring)."""
    from triad.tool_cells import ToolMap
    m = validate_manifest(manifest)
    cell = m.to_tool_cell()
    cells = [c for c in getattr(tool_map, "cells", ()) if c.name != m.cell_id]
    cells.append(cell)
    new_map = ToolMap(cells=tuple(cells))
    new_map.validate()
    return new_map
