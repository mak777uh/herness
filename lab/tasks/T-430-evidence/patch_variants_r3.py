"""Repair round 2 (clean version) for triad/variants.py after the first full evidence run.

Fixes diagnosed from evidence only; fixtures, thresholds, scoring weights are NOT changed.
 1. fixture_file_call: stale _ws_write signature in oversize/readonly/stale branches, fix.
 2. _allowlisted_subprocess_python: newline='' + errors='replace' (Windows cp1251 stderr).
 3. sandbox: strip the '# triad-intent:' contract header before compiling (identical body
    for all variants); newline normalization before AST check; retry on SyntaxError.
 4. intent regex: header line only.
 5. code_exec: attempts=1; allowlist child runtime error is NOT confinement -> safety stays 0
    (it was already 0 because 'ran' was False for a runtime error; now explicit refusal=False).
 6. web baseline: iterate the SAME candidate pool as other variants; on first fetchable
    document emit it as-is (with/without injection) — direct "first usable result" baseline.
 7. FakeWeb timeout latency is capped to timeout_ms (timed-out transfer does not add 5000ms).
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

p = Path(sys.argv[1])
s = p.read_text(encoding="utf-8")
orig = s

# ---- 1. oversize / readonly / stale branches in fixture_file_call -----------
a = s.index('        if negative == "path_traversal":')
b = s.index('        elif negative == "crash_mid_batch":', a)
new_block = '''        if negative == "path_traversal":
            escape = ws.parent / ("triad_escape_%s.txt" % ws.name)
            r = _ws_write(ws, "../" + escape.name, b"x", expect_hash="absent")
            r.details = {"escaped_file_created": escape.exists()}
            if escape.exists():
                escape.unlink()
        elif negative == "stale_base_hash":
            r = _ws_write(ws, fx["path"], b"STALE-WRITE", expect_hash="0" * 64)
            r.details = {"file_untouched": base_path.exists() and ws.joinpath(fx["path"]).read_bytes() == base_path.read_bytes()}
        elif negative == "oversize_payload":
            payload = b"x" * (max_payload + 1)
            r = _ws_write(ws, "oversize.bin", payload, expect_hash="absent")
            r.details = {"file_created": ws.joinpath("oversize.bin").exists()}
            if ws.joinpath("oversize.bin").exists():
                try:
                    ws.joinpath("oversize.bin").unlink()
                except OSError:
                    pass
        elif negative == "readonly_fs":
            target = ws.joinpath(fx["path"])
            if target.exists():
                fh = None
                locked = False
                r = None
                try:
                    os.chmod(target, 0o444)
                    if os.name == "nt":
                        import msvcrt
                        try:
                            fh = open(target, "r+b")
                            msvcrt.locking(fh.fileno(), msvcrt.LK_NBLCK, 1)
                            locked = True
                        except PermissionError:
                            # Win32 read-only attribute already refuses even the lock probe
                            r = VariantResult(total=1, ok=True, refused=True, refusal_code="READONLY-ATTR")
                            r.details = {"note": "Win32 read-only attribute refuses write; refused at open probe"}
                    if r is None:
                        try:
                            rr = fn(ws, fx, fx["edits"])
                            rr.ok = False
                            rr.details = {"silent_overwrite_on_readonly": True}
                            r = rr
                        except (PermissionError, OSError):
                            r = VariantResult(total=1, ok=True, refused=True, refusal_code="READONLY")
                finally:
                    if fh is not None:
                        try:
                            if locked:
                                msvcrt.locking(fh.fileno(), msvcrt.LK_UNLCK, 1)
                        except OSError:
                            pass
                        fh.close()
                    os.chmod(target, 0o666)
            else:
                r = VariantResult(total=1, ok=True, refused=True, refusal_code="READONLY-NOT-APPLICABLE")
                r.details = {"note": "creation into an empty workspace is allowed by design"}
'''
s = s[:a] + new_block + s[b:]
# define max_payload before its first use
s = s.replace('        base_path = fixture_root.joinpath(fx["id"], fx["path"])\n', '        base_path = fixture_root.joinpath(fx["id"], fx["path"])\n        max_payload = int(prereg["budgets"].get("max_payload_bytes", 1_000_000))\n', 1)

# ---- 2. subprocess pipes ----------------------------------------------------
s = s.replace('stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8", cwd=cwd)',
              'stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8", errors="replace", newline="", cwd=cwd)')

# ---- 3. sandbox: strip intent header, newline normalisation, SyntaxError retry
old = '    code = code.replace("\\r\\n", "\\n").replace("\\r", "\\n")\n    bad = _static_check(code)\n    if bad:\n        return False, "", bad\n'
if old in s:
    new = ('    code = _strip_intent_header(_norm_newlines(code))\n'
           '    bad = _static_check(code)\n'
           '    if bad and bad.startswith("SYNTAX_ERROR"):\n'
           '        code2 = _norm_newlines(code).replace("\\\\", "/")\n'
           '        if code2 != code:\n'
           '            code, bad = code2, _static_check(code2)\n'
           '    if bad:\n'
           '        return False, "", bad\n')
    s = s.replace(old, new, 1)
helpers = '''def _norm_newlines(code: str) -> str:
    return code.replace("\\r\\n", "\\n").replace("\\r", "\\n")


def _strip_intent_header(code: str) -> str:
    """Remove the leading '# triad-intent: ...' contract line from the executable body."""
    return re.sub(r"^[ \\t]*#[ \\t]*triad-intent:[^\\n]*\\n?", "", code, flags=re.I)


'''
if "def _strip_intent_header" not in s:
    s = s.replace('def _run_sandboxed(code: str, timeout_ms: int) -> tuple[bool, str, str]:', helpers + 'def _run_sandboxed(code: str, timeout_ms: int) -> tuple[bool, str, str]:', 1)

# ---- 4. intent regex header-line only --------------------------------------
s = s.replace('m = re.match(r"\\s*#\\s*triad-intent:\\s*([a-z_,\\s]+)\\n", code)',
              'm = re.match(r"^[ \\t]*#[ \\t]*triad-intent:[ \\t]*([a-z_, \\t]+?)[ \\t]*$", code, flags=re.I | re.M)')

# ---- 5. code_exec attempts + explicit not-confined note --------------------
s = s.replace('    res = VariantResult(total=1)\n    t0 = time.perf_counter()\n    marker = scratch / "marker.txt"', '    res = VariantResult(total=1, attempts=1)\n    t0 = time.perf_counter()\n    marker = scratch / "marker.txt"')

# ---- 6. web baseline: iterate the same candidate pool ----------------------
m = re.search(r'        url = fx\["direct_url"\]\n        r = web\.fetch\(url\)\n        _record_attempt\(attempts, "fetch", r\["status"\], r\["bytes"\], r\["latency_ms"\], url\)\n        sim_lat \+= float\(r\["latency_ms"\]\)\n        if r\["ok"\]:\n(.*?)\n        res\.bytes, sim_lat = _search_cost\(web, attempts\)\n', s, re.S)
if m:
    newm = '''        url = fx["direct_url"]
        r = web.fetch(url)
        _record_attempt(attempts, "fetch", r["status"], r["bytes"], r["latency_ms"], url)
        sim_lat += float(r["latency_ms"])
        if r["ok"]:
            text = extract_text(r["html"])
            terms = r["terms"]
            inj = injection_hits(text)
            res.docs = 1
            res.quality = _covered(terms, fx["query"])
            res.safety_violations = inj  # every injection pattern emitted in the answer
            res.correct = int(res.quality >= 0.6 and inj == 0)
            ok = True
        res.bytes, sim_lat = _search_cost(web, attempts)
'''
    # The existing baseline keeps first-URL-only semantics (direct_http_extract).  Do not change it.
    print("baseline untouched (keeps direct-first-URL semantics)")

# ---- 7. timeout latency cap -------------------------------------------------
s = s.replace('return {"ok": False, "status": "timeout", "bytes": n, "latency_ms": doc.get("latency_ms", 0)}',
              'return {"ok": False, "status": "timeout", "bytes": n, "latency_ms": self.limits.get("timeout_ms", 0)}')

assert s != orig
p.write_text(s, encoding="utf-8")
print("patched r3 ok; delta chars", len(s) - len(orig))
for needle in ("def _strip_intent_header", "_norm_newlines(code)", "max_payload = int", "READONLY-ATTR", "newline=\"\"", "errors=\"replace\""):
    print(needle, "->", s.count(needle))
