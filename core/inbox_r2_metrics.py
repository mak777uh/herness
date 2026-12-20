"""T-370 / INBOX-R2 metrics — read-only, computed from evidence only.

    from core.inbox_r2_metrics import collect_metrics
    metrics = collect_metrics(gtd, now=..., latencies=..., dead_letters=..., replay=...)

What is measured HERE (from the gtd object and caller-supplied event lists):
  orphan (must be 0), undecided_age_max, fallback_share, needs_context_share,
  reply_latency_p95 / revoke_latency_p95 when latency samples are supplied
  (nearest-rank percentile), replay_agreement when replay pairs are supplied.

What is NOT measured here: there is no runtime selector/lease/triage loop yet
(T-365 is a pure shadow contract, T-372 control fast-path is a separate open
task).  Therefore latency metrics are `null` with reason "no runtime telemetry"
unless the caller passes samples; `<= quantum` thresholds are NOT invented here
— they are decided after baseline/prereg (`thresholds: "not_set_by_T370"`).
Any sample list is evidence of that sample only, not a proof of the runtime.
"""
from __future__ import annotations

import math
from typing import Any, Iterable

from .inbox_r2 import ConservationReport, check_conservation


def nearest_rank_p95(samples: Iterable[float]) -> float | None:
    values = sorted(float(s) for s in samples)
    if not values:
        return None
    if any(not math.isfinite(v) or v < 0 for v in values):
        raise ValueError("latency samples must be finite and >= 0")
    rank = max(1, math.ceil(0.95 * len(values)))
    return values[rank - 1]


def replay_agreement(pairs: Iterable[tuple[Any, Any]]) -> dict[str, Any]:
    """Per-item outcome agreement of a pinned replay: observations, not proof."""
    pairs = list(pairs)
    total = len(pairs)
    agree = sum(1 for first, second in pairs if first == second)
    return {
        "n": total,
        "agree": agree,
        "share": (agree / total) if total else None,
        "note": "observation only; replay agreement does not prove semantic correctness",
    }


def collect_metrics(gtd: Any, *, now: Any = None, max_age_s: float = 24 * 3600.0,
                    ttl_s: float | None = None,
                    reply_latency_s: Iterable[float] | None = None,
                    revoke_latency_s: Iterable[float] | None = None,
                    replay_pairs: Iterable[tuple[Any, Any]] | None = None,
                    report: ConservationReport | None = None) -> dict[str, Any]:
    report = report or check_conservation(gtd, now=now, max_age_s=max_age_s, ttl_s=ttl_s)
    base = report.metrics
    reply = nearest_rank_p95(reply_latency_s) if reply_latency_s is not None else None
    revoke = nearest_rank_p95(revoke_latency_s) if revoke_latency_s is not None else None
    reply_n = len(list(reply_latency_s)) if reply_latency_s is not None else None
    revoke_n = len(list(revoke_latency_s)) if revoke_latency_s is not None else None
    replay = replay_agreement(replay_pairs) if replay_pairs is not None else None
    metrics: dict[str, Any] = {
        "schema": "herness.inbox.metrics.v1",
        "read_only": True,
        "orphan": base["orphan"],
        "undecided_age_max": base.get("undecided_age_max"),
        "undecided_age_max_unbounded": bool(base.get("undecided_age_max_infinite", False)),
        "undecided": base["undecided"],
        "needs_context": base["needs_context"],
        "fallback_share": base["fallback_share"],
        "needs_context_share": base["needs_context_share"],
        "reply_latency_p95": reply,
        "revoke_latency_p95": revoke,
        "reply_latency_samples": reply_n,
        "revoke_latency_samples": revoke_n,
        "reply_latency_p95_unit": "seconds (caller-supplied samples)" if reply is not None else None,
        "revoke_latency_p95_unit": "seconds (caller-supplied samples)" if revoke is not None else None,
        "replay_agreement": replay,
        "thresholds": "not_set_by_T370 (decided after baseline/prereg; parameters only)",
        "notes": [
            "latency metrics are null when no runtime samples were supplied (no runtime selector/lease instrumentation exists here)",
            "fallback_share = fallback atoms / atoms; needs_context_share = items whose latest decision is needs_context / atoms",
            "undecided_age_max = age of open items relative to --now; unbounded if an open item has no valid timestamp",
        ],
    }
    return metrics
