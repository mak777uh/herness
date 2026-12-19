"""T-450: opt-in local JSONL search cache. Offline, read/write helpers only.

Caller supplies responses and a trusted UTC date/time. Cache key is derived from a
scrubbed canonical query + normalized locale + provider. The original query is not
persisted. No network, credentials, telemetry, global activation, or freshness
claim beyond the provenance and expiry the caller provides. Cache misses/stale/
corrupt entries NEVER return a cached payload as fresh. Append uses an OS file lock
and one write; readers ignore incomplete/corrupt entries rather than returning them.
Store under a non-repository runtime directory chosen by the caller.
"""
from __future__ import annotations

import contextlib
import hashlib
import json
import os
import re
import unicodedata
from datetime import datetime, timedelta, timezone
from pathlib import Path

SCHEMA = "herness.web-cache.v1"
MAX_TTL_SECONDS = 30 * 24 * 60 * 60
MAX_RECORD_BYTES = 8 * 1024 * 1024


class CacheError(ValueError):
    """Invalid cache API input; not a cache miss."""


def _utc(dt: datetime) -> datetime:
    if not isinstance(dt, datetime) or dt.tzinfo is None or dt.utcoffset() is None:
        raise CacheError("trusted timezone-aware datetime required")
    return dt.astimezone(timezone.utc)


def iso(dt: datetime) -> str:
    return _utc(dt).strftime("%Y-%m-%dT%H:%M:%SZ")


def canonical_query(query: str) -> str:
    """Normalize for lookup AFTER scrubbing; only a hash of this reaches disk."""
    if not isinstance(query, str):
        raise CacheError("query must be a string")
    text = unicodedata.normalize("NFKC", query).casefold()
    text = re.sub(r"[^\w]+", " ", text, flags=re.UNICODE).strip()
    if not text:
        raise CacheError("empty query")
    return " ".join(text.split())


