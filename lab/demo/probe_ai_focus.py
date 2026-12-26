import sys, time, uuid
from pathlib import Path
sys.path.insert(0, r"C:\Users\Admin\herness")
from tools.av_desktop import HiddenDesktop
root = Path(r"C:\Users\Admin\herness\lab\demo")
token = uuid.uuid4().hex[:6]
path = root / f"aaa_ai_focus_{token}.txt"
path.write_text("", encoding="utf-8")
hd = HiddenDesktop(auto_spawn=True, timeout=60)
hd.launch("notepad.exe", [str(path)])
time.sleep(2)
w = None
pre = hd.windows()
pre_hwns = {int(x.get("hwnd") or 0) for x in ((pre.get("data") or {}).get("windows") or [])}
for _ in range(20):
    ws = hd.windows()['data']['windows']
    hits = [x for x in ws if path.name in str(x.get("name") or "") and int(x.get("hwnd") or 0) not in pre_hwns]
    if hits:
        w = hits[0]; break
    time.sleep(0.5)
print("window", w)
hwnd = int(w["hwnd"])
tr = hd.tree(match=path.name, hwnd=hwnd)
items = (tr.get("data") or {}).get("items") or []
editor = next((e for e in items if e.get("ct") == 50030), None)
print("editor", editor)
x = (editor["rect"][0]+editor["rect"][2])/2; y = (editor["rect"][1]+editor["rect"][3])/2
print("focus", hd.focus(role="Document", x=x, y=y, match=path.name, hwnd=hwnd))
print("type", hd.type(text="mark", role="Document", x=x, y=y, match=path.name, hwnd=hwnd))
time.sleep(1)
fr = hd.find(name=editor.get("name"), match=path.name, hwnd=hwnd)
print("find", fr)
hd.close(hwnd=hwnd)
path.unlink(missing_ok=True)
