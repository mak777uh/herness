#!/usr/bin/env python
"""Agent-View CLI. R0: offline (--raw). Windows-сборщик — R0.3, честно NOT_IMPLEMENTED_R03."""
from __future__ import annotations
import argparse, json, pathlib, sys, time
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from core import agent_view as av
from core import agent_view_codec as codec


def _emit(obj, out=None, code=0):
    txt = json.dumps(obj, ensure_ascii=False, indent=1)
    if out:
        pathlib.Path(out).parent.mkdir(parents=True, exist_ok=True)
        pathlib.Path(out).write_text(txt, encoding="utf-8")
    print(txt)
    return code


def _err(e: av.AVError, out=None):
    print(json.dumps(e.to_dict(), ensure_ascii=False))
    print(str(e), file=sys.stderr)
    return 2


def main() -> int:
    ap = argparse.ArgumentParser(prog="agent_view")
    sub = ap.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("snapshot")
    s.add_argument("--raw"); s.add_argument("--window"); s.add_argument("--prev")
    s.add_argument("--seq", type=int, default=1); s.add_argument("--at-ms", type=int, default=1000)
    s.add_argument("--level", default="L1_interactive", choices=list(codec.LEVELS))
    s.add_argument("--detail", default="auto"); s.add_argument("--name-policy", default="plain",
                                                               choices=["plain", "hash"])
    s.add_argument("--out"); s.add_argument("--metrics")

    d = sub.add_parser("diff"); d.add_argument("--prev", required=True); d.add_argument("--cur", required=True)
    d.add_argument("--out")
    e = sub.add_parser("explain"); e.add_argument("--view", required=True); e.add_argument("--eid", required=True)
    q = sub.add_parser("query"); q.add_argument("--view", required=True); q.add_argument("--kind")
    q.add_argument("--name-contains"); q.add_argument("--verb")
    sub.add_parser("list-windows")

    a = ap.parse_args()
    try:
        if a.cmd == "list-windows" or (a.cmd == "snapshot" and not a.raw):
            raise av.AVError("NOT_IMPLEMENTED_R03", "Windows UIA collector is R0.3; use --raw for offline core")
        if a.cmd == "snapshot":
            raw = json.loads(pathlib.Path(a.raw).read_text(encoding="utf-8"))
            prev = json.loads(pathlib.Path(a.prev).read_text(encoding="utf-8")) if a.prev else None
            t0 = time.perf_counter()
            store = av.make_snapshot(raw, prev=prev, seq=a.seq, at_ms=a.at_ms,
                                     detail=a.detail, name_policy=a.name_policy)
            view = codec.project(store, a.level)
            build_ms = round((time.perf_counter() - t0) * 1000, 3)
            b_view = len(av.canonical_json(view).encode("utf-8"))
            if b_view > store["limits"]["max_bytes"]:
                view = codec.project(store, "L4_handle")
                b_view = len(av.canonical_json(view).encode("utf-8"))
            m = {"build_ms": build_ms, "bytes_l0": len(av.canonical_json(store).encode("utf-8")),
                 "bytes_view": b_view, "level": view["codec"]["level"],
                 "entities": len(view["entities"]), "capabilities": len(view["capabilities"]),
                 "deltas": len(store["deltas"]), "limits_hit": store["limits"]["hit"],
                 "view_id": store["view_id"], "coverage_complete": store["coverage"]["complete"]}
            if a.metrics:
                pathlib.Path(a.metrics).parent.mkdir(parents=True, exist_ok=True)
                pathlib.Path(a.metrics).write_text(json.dumps(m, ensure_ascii=False, indent=1), encoding="utf-8")
            return _emit(view, a.out)
        if a.cmd == "diff":
            prev = json.loads(pathlib.Path(a.prev).read_text(encoding="utf-8"))
            cur = json.loads(pathlib.Path(a.cur).read_text(encoding="utf-8"))
            return _emit(av.diff(prev, cur), a.out)
        if a.cmd == "explain":
            store = json.loads(pathlib.Path(a.view).read_text(encoding="utf-8"))
            return _emit(av.explain(store, a.eid))
        if a.cmd == "query":
            doc = json.loads(pathlib.Path(a.view).read_text(encoding="utf-8"))
            return _emit({"results": av.query(doc, kind=a.kind, name_contains=a.name_contains, verb=a.verb)})
    except av.AVError as e:
        return _err(e)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
