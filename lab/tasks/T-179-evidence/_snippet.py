from pathlib import Path
p=Path(r"C:\111\herness-ui-rs\src\app.rs"); lines=p.read_text(encoding="utf-8").splitlines()
for i,l in enumerate(lines,1):
    if any(x in l for x in ["ShortcutsKeyOutcome","modifiers.command && i.key_pressed(Key::K)","shortcuts_help.close(&ctx, false)","request_focus = true;","render_shortcuts_overlay","shortcuts_help.open(ctx)"]):
        if 4000 <= i <= 4900 or 700 <= i <= 900 or 5600 <= i <= 5800:
            print(f"{i}: {l.strip()}")
