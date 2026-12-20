"""PIPELINE_RECALL (offline) + проверка чувствительности экзамена к внесённому дефекту.
НЕ является COLLECTOR_RECALL: реальный сборщик проверяется только на Windows (R0.3)."""
from __future__ import annotations
import json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from core import agent_view as av
from tools import av_fixture_app as fx


def _emitted_keys(doc):
    keys = set()
    for e in doc["entities"]:
        if not e["caps"]:
            continue
        aid = e["sig"]["aid"]
        rect_screen = [e["rect"][0] + doc["frame"]["client_rect_screen"][0],
                       e["rect"][1] + doc["frame"]["client_rect_screen"][1],
                       e["rect"][2], e["rect"][3]]
        keys.add(aid or "%d|%s|%s" % (e["role_id"], e["name_norm"], ",".join(map(str, rect_screen))))
    return keys


def run(plant: float = 0.0, seed: int = 1337) -> dict:
    raw = fx.build(seed)
    inv = fx.inventory(raw)
    truth = {fx.match_key_rec(r) for r in inv}
    used = fx.plant_drop(raw, plant, seed) if plant > 0 else raw
    doc = av.make_snapshot(used, seq=1, at_ms=1000)
    got = _emitted_keys(doc)
    tp = len(truth & got)
    return {"kind": "PIPELINE_RECALL", "plant_drop": plant, "seed": seed,
            "truth_n": len(truth), "emitted_n": len(got), "tp": tp,
            "recall": round(tp / max(1, len(truth)), 4),
            "precision": round(tp / max(1, len(got)), 4),
            "coverage_complete": doc["coverage"]["complete"], "view_id": doc["view_id"]}


def main() -> int:
    clean, planted = run(0.0), run(0.2)
    ok = clean["recall"] == 1.0 and planted["recall"] < 0.95
    res = {"tool": "av_recall_exam", "status": "PASS" if ok else "FAIL",
           "clean": clean, "planted": planted,
           "note": "offline exam measures pipeline loss, NOT collector loss (Windows R0.3)"}
    print(json.dumps(res, ensure_ascii=False, indent=1))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
