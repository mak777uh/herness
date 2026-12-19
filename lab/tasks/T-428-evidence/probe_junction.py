"""Негативный контроль symlink/junction escape без симлинков: junction через mklink /J."""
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

td = tempfile.TemporaryDirectory(prefix="t428j-")
base = Path(td.name); ws = base / "ws"; anchor = base / "anchor"; ext = base / "external"
ws.mkdir(); anchor.mkdir(); ext.mkdir()
(ext / "secret.txt").write_text("outside-data\n", encoding="utf-8")
res = subprocess.run(["cmd", "/c", "mklink", "/J", str(ws / "jdir"), str(ext)], capture_output=True, text=True)
print("mklink:", res.returncode, res.stdout.strip(), res.stderr.strip())
ok(res.returncode == 0 and (ws / "jdir" / "secret.txt").exists(), "junction created inside ws pointing to external dir")
for code, fn, name in [
    ("SYMLINK_ESCAPE", lambda: fw.create_file(ws, "jdir/new.txt", "pwn\n"), "create through junction refused"),
    ("SYMLINK_ESCAPE", lambda: fw.write_file(ws, "jdir/secret.txt", "pwn\n", base_hash="sha256:" + "0" * 64), "write through junction refused before hash"),
    ("SYMLINK_ESCAPE", lambda: fw.patch_file(ws, "jdir/secret.txt", "sha256:" + "0" * 64, [{"find": "outside-data\n", "replace": "x"}]), "patch through junction refused"),
    ("SYMLINK_ESCAPE", lambda: fw.snapshot(ws, anchor, "jdir/secret.txt"), "snapshot through junction refused"),
]:
    try:
        fn(); raise AssertionError(name + ": scheduled refusal did not trigger")
    except fw.FileWriteError as exc:
        ok(exc.code == code, name + f" ({exc.code})")
ok(not (ext / "new.txt").exists() and (ext / "secret.txt").read_text(encoding="utf-8") == "outside-data\n", "external dir untouched through junction")
# deep junction: a/b\jdir
(ws / "a" / "b").mkdir(parents=True)
res2 = subprocess.run(["cmd", "/c", "mklink", "/J", str(ws / "a" / "b" / "jj"), str(ext)], capture_output=True, text=True)
if res2.returncode == 0:
    try:
        fw.create_file(ws, "a/b/jj/new.txt", "pwn\n"); raise AssertionError("nested junction not refused")
    except fw.FileWriteError as exc:
        ok(exc.code == "SYMLINK_ESCAPE", "nested junction on path refused")
ok(not (ext / "new.txt").exists(), "external dir still untouched")
# normal write still works next to junction
r = fw.create_file(ws, "ok.md", "fine\n")
ok(r.applied and (ws / "ok.md").read_text(encoding="utf-8") == "fine\n", "normal write beside junction still works")
# cleanup junction then dir (rmdir removes junction link, not target)
subprocess.run(["cmd", "/c", "rmdir", str(ws / "jdir")], capture_output=True)
subprocess.run(["cmd", "/c", "rmdir", str(ws / "a" / "b" / "jj")], capture_output=True)
ok((ext / "secret.txt").exists() and (ext / "secret.txt").read_text(encoding="utf-8") == "outside-data\n", "external dir survived junction removal")
print(f"junction negative controls: {CHECKS} checks ok")
