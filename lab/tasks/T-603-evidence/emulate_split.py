d = open(r"C:\111\herness-ui-rs\tests\room-t552-child.stdout.bin", "rb").read()
best = None
for start in range(0, len(d) - 4 + 1):
    tail = d[start:]
    if len(tail) % 2:
        continue
    units = [int.from_bytes(tail[i:i+2], "little") for i in range(0, len(tail), 2)]
    eols = sum(1 for u in units if u in (0x0d, 0x0a))
    nuh = sum(1 for i in range(0, len(tail), 2) if tail[i+1] == 0)
    if eols < 2 or nuh < 8:
        continue
    vu = 0
    i = 0
    while i < len(units):
        u = units[i]
        if 0xD800 <= u <= 0xDBFF:
            if i + 1 < len(units) and 0xDC00 <= units[i+1] <= 0xDFFF:
                vu += 2; i += 2; continue
            break
        if 0xDC00 <= u <= 0xDFFF:
            break
        vu += 1; i += 1
    if vu < 2:
        continue
    if best is None or vu > best[0]:
        best = (vu, start)
print("best (valid_units, start):", best)
print("prefix tail:", repr(d[:best[1]].decode("utf-8", errors="replace")[-50:]))
units = [int.from_bytes(d[best[1]+i:best[1]+i+2], "little") for i in range(0, best[0]*2, 2)]
s = "".join(chr(u) for u in units)
print("decoded tail repr:", repr(s[:260]))
