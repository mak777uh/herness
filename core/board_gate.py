"""T-421 / F-19: 1 MiB board save gate helpers (read-only policy, pure functions).

The gate is enforced by `TaskBoard._save_locked` BEFORE any temp file is created:
a payload > `MAX_BOARD_BYTES` raises `BoardTooLarge` (a TaskProtocolError) and
the existing board file stays byte-identical (no partial write, no truncation).
"""
from __future__ import annotations

SCHEMA = "herness.board.size-gate.v1"
MAX_BOARD_BYTES = 1024 * 1024          # 1 MiB, same limit as gate_bigfiles


def board_health(payload: bytes) -> dict:
    """Health metric for one serialized board payload."""
    size = len(payload)
    return {
        "schema": SCHEMA,
        "bytes": size,
        "limit_bytes": MAX_BOARD_BYTES,
        "headroom_bytes": MAX_BOARD_BYTES - size,
        "ratio": round(size / MAX_BOARD_BYTES, 4),
        "ok": size <= MAX_BOARD_BYTES,
        "status": "ok" if size <= MAX_BOARD_BYTES else "too_large",
    }


def check_board_size(payload: bytes) -> dict:
    """Raises ValueError-free typed result: {"ok": bool, ...metrics}."""
    health = board_health(payload)
    if not health["ok"]:
        health["error"] = (f"board payload {health['bytes']} bytes exceeds 1 MiB gate "
                           f"({MAX_BOARD_BYTES} bytes); nothing was written")
    return health
