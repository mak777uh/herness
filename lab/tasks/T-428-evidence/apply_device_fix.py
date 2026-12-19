from pathlib import Path
p = Path(r"C:\111\herness\core\workspace_write.py")
s = p.read_text(encoding="utf-8")
# st_dev на Windows = (VolumeSerialNumber | (FileIdHigh<<48)); info.vol = только VolumeSerialNumber.
# Сравнивать надёжно и кросс-версийно: младшие 32 бита st_dev == info.vol.
old = "if idx != st.st_ino or info.vol != st.st_dev or not (info.attrs & 0x10):"
new = "if idx != st.st_ino or info.vol != (st.st_dev & 0xFFFFFFFF) or not (info.attrs & 0x10):"
assert old in s, "walk check not found"
s = s.replace(old, new)
old2 = "if info.idx_lo == 0 or idx != expected.st_ino or info.vol != expected.st_dev:"
new2 = "if info.idx_lo == 0 or idx != expected.st_ino or info.vol != (expected.st_dev & 0xFFFFFFFF):"
assert old2 in s, "file identity check not found"
s = s.replace(old2, new2)
p.write_text(s, encoding="utf-8")
print("patched device/volume compare")
