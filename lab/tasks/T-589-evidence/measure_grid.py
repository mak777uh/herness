import sys, json, time
sys.path.insert(0, r"C:\111\herness")
from core import agent_view_grid as g

fr = g.synthetic_ui_frame()
t = time.perf_counter()
doc = g.encode_grid(fr)
dt = time.perf_counter() - t
dec = g.decode_grid(doc)
raw = json.dumps(doc, separators=(",", ":"))
total = len(raw.encode("utf-8"))
print("colours:", len(set((c["r"], c["g"], c["b"]) for row in fr for c in row)))
print("bytes recorded:", doc["bytes"], "json len:", len(raw.encode("utf-8")), "json+bytes field:", total)
print("max_err:", g.max_color_error(fr, dec), "palette:", len(doc["palette"]), "edges:", dec["edge_count"], "ms:", round(dt * 1000, 1))
import zlib, struct
# tiny stdlib PNG writer for the comparison demo (no compression tricks, level 9)
def png_bytes(cells):
    rows = len(cells); cols = len(cells[0])
    raw = b"".join(b"\x00" + b"".join(bytes((c["r"], c["g"], c["b"])) for c in row) for row in cells)
    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xffffffff)
    ihdr = struct.pack(">IIBBBBB", cols, rows, 8, 2, 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b"")
print("png bytes:", len(png_bytes(fr)))
