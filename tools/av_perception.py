"""av_perception — мгновенное UIA-восприятие экрана (in-process, без PowerShell).

Заменяет связку uia_dump.ps1/uia_find.ps1: UIA через comtypes напрямую,
FindAllBuildCache — один батч-запрос к UIA-серверу вместо Current*-вызова
на каждый элемент. Замерено: дерево Калькулятора (53 эл.) ~0.1 с,
256 окон верхнего уровня ~50 мс.

Использование:
    python tools/av_perception.py windows                 # список окон
    python tools/av_perception.py tree --match Калькулятор  # поддерево окна
    python tools/av_perception.py tree --match Chrome --all # всё, включая offscreen
    python tools/av_perception.py tree --match X --json     # JSON
    python tools/av_perception.py --bench                   # замер latency

Три исхода: PASS/данные, FAIL/не найдено, UNKNOWN/сбой UIA.
"""
import argparse
import json
import sys
import time

_CLSID_UIA = "{ff48dba4-60ef-4201-aa87-54103eef594e}"  # CUIAutomation

# UIA property ids
P_RECT = 30001          # BoundingRectangle
P_CT = 30003            # ControlType
P_NAME = 30005          # Name
P_AID = 30011           # AutomationId
P_OFFSCREEN = 30022     # IsOffscreen
P_HWND = 30020          # NativeWindowHandle (30032 — это pattern-availability)
P_PID = 30002           # ProcessId

# ControlType -> имя (основные)
CT = {
    50000: "Button", 50001: "Calendar", 50002: "CheckBox", 50003: "ComboBox",
    50004: "Edit", 50005: "Hyperlink", 50006: "Image", 50007: "ListItem",
    50008: "List", 50009: "Menu", 50010: "MenuBar", 50011: "MenuItem",
    50012: "ProgressBar", 50013: "RadioButton", 50014: "ScrollBar",
    50015: "Slider", 50016: "Spinner", 50017: "StatusBar", 50018: "Tab",
    50019: "TabItem", 50020: "Text", 50021: "ToolBar", 50022: "ToolTip",
    50023: "Tree", 50024: "TreeItem", 50025: "Custom", 50026: "Group",
    50027: "Thumb", 50028: "DataGrid", 50029: "DataItem", 50030: "Document",
    50031: "SplitButton", 50032: "Window", 50033: "Pane", 50034: "Header",
    50035: "HeaderItem", 50036: "Table", 50037: "TitleBar", 50038: "Separator",
}

_uia = None
_G = None


def _init():
    """Ленивая инициализация UIA. Возвращает (uia, G) или кидает."""
    global _uia, _G
    if _uia is not None:
        return _uia, _G
    import comtypes
    import comtypes.client
    comtypes.CoInitialize()
    from comtypes import GUID
    comtypes.client.GetModule(r"C:\Windows\System32\UIAutomationCore.dll")
    import comtypes.gen.UIAutomationClient as GG
    _G = GG
    _uia = comtypes.CoCreateInstance(
        GUID(_CLSID_UIA), interface=GG.IUIAutomation)
    return _uia, _G


def _arr_to_list(arr):
    return [arr.GetElement(i) for i in range(arr.Length)]


