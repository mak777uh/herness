import gzip, sys
from pathlib import Path
ROOT=Path(r'C:\111\herness'); sys.path.insert(0,str(ROOT))
from bin import make_initramfs as mi
binary=ROOT/'core-rs/target/x86_64-unknown-linux-musl/release/sandbox_allowlist'
payload=binary.read_bytes()
archive=mi.cpio_newc(mi.entries('check',payload))
out=ROOT/'lab/tasks/T-348-evidence/initramfs-allowlist.cpio.gz'
out.write_bytes(gzip.compress(archive,9))
print('wrote',out,len(out.read_bytes()),'from',binary)
