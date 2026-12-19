"""T-451 / web_search Q5/Q7: robust, pure content extraction (no network, no network fetch).

Input: raw bytes + Content-Type header (+ optional charset hint). Output: typed
ExtractedText or ExtractionRefusal.  Capability: HTML/plain text -> plain UTF-8
text with title, canonical URL, charset used, byte/char caps, stripped script/
style/nav/head/iframe/object/svg/template/noscript blocks, no markup emitted.
Non-text (application/pdf, gzip/zip binary, octet-stream) -> typed refusal.
"""
from __future__ import annotations

import codecs
import html
import re
from dataclasses import dataclass, field
from typing import Any

SCHEMA = "herness.web-extract.v1"
DEFAULT_MAX_BYTES = 2 * 1024 * 1024
DEFAULT_MAX_CHARS = 200_000
TEXT_MIMES = ("text/html", "application/xhtml+xml", "text/plain")
REFUSAL_MIMES = ("application/pdf", "application/zip", "application/gzip",
                 "application/x-gzip", "application/x-tar", "application/x-7z-compressed",
                 "application/x-rar-compressed", "application/octet-stream")

_CHARSET_META = re.compile(rb"""<meta[^>]+charset\s*=\s*["\']?([A-Za-z0-9_.:-]+)""", re.I)
_CHARSET_HEADER = re.compile(r"""charset\s*=\s*["\']?([A-Za-z0-9_.:-]+)""", re.I)
_COMMENT = re.compile(r"<!--.*?-->", re.S)
_DROP_BLOCK = re.compile(r"(?is)<\s*(script|style|noscript|template|svg|iframe|object|head|nav|footer|aside)\b[^>]*>.*?<\s*/\s*\1\s*>")
_BLOCK_TAG = re.compile(r"(?i)<\s*(br|/p|/div|/li|/tr|/h[1-6]|/section|/article|/ul|/ol|/table|/blockquote)\b[^>]*>")
_TAG = re.compile(r"<[^>]*>")
_TITLE = re.compile(r"(?is)<title\b[^>]*>(.*?)</title\s*>")
_CANONICAL = re.compile(r"""(?is)<link\b[^>]*\bcRel\s*=\s*["\']?canonical[^>]*\bhref\s*=\s*["\']([^"\']+)["\']""", re.I)
_CANONICAL2 = re.compile(r"""(?is)<link\b[^>]*\brel\s*=\s*["\']?canonical[^>]*\bhref\s*=\s*["\']([^"\']+)["\']""", re.I)
_TITLE_ATTR = re.compile(r"""(?is)<title\b[^>]*rel\s*=\s*["\']?canonical[^>]*\bhref\s*=\s*["\']([^"\']+)["\']""")
_CANON_ANY = re.compile(r"""(?is)<link\b[^>]*>""")
_HREF = re.compile(r"""(?is)href\s*=\s*["\']([^"\']+)["\']""")
_REL = re.compile(r"""(?is)rel\s*=\s*["\']?([^"'\s>]+)""")
_MAGIC_GZIP = b"\x1f\x8b"
_MAGIC_ZIP = b"PK\x03\x04"
_MAGIC_PDF = b"%PDF-"
_MAGIC_PNG = b"\x89PNG\r\n"
_MAGIC_JPEG = b"\xff\xd8\xff"
_MAGIC_GIF = b"GIF8"

# aliases normalized to Python codec names
_CHARSET_ALIASES = {"cp1251": "cp1251", "windows-1251": "cp1251", "win-1251": "cp1251",
                    "cp1252": "cp1252", "windows-1252": "cp1252", "latin1": "cp1252",
                    "utf8": "utf-8", "utf-8": "utf-8", "koi8-r": "koi8_r", "iso-8859-1": "cp1252"}


class ExtractionRefusal(ValueError):
    """Typed refusal with code, message, and stage; never returns partial binary text."""

    def __init__(self, code: str, message: str, stage: str = "extract"):
        super().__init__(f"{code}: {message}")
        self.code = code
        self.message = message
        self.stage = stage

    def as_dict(self) -> dict[str, Any]:
        return {"ok": False, "error": {"code": self.code, "message": self.message, "stage": self.stage}}


@dataclass
class ExtractedText:
    text: str
    title: str = ""
    canonical_url: str = ""
    charset: str = "utf-8"
    mime: str = "text/html"
    bytes_in: int = 0
    chars_out: int = 0
    truncated: bool = False
    warnings: list[str] = field(default_factory=list)
    schema: str = SCHEMA

    def as_dict(self) -> dict[str, Any]:
        return {"ok": True, "schema": self.schema, "text": self.text, "title": self.title,
                "canonical_url": self.canonical_url, "charset": self.charset, "mime": self.mime,
                "bytes_in": self.bytes_in, "chars_out": self.chars_out,
                "truncated": self.truncated, "warnings": list(self.warnings)}


def _mime(content_type: str | None) -> str:
    raw = (content_type or "").split(";", 1)[0].strip().lower()
    return raw or "application/octet-stream"


def _charset_from(content_type: str | None, raw: bytes, mime: str) -> str:
    header = _CHARSET_HEADER.search(content_type or "")
    candidates: list[str] = []
    if header:
        candidates.append(header.group(1).lower())
    if mime in ("text/html", "application/xhtml+xml"):
        meta = _CHARSET_META.search(raw[:4096])
        if meta:
            try:
                candidates.append(meta.group(1).decode("ascii", "ignore").lower())
            except Exception:  # noqa: BLE001
                pass
    candidates.append("utf-8")
    for cand in candidates:
        name = _CHARSET_ALIASES.get(cand, cand)
        try:
            codecs.lookup(name)
        except LookupError:
            continue
        return name
    return "utf-8"


