p=r'C:\111\herness\bin\build_room.py'
s=open(p,encoding='utf-8').read()
def rep(old,new,cnt=1):
    global s
    assert s.count(old)==cnt,(old[:70],s.count(old))
    s=s.replace(old,new)
# 1) stamp_fresh: derive all inputs from manifest copy + verify + image itself (CLAIMS/NOT-CLAIMED/lab/failures/runs/dump/history/gitlog included)
old='''    newest = None
    for source in ("core-rs/acc.img", "README.md", "lab/room.json", "docs"):
        path = ROOT / source'''
assert s.count(old)==1
new='''    newest = None
    # T-420 (F-16/F-17): stamp must cover ALL manifest inputs (copy sources, verify sources, image + manifest),
    # not a hardcoded short list — CLAIMS.md, NOT-CLAIMED.md, lab/failures, runs/dump, history/gitlog.txt included.
    try:
        manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
        sources = set(("core-rs/acc.img", "lab/room.json"))
        sources.update((manifest.get("copy") or {}).keys())
        sources.update(manifest.get("verify") or [])
    except Exception:
        sources = {"core-rs/acc.img", "lab/room.json", "README.md", "docs", "CLAIMS.md", "NOT-CLAIMED.md", "lab/failures", "runs/dump", "history/gitlog.txt"}
    for source in sorted(sources):
        path = ROOT / source
        if not path.exists():
            # missing manifest input means stamp cannot be fresh (fail-closed)
            return False'''
s=s.replace(old,new)

# 2) check(): reject unexpected extra files in image; safe normalized path; include copy sources in verify implicitly
old='''    image_hashes: dict[str, str] = {}
    for line in hashes_part.splitlines():
        line = line.strip()
        if not line or "  " not in line:
            continue
        digest, path = line.split("  ", 1)
        image_hashes[path.strip().lstrip("./")] = digest'''
assert s.count(old)==1
new='''    image_hashes: dict[str, str] = {}
    for line in hashes_part.splitlines():
        line = line.strip()
        if not line or "  " not in line:
            continue
        digest, path = line.split("  ", 1)
        # T-420 (F-21): canonical relative path — not lstrip("./") which corrupts ".env" -> "env" and "../"
        rel = path.strip().replace("\\\\", "/")
        while rel.startswith("./"):
            rel = rel[2:]
        image_hashes[rel] = digest'''
s=s.replace(old,new)
# after computing expected pairs per manifest copy: collect expected image paths and reject extras
old2='''    print(f"файлов в образе: {len(inside)}, хешей снято: {len(image_hashes)}")
    for source, destination in manifest["copy"].items():'''
assert s.count(old2)==1
new2='''    print(f"файлов в образе: {len(inside)}, хешей снято: {len(image_hashes)}")
    expected_image_paths: set[str] = set()
    for source, destination in manifest["copy"].items():'''
s=s.replace(old2,new2)
# inside pair loop, record expected paths
old3='''        for image_path, host_path in pairs:
            if image_path not in image_hashes:'''
assert s.count(old3)==1
new3='''        for image_path, host_path in pairs:
            expected_image_paths.add(image_path)
            if image_path not in image_hashes:'''
s=s.replace(old3,new3)
# after copy loop before if problems: add unexpected check
old4='''    if problems:
        print("ПРОБЛЕМЫ:")'''
assert s.count(old4)==1
new4='''    # T-420 (F-25): unexpected extra files in image that are not in the manifest copy list are rejected
    # (stale/unlisted files in the room must not silently pass the check).
    unexpected = sorted(p for p in image_hashes.keys() if p not in expected_image_paths)
    for extra in unexpected:
        problems.append(f"в образе лишний файл вне манифеста: {extra}")

    if problems:
        print("ПРОБЛЕМЫ:")'''
s=s.replace(old4,new4)
open(p,'w',encoding='utf-8',newline='\n').write(s)
print('patched')
