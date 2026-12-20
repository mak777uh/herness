# AV Screen Shell R0 — continuous desktop view for an agent (owner idea, 2026-12-20)

Status: **design/synthesis R0, no live capture yet**. Owner idea (2026-12-20 06:35): an overlay/shell that reads everything happening on the display and gives the agent a convenient real-time stream, so the agent orients itself and clicks the real interfaces with the mouse/keyboard — as fast as the interface allows. This is a product direction grounded in our measured results (T-561..T-611).

## 1. Target loop

```
display (DXGI Desktop Duplication / Windows Graphics Capture)
   -> frame N (RGB + timestamp + DPI/scale + monitor geometry)
   -> tile diff vs cached frame (32x32 tiles, changed mask, coalesce)
   -> ROI text: UIA tree for native controls (cheap, exact names where provider gives them)
                + OCR only changed regions (Windows.Media.Ocr or portable Tesseract temp)
   -> normalized events JSONL:
      {"ts":123,"seq":7,"event":"changed","elements":[{"eid":"e_ab12","role":"button",
       "text":"Save","rect_px":[x,y,w,h],"conf":0.93,"source":"ocr"}],
       "frame_sha":"...","changed_ratio":0.02,"stale_ms":15}
   -> agent view: compact state (stable elements + recent events), never a full re-read per tick
   -> agent action: click(rect center) / type / key through OS input, bound to pid/hwnd/topology
   -> verification: TaskContract expected goal facts re-observed by the shell (Outcome-First Finish Gate)
```

The shell is a **sensor + actuator adapter**, not a new brain: Contract (what outcome), Ledger/history (facts and staleness), Finish Gate (independent re-check) remain the core; Agent-View events are the channel they consume (see docs/nexus/AGENTVIEW-R3-OUTCOME-FIRST-SPEC.md, AGENT-VIEW-SPEC-0.2-DIGEST.md).

## 2. What we already measured (why the design is shaped this way)

- **OCR is usable on our own windows, but latency is per-call**: T-596 PrintWindow Tk PNG 640x204 -> Tesseract median ~164 ms (T-599 e2e total ~850 ms dominated by capture on first run; OCR portion ~164 ms). One full-screen OCR per frame is not real-time at 1080p/4K; cost scales with pixels and text.
- **Small text is fragile**: T-600 36/36 renders read the Label but 10pt buttons misread (`con |`, `so`, `=`, blanks); T-605 360 ROI jobs gave 0 exact button matches; T-608 large ~20pt button gave exact "Save" 5/5, small 10pt did not; T-610 underway showing even 16pt can fail on dark background (20/20 with trailing `|`).
- **Win32 fallback gives structure only for Tk** (T-593, T-597: Tk children return empty text; toplevel caption only); **managed .NET UIA works** (T-601) but Tk exposes only unnamed Pane nodes; native WinForms should give names (T-604 in progress).
- **BitBlt of our own Tk returned all-black** while PrintWindow worked (T-596); DXGI/WGC capture is the next real step and must be validated on this host, not assumed.

Therefore: **do not OCR the whole screen per frame**. OCR only changed ROIs; use UIA names when available; track identity across frames; fall back to pixel events for canvas/Tk/Qt/custom UIs.

## 3. Events, identity, noise

- Element IDs must be stable across frames: reuse identity machinery (T-574/T-578): signature (text normalized + role + rect + automation id), one-to-one assignment, threshold for new vs moved; OCR-noise tolerance (spaces/punctuation) should not spawn new IDs; split/merge hypotheses emitted as `maybe_gone`/`split` rather than hard deletes.
- Frame completeness: `complete: bool`, `stale_ms`, `unobserved_areas`, `side_effects`, matching Agent-View v2 coverage semantics (docs/nexus/av.schema.v2.json).
- Deltas: appeared/changed/gone/moved/resized/renamed/value_changed/focus; unchanged regions keep previous facts with TTL, not re-OCR.

## 4. Real-time budget (honest unknowns)

| Stage | Expected single-call | Note |
|---|---|---|
| DXGI duplication capture frame | ~1-10 ms (GPU copy, no teleport) | unmeasured here; TODO probe |
| Tile diff 32x32 Python | few ms for ~8k tiles | pure stdlib/numpy-free path feasible |
| OCR one ROI 200x40 | T-608/T-600 class ~100-250 ms | can read large text; small text unreliable |
| OCR full 1920x1080 | likely seconds | must be avoided per tick; only on demand |
| UIA tree query for focused native window | milliseconds | T-601 managed client; Tk gives no names |
| Synthetic action dispatch (click/type) | ms | planned via SendInput/host tools, own test windows first |

Throughput target is **event-driven**: an unchanged screen costs one capture + diff (ms); OCR is paid only for changed ROIs, with debounce/coalescing (e.g., wait 30-80 ms for burst settle). Latency is bounded by UI reaction, as owner said: "настолько быстро, насколько сам интерфейс позволяет".

## 5. Safety and privacy

- Start **read-only** (observe stream only); actions only on explicitly allowed own test windows/processes (pid/hwnd allowlist), with a visible stop switch; never inject into arbitrary user windows without opt-in.
- Password fields/canaries: never emit values; mark `password_field`, mask; OCR skip for secure regions; clip policy like T-568 canary.
- Coordinates: physical pixels + DPI + monitor topology; send click to the window-relative point after verifying the target window still exists and is not occluded (re-read before act).
- The event log may contain screen text: store as evidence with retention policy, not in shared public logs.

