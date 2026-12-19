"""T-511 (research prototype): zero-download weight artifact preflight.

Concept derived from the-shop/weightscan (MITNC-1.0, upstream HEAD
8e44bd117e57ea3e42b7bebd164ce5545058f075 consulted 2026-12-19): inspect model
artifacts via small ranged reads of header/offset tables instead of downloading
full weights; detect layout anomalies (overlaps/out-of-range/trailing bytes).
This is a pure stdlib helper over caller-supplied byte ranges — NO network, NO
file writes, NO actual downloading; a future caller may plug an HTTP Range fetcher
(only after herness egress gates: allowlist, peer pinning, T-491 robots/terms).
Not wired into runtime.
"""
from __future__ import annotations

import struct
from dataclasses import dataclass
from typing import Any, Callable, Iterable, Sequence


class PreflightError(ValueError):
    pass


@dataclass(frozen=True)
class RangePlan:
    offset: int
    length: int
    purpose: str


def plan_gguf_header() -> list[RangePlan]:
    """Minimal header plan: magic(4)+version(4)+tensor_count(8)+metadata_count(8) = 24 bytes."""
    return [RangePlan(0, 24, "gguf-header")]


def parse_gguf_header(header: bytes) -> dict[str, Any]:
    """Parse first 24 bytes of GGUF v2/v3 little-endian."""
    if len(header) < 24:
        raise PreflightError("short-gguf-header")
    magic = header[:4]
    if magic != b"GGUF":
        raise PreflightError("bad-magic")
    version, tensor_count, metadata_count = struct.unpack_from("<IQQ", header, 4)
    if version not in (2, 3):
        raise PreflightError(f"unsupported-version:{version}")
    if tensor_count > 10_000_000 or metadata_count > 10_000_000:
        raise PreflightError("implausible-count")
    return {"magic": "GGUF", "version": version, "tensor_count": tensor_count, "metadata_count": metadata_count}


def check_gguf_tensor_layout(tensors: Sequence[dict[str, Any]], *, file_size: int | None = None,
                             data_start: int = 0) -> dict[str, Any]:
    """Static layout checks on tensor descriptors `{name, offset, nbytes}`:
    negative/overflow/overlap/trailing-gap/out-of-range. `nbytes` is byte length."""
    if file_size is not None and file_size < 0:
        raise PreflightError("bad-file-size")
    spans: list[tuple[int, int, str]] = []
    issues: list[str] = []
    for i, t in enumerate(tensors):
        name = str(t.get("name", f"tensor{i}"))
        try:
            off = int(t["offset"]); n = int(t["nbytes"])
        except Exception as exc:
            raise PreflightError("bad-tensor-descriptor") from exc
        if off < 0 or n < 0:
            raise PreflightError("negative-offset")
        if n == 0:
            issues.append(f"zero-size:{name}")
        start = data_start + off
        end = start + n
        if file_size is not None and end > file_size:
            issues.append(f"out-of-range:{name}")
        spans.append((start, end, name))
    ordered = sorted(spans, key=lambda s: (s[0], s[1], s[2]))
    for (s1, e1, n1), (s2, e2, n2) in zip(ordered, ordered[1:]):
        if s2 < e1:
            issues.append(f"overlap:{n1}:{n2}")
        elif s2 > e1 and file_size is not None:
            # possible trailing/gap bytes between tensors — flag as observation only
            pass
    # trailing bytes after last tensor
    if ordered and file_size is not None:
        max_end = max(e for _, e, _ in ordered)
        if file_size > max_end:
            issues.append(f"trailing-bytes:{file_size - max_end}")
        if data_start > 0 and ordered and min(s for s, _, _ in ordered) < data_start:
            issues.append("before-data-start")
    return {"ok": not issues, "issues": issues, "tensor_count": len(tensors), "file_size": file_size,
            "covered_bytes": sum(e - s for s, e, _ in ordered if e > s)}


def parse_safetensors_header_json(prefix: bytes, *, file_size: int | None = None,
                                  expected_data_offset: int | None = None) -> dict[str, Any]:
    """Parse SafeTensors prefix: 8-byte LE header length + JSON header (prefix must
    contain those full N bytes; caller fetches only that range)."""
    if len(prefix) < 8:
        raise PreflightError("short-size-prefix")
    (n,) = struct.unpack("<Q", prefix[:8])
    if n == 0 or n > 100_000_000:
        raise PreflightError("bad-header-length")
    if len(prefix) < 8 + n:
        raise PreflightError("truncated-header-json")
    rawh = prefix[8:8 + n]
    # Hard fail if not JSON-serializable object; caller supplies stdlib json parse
    import json
    try:
        data = json.loads(rawh.decode("utf-8"))
    except Exception as exc:
        raise PreflightError("bad-header-json") from exc
    if not isinstance(data, dict):
        raise PreflightError("header-not-object")
    data_offset = 8 + n
    if expected_data_offset is not None and data_offset != expected_data_offset:
        raise PreflightError("data-offset-mismatch")
    tensors: list[dict[str, Any]] = []
    issues: list[str] = []
    for name, spec in data.items():
        if not isinstance(spec, dict) or "data_offsets" not in spec:
            issues.append(f"no-data-offsets:{name}")
            continue
        try:
            start, end = spec["data_offsets"]; start = int(start); end = int(end)
        except Exception:
            raise PreflightError("bad-data-offsets")
        if start < 0 or end < start:
            issues.append(f"bad-range:{name}")
            continue
        tensors.append({"name": name, "offset": start, "nbytes": end - start, "dtype": spec.get("dtype", "")})
    layout = check_gguf_tensor_layout(tensors, file_size=file_size - data_offset if file_size is not None else None,
                                       data_start=0)
    issues.extend(layout["issues"])
    return {"ok": not issues, "issues": issues, "header_bytes": n, "data_offset": data_offset,
            "tensor_count": len(tensors), "file_size": file_size}


def scan_tail_tail(data: bytes, *, max_tail: int = 64) -> dict[str, Any]:
    """Heuristic: inspect trailing bytes for common embedded executable/archive signatures.
    Purely informational; not a malware verdict. `ok` is True only when scanned data
    is non-empty and has no suspicious signature."""
    if not data:
        return {"ok": False, "found": [], "text_hits": [], "reason": "empty" }
    tail = data[-max_tail:] if max_tail > 0 else b""
    sigs = {"PE": b"MZ", "ELF": b"\x7fELF", "ZIP": b"PK\x03\x04", "GZIP": b"\x1f\x8b", "7Z": b"7z\xbc\xaf\x27\x1c"}
    found = [k for k, s in sigs.items() if s in tail]
    # second detection: suspicious extensions/names in tail text
    text_hits = [k for k in (b".exe", b".dll", b"powershell", b"cmd.exe", b"<script") if k.lower() in tail.lower()]
    return {"ok": not found and not text_hits, "found": found, "text_hits": [x.decode('ascii','replace') for x in text_hits]}


def zero_download_preflight(kind: str, ranges: dict[str, bytes]) -> dict[str, Any]:
    """Entry: kind='gguf-header' -> parse header; kind='safetensors' -> parse header+layout;
    caller only fetched those ranges. No I/O here."""
    if kind == "gguf-header":
        r = parse_gguf_header(ranges.get("header", b""))
        return {"ok": True, **r}
    if kind == "safetensors":
        return parse_safetensors_header_json(ranges.get("header", b""), file_size=ranges.get("file_size"))
    raise PreflightError(f"unknown-kind:{kind}")
