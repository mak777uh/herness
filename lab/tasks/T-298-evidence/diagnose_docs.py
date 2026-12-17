import hashlib, sys
from pathlib import Path
root = Path(r"C:\Users\Admin\AppData\Local\Temp\herness-bundle-20261217-195107\stage\herness")
sys.path.insert(0, str(root / "bin"))
import build_room
m = build_room.load()
image = m["image"]
script = f"cd {build_room.WSL_ROOT} && mkdir -p /tmp/room && mount -o loop,ro,noload {image} /tmp/room && cd /tmp/room && find . -type f -print0 | sort -z | xargs -0 -r sha256sum && cd / && umount /tmp/room"
code, out = build_room.wsl(script)
print("WSL_RC", code)
print("OUT_TAIL", out[-1500:])
im = {}
for line in out.splitlines():
    if "  " in line:
        dig, path = line.strip().split("  ", 1)
        im[path.strip().lstrip("./")] = dig
print("image files", len(im))
src = root / "docs"
mism = []
for p in sorted(src.rglob("*")):
    if p.is_file():
        rel = p.relative_to(src).as_posix()
        host = hashlib.sha256(p.read_bytes()).hexdigest()
        image_dig = im.get("docs/" + rel)
        if host != image_dig:
            mism.append((rel, host, image_dig))
print("MISMATCH", mism)
for rel, host, image_dig in mism:
    a = (src / rel).read_text(encoding="utf-8", errors="replace")
    print("---", rel, "host bytes", (src / rel).stat().st_size, "host", host, "image", image_dig)
    print(a[:1000])
