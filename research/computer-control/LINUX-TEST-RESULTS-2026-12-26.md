# Computer Control — Linux-side audit and experiment results

**Date:** 2026-12-26  
**Repository baseline:** `main` at `86f7539767e5c0a795a7db4a8ee4702f0b7906a1`  
**Working branch:** `research/computer-control-audit-r1-20261226`  
**Scope:** run what can be tested in the available Linux execution environment; separate Windows-only claims and experiments.

## 1. Executive conclusion

The current Herness direction is viable as a layered, agent-independent control interface, but the phrase "any app / no vision / fully universal" is not currently supportable. The strongest practical arrangement is:

1. UI Automation (UIA) for accessible native Windows controls.
2. CDP for Chromium, Edge, Electron and WebView2 content where the app exposes a debugging endpoint.
3. MSAA/IAccessible for legacy applications that still expose accessible objects.
4. Win32 HWND enumeration for native child windows and dialog controls.
5. OCR plus image-region analysis for controls that have no accessibility representation.
6. App-specific adapters for closed, custom-rendered or domain-specific surfaces.
7. A single action broker that resolves target identity, applies owner consent, performs the action, and verifies the resulting state.

No single library replaces all of these. In particular, UIA wrappers cannot guarantee a fix for a host where the underlying CUIAutomation COM activation is unavailable; they must be compared on the exact Windows image.

## 2. What was actually available here

The tool environment used for this audit is Linux x86_64, Python 3.13.5, Node 22.16.0. It has Chromium, Tesseract, Xvfb, Tkinter, PyAutoGUI, Playwright, pytest, Pillow and WebSockets. It does **not** have Windows, .NET, Wine, Rust/Cargo or an interactive Windows desktop.

Network restrictions also prevented a normal Git clone and downloads from the configured package registries. GitHub API access was available, so source files were audited and focused changes were committed to the research branch. This is not a full checkout, and no claim is made that the Windows-only dependencies were installed.

## 3. Experiments run

| Experiment | Result | What it establishes | What it does not establish |
|---|---|---|---|
| Tesseract TSV on a synthetic 960×300 PNG | 3 line records, non-zero boxes, about 366 ms | TSV yields text geometry that can be used by a downstream resolver | Recognition quality on real Windows screenshots; DPI/monitor transforms |
| OCR parser unit tests | 5/5 passed before the language-selection test was added | Word grouping, line-box union, empty/malformed TSV handling, invocation contract | Windows-specific Tesseract installation |
| OCR language forwarding | Separate mocked check passed for `rus+eng` | Language choice reaches the Tesseract command | Accuracy of Russian OCR |
| Russian synthetic OCR | Poor text recognition at 44 px DejaVu Sans; several words became Latin look-alikes; roughly 0.6–1.1 s across tested PSM modes | Geometry and confidence can still be returned, but language quality is a major limitation | Accuracy on real Windows UI fonts and scaling |
| Chromium CDP accessibility probe on a synthetic DOM | 18 AX nodes, including heading, textbox, button and status; a DOM button action changed status to "Saved" | Chromium exposes semantic structure and can execute a web action through CDP | The Herness CDP backend on Windows; CDP permissions and real Electron applications |
| Tkinter + PyAutoGUI in Xvfb | Click and typing reached the test UI; Ctrl+A selection semantics did not behave as expected in the test | Basic Linux GUI interaction can be exercised headlessly | Windows SendInput semantics, focus policy, UWP, UIA or a second cursor |
| Attempts to obtain pywinauto / UIAutomationMcp dependencies | Not installed: package index returned no matching pywinauto build; npm lookup failed on DNS | Registry access is blocked or incomplete in this environment | Package is unavailable in general |
| Git clone of Herness | Failed at DNS resolution | The Git CLI network path is unavailable here | Repository access itself is unavailable; GitHub API worked |

