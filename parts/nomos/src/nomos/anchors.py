"""Anchor checking: does the quote actually occur in the source revision?

Rules (borrowed from LexSpec, completed with the context fields its checker
declared but never read):

* normalise before matching — LF, collapse whitespace, decode entities, strip
  markup tags — and record which normalisation was used;
* count occurrences by start position, overlapping occurrences included, so a
  quote that appears twice is flagged even when the occurrences overlap;
* ambiguity is a refusal, not a warning: an ambiguous anchor cannot be evidence;
* the context fields ``prefix`` and ``suffix`` are part of the anchor and are
  verified, not decorative.
"""

from __future__ import annotations

import html
import re
from typing import Iterable

_TAG = re.compile(r"<[^>]+>")
_WS = re.compile(r"\s+")


def normalize(text: str) -> str:
    """Declared normalisation, shared by extraction and verification."""
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = _TAG.sub(" ", text)
    text = html.unescape(text)
    text = _WS.sub(" ", text)
    return text.strip()


def occurrences(haystack: str, needle: str) -> list[int]:
    """Start offsets of all occurrences, overlapping ones included."""
    if not needle:
        return []
    out: list[int] = []
    start = 0
    while True:
        i = haystack.find(needle, start)
        if i < 0:
            return out
        out.append(i)
        start = i + 1


def check_anchor(
    quote: str,
    source_text: str,
    prefix: str = "",
    suffix: str = "",
) -> dict:
    """Return ``{status, occurrences, offset, reason}`` for one anchor."""
    hay = normalize(source_text)
    needle = normalize(quote)
    if not needle:
        return {"status": "empty", "occurrences": 0, "offset": None, "reason": "empty quote"}
    hits = occurrences(hay, needle)
    if not hits:
        return {"status": "not_found", "occurrences": 0, "offset": None, "reason": "quote absent"}
    if len(hits) > 1 and not (prefix or suffix):
        return {
            "status": "ambiguous",
            "occurrences": len(hits),
            "offset": hits[0],
            "reason": f"{len(hits)} occurrences and no context fields",
        }
    if prefix:
        p = normalize(prefix)
        hits = [h for h in hits if hay[:h].endswith(p) or hay[:h].rstrip().endswith(p.rstrip())]
    if suffix:
        s = normalize(suffix)
        hits = [h for h in hits if hay[h + len(needle):].startswith(s) or hay[h + len(needle):].lstrip().startswith(s.lstrip())]
    if not hits:
        return {
            "status": "not_found",
            "occurrences": 0,
            "offset": None,
            "reason": "quote occurs only outside the context fields",
        }
    if len(hits) > 1:
        return {
            "status": "ambiguous",
            "occurrences": len(hits),
            "offset": hits[0],
            "reason": "context fields do not disambiguate",
        }
    return {"status": "found", "occurrences": 1, "offset": hits[0], "reason": ""}


def anchors_of(atoms: Iterable) -> list:
    return [a.anchor for a in atoms if getattr(a, "anchor", None) is not None]
