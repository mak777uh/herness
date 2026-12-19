"""Негативные контроли: 1) reparse-цель с валидным base_hash; 2) родитель — обычный файл; 3) гонка base_hash."""
import os, subprocess, sys, tempfile, threading, time
from pathlib import Path
HERNESS = Path(r"C:\111\herness")
sys.path.insert(0, str(HERNESS))
from core import workspace_write as fw

def code_of(fn):
    try:
        fn(); return "OK"
    except fw.FileWriteError as exc:
        return exc.code

td = tempfile.TemporaryDirectory(prefix="t428jf2-")
base = Path(td.name); ws = base / "ws"; ext = base / "external"
ws.mkdir(); ext.mkdir(); (ext / "secret.txt").write_text("outside-data\n", encoding="utf-8")
c = []
# 1) junction named like a file; base_hash = real hash of the external file through the junction
res = subprocess.run(["cmd", "/c", "mklink", "/J", str(ws / "jfile.md"), str(ext)], capture_output=True, text=True)
h = "sha256:" + __import__("hashlib").sha256(b"outside-data\n").hexdigest()
c.append(("junction target with valid base hash -> SYMLINK_ESCAPE", code_of(lambda: fw.write_file(ws, "jfile.md", "pwn\n", base_hash=h)), "SYMLINK_ESCAPE"))
subprocess.run(["cmd", "/c", "rmdir", str(ws / "jfile.md")], capture_output=True)
# 2) regular file used as parent directory component
(ws / "plain.md").write_text("x", encoding="utf-8")
c.append(("file used as directory -> NOT_A_FILE", code_of(lambda: fw.create_file(ws, "plain.md/sub.md", "y")), "NOT_A_FILE"))
# 3) race: concurrently mutate base right before rename -> our write must CONFLICT (never clobber unseen change)
(ws / "race.md").write_text("base\n", encoding="utf-8")
h0 = "sha256:" + __import__("hashlib").sha256(b"base\n").hexdigest()
real_replace = os.replace
def race_replace(src, dst):
    if Path(src).name.startswith(".herness-fw-"):
        Path(dst).write_text("foreign-race\n", encoding="utf-8")
    return real_replace(src, dst)
os.replace = race_replace
try:
    r = code_of(lambda: fw.write_file(ws, "race.md", "ours\n", base_hash=h0))
finally:
    os.replace = real_replace
c.append(("foreign change between re-check and rename -> CONFLICT", r, "CONFLICT"))
c.append(("after refused race our data never written; file is pre-race base (temp removed)", (ws / "race.md").read_text(encoding="utf-8"), "base\n"))
c.append(("no temp leftover after race refusal", "OK" if not list(ws.rglob(".herness-fw-*")) else "LEFTOVER", "OK"))
for name, got, want in c:
    print(("[ok] " if got == want else "[FAIL] ") + f"{name}: {got}")
    if got != want:
        raise SystemExit(1)
print(f"misc negative controls: {len(c)} checks ok")
