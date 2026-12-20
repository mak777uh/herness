#!/usr/bin/env python
"""T-623 (help for T-622) — pure stdlib display-hardware probe: adapters, outputs/monitors, capture devices.

No capture, no COM vtable work, no private content: it only reads the host's hardware inventory via
WMI (PowerShell Get-CimInstance) and the PnP device list, and prints one JSON document:
  {schema, host, os, adapters:[{name, manufacturer, driver_version, video_processor, status,
   pnp_device_id, current_mode: "1920x1080"|null, availability}], monitors:[{name, manufacturer,
   monitor_type, screen_width, screen_height, pnp_device_id, status, availability}], capture_devices:
   [{class, name, status, instance_id}], counts:{adapters, monitors, capture_devices}, limitations:[...],
   source:"wmi+pnp (Get-CimInstance Win32_VideoController/Win32_DesktopMonitor, Get-PnpDevice)"}.
It does NOT touch DXGI/COM (research T-619 covers the C# vtable probe) and cannot say which monitor is
wired internally (eDP) — it reports only what WMI/PnP expose.  Offline parsing of captured JSON is
pure (`parse_wmi(...)` / `merge_report(...)`) and unit-testable without Windows.

Run:  python -B tools/av_display_hw_probe.py [--out json] ; limit: bounded to ~2 min.
"""
from __future__ import annotations

import argparse
import json
import platform
import subprocess
import sys
from typing import Any

SCHEMA = "agentview.display-hw-probe.v1"
CAPTURE_CLASSES = ("Image", "Camera")
CAPTURE_NAME_RE = ("camera", "webcam", "capture", "video capture", "камера", "веб-камера", "карта захвата")

WMI_SCRIPT = r"""
$ErrorActionPreference = 'SilentlyContinue'
[Console]::OutputEncoding = [Text.Encoding]::UTF8
$out = @{ video = @(); monitors = @(); pnp = @() }
$out.video = @(Get-CimInstance Win32_VideoController | ForEach-Object {
  [ordered]@{ Name = $_.Name; AdapterCompatibility = $_.AdapterCompatibility; DriverVersion = $_.DriverVersion;
    VideoProcessor = $_.VideoProcessor; CurrentHorizontalResolution = $_.CurrentHorizontalResolution;
    CurrentVerticalResolution = $_.CurrentVerticalResolution; PNPDeviceID = $_.PNPDeviceID; Status = $_.Status;
    Availability = $_.Availability } })
$out.monitors = @(Get-CimInstance Win32_DesktopMonitor | ForEach-Object {
  [ordered]@{ Name = $_.Name; MonitorType = $_.MonitorType; MonitorManufacturer = $_.MonitorManufacturer;
    ScreenWidth = $_.ScreenWidth; ScreenHeight = $_.ScreenHeight; PNPDeviceID = $_.PNPDeviceID; Status = $_.Status;
    Availability = $_.Availability } })
$out.pnp = @(Get-PnpDevice -PresentOnly | Where-Object { $_.Class -in @('Image','Camera') } | ForEach-Object {
  [ordered]@{ Class = $_.Class; FriendlyName = $_.FriendlyName; Status = $_.Status; InstanceId = $_.InstanceId } })
$out | ConvertTo-Json -Depth 6 -Compress
"""


def _capture_like(name: str, cls: str) -> bool:
    n = (name or "").lower()
    c = (cls or "").lower()
    if c in ("image", "camera"):
        return True
    return any(k in n for k in CAPTURE_NAME_RE)


