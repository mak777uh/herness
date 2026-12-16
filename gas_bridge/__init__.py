"""T-140: read-only herness <-> GAS/GOS verified bridge P1."""
from .bridge import (
    ACTION_FORGE,
    BRIDGE_SCHEMA,
    CAPABILITY_SCHEMA,
    BridgeError,
    GasBridge,
    capability_hash,
    public_key_text,
    verify_artifact,
    verify_deed,
)

__version__ = "0.1.0-p1"

__all__ = [
    "ACTION_FORGE",
    "BRIDGE_SCHEMA",
    "CAPABILITY_SCHEMA",
    "BridgeError",
    "GasBridge",
    "capability_hash",
    "public_key_text",
    "verify_artifact",
    "verify_deed",
]
