"""Foreground executor — runs input commands in a foreground process.

Usage: echo '{"action":"type","hwnd":123,"text":"hello"}' | python -B fg_exec.py
Actions: type, click, press_key, drag, focus, sequence
"""
from __future__ import annotations

import ctypes
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core import computer_control as cc

u32 = ctypes.windll.user32
k32 = ctypes.windll.kernel32


def main():
    try:
        cmd = json.loads(sys.stdin.read() or "{}")
    except Exception as exc:
        print(json.dumps({"ok": False, "error": f"bad JSON: {exc}"}))
        return

    action = cmd.get("action", "")
    hwnd = int(cmd.get("hwnd", 0))

    # Bring self to foreground
    u32.AllowSetForegroundWindow(-1)
    fg = u32.GetForegroundWindow()
    fg_thread = u32.GetWindowThreadProcessId(fg, None)
    cur_thread = k32.GetCurrentThreadId()
    attached = False
    if fg_thread != cur_thread:
        attached = bool(u32.AttachThreadInput(cur_thread, fg_thread, True))

    # Focus target
    if hwnd and u32.IsWindow(hwnd):
        if u32.IsIconic(hwnd):
            u32.ShowWindow(hwnd, 9)
            time.sleep(0.2)
        u32.SetForegroundWindow(hwnd)
        time.sleep(0.3)

    # Execute action
    try:
        if action == "type":
            cc.type_text(cmd["text"], confirm=True)
        elif action == "click":
            cc.click(int(cmd["x"]), int(cmd["y"]), confirm=True)
        elif action == "press_key":
            cc.press_key(cmd["key"], cmd.get("modifiers", []), confirm=True)
        elif action == "drag":
            cc.drag(int(cmd["x1"]), int(cmd["y1"]), int(cmd["x2"]), int(cmd["y2"]), confirm=True)
        elif action == "sequence":
            for sub in cmd.get("steps", []):
                if sub["action"] == "type":
                    cc.type_text(sub["text"], confirm=True)
                elif sub["action"] == "click":
                    cc.click(sub["x"], sub["y"], confirm=True)
                elif sub["action"] == "press_key":
                    cc.press_key(sub["key"], sub.get("modifiers", []), confirm=True)
                elif sub["action"] == "wait":
                    time.sleep(sub.get("ms", 500) / 1000.0)
                time.sleep(sub.get("delay", 0.1))
        elif action == "focus":
            pass
        else:
            raise ValueError(f"unknown action: {action}")
        result = {"ok": True, "action": action}
    except Exception as exc:
        result = {"ok": False, "action": action, "error": f"{type(exc).__name__}: {exc}"}

    # Detach
    if attached:
        u32.AttachThreadInput(cur_thread, fg_thread, False)

    print(json.dumps(result))


if __name__ == "__main__":
    main()