## 6. Phases (measurable)

1. **R0 (now)**: mock event pipeline offline (T-613); capture probe on our own window with change -> event JSONL JSON/tests (T-614); native UIA names (T-604).
2. **R1**: real DXGI/WGC capture on this host for the primary monitor; tile diff; OCR changed ROIs; measured frame latency baseline; then read-only events for our own test windows.
3. **R2**: actions (click/type) on own test windows via OS input with precondition/postcheck driven by TaskContract + Finish Gate; event log + receipts.
4. **R3**: generalization: multiple monitors/DPI, identity across scroll/animation, UIA+OCR fusion, cost control; explicit allowlist; benchmarks (live UI tasks with honest metrics).

## 7. Links

- Agent-View v2 schema: docs/nexus/av.schema.v2.json
- R3 Outcome-First: docs/nexus/AGENTVIEW-R3-OUTCOME-FIRST-SPEC.md
- OCR evidence: docs/nexus/AV-OCR-UI-PROBE-R0.md, AV-OCR-E2E-R0.md, AV-OCR-SCALE-R0.md, AV-OCR-ROI-R0.md, AV-OCR-ROOT-R0.md
- UIA evidence: docs/nexus/AV-UIA-DIAGNOSTICS-R0.md, AV-WIN-FALLBACK-R0.md
- Owner one-pager: docs/nexus/AV-R3-STATUS-ONEPAGER-RU.md


## 8. Owner addendum 06:37–06:39 (verbatim intent)

1. **Точная симуляция-зеркало.** «Симуляция интерфейса должна абсолютно воспроизводить реальный интерфейс: нажимаешь кнопку или печатаешь — то же самое происходит у тебя и у агента. Он управляет реальной машиной, реальными интерфейсами, но видит симуляцию в удобной для него форме.» Meaning: the mirror/simulation is not a separate toy; it is the same state as the real desktop rendered in an agent-friendly form. Action semantics: agent intent in the mirror (click element eid, type text into eid) → resolve to real rect/pid/hwnd → precondition check → OS input on the real machine → re-capture/re-observe real screen → delta → verify expected change via TaskContract/FinishGate → receipt. If the mirror and reality diverge (occlusion, missed change), re-observe and resync; never claim mirror success without real observation.
2. **Text-only agent is first-class.** The mirror must be consumable without seeing pictures: element list/state in text/JSON (button "Save" at [x,y], field value changed, new line appeared). Colour transitions/vision features may be attached as metadata for vision-capable agents, but text-only models must work from the event stream alone.
3. **Incremental, not full regeneration.** «Не обязательно на каждом шаге перегенерировать полностью всю симуляцию интерфейса. Меняться могут только те части, которые реально меняются на экране.» State store holds full current state; each frame emits only deltas (appeared/changed/gone/moved/reparented) for changed regions; unchanged elements are reused with TTL/staleness and are not re-OCR'd or re-sent. Full snapshot/resync only on start, explicit request, or loss of sync (flagged). Events carry seq/ts/revision/eid; agent may request a full snapshot from the store when needed; text rendering updates incrementally.
4. **Latency follows the interface.** Agent acts at the speed limited by UI reaction; no artificial fixed sleep beyond debounce for visual settling (e.g., 30–80 ms coalescing window); measures: capture ms, diff ms, OCR ROI ms, action dispatch ms, observe-after-action ms.

This refines T-612 (spec), T-613 (mock state store + action→delta mirror + incremental events), T-614 (own-window capture probe emitting deltas only, measuring latency).


## 9. Owner addendum 06:41 — app-agnostic universal screen layer

«Экран симуляции агента не должен зависеть от того, какие приложения он запускает. Это просто экран, и он просто повторяет картинку с экрана реального пользователя. Это позволяет делать его совместимым вообще с любыми интерфейсами, которые видны на экране.»

Design consequences:
- **Pixel-first core, toolkit-agnostic.** The sensor is the display itself (DXGI Desktop Duplication / Windows Graphics Capture for the full monitor; PrintWindow polling only as a bounded fallback for our own test windows). No per-app plugins, no DOM/browser integration, no dependence on process names or UI toolkit in the base layer. Anything drawn on the screen — Win32/WinForms/Qt/Electron/Tk/browser/canvas/game/video/terminal — is in the stream by construction.
- **UIA/accessibility names are an optional enrichment adapter**, merged by bounding rectangle when available (e.g. native WinForms T-604); the core event stream and actions work without them. Tk/Qt/games are first-class pixel-only consumers, not degraded mode.
- **One element model for all apps**: eid, rect_px (physical), role(optional), text (OCR/UIA), value/state, ttl, source. Same action semantics for any UI: click at rect center / type / key via OS input; UIA patterns not required.
- **Quality varies by pixels, not by app**: font size/dpi/contrast limit OCR (T-600/605/608/610); use ROI/focus crop and visual delta events (region changed/appeared/gone) for control and verification, not only OCR strings. But no application-specific code.
- **Testing**: T-614 capture probe must run on our own disposable windows of at least two toolkits (Tk and WinForms) with the same pixel-diff/ROI/OCR path and show app-agnostic output; T-613 mock must not bake a toolkit; T-612 spec carries this section. Optional UIA adapter allowed but disabled by default for unknown apps.
