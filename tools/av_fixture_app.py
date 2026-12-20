"""Синтетическое окно с ТОЧНОЙ описью (planted ground truth) + возмущения + ghost-переходы.
Никакого Win32: это генератор данных провайдера. Реальное окно (Tkinter) — R0.3."""
from __future__ import annotations
import copy, json, random

CANARY = "CANARY-SECRET-8f3a2b"
WIN_RECT = [100, 100, 816, 639]
CLI_RECT = [108, 131, 800, 600]


def _n(key, parent, ct, aid, name, rect, patterns=(), **kw):
    d = {"_key": key, "_parent_key": parent, "control_type": ct, "automation_id": aid,
         "name": name, "_rect": list(rect), "patterns": list(patterns),
         "class": "FixtureCtl", "enabled": True, "offscreen": False, "focused": False,
         "is_password": False, "value": None, "runtime_id": "rt-" + key}
    d.update(kw)
    return d


def _nodes(seed=1337):
    N = [
        _n("root", None, 50032, "", "AV Fixture — synth", [0, 0, 800, 600]),
        _n("tb", "root", 50021, "tbMain", "Панель", [0, 0, 800, 32]),
        _n("save", "tb", 50000, "btnSave", "Сохранить", [4, 4, 80, 24], ["InvokePattern"]),
        _n("open", "tb", 50000, "btnOpen", "Открыть", [88, 4, 80, 24], ["InvokePattern"]),
        _n("run", "tb", 50000, "btnRun", "Запустить", [172, 4, 90, 24], ["InvokePattern"]),
        _n("form", "root", 50026, "grpForm", "Форма", [0, 40, 400, 180]),
        _n("lblname", "form", 50020, "lblName", "Имя", [8, 8, 60, 20]),
        _n("name", "form", 50004, "txtName", "Имя", [72, 8, 300, 24], ["ValuePattern"], value="Анна", focused=True),
        _n("lblpwd", "form", 50020, "lblPwd", "Пароль", [8, 40, 60, 20]),
        _n("secret", "form", 50004, "txtSecret", "Пароль", [72, 40, 300, 24], ["ValuePattern"],
           is_password=True, value=CANARY, legacy_value=CANARY, text_document=CANARY),
        _n("agree", "form", 50002, "chkAgree", "Согласен", [8, 72, 120, 20], ["TogglePattern"], toggle_state=False),
        _n("list", "root", 50008, "lstItems", "Список", [420, 40, 360, 300], ["ScrollPattern"]),
    ]
    for i in range(1, 6):
        N.append(_n("item%d" % i, "list", 50007, "item%d" % i, "Элемент %d" % i,
                    [424, 44 + 28 * (i - 1), 352, 24], ["SelectionItemPattern"], offscreen=(i >= 4)))
    N += [
        _n("canvas", "root", 50033, "pnlCanvas", "Холст", [0, 240, 400, 300]),
        _n("sb", "root", 50017, "sbMain", "Статус", [0, 560, 800, 40]),
        _n("status", "sb", 50020, "lblStatus", "Готово", [8, 8, 200, 20]),
        _n("twinA", "form", 50000, "", "OK", [8, 100, 60, 24], ["InvokePattern"]),
        _n("twinB", "form", 50000, "", "OK", [72, 100, 60, 24], ["InvokePattern"]),
    ]
    return N


def _raw(nodes, win_rect=None, cli_rect=None, seed=1337, complete=True):
    wr = list(win_rect or WIN_RECT); cr = list(cli_rect or CLI_RECT)
    ox, oy = cr[0], cr[1]
    idx = {n["_key"]: i for i, n in enumerate(nodes)}
    out = []
    for n in nodes:
        m = {k: v for k, v in n.items() if k != "_rect"}
        m["parent"] = idx.get(n["_parent_key"])
        m["rect_screen"] = [n["_rect"][0] + ox, n["_rect"][1] + oy, n["_rect"][2], n["_rect"][3]]
        out.append(m)
    return {"provider": "synthetic",
            "read": {"call": "Fixture.Read", "at_ms": 1000, "dur_ms": 12, "rc": 0, "count": len(out)},
            "complete": complete,
            "window": {"hwnd": 197602, "pid": 4242, "class": "AVFixture", "title": "AV Fixture — synth",
                       "window_rect_screen": wr, "client_rect_screen": cr, "dpi": 96, "minimized": False},
            "nodes": out,
            "unobserved_areas": [[0 + ox, 240 + oy, 400, 300]],
            "unknowns": [{"area": [0 + ox, 240 + oy, 400, 300], "what": "no UIA descendants",
                          "suggested_probe": "ocr"}],
            "side_effects": []}


def build(seed=1337) -> dict:
    return _raw(_nodes(seed), seed=seed)


def build_large(n=600, seed=1337) -> dict:
    N = _nodes(seed)
    for i in range(n):
        N.append(_n("x%d" % i, "list", 50007, "x%d" % i, "X%d" % i,
                    [424, 400 + i, 352, 20], ["SelectionItemPattern"]))
    return _raw(N, seed=seed)


def inventory(raw=None, seed=1337) -> list[dict]:
    raw = raw or build(seed)
    inv = []
    for n in raw["nodes"]:
        if n.get("patterns"):
            inv.append({"key": n["_key"], "aid": n.get("automation_id") or "",
                        "kind_ct": n["control_type"], "name": n["name"],
                        "rect_screen": n["rect_screen"], "offscreen": bool(n.get("offscreen"))})
    return inv


def match_key_rec(rec) -> str:
    return rec["aid"] or "%d|%s|%s" % (rec["kind_ct"], rec["name"].strip().casefold(),
                                       ",".join(map(str, rec["rect_screen"])))