The OCR test text was deliberately synthetic. English recognition also made errors ("Herness" was misread and punctuation was imperfect). The separate Russian test was materially worse: despite the `rus` language pack being present, many words were rendered as Latin-looking strings. The measured latency is a single local synthetic run, not a representative benchmark or p95. For this reason OCR must stay a degraded fallback and language must be explicitly configurable; text must not be treated as reliable without confidence/verification.

The Chromium test used a direct CDP client against a local test page. It did not prove that the current Herness CDP code is production-ready.

## 4. Code review findings

### P0 — Windows UIA collector used noncanonical COM GUIDs

A later Windows CI diagnostic exposed a root issue that was not visible from the Linux-only tests: the collector constants in `core/agent_view_win.py` had noncanonical GUID tails, while the independent read-only preflight used the canonical Windows SDK pair. The canonical pair is:
- CLSID CUIAutomation: `{FF48DBA4-60EF-4201-AA87-54103EEF594E}`;
- IID IUIAutomation: `{30CBE57D-D9D0-452A-AB13-7AC5AC4825EE}`.

The collector now uses these exact GUIDs. Static unit tests check both the GUID byte sequences and agreement with the preflight probe. This is a genuine code defect, not evidence that Windows lacked UI Automation registration.

The Windows UIA temp E2E transcript then reported `hresult=0x00000000` and `stage=after_cocreate`, meaning COM activation succeeded. The worker nevertheless emitted `UIA_UNAVAILABLE` because it reused that exception type for the deliberately unwired CacheRequest/FindAll traversal. That status was misleading. The worker now emits `CAPTURE_NOT_IMPLEMENTED`; the E2E transcript maps it to `CAPTURED_NOT_IMPLEMENTED / VERIFY_CONTRACT_PENDING`. A separate test simulates successful COM creation and asserts this typed result. The focused PR Windows job has now completed successfully after this fix; its UIA step accepted the explicit partial outcome and continued to the fixture builds.

### P0 — per-action confirmation bypass in click_element

Before the patch, `click_element(view, eid, confirm=False)` called the lower-level click function with `confirm=True`. If the global environment flag was already enabled, this upgraded an explicitly unconfirmed action. The branch now forwards the caller's actual `confirm` value.

The same review found that `NODE_NOT_FOUND` was emitted by element resolution but was not in the stable error-code allowlist. It was being collapsed into `SCHEMA_INVALID`. The branch adds `NODE_NOT_FOUND` to the code list.

Regression tests were added for false confirmation, true confirmation reaching the platform check, and missing bounds. They are registered in the test manifest. The regression test files are committed and registered. The OCR suite was executed locally (5/5); the new Windows-independent focus/CDP test files were not executed from the branch because this environment has no full repository checkout and the Git CLI cannot resolve GitHub.

### P1 — focus changes are now owner-confirmed

The baseline `focus_window` changed the foreground window without the input consent contract. The research branch now requires both the global input flag and `confirm=True`, passes the confirmation through MCP, and checks whether the requested HWND actually became foreground. A mismatch returns the typed `FOCUS_NOT_CONFIRMED` error instead of an optimistic success. This is intentionally a compatibility change for clients that previously called focus without explicit approval.

### P1 — success is not the same as effect verification

Several SendInput paths do not consistently check the API's returned number of accepted input records. Even a successful API call is not proof that the target application accepted the operation. The action contract should return:
- attempted action and target identity;
- OS-level submission result;
- post-action observation;
- verification result (verified / not verified / contradicted);
- bounded failure reason.

### P1 — CDP AX nodes are missing geometry and relationships

The current `ax_to_nodes` conversion retains role/name/state and a backend node identifier, but sets `bounds=None`, emits no actions, and omits the parent/child relation. This is useful for semantic discovery, but cannot support safe coordinate-based `click_element`. A follow-on should correlate AX nodes to DOM backend node IDs, request DOM box geometry, and then use an explicit CDP action or the normal gated input path. Never silently treat a missing rectangle as a valid target.

### P1 — CDP endpoint local-only boundary is now enforced

