import os, tempfile, sys
sys.path.insert(0, r"C:\111\herness")
from core import workspace_write as w
td = tempfile.mkdtemp(); ws = os.path.join(td, "ws"); os.mkdir(ws); n = os.path.join(ws, "notes"); os.mkdir(n)
st = os.lstat(n)
h = w._win_dir_handle(n)
info = w._win_info(h)
print("st_ino", st.st_ino, "st_dev", st.st_dev, "attrs", hex(getattr(st, "st_file_attributes", 0)))
idx = (info.idx_hi << 32) | info.idx_lo
print("info idx", idx, "vol", info.vol, "attrs", hex(info.attrs))
print("same?", idx == st.st_ino and info.vol == st.st_dev)
import ctypes
print("reparse bit on opened handle:", bool(info.attrs & 0x400))
# open a real symlink if possible and print its attrs
try:
    link = os.path.join(ws, "lnk"); os.symlink(n, link, target_is_directory=True)
    s2 = os.lstat(link); i2 = w._win_info(w._win_dir_handle(link))
    print("symlink lstat attrs", hex(s2.st_file_attributes), "ino", s2.st_ino, "handle attrs", hex(i2.attrs), "idx", (i2.idx_hi << 32) | i2.idx_lo)
except OSError as e:
    print("symlink test skipped:", e)