PERTURBATIONS = ("add", "remove", "rename", "move", "disable", "rerender",
                 "drag_window", "virtualize", "password_canary", "twins_swap")


def perturb(raw: dict, kind: str, seed=1337) -> dict:
    r = copy.deepcopy(raw)
    nodes = r["nodes"]
    by = {n["_key"]: n for n in nodes}
    ox, oy = r["window"]["client_rect_screen"][:2]

    def setrect(n, rect):
        n["_rect"] = list(rect)
        n["rect_screen"] = [rect[0] + ox, rect[1] + oy, rect[2], rect[3]]

    if kind == "add":
        m = _n("print", "tb", 50000, "btnPrint", "Печать", [266, 4, 80, 24], ["InvokePattern"])
        m["parent"] = next(i for i, n in enumerate(nodes) if n["_key"] == "tb")
        m["rect_screen"] = [266 + ox, 4 + oy, 80, 24]
        nodes.append(m)
    elif kind == "remove":
        r["nodes"] = [n for n in nodes if n["_key"] != "run"]
    elif kind == "rename":
        by["save"]["name"] = "Сохранить как"
    elif kind == "move":
        setrect(by["name"], [112, 8, 300, 24])
    elif kind == "disable":
        by["run"]["enabled"] = False
    elif kind == "rerender":
        for i, n in enumerate(nodes):
            n["runtime_id"] = "rt-new-%d-%d" % (seed, i)
    elif kind == "drag_window":
        dx, dy = 300, 200
        for f in ("window_rect_screen", "client_rect_screen"):
            r["window"][f] = [r["window"][f][0] + dx, r["window"][f][1] + dy,
                              r["window"][f][2], r["window"][f][3]]
        for n in nodes:
            n["rect_screen"] = [n["rect_screen"][0] + dx, n["rect_screen"][1] + dy,
                                n["rect_screen"][2], n["rect_screen"][3]]
        r["unobserved_areas"] = [[a[0] + dx, a[1] + dy, a[2], a[3]] for a in r["unobserved_areas"]]
        r["unknowns"] = [dict(u, area=[u["area"][0] + dx, u["area"][1] + dy, u["area"][2], u["area"][3]])
                         for u in r["unknowns"]]
        return r
    elif kind == "virtualize":
        by["item3"]["offscreen"] = True
    elif kind == "password_canary":
        c = CANARY + "-rot%d" % seed
        by["secret"]["value"] = c; by["secret"]["legacy_value"] = c; by["secret"]["text_document"] = c
    elif kind == "twins_swap":
        # raw fixture nodes carry rect_screen (not _rect); swap client rects using window origin
        ta, tb = by["twinA"], by["twinB"]
        ra = [ta["rect_screen"][0] - ox, ta["rect_screen"][1] - oy, ta["rect_screen"][2], ta["rect_screen"][3]]
        rb = [tb["rect_screen"][0] - ox, tb["rect_screen"][1] - oy, tb["rect_screen"][2], tb["rect_screen"][3]]
        ta["rect_screen"] = [rb[0] + ox, rb[1] + oy, rb[2], rb[3]]
        tb["rect_screen"] = [ra[0] + ox, ra[1] + oy, ra[2], ra[3]]
    else:
        raise ValueError("BAD_PERTURBATION:" + kind)

    idx = {n["_key"]: i for i, n in enumerate(r["nodes"])}
    for n in r["nodes"]:
        n["parent"] = idx.get(n["_parent_key"])
    r["read"] = dict(r["read"], count=len(r["nodes"]))
    return r


def plant_drop(raw: dict, frac: float, seed=1337) -> dict:
    """Внесённый дефект коллектора: теряем листья. Экзамен ОБЯЗАН его поймать."""
    rng = random.Random(seed)
    r = copy.deepcopy(raw)
    parents = {n["_parent_key"] for n in r["nodes"]}
    keep = [n for n in r["nodes"] if (n["_key"] in parents) or rng.random() >= frac]
    idx = {n["_key"]: i for i, n in enumerate(keep)}
    for n in keep:
        n["parent"] = idx.get(n["_parent_key"])
    r["nodes"] = keep
    r["read"] = dict(r["read"], count=len(keep))
    return r


def ghost_transitions(raw=None, n=20, seed=1337) -> list[dict]:
    """R0.2 скелет: размеченные (pre, verb, post) ВНУТРИ своего fixture. Не трогает рабочий стол."""
    raw = raw or build(seed)
    out = []
    state = False
    for i in range(n):
        out.append({"pre": {"chkAgree": state}, "verb": "toggle", "eid_key": "agree",
                    "post": {"chkAgree": not state}, "verified": True, "source": "fixture_ghost"})
        state = not state
    return out


if __name__ == "__main__":
    import argparse, pathlib
    ap = argparse.ArgumentParser()
    ap.add_argument("--emit-fixtures", required=True)
    a = ap.parse_args()
    d = pathlib.Path(a.emit_fixtures); d.mkdir(parents=True, exist_ok=True)
    base = build()
    (d / "raw_base.json").write_text(json.dumps(base, ensure_ascii=False, indent=1), encoding="utf-8")
    (d / "inventory.json").write_text(json.dumps(inventory(base), ensure_ascii=False, indent=1), encoding="utf-8")
    for p in PERTURBATIONS:
        (d / ("raw_%s.json" % p)).write_text(json.dumps(perturb(base, p), ensure_ascii=False, indent=1), encoding="utf-8")
    (d / "ghost.jsonl").write_text("\n".join(json.dumps(t, ensure_ascii=False) for t in ghost_transitions()), encoding="utf-8")
    print(json.dumps({"emitted": str(d), "perturbations": list(PERTURBATIONS)}, ensure_ascii=False))
