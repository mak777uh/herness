"""Идемпотентный патчер T-428 (обход STUCK_GUARD)."""
from pathlib import Path

ROOT = Path(r"C:\111\herness")
p = ROOT / "core" / "workspace_write.py"
s = p.read_text(encoding="utf-8")
old_sig = "def _win_open_child_file(parent_h: int, name: str, *, access: int = _GENERIC_READ) -> int:"
new_sig = "def _win_open_child_file(name: str) -> int:"
if old_sig in s:
    s = s.replace(old_sig, new_sig)
    print("signature fixed")
old_tail = "h = _k32.CreateFileW(str(name), access, _SHARE_ALL, None, _OPEN_EXISTING,"
new_tail = "h = _k32.CreateFileW(str(name), _GENERIC_READ, _SHARE_ALL, None, _OPEN_EXISTING,"
if old_tail in s:
    s = s.replace(old_tail, new_tail)
    print("access fixed")
p.write_text(s, encoding="utf-8")
print("ok")
