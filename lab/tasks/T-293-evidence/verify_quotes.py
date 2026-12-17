"""T-293 independent quote/line verification for holdout U07/U11 against T-292 frozen snapshot."""
import json
from pathlib import Path
ROOT = Path(r"C:\111\herness")
EV = Path(__file__).resolve().parent
EV.mkdir(parents=True, exist_ok=True)
checks = []

def norm(s):
    return " ".join(s.replace("**", "").split())

def lines(p):
    return (ROOT / p).read_text(encoding="utf-8").splitlines()

def check(label, rel, lineno, quote):
    arr = lines(rel)
    line = arr[lineno - 1] if 0 < lineno <= len(arr) else ""
    parts = [x.strip() for x in quote.split("…") if x.strip()]
    ok = bool(parts) and all(norm(p) in norm(line) for p in parts)
    checks.append({"id": label, "ok": ok, "line": lineno, "source_line": line[:240], "quote_parts": parts})
    print(label, ok, "line", lineno, "source", line[:120])

# U07 — PARTS-VECDHT-R3-R4.md
check("U07 PARTS:171", "docs/PARTS-VECDHT-R3-R4.md", 171, "G3 | … | **PASS** (37/37; loopback)")
check("U07 PARTS:169", "docs/PARTS-VECDHT-R3-R4.md", 169, "G1 | release tag + опубликованный binary + CI на теге | **не закрыт** (owner action)")
check("U07 PARTS:170", "docs/PARTS-VECDHT-R3-R4.md", 170, "G2 | two-host сценарий выполнен и приложен | **не закрыт** (только one-host dry-run)")
check("U07 PARTS:195", "docs/PARTS-VECDHT-R3-R4.md", 195, "R4.1 — loopback-пилот (после T-142/T-143)")
check("U07 PARTS:215", "docs/PARTS-VECDHT-R3-R4.md", 215, "Production (не этап T-144): только после G1–G6")
# U11 — SELF-EXTENSION-MVP.md
check("U11 SELF:39", "docs/SELF-EXTENSION-MVP.md", 39, "T-109..116/127: манифест `herness.ui-module.v1`")
check("U11 SELF:40", "docs/SELF-EXTENSION-MVP.md", 40, "T-124: `herness.cell-spec.v1`, только `read/list/search`")
check("U11 SELF:41", "docs/SELF-EXTENSION-MVP.md", 41, "T-130: request → pending-очередь → owner CLI approve/deny")
check("U11 SELF:57", "docs/SELF-EXTENSION-MVP.md", 57, "**эта спецификация; не реализовано**")
check("U11 SELF:42", "docs/SELF-EXTENSION-MVP.md", 42, "**T-235 open (blocked)**: остаток recovery core")
check("U11 SELF:48", "docs/SELF-EXTENSION-MVP.md", 48, "нет WASM/UI-слотов/cell builder (T-226/T-227)")
(EV / "quote-check.json").write_text(json.dumps(checks, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print("all", all(x["ok"] for x in checks), "count", len(checks))
