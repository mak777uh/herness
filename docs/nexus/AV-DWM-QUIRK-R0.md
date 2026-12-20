# AV-DWM-QUIRK-R0 — root-cause investigation of the T-627 capture quirk (T-667)

## Question

Since T-627 the Agent-View/Shell lane carries a caveat: on this host, DXGI Desktop
Duplication sometimes returns stale/uncomposited frames; a `-topmost` toggle on the own
window "forces compositing". Every live fixture since (T-631…T-664) pins `-topmost` because
of it. T-667 asked: reproduce, measure, and reach a typed conclusion.

## Host facts (measured, `dwm_probe_report.json → gpu`)

- **Hybrid GPU (NVIDIA Optimus-class)**: Intel UHD Graphics 630 (iGPU, 1 GB) **and**
  NVIDIA GeForce RTX 3070 Laptop GPU (driver 32.0.16.2114) coexist.
- CPU i7-10700. DWM runs on this stack; which adapter owns the composed desktop was not
  directly queried (UNKNOWN — see limits).

## Experiment (`lab/tasks/T-667-evidence/dwm_probe.py`, dxcam venv, own Tk 400x200 only)

Own window with a solid colour block; mutate the colour; poll DXGI region grabs
(`new_frame_only`) until the ROI pixels differ or 2.5 s timeout. Pure pixel diff, no OCR.
5 reps per scenario, rotated order. Scenarios: `plain` (not topmost), `topmost`
(`-topmost` set before mutation — the production fixture pattern), `dwmflush`
(plain + `dwmapi.DwmFlush()` immediately after mutation).

## Results (n=15, `dwm_probe_report.json → summary`)

| scenario | n measured | timeouts (>2.5 s) | median | min | max |
|---|---|---|---|---|---|
| plain | 1 | **4 / 5** | 836 ms | 836 | 836 |
| topmost | 5 | 0 | **49.7 ms** | 31.2 | 72.2 |
| dwmflush | 4 | 1 | 94.4 ms | 31.9 | 1141.8 |

Raw per-rep rows are in `results[]` of the report. The quirk is **reproduced and
quantified**: without `-topmost`, a real pixel mutation in our own window is invisible to
DXGI Desktop Duplication for >2.5 s in 4/5 reps (and 836 ms in the one that landed).
With `-topmost`, change is visible in ~30–72 ms every time. `DwmFlush` helps sometimes
(31.9/67.1/94.4 ms) but is unreliable (1141.8 ms, one timeout) — not a substitute.

## Typed conclusion

**Narrowed, high confidence — not fully root-caused.** The evidence is consistent with the
known Optimus/MPO failure mode: on hybrid-GPU systems Windows may promote a window to a
multiplane overlay (MPO) plane that bypasses DWM composition; Desktop Duplication then sees
the last *composed* texture and never receives the damage. `-topmost` changes the promotion
decision, forcing the window back through composition — which is exactly why every fixture
since T-631 pins it. `DwmFlush` only sometimes unsticks the pipeline, matching "composition
was skipped", not "frame was slow".

What is NOT proven: that MPO is specifically the mechanism (no direct MPO query was run),
which GPU adapter owns the desktop, and whether the same holds on the dGPU or a second
monitor.

## Consequences for the toolchain (already encoded)

- Keep `-topmost` on own fixture windows — it is load-bearing, not cosmetic.
- Any future "unseen window" capture path must re-verify freshness (our
  `_wait_change` ROI poll in `av_shell_sequence_state` already does exactly this).
- PrintWindow per-hwnd clip (T-657/T-663) is unaffected — it does not go through DWM
  composition at all; consistent with T-663's exact OCR under occlusion.

## Honest limits / next experiment

- MPO not directly observed. Next experiment if ever needed: set
  `HKLM\SOFTWARE\Microsoft\Windows\Dwm\OverlayTestMode=5` (disables MPO; **requires
  reboot and owner approval — not done**) and rerun `dwm_probe.py`; prediction: `plain`
  latency drops to ~topmost levels. Cheaper alternative: repeat probe on the dGPU or an
  external monitor if available.
- n=5/scenario on one host, one day; numbers are host-specific, not portable claims.
- `dwm_probe.py` mutates only own pixels; it does not test foreign-window freshness
  (covered separately by T-663 for capture correctness).

## Repro

```
# T-624 dxcam venv python
C:/Users/Admin/AppData/Local/Temp/av-dxcam-t624/venv/Scripts/python.exe -B \
    lab/tasks/T-667-evidence/dwm_probe.py
# writes lab/tasks/T-667-evidence/dwm_probe_report.json next to the script
```
