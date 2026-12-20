d = open(r"C:\111\herness-ui-rs\tests\room-t552-child.stdout.bin", "rb").read()
n = len(d)

def score_tail(start, units):
    # printable share among non-control chars, and penalties for CJK garbage / controls
    s = "".join(chr(u) for u in units)
    bad_ctrl = sum(1 for u in units if u < 0x20 and u not in (0x0d, 0x0a, 0x09) and u not in (0x0a0d, 0x0d00))
    cjk = sum(1 for u in units if (0x3000 <= u <= 0x9fff) or (0xac00 <= u <= 0xd7af) or (0xe000 <= u <= 0xf8ff))
    good = sum(1 for u in units if u in (0x0a0d, 0x0d00, 0x0d, 0x0a, 0x09, 0x20) or 0x21 <= u <= 0x250 or 0x400 <= u <= 0x4ff)
    return good, bad_ctrl, cjk, s

res = []
for start in range(0, n - 4 + 1):
    tail = d[start:]
    if len(tail) % 2: continue
    units = [int.from_bytes(tail[i:i+2], "little") for i in range(0, len(tail), 2)]
    # valid units from start (surrogates allowed as pairs)
    vu = 0; i = 0
    while i < len(units):
        u = units[i]
        if 0xD800 <= u <= 0xDBFF:
            if i+1 < len(units) and 0xDC00 <= units[i+1] <= 0xDFFF: vu += 2; i += 2; continue
            break
        if 0xDC00 <= u <= 0xDFFF: break
        vu += 1; i += 1
    if vu < 2: continue
    good, bad, cjk, s = score_tail(start, units[:vu])
    ratio = good / vu
    res.append((round(ratio, 4), -vu, start, good, bad, cjk, s[:70]))
res.sort(reverse=True)
for r in res[:10]:
    print(r[0], "len", -r[1], "start", r[2], "good", r[3], "bad", r[4], "cjk", r[5], repr(r[6]))
