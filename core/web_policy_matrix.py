"""T-511 (open-questions Q20/Q23): provider-swap compatibility matrix helper (pure).

When a search engine or browser backend fails or is replaced, the caller needs to know
which capabilities existing code may rely on without reading provider code: a small typed
matrix of backend properties (transport, search, fetch, js, requires_key, allowlist) and
a selection helper that refuses providers lacking a required capability (fail-closed).
"""
from __future__ import annotations
from dataclasses import dataclass, field

CAPABILITIES = ("search", "fetch", "browser_js", "owner_profile", "api_key")

@dataclass(frozen=True)
class ProviderProfile:
    name: str
    capabilities: frozenset[str]
    trust: str = "untrusted"          # untrusted | external_api | owner_profile
    default_enabled: bool = False
    notes: str = ""

    def __post_init__(self):
        for c in self.capabilities:
            if c not in CAPABILITIES:
                raise ValueError(f"unknown capability: {c}")

    def supports(self, capability: str) -> bool:
        return capability in self.capabilities

DEFAULT_PROFILES = (
    ProviderProfile("bing_rss", frozenset({"search", "fetch"}), "untrusted", False, "keyless RSS prototype"),
    ProviderProfile("ddg_html", frozenset({"search", "fetch"}), "untrusted", False, "bot-challenge typed refusal"),
    ProviderProfile("licensed_api", frozenset({"search"}), "external_api", False, "requires owner key"),
    ProviderProfile("headless_playwright", frozenset({"fetch", "browser_js"}), "untrusted", False, "not installed"),
    ProviderProfile("owner_browse", frozenset({"fetch", "browser_js", "owner_profile"}), "owner_profile", False, "explicit consent only"),
)

@dataclass
class ProviderRegistry:
    profiles: dict[str, ProviderProfile] = field(default_factory=dict)

    def add(self, p: ProviderProfile) -> None:
        if p.name in self.profiles: raise ValueError(f"duplicate provider {p.name}")
        self.profiles[p.name] = p

    def select(self, required: set[str] | frozenset[str], *, allow_owner_profile: bool = False,
               enabled: set[str] | None = None) -> list[str]:
        """Candidates supporting ALL required capabilities. Default-disabled providers only
        if explicitly in `enabled`; owner_profile never selected unless allow_owner_profile."""
        req = set(required)
        unknown = req - set(CAPABILITIES)
        if unknown: raise ValueError(f"unknown capabilities: {sorted(unknown)}")
        out = []
        for name, p in sorted(self.profiles.items()):
            if not req.issubset(p.capabilities): continue
            if p.trust == "owner_profile" and not allow_owner_profile: continue
            if not p.default_enabled and (enabled is None or name not in enabled): continue
            out.append(name)
        return out

    def explain(self) -> dict[str, dict]:
        return {n: {"capabilities": sorted(p.capabilities), "trust": p.trust, "default_enabled": p.default_enabled} for n, p in sorted(self.profiles.items())}

def default_registry() -> ProviderRegistry:
    r = ProviderRegistry()
    for p in DEFAULT_PROFILES: r.add(p)
    return r
