"""T-502 (T-450a): deterministic local cache core -- TTL, digest, roundtrip only.

Scope boundary (deliberate split from T-450):
  * This core knows NOTHING about scrubbing, PII, emails, paths or secret-like
    strings. The opaque lookup key is produced by a caller-supplied key
    function (for T-450 that is ``web_cache.cache_key``). A key must already
    be privacy-safe: it is the only identity written to the JSONL log.
  * No network, no live wall-clock calls, no daemon, no telemetry, no
    credentials, no global activation. The caller supplies the UTC clock.
  * Store the JSONL log under a runtime directory chosen by the caller; the
    tests use temp directories only.
  * Corrupt / mismatched / future-clock records never hit; an expired record
    is reported as stale (hit=False). A record contains the opaque key and
    the response payload (which may contain anything the caller chose).

Public API:
  CacheError, SCHEMA, MAX_TTL_SECONDS, MAX_RECORD_BYTES
  iso(dt), parse_time(s), utc(dt)
  canonical_json(value) -> bytes, content_digest(value) -> hex
  make_record(key, results_json, *, fetched_at, ttl_seconds, locale=None,
              provider=None, source_url=None) -> dict
  validate_record(rec, *, key=None, now=None) -> status str
  freshness(record, *, now) -> dict
  append(path, record) -> record
  lookup(path, key, *, now) -> dict    (also exposed as get(path, key, now))
  record_from_line(line) -> dict

Lookup status values: fresh (hit=True), stale (verified expired record,
hit=False, record=None), corrupt (invalid/unverifiable newest candidates only,
hit=False), miss (nothing matching), clock-before-fetch/unverifiable entries
are treated as corrupt candidates. Only fresh returns a record.
"""
from __future__ import annotations

import contextlib
import hashlib
import json
import os
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path

SCHEMA = "herness.web-cache.core.v1"
MAX_TTL_SECONDS = 30 * 24 * 60 * 60
MAX_RECORD_BYTES = 8 * 1024 * 1024

_KEY_RE = re.compile(r"wc1-[0-9a-f]{64}\Z")
_HEX64_RE = re.compile(r"[0-9a-f]{64}\Z")
_TS_RE = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z\Z")


class CacheError(ValueError):
    """Invalid cache API input, inconsistent record or refused operation."""


class _CacheMiss(Exception):
    """Internal: a candidate line is corrupt/inconsistent; never returned."""


def utc(dt: datetime) -> datetime:
    """Return a timezone-aware datetime converted to UTC; reject naive input."""
    if not isinstance(dt, datetime) or dt.tzinfo is None or dt.utcoffset() is None:
        raise CacheError("trusted timezone-aware datetime required")
    return dt.astimezone(timezone.utc)


def iso(dt: datetime) -> str:
    """Canonical second-precision UTC timestamp string."""
    return utc(dt).strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_time(s: object) -> datetime:
    """Parse a canonical UTC timestamp; reject anything else."""
    if not isinstance(s, str) or not _TS_RE.fullmatch(s):
        raise CacheError("invalid UTC timestamp")
    return datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)


def canonical_json(value: object) -> bytes:
    """Deterministic UTF-8 JSON bytes (sorted keys, compact, no NaN/Infinity)."""
    try:
        text = json.dumps(value, sort_keys=True, ensure_ascii=False,
                          separators=(",", ":"), allow_nan=False)
    except (ValueError, TypeError, RecursionError) as exc:
        raise CacheError("non-JSON content") from exc
    return text.encode("utf-8")


def content_digest(value: object) -> str:
    """SHA-256 hex digest over canonical JSON bytes of a JSON value."""
    return hashlib.sha256(canonical_json(value)).hexdigest()


def _check_key(key: object) -> str:
    if not isinstance(key, str) or not _KEY_RE.fullmatch(key):
        raise CacheError("cache key must be an opaque wc1-<64 hex> string")
    return key


def _check_locale(locale: object) -> None:
    if locale is not None and (not isinstance(locale, str) or not locale.strip() or len(locale) > 64):
        raise CacheError("locale must be a short non-empty string")


def _check_provider(provider: object) -> None:
    if provider is not None and (not isinstance(provider, str) or not provider.strip() or len(provider) > 64):
        raise CacheError("provider must be a short non-empty string")


