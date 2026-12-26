#!/usr/bin/env python
"""Read-only Windows environment probe for the Herness computer-control bench.

This tool does not click, type, change focus, screenshot, install packages, or
connect to the network. It reports only bounded diagnostics and never records
window titles, usernames, environment variables, or file contents.
"""
from __future__ import annotations

import argparse
import ctypes
import ctypes.wintypes as wt
import datetime as dt
import importlib.metadata
import json
import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

SCHEMA = "herness.computer-control.windows-probe.v1"
# Must match core.agent_view_win.CLSID_CUIAutomation / IID_IUIAutomation exactly.
CLSID_CUIAUTOMATION = "{FF48DBA4-60EF-4201-AA87-540905B7C0D2}"
IID_IUIAUTOMATION = "{30CBE57D-D9D0-452A-AB13-0C7A5AC13B7A}"


def format_hresult(value: int) -> str:
    """Format a signed or unsigned HRESULT consistently as eight hex digits."""
    return f"0x{int(value) & 0xFFFFFFFF:08X}"


def summarise_output(value: str, *, max_lines: int = 4, max_chars: int = 240) -> list[str]:
    """Bound external command output; never return an unbounded environment dump."""
    lines = []
    for line in (value or "").splitlines():
        text = " ".join(line.strip().split())
        if text:
            lines.append(text[:max_chars])
        if len(lines) >= max_lines:
            break
    return lines


def _guid(text: str):
    import uuid

    class GUID(ctypes.Structure):
        _fields_ = [
            ("Data1", ctypes.c_uint32),
            ("Data2", ctypes.c_uint16),
            ("Data3", ctypes.c_uint16),
            ("Data4", ctypes.c_ubyte * 8),
        ]

        @classmethod
        def from_string(cls, value: str):
            raw = uuid.UUID(value).bytes_le
            obj = cls()
            ctypes.memmove(ctypes.byref(obj), raw, 16)
            return obj

    return GUID.from_string(text)


def _probe_uia_activation() -> dict[str, Any]:
    """Test COM activation only; do not traverse or mutate the desktop."""
    ole32 = ctypes.OleDLL("ole32")
    ole32.CoInitializeEx.argtypes = [ctypes.c_void_p, ctypes.c_uint]
    ole32.CoInitializeEx.restype = ctypes.c_long
    ole32.CoUninitialize.argtypes = []
    ole32.CoUninitialize.restype = None
    ole32.CoCreateInstance.argtypes = [
        ctypes.c_void_p, ctypes.c_void_p, ctypes.c_uint,
        ctypes.c_void_p, ctypes.POINTER(ctypes.c_void_p),
    ]
    ole32.CoCreateInstance.restype = ctypes.c_long

    hr_init = int(ole32.CoInitializeEx(None, 0x0))  # COINIT_MULTITHREADED
    init_unsigned = hr_init & 0xFFFFFFFF
    initialized = init_unsigned in (0, 1)  # S_OK / S_FALSE
    already_initialized = init_unsigned == 0x80010106  # RPC_E_CHANGED_MODE
    result: dict[str, Any] = {
        "co_initialize_hresult": format_hresult(hr_init),
        "initialized_here": initialized,
        "already_initialized_in_other_apartment": already_initialized,
        "activation_attempted": False,
        "available": False,
    }
    if not (initialized or already_initialized):
        result["activation_error"] = "COM_INITIALIZATION_FAILED"
        return result

    instance = ctypes.c_void_p()
    try:
        clsid = _guid(CLSID_CUIAUTOMATION)
        iid = _guid(IID_IUIAUTOMATION)
        result["activation_attempted"] = True
        hr = int(ole32.CoCreateInstance(
            ctypes.byref(clsid), None, 0x1, ctypes.byref(iid), ctypes.byref(instance)
        ))
        result["cocreate_hresult"] = format_hresult(hr)
        result["available"] = (hr == 0 and bool(instance.value))
        if instance.value:
            # Release the IUnknown reference without invoking any UIA methods.
            vtable = ctypes.cast(instance, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))).contents
            release = ctypes.WINFUNCTYPE(ctypes.c_ulong, ctypes.c_void_p)(vtable[2])
            release(instance)
    finally:
        if initialized:
            ole32.CoUninitialize()
    return result


