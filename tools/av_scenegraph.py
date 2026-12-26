"""SceneGraph v0 — unified element schema for perceive/act/verify (T4.3)."""
from __future__ import annotations
import json
from dataclasses import dataclass, asdict, field
from typing import Optional, List

SCHEMA_VERSION = 0

@dataclass
class SceneNode:
    eid: str
    role: str
    name: str = ""
    rect: List[int] = field(default_factory=lambda: [0,0,0,0])
    source: str = "uia"   # uia|cdp|ocr|pixel
    conf: float = 1.0
    provenance: str = ""
    rev: int = 0
    is_password: bool = False

    def to_dict(self):
        return asdict(self)

def merge_channels(nodes_by_source):
    """Merge multiple channel node lists; conflict -> UNKNOWN (None entry)."""
    # Simple: union by (role,name) key; if sources disagree on rect -> None marker
    merged = {}
    for src, nodes in nodes_by_source.items():
        for n in nodes:
            key = (n.role, n.name)
            if key in merged and merged[key].rect != n.rect:
                merged[key] = None  # conflict -> UNKNOWN
            elif key not in merged:
                merged[key] = n
    out = []
    for k, v in merged.items():
        if v is None:
            out.append({"eid": "conflict", "role": k[0], "name": k[1],
                        "source": "conflict", "verdict": "UNKNOWN"})
        else:
            out.append(v.to_dict())
    return out