def _check_source_url(source_url: object) -> None:
    if source_url is None:
        return
    if not isinstance(source_url, str) or len(source_url) > 4096 or re.search(r"[@\s?#\\]|%(?:[0-9a-fA-F]{2})", source_url) or not re.match(r"https?://[A-Za-z0-9.-]+(?::\d{1,5})?(?:/[^?#]*)?\Z", source_url):
        raise CacheError("source_url must be a safe public provenance URL, without userinfo/query/fragment")


def _payload(value: object) -> tuple[bytes, str]:
    if not isinstance(value, (dict, list)) or not value:
        raise CacheError("results_json must be a nonempty API result object/array")
    body = canonical_json(value)
    if len(body) > MAX_RECORD_BYTES:
        raise CacheError("cache record response too large")
    return body, hashlib.sha256(body).hexdigest()


def make_record(key: str, results_json, *, fetched_at: datetime, ttl_seconds: int,
                locale: str | None = None, provider: str | None = None,
                source_url: str | None = None) -> dict:
    """Build one explicit cache record using the caller's trusted UTC clock.

    ``key`` must already be privacy-safe and canonical (callers such as T-450
    produce it from the raw query; this core never sees the raw query).
    ``results_json`` must be JSON-serializable API result data (never raw
    secret headers/credentials). ``source_url`` is optional provenance; do not
    embed authenticated URLs. The content digest covers the canonical results
    payload only.
    """
    _check_key(key)
    _check_locale(locale)
    _check_provider(provider)
    if type(ttl_seconds) is not int or not 0 < ttl_seconds <= MAX_TTL_SECONDS:
        raise CacheError(f"ttl_seconds must be an integer in 1..{MAX_TTL_SECONDS}")
    fetched = utc(fetched_at)
    body, digest = _payload(results_json)
    _check_source_url(source_url)
    expires = fetched + timedelta(seconds=ttl_seconds)
    return {
        "schema": SCHEMA,
        "key": key,
        "locale": locale.strip() if isinstance(locale, str) else None,
        "provider": provider.strip() if isinstance(provider, str) else None,
        "fetched_at": iso(fetched),
        "expires_at": iso(expires),
        "ttl_seconds": ttl_seconds,
        "content_sha256": digest,
        "source_url": source_url,
        "results": results_json,
    }


def record_from_line(line: object) -> dict:
    """Decode one JSONL line (bytes or str) into a JSON object; raise CacheError."""
    if isinstance(line, (bytes, bytearray)):
        try:
            text = bytes(line).decode("utf-8")
        except UnicodeError as exc:
            raise CacheError("invalid cache line encoding") from exc
    elif isinstance(line, str):
        text = line
    else:
        raise CacheError("cache line must be bytes or str")
    try:
        obj = json.loads(text)
    except ValueError as exc:
        raise CacheError("invalid cache line JSON") from exc
    if not isinstance(obj, dict):
        raise CacheError("cache line must be a JSON object")
    return obj


def _validate(rec: object, *, key: str | None, now: datetime | None) -> tuple[str, datetime, datetime]:
    if not isinstance(rec, dict) or rec.get("schema") != SCHEMA:
        raise CacheError("unknown cache record schema")
    for f in ("key", "locale", "provider", "fetched_at", "expires_at", "content_sha256", "ttl_seconds", "results"):
        if f not in rec:
            raise CacheError(f"missing cache field {f}")
    try:
        _check_key(rec["key"])
    except CacheError as exc:
        raise CacheError("bad key") from exc
    if key is not None and rec["key"] != key:
        raise CacheError("wrong cache key")
    _check_locale(rec["locale"])
    _check_provider(rec["provider"])
    if not isinstance(rec["content_sha256"], str) or not _HEX64_RE.fullmatch(rec["content_sha256"]):
        raise CacheError("bad content hash")
    fetched, expires = parse_time(rec["fetched_at"]), parse_time(rec["expires_at"])
    ttl = rec["ttl_seconds"]
    if type(ttl) is not int or not 0 < ttl <= MAX_TTL_SECONDS or expires - fetched != timedelta(seconds=ttl):
        raise CacheError("inconsistent TTL")
    _payload(rec["results"])
    if content_digest(rec["results"]) != rec["content_sha256"]:
        raise CacheError("content digest mismatch")
    _check_source_url(rec.get("source_url"))
    if now is None:
        return "unknown", fetched, expires
    n = utc(now)
    if n < fetched:
        return "clock-before-fetch", fetched, expires
    return ("fresh" if n < expires else "stale"), fetched, expires


