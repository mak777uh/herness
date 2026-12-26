# Herness WPF computer-control fixture

Deterministic, local-only test application for UI Automation and desktop-control experiments.

## Build and run (Windows 11 + .NET 10 SDK)

```powershell
dotnet restore .\WpfFixture.csproj
dotnet build .\WpfFixture.csproj -c Release
dotnet run --project .\WpfFixture.csproj -c Release
```

The title is `Herness Computer Control Fixture`. Stable AutomationIds are declared in XAML with the `cc.*` prefix.

## Expected read-only controls

- `cc.window.root` — top-level window
- `cc.edit.primary` — text input
- `cc.password.sentinel` — PasswordBox; its value must never be returned or logged
- `cc.check.enabled` — CheckBox
- `cc.combo.mode` — ComboBox
- `cc.button.save`, `cc.button.clear`, `cc.button.reset`
- `cc.list.items` — ListBox
- `cc.grid.rows` — DataGrid
- `cc.text.status` — deterministic status text
- `OpaqueDrawingSurface` — owner-drawn labels `OCR-ONLY REGION 42` and `РУССКИЙ ТЕКСТ 42` with no custom AutomationPeer; UIA omission of the drawn text is expected, OCR may observe pixels

The password field contains a known sentinel only for leak-detection tests. Do not copy its value to logs, reports or commits.

## Controlled action tests

Only on this fixture:
1. Set primary input to `CC-TEST-123`.
2. Click Save and verify status becomes `SAVED`.
3. Click Clear and verify input becomes empty and status becomes `CLEARED`.
4. Click Reset and verify status becomes `READY`.

The application performs no network requests and writes no files. The custom-rendered region is a deliberately owner-drawn `FrameworkElement` without a custom AutomationPeer. Verify on Windows that UIA does not expose the drawn label as semantic text; OCR should detect both `OCR-ONLY REGION 42` and `РУССКИЙ ТЕКСТ 42` with separate line boxes. This is a bounded negative-control fixture, not a full GPU/canvas benchmark.
