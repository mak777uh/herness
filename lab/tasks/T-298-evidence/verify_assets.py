"""T-298: verify RC asset hashes, zip composition and runtime/UI versions."""
from __future__ import annotations
import hashlib, json, re, subprocess, zipfile
from pathlib import Path
ROOT = Path(r"C:\111\herness")
OUT = Path(r"C:\111\herness-lab\release\out\full-0.2.2")
EV = Path(__file__).resolve().parent
sha = lambda b: hashlib.sha256(b).hexdigest()
h = lambda p: sha(Path(p).read_bytes())
lines = (OUT / "SHA256SUMS.txt").read_text(encoding="ascii").splitlines()
sums = {}
for line in lines:
    if line.strip():
        d, name = line.split("  ", 1)
        sums[name.strip()] = d.strip()
assets = sorted(p.name for p in OUT.iterdir() if p.is_file())
checks = []
def ck(name, ok, detail=""):
    checks.append({"name": name, "ok": bool(ok), "detail": detail})
    print(("[ok] " if ok else "[FAIL] ") + name + (f" :: {detail}" if detail and not ok else ""))
ck("SHA256SUMS has 5 expected assets", set(sums) == {"herness-v0.2.2-windows-x64.zip","install.ps1","BUILD_INFO.txt","herness-ui.exe","herness-cli.exe"}, str(sums))
for name, d in sums.items():
    ck(f"SHA256 {name}", (OUT / name).exists() and h(OUT / name) == d, f"want {d}")
zip_path = OUT / "herness-v0.2.2-windows-x64.zip"
with zipfile.ZipFile(zip_path) as z:
    names = z.namelist()
    files = [n for n in names if not n.endswith("/")]
    bad = [n for n in names if re.search(r"(^|/)(\.git|intake|logs|home|work|__pycache__)(/|$)", n) or re.search(r"\.(key|pem|pfx|pyc)$", n) or (re.search(r"(^|/)runs/(?!dump(/|$))", n) and not n.endswith("/runs/"))]
    ck("zip entry count is 8591", len(names) == 8591, str(len(names)))
    ck("zip no forbidden entries (incl runs/accept, pycache, intake, secrets)", not bad, str(bad[:10]))
    ck("zip has no acc.img.lkg", not any(n.endswith("acc.img.lkg") for n in names))
    ck("zip contains runtime + UI + install", {"install.ps1", "herness/bin/room_ui.py", "herness/bin/telemetry.py", "herness/bin/build_room.py", "herness-ui/herness-ui.exe", "herness-ui/herness-cli.exe", "herness/core-rs/acc.img"}.issubset(set(names)))
    for rel, rev in (("herness/bin/room_ui.py", "d3220c8c"), ("herness/bin/telemetry.py", "d3220c8c"), ("herness/bin/answer_finalization.py", "d3220c8c")):
        git_blob = subprocess.check_output(["git", "-C", str(ROOT), "show", f"{rev}:{rel.split('/',1)[1]}"])
        ck(f"zip {rel} matches runtime {rev}", z.read(rel) == git_blob)
info = (OUT / "BUILD_INFO.txt").read_text(encoding="utf-8")
ck("BUILD_INFO runtime commit full d3220c8c and CI 50103232687", "runtime_commit: d3220c8c5f80e4a46473201544d650ede49f6f0f" in info and "runtime_ci: 50103232687 (gates) success" in info)
ck("BUILD_INFO UI release ui-v0.2.6 and commit 0a38879", "ui_release: ui-v0.2.6" in info and "ui_commit: 0a38879234d5a839e594c039301c85b379869df1" in info)
ck("UI exe/cli SHA equal ui-v0.2.6 released assets", sums["herness-ui.exe"] == "ec6705e0d4ac1d03199c4986267aff17a16509df28d557813a6413a4a01777ea" and sums["herness-cli.exe"] == "98f3d90302dd200479b773aef42f46e97a914c35653bf978f1f726a46356fc65")
notes = (OUT / "notes.md").read_text(encoding="utf-8")
for needle in ("M1", "НЕ объявляется PASS", "T-286", "НЕ развёрнут", "E-0212", "v2", "НЕ unseen holdout", "BUG-007", "BUG-009", "не проверялся", "dry-run", "d3220c8c", "ui-v0.2.6", "50103232687"):
    ck("notes contains " + needle, needle in notes)
ck("notes no unresolved HTML placeholder", "<!--" not in notes)
failed = sum(1 for c in checks if not c["ok"])
result = {"passed": len(checks)-failed, "total": len(checks), "failed": failed, "assets": {n: {"sha256": sums.get(n), "size": (OUT/n).stat().st_size if (OUT/n).exists() else None} for n in sorted(sums)}, "zip_entries": len(names), "checks": checks}
(EV / "assets-verify.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
(EV / "assets-verify.txt").write_text("\n".join(("[ok] " if c["ok"] else "[FAIL] ")+c["name"] for c in checks)+f"\nT-298 assets: {len(checks)-failed}/{len(checks)} ok\n", encoding="utf-8")
print(f"T-298 assets: {len(checks)-failed}/{len(checks)} ok; failed={failed}")
raise SystemExit(0 if failed == 0 else 1)
