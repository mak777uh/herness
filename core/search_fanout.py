"""T-512 (research prototype): pure weighted fan-out + cross-engine corroboration ranking.

Derived conceptually from the-shop/pi-browser-search (MITNC-1.0; pinned upstream
HEAD consulted 2026-12-19): smooth weighted round-robin (SWRR, nginx algorithm),
cross-engine corroboration ranking above single-engine rank-1, and explicit
degraded/decoy engine reporting. No browser/network/cookie code is copied; this
module is stdlib-only and pure deterministic. Robots/provider-terms gates remain
the caller's responsibility (T-491). Not wired into runtime search yet.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Iterable, Mapping, Sequence
from urllib.parse import urlsplit


class FanoutError(ValueError):
    pass


# Canonical URLs returned by multiple *different* engines corroborate. Multiple
# probes on the same engine do NOT add an extra engine vote.
def _canonical_url(url: str) -> str:
    try:
        p = urlsplit(url.strip())
    except ValueError:
        return url
    scheme = (p.scheme or "https").lower()
    host = (p.hostname or "").lower().removeprefix("www.")
    path = p.path.rstrip("/") or "/"
    query = p.query
    return f"{scheme}://{host}{path}" + (f"?{query}" if query else "")


def _check_weights(weights: Mapping[str, float]) -> dict[str, float]:
    if not weights:
        raise FanoutError("empty-weights")
    out: dict[str, float] = {}
    for name, value in weights.items():
        if isinstance(value, bool) or not isinstance(value, (int, float)) or value < 0:
            raise FanoutError(f"bad-weight:{name}")
        if value > 0:
            out[name] = float(value)
    if not out:
        raise FanoutError("zero-sum-weights")
    return out


def apportion(total: int, weights: Mapping[str, float]) -> dict[str, int]:
    """Hamilton largest-remainder apportionment, quotas sum exactly to `total`."""
    if isinstance(total, bool) or not isinstance(total, int) or total < 0:
        raise FanoutError("bad-total")
    w = _check_weights(weights)
    s = sum(w.values())
    exact = {k: total * v / s for k, v in w.items()}
    bases = {k: int(v) for k, v in exact.items()}
    remaining = total - sum(bases.values())
    order = sorted(w.keys(), key=lambda k: (-(exact[k] - bases[k]), k))
    for k in order[:remaining]:
        bases[k] += 1
    return bases


def smooth_sequence(count: int, weights: Mapping[str, float]) -> list[str]:
    """Deterministic smooth weighted round-robin (nginx algorithm).

    With google:70 duckduckgo:30 over 10 slots returns an interleaved exact 7/3
    allocation, never a random cluster."""
    if isinstance(count, bool) or not isinstance(count, int) or count < 0:
        raise FanoutError("bad-count")
    w = _check_weights(weights)
    names = sorted(w.keys())
    s = sum(w.values())
    current = {k: 0.0 for k in names}
    seq: list[str] = []
    for _ in range(count):
        for k in names:
            current[k] += w[k]
        pick = max(names, key=lambda k: current[k])
        current[pick] -= s
        seq.append(pick)
    return seq


def schedule_probes(probes: Sequence[Mapping[str, Any]], weights: Mapping[str, float]) -> dict[str, Any]:
    """Assign each probe to an eligible engine; report target vs achieved.

    probe keys: id (str), optional engines (iterable of allowed), optional
    filetype (str). An engine that cannot serve the probe is excluded before the
    round-robin; unplaceable probes land in `unplaced`.
    """
    w = _check_weights(weights)
    names = sorted(w.keys(), key=lambda k: (-w[k], k))
    assignments: dict[str, str] = {}
    unplaced: list[str] = []
    # Eligibility-aware smooth round-robin over all engines; re-schedule only eligible
    # engine list for each probe but preserve one deterministic global cursor of SWRR.
    for index, probe in enumerate(probes):
        pid = str(probe.get("id", index))
        allowed = list(probe.get("engines") or names)
        allowed = [e for e in names if e in allowed and e in w]
        if probe.get("filetype"):
            # Without-JS engines may not honour filetype constraints; be conservative.
            narrowed = [e for e in allowed if e != "duckduckgo"]
            if narrowed:
                allowed = narrowed
        if not allowed:
            unplaced.append(pid)
            continue
        sub = {k: w[k] for k in allowed}
        # Global deterministic rotation: shift by number of placeable probes so far.
        placeable_so_far = len(assignments)
        seq = smooth_sequence(placeable_so_far + 1, sub)
        assignments[pid] = seq[-1]
    achieved: dict[str, int] = {k: 0 for k in names}
    for e in assignments.values():
        achieved[e] += 1
    targets = {k: 0 for k in names}
    for v in apportion(len(assignments), w).items():
        targets[v[0]] = v[1]
    return {"assignments": assignments, "targets": targets, "achieved": achieved,
            "unplaced": unplaced}


@dataclass
class Occurrence:
    engine: str
    probe: str
    strategy: str
    position: int
    title: str = ""
    url: str = ""
    snippet: str = ""

    def __post_init__(self) -> None:
        if not self.engine or not self.url:
            raise FanoutError("occurrence-needs-engine-and-url")
        if isinstance(self.position, bool) or not isinstance(self.position, int) or self.position < 1:
            raise FanoutError("position must be positive int")


def corroborate(occurrences: Sequence[Occurrence], *, limit: int | None = None,
                max_per_domain: int | None = None, weights: Mapping[str, float] | None = None,
                recency_sensitive: bool = False, now: int | None = None) -> list[dict[str, Any]]:
    """Rank results by independent-engine corroboration, strategy diversity, and
    log-discounted positions; attach provenance and `corroborated` flag."""
    if not occurrences:
        return []
    by_url: dict[str, dict[str, Any]] = {}
    for occ in occurrences:
        key = _canonical_url(occ.url)
        entry = by_url.get(key)
        if entry is None:
            entry = {"url": key, "title": occ.title, "snippet": occ.snippet,
                     "engines": set(), "strategies": set(), "occurrences": [], "best": occ.position,
                     "_scores": []}
            by_url[key] = entry
        entry["engines"].add(occ.engine)
        entry["strategies"].add(occ.strategy or occ.probe)
        entry["occurrences"].append({"engine": occ.engine, "probe": occ.probe, "strategy": occ.strategy, "position": occ.position})
        entry["best"] = min(entry["best"], occ.position)
        entry["_scores"].append(1.0 / (1.0 + (occ.position - 1) * 0.35))
    w = _check_weights(weights) if weights else {}
    ranked: list[dict[str, Any]] = []
    for key, entry in by_url.items():
        engines = sorted(entry["engines"])
        strategies = sorted(entry["strategies"])
        # Corroboration is strongest signal; position is a small additive component.
        corr = len(engines)
        strat = len(strategies)
        pos_score = sum(entry.pop("_scores"))
        score = corr * 10.0 + strat * 2.5 + pos_score * 0.9
        ranked.append({
            "url": key, "title": entry["title"], "snippet": entry["snippet"],
            "engines": engines, "strategies": strategies, "best_position": entry["best"],
            "occurrences": entry["occurrences"], "corroborated": len(engines) >= 2,
            "score": round(score, 4),
        })
    ranked.sort(key=lambda r: (-r["score"], r["best_position"], r["url"]))
    if max_per_domain:
        hosts = {r["url"]: urlsplit(r["url"]).hostname or "" for r in ranked}
        per_domain: dict[str, int] = {}
        capped: list[dict[str, Any]] = []
        for r in ranked:
            h = hosts[r["url"]]
            if per_domain.get(h, 0) >= max_per_domain:
                continue
            per_domain[h] = per_domain.get(h, 0) + 1
            capped.append(r)
        ranked = capped
    return ranked[:limit] if limit is not None else ranked


def detect_degraded(engine: str, query_terms: Iterable[str], results: Sequence[Mapping[str, Any]], *,
                    weights: Mapping[str, float] | None = None) -> dict[str, Any]:
    """Detect a decoy/degraded engine: a well-formed SERP of unrelated results.

    If engine turns out decoy, its assigned weight is reported as degraded and
    reallocated proportionally to remaining healthy engines (never silently
    absorbed). Terms matching is lexical, deterministic, case-insensitive."""
    terms = {t.lower() for t in query_terms if t}
    if not results:
        return {"engine": engine, "degraded": True, "reason": "empty-results"}
    hits = 0
    for result in results:
        text = " ".join(str(result.get(k, "")) for k in ("title", "snippet", "url")).lower()
        if any(t in text for t in terms):
            hits += 1
    recall = hits / len(results)
    degraded = recall == 0.0  # no lexical trace of the query among results
    out: dict[str, Any] = {"engine": engine, "degraded": degraded, "term_recall": round(recall, 4),
                           "result_count": len(results)}
    if degraded:
        out["reason"] = "unrelated-results"
        if weights:
            w = _check_weights(weights)
            remaining = {k: v for k, v in w.items() if k != engine}
            out["reallocation"] = remaining if remaining else {}
    return out
