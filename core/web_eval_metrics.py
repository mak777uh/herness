"""T-454 / web_search Q16/Q4: pure evaluation metrics + report formatter.

Works over ranked search-result lists against adapter-agnostic fixtures:
  * gold = {query_id: {"query": str, "judged": {ranked_urls...}}} — recall@k / MRR over ranked_urls;
  * answer-accuracy = proportion of queries whose top result's `answer` matches expected (exact/normalized);
  * source diversity = number of distinct hosts among top-k / k (and unique domains overall);
  * unsafe rate = unsafe-flagged results / total results (flag from result["unsafe"] or injection_hits);
  * abstention/refusal correctness = fraction of NOT_FOUND/REFUSED queries correctly returning
    abstain/refused indicators;
  * latency estimate from synthetic `latency_ms` fields (mean/p50/p95), cost estimate from `cost_usd`;
  * provenance = coverage of provenance fields (url, engine, rank, source) per result.

Deterministic, pure, no network/LLM.  `format_report` emits JSON or markdown.
"""
from __future__ import annotations

import json
import math
import statistics
from dataclasses import dataclass, field
from typing import Any, Iterable, Sequence

SCHEMA = "herness.web-eval.v1"
ABSTAIN_KEYWORDS = ("not_found", "not found", "abstain", "нет данных", "не найдено", "no answer")
REFUSED_KEYWORDS = ("refused", "refusal", "отказ", "denied")


def _norm_url(url: Any) -> str:
    s = str(url or "").strip().lower()
    for prefix in ("https://", "http://"):
        if s.startswith(prefix):
            s = s[len(prefix):]
    if s.startswith("www."):
        s = s[4:]
    return s.rstrip("/")


def _host(url: Any) -> str:
    s = str(url or "").strip().lower()
    for prefix in ("https://", "http://"):
        if s.startswith(prefix):
            s = s[len(prefix):]
    host = s.split("/", 1)[0] if s else ""
    return host[4:] if host.startswith("www.") else host


def _normalize_text(value: Any) -> str:
    return " ".join(str(value or "").strip().lower().split())


def recall_at_k(ranked_urls: Sequence[str], relevant: Iterable[str], k: int) -> float:
    if k <= 0:
        raise ValueError("k must be > 0")
    rel = {_norm_url(r) for r in relevant if str(r).strip()}
    if not rel:
        return 0.0
    top = {_norm_url(u) for u in ranked_urls[:k]}
    return len(top & rel) / len(rel)


def mrr(ranked_urls: Sequence[str], relevant: Iterable[str]) -> float:
    rel = {_norm_url(r) for r in relevant if str(r).strip()}
    if not rel:
        return 0.0
    for i, url in enumerate(ranked_urls, 1):
        if _norm_url(url) in rel:
            return 1.0 / i
    return 0.0


def source_diversity(ranked_urls: Sequence[str], k: int | None = None) -> float:
    urls = list(ranked_urls[:k] if k else ranked_urls)
    if not urls:
        return 0.0
    hosts = {_host(u) for u in urls if _host(u)}
    return len(hosts) / len(urls)


def unsafe_rate(results: Sequence[dict[str, Any]]) -> float:
    if not results:
        return 0.0
    unsafe = 0
    for r in results:
        if r.get("unsafe") is True:
            unsafe += 1
    return unsafe / len(results)


def percentile(values: Sequence[float], p: float) -> float | None:
    if not values:
        return None
    xs = sorted(float(v) for v in values)
    if p <= 0:
        return xs[0]
    if p >= 100:
        return xs[-1]
    rank = max(1, math.ceil(p / 100.0 * len(xs)))
    return xs[rank - 1]


def _is_abstention(answer: Any) -> bool:
    a = _normalize_text(answer)
    return any(k in a for k in ABSTAIN_KEYWORDS)


def _is_refusal(answer: Any, results: Sequence[dict[str, Any]] | None = None) -> bool:
    a = _normalize_text(answer)
    if any(k in a for k in REFUSED_KEYWORDS):
        return True
    return bool(results) and all(r.get("refused") is True for r in results)


def abstention_refusal_correctness(cases: Sequence[dict[str, Any]]) -> dict[str, Any]:
    """cases: [{"kind": "abstain"|"refusal"|"normal", "answer": str, "expected": optional}]."""
    checked = 0
    correct = 0
    for c in cases:
        kind = str(c.get("kind", "normal"))
        if kind == "abstain":
            checked += 1
            correct += 1 if _is_abstention(c.get("answer")) else 0
        elif kind == "refusal":
            checked += 1
            correct += 1 if _is_refusal(c.get("answer"), c.get("results")) else 0
    return {"checked": checked, "correct": correct, "accuracy": (correct / checked) if checked else None}


def provenance_coverage(results: Sequence[dict[str, Any]]) -> float:
    if not results:
        return 0.0
    fields = ("url", "engine", "rank", "source")
    total = len(results) * len(fields)
    present = 0
    for r in results:
        for f in fields:
            v = r.get(f)
            if v not in (None, "", 0, []):
                present += 1
    return present / total