The baseline facade defaulted to loopback but accepted a caller-supplied host and port. The research branch now rejects non-loopback hosts for HTTP discovery and WebSocket connections, resolves `localhost` once and connects to the resulting numeric loopback address (so it is not resolved a second time at connect), disables system HTTP proxies for local discovery, rejects malformed WebSocket URLs with credentials, and disables HTTP redirects so a local debug endpoint cannot redirect the client to a remote host. This deliberately does not support remote CDP; that would require a separately designed capability and threat model.

### P1 — MCP stdio framing default needs a compatibility review

The server currently defaults to Content-Length framing and offers newline-delimited JSON as an alternate mode. The current MCP stdio specification defines one newline-delimited JSON-RPC message per line. Keep any legacy DSH framing as an explicit compatibility transport, but test the clients before changing defaults. Source: [MCP 2026-07-28 stdio transport](https://modelcontextprotocol.org/specification/2026-07-28/basic/transports/stdio).

### P2 — MSAA implementation is incomplete

The current `msaa_perception.py` has unfinished COM helper paths and does not yet provide a fully tested recursive traversal of `IAccessible` children, names, roles, values, locations and default actions. Its current results should be treated as partial, not as a general fallback for modern Windows applications.

### P2 — OCR coordinates need an explicit coordinate contract

The OCR adapter previously returned `[0, 0, 0, 0]` rectangles. The research branch now parses Tesseract TSV, groups word boxes into line boxes, returns image-relative coordinates and exposes a language parameter through `perceive` and MCP. The synthetic Russian test shows poor recognition even with the Russian language pack. The next integration step must map boxes through screenshot origin, client/window origin, monitor offset and DPI scale; language quality must also be assessed before exposing OCR output as reliable text. Do not click OCR results until both the language quality and coordinate transform have been independently verified.

### Additional test infrastructure added after the initial Linux experiments

- `tools/computer_control_windows_probe.py`: read-only Windows probe for canonical CUIAutomation COM activation, interactive input desktop, monitor geometry/DPI and installed tool versions. It uses the same standard CLSID/IID as `core.agent_view_win.py`, does not record window titles or usernames and does not send input.
- `core/agent_view_win.py` / `tools/av_e2e_temp.py`: correct the collector's CLSID/IID and distinguish successful COM activation with missing CacheRequest/FindAll traversal as `CAPTURED_NOT_IMPLEMENTED`, not `UIA_UNAVAILABLE`.
- `tools/computer_control_bench.ps1`: staged runner that saves the git identity, required local refs searches, targeted tests, manifest check, Windows probe, optional UIA diagnostics, optional WPF/WinForms builds, optional allowlisted OCR fixture screenshots (`-CaptureOcrFixtures`) and optional full gate into one evidence directory. It distinguishes UIA-unavailable as PARTIAL, blocks UIA probes without an interactive desktop, does not record the repository's absolute path, and does not install packages or send input.
- `tools/computer_control_capture_fixture.py`: read-only screenshot helper whose exact-title allowlist contains only the WPF and WinForms fixture windows. It fails on missing/duplicate matches, sends no input and does not change focus. Six regression tests cover title allowlisting and failure-closed selection.
- `.github/workflows/computer-control-bench.yml`: reusable CI with portable Python tests and a Windows runner that executes the focused suite, the read-only Windows probe, and .NET 10 builds of both fixtures. The existing `gates.yml` conditionally calls it for computer-control branches, so it can run on this PR before the reusable workflow is merged. This is a build/preflight job, not an interactive desktop action benchmark.
- `fixtures/computer-control/WpfFixture/`: deterministic .NET 10 WPF fixture with stable AutomationIds, password sentinel, DataGrid, known Save/Clear/Reset postconditions and owner-drawn region.
- `fixtures/computer-control/WinFormsFixture/`: deterministic .NET 10 WinForms fixture with classic controls, password masking, DataGridView, known postconditions and mounted owner-drawn OCR panel.
- Static contract tests were added for both fixtures and for the bench runner. They are registered in `tests/test-manifest.json`.

These sources and static contracts were inspected through GitHub. They were **not** compiled or executed on Windows in this environment. The first dedicated PR workflow run started on Linux and Windows but stopped at the initial whole-repository `compileall` step. It found pre-existing syntax errors in unrelated `tools/av_checkbox_probe.py`, `tools/av_checkbox_summary.py`, and `tools/av_sequence_controller.py`; our targeted unit tests and .NET builds were skipped. The workflow was corrected to compile only the changed computer-control Python files and is now called by the existing PR gate workflow. A follow-up run for the current HEAD is pending. No Windows build has yet been verified. No Windows UIA, SendInput, real OCR-on-screen, Appium, UIAutomationMcp or FlaUI result is claimed.

## 5. Changes already pushed to the research branch

| File | Change |
|---|---|
| `core/windows_ocr.py` | Parse Tesseract TSV and return line-level text boxes and optional confidence |
| `tests/test_windows_ocr.py` | Add six offline parser/invocation tests, including language forwarding
| `tools/computer_control_windows_probe.py` | Add read-only Windows capability preflight
| `tools/computer_control_bench.ps1` | Add staged PowerShell evidence runner
| `fixtures/computer-control/WpfFixture/` | Add deterministic WPF test application and owner-drawn OCR target
| `fixtures/computer-control/WinFormsFixture/` | Add deterministic WinForms test application and owner-drawn OCR target
| `tests/test_computer_control_windows_probe.py` | Add five probe-contract tests, including canonical GUID consistency
| `tests/test_computer_control_wpf_fixture.py` | Add five static WPF fixture tests
| `tests/test_agent_view_win.py` | Register existing Agent-View suite and add GUID + post-COM status regressions
| `tests/test_av_e2e_temp.py` | Register Windows-only UIA E2E suite and assert CAPTURED_NOT_IMPLEMENTED mapping
| `tests/test_computer_control_winforms_fixture.py` | Add five static WinForms fixture tests
| `tests/test_computer_control_bench_runner.py` | Add nine static runner/CI safety tests |
| `tests/test_computer_control_security.py` | Add confirmation propagation and focus-gate regression tests |
| `tests/test_computer_control_mcp.py` | Assert that MCP forwards focus confirmation and OCR language |
| `core/computer_control.py` | Preserve `click_element` confirmation; gate and verify focus; expose OCR language; remove dead perception code; register typed `NODE_NOT_FOUND` / `FOCUS_NOT_CONFIRMED` errors |
| `core/cdp_perception.py` | Restrict HTTP and WebSocket CDP endpoints to loopback; reject redirects |
| `tests/test_cdp_perception_security.py` | Add eight local-only CDP boundary tests, including localhost DNS-rebinding, numeric-IP pinning and proxy bypass |
| `tests/test-manifest.json` | Register OCR, computer-control MCP/security and CDP security suites |

The test manifest on the branch now includes 166 Python suites (up from 155 on main at audit start), including OCR, computer-control MCP, focus/confirmation, CDP local-boundary, Windows-probe, WPF fixture, WinForms fixture and runner-contract suites. Branch: `research/computer-control-audit-r1-20261226`.

PR #7 was merged into `main` on 2026-12-26 under the repository owner's explicit instruction to publish without waiting for the aggregate gate. The gate definitions and thresholds were not disabled or weakened. The focused computer-control Linux/Windows jobs passed on the code-bearing PR head, while unrelated repository-wide jobs (Rust, Lean, manifest/claims checks) remained failing; those failures are still visible and must be addressed separately.

## 6. Repository CI baseline observed

The latest main commit at audit start (`86f7539...`) had a failed GitHub Actions run (run 1655). The previous commit (`10a11d6...`) also had a failed run, so these failures pre-date the research branch changes.

Observed independent blockers include:
- the test manifest check reports many discovered test files as unregistered, including the Agent-View, UIA probe, MSAA and computer-control MCP tests;
- the Lean job fails while building `Proofs/ChainInstances.lean` and also reports unsolved negative-test goals;
- the claims checker reports many verification-record artifact hashes that do not match file contents;
- a Linux namespace residual test has a failing positive path.

These failures are not evidence that the new OCR/security changes failed; they also mean the current CI baseline cannot be described as green. The branch must be run through CI and its own test results inspected before any merge.

## 7. GitHub CI evidence obtained after the initial audit

### Earlier successful Windows runner snapshot

GitHub Actions run **51930593883** (commit `e8a4fdf0d72ff6a33624723f7a8a954156c5ef8f`) completed the dedicated Windows job successfully:
- focused computer-control Python suite passed;
- read-only host probe completed;
- WPF fixture restore/build succeeded;
- WinForms fixture restore/build succeeded;
- the Windows preflight artifact was uploaded and inspected.

The artifact shows this was GitHub-hosted **Windows Server 2025**, build `10.0.26100`, AMD64, Python 3.13.17 64-bit, no RDP, input desktop open, one virtual 1024×768 display at 96 DPI. CUIAutomation COM initialization and activation both returned `0x00000000`; `available=true`. The runner had Node 22.24.0, npm 10.9.9 and .NET SDK 11.0.101. Appium, UIAutomationMcp, Tesseract, pywinauto, MCP and Pillow were absent.

This is strong evidence that the canonical CUIAutomation class can activate on a current hosted Windows image and that the two fixture sources built. In the follow-up UIA temp capture, the transcript recorded `HRESULT=0x00000000` and `stage=after_cocreate`, but the old worker mislabelled the intentionally unimplemented traversal as `UIA_UNAVAILABLE`. The worker now reports `CAPTURE_NOT_IMPLEMENTED` and the E2E transcript maps this to `CAPTURED_NOT_IMPLEMENTED`; the next CI run must verify the corrected status. This is **not** evidence about the user's Windows 11 PC, non-standard display scaling, real input actions, or any of the uninstalled alternative tools.

### Latest PR portable suite

For the current PR head at the time of this update, the dedicated Linux portable job completed with `success`: changed-file Python syntax check, all focused computer-control unit tests, manifest JSON and focused registration check passed. The Windows job for the same head had reached its focused Python test step and was still running when this section was written; check the current GitHub Actions run before treating the latest Windows build/UIA smoke as complete.

### Main repository gate

The main `gates` workflow remains an independent hard gate. Previous baseline runs (before this research branch) already failed in test-manifest coverage, Lean proofs/negative gates, claims artifact hashes and Linux namespace residual tests. A successful focused computer-control workflow does not make the overall repository gate green, and it does not authorize merging while `AGENTS.md` still reports blockers.

## 8. Immediate implementation order

1. Keep the consent fix and OCR geometry patch.
2. Add a Windows-only executable probe that reports OS/build, session state, COM activation HRESULT, UIA root/child counts, Tesseract availability and OCR sample results without sending input.
3. Compare native ctypes UIA, UIAutomationMcp, Appium WinCore and pywinauto on the same fixtures.
4. Fix and test MCP transport compatibility with a real MCP client.
5. Complete CDP geometry/relationships with strict loopback validation.
6. Complete MSAA traversal with a bounded depth/node budget and COM lifetime tests.
7. Add a resolver/action/verify contract, with explicit target freshness and per-action consent.
8. Only after read-only coverage is stable, test input actions on a disposable Windows VM or dedicated test account.

## 9. Acceptance criteria

A backend is not "supported" because it returns a non-empty tree. For every fixture, measure:
- semantic element count and useful-name coverage;
- bounds coverage and coordinate correctness across multiple monitors and 100/125/150/200% DPI;
- password and secret masking;
- snapshot latency p50/p95;
- element identity stability after refresh;
- action submission and observed outcome separately;
- stale target, timeout, provider crash and focus-loss behavior;
- exact evidence source and degradation label.

A custom-rendered surface with no accessibility tree cannot be promised fully understandable by a non-vision model. It needs OCR/layout inference, an application adapter, or a vision-capable observer. Report this as a coverage boundary rather than filling in invented controls.
