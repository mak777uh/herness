# Computer Control — Windows alternatives and experiment plan

**Date:** 2026-12-26  
**Purpose:** options that could not be installed or tested in this Linux execution environment, with a ranked plan for a real Windows workstation or disposable VM.

## 1. Recommendation

Do not replace the current implementation with one large automation framework. Build a small stable Herness contract and select the best backend per application.

**First comparison:** native Herness UIA vs Appium WinCore vs UIAutomationMcp vs pywinauto.  
**Keep in parallel:** CDP for browser/web content, MSAA for legacy surfaces, Win32 for native child HWNDs, OCR for non-semantic text.  
**Diagnostic utility:** Accessibility Insights for Windows.  
**Do not prioritize:** a second virtual mouse/cursor until the basic single-pointer action broker is verified.

Appium WinCore is the most useful first benchmark candidate because its documented scope includes Windows 10/11, UIA-visible UWP/Win32/WinForms/WPF controls, and a hybrid mode for Chrome/Edge/WebView2/Electron through CDP. It requires a live, unlocked interactive desktop and a compatible Node/Appium toolchain. It remains UIA-based for native desktop controls, so it is not an automatic workaround for a UIA COM activation failure. Sources: [requirements](https://appium.github.io/appium-wincore-driver/latest/getting-started/), [supported applications](https://appium.github.io/appium-wincore-driver/latest/overview/), [hybrid mode](https://appium.github.io/appium-wincore-driver/v4/guides/hybrid/).

UIAutomationMcp is the quickest comparison for an agent-facing interface: it exposes Windows UIA through MCP and scripts, with tree inspection and element operations. It is a small, early-stage project; benchmark its behavior and inspect its exact release/dependencies before adopting it. Repository: https://github.com/Trsdn/mcp-server-uiautomation . It also depends on the same Windows UIA substrate, so it does not prove that the current COM activation issue is solved.

pywinauto deserves a controlled test, but pin the prerelease separately from stable. Version 1.0.0b1 (15 October 2026) adds beta Linux AT-SPI/macOS AX backends, Windows WPF via DLL injection, and Windows/Linux x86_64 Qt5/Qt6 via DLL/SO injection; Windows' default backend remains UIA. This may help with frameworks that expose little through a normal accessibility tree, but injection is invasive and the relevant backends are beta. Sources: [changelog](https://github.com/pywinauto/pywinauto/blob/master/docs/HISTORY.txt), [PyPI release](https://pypi.org/project/pywinauto/1.0.0b1/).

FlaUI 6.0.0 (2026-08-13) is the current comparison pin used by this plan; its changelog notes .NET 10 support and changes in scrolling, retry and time handling. It is a useful .NET reference and independent implementation to compare UIA2/UIA3 behavior. It wraps Microsoft's UI Automation interfaces, supporting Win32, WinForms, WPF and Store apps. It should not be treated as a fix for a broken native UIA COM substrate. Repository/changelog: https://github.com/FlaUI/FlaUI/blob/main/CHANGELOG.md .

## 2. Alternative matrix

| Candidate | What it gives | What to verify / limitations | Priority |
|---|---|---|---|
| Appium WinCore Driver | WebDriver API, native UIA controls, hybrid CDP for WebView2/Chrome/Edge/Electron | Requires Windows + unlocked desktop; UIA still underpins native controls; verify latency, tree freshness and input correctness | A — first |
| UIAutomationMcp (Trsdn) | Ready-made MCP + UIA tree/actions, useful benchmark of tool contract | Small early-stage project; same UIA substrate; inspect package source and permission model | A — first |
| pywinauto 1.0.0b1 | UIA/Win32 backends plus new beta WPF and Qt injection backends | Pre-release; injection can affect application behavior and must be run in disposable apps | A/B |
| FlaUI 6.0.0 | .NET 10 UIA2/UIA3 client and inspector; useful differential implementation | Same underlying UIA platform; no guarantee against CUIAutomation activation failure | B |
| Accessibility Insights for Windows | Independent inspection of UIA properties, patterns and provider exposure | Diagnostic tool, not an automation backend | A — diagnostic |
| Tesseract 5.5.3 TSV | OCR words + image-relative bounding rectangles | Recognition confidence varies; screenshots need correct origin/DPI transform; cannot infer control actions | A — baseline |
| RapidOCR 3.10.1 | Compact modern OCR stack; PP-OCRv5 model routes, ONNX Runtime/OpenVINO/Paddle/Torch engine options; Cyrillic recognition route | Pin a separate venv and inference engine; measure startup/model download, Russian quality and geometry | A — first alternative |
| PaddleOCR 3.8.0 / PP-OCRv5 | Multilingual pipeline; cyrillic model supports Russian and related scripts; Python output includes text scores and polygons | Heavier dependency stack; install a compatible inference engine; do not install every optional feature | A — Russian quality comparator |
| EasyOCR 1.7.2 | Independent OCR backend with Cyrillic/Russian support | Last release is older (2024); Windows requires torch/torchvision first; dependency and startup costs may be high | B — third comparator |
| Windows.Media.Ocr | Native Windows OCR path | Only supported for desktop apps with MSIX package identity; ordinary unpackaged Python/PowerShell host is not sufficient | B — MSIX-only |

| Raw Input + VHF / virtual HID | Can distinguish physical HID devices; VHF can support a virtual HID driver | Raw Input reads device-specific input; it does not create an independent virtual cursor. VHF requires Windows driver work and signing/deployment consideration | C — defer |
| App-specific adapters | Semantics for canvas/GPU/closed app interfaces | Per-application maintenance; never assume generic completeness | B — targeted |

Microsoft describes UI Automation as an accessibility framework for programmatic inspection and interaction with most desktop elements, not every custom-rendered element: https://learn.microsoft.com/en-us/windows/win32/winauto/uiauto-uiautomationoverview . The CUIAutomation object is created after COM initialization through CoCreateInstance: https://learn.microsoft.com/en-us/windows/win32/winauto/uiauto-creatingcuiautomation . A wrapper still has to get through that platform boundary.

**Herness-specific diagnostic discovered in this audit:** the original `core/agent_view_win.py` had noncanonical CLSID/IID byte tails. The research branch corrects them to the SDK pair above and tests them against the independent Windows preflight. The hosted Windows runner has since shown successful CUIAutomation activation, while the actual CacheRequest/FindAll traversal remains explicitly unimplemented. Therefore the next experiment is not “try random UIA wrappers”; it is to implement and benchmark the collector traversal using the now-correct COM pair, then compare Appium/FlaUI/UIAutomationMcp against the same fixture.

For Chromium, Chrome 138 introduced native Windows UIA support by default, bypassing older MSAA-to-UIA emulation. Compare native UIA and CDP on the same browser build rather than assuming one is always superior. Reference: https://developer.chrome.com/blog/windows-uia-support-update .

## 3. Installation prerequisites and first-run commands

Run these in a disposable Windows 11 VM or dedicated Windows test account, from an unlocked interactive desktop. Do not install multiple competing global drivers into the primary user profile before the baseline is recorded.

### 3.1 Appium WinCore

Documented prerequisites:
- Windows host;
- Node.js `^22.22.2`, `^24.15.0` or `>=26.0.0`;
- Appium 4 for WinCore driver 4.x;
- application and Appium server on the same machine;
- interactive, unlocked desktop.

The documented WinCore pin used in this plan is 4.0.9. Do not copy the version number without also recording the actual `appium --version` and `appium driver list --installed` output.

Example setup:
```powershell
node --version
npm install --global appium
appium --version
appium driver install wincore
appium driver list --installed
```

Record exact versions and driver list. A basic Appium session must be created with the WinCore capabilities from its official getting-started guide. Keep the first pass read-only (window discovery, page source/tree, element metadata). Do not enable click/type until the observer has been validated.

Official guide: https://appium.github.io/appium-wincore-driver/latest/getting-started/

### 3.2 UIAutomationMcp

Repository: https://github.com/Trsdn/mcp-server-uiautomation

Compare its .NET tool and npm/Node distribution, but first pin a release and inspect:
- package source / provenance;
- current .NET or Node requirement;
- tool schemas and whether input operations require explicit confirmation;
- whether it uses UIA2, UIA3 or a particular COM activation path;
- maximum traversal depth, node count, timeout and process isolation;
- whether it can return bounds, patterns and stable runtime IDs.

Do not expose its mutation tools to a production agent before this review.

### 3.3 pywinauto 1.0.0b1

Test the prerelease in an isolated Python environment rather than upgrading an existing Herness interpreter:

```powershell
py -3.13 -m venv .venv-pywinauto-beta
.\.venv-pywinauto-beta\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install --pre "pywinauto==1.0.0b1"
python -c "import pywinauto; print(pywinauto.__file__)"
```

Run separate trials for `backend="uia"`, `backend="win32"`, and documented WPF/Qt backend entry points. Do not enable DLL injection in a process containing personal data or production credentials.

### 3.4 FlaUI / Accessibility Insights

Use FlaUInspect (FlaUI tooling) and Accessibility Insights to inspect the exact same test windows. For FlaUI, pin `FlaUI.Core`, `FlaUI.UIA2`, and `FlaUI.UIA3` at 6.0.0 in a .NET 10 test project. Save screenshots/tree exports as diagnostic evidence. The purpose is to compare provider exposure, not to give every tool permission to click.

### 3.5 Tesseract

Install a trusted Windows build and record:
- exact Tesseract version;
- available languages;
- OCR output format;
- per-word and line rectangles;
- OCR latency at 1080p and at higher resolutions.

Tesseract TSV documents `left`, `top`, `width`, `height`, `conf` and text at the word level: https://tesseract-ocr.github.io/tessdoc/Command-Line-Usage.html . Herness's new adapter converts these into line boxes; the Windows probe still needs to validate the image-to-screen transform.

### 3.6 RapidOCR 3.10.1, PaddleOCR 3.8.0 and EasyOCR 1.7.2

The detailed isolated installation commands and Russian/English smoke tests are in the agent runbook at `docs/nexus/COMPUTER-CONTROL-STEP-BY-STEP-AGENT-PLAN-2026-12-26.md`, Step 10. The priority order is:
1. RapidOCR 3.10.1 with ONNX Runtime, then explicitly select PP-OCRv5 `cyrillic` for Russian.
2. PaddleOCR 3.8.0 with the PP-OCRv5 `cyrillic_PP-OCRv5_mobile_rec` model as a Russian quality comparator.
3. EasyOCR 1.7.2 only as a third, older independent baseline.

RapidOCR 3.10.0+ uses the unified `rapidocr` package; the older `rapidocr_onnxruntime`, `rapidocr_openvino`, and `rapidocr_paddle` packages are being retired. The current RapidOCR model router supports PP-OCRv5 language model selection including Cyrillic; record the exact engine/model route in every run.

PaddleOCR's v3.8 PP-OCRv5 docs explicitly list 106 languages, including Russian, and a dedicated Cyrillic recognition model. Use a separate CPU venv first; a GPU backend should be a later comparison after CPU accuracy and geometry are verified.

Microsoft's `Windows.Media.Ocr` is supported only for desktop applications with package identity (MSIX). Without that package identity, classify the experiment as `BLOCKED_PACKAGE_IDENTITY`, not a generic WinRT failure.

## 4. Windows fixture matrix

Use the two committed repository fixtures first (`WpfFixture` and `WinFormsFixture`), then add one known-good sample app per remaining framework. The two fixtures use synthetic data only and include stable names/AutomationIds plus deterministic postconditions.

| Fixture | Why it is included | Expected primary backend |
|---|---|---|
| Native Win32 dialog with Edit/Button/List | HWND child coverage, keyboard and focus | Win32 + UIA |
| **Repository WinForms fixture** (`fixtures/computer-control/WinFormsFixture`) | TextBox, password-masked TextBox, Button, CheckBox, ComboBox, ListBox, DataGridView, mounted owner-drawn OCR panel; deterministic Save/Clear/Reset | UIA / WinCore / FlaUI / pywinauto |
| **Repository WPF fixture** (`fixtures/computer-control/WpfFixture`) | TextBox, PasswordBox, Button, CheckBox, ComboBox, ListBox, DataGrid, owner-drawn FrameworkElement without custom AutomationPeer | UIA / WinCore / FlaUI / pywinauto WPF |
| Additional WPF nested app with TreeView and popup | provider depth, patterns, virtualization | UIA / pywinauto WPF backend |
| UWP / WinUI app (Calculator, modern Notepad) | modern window hosting and provider behavior | UIA / WinCore |
| Edge / Chrome page with accessible DOM | native Chromium UIA vs CDP | CDP + UIA |
| Electron or WebView2 sample | hybrid content and app chrome | WinCore hybrid / CDP + UIA |
| Qt 5/6 app | custom framework accessibility and beta injection | UIA / pywinauto Qt backend |
| Tkinter app | verify the known single-HWND limitation | OCR fallback / app adapter |
| Canvas/custom-drawn test surface | no semantic controls; OCR and region detection | OCR + image geometry / app adapter |
| Legacy MSAA sample | child navigation, role/value/default action | MSAA |
| High-DPI multi-monitor desktop | physical pixels, DPI awareness, negative monitor coordinates | every backend |

Fixtures must contain a password field with a known sentinel value. Verify that no observer returns the sentinel, value, text fragment, or secret in its logs or deltas.

## 5. Test protocol

### Phase A — read-only
1. Record OS build, process architecture, DPI-awareness mode, session type, display geometry and monitor scaling.
2. Enumerate top-level windows and attach by HWND/PID.
3. Capture UIA, raw UIA, Win32 and MSAA views without input.
4. For browser fixtures, capture CDP AX tree and native UIA separately.
5. For each node, record role, accessible name, automation/runtime ID, state, pattern availability, parent and bounds.
6. Capture the same surface 10 times to measure identity stability and p50/p95 latency.

### Phase B — geometry and event updates
1. Move/resize the window; verify absolute bounds.
2. Change monitor and DPI scale; verify coordinate transform.
3. Open/close a menu and change a textbox; verify event/delta delivery.
4. Scroll a virtualized list; verify that newly visible elements are discoverable.
5. Compare polling at 50/100/300 ms with UIA event subscriptions. Events must include bounded timeouts and re-subscription after provider failure.

### Phase C — controlled input
Only after Phase A/B pass:
1. Use a disposable test window, not a personal app.
2. Request an explicit owner-approved lease for the fixture.
3. Execute one action at a time (click, type, key chord, drag, scroll).
4. Verify the resulting application state, not just the OS return code.
5. Test focus loss, stale HWND, timeout, protected input and cancellation.
6. Confirm that a refused action leaves the UI unchanged.

### Build the committed fixtures

From the repository root on Windows with .NET 10 SDK:

```powershell
dotnet restore fixtures/computer-control/WpfFixture/WpfFixture.csproj
dotnet build fixtures/computer-control/WpfFixture/WpfFixture.csproj -c Release
dotnet restore fixtures/computer-control/WinFormsFixture/WinFormsFixture.csproj
dotnet build fixtures/computer-control/WinFormsFixture/WinFormsFixture.csproj -c Release
```

The WPF fixture draws `OCR-ONLY REGION 42` inside a FrameworkElement without a custom AutomationPeer. The WinForms fixture draws the same label in an owner-drawn Panel. In both cases the panel itself may be exposed, but the drawn text should not be assumed to exist as a semantic child. Check that expectation with the actual UIA tree, then compare OCR box/text results.

### Evidence schema

Each run should write one JSON result with:
- run ID, timestamp, OS build, machine architecture, process architecture;
- application name/version/framework/PID/HWND;
- backend and library version;
- tree node count, useful-name count, bounds coverage, pattern coverage;
- password masking verdict;
- latency samples and p50/p95;
- action intent, approval/lease, API submission result, observed postcondition;
- failure code, timeout and fallback transitions;
- hash of raw evidence and fixture revision.

Do not compare counts across different tree views without recording the view (raw/control/content) and filtering policy.

## 6. Architecture changes recommended after comparison

1. **Stable semantic model:** one canonical node contract with source, confidence, parent, stable identity, bounds, DPI/frame, observed state, supported patterns and evidence freshness.
2. **Resolver:** resolve by stable identifier first, then role/name/container, then verified geometry. Refuse ambiguous targets.
3. **Action broker:** every mutation requires a capability/lease; no backend is allowed to bypass it. Make focus an explicit operation. Keep screen coordinates and element IDs separate.
4. **Verify stage:** take a fresh observation and prove the requested postcondition. Return "not verified" rather than optimistic success.
5. **Backend adapters:** UIA, Win32, MSAA, CDP and OCR remain separate collectors behind the same schema; retain backend provenance.
6. **Session/delta layer:** expose bounded persistent perception sessions over MCP, but keep the server stateless or explicitly session-scoped according to the negotiated protocol. Never keep global stale HWNDs without revalidation.
7. **MCP protocol:** implement current newline-delimited stdio framing and explicit compatibility mode for older harnesses; test against the actual DSH client before changing defaults.
8. **Observability:** structured logs on stderr, no secret values, bounded payloads, and an append-only receipt for every mutation attempt.

## 7. What not to build yet

- Do not use Raw Input as the "second virtual mouse" solution. It lets an application that registers for WM_INPUT distinguish source devices (including two physical mice); it is an input-reading API, not a second OS cursor. Microsoft reference: https://learn.microsoft.com/en-us/windows/win32/inputdev/about-raw-input .
- Do not build a kernel HID driver until a concrete requirement and user-mode prototype justify the cost. Microsoft's Virtual HID Framework is a driver-development path, not a simple user-mode switch: https://learn.microsoft.com/en-us/windows-hardware/drivers/hid/virtual-hid-framework--vhf- .
- Do not claim universal coverage for canvas/GPU-rendered interfaces. If there are no accessibility providers, use OCR, image segmentation or an app-specific interface. A non-vision model can consume semantic OCR/layout results, but this is not equivalent to a complete semantic tree.
- Do not change global MCP framing based on documentation alone; maintain a compatibility fixture for each client.
- Do not enable background input, stealth input, or unapproved external actions as a shortcut around desktop focus restrictions.

## 8. Ranked decisions

| Decision | Recommendation | Confidence |
|---|---|---|
| Keep Herness as the agent-neutral semantic facade | Yes | High |
| Keep UIA as one primary backend | Yes, after fixing/diagnosing COM activation on target | High |
| Benchmark Appium WinCore first | Yes | High |
| Benchmark UIAutomationMcp in parallel | Yes, but inspect maturity/security first | Medium |
| Add pywinauto beta as targeted adapter experiment | Yes, isolated and pinned | Medium |
| Keep FlaUI as UIA differential/diagnostic implementation | Yes | Medium |
| Fix OCR geometry integration | Yes, next portable/local change | High |
| Complete MSAA traversal | Yes, after native fixture coverage | Medium |
| Implement second virtual cursor now | No | High |
| Promise control of every GUI with no vision | No | High |