def _decode(raw: bytes, charset: str, warnings: list[str]) -> str:
    try:
        text = raw.decode(charset, "strict")
    except (UnicodeDecodeError, LookupError):
        if charset != "cp1251":
            # cp1251 fallback for Russian pages with wrong/missing meta
            try:
                text = raw.decode("cp1251", "strict")
                warnings.append("charset-fallback:cp1251")
                return text
            except UnicodeDecodeError:
                pass
        text = raw.decode("utf-8", "replace")
        warnings.append("decode-errors-replaced")
    return text


def _plain(text: str, warnings: list[str]) -> str:
    text = text.replace("\x00", "")
    text = "".join(ch if (ch in "\n\r\t" or ord(ch) >= 32) and ord(ch) != 127 else " " for ch in text)
    text = html.unescape(text).replace("<", "\u2039").replace(">", "\u203a")
    return " ".join(text.split())


def extract(raw: bytes | bytearray | memoryview | None, content_type: str | None = None, *,
            max_bytes: int = DEFAULT_MAX_BYTES, max_chars: int = DEFAULT_MAX_CHARS,
            charset: str | None = None) -> ExtractedText:
    """Extract safe plain text; raises ExtractionRefusal for non-text/binary/oversize."""
    if raw is None:
        raise ExtractionRefusal("empty-body", "no content", "extract")
    if isinstance(raw, str):
        raw = raw.encode("utf-8", "replace")
    if not isinstance(raw, (bytes, bytearray, memoryview)):
        raise ExtractionRefusal("bad-input", "raw content must be bytes", "extract")
    raw = bytes(raw)
    if max_bytes <= 0 or max_chars <= 0:
        raise ExtractionRefusal("bad-input", "max_bytes/max_chars must be > 0", "extract")
    if len(raw) > max_bytes:
        raise ExtractionRefusal("too-large", f"body {len(raw)} bytes exceeds max_bytes {max_bytes}", "extract")
    mime = _mime(content_type)
    head = raw[:8]
    if head.startswith(_MAGIC_PDF) or mime == "application/pdf":
        raise ExtractionRefusal("unsupported-binary", "PDF content is not text; refused (no OCR/PDF parser)", "extract")
    if head.startswith(_MAGIC_GZIP) or mime in ("application/gzip", "application/x-gzip"):
        raise ExtractionRefusal("unsupported-binary", "gzip archive content refused", "extract")
    if head.startswith(_MAGIC_ZIP) or mime in ("application/zip", "application/x-tar", "application/x-7z-compressed", "application/x-rar-compressed"):
        raise ExtractionRefusal("unsupported-binary", "zip/archive content refused", "extract")
    if head.startswith((_MAGIC_PNG, _MAGIC_JPEG, _MAGIC_GIF)) or mime.startswith(("image/", "audio/", "video/")):
        raise ExtractionRefusal("unsupported-binary", f"binary media ({mime}) refused", "extract")
    if mime not in TEXT_MIMES:
        raise ExtractionRefusal("unsupported-content", f"content type is not supported: {mime}", "extract")
    normalized = " ".join(mime.split())
    if mime in ("text/html", "application/xhtml+xml") and b"\x00" in raw[:4096]:
        raise ExtractionRefusal("unsupported-binary", "NUL bytes in HTML head look binary", "extract")
    warnings: list[str] = []
    declared = (charset or "").strip().lower()
    if not declared:
        header = _CHARSET_HEADER.search(content_type or "")
        if header:
            declared = header.group(1).strip().lower()
    chosen = _CHARSET_ALIASES.get(declared, declared)
    if not chosen:
        chosen = _charset_from(content_type, raw, mime)
    try:
        codecs.lookup(chosen)
    except LookupError:
        # declared (header or argument) charset is unknown -> typed warning, then meta/utf-8 fallback
        warnings.append(f"unknown-charset:{chosen}")
        chosen = _charset_from(None, raw, mime)
    page = _decode(raw, chosen, warnings)
    title = ""
    canonical_url = ""
    if mime in ("text/html", "application/xhtml+xml"):
        m = _TITLE.search(page)
        if m:
            title = _plain(m.group(1), warnings)
        for tag in _CANON_ANY.findall(page):
            rel = _REL.search(tag)
            href = _HREF.search(tag)
            if rel and href and rel.group(1).strip().lower() == "canonical":
                canonical_url = html.unescape(href.group(1).strip())
                break
        page = _COMMENT.sub(" ", page)
        page = _DROP_BLOCK.sub(" ", page)
        page = _BLOCK_TAG.sub(" ", page)
        page = _TAG.sub(" ", page)
    text = _plain(page, warnings)
    truncated = len(text) > max_chars
    text = text[:max_chars]
    return ExtractedText(text=text, title=title, canonical_url=canonical_url, charset=chosen,
                         mime=normalized, bytes_in=len(raw), chars_out=len(text),
                         truncated=truncated, warnings=warnings)


def extract_or_refusal(raw, content_type=None, **kwargs) -> dict[str, Any]:
    """JSON-friendly wrapper: returns ExtractedText.as_dict() or refusal dict."""
    try:
        return extract(raw, content_type, **kwargs).as_dict()
    except ExtractionRefusal as exc:
        return exc.as_dict()
