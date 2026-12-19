"""Негативный контроль: цель-джункция (link целиком — reparse-точка, указывающая на внешний файл)."""
import os, subprocess, sys, tempfile
from pathlib import Path
HERNESS = Path(r"C:\111\herness")
sys.path.insert(0, str(HERNESS))
from core import workspace_write as fw

CHECKS = 0
def ok(cond, name):
    global CHECKS
    if not cond:
        raise AssertionError(name)
    CHECKS += 1
    print(f"[ok] {name}")

td = tempfile.TemporaryDirectory(prefix="t428jf-")
base = Path(td.name); ws = base / "ws"; anchor = base / "anchor"; ext = base / "external"
ws.mkdir(); anchor.mkdir(); ext.mkdir()
(ext / "target.md").write_text("outside\n", encoding="utf-8")
res = subprocess.run(["cmd", "/c", "mklink", "/J", str(ws / "jfile.md"), str(ext)], capture_output=True, text=True)
print("mklink file-junction:", res.returncode, res.stdout.strip())
ok(res.returncode == 0, "junction named like a file created (points to external dir)")
for code, fn, name in [
    ("SYMLINK_ESCAPE", lambda: fw.create_file(ws, "jfile.md", "pwn\n"), "create over junction-object as target refused (reparse)"),
    ("SYMLINK_ESCAPE", lambda: fw.write_file(ws, "jfile.md", "pwn\n", base_hash="absent"), "write over junction-object refused (reparse)"),
    ("SYMLINK_ESCAPE", lambda: fw.patch_file(ws, "jfile.md", "sha256:" + "0" * 64, [{"find": "x", "replace": "y"}]), "patch over junction-object refused (reparse)"),
]:
    try:
        fn(); raise AssertionError(name + ": refusal not triggered")
    except fw.FileWriteError as exc:
        ok(exc.code == code, name + f" ({exc.code})")
# цель — junction, указывающая на внешний ФАЙЛ (mklink /J только для каталогов; используем /J на каталог с файлом)
ok((ext / "target.md").read_text(encoding="utf-8") == "outside\n", "external file untouched")
# нормальный create/write рядом остаётся функциональным
r = fw.create_file(ws, "plain.md", "ok\n")
ok(r.applied and (ws / "plain.md").read_text(encoding="utf-8") == "ok\n", "normal write beside junction object works")
subprocess.run(["cmd", "/c", "rmdir", str(ws / "jfile.md")], capture_output=True)
ok((ext / "target.md").exists(), "external dir survived cleanup")
print(f"junction file negative controls: {CHECKS} checks ok")