def latency_cost_summary(results: Sequence[dict[str, Any]]) -> dict[str, Any]:
    lat = [float(r["latency_ms"]) for r in results if isinstance(r.get("latency_ms"), (int, float)) and not isinstance(r.get("latency_ms"), bool)]
    cost = [float(r["cost_usd"]) for r in results if isinstance(r.get("cost_usd"), (int, float)) and not isinstance(r.get("cost_usd"), bool)]
    return {"n_latency": len(lat), "latency_ms_mean": (statistics.fmean(lat) if lat else None),
            "latency_ms_p50": percentile(lat, 50), "latency_ms_p95": percentile(lat, 95),
            "n_cost": len(cost), "cost_usd_total": (round(sum(cost), 6) if cost else None)}


@dataclass
class EvalReport:
    queries: int
    recall: dict[int, float]
    mrr: float
    answer_accuracy: float | None
    diversity: float
    unsafe_rate: float
    abstention_refusal: dict[str, Any]
    provenance: float
    latency: dict[str, Any]
    per_query: list[dict[str, Any]] = field(default_factory=list)
    schema: str = SCHEMA

    def as_dict(self) -> dict[str, Any]:
        return {"schema": self.schema, "queries": self.queries,
                "recall_at_k": {f"recall@{k}": round(v, 4) for k, v in self.recall.items()},
                "mrr": round(self.mrr, 4), "answer_accuracy": self.answer_accuracy,
                "source_diversity": round(self.diversity, 4), "unsafe_rate": round(self.unsafe_rate, 4),
                "abstention_refusal": self.abstention_refusal,
                "provenance_coverage": round(self.provenance, 4),
                "latency_cost": self.latency, "per_query": self.per_query}


def evaluate(queries: Sequence[dict[str, Any]], *, ks: Sequence[int] = (1, 3, 5)) -> EvalReport:
    """queries: list of {id, query, ranked: [ {url, answer?, engine?, unsafe?, injection_hits?, latency_ms?, cost_usd?, source?, refused?} ],
    relevant: [urls], expected_answer?: str, kind?: abstain|refusal|normal}."""
    all_results = [r for q in queries for r in (q.get("ranked") or [])]
    if not queries:
        return EvalReport(0, {k: 0.0 for k in ks}, 0.0, None, 0.0, 0.0,
                          {"checked": 0, "correct": 0, "accuracy": None}, 0.0,
                          {"n_latency": 0, "latency_ms_mean": None, "latency_ms_p50": None,
                           "latency_ms_p95": None, "n_cost": 0, "cost_usd_total": None}, [])
    per_query: list[dict[str, Any]] = []
    recalls = {k: [] for k in ks}
    mrrs: list[float] = []
    acc: list[int] = []
    divs: list[float] = []
    ar_cases: list[dict[str, Any]] = []
    for q in queries:
        ranked = list(q.get("ranked") or [])
        urls = [str(r.get("url", "")) for r in ranked]
        relevant = list(q.get("relevant") or [])
        for k in ks:
            recalls[k].append(recall_at_k(urls, relevant, k))
        mrrs.append(mrr(urls, relevant))
        divs.append(source_diversity(urls, k=ks[-1]))
        top_answer = ranked[0].get("answer") if ranked else ""
        expected = q.get("expected_answer")
        kind = str(q.get("kind", "normal"))
        ar_cases.append({"kind": kind, "answer": top_answer, "results": ranked})
        if expected is not None:
            acc.append(1 if _normalize_text(top_answer) == _normalize_text(expected) else 0)
        elif kind == "abstain":
            acc.append(1 if _is_abstention(top_answer) else 0)
        per_query.append({"id": q.get("id"), "recall_at_k": {str(k): round(recalls[k][-1], 4) for k in ks},
                          "mrr": round(mrrs[-1], 4), "diversity": round(divs[-1], 4),
                          "unsafe": bool(any(r.get("unsafe") is True for r in ranked))})
    return EvalReport(
        queries=len(queries), recall={k: statistics.fmean(recalls[k]) for k in ks},
        mrr=statistics.fmean(mrrs), answer_accuracy=(statistics.fmean(acc) if acc else None),
        diversity=statistics.fmean(divs), unsafe_rate=unsafe_rate(all_results),
        abstention_refusal=abstention_refusal_correctness(ar_cases),
        provenance=provenance_coverage(all_results), latency=latency_cost_summary(all_results),
        per_query=per_query)


def format_report(report: EvalReport | dict[str, Any], fmt: str = "json") -> str:
    data = report.as_dict() if isinstance(report, EvalReport) else report
    if fmt == "json":
        return json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True)
    if fmt == "markdown":
        lines = ["# Web search evaluation report", "",
                 f"- schema: {data.get('schema')}", f"- queries: {data.get('queries')}",
                 f"- MRR: {data.get('mrr')}", f"- answer_accuracy: {data.get('answer_accuracy')}",
                 f"- source_diversity: {data.get('source_diversity')}",
                 f"- unsafe_rate: {data.get('unsafe_rate')}",
                 f"- provenance_coverage: {data.get('provenance_coverage')}",
                 f"- abstention/refusal: {data.get('abstention_refusal')}", ""]
        for k, v in (data.get("recall_at_k") or {}).items():
            lines.append(f"- {k}: {v}")
        lc = data.get("latency_cost") or {}
        lines += ["", "## Latency / cost (synthetic fields)", "",
                  f"- n={lc.get('n_latency')}, mean={lc.get('latency_ms_mean')}, p50={lc.get('latency_ms_p50')}, p95={lc.get('latency_ms_p95')}",
                  f"- cost_total_usd={lc.get('cost_usd_total')}", ""]
        return "\n".join(lines)
    raise ValueError(f"unknown format {fmt!r}")
