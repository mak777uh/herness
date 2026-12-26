# Herness WinForms computer-control fixture

Deterministic local-only WinForms test app for classic Windows desktop controls.

## Build and run

```powershell
dotnet restore .\WinFormsFixture.csproj
dotnet build .\WinFormsFixture.csproj -c Release
dotnet run --project .\WinFormsFixture.csproj -c Release
```

Stable control names:
- `cc.window.root` — top-level form
- `cc.edit.primary` — primary textbox
- `cc.password.sentinel` — password-masked textbox; value must never be returned or logged
- `cc.check.enabled` — checkbox
- `cc.combo.mode` — combobox
- `cc.button.save`, `cc.button.clear`, `cc.button.reset`
- `cc.list.items` — listbox
- `cc.grid.rows` — DataGridView
- `cc.text.status` — status label

The form uses only synthetic values, writes no files and performs no network calls. Save/Clear/Reset produce deterministic status values `SAVED`, `CLEARED`, and `READY`.

`OpaqueDrawingPanel` is mounted as an owner-drawn control for OCR experiments. It draws `OCR-ONLY REGION 42` and `РУССКИЙ ТЕКСТ 42`; do not turn either string into a normal child Label.
