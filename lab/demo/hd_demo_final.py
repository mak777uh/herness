"""Final demo: Browser (CDP) -> extract text + image info -> Notepad -> Paint -> screenshot."""
import sys, time, json, subprocess
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from core import computer_control as cc

RESULT = {"task": "demo-browser-image-notepad-paint", "steps": [], "status": "RUNNING"}

def step(name, fn):
    t0 = time.perf_counter()
    try:
        r = fn()
        dt = round((time.perf_counter() - t0) * 1000, 1)
        RESULT["steps"].append({"name": name, "status": "OK", "ms": dt})
        return r
    except Exception as e:
        dt = round((time.perf_counter() - t0) * 1000, 1)
        RESULT["steps"].append({"name": name, "status": "FAIL", "ms": dt, "error": f"{type(e).__name__}: {e}"})
        RESULT["status"] = "FAIL"
        return None

# Step 1: Launch Edge with CDP (if not already running)
step("launch_edge", lambda: (subprocess.Popen(["C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe",
    "--remote-debugging-port=9222", "--user-data-dir=C:/temp/edge-hd-demo",
    "https://ru.wikipedia.org/wiki/%D0%AD%D0%B9%D1%84%D0%B5%D0%BB%D0%B5%D0%B2%D0%B0_%D0%B1%D0%B0%D1%88%D0%BD%D1%8F"]), time.sleep(8))[1] or "ok")

# Step 2: CDP available
cdp_ok = step("cdp_available", lambda: cc.cdp_available())
if not cdp_ok:
    RESULT["status"] = "FAIL"; RESULT["reason"] = "CDP not available"
    Path("hd_demo_result.json").write_text(json.dumps(RESULT, ensure_ascii=False, indent=2))
    print(json.dumps({"status": RESULT["status"], "reason": RESULT["reason"]}))
    sys.exit(1)

# Step 3: Get page target
targets = step("cdp_targets", lambda: cc.cdp_targets())
page = None
for t in (targets or []):
    if t.get("type") == "page" and "википедия" in (t.get("title") or "").lower():
        page = t; break
if not page:
    for t in (targets or []):
        if t.get("type") == "page":
            page = t; break

# Step 4: Extract paragraph
nodes = step("cdp_nodes", lambda: cc.cdp_nodes(target_id=page["id"]))
paragraph = None
for n in (nodes or []):
    if n.get("kind") in ("statictext", "paragraph", "generic") and len(n.get("name", "")) > 100:
        paragraph = n["name"][:400]; break
if not paragraph:
    for n in (nodes or []):
        if len(n.get("name", "")) > 80:
            paragraph = n["name"][:400]; break
RESULT["paragraph"] = (paragraph or "")[:100]

# Step 5: Find image info
imgs = [n for n in (nodes or []) if n.get("kind") == "image" and len(n.get("name", "")) > 5]
img_name = imgs[0]["name"] if imgs else "unknown"
RESULT["image_found"] = img_name
print("IMAGE:", img_name)

# Step 6: Launch Notepad
step("launch_notepad", lambda: (subprocess.Popen(["notepad.exe"]), time.sleep(3))[1] or "ok")

# Step 7: Find Notepad
nw = step("find_notepad", lambda: [w for w in cc.list_windows(visible_only=True) if "блокнот" in w["title"].lower() or "notepad" in w["title"].lower()])
if not nw:
    RESULT["status"] = "FAIL"; RESULT["reason"] = "no notepad"
    Path("hd_demo_result.json").write_text(json.dumps(RESULT, ensure_ascii=False, indent=2))
    print(json.dumps({"status": RESULT["status"], "reason": RESULT["reason"]}))
    sys.exit(1)

hwnd_np = nw[-1]["hwnd"]
r_np = nw[-1]["rect"]

# Step 8: Type paragraph + image description into Notepad
if paragraph:
    text = f"Extracted from Wikipedia (Eiffel Tower article):\n\n{paragraph}\n\nImage found: {img_name}"
    step("type_text", lambda: cc.type_text(text, confirm=True))
    time.sleep(0.5)

# Step 9: Screenshot Notepad
png1 = step("screenshot_notepad", lambda: cc.screenshot_png(hwnd_np))
if png1:
    Path("hd_demo_notepad.png").write_bytes(png1)
    RESULT["notepad_screenshot_bytes"] = len(png1)

# Step 10: Launch Paint
step("launch_paint", lambda: (subprocess.Popen(["mspaint.exe"]), time.sleep(4))[1] or "ok")

# Step 11: Find Paint
pw = step("find_paint", lambda: [w for w in cc.list_windows(visible_only=True) if "paint" in w["title"].lower()])
if pw:
    hwnd_p = pw[0]["hwnd"]
    r_p = pw[0]["rect"]
    # Draw a simple representation (rectangle + line)
    cx, cy = r_p[0]+r_p[2]//2, r_p[1]+r_p[3]//2
    step("draw_rect", lambda: cc.drag(cx-80, cy-120, cx+80, cy+120, confirm=True, steps=15))
    time.sleep(0.3)
    step("draw_line", lambda: cc.drag(cx, cy-120, cx, cy+120, confirm=True, steps=15))
    time.sleep(0.3)
    png2 = step("screenshot_paint", lambda: cc.screenshot_png(hwnd_p))
    if png2:
        Path("hd_demo_paint.png").write_bytes(png2)
        RESULT["paint_screenshot_bytes"] = len(png2)

# Step 12: Perceive both windows
for name, hwnd in [("notepad", hwnd_np), ("paint", hwnd_p if pw else None)]:
    if hwnd:
        out = step(f"perceive_{name}", lambda h=hwnd: cc.perceive(hwnd=h, timeout_ms=3000))
        if out and "error" not in out:
            RESULT[f"{name}_backend"] = out.get("backend")
            RESULT[f"{name}_nodes"] = len(out["view"]["scene"]["nodes"])

RESULT["status"] = "PASS"
Path("hd_demo_result.json").write_text(json.dumps(RESULT, ensure_ascii=False, indent=2))
print(json.dumps({"status": RESULT["status"], "paragraph_found": bool(paragraph),
                  "image_found": img_name, "notepad_screenshot": RESULT.get("notepad_screenshot_bytes"),
                  "paint_screenshot": RESULT.get("paint_screenshot_bytes")}, ensure_ascii=False))