def _probe_desktop() -> dict[str, Any]:
    user32 = ctypes.WinDLL("user32", use_last_error=True)
    user32.OpenInputDesktop.argtypes = [wt.DWORD, wt.BOOL, wt.DWORD]
    user32.OpenInputDesktop.restype = wt.HANDLE
    user32.CloseDesktop.argtypes = [wt.HANDLE]
    user32.CloseDesktop.restype = wt.BOOL
    handle = user32.OpenInputDesktop(0, False, 0x0001)  # DESKTOP_READOBJECTS
    if not handle:
        return {"input_desktop_open": False, "winerror": ctypes.get_last_error()}
    user32.CloseDesktop(handle)
    return {"input_desktop_open": True}


def _probe_windows() -> dict[str, Any]:
    user32 = ctypes.WinDLL("user32", use_last_error=True)
    visible = 0
    total = 0

    CALLBACK = ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)

    def visit(hwnd, _):
        nonlocal visible, total
        total += 1
        if user32.IsWindowVisible(hwnd):
            visible += 1
        return True

    callback = CALLBACK(visit)
    user32.EnumWindows(callback, 0)

    metrics = {
        "primary_width": int(user32.GetSystemMetrics(0)),
        "primary_height": int(user32.GetSystemMetrics(1)),
        "virtual_left": int(user32.GetSystemMetrics(76)),
        "virtual_top": int(user32.GetSystemMetrics(77)),
        "virtual_width": int(user32.GetSystemMetrics(78)),
        "virtual_height": int(user32.GetSystemMetrics(79)),
        "monitor_count": int(user32.GetSystemMetrics(80)),
    }
    get_dpi = getattr(user32, "GetDpiForSystem", None)
    if get_dpi:
        get_dpi.restype = wt.UINT
        metrics["system_dpi"] = int(get_dpi())

    session_name = os.environ.get("SESSIONNAME", "")
    return {
        "os": {
            "system": platform.system(),
            "release": platform.release(),
            "version": platform.version(),
            "machine": platform.machine(),
            "python": platform.python_version(),
            "process_bits": ctypes.sizeof(ctypes.c_void_p) * 8,
        },
        "session": {
            "is_rdp": session_name.upper().startswith("RDP-"),
            "session_name_present": bool(session_name),
            **_probe_desktop(),
        },
        "desktop": {
            "window_count": total,
            "visible_window_count": visible,
            "geometry": metrics,
        },
        "uia_com": _probe_uia_activation(),
    }


def _command(name: str, args: list[str] | None = None, *, timeout: float = 4.0) -> dict[str, Any]:
    executable = shutil.which(name)
    if not executable:
        return {"available": False}
    try:
        proc = subprocess.run(
            [executable, *(args or ["--version"])],
            capture_output=True, text=True, timeout=timeout, check=False,
            stdin=subprocess.DEVNULL,
        )
        return {
            "available": True,
            "returncode": int(proc.returncode),
            "output": summarise_output((proc.stdout or "") + "\n" + (proc.stderr or "")),
        }
    except subprocess.TimeoutExpired:
        return {"available": True, "timeout": True}
    except Exception as exc:
        return {"available": True, "error": type(exc).__name__}


def _package_version(name: str) -> dict[str, Any]:
    try:
        return {"installed": True, "version": importlib.metadata.version(name)}
    except importlib.metadata.PackageNotFoundError:
        return {"installed": False}
    except Exception as exc:
        return {"installed": False, "error": type(exc).__name__}


def build_report() -> dict[str, Any]:
    report: dict[str, Any] = {
        "schema": SCHEMA,
        "created_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "read_only": True,
        "privacy": {
            "window_titles_recorded": False,
            "usernames_recorded": False,
            "environment_values_recorded": False,
            "network_requests": False,
            "input_actions": False,
        },
        "host": {"os_name": os.name, "platform": sys.platform},
    }
    if os.name != "nt":
        report["status"] = "NOT_WINDOWS"
        report["message"] = "Run this probe from an unlocked Windows desktop session."
        return report

    report["status"] = "PROBED"
    report["windows"] = _probe_windows()
    report["tools"] = {
        "node": _command("node"),
        "npm": _command("npm"),
        "dotnet": _command("dotnet"),
        "appium": _command("appium"),
        "appium_drivers": _command("appium", ["driver", "list", "--installed"]),
        "uiamcp_cli": _command("uiamcp"),
        "tesseract": _command("tesseract"),
        "tesseract_languages": _command("tesseract", ["--list-langs"]),
        "pywinauto_stable": _package_version("pywinauto"),
        "mcp": _package_version("mcp"),
        "pillow": _package_version("Pillow"),
    }
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, help="Optional JSON evidence path")
    args = parser.parse_args()
    report = build_report()
    payload = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(payload, encoding="utf-8")
    print(payload, end="")
    return 0 if report["status"] == "PROBED" else 2


if __name__ == "__main__":
    raise SystemExit(main())
