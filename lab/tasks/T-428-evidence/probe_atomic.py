"""Доказательство atomic temp+rename: os.replace перехвачен и проверяем промежуточный файл."""
import os, sys, tempfile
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

td = tempfile.TemporaryDirectory(prefix="t428a-")
ws = Path(td.name); Path(ws, "d").mkdir(); (ws / "d/t.txt").write_text("old\n", encoding="utf-8")
seen = {}
real_replace = os.replace
import hashlib
def os_helper(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def spy(src, dst):
    src_p, dst_p = Path(src), Path(dst)
    seen["src"] = src_p.name; seen["same_dir"] = src_p.parent == dst_p.parent
    seen["src_content"] = src_p.read_text(encoding="utf-8")
    seen["dst_content_at_swap"] = dst_p.read_text(encoding="utf-8")
    return real_replace(src, dst)
os.replace = spy
try:
    r = fw.write_file(ws, "d/t.txt", "new\n", base_hash="sha256:" + os_helper(ws / "d/t.txt"))
finally:
    os.replace = real_replace
ok(seen.get("same_dir") and seen["src"].endswith(".tmp") and seen["src"].startswith(".herness-fw-"), f"temp file was in the same dir with prefix ({seen.get('src')})")
ok(seen["src_content"] == "new\n" and seen["dst_content_at_swap"] == "old\n", "swap happens old→new in one os.replace; temp holds full new content")
ok((ws / "d/t.txt").read_text(encoding="utf-8") == "new\n" and not list(ws.rglob(".herness-fw-*")), "final state new, temp gone")
print(f"atomic rename proof: {CHECKS} checks ok")