def validate_record(rec: object, *, key: str | None = None, now: datetime | None = None) -> str:
    """Validate shape, TTL arithmetic and content digest; return freshness status.

    Status relative to trusted ``now``: ``fresh`` (fetched_at <= now <
    expires_at), ``stale`` (now >= expires_at), ``clock-before-fetch``
    (now < fetched_at), or ``unknown`` when ``now`` is omitted. Invalid
    records raise ``CacheError`` regardless of ``now``.
    """
    return _validate(rec, key=key, now=now)[0]


def freshness(record: dict, *, now: datetime) -> dict:
    """Report age/expiry without trusting any summary inside the payload."""
    if not isinstance(record, dict):
        raise CacheError("cache record must be an object")
    status, fetched, expires = _validate(record, key=None, now=now)
    n = utc(now)
    remaining = int((expires - n).total_seconds())
    return {
        "status": status,
        "remaining_seconds": None if status == "clock-before-fetch" else max(0, remaining),
        "fetched_at": record["fetched_at"],
        "expires_at": record["expires_at"],
        "content_sha256": record["content_sha256"],
    }


@contextlib.contextmanager
def _lock(path: Path):
    """OS advisory lock on a sibling .lock file; no polling/daemon/timeout."""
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


def append(path: str | Path, record: dict) -> dict:
    """Validate, then append one JSONL record under OS lock.

    The record is validated (schema, digest, TTL) before any write, so a
    refused append never creates the cache file. An unterminated log tail
    makes later appends ambiguous, so append refuses it (no rewrite). Earlier
    complete records are left untouched.
    """
    target = Path(path)
    if not isinstance(record, dict):
        raise CacheError("cache record must be an object")
    validate_record(record, key=record.get("key"))
    line = (json.dumps(record, ensure_ascii=False, separators=(",", ":"), allow_nan=False) + "\n").encode("utf-8")
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists() and (target.is_dir() or target.is_symlink()):
        raise CacheError("cache log must be a regular file")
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


def _newest_verified(raw: bytes, key: str, now: datetime) -> dict:
    """Select the newest verified fresh candidate; never return invalid ones."""
    best: dict | None = None
    best_fetched: datetime | None = None
    best_canonical: bytes | None = None
    stale_fetched: datetime | None = None
    invalid_seen = False
    for raw_line in raw.splitlines():
        if not raw_line.strip():
            continue
        try:
            rec = record_from_line(raw_line)
            if rec.get("key") != key:
                continue
            status, fetched, _expires = _validate(rec, key=key, now=now)
        except CacheError:
            invalid_seen = True
            continue
        if status == "clock-before-fetch":
            invalid_seen = True
            continue
        if status == "stale":
            # Expired but verified: remember it only as a stale signal when no
            # verified fresh record for this key exists. Never returns data.
            if stale_fetched is None or fetched > stale_fetched:
                stale_fetched = fetched
            continue
        canonical = canonical_json(rec)
        if best is not None and best_fetched is not None:
            if fetched < best_fetched:
                continue
            if fetched == best_fetched and canonical >= (best_canonical or b""):
                continue
        best, best_fetched, best_canonical = rec, fetched, canonical
    if best is None:
        if stale_fetched is not None:
            return {"status": "stale", "record": None,
                    "reason": "no fresh verified record; verified record expired"}
        return {"status": "corrupt" if invalid_seen else "miss", "record": None,
                "reason": "no verified matching record"}
    return {"status": "fresh", "record": best, "reason": "verified content digest"}


def lookup(path: str | Path, key: str, *, now: datetime) -> dict:
    """Read-only lookup. Only a verified fresh record for ``key`` is a hit.

    The newest (by fetched_at, then lexicographically smallest canonical
    JSON bytes among verified fresh records) wins regardless of append
    order; an older or corrupt line never replaces it. Stale records are
    reported as status stale but never returned as ``record`` (``hit`` is
    False); clock-before-fetch records are ignored as invalid candidates.
    """
    _check_key(key)
    n = utc(now)
    target = Path(path)
    if not target.exists():
        return {"status": "miss", "record": None, "reason": "not present",
                "key": key, "hit": False, "now": iso(n)}
    if not target.is_file():
        raise CacheError("cache log must be a regular file")
    try:
        with _lock(target):
            fd = os.open(str(target), os.O_RDONLY)
            with os.fdopen(fd, "rb") as fh:
                raw = fh.read()
    except OSError as exc:
        raise CacheError("unreadable cache log") from exc
    out = _newest_verified(raw, key, n)
    out.update(key=key, hit=out["status"] == "fresh", now=iso(n))
    return out


