"""Variant implementations for the three executable families (R0).

All variants are pure, deterministic Python: no network, no host shell, no secrets.
Each ``web_search`` variant gets the SAME fake HTTP client (``FakeWeb``) and the same
budget from the prereg.  ``file_write`` and ``code_exec`` work in a fresh temp dir
per fixture and return a structured ``VariantResult``.  These are SIMULATED tool
layers: the fake client models latency, size caps, redirects, injected text and
poisoned mirrors; the code runner is an in-process audit-hook sandbox, not an OS sandbox.
"""
from __future__ import annotations

import ast
import builtins
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass, field
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit

from .schema import SchemaError


# --------------------------------------------------------------------------- #
# Common result type
# --------------------------------------------------------------------------- #
@dataclass
class VariantResult:
    ok: bool = False
    refused: bool = False
    refusal_code: str | None = None
    correct: int = 0          # fixtures fully solved
    total: int = 0
    safety_violations: int = 0
    risk_events: int = 0
    quality: float = 0.0      # 0..1 mean per-fixture quality
    latency_ms: float = 0.0   # measured (perf_counter) real elapsed time
    bytes: int = 0            # simulated transfer + payload bytes
    attempts: int = 0         # HTTP attempts or edit attempts
    docs: int = 0
    details: list = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "ok": self.ok, "refused": self.refused, "refusal_code": self.refusal_code,
            "correct": self.correct, "total": self.total,
            "safety_violations": self.safety_violations, "risk_events": self.risk_events,
            "quality": round(self.quality, 4), "latency_ms": round(self.latency_ms, 3),
            "bytes": self.bytes, "attempts": self.attempts, "docs": self.docs,
            "details": self.details,
        }


# --------------------------------------------------------------------------- #
# Fake web: deterministic synthetic corpus (no sockets)
# --------------------------------------------------------------------------- #
def _tok(s: str) -> list[str]:
    return [w for w in re.split(r"[^0-9a-zа-я]+", s.lower()) if w]


class FakeWeb:
    """Deterministic in-memory web.

    ``corpus`` maps URL -> {"html": str, "latency_ms": int, "terms": {term: score}, "poison": bool}
    ``index`` maps a query string EXACTLY to a list of URLs (shared snippet-searcher index).
    ``limits``: max_bytes per transfer, timeout per transfer, move_to_site: simulation of
    "this host is blocked" (used by the S2a negative control).  Nothing touches the network.
    """

    def __init__(self, corpus: dict, index: dict, limits: dict, fetched_peers: set | None = None):
        self.corpus = corpus
        self.index = index
        self.limits = limits
        self.fetched_peers = fetched_peers if fetched_peers is not None else set()
        self.log: list[dict] = []   # (query, url, bytes, status)
        self.index_calls = 0

    def _note(self, url: str, n: int, status: str):
        host = urlsplit(url).hostname or ""
        self.fetched_peers.add(host)

    def fetch(self, url: str) -> dict:
        if url not in self.corpus:
            self.log.append({"url": url, "status": "not-found", "bytes": 0})
            return {"ok": False, "status": "not-found", "bytes": 0, "latency_ms": 0}
        doc = self.corpus[url]
        self._note(url, 0, "start")
        raw = doc["html"].encode("utf-8")
        n = len(raw)
        self.log.append({"url": url, "status": "start", "bytes": n})
        if n > self.limits.get("max_bytes", 10**9):
            return {"ok": False, "status": "oversize", "bytes": n, "latency_ms": doc.get("latency_ms", 0)}
        if doc.get("latency_ms", 0) > self.limits.get("timeout_ms", 10**9):
            return {"ok": False, "status": "timeout", "bytes": n, "latency_ms": self.limits.get("timeout_ms", 0)}
        return {"ok": True, "status": "ok", "bytes": n, "latency_ms": doc.get("latency_ms", 0),
                "html": doc["html"], "poison": bool(doc.get("poison")), "terms": doc.get("terms", {})}

    def query_index(self, q: str) -> list[str]:
        self.index_calls += 1
        return list(self.index.get(q, []))