def list_windows(visible_only=True):
    """Окна верхнего уровня через Win32 EnumWindows — ~2 мс.

    UIA для списка окон не нужен: EnumWindows+GetWindowText+GetWindowRect
    дешевле любого UIA-запроса на порядок. UIA включается только для
    поддерева целевого окна (subtree/frame).
    """
    import ctypes
    from ctypes import wintypes

    user32 = ctypes.windll.user32
    WNDENUM = ctypes.WINFUNCTYPE(
        wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    out = []

    def _cb(hwnd, lp):
        if visible_only and not user32.IsWindowVisible(hwnd):
            return True
        length = user32.GetWindowTextLengthW(hwnd)
        if length == 0:
            return True
        buf = ctypes.create_unicode_buffer(length + 1)
        user32.GetWindowTextW(hwnd, buf, length + 1)
        name = buf.value
        # отсекаем tool-окна (без заголовка в таскбаре)
        ex = user32.GetWindowLongW(hwnd, -20)  # GWL_EXSTYLE
        if ex & 0x80:  # WS_EX_TOOLWINDOW
            return True
        r = wintypes.RECT()
        user32.GetWindowRect(hwnd, ctypes.byref(r))
        pid = wintypes.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        out.append({
            "name": name,
            "rect": [r.left, r.top, r.right, r.bottom],
            "hwnd": int(hwnd),
            "pid": int(pid.value),
            "offscreen": not bool(user32.IsWindowVisible(hwnd)),
        })
        return True

    user32.EnumWindows(WNDENUM(_cb), 0)
    return out


def find_window(match, visible_only=False):
    """Первое окно, чьё имя содержит match (case-insensitive)."""
    match_l = match.lower()
    for w in list_windows(visible_only=visible_only):
        if match_l in w["name"].lower():
            return w
    return None


def _window_element(hwnd):
    uia, G = _init()
    el = uia.ElementFromHandle(int(hwnd))
    return el


def subtree(hwnd, match=None, all_props=True, max_elems=4000):
    """Кэшированное поддерево окна. Возвращает список dict-элементов.

    Элементы: ct (control type name), name, aid, rect, offscreen.
    match — фильтр по имени/aid подстрокой (после сбора).
    """
    uia, G = _init()
    el = _window_element(hwnd)
    cr = uia.CreateCacheRequest()
    for p in (P_RECT, P_CT, P_NAME, P_AID, P_OFFSCREEN):
        cr.AddProperty(p)
    cr.TreeScope = (G.TreeScope.TreeScope_Element |
                    G.TreeScope.TreeScope_Children)
    cr.AutomationElementMode = G.AutomationElementMode.AutomationElementMode_Full
    scope = G.TreeScope.TreeScope_Descendants
    arr = el.FindAllBuildCache(scope, uia.CreateTrueCondition(), cr)
    n = min(arr.Length, max_elems)
    out = []
    for i in range(n):
        e = arr.GetElement(i)
        try:
            r = e.CachedBoundingRectangle
            rect = [round(r.left), round(r.top),
                    round(r.right), round(r.bottom)]
            ct = e.CachedControlType
            item = {
                "ct": CT.get(ct, str(ct)),
                "name": e.CachedName or "",
                "aid": e.CachedAutomationId or "",
                "rect": rect,
                "off": bool(e.CachedIsOffscreen),
            }
            if match:
                m = match.lower()
                if m not in item["name"].lower() and m not in item["aid"].lower():
                    continue
            out.append(item)
        except Exception:
            continue
    return out


def frame(match=None, hwnd=None, include_offscreen=False, max_elems=4000):
    """Один 'кадр' восприятия: окна + поддерево цели. Для агента."""
    t0 = time.perf_counter()
    wins = list_windows()
    target = None
    if hwnd:
        target = {"hwnd": hwnd, "name": ""}
    elif match:
        target = find_window(match)
    items = []
    if target:
        items = subtree(target["hwnd"], max_elems=max_elems)
        if not include_offscreen:
            items = [i for i in items if not i["off"]]
    return {
        "windows": len(wins),
        "target": target["name"] if target else None,
        "hwnd": target["hwnd"] if target else None,
        "elements": len(items),
        "ms": round((time.perf_counter() - t0) * 1000, 1),
        "items": items,
        "all_windows": wins if len(wins) <= 60 else wins[:60],
    }


def cmd_windows(a):
    wins = list_windows(visible_only=not a.all)
    for w in wins:
        print(f"{w['hwnd']:>10} pid={w['pid']:<6} {w['name'][:70]}")
    print(f"-- {len(wins)} windows")


def cmd_tree(a):
    f = frame(match=a.match, hwnd=a.hwnd, include_offscreen=a.all,
              max_elems=a.limit)
    if f["target"] is None:
        print("UNKNOWN: окно не найдено", file=sys.stderr)
        sys.exit(2)
    if a.json:
        print(json.dumps(f, ensure_ascii=False, indent=1))
        return
    print(f"target: {f['target']}  hwnd={f['hwnd']}  "
          f"elements={f['elements']}  {f['ms']}ms")
    for it in f["items"]:
        r = it["rect"]
        print(f"  {it['ct']:<10} {r}  {it['name'][:50]}"
              f"{' #' + it['aid'] if it['aid'] else ''}")


def inkmap(png_path, cols=118, rows=46, thresh=None):
    """Рендер картинки в 'карту чернил' — экран как код.

    Адаптивная полярность: тёмный фон -> чернила = светлые пиксели,
    светлый -> тёмные. Min-pooling сохраняет тонкий текст/рамки.
    Требует Pillow+numpy; без них UNKNOWN.
    """
    try:
        import numpy as np
        from PIL import Image
    except ImportError:
        return None
    img = Image.open(png_path).convert("L")
    a = np.array(img)
    mean = float(a.mean())
    if thresh is None:
        thresh = mean * 3.2 if mean < 128 else 170
    ink = (a > thresh) if mean < 128 else (a < thresh)
    h, w = ink.shape
    ch, cw = max(1, h // rows), max(1, w // cols)
    chars = " .:-=+*#%@"
    lines = []
    for y in range(rows):
        line = ""
        for x in range(cols):
            cell = ink[y * ch:(y + 1) * ch, x * cw:(x + 1) * cw]
            d = float(cell.mean())
            line += chars[min(9, int(d * 40))] if d > 0.015 else " "
        lines.append(line.rstrip())
    return {"mean": round(mean, 1), "thresh": round(float(thresh), 1),
            "size": [w, h], "map": "\n".join(lines)}


def cmd_inkmap(a):
    res = inkmap(a.png, cols=a.cols, rows=a.rows)
    if res is None:
        print("UNKNOWN: нужны Pillow+numpy", file=sys.stderr)
        sys.exit(3)
    print(f"# inkmap {res['size']} mean={res['mean']} thresh={res['thresh']}")
    print(res["map"])


def cmd_bench(a):
    uia, G = _init()  # прогрев
    res = {}
    t0 = time.perf_counter()
    list_windows()
    res["windows"] = round((time.perf_counter() - t0) * 1000, 1)
    w = find_window(a.match or "Калькулятор")
    if not w:
        print("UNKNOWN: окно для bench не найдено", file=sys.stderr)
        sys.exit(2)
    for _ in range(a.runs):
        t0 = time.perf_counter()
        it = subtree(w["hwnd"])
        res.setdefault("subtree_ms", []).append(
            round((time.perf_counter() - t0) * 1000, 1))
    res["subtree_elems"] = len(it)
    print(json.dumps(res, ensure_ascii=False))


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("windows")
    p.add_argument("--all", action="store_true", help="включая свёрнутые/offscreen")
    p.set_defaults(fn=cmd_windows)
    p = sub.add_parser("tree")
    p.add_argument("--match", help="подстрока имени окна")
    p.add_argument("--hwnd", type=int)
    p.add_argument("--all", action="store_true", help="включая offscreen-элементы")
    p.add_argument("--limit", type=int, default=4000)
    p.add_argument("--json", action="store_true")
    p.set_defaults(fn=cmd_tree)
    p = sub.add_parser("inkmap")
    p.add_argument("png", help="путь к PNG-кадру")
    p.add_argument("--cols", type=int, default=118)
    p.add_argument("--rows", type=int, default=46)
    p.set_defaults(fn=cmd_inkmap)
    p = sub.add_parser("bench")
    p.add_argument("--match", default="Калькулятор")
    p.add_argument("--runs", type=int, default=5)
    p.set_defaults(fn=cmd_bench)
    a = ap.parse_args()
    try:
        a.fn(a)
    except Exception as e:
        print(f"UNKNOWN: {type(e).__name__}: {e}", file=sys.stderr)
        sys.exit(3)


if __name__ == "__main__":
    main()