def get(path: str | Path, key: str, *, now: datetime) -> dict:
    """Keyword-friendly alias of :func:`lookup`."""
    return lookup(path, key, now=now)


def _retention_now(now: object) -> datetime:
    """Retention is a pure function: epoch-aware UTC now; never reads a wall clock."""
    return utc(now)


def stats(entries, *, now: datetime) -> dict:
    """Count accepted, already-verified entries by TTL; never changes records.

    Every input is revalidated (tampered payload/TTL not counted as fresh).
    ``fresh`` means usable before expiry and at/after fetched_at; stale means
    verified and expired. Future-clock is separate from stale. Invalid input
    is counted but not passed; optional later duplicate versions for a key are
    reported separately (this helper never deletes history).
    """
    n = _retention_now(now)
    if not isinstance(entries, (list, tuple, dict)):
        raise CacheError("entries must be list/tuple/dict")
    if isinstance(entries, dict):
        entries = list(entries.values())
    counts = {"total": 0, "fresh": 0, "stale": 0, "future": 0, "invalid": 0}
    keys: dict[str, list[dict]] = {}
    for rec in entries:
        counts["total"] += 1
        try:
            status, _fetched, _expires = _validate(rec, key=None, now=n)
        except CacheError:
            counts["invalid"] += 1
            continue
        if status == "fresh": counts["fresh"] += 1
        elif status == "stale": counts["stale"] += 1
        else: counts["future"] += 1
        keys.setdefault(rec["key"], []).append(rec)
    duplicate_versions = 0
    newest = []
    for same in keys.values():
        best = max(same, key=lambda r: r["fetched_at"])
        best_fetch = best["fetched_at"]
        tied = [r for r in same if r["fetched_at"] == best_fetch]
        best = min(tied, key=canonical_json)
        st, _, _ = _validate(best, key=best["key"], now=n)
        duplicate_versions += max(0, len(same) - 1)
        newest.append({"key": best["key"], "status": st, "fetched_at": best["fetched_at"], "expires_at": best["expires_at"]})
    counts.update(unique_keys=len(keys), duplicate_versions=duplicate_versions,
                  newest_fresh=sum(r["status"] == "fresh" for r in newest),
                  newest_stale=sum(r["status"] == "stale" for r in newest),
                  newest_future=sum(r["status"] == "future" for r in newest))
    return counts


def purge_by_age(entries, now: datetime, max_age_s: float) -> tuple[list[dict], list[dict]]:
    """Return (kept, removed); expired or too old relative to fetched_at removed.

    ``max_age_s`` must be finite and nonnegative; zero keeps none. An entry
    with future fetched_at relative to caller's now is retained (not expired
    proof); tampered entries are retained for explicit operator inspection.
    Ordered kept list is a new list, original input/mapping untouched.
    """
    from math import isfinite
    n = _retention_now(now)
    if type(max_age_s) is bool or not isinstance(max_age_s, (int, float)) or not isfinite(max_age_s) or max_age_s < 0:
        raise CacheError("max_age_s must be a finite nonnegative number")
    if not isinstance(entries, (list, tuple)):
        raise CacheError("entries must be a list/tuple")
    kept, removed = [], []
    for rec in entries:
        try:
            status, fetched, _exp = _validate(rec, key=None, now=n)
        except CacheError:
            kept.append(rec)
            continue
        if status == "stale" or (status == "fresh" and (n - fetched).total_seconds() > max_age_s):
            removed.append(rec)
        else:
            kept.append(rec)
    return kept, removed


def purge_by_predicate(entries, predicate) -> tuple[list[dict], list[dict]]:
    """Return (kept, removed) using an explicit caller-supplied retention predicate.

    Predicate gets one validated record and returns True to REMOVE it (predicate
    of bad records refused; no implicit destructive default). Records are
    copied shallowly; exact input entries remain untouched. Errors fail closed.
    """
    if not isinstance(entries, (list, tuple)):
        raise CacheError("entries must be a list/tuple")
    if not callable(predicate):
        raise CacheError("predicate must be callable")
    kept, removed = [], []
    for rec in entries:
        try:
            _validate(rec, key=None, now=None)
        except CacheError:
            kept.append(rec)  # corrupt history not auto-discarded by predicate
            continue
        hit = predicate(dict(rec))
        if type(hit) is not bool:
            raise CacheError("predicate must return a bool")
        (removed if hit else kept).append(rec)
    return kept, removed
