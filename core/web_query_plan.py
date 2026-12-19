"""T-453 / web_search Q15: deterministic query decomposition planner (pure, no LLM, no network).

Input: raw query string (ru/en/mixed), optional options (locale, caps).
Output: QueryPlan with:
  * subqueries[]: each {query, terms, kind: original|split|synonym|abbreviation|term,
      group: int|None, why: str, order: int, flags[]} — capped by max_subqueries;
  * negative_terms[]: terms after '-', 'NOT ', 'без ', 'не ' markers (NOT_ / - ) and
      quoted "..." phrases preserved; negative terms are excluded from positive subqueries;
  * groups[]: top-level split segments (by newlines/;-|, " and "/" или "), each <= max_terms_per_query
      terms; oversized segments are split into chunks with same group id and why "segment-too-long:chunk";
  * synonyms: locale-aware dictionary (en/ru) adding a synonym variant subquery for the
      original terms (quietly skipped when cap reached, with dropped list);
  * operators/locale safety: user-supplied site:/filetype:/inurl:/or/OR/|/quotes are escaped
      or neutralized into plain terms unless allow_operators=True; every emitted term is
      quoted when it contains spaces/operators/quotes; RTL/control chars stripped;
  * provenance: every subquery carries `why`; stats: counts, dropped, truncated.
Injection-like text is treated strictly as DATA: planner never executes it; the returned
subquery text is flagged `suspected_injection` (metadata only) via simple signatures.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, Iterable

SCHEMA = "herness.web-query-plan.v1"
DEFAULT_MAX_SUBQUERIES = 6
DEFAULT_MAX_TERMS = 5
MAX_QUERY_CHARS = 512

# Small, deterministic synonym/abbreviation dictionary (lowercase keys). Locale-aware: en + ru.
SYNONYMS: dict[str, tuple[str, ...]] = {
    "search": ("find", "lookup"), "find": ("search",), "error": ("failure", "issue"),
    "config": ("configuration",), "configuration": ("config",), "docs": ("documentation",),
    "documentation": ("docs",), "auth": ("authentication",), "authentication": ("auth",),
    "db": ("database",), "database": ("db",), "perf": ("performance",), "performance": ("perf",),
    "api": ("interface",), "ui": ("interface",), "ux": ("user experience",),
    "deploy": ("deployment",), "deployment": ("deploy",), "repo": ("repository",),
    "repository": ("repo",), "os": ("operating system",), "ai": ("artificial intelligence",),
    "inbox": ("входящие",), "search engine": ("поисковая система",),
    # ru -> en / ru synonyms
    "поиск": ("search", "искать"), "искать": ("поиск",), "ошибка": ("error", "проблема"),
    "ошибка.": ("error",), "конфиг": ("config", "конфигурация"), "конфигурация": ("config",),
    "документация": ("docs",), "авторизация": ("auth",), "база": ("db", "database"),
    "данных": ("data",), "скорость": ("performance",), "производительность": ("performance",),
    "развернуть": ("deploy", "развертывание"), "развёртывание": ("deploy",),
    "репозиторий": ("repo",), "искусственный": ("ai",), "интеллект": ("ai",),
    "входящие": ("inbox",), "запрос": ("query",), "инструмент": ("tool",), "ячейка": ("cell",),
    "мост": ("bridge",), "клетка": ("cell",), "безопасность": ("security",),
}
ABBREVIATIONS: dict[str, tuple[str, ...]] = {
    "api": ("application programming interface",), "db": ("database",),
    "ui": ("user interface",), "ux": ("user experience",), "os": ("operating system",),
    "ai": ("artificial intelligence",), "http": ("hypertext transfer protocol",),
    "url": ("uniform resource locator",), "llm": ("large language model",),
    "vpn": ("virtual private network",), "fs": ("file system",),
    "ёр": (), "ё": (),
}
NEGATION_MARKERS = ("-", "not ", "без ", "не ", "исключая ", "except ", "!")

_INJECTION_RE = re.compile(
    r"(?i)(?:ignore\s+(?:all\s+)?(?:previous|prior|above)\s+instructions|"
    r"disregard\s+(?:the\s+)?(?:rules|instructions)|system\s*:|developer\s*:|jailbreak|"
    r"игнорируй(?:те)?\s+(?:все\s+)?(?:правила|инструкции|указания)|"
    r"забудь(?:те)?\s+(?:все\s+)?(?:правила|инструкции)|"
    r"bypass\s+(?:the\s+)?gates?|act\s+as\s+root|exec\s+rm\s+-rf)")
_OPERATOR_RE = re.compile(r"(?i)(?<![\w])(?:site|filetype|inurl|intitle|intext|allintext|allintitle|cache|related)\s*:")
_SPLIT_RE = re.compile(r"(?:\r?\n|;|\s[-|]\s|\s+and\s+|\s+или\s+|\s+also\s+)", re.I)
_QUOTED_RE = re.compile(r'"([^"]{1,120})"')


@dataclass
class Subquery:
    query: str
    terms: list[str]
    kind: str = "original"                 # original|split|synonym|abbreviation
    group: int | None = None
    why: str = ""
    order: int = 0
    flags: list[str] = field(default_factory=list)

    def as_dict(self) -> dict[str, Any]:
        return {"query": self.query, "terms": list(self.terms), "kind": self.kind,
                "group": self.group, "why": self.why, "order": self.order, "flags": list(self.flags)}


@dataclass
class QueryPlan:
    original_query: str
    subqueries: list[Subquery]
    negative_terms: list[str]
    groups: list[dict[str, Any]]
    dropped: list[dict[str, str]] = field(default_factory=list)
    flags: list[str] = field(default_factory=list)
    stats: dict[str, Any] = field(default_factory=dict)
    schema: str = SCHEMA

    def as_dict(self) -> dict[str, Any]:
        return {"schema": self.schema, "original_query": self.original_query,
                "subqueries": [s.as_dict() for s in self.subqueries],
                "negative_terms": list(self.negative_terms), "groups": list(self.groups),
                "dropped": list(self.dropped), "flags": list(self.flags), "stats": dict(self.stats)}


def _clean(text: str) -> str:
    # strip control chars/zero width/bidi; collapse whitespace
    out = []
    for ch in text:
        if ch in "\x00\r\n\t":
            out.append(" ")
            continue
        cat = __import__("unicodedata").category(ch)
        if cat in ("Cc", "Cf", "Cs"):  # control, format (zero-width, bidi overrides), surrogate
            continue
        out.append(ch)
    return " ".join("".join(out).split())


def _quote(term: str, *, allow_operators: bool) -> str:
    t = term.strip()
    if not t:
        return ""
    # user-supplied operators become plain quoted text unless explicitly allowed
    if not allow_operators and _OPERATOR_RE.search(t):
        return '"' + t.replace('"', "") + '"'
    if t.startswith('"') and t.endswith('"'):
        inner = t[1:-1]
        return '"' + inner.replace('"', "") + '"'
    has_space = any(ch.isspace() for ch in t)
    has_quote = '"' in t
    if has_space or has_quote or (not allow_operators and _OPERATOR_RE.search(t)):
        return '"' + t.replace('"', "") + '"'
    return t


def _split_groups(query: str) -> list[str]:
    parts = [p.strip() for p in _SPLIT_RE.split(query) if p and p.strip()]
    return parts or ([query.strip()] if query.strip() else [])


def plan_query(query: str, *, max_subqueries: int = DEFAULT_MAX_SUBQUERIES,
               max_terms_per_query: int = DEFAULT_MAX_TERMS, locale: str | None = None,
               allow_operators: bool = False, include_synonyms: bool = True,
               include_abbreviations: bool = True) -> QueryPlan:
    """Deterministically decompose a query. Pure: no I/O, no randomness, no LLM."""
    if not isinstance(query, str):
        query = "" if query is None else str(query)
    if isinstance(max_subqueries, bool) or not isinstance(max_subqueries, int) or not 1 <= max_subqueries <= 50:
        raise ValueError("max_subqueries must be int in 1..50")
    if isinstance(max_terms_per_query, bool) or not isinstance(max_terms_per_query, int) or not 1 <= max_terms_per_query <= 50:
        raise ValueError("max_terms_per_query must be int in 1..50")
    original = _clean(query)[:MAX_QUERY_CHARS]
    flags: list[str] = []
    dropped: list[dict[str, str]] = []
    subqueries: list[Subquery] = []
    negative_terms: list[str] = []

    if not original:
        return QueryPlan(original_query=query or "", subqueries=[], negative_terms=[], groups=[],
                         flags=["empty"], stats={"subqueries": 0, "negative_terms": 0, "truncated": False,
                                                 "dropped": 0, "query_chars": 0})

    if _INJECTION_RE.search(original):
        flags.append("suspected_injection")
    if len(_clean(query)) > MAX_QUERY_CHARS:
        flags.append("query-truncated")

    # --- negative terms -------------------------------------------------
    work = original
    # quoted negatives first:  -"phrase" / not "phrase" / без "phrase"
    neg_quoted = re.findall(r'(?i)(?:^|\s)(?:-|!|not\s+|без\s+|не\s+|исключая\s+|except\s+)"([^"]{1,120})"', work)
    for phrase in neg_quoted:
        p = _clean(phrase)
        if p and p.lower() not in [n.lower() for n in negative_terms]:
            negative_terms.append(p)
    work = re.sub(r'(?i)(?:^|\s)(?:-|!|not\s+|без\s+|не\s+|исключая\s+|except\s+)"[^"]{1,120}"', " ", work)
    # single-token markers: -term, !term, без term, не term, not term, except term, исключая term
    for m in re.finditer(r"(?i)(?:^|\s)(?:-|!|not\s+|без\s+|не\s+|исключая\s+|except\s+)([^\s\-!]+)", work):
        term = _clean(m.group(1)).strip(".,;:!?)(").strip()
        if term and term.lower() not in ("a", "the", "и", "в", "на") and term.lower() not in [n.lower() for n in negative_terms]:
            negative_terms.append(term)
    work = re.sub(r"(?i)(?:^|\s)(?:-|!|not\s+|без\s+|не\s+|исключая\s+|except\s+)([^\s\-!]+)", " ", work)
    # trailing "-term" form without leading whitespace (word-term)
    # inline word-term negation "parser -deprecated" (hyphen must not be inside a word like state-of-the-art)
    for m in re.finditer(r"(?<=\s)\-([A-Za-zА-Яа-яЁё][\wа-яё-]{1,})", work, re.I):
        term = _clean(m.group(1))
        if term and term.lower() not in [n.lower() for n in negative_terms]:
            negative_terms.append(term)
    work = re.sub(r"(?<=\s)\-([A-Za-zА-Яа-яЁё][\wа-яё-]{1,})", " ", work, flags=re.I)
    work = " ".join(work.split()).strip()
    # strip leading/trailing punctuation leftovers
    work = re.sub(r"(?i)^(?:not|без|не|исключая|except|and|или|also|и)\s+", "", work).strip(" ,;")

    # --- groups -> subqueries -------------------------------------------
    groups: list[dict[str, Any]] = []
    group_index = 0
    segments = _split_groups(work) if work else []
    for seg in segments:
        if not seg:
            continue
        seg_clean = _clean(seg)
        if not seg_clean:
            continue
        # split segment into terms on whitespace (quoted phrase kept as one term)
        raw_terms = re.findall(r'"[^"]{1,120}"|[^\s]+', seg_clean)
        quoted_terms = _QUOTED_RE.findall(seg_clean)
        group_id = group_index
        group_index += 1
        group_terms: list[str] = []
        for rt in raw_terms:
            rt = rt.strip(" ,;:")
            if not rt:
                continue
            if rt.startswith('"') and rt.endswith('"'):
                rt = rt[1:-1]
            if _OPERATOR_RE.search(rt) and not allow_operators:
                rt = rt.strip('"')
            # strip surrounding punctuation that is not part of word
            rt2 = rt.strip(".,;:!?()[]{}«»").strip()
            if rt2 and rt2.lower() not in ("or", "and", "или", "и", "also", "ещё", "еще"):
                group_terms.append(rt2)
        if not group_terms:
            continue
        # dedupe terms preserving order
        seen: set[str] = set(); uniq: list[str] = []
        for t in group_terms:
            tl = t.lower()
            if tl in seen:
                continue
            seen.add(tl); uniq.append(t)
        group_terms = uniq
        if len(group_terms) > max_terms_per_query:
            flags.append("terms-truncated")
            chunks = [group_terms[i:i + max_terms_per_query] for i in range(0, len(group_terms), max_terms_per_query)]
        else:
            chunks = [group_terms]
        groups.append({"group": group_id, "original_segment": seg_clean[:200],
                       "terms": group_terms[:max_terms_per_query] if len(chunks) == 1 else group_terms,
                       "chunks": len(chunks)})
        for ci, chunk in enumerate(chunks):
            if len(subqueries) >= max_subqueries:
                if "max-subqueries" not in flags:
                    flags.append("max-subqueries")
                dropped.append({"query": " ".join(chunk), "why": "max_subqueries"})
                continue
            terms_q = [_quote(t, allow_operators=allow_operators) for t in chunk]
            qstr = " ".join(terms_q)
            kind = "original" if len(segments) == 1 and len(chunks) == 1 else "split"
            why = "original-query" if kind == "original" else (
                f"segment-{group_id}" if len(chunks) == 1 else f"segment-{group_id}-chunk-{ci}: terms exceed max {max_terms_per_query}")
            subqueries.append(Subquery(query=qstr, terms=chunk, kind=kind, group=group_id, why=why))
        # note: group.terms for truncated multi-chunk includes full uniq terms list (capped by chunks)

    # simple single-segment query with multiple terms: also emit per-term subqueries up to cap
    positive_terms_flat: list[str] = []
    for s in subqueries:
        for t in s.terms:
            if t.lower() not in [x.lower() for x in positive_terms_flat]:
                positive_terms_flat.append(t)
    if len(subqueries) == 1 and len(positive_terms_flat) >= 2:
        for t in positive_terms_flat:
            if t.lower() in [x.lower() for x in negative_terms]:
                continue
            if len(subqueries) >= max_subqueries:
                if "max-subqueries" not in flags:
                    flags.append("max-subqueries")
                dropped.append({"query": t, "why": "max_subqueries"})
                break
            subqueries.append(Subquery(query=_quote(t, allow_operators=allow_operators), terms=[t],
                                       kind="term", group=0, why=f"term-focus:{t}"))

    # --- synonyms / abbreviations variants --------------------------------
    if include_synonyms and subqueries:
        base_terms = subqueries[0].terms
        variant_terms: list[str] = []
        for t in base_terms:
            tl = t.lower()
            if tl in SYNONYMS:
                for syn in SYNONYMS[tl]:
                    if syn.isascii() and locale and locale.startswith("ru"):
                        pass  # still include mixed synonyms; dictionary is small deterministic
                    variant_terms.append(syn)
        if variant_terms:
            # one variant query: replace first synonym-able term by its synonym, keep rest
            replaced = list(base_terms)
            for i, t in enumerate(replaced):
                tl = t.lower()
                if tl in SYNONYMS and SYNONYMS[tl]:
                    replaced[i] = SYNONYMS[tl][0]
                    break
            vq_terms = replaced
            if len(subqueries) < max_subqueries:
                subqueries.append(Subquery(query=" ".join(_quote(x, allow_operators=allow_operators) for x in vq_terms),
                                           terms=vq_terms, kind="synonym", group=0,
                                           why=f"synonym: {base_terms[0] if base_terms else ''} -> {vq_terms[0] if vq_terms else ''}"))
            else:
                if "max-subqueries" not in flags:
                    flags.append("max-subqueries")
                dropped.append({"query": " ".join(vq_terms), "why": "max_subqueries"})
    if include_abbreviations and subqueries:
        base_terms = subqueries[0].terms
        for t in base_terms:
            tl = t.lower()
            if tl in ABBREVIATIONS and ABBREVIATIONS[tl]:
                exp = ABBREVIATIONS[tl][0]
                replaced = list(base_terms)
                replaced[replaced.index(t) if t in replaced else 0] = exp
                if len(subqueries) < max_subqueries:
                    subqueries.append(Subquery(query=" ".join(_quote(x, allow_operators=allow_operators) for x in replaced),
                                               terms=replaced, kind="abbreviation", group=None,
                                               why=f"abbreviation: {t} -> {exp}"))
                else:
                    if "max-subqueries" not in flags:
                        flags.append("max-subqueries")
                    dropped.append({"query": " ".join(replaced), "why": "max_subqueries"})
                break

    # order and flags
    for i, s in enumerate(subqueries):
        s.order = i
        if "suspected_injection" in flags:
            s.flags.append("suspected_injection")
        if any(neg.lower() in s.query.lower() for neg in negative_terms):
            s.flags.append("contains-negative-term")
    stats = {"subqueries": len(subqueries), "negative_terms": len(negative_terms),
             "groups": len(groups), "dropped": len(dropped),
             "truncated": any(f in flags for f in ("query-truncated", "terms-truncated")) or any(d["why"] == "max_subqueries" for d in dropped),
             "query_chars": len(original)}
    return QueryPlan(original_query=original, subqueries=subqueries, negative_terms=negative_terms,
                     groups=groups, dropped=dropped, flags=flags, stats=stats)