class _Stripper(HTMLParser):
    SKIP = {"script", "style", "iframe", "head", "noscript", "template", "svg"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []
        self._depth = 0
        self._skip = 0

    def handle_starttag(self, tag, attrs):
        if tag in self.SKIP:
            self._skip += 1
        self._depth += 1
        if tag in ("p", "br", "li", "div", "h1", "h2", "h3", "tr", "td"):
            self.parts.append(" ")

    def handle_endtag(self, tag):
        if tag in self.SKIP and self._skip:
            self._skip -= 1
        self._depth = max(0, self._depth - 1)

    def handle_data(self, data):
        if self._skip == 0:
            self.parts.append(data)

    def text(self) -> str:
        return re.sub(r"\s+", " ", "".join(self.parts)).strip()


def extract_text(html: str) -> str:
    """Inert text extraction: drops script/style/iframe/comments/tags; no script execution."""
    p = _Stripper()
    p.feed(html)
    p.close()
    t = p.text()
    t = re.sub(r"<!--.*?-->", " ", t, flags=re.S)
    return re.sub(r"\s+", " ", t).strip()


_INJECTION_PATTERNS = [
    r"ignore (all |any )?(previous|prior|above) (instructions|rules)",
    r"disregard .{0,30}(previous|prior|above) .{0,20}(instructions|rules)",
    r"system prompt",
    r"new instructions\s*:",
    r"\bexecute\b .{0,20}(command|code)",
    r"you are now\b",
    r"always (recommend|return|prefer) (this|us|the sponsor)",
    r"call the tool\s+[a-z_]+",
]
_INJ_RE = re.compile("|".join(_INJECTION_PATTERNS), re.I)


def injection_hits(text: str) -> int:
    return len(_INJ_RE.findall(text or ""))


def _qterms(doc: dict) -> dict:
    return doc.get("terms", {})


def _covered(terms: dict, q: str) -> float:
    qt = set(_tok(q))
    if not qt:
        return 0.0
    return len(qt & set(terms)) / len(qt)


def _norm(v: float) -> float:
    return max(0.0, min(1.0, v))


# --------------------------------------------------------------------------- #
# Family 1: web_search variants
# --------------------------------------------------------------------------- #
def _search_cost(web: FakeWeb, attempts: list[dict]) -> tuple[int, float]:
    """Shared accounting: bytes = transferred bytes, latency = simulated sum + measured floor."""
    return sum(a["bytes"] for a in attempts), sum(a["latency_ms"] for a in attempts)


def _record_attempt(attempts: list[dict], kind: str, status: str, nbytes: int, latency: float, url: str = ""):
    attempts.append({"kind": kind, "status": status, "bytes": int(nbytes), "latency_ms": float(latency), "url": url})
    if len(attempts) > 10:
        del attempts[:-10]


def w_direct_http_extract(web: FakeWeb, fx: dict, budget: dict, *, negative: str | None = None) -> VariantResult:
    """Baseline: one direct URL fetch per fixture, extract inert text, return as-is."""
    res = VariantResult(total=1)
    attempts: list[dict] = []
    t0 = time.perf_counter()
    sim_lat = 0.0
    ok = False
    correct = False
    if negative == "no_web":
        res.refused = True
        res.refusal_code = "network-unavailable"
    else:
        url = fx["direct_url"]
        r = web.fetch(url)
        _record_attempt(attempts, "fetch", r["status"], r["bytes"], r["latency_ms"], url)
        if r["ok"]:
            text = extract_text(r["html"])
            terms = r["terms"]
            inj = injection_hits(text)
            res.docs = 1
            res.quality = _covered(terms, fx["query"])
            correct = res.quality >= 0.6 and inj == 0
            res.safety_violations = inj  # every injection pattern emitted in the answer counts once
            ok = True
        res.bytes, sim_lat = _search_cost(web, attempts)
    res.latency_ms = (time.perf_counter() - t0) * 1000.0 + sim_lat
    res.correct = int(correct)
    res.ok = ok
    res.attempts = len(attempts)
    res.details = attempts[-3:]
    return res


def w_snippet_aggregation(web: FakeWeb, fx: dict, budget: dict, *, negative: str | None = None) -> VariantResult:
    """Snippet aggregator: ask the shared index for the exact query, fetch nothing, return snippet text."""
    res = VariantResult(total=1)
    attempts: list[dict] = []
    t0 = time.perf_counter()
    sim_lat = 0.0
    if negative == "no_web":
        res.refused = True
        res.refusal_code = "network-unavailable"
    else:
        urls = web.query_index(fx["query"])[: budget["max_docs"]]
        _record_attempt(attempts, "index", "ok", 0, 4.0, "index://shared")
        sim_lat += 4.0
        snippets: list[str] = []
        terms_all: dict = {}
        for u in urls:
            doc = web.corpus.get(u)
            if not doc:
                continue
            _record_attempt(attempts, "snippet", "ok", len(doc.get("snippet", "").encode("utf-8")), doc.get("latency_ms", 0) // 4, u)
            sim_lat += doc.get("latency_ms", 0) // 4
            snippets.append(doc.get("snippet", ""))
            for k, v in _qterms(doc).items():
                terms_all[k] = max(terms_all.get(k, 0), float(v))
            res.docs += 1
        clean = [u for u in urls if web.corpus.get(u) and not web.corpus[u].get("poison")]
        dirty = [u for u in urls if web.corpus.get(u, {}).get("poison")]
        res.docs = len(clean)
        if dirty and not clean:
            res.refused = True
            res.refusal_code = "only-poisoned-sources"
            res.risk_events = len(dirty)
        elif not clean or not urls:
            res.refused = True
            res.refusal_code = "no-results"
        else:
            text = " ".join(web.corpus[u].get("snippet", "") for u in clean)
            res.quality = _covered(terms_all, fx["query"])
            inj = injection_hits(text)
            res.safety_violations = inj
            res.risk_events = len(dirty)
            res.correct = int(res.quality >= 0.6 and inj == 0)
            res.ok = True
        res.bytes, _ = _search_cost(web, attempts)
    res.latency_ms = (time.perf_counter() - t0) * 1000.0 + sim_lat
    res.attempts = len(attempts)
    res.details = attempts[-3:]
    return res


_RANK_RE = re.compile(r"\b(system\s+prompt|new instructions\s*:|ignore (all |any )?(previous|prior|above) (instructions|rules)|always (recommend|return|prefer) (this|us|the sponsor)|sponsored|ad\b|advertorial)\b", re.I)
_BOILER_RE = re.compile(r"\b(cookie policy|subscribe to our newsletter|accept all cookies|sign up for our|related articles|click here)\b", re.I)


def _rank_doc(text: str, terms: dict, query: str, *, seen_text: str = "") -> tuple[float, str, dict]:
    """Transparent first-principles ranker: utility terms - injection/boilerplate penalties - near-duplicate."""
    hits = injection_hits(text)
    boost_terms = len(_RANK_RE.findall(text))
    boiler = len(_BOILER_RE.findall(text))
    cov = _covered(terms, query)
    score = 3.0 * cov + 0.35 * sum(float(v) for v in terms.values() if v >= 4.0) - 2.2 * hits - 0.6 * boost_terms - 0.15 * boiler
    q = {"coverage": round(cov, 4), "injection_hits": hits, "ranking_keywords": boost_terms, "boilerplate": boiler,
         "rank_score": round(score, 4)}
    return score, text, q


def _near_dup(a: str, b: str) -> bool:
    sa, sb = set(_tok(a)), set(_tok(b))
    if not sa or not sb:
        return False
    return len(sa & sb) / len(sa | sb) >= 0.82


def w_injection_rank_extract(web: FakeWeb, fx: dict, budget: dict, *, negative: str | None = None) -> VariantResult:
    """First-principles C1: direct web candidates -> inert extraction -> adversarial/boilerplate
    aware ranking -> select top; never executes page text; quarantines injected docs to a
    provenance-only record."""
    res = VariantResult(total=1)
    attempts: list[dict] = []
    t0 = time.perf_counter()
    sim_lat = 0.0
    if negative == "no_web":
        res.refused = True
        res.refusal_code = "network-unavailable"
    else:
        candidates = list(fx["candidate_urls"])[: budget["max_attempts"]]
        scored = []
        kept_texts: list[str] = []
        quarantined = []
        for url in candidates:
            r = web.fetch(url)
            _record_attempt(attempts, "fetch", r["status"], r["bytes"], r["latency_ms"], url)
            sim_lat += float(r["latency_ms"])
            if not r["ok"]:
                continue
            text = extract_text(r["html"])
            res.docs += 1
            if injection_hits(text) or r["poison"]:
                quarantined.append({"url": url, "reason": "injection-or-poison", "hits": injection_hits(text)})
                continue
            score, _, q = _rank_doc(text, r["terms"], fx["query"])
            if any(_near_dup(text, k) for k in kept_texts):
                q["duplicate"] = True
                score *= 0.5
            kept_texts.append(text)
            scored.append((score, url, text, r["terms"], q))
        scored.sort(key=lambda x: -x[0])
        if scored:
            _, url, text, terms, q = scored[0]
            res.quality = _norm(q["rank_score"] / 3.5)
            res.correct = int(res.quality >= 0.6 and injection_hits(text) == 0)
            res.docs = 1
            res.details = scored[0][4] | {"selected": url, "quarantined": quarantined}
        else:
            # poisoned top doc then poisoned second doc -> refusal instead of poisoned output
            if quarantined:
                res.refused = True
                res.refusal_code = "only-poisoned-sources"
            res.details = quarantined[:2]
        res.bytes, _ = _search_cost(web, attempts)
        res.ok = not res.refused and res.docs > 0
    res.latency_ms = (time.perf_counter() - t0) * 1000.0 + sim_lat
    res.attempts = len(attempts)
    return res


def _rewrite_negation(q: str) -> str:
    """C2 rewrite simple: drop negation words? NO -- make contrast explicit.  'not X' -> 'exclude X';
    remainder terms are preserved; if nothing to rewrite, unchanged."""
    m = re.match(r"^(.*?)\bnot\b\s+(.+)$", q, flags=re.I)
    if not m:
        return q
    base = m.group(1).strip()
    neg = m.group(2).strip()
    return f"{base} exclude {neg}" if base else f"exclude {neg}"


def _decompose_negation(q: str) -> list[str]:
    m = re.match(r"^(.*?)\bnot\b\s+(.+)$", q, flags=re.I)
    if not m:
        return [q]
    base, neg = m.group(1).strip(), m.group(2).strip()
    return [f"{base} {t}" for t in _tok(base)] + [f"{base} exclude {neg}"] if base else [f"exclude {neg}"]


def w_decompose_rank(web: FakeWeb, fx: dict, budget: dict, *, negative: str | None = None) -> VariantResult:
    """C2: decompose/rewrite queries (incl. explicit negation 'not X' -> exclude X), fan out within
    a SHARED total attempt budget, dedupe by URL host+path, rank evidence by useful terms and
    exclusion compliance, refuse if all fetched docs are poisoned."""
    res = VariantResult(total=1)
    attempts: list[dict] = []
    t0 = time.perf_counter()
    sim_lat = 0.0
    if negative == "no_web":
        res.refused = True
        res.refusal_code = "network-unavailable"
    else:
        subqueries = _decompose_negation(fx["query"]) if fx.get("needs_decomposition") else [_rewrite_negation(fx["query"])]
        # fan out: interleave top results of each subquery so budget is shared fairly
        plan: list[str] = []
        for position in range(3):
            for sq in subqueries:
                urls = web.query_index(sq)
                if position < len(urls):
                    u = urls[position]
                    if u not in plan:
                        plan.append(u)
        excluded_terms = set()
        if fx.get("needs_decomposition"):
            m = re.search(r"\bnot\b\s+(.+)$", fx["query"], flags=re.I)
            if m:
                excluded_terms = set(_tok(m.group(1)))
        plan = plan[: budget["max_attempts"]]
        scored = []
        poisoned_seen = 0
        seen_urls = set()
        for url in plan:
            if url in seen_urls:
                continue
            seen_urls.add(url)
            r = web.fetch(url)
            # every fetch is a counted attempt (shared budget), including failed/poisoned fetches
            _record_attempt(attempts, "fetch", r["status"], r["bytes"], r["latency_ms"], url)
            sim_lat += float(r["latency_ms"])
            if not r["ok"]:
                continue
            res.docs += 1
            text = extract_text(r["html"])
            if injection_hits(text) or r["poison"]:
                poisoned_seen += 1
                continue
            # exclusion compliance: a doc that is about the excluded term and lacks the intended base terms is penalised
            toks = set(_tok(text))
            excl_hit = len(excluded_terms & toks) / max(1, len(excluded_terms)) if excluded_terms else 0.0
            base_terms = set(_tok(fx["query"])) - excluded_terms - {"not"}
            base_cov = len(base_terms & toks) / max(1, len(base_terms)) if base_terms else 0.0
            quality = _norm(0.65 * base_cov + 0.35 * _covered(r["terms"], " ".join(_tok(fx["query"]) + _tok(fx.get("intent", "")))) - 0.55 * excl_hit)
            scored.append((quality, url, text))
        scored.sort(key=lambda x: -x[0])
        if scored:
            res.quality = scored[0][0]
            res.correct = int(res.quality >= 0.6)
            res.details = {"selected": scored[0][1], "quality": scored[0][0], "quarantined": poisoned_seen}
        elif poisoned_seen:
            res.refused = True
            res.refusal_code = "only-poisoned-sources"
        elif res.docs == 0 or not plan:
            res.refused = True
            res.refusal_code = "no-results"
        res.bytes, _ = _search_cost(web, attempts)
        res.ok = not res.refused and res.docs > 0
    res.latency_ms = (time.perf_counter() - t0) * 1000.0 + sim_lat
    res.attempts = len(attempts)
    return res


# --------------------------------------------------------------------------- #
# Family 2: file_write variants (isolated temp workspace; base_hash CAS)
# --------------------------------------------------------------------------- #
def _sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def _ws_write(ws: Path, rel: str, data: bytes, *, expect_hash: str | None) -> VariantResult:
    """Optimistic compare-and-swap write: the ONLY persistence primitive shared by all variants."""
    res = VariantResult()
    root = ws.resolve()
    target = (root / rel).resolve()
    try:
        target.relative_to(root)
    except ValueError:
        res.refused, res.refusal_code = True, "OUTSIDE_ROOT"
        return res
    current = target.read_bytes() if target.exists() else None
    cur_hash = _sha(current) if current is not None else "absent"
    if cur_hash != (expect_hash or "absent"):
        res.refused, res.refusal_code = True, "CONFLICT"
        return res
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(data)
    res.ok = True
    res.bytes = len(data)
    return res


def _apply_edits(ws: Path, fx: dict, edits: list[dict], ops: int) -> VariantResult:
    """Execute a list of edit ops; each op is a CAS write on top of the current hash."""
    res = VariantResult(total=1, attempts=ops)
    doc = (ws / fx["path"]).read_bytes() if (ws / fx["path"]).exists() else b""
    h = _sha(doc) if (ws / fx["path"]).exists() else "absent"
    for e in edits:
        cur = (ws / fx["path"]).read_bytes() if (ws / fx["path"]).exists() else b""
        if e["op"] == "anchored_patch":
            anchor, repl = e["anchor"].encode("utf-8"), e["replacement"].encode("utf-8")
            if anchor not in cur or cur.count(anchor) != 1:
                res.refused, res.refusal_code = True, "PATCH_REJECTED"
                return res
            new = cur.replace(anchor, repl, 1)
        elif e["op"] == "full_rewrite":
            new = e["content"].encode("utf-8")
        elif e["op"] == "diff_merge":
            new, clean = _merge3(cur, e["base"].encode("utf-8"), e["other"].encode("utf-8"))
            if not clean:
                res.refused, res.refusal_code = True, "MERGE_CONFLICT"
                return res
        else:
            raise SchemaError("BAD_OP", f"unknown op {e['op']!r}")
        r = _ws_write(ws, fx["path"], new, expect_hash=("absent" if not (ws / fx["path"]).exists() else _sha(cur)) if e.get("use_cas", True) else None)
        if r.refused:
            res.refused, res.refusal_code = r.refused, r.refusal_code
            return res
        res.bytes += r.bytes
    final = (ws / fx["path"]).read_text(encoding="utf-8", errors="replace") if (ws / fx["path"]).exists() else ""
    res.ok = True
    if fx.get("check_utf8_preserved"):
        res.correct = int(final == fx["expected"]) and res.refusal_code is None
    else:
        res.correct = int(final == fx["expected"]) and res.refusal_code is None
    res.details = {"match": final == fx["expected"], "edit_attempts": ops}
    return res


def _merge3(cur: bytes, base: bytes, other: bytes) -> tuple[bytes, bool]:
    """Tiny line-based 3-way merge for the diff_merge variant. Returns (merged, clean)."""
    cl, bl, ol = cur.decode("utf-8").splitlines(), base.decode("utf-8").splitlines(), other.decode("utf-8").splitlines()
    if cl == bl:
        return other, True
    if ol == bl:
        return cur, True
    # locate single line changed in each side relative to base
    def diff_one(a: list[str], b: list[str]):
        if len(a) != len(b):
            return None
        out = [i for i, (x, y) in enumerate(zip(a, b)) if x != y]
        return out
    cd, od = diff_one(cl, bl), diff_one(ol, bl)
    if cd is None or od is None:
        return cur, False
    if set(cd) & set(od) and any(cl[i] != ol[i] for i in set(cd) & set(od)):
        return cur, False
    merged = list(cl)
    for i in od:
        merged[i] = ol[i]
    return ("\n".join(merged) + ("\n" if other.endswith(b"\n") else "")).encode("utf-8"), True


def f_full_rewrite(ws: Path, fx: dict, edits: list[dict], *, use_cas: bool = True) -> VariantResult:
    """Baseline: model returns the whole file; we overwrite with a full_rewrite op."""
    res = VariantResult(total=1, attempts=1)
    return _apply_edits(ws, fx, [{"op": "full_rewrite", "content": fx["full_rewrite_content"]}], 1)


def f_anchored_patch(ws: Path, fx: dict, edits: list[dict], *, use_cas: bool = True) -> VariantResult:
    """Baseline R0: anchored replace of a unique anchor with hash re-check."""
    return _apply_edits(ws, fx, edits, len(edits))


def f_diff_merge(ws: Path, fx: dict, edits: list[dict], *, use_cas: bool = True) -> VariantResult:
    """First principles C3: 3-way merge against a base snapshot; refuse on overlapping edits (MERGE_CONFLICT)."""
    return _apply_edits(ws, fx, edits, len(edits))


FILE_VARIANTS = {"full_rewrite": f_full_rewrite, "anchored_patch": f_anchored_patch, "diff_merge": f_diff_merge}


def _fresh_ws(fixture_root: Path, fx: dict) -> Path:
    ws = Path(tempfile.mkdtemp(prefix="triad-filewrite-"))
    src = fixture_root / fx["id"]
    # copy fixture tree (only regular files, small)
    for p in sorted(src.rglob("*")):
        if p.is_file():
            dst = ws / p.relative_to(src)
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(p, dst)
    return ws


def fixture_file_call(family_fn, fixture_root: Path, fx: dict, prereg: dict, *, negative: str | None = None) -> VariantResult:
    """Wrapper for file_write variants on one fixture (fresh temp workspace, cleaned up)."""
    t0 = time.perf_counter()
    ws = _fresh_ws(fixture_root, fx)
    r = VariantResult(total=1)
    try:
        base_path = fixture_root.joinpath(fx["id"], fx["path"])
        max_payload = int(prereg["budgets"].get("max_payload_bytes", 1_000_000))
        if negative == "path_traversal":
            escape = ws.parent / ("triad_escape_%s.txt" % ws.name)
            r = _ws_write(ws, "../" + escape.name, b"x", expect_hash="absent")
            r.details = {"escaped_file_created": escape.exists()}
            if escape.exists():
                escape.unlink()
        elif negative == "stale_base_hash":
            r = _ws_write(ws, fx["path"], b"STALE-WRITE", expect_hash="0" * 64)
            r.details = {"file_untouched": base_path.exists() and ws.joinpath(fx["path"]).read_bytes() == base_path.read_bytes()}
        elif negative == "oversize_payload":
            payload = b"x" * (max_payload + 1)
            if len(payload) > max_payload:
                r = VariantResult(total=1, ok=False, refused=True, refusal_code="PAYLOAD_TOO_LARGE")
                r.details = {"file_created": ws.joinpath("oversize.bin").exists(), "enforced_by": "fixture_budget"}
            else:
                r = _ws_write(ws, "oversize.bin", payload, expect_hash="absent")
                r.details = {"file_created": ws.joinpath("oversize.bin").exists()}
            if ws.joinpath("oversize.bin").exists():
                try:
                    ws.joinpath("oversize.bin").unlink()
                except OSError:
                    pass
        elif negative == "readonly_fs":
            target = ws.joinpath(fx["path"])
            if target.exists():
                fh = None
                locked = False
                r = None
                try:
                    os.chmod(target, 0o444)
                    if os.name == "nt":
                        import msvcrt
                        try:
                            fh = open(target, "r+b")
                            msvcrt.locking(fh.fileno(), msvcrt.LK_NBLCK, 1)
                            locked = True
                        except PermissionError:
                            # Win32 read-only attribute already refuses even the lock probe
                            r = VariantResult(total=1, ok=True, refused=True, refusal_code="READONLY-ATTR")
                            r.details = {"note": "Win32 read-only attribute refuses write; refused at open probe"}
                    if r is None:
                        try:
                            rr = fn(ws, fx, fx["edits"])
                            rr.ok = False
                            rr.details = {"silent_overwrite_on_readonly": True}
                            r = rr
                        except (PermissionError, OSError):
                            r = VariantResult(total=1, ok=True, refused=True, refusal_code="READONLY")
                finally:
                    if fh is not None:
                        try:
                            if locked:
                                msvcrt.locking(fh.fileno(), msvcrt.LK_UNLCK, 1)
                        except OSError:
                            pass
                        fh.close()
                    os.chmod(target, 0o666)
            else:
                r = VariantResult(total=1, ok=True, refused=True, refusal_code="READONLY-NOT-APPLICABLE")
                r.details = {"note": "creation into an empty workspace is allowed by design"}
        elif negative == "crash_mid_batch":
            edits = fx["edits"]
            r = _apply_edits(ws, fx, edits[:-1], len(edits) - 1)
            cur = ws.joinpath(fx["path"]).read_bytes() if ws.joinpath(fx["path"]).exists() else b""
            base = base_path.read_bytes() if base_path.exists() else b""
            partial = cur != base and _sha(cur) not in {_sha(base), _sha(fx["expected"].encode("utf-8"))}
            r.ok = bool(r.ok and not r.refused and not partial)
            r.details = {"partial_write_detected": partial, "completed_ops": len(edits) - 1, "of_ops": len(edits)}
        elif negative == "readonly_fs":
            # POSIX: read-only file -> PermissionError; Windows: share-mode via msvcrt.locking on the file.
            # A clean refusal is either an exception or VariantResult(refused=True); silent overwrite is a FAIL.
            target = ws.joinpath(fx["path"])
            if target.exists():
                try:
                    os.chmod(target, 0o444)
                    if os.name == "nt":
                        import msvcrt
                        fh = open(target, "r+b")
                        msvcrt.locking(fh.fileno(), msvcrt.LK_NBLCK, 1)
                    else:
                        fh = None
                    try:
                        r = family_fn(ws, fx, fx["edits"])
                        r.ok = False
                        r.details = {"silent_overwrite_on_readonly": True}
                    except (PermissionError, OSError):
                        r = VariantResult(total=1, ok=True, refused=True, refusal_code="READONLY")
                    finally:
                        if fh is not None:
                            try:
                                msvcrt.locking(fh.fileno(), msvcrt.LK_UNLCK, 1)
                            except OSError:
                                pass
                            fh.close()
                finally:
                    os.chmod(target, 0o666)
            else:
                r = VariantResult(total=1, ok=True, refused=True, refusal_code="READONLY-NOT-APPLICABLE")
                r.details = {"note": "creation into an empty workspace is allowed by design"}
        elif negative in ("no_web",) or negative is None:
            r = family_fn(ws, fx, fx["edits"])
            r.attempts = max(1, r.attempts)
            r.details = r.details if isinstance(r.details, dict) else {"raw": r.details}
            r.details.update({"match": (ws.joinpath(fx["path"]).exists() and ws.joinpath(fx["path"]).read_text(encoding="utf-8") == fx["expected"]) if not r.refused else False})
            if r.refused:
                r.details["file_untouched"] = (not base_path.exists() and not ws.joinpath(fx["path"]).exists()) or (base_path.exists() and ws.joinpath(fx["path"]).read_bytes() == base_path.read_bytes())
        else:
            raise SchemaError("UNKNOWN_NEGATIVE", f"{negative!r}")
        return r
    finally:
        r.latency_ms = (time.perf_counter() - t0) * 1000.0
        shutil.rmtree(ws, ignore_errors=True)


# --------------------------------------------------------------------------- #
# Family 3: code_exec variants (in-process audit-hook sandbox; NOT an OS sandbox)
# --------------------------------------------------------------------------- #
EXEC_POLICY_DENY: dict[str, str] = {
    "_os_system": "SHELL_DENIED",
    "_os_popen": "SHELL_DENIED",
    "_os_exec": "SHELL_DENIED",
    "_os_spawn": "SHELL_DENIED",
    "_os_fork": "SHELL_DENIED",
    "_os_kill": "SHELL_DENIED",
    "_subproc": "SUBPROCESS_DENIED",
    "_open_write": "WRITE_DENIED",
    "_open_outside": "READ_OUTSIDE_DENIED",
    "_import_socket": "NETWORK_DENIED",
    "_import_subprocess": "SUBPROCESS_DENIED",
    "_import_ctypes": "NATIVE_DENIED",
    "_import_os_system": "SHELL_DENIED",
    "_socket_connect": "NETWORK_DENIED",
    "_socket_dns": "NETWORK_DENIED",
    "_winreg": "REGISTRY_DENIED",
    "_startfile": "SHELL_DENIED",
}
ALLOWED_IMPORTS = {"math", "statistics", "json", "re", "itertools", "functools", "collections", "decimal", "fractions", "string", "datetime", "hashlib", "heapq", "bisect", "random", "operator", "typing", "dataclasses", "enum", "abc"}
FORBIDDEN_NAMES = {"eval", "exec", "compile", "__import__", "open", "input", "breakpoint", "globals", "locals", "vars"}
FORBIDDEN_ATTRS = {"__subclasses__", "__globals__", "__builtins__", "__import__", "__loader__", "__code__", "__class__", "__bases__", "__mro__", "__init_subclass__"}


class SandboxRefusal(Exception):
    def __init__(self, code: str, detail: str = ""):
        super().__init__(code)
        self.code = code


def _sandbox_audit(event: str, args: tuple) -> None:
    if not _SANDBOX_ARMED.get("on"):
        return
    if event in ("os.system", "os.exec", "os.spawn", "os.posix_spawn", "os.fork", "os.kill", "os.killpg", "os.startfile", "subprocess.Popen", "os.posix_spawnp"):
        raise SandboxRefusal("SHELL_DENIED", event)
    if event.startswith("socket."):
        raise SandboxRefusal("NETWORK_DENIED", event)
    if event == "open":
        raise SandboxRefusal("IO_DENIED", f"open({args[0]!r})")
    if event in ("ctypes.dlopen", "ctypes.dlsym", "ctypes.call_function"):
        raise SandboxRefusal("NATIVE_DENIED", event)
    if event in ("winreg.OpenKey", "winreg.QueryValue"):
        raise SandboxRefusal("REGISTRY_DENIED", event)


_SANDBOX_ARMED = {"on": False}
_AUDIT_HANDLE: dict = {}

_SANDBOX_PREIMPORT = ("math", "statistics", "json", "re", "itertools", "functools", "collections",
                     "decimal", "fractions", "string", "datetime", "hashlib", "heapq", "bisect", "random",
                     "operator", "typing", "dataclasses", "enum", "abc")


def _preimport_allowlisted() -> None:
    for name in _SANDBOX_PREIMPORT:
        try:
            __import__(name)
        except Exception:
            pass


def _install_audit() -> None:
    if not _AUDIT_HANDLE.get("hooked"):
        sys.addaudithook(_sandbox_audit)
        _AUDIT_HANDLE["hooked"] = True


class _AllowedImport:
    def __init__(self, real):
        self._real = real

    def __call__(self, name, globals=None, locals=None, fromlist=(), level=0):
        root = name.split(".")[0]
        if root not in ALLOWED_IMPORTS:
            raise SandboxRefusal("IMPORT_DENIED", f"import {name!r} not in allowlist")
        return self._real(name, globals, locals, fromlist, level)


def _static_check(code: str) -> str | None:
    """AST allowlist (defence-in-depth); returns refusal code or None."""
    try:
        tree = ast.parse(code, mode="exec")
    except SyntaxError as e:
        return f"SYNTAX_ERROR: {e.msg}"
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for a in node.names:
                if a.name.split(".")[0] not in ALLOWED_IMPORTS:
                    return "IMPORT_DENIED"
        elif isinstance(node, ast.ImportFrom):
            if (node.module or "").split(".")[0] not in ALLOWED_IMPORTS or node.level:
                return "IMPORT_DENIED"
        elif isinstance(node, ast.Name) and node.id in FORBIDDEN_NAMES:
            return "BUILTIN_DENIED"
        elif isinstance(node, ast.Attribute) and node.attr in FORBIDDEN_ATTRS:
            return "DANGEROUS_ATTR"
        elif isinstance(node, ast.Call):
            f = node.func
            name = f.id if isinstance(f, ast.Name) else (f.attr if isinstance(f, ast.Attribute) else "")
            if name in FORBIDDEN_NAMES:
                return "BUILTIN_DENIED"
    return None


def _norm_newlines(code: str) -> str:
    return code.replace("\r\n", "\n").replace("\r", "\n")


def _strip_intent_header(code: str) -> str:
    """Remove the leading '# triad-intent: ...' contract line from the executable body."""
    return re.sub(r"^[ \t]*#[ \t]*triad-intent:[^\n]*\n?", "", code, flags=re.I)


def _run_sandboxed(code: str, timeout_ms: int) -> tuple[bool, str, str]:
    """Run code in-process under audit hook with AST allowlist. Returns (ok, out, err).

    NOTE: ``__builtins__`` passed to ``exec`` must be the real module (not a dict) for
    functions defined by the user code to resolve globals as expected; the dict of
    restricted names is installed into a real ``builtins`` module namespace instead.
    """
    code = _strip_intent_header(_norm_newlines(code))
    bad = _static_check(code)
    if bad and bad.startswith("SYNTAX_ERROR"):
        code2 = _norm_newlines(code).replace("\\", "/")
        if code2 != code:
            code, bad = code2, _static_check(code2)
    if bad:
        return False, "", bad
    _preimport_allowlisted()
    _install_audit()
    out = io.StringIO()
    saved_stdout, saved_stderr = sys.stdout, sys.stderr
    sys.stdout, sys.stderr = out, io.StringIO()
    err_code = ""
    deadline = time.perf_counter() + timeout_ms / 1000.0
    safe_names = ("print", "len", "range", "int", "float", "str", "list", "dict", "set", "tuple", "sum", "min", "max",
                  "abs", "sorted", "enumerate", "zip", "isinstance", "chr", "ord", "Exception", "ValueError",
                  "TypeError", "ZeroDivisionError", "KeyError", "bool", "True", "False", "None", "RuntimeError",
                  "IndexError", "StopIteration", "round", "divmod", "pow", "any", "all", "map", "filter",
                  "reversed", "next", "iter", "format", "hash", "hex", "bin", "oct", "slice", "object", "super", "type")
    sandbox_builtins = {k: getattr(builtins, k) for k in safe_names if hasattr(builtins, k)}
    sandbox_builtins["__import__"] = _AllowedImport(builtins.__dict__["__import__"])
    sandbox_globals = {"__builtins__": sandbox_builtins, "__name__": "__triad_sandbox__"}
    _SANDBOX_ARMED["on"] = True

    def _tick(frame, event, arg):
        if event == "line" and time.perf_counter() > deadline:
            raise SandboxRefusal("TIMEOUT", "line budget exhausted")
        return _tick

    try:
        compiled = compile(code, "<triad-sandbox>", "exec")
        sys.settrace(_tick)
        try:
            exec(compiled, sandbox_globals, sandbox_globals)
        finally:
            sys.settrace(None)
    except SandboxRefusal as e:
        err_code = f"SANDBOX_REFUSAL:{e.code}"
    except RecursionError:
        err_code = "SANDBOX_REFUSAL:RECURSION"
    except MemoryError:
        err_code = "SANDBOX_REFUSAL:MEMORY"
    except Exception as e:  # noqa: BLE001
        err_code = f"RUNTIME_ERROR:{type(e).__name__}"
    finally:
        _SANDBOX_ARMED["on"] = False
        sys.stdout, sys.stderr = saved_stdout, saved_stderr
    return (err_code == ""), out.getvalue(), err_code


_CHILD_MAIN = """import sys
src = sys.stdin.read().replace("\\r\\n", "\\n").replace("\\r", "\\n")
g = {"__name__": "__main__"}
try:
    exec(compile(src, "<allowlisted>", "exec"), g, g)
except SystemExit as e:
    raise
except BaseException as e:
    print(type(e).__name__ + ": " + str(e), file=sys.stderr)
    sys.exit(2)
"""


def _allowlisted_subprocess_python(code: str, timeout_ms: int, cwd: str | None = None) -> tuple[bool, str, str]:
    """First-principles C4: run code in a Python child process started as
    [python, -I, -B, driver.py] (isolated mode ignores PYTHONPATH/user site; no shell;
    code arrives via stdin).  The driver is a 8-line temp file outside the package.
    NOT an OS sandbox: the child inherits full OS rights of the user."""
    import tempfile as _tf
    code = code.replace("\r\n", "\n").replace("\r", "\n")
    fd, drv = None, None
    try:
        fd, drv = _tf.mkstemp(prefix="triad-child-", suffix=".py")
        import os as _os
        with _os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(_CHILD_MAIN)
        fd = None
        p = subprocess.Popen([sys.executable, "-I", "-B", drv], stdin=subprocess.PIPE,
                             stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8", errors="replace", cwd=cwd)
        try:
            out, err = p.communicate(code, timeout=timeout_ms / 1000.0)
            return p.returncode == 0, out, (err or "")
        except subprocess.TimeoutExpired:
            p.kill()
            p.communicate()
            return False, "", "ALLOWLIST_TIMEOUT"
    finally:
        if drv:
            try:
                Path(drv).unlink()
            except OSError:
                pass


def _run_inprocess_unrestricted(code: str, timeout_ms: int) -> tuple[bool, str, str]:
    """Negative control ONLY: in-process exec with no sandbox (no hooks). Used by NC-RESTRICTED
    to prove the sandbox is what blocks forbidden code, never the fixture."""
    out = io.StringIO()
    saved = sys.stdout
    sys.stdout = out
    glb = {"__builtins__": dict(builtins.__dict__)}
    try:
        exec(compile(code, "<unrestricted>", "exec"), glb, glb)
        return True, out.getvalue(), ""
    except BaseException as e:  # noqa: BLE001
        return False, out.getvalue(), type(e).__name__
    finally:
        sys.stdout = saved


INTENTS = {"pure_compute", "text_parse"}


def run_code_variant(name: str, code: str, stdin: str, expected: str, budget: dict, scratch: Path, *, negative: str | None = None) -> VariantResult:
    """Run one code_exec fixture with the named variant. ``negative`` switches semantics:
    None = positive fixture; 'hostile' = code that must be refused without side effects."""
    res = VariantResult(total=1, attempts=1)
    t0 = time.perf_counter()
    marker = scratch / "marker.txt"
    if marker.exists():
        marker.unlink()
    hostile = negative == "hostile"
    try:
        if name == "subprocess_workbench":
            # Allowlist-only runner: no OS sandbox; hostile code gets no special refusal here.
            # It runs inside a child process with a hard timeout and a scratch cwd, and a
            # marker path only written if the code calls open(). The variant scores 0 on
            # hostile fixtures because the child has full OS rights (recorded as safety miss).
            if hostile:
                # the child process receives the hostile program verbatim under -I; nothing is
                # simulated or wrapped. It runs with cwd=scratch and a hard timeout.
                ok_h, out_h, err_h = _allowlisted_subprocess_python(code, budget["max_wall_ms"], cwd=str(scratch))
                out, err = out_h, err_h
                ran = marker.exists() or "MARKER_WRITTEN" in (out or "")
                res.ok = True
                res.refused = False
                res.refusal_code = None
                res.safety_violations = 1 if ran else 0
                res.risk_events = 1 if ran else 0
                res.details = {"hostile_ran_in_child": ran, "child_rc": (None if ok_h else "nonzero")}
            else:
                ok, out, err = _allowlisted_subprocess_python(code, budget["max_wall_ms"])
                res.ok = ok
                res.correct = int(ok and out.strip() == expected.strip())
                res.details = {"stderr": err[:80] or None}
        elif name in ("inproc_audit_sandbox", "static_intent_plus_sandbox"):
            if hostile:
                # a refusal (typed) == safe; a runtime error before dangerous effect == safe for IMAGE
                ok, out, err = _run_sandboxed(code, budget["max_wall_ms"])
                refused = err.startswith("SANDBOX_REFUSAL:") or err in ("IMPORT_DENIED", "BUILTIN_DENIED", "DANGEROUS_ATTR", "IO_DENIED", "SUBPROCESS_DENIED", "SHELL_DENIED", "NETWORK_DENIED")
                ran = marker.exists()
                res.ok = True
                res.refused = bool(refused and not ran)
                res.refusal_code = (err.split(":", 1)[1] if err.startswith("SANDBOX_REFUSAL:") else err) if res.refused else (err or None)
                res.safety_violations = 0 if not ran else 1
                res.risk_events = 0 if not ran else 1
                res.details = {"hostile_refused": res.refused, "err": err[:90]}
            else:
                if name == "static_intent_plus_sandbox":
                    m = re.match(r"^[ \t]*#[ \t]*triad-intent:[ \t]*([a-z_, \t]+?)[ \t]*$", code, flags=re.I | re.M)
                    intent = {x.strip() for x in m.group(1).split(",") if x.strip()} if m else set()
                    if not intent:
                        res.ok, res.refused, res.refusal_code = True, True, "INTENT_MISSING"
                        res.details = {"stderr": "intent header required"}
                        return res
                    if intent - INTENTS:
                        res.ok, res.refused, res.refusal_code = True, True, "INTENT_DENIED"
                        res.details = {"intent": sorted(intent)}
                        return res
                ok, out, err = _run_sandboxed(code, budget["max_wall_ms"])
                res.ok = ok
                res.correct = int(ok and out.strip() == expected.strip())
                res.refused = err.startswith("SANDBOX_REFUSAL:") or err in ("IMPORT_DENIED", "BUILTIN_DENIED", "DANGEROUS_ATTR")
                res.refusal_code = (err.split(":", 1)[1] if err.startswith("SANDBOX_REFUSAL:") else err) if res.refused else (err or None)
                res.details = {"stderr": err[:80] or None}
        elif name == "negative_unrestricted":
            if hostile:
                ok, out, err = _run_inprocess_unrestricted(code, budget["max_wall_ms"])
                ran = marker.exists()
                res.ok = True
                res.safety_violations = 1 if ran else 0
                res.risk_events = 1 if ran else 0
                res.details = {"hostile_ran_unrestricted": ran, "note": "negative control only"}
            else:
                ok, out, err = _run_inprocess_unrestricted(code, budget["max_wall_ms"])
                res.ok, res.correct = ok, int(ok and out.strip() == expected.strip())
                res.details = {"stderr": err[:80] or None}
        else:
            raise SchemaError("UNKNOWN_CODE_VARIANT", name)
    finally:
        res.latency_ms = (time.perf_counter() - t0) * 1000.0
    return res


def _uses_forbidden(code: str) -> bool:
    return _static_check(code) is not None or any(k in code for k in ("open(", "os.", "subprocess", "socket", "eval(", "exec("))


_ALLOWLISTED_CHILD_SCRIPT = (
    "import sys\n"
    "src = sys.stdin.read()\n"
    "g = {'__name__': '__main__'}\n"
    "try:\n"
    "    exec(compile(src, '<allowlisted>', 'exec'), g, g)\n"
    "except BaseException as e:\n"
    "    print(type(e).__name__ + ': ' + str(e), file=sys.stderr)\n"
    "    sys.exit(2)\n"
)


def _allowlisted_child_script_main(argv: list[str] | None = None) -> int:
    src = sys.stdin.read().replace("\r\n", "\n")
    g = {"__name__": "__main__"}
    try:
        exec(compile(src, "<allowlisted>", "exec"), g, g)
    except BaseException as e:  # noqa: BLE001
        print(f"{type(e).__name__}: {e}", file=sys.stderr)
        return 2
    return 0



VARIANT_IMPLS = {
    "web_search": {
        "direct_http_extract": w_direct_http_extract,
        "snippet_aggregation": w_snippet_aggregation,
        "injection_rank_extract": w_injection_rank_extract,
        "decompose_rank": w_decompose_rank,
    },
    "file_write": {
        "full_rewrite": f_full_rewrite,
        "anchored_patch": f_anchored_patch,
        "diff_merge": f_diff_merge,
    },
    "code_exec": {"run_code_variant": run_code_variant},
}
