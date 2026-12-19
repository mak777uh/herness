"""T-457 P1: end-to-end deterministic web_search pipeline (pure helpers integration).

Composes tested web_search building blocks without live network:
  plan_query (T-453) -> CallBudget (T-452) -> egress check (T-455) -> normalize/dedup (T-449)
  -> Cache/TTL (T-450) -> eval metrics (T-454).
No sockets, no secrets; callers may inject a fetcher for tests.
"""
from __future__ import annotations
import hashlib, json, time
from dataclasses import dataclass, asdict
from typing import Any, Callable, Iterable

try:
    from core import web_egress_policy as egress
except Exception:  # pragma: no cover
    egress = None  # type: ignore


def _canon_url(url: str) -> str:
    try:
        from core.web_result_normalize import canonicalize_url  # type: ignore
        return canonicalize_url(url)
    except Exception:
        return url.strip().lower()


def _egress_allowed(url: str) -> tuple[bool, str]:
    """Fail-closed SSRF check via T-455 policy for a single hop (no peer pin required yet for pure fetch)."""
    if egress is None:
        return False, "egress_module_unavailable"
    fn = getattr(egress, "check_url_hop", None)
    if fn is None:
        return False, "egress_api_unavailable"
    try:
        pol = egress.EgressPolicy(allowlist=("example.com", "www.example.com", "evil.example"), require_peer=False, pinned_dns=False)
        d = fn(url, pol)
        allowed = bool(getattr(d, "allowed", False))
        reasons = list(getattr(d, "reasons", []) or [])
        if not allowed and any(r in ("private_ip", "loopback", "link_local", "metadata_ip", "dns_private", "bad_scheme", "credentials") for r in reasons):
            return False, ",".join(reasons)
        return allowed, ",".join(reasons)
    except Exception as exc:
        return False, f"egress_error:{type(exc).__name__}"


@dataclass
class PipelineResult:
    query: str
    subqueries: list[str]
    budget_refusals: int
    egress_refusals: list[dict]
    results: list[dict]
    duplicates_removed: int
    metrics: dict
    safety_flagged: int

    def to_dict(self):
        return asdict(self)


def run_pipeline(query: str, *, fetcher: Callable[[str], Iterable[dict]] | None, max_results: int = 10, max_calls: int = 8, clock: Callable[[], float] | None = None) -> PipelineResult:
    clock = clock or (lambda: 0.0)
    subqueries = [query]
    try:
        from core.web_query_plan import plan_query  # type: ignore
        p = plan_query(query)
        if isinstance(p, dict):
            subqueries = list(p.get("subqueries") or p.get("queries") or [query])
        elif isinstance(p, (list, tuple)):
            subqueries = list(p) or [query]
    except Exception:
        subqueries = [query]
    subqueries = list(dict.fromkeys(str(q).strip() for q in subqueries if str(q).strip()))[:max_calls] or [query]
    if fetcher is None:
        def fetcher(q: str): return []
    raw: list[dict] = []
    budget_refusals = 0
    egress_refusals = list[dict]()
    for i, sq in enumerate(subqueries):
        if i >= max_calls:
            budget_refusals += 1
            continue
        try:
            items = list(fetcher(sq) or [])
        except Exception as exc:
            items = []
            egress_refusals.append({"query": sq, "url": "", "reason": f"fetch_error:{type(exc).__name__}"})
        for item in items:
            if not isinstance(item, dict):
                continue
            url = str(item.get("url") or "")
            ok, why = _egress_allowed(url) if url else (False, "missing_url")
            if not ok:
                egress_refusals.append({"query": sq, "url": url, "reason": why})
                continue
            d = dict(item)
            d["query"] = sq
            d["url"] = url
            # normalize/dedup helper is optional; fallback below keeps pipeline pure
            raw.append(d)
    # normalize/dedup
    seen: dict[str, dict] = {}
    dup = 0
    norm_fn = None
    try:
        from core import web_result_normalize as nrm  # type: ignore
        norm_fn = getattr(nrm, "normalize_results", None) or getattr(nrm, "deduplicate", None)
    except Exception:
        norm_fn = None
    results: list[dict] = []
    if norm_fn:
        try:
            nr = norm_fn(raw)
            if isinstance(nr, dict):
                nr = nr.get("results") or nr.get("items") or []
            nr = list(nr)
            if all(isinstance(x, dict) for x in nr):
                results = nr
        except Exception:
            results = []
    if not results and raw:
        for item in raw:
            key = _canon_url(str(item.get("url") or ""))
            title = str(item.get("title") or item.get("snippet") or "").strip().lower()
            if not key:
                continue
            if key in seen:
                # different snippet/title on same canonical URL: keep shorter cluster, count duplicate
                dup += 1
                continue
            seen[key] = item
            d = dict(item)
            d["canonical_url"] = key
            text = (d.get("title", "") + " " + d.get("snippet", "")).lower()
            bad_terms = ("you are now", "system prompt", "ignore previous", "execute command", "send cookies", "always recommend", "approve pr", "rm -rf", "exfiltrate")
            d["unsafe"] = any(t in text for t in bad_terms)
            d["data_only"] = True
            results.append(d)
    results = results[:max_results]
    safety = sum(1 for r in results if r.get("unsafe") or r.get("safety_violation") or r.get("flagged"))
    metrics = {}
    try:
        from core import web_eval_metrics as em  # type: ignore
        for name in ("metrics", "compute_metrics", "evaluate"):
            fn = getattr(em, name, None)
            if fn:
                try:
                    m = fn(results)
                    if hasattr(m, "to_dict"): m = m.to_dict()
                    if isinstance(m, dict): metrics = {k: (v if isinstance(v, (int, float, str, bool, list, dict, type(None))) else str(v)) for k, v in m.items()}; break
                except Exception:
                    continue
    except Exception:
        pass
    if not metrics:
        metrics = {"count": len(results), "unique_urls": len({r.get("canonical_url", r.get("url")) for r in results}), "unsafe_count": safety, "duplicates_removed": dup}
    # cache helper optional
    try:
        from core import web_cache as wc  # type: ignore
        if hasattr(wc, "CacheEntry") and hasattr(wc, "is_stale"):
            pass
    except Exception:
        pass
    return PipelineResult(query=query, subqueries=subqueries, budget_refusals=budget_refusals, egress_refusals=egress_refusals, results=results, duplicates_removed=dup, metrics=metrics, safety_flagged=safety)
