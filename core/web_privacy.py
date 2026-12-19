"""T-458 / web_search Q13: privacy scrubbing of queries before egress (pure, no network/LLM).

`scrub_query(text)` returns ScrubbedQuery(text, redactions, flags):
  text       scrubbed query with placeholders like <EMAIL>, <PHONE>, <LOCAL_PATH>,
             <SECRET:sk>, <SECRET:ghp>, <SECRET:aws>, <SECRET:hex>, <SECRET:b64>,
             <PRIVATE_HOST>, <PRIVATE_IP>, <FILE_NAME>
  redactions list of {kind, placeholder, start, end} (offsets in original text)
  flags      sorted set of kind names found (e.g. ["email", "phone"])

Benign text (normal ru/en queries) is preserved verbatim: no changes to words,
numbers like years/prices/versions, public domain names, normal identifiers.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

SCHEMA = "herness.web-privacy.v1"

# order matters: more specific/secrets first
_PATTERNS: list[tuple[str, re.Pattern[str], str]] = [
    ("secret_sk", re.compile(r"\bsk-(?:proj-|live-|test-)?[A-Za-z0-9_-]{16,}"), "SECRET:sk"),
    ("secret_ghp", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{20,}"), "SECRET:ghp"),
    ("secret_aws", re.compile(r"\bAKIA[0-9A-Z]{16}\b"), "SECRET:aws"),
    ("secret_slack", re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}"), "SECRET:slack"),
    ("secret_jwt", re.compile(r"\beyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}"), "SECRET:jwt"),
    ("email", re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"), "EMAIL"),
    ("windows_path", re.compile(r"(?i)\b[a-z]:\\[^\s<>|\"?*]+"), "LOCAL_PATH"),
    ("unix_home_path", re.compile(r"(?<![\w/])/(?:home|Users|root|var|etc|tmp|opt|mnt|srv|private|secret)(?:/[A-Za-z0-9._~-]+){1,}"), "LOCAL_PATH"),
    ("phone_ru", re.compile(r"(?<![\w])8[\s-]*[\(\s-]?\d{3}[\)\s-]*\d{3}[\s-]?\d{2}[\s-]?\d{2}(?![\w])"), "PHONE"),
    ("phone_intl", re.compile(r"(?<![\w])\+\d[\d\s().-]{8,}\d(?![\w])"), "PHONE"),
    ("ipv4", re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b"), "PRIVATE_IP"),
    ("private_host", re.compile(r"(?i)\b(?:[a-z0-9-]+\.)+(?:internal|intranet|lan|local|corp|home|localdomain)\b|\blocalhost\b"), "PRIVATE_HOST"),
    ("labelled_hex", re.compile(r"(?i)(?:token|secret|key|password|pwd|пасс(?:ворд)?|пароль|ключ|токен)\s*[:=]\s*[0-9a-f]{16,}\b"), "SECRET:hex"),
    ("labelled_b64", re.compile(r"(?i)(?:token|secret|key|password|pwd|пасс(?:ворд)?|пароль|ключ|токен)\s*[:=]\s*[A-Za-z0-9+/]{20,}={0,2}"), "SECRET:b64"),
    ("file_name", re.compile(r"(?i)\b[\w.-]+\.(?:docx?|xlsx?|pptx?|pdf|txt|csv|json|ya?ml|ini|log|bak|sqlite|db|zip|rar|7z|png|jpe?g|mp4|eml|msg)\b"), "FILE_NAME"),
]
_IPV6_CANDIDATE_RE = re.compile(r"(?<![\w:])(?:[0-9a-fA-F]{0,4}:){2,7}[0-9a-fA-F]{0,4}(?![\w:])")
_IPV4_RE = re.compile(r"^\d{1,3}(?:\.\d{1,3}){3}$")


@dataclass
class ScrubbedQuery:
    text: str
    redactions: list[dict[str, Any]] = field(default_factory=list)
    flags: list[str] = field(default_factory=list)
    schema: str = SCHEMA

    def as_dict(self) -> dict[str, Any]:
        return {"schema": self.schema, "text": self.text, "redactions": list(self.redactions),
                "flags": list(self.flags)}


def _is_ipv4(s: str) -> bool:
    if not _IPV4_RE.match(s):
        return False
    return all(0 <= int(p) <= 255 for p in s.split("."))


def _is_private_ipv4(s: str) -> bool:
    import ipaddress as _ip
    try:
        ip = _ip.IPv4Address(s)
    except ValueError:
        return False
    return ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved or ip.is_multicast or ip.is_unspecified


def _is_ipv6(s: str) -> bool:
    import ipaddress as _ip
    try:
        _ip.IPv6Address(s)
        return True
    except ValueError:
        return False


def scrub_query(text: Any) -> ScrubbedQuery:
    if text is None:
        text = ""
    if not isinstance(text, str):
        text = str(text)
    matches: list[tuple[int, int, str, str]] = []  # start, end, kind, placeholder
    for m in _IPV6_CANDIDATE_RE.finditer(text):
        if _is_ipv6(m.group(0)):
            matches.append((m.start(), m.end(), "ipv6", "PRIVATE_IP"))
    for kind, pattern, placeholder in _PATTERNS:
        for m in pattern.finditer(text):
            s, e = m.span()
            if s >= e:
                continue
            value = m.group(0)
            if kind == "ipv4" and not _is_ipv4(value):
                continue
            if kind == "ipv4" and not _is_private_ipv4(value):
                continue  # public addresses (and version-like 1.2.3.4) are not private identifiers
            if kind == "ipv6" and not _is_ipv6(value):
                continue
            if kind == "labelled_hex" or kind == "labelled_b64":
                # keep only the secret part (strip label prefix "token=" etc.)
                colon = max(value.rfind(":"), value.rfind("="))
                secret = value[colon + 1:].strip()
                if len(secret) < 16:
                    continue
                s = s + (colon + 1) + (len(value[colon + 1:]) - len(value[colon + 1:].lstrip()))
                e = s + len(secret)
            if kind == "phone_intl" or kind == "phone_ru":
                digits = re.sub(r"\D", "", value)
                if len(digits) < 10 or len(digits) > 15:
                    continue
            matches.append((s, e, kind, placeholder))
    # resolve overlaps: earliest start wins; tie -> longer match
    matches.sort(key=lambda x: (x[0], -(x[1] - x[0])))
    chosen: list[tuple[int, int, str, str]] = []
    last_end = -1
    for s, e, kind, ph in matches:
        if s < last_end:
            continue
        chosen.append((s, e, kind, ph))
        last_end = e
    out: list[str] = []
    pos = 0
    redactions: list[dict[str, Any]] = []
    flags: set[str] = set()
    for s, e, kind, ph in chosen:
        out.append(text[pos:s])
        out.append(f"<{ph}>")
        redactions.append({"kind": kind, "placeholder": f"<{ph}>", "start": s, "end": e})
        flags.add(kind)
        pos = e
    out.append(text[pos:])
    return ScrubbedQuery(text="".join(out), redactions=redactions, flags=sorted(flags))


def scrub_or_raise(text: Any) -> str:
    return scrub_query(text).text