def scrub_query(query: str) -> str:
    """Best-effort identifier/path scrubbing; cannot find freeform names.

    Removes emails, URLs incl. userinfo/query, common credential forms,
    Windows/POSIX path components, and digit-heavy personal IDs. It is NOT a
    guarantee of anonymity; never pass raw secrets or personal data as queries.
    """
    if not isinstance(query, str):
        raise CacheError("query must be a string")
    s = unicodedata.normalize("NFKC", query)
    rules = (
        (r"(?i)\bhttps?://[^\s<>\"']+", "[url]"),
        (r"(?i)\b(?:token|password|passwd|pwd|api[_-]?key|secret)\s*[=:]\s*[^\s]+", ""),
        (r"(?i)\bwww\.[^\s<>\"']+", "[url]"),
        (r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", "[email]"),
        (r"(?i)(?<![A-Za-z0-9_-])(?:sk-[A-Za-z0-9_-]{12,}|gh[pousr]_[A-Za-z0-9]{20,}|AKIA[A-Z0-9]{16}|AIza[0-9A-Za-z_-]{30,})(?![A-Za-z0-9_])", "[secret]"),
        (r"(?i)(?:file:///?|(?<![A-Za-z])[A-Za-z]:[\\/][^\s]*|\\\\[^\\\s]+\\[^\s]+|(?<![\w.])/(?:[^\s/]+/)+[^\s]*)", "[path]"),
        (r"(?i)(?:^|\s)(?:~[\\/]|~\\\\|(?:[^\s:'\"]+\.)?[^\s:']:\\).*?(?=\s|$)", " [path] "),
        (r"(?<![A-Za-z0-9_])(?=[A-Za-z0-9_-]*\d)[A-Za-z0-9_-]{10,}(?![A-Za-z0-9_])", "[id]"),
        (r"(?<![0-9])[+]?\d[\d .()+-]{7,}\d(?![0-9])", "[id]"),
    )
    for pattern, marker in rules:
        s = re.sub(pattern, lambda m, marker=marker: "[id]" if marker == "[id]" and sum(c.isdigit() for c in m[0]) >= (4 if any(c.isalpha() for c in m[0]) else 7) else (marker if marker != "[id]" else m[0]), s)
    # Collapse adjacent repeated path placeholders from consecutive path tokens.
    import re as _re_collapse
    s = _re_collapse.sub(r"(\[path\](?:\s+\[path\])+)", "[path]", s)
    # Raw sensitive data is gone before joining and normalization.
    return " ".join(s.split())


def cache_key(query: str, locale: str, provider: str) -> str:
    """Hash canonical scrubbed query + BCP-47-ish locale + provider; no query persisted."""
    if not isinstance(locale, str) or not re.fullmatch(r"[A-Za-z]{2,3}(?:-[A-Za-z0-9]{2,8})*", locale.strip()):
        raise CacheError("locale must be a language tag (e.g. en-US), not a path/query")
    if not isinstance(provider, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,63}", provider):
        raise CacheError("invalid provider")
    clean = scrub_query(query)
    # Strip residual character token boundaries left by substitutions ("@.").
    normalized = clean.casefold()
    if not normalized:
        raise CacheError("query contains only scrubbed data")
    # Locale is normalized by case for the same language region. Provider stays
    # case-sensitive because provider names may use distinct IDs; no secret here.
    lang = "-".join([locale.strip().split("-")[0].lower(), *[x.upper() if len(x) == 2 else x for x in locale.strip().split("-")[1:]]])
    body = json.dumps({"v": "herness.web-cache.key.v1", "query": normalized, "locale": lang, "provider": provider}, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    return "wc1-" + hashlib.sha256(body).hexdigest()


@contextlib.contextmanager
def _lock(path: Path):
    """Nondeletable OS advisory lock; no timeout/polling, no daemon."""
    lock_path = path.with_name(path.name + ".lock")
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(str(lock_path), os.O_CREAT | os.O_RDWR, 0o600)
    try:
        if os.name == "nt":
            import msvcrt
            if os.fstat(fd).st_size == 0:
                os.write(fd, b"\0")
            os.lseek(fd, 0, os.SEEK_SET)
            msvcrt.locking(fd, msvcrt.LK_LOCK, 1)
        else:
            import fcntl
            fcntl.flock(fd, fcntl.LOCK_EX)
        yield
    finally:
        try:
            if os.name == "nt":
                import msvcrt
                os.lseek(fd, 0, os.SEEK_SET)
                msvcrt.locking(fd, msvcrt.LK_UNLCK, 1)
            else:
                import fcntl
                fcntl.flock(fd, fcntl.LOCK_UN)
        finally:
            os.close(fd)


def make_record(query: str, locale: str, provider: str, *, results_json, fetched_at: datetime, ttl_seconds: int, source_url: str | None = None) -> dict:
    """Explicit write record; content digest covers canonical response payload only.

    ``results_json`` must be JSON-serializable API result data (never raw secret
    headers/credentials). fetched_at is caller's trusted UTC clock, not wall clock.
    ``source_url`` is optional provenance; do not embed authenticated URLs.
    """
    if type(ttl_seconds) is not int or not 0 < ttl_seconds <= MAX_TTL_SECONDS:
        raise CacheError(f"ttl_seconds must be an integer in 1..{MAX_TTL_SECONDS}")
    fetched = _utc(fetched_at)
    if not isinstance(results_json, (dict, list)) or not results_json:
        raise CacheError("results_json must be a nonempty API result object/array")
    try:
        canonical_content = json.dumps(results_json, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    except (ValueError, TypeError, RecursionError) as exc:
        raise CacheError("non-JSON result content") from exc
    if len(canonical_content.encode("utf-8")) > MAX_RECORD_BYTES:
        raise CacheError("cache record response too large")
    if source_url is not None and (not isinstance(source_url, str) or len(source_url) > 4096 or re.search(r"[@\s?#\\]|%(?:[0-9a-fA-F]{2})", source_url) or not re.match(r"https?://[A-Za-z0-9.-]+(?::\d{1,5})?(?:/[^?#]*)?\Z", source_url)):
        raise CacheError("source_url must be a safe public provenance URL, without userinfo/query/fragment")
    expires = fetched + timedelta(seconds=ttl_seconds)
    return {"schema": SCHEMA, "key": cache_key(query, locale, provider), "locale": locale.strip(), "provider": provider,
            "fetched_at": iso(fetched), "expires_at": iso(expires), "ttl_seconds": ttl_seconds,
            "content_sha256": hashlib.sha256(canonical_content.encode("utf-8")).hexdigest(),
            "source_url": source_url, "results": results_json}


def _parse_time(s: object) -> datetime:
    if not isinstance(s, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z", s):
        raise CacheError("invalid UTC timestamp")
    return datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)


def validate_record(rec: object, *, key: str | None = None, now: datetime | None = None) -> str:
    """Validate shape and content digest; return status lookup relative to trusted now."""
    if not isinstance(rec, dict) or rec.get("schema") != SCHEMA:
        raise CacheError("unknown cache record schema")
    for f in ("key", "locale", "provider", "fetched_at", "expires_at", "content_sha256", "ttl_seconds", "results"):
        if f not in rec:
            raise CacheError(f"missing cache field {f}")
    if not isinstance(rec["key"], str) or not re.fullmatch(r"wc1-[0-9a-f]{64}", rec["key"]): raise CacheError("bad key")
    if key is not None and rec["key"] != key: raise CacheError("wrong cache key")
    if not isinstance(rec["content_sha256"], str) or not re.fullmatch(r"[0-9a-f]{64}", rec["content_sha256"]): raise CacheError("bad content hash")
    fetched, expires = _parse_time(rec["fetched_at"]), _parse_time(rec["expires_at"])
    ttl = rec["ttl_seconds"]
    if type(ttl) is not int or not 0 < ttl <= MAX_TTL_SECONDS or expires - fetched != timedelta(seconds=ttl): raise CacheError("inconsistent TTL")
    if not isinstance(rec["results"], (dict, list)) or not rec["results"]: raise CacheError("empty results payload")
    body = json.dumps(rec["results"], sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    if len(body.encode("utf-8")) > MAX_RECORD_BYTES: raise CacheError("oversized result content")
    if hashlib.sha256(body.encode("utf-8")).hexdigest() != rec["content_sha256"]: raise CacheError("content digest mismatch")
    if rec.get("source_url") is not None and (not isinstance(rec["source_url"], str) or re.search(r"[@\s?#\\]|%(?:[0-9a-fA-F]{2})", rec["source_url"]) or not re.match(r"https?://[A-Za-z0-9.-]+(?::\d{1,5})?(?:/[^?#]*)?\Z", rec["source_url"])): raise CacheError("unsafe source url")
    if now is None: return "unknown"
    n = _utc(now)
    if n < fetched: return "clock-before-fetch"
    return "fresh" if fetched <= n < expires else "stale" if n >= expires else "valid-not-yet-fetched"


def append(path: str | Path, record: dict) -> dict:
    """Posix/Win lock; serialize + validate before a single locked append.

    Byte comparisons are not used for updates: same key with new content is a
    later record; lookup picks the newest valid version. An interrupted line does
    not make prior complete records disappear. A torn partial makes later direct
    appends ambiguous, so append refuses a non-newline-terminated log (no rewrite).
    """
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists() and (target.is_dir() or target.is_symlink()):
        raise CacheError("cache log must be a regular file")
    validate_record(record, key=record.get("key") if isinstance(record, dict) else None)
    line = (json.dumps(record, ensure_ascii=False, separators=(",", ":"), allow_nan=False) + "\n").encode("utf-8")
    with _lock(target):
        target.parent.mkdir(parents=True, exist_ok=True)
        if target.exists():
            with target.open("rb") as fh:
                fh.seek(0, os.SEEK_END)
                if fh.tell():
                    fh.seek(-1, os.SEEK_END)
                    if fh.read(1) != b"\n":
                        raise CacheError("unterminated cache log tail; refusing append")
        fd = os.open(str(target), os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
        try:
            written = os.write(fd, line)
            if written != len(line):
                raise OSError("short locked cache write")
            os.fsync(fd)
        finally:
            os.close(fd)
    return record


def _read(path: Path, key: str, now: datetime) -> dict:
    """Newest VERIFIED entry for key. Future, expired or corrupt never hits."""
    if not path.is_file(): return {"status": "miss", "record": None, "reason": "not present"}
    last_valid = None
    newer_invalid = False
    with _lock(path):
        try:
            fd = os.open(str(path), os.O_RDONLY)
            with os.fdopen(fd, "rb") as fh:
                raw = fh.read()
        except OSError as exc:
            raise CacheError("unreadable cache log") from exc
    for line in raw.splitlines():
        if not line.strip(): continue
        try:
            r = json.loads(line.decode("utf-8"))
        except (UnicodeError, ValueError):
            newer_invalid = True
            continue
        if not isinstance(r, dict) or r.get("key") != key:
            continue
        try:
            status = validate_record(r, key=key, now=now)
        except (CacheError, ValueError, TypeError):
            newer_invalid = True
            continue
        if status not in ("fresh", "stale"):
            newer_invalid = True
            continue
        if status == "stale":
            # A stale record never replaces an already fresh newer record. If it is
            # the latest valid fetched record (or no fresh record yet), keep it
            # as stale candidate (without resurrecting an older one over newer).
            if last_valid is None or _parse_time(r["fetched_at"]) >= _parse_time(last_valid["fetched_at"]):
                last_valid = r
            newer_invalid = False
            continue
        if last_valid is not None and _parse_time(r["fetched_at"]) < _parse_time(last_valid["fetched_at"]):
            # A late write with an older observed fetch time cannot resurrect it.
            continue
        if last_valid is not None:
            # Same instant/parallel writes: deterministic tie on serialized bytes.
            if r["fetched_at"] == last_valid["fetched_at"] and json.dumps(r, sort_keys=True, ensure_ascii=False) < json.dumps(last_valid, sort_keys=True, ensure_ascii=False):
                continue
        last_valid, newer_invalid = r, False
    if last_valid is None:
        return {"status": "corrupt" if newer_invalid else "miss", "record": None, "reason": "no verified matching record"}
    status = validate_record(last_valid, key=key, now=now)
    return {"status": status, "record": last_valid,
            "reason": "verified content digest"}


def lookup(path: str | Path, query: str, locale: str, provider: str, *, now: datetime) -> dict:
    """Read-only result with freshness. Only a verified FRESH entry has a hit."""
    key = cache_key(query, locale, provider)
    out = _read(Path(path), key, _utc(now))
    out.update(key=key, hit=out["status"] == "fresh", now=iso(now))
    return out


def freshness(record: dict, *, now: datetime) -> dict:
    """Caller can report age/expiry without trusting a model's summary."""
    status = validate_record(record, now=now)
    remaining = int((_parse_time(record["expires_at"]) - _utc(now)).total_seconds())
    return {"status": status, "remaining_seconds": None if status == "clock-before-fetch" else max(0, remaining), "fetched_at": record["fetched_at"], "expires_at": record["expires_at"], "content_sha256": record["content_sha256"]}


def compact(path: str | Path, *, now: datetime, keep_stale: bool = False) -> dict:
    """Opt-in maintenance: rewrite the log keeping only the newest valid record per key.

    Expired records (freshness(record, now)['stale']) are dropped unless keep_stale=True.
    Corrupt lines are dropped. Under the same advisory lock, write temp + os.replace.
    Returns {before, after, dropped_expired, dropped_corrupt}. No network.
    """
    target = Path(path)
    if not target.exists():
        return {"before": 0, "after": 0, "dropped_expired": 0, "dropped_corrupt": 0}
    with _lock(target):
        latest: dict[str, dict] = {}
        before = 0; corrupt = 0; expired = 0
        for raw in target.read_text(encoding="utf-8", errors="replace").splitlines():
            if not raw.strip():
                continue
            before += 1
            try:
                rec = json.loads(raw)
                key = rec.get("key") if isinstance(rec, dict) else None
                validate_record(rec, key=key)
            except Exception:
                corrupt += 1
                continue
            latest[str(key)] = rec
        keep: list[dict] = []
        for key, rec in latest.items():
            try:
                # freshness() returns status "stale"/"clock-before-fetch" rather than a
                # bool 'stale' key; remaining_seconds == 0 or future-clock status means
                # the record must not be treated as fresh.
                fr = freshness(rec, now=now)
                stale = fr.get("status") != "fresh" or fr.get("remaining_seconds") == 0
            except Exception:
                stale = True
            if stale and not keep_stale:
                expired += 1
                continue
            keep.append(rec)
        tmp = target.with_name(target.name + ".compact.tmp")
        data = "".join(json.dumps(r, ensure_ascii=False, separators=(",", ":"), allow_nan=False) + "\n" for r in keep)
        with open(tmp, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(data); fh.flush(); os.fsync(fh.fileno())
        os.replace(tmp, target)
    return {"before": before, "after": len(keep), "dropped_expired": expired, "dropped_corrupt": corrupt}
