# Display hardware probe — input for T-622 (07:10 question: can we read the monitor's pixel signal directly from hardware?)

**Source: `tools/av_display_hw_probe.py` (WMI/PnP inventory only; no capture, no DXGI/COM, no private content).**
Evidence JSON: `display-hw.json` (this dir), run log `disp-run.log`.

## What this host exposes (Windows, WMI via Get-CimInstance)
* **GPU adapters (2):** Intel(R) UHD Graphics 630 (Intel Corporation, driver 31.0.101.2140, current mode
  1920x1080, Status OK, Availability 3) and NVIDIA GeForce RTX 3070 Laptop GPU (NVIDIA, driver
  32.0.16.2114, no current mode reported, Status OK, Availability 8) — hybrid laptop graphics.
* **Monitors (2 WMI objects):** "Универсальный монитор PnP" (DISPLAY\CMN1602\4&3148701&0&UID265988,
  Status OK, ScreenWidth/Height null — the generic PnP monitor object) and "Монитор по умолчанию"
  (1920x1080, no PNPDeviceID — the generic default monitor object). Note: WMI's Win32_DesktopMonitor is
  known to be unreliable on modern Windows; these two objects likely describe one physical display, not
  two panels — the PnP ID CMN1602 is a Chi Mei/Innolux panel VID-style ID (typical laptop internal panel),
  but WMI does not state internal-vs-external. **One active mode 1920x1080 is visible.**
* **Capture devices (1):** "BisonCam,NB Pro" (class Camera, USB\VID_5986&PID_9102, OK) — the laptop
  webcam. No Image-class devices. The registry capture categories (Image/Video CLSIDs) exist as classes,
  no filter devices are bound. This is a camera, NOT a monitor/cable capture device and cannot read the
  panel's internal framebuffer.
* 0 DisplayPort/HDMI capture dongles in the PnP list.

## Conclusion for T-622 (honest, bounded)
* The host has a GPU adapter with a real display output (Intel UHD 630 driving 1920x1080; RTX 3070 laptop
  GPU idle — hybrid graphics) and one laptop camera. No hardware device for reading the monitor's pixel
  stream is present: no HDMI/DP capture card, no internal-panel framebuffer access.
* The only sane "read the pixels" routes on this machine are the normal OS compositor paths (DXGI
  Desktop Duplication / Windows Graphics Capture) which capture composited desktop output (and are
  subject to the display protections / HDCP on protected content) — not a physical cable or in-panel
  signal. Physically reading the cable would need an inline HDMI capture device (absent), and the monitor's
  internal timing-controller memory is not exposed to the host.
* WMI/PnP cannot tell HDCP state or internal eDP vs external cable; see T-619 (C# DXGI vtable probe) for
  interface-level enumeration and T-622 research for the full answer.

This probe is optional help — no board task was created; the evidence lives under lab/tasks/T-623-evidence/.