def parse_wmi(raw: Any) -> dict[str, Any]:
    """Normalise the PowerShell WMI JSON blob into adapter/monitor/capture-device records.
    Accepts: {video:[...], monitors:[...], pnp:[...]} (or a JSON string).  Missing sections -> []."""
    if isinstance(raw, str):
        raw = json.loads(raw) if raw.strip() else {}
    raw = raw or {}
    def as_list(x: Any) -> list[dict[str, Any]]:
        if x is None:
            return []
        if isinstance(x, dict):
            return [x]
        if isinstance(x, list):
            return [i for i in x if isinstance(i, dict)]
        return []
    adapters = []
    for v in as_list(raw.get("video")):
        w, h = v.get("CurrentHorizontalResolution"), v.get("CurrentVerticalResolution")
        mode = f"{int(w)}x{int(h)}" if isinstance(w, (int, float)) and isinstance(h, (int, float)) and w and h else None
        adapters.append({"name": str(v.get("Name") or ""), "manufacturer": str(v.get("AdapterCompatibility") or ""),
                         "driver_version": str(v.get("DriverVersion") or ""), "video_processor": str(v.get("VideoProcessor") or ""),
                         "status": str(v.get("Status") or ""), "pnp_device_id": str(v.get("PNPDeviceID") or ""),
                         "current_mode": mode, "availability": v.get("Availability")})
    monitors = []
    for m in as_list(raw.get("monitors")):
        w, h = m.get("ScreenWidth"), m.get("ScreenHeight")
        monitors.append({"name": str(m.get("Name") or ""), "manufacturer": str(m.get("MonitorManufacturer") or ""),
                         "monitor_type": str(m.get("MonitorType") or ""), "screen_width": w if isinstance(w, (int, float)) else None,
                         "screen_height": h if isinstance(h, (int, float)) else None,
                         "pnp_device_id": str(m.get("PNPDeviceID") or ""), "status": str(m.get("Status") or ""),
                         "availability": m.get("Availability")})
    caps = []
    for p in as_list(raw.get("pnp")):
        cls = str(p.get("Class") or "")
        nm = str(p.get("FriendlyName") or "")
        if _capture_like(nm, cls):
            caps.append({"class": cls, "name": nm, "status": str(p.get("Status") or ""), "instance_id": str(p.get("InstanceId") or "")})
    return {"adapters": adapters, "monitors": monitors, "capture_devices": caps}


def merge_report(parts: dict[str, Any], *, host: str | None = None, os_name: str | None = None) -> dict[str, Any]:
    """Assemble the final JSON report; adds counts and honest limitations."""
    return {
        "schema": SCHEMA,
        "host": host or platform.node(),
        "os": os_name or f"{platform.system()} {platform.release()}",
        "adapters": parts.get("adapters", []),
        "monitors": parts.get("monitors", []),
        "capture_devices": parts.get("capture_devices", []),
        "counts": {"adapters": len(parts.get("adapters", [])), "monitors": len(parts.get("monitors", [])),
                   "capture_devices": len(parts.get("capture_devices", []))},
        "source": "wmi+pnp (Get-CimInstance Win32_VideoController/Win32_DesktopMonitor, Get-PnpDevice Class Image/Camera)",
        "limitations": [
            "WMI/PnP inventory only: reports what Windows exposes; does not say whether a monitor is internal/eDP or an external cable, nor HDCP/DRM state",
            "Win32_DesktopMonitor often lists a generic PnP monitor with empty ScreenWidth/Height plus the default 1920x1080 monitor",
            "Camera/Image class devices are ordinary capture devices (webcam) — not a monitor internal framebuffer or cable tap",
            "no DXGI/COM interface enumeration here (T-619 C# vtable probe covers that); no capture, no private content",
        ],
        "input_for": "T-622 (display signal research)",
    }


def probe() -> dict[str, Any]:
    """Run the PowerShell WMI probe on Windows and return the merged report (typed error on failure)."""
    if not sys.platform.startswith("win"):
        return {"schema": SCHEMA, "error": "UNAVAILABLE", "detail": f"WMI probe requires Windows (platform={sys.platform})",
                "adapters": [], "monitors": [], "capture_devices": [], "counts": {"adapters": 0, "monitors": 0, "capture_devices": 0}}
    import tempfile
    from pathlib import Path
    script = Path(tempfile.gettempdir()) / "av_display_hw_probe.ps1"
    script.write_text(WMI_SCRIPT, encoding="utf-8")
    try:
        proc = subprocess.run(["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(script)],
                              capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
    except Exception as exc:
        return {"schema": SCHEMA, "error": "PROBE_FAILED", "detail": f"{type(exc).__name__}: {exc}", "adapters": [], "monitors": [], "capture_devices": []}
    if proc.returncode != 0 or not proc.stdout.strip():
        return {"schema": SCHEMA, "error": "PROBE_FAILED", "detail": (proc.stderr or proc.stdout)[-300:], "adapters": [], "monitors": [], "capture_devices": []}
    try:
        parts = parse_wmi(proc.stdout.strip())
    except Exception as exc:
        return {"schema": SCHEMA, "error": "PARSE_FAILED", "detail": f"{type(exc).__name__}: {exc}", "raw_head": proc.stdout[:200]}
    return merge_report(parts)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="T-623 display hardware probe (WMI/PnP, read-only, no capture)")
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    rep = probe()
    text = json.dumps(rep, ensure_ascii=False, indent=1)
    if a.out:
        open(a.out, "w", encoding="utf-8", newline="\n").write(text + "\n")
    print(text)
    return 0 if "error" not in rep else 2


if __name__ == "__main__":
    raise SystemExit(main())
