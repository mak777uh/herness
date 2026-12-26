import sys, time, uuid, json
from pathlib import Path
sys.path.insert(0, r"C:\Users\Admin\herness")
from tools.av_desktop import HiddenDesktop
root = Path(r"C:\Users\Admin\herness\lab\demo")
token = uuid.uuid4().hex[:6]
f = root / f"aaa_probe_ai_{token}.txt"
f.write_text("", encoding="utf-8")
hd = HiddenDesktop(auto_spawn=True, timeout=60)
hd.launch("notepad.exe", [str(f)])
time.sleep(2)
w = None
for _ in range(20):
    ws = hd.windows()['data']['windows']
    hits = [x for x in ws if f.name in str(x.get("name") or "")]
    if hits:
        w = hits[0]; break
    time.sleep(0.5)
print("window", w)
if w:
    tr = hd.tree(match="Блокнот", hwnd=int(w["hwnd"]))
    items = (tr.get("data") or {}).get("items") or []
    print("total", len(items))
    for i in items[:80]:
        print(i.get("ct"), repr(i.get("name")), i.get("aid"), i.get("rect"))
hd.close(hwnd=int(w["hwnd"])) if w else None
f.unlink(missing_ok=True)
