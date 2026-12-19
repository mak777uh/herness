"""Targeted repair of triad/variants.py after first real run (T-430).

- initialize sim_lat before the negative branch in web variants (so NC-NO-WEB works);
- sandbox hygiene: pre-import allowlisted modules, sanitize newline/CR, drop the
  redundant audit 'import' branch (the restricted __import__ + AST already enforce
  the allowlist and a frozen importlib may open .pyc during import).
- export FILE_VARIANTS and make the allowlisted-subprocess child runnable with -I
  from a temp driver file (no relative imports in the child, no __main__ tricks).
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

p = Path(sys.argv[1])
s = p.read_text(encoding="utf-8")
orig = s

# --- 1) sim_lat init -------------------------------------------------------
for fn in ("w_direct_http_extract", "w_snippet_aggregation", "w_injection_rank_extract", "w_decompose_rank"):
    m = re.search(r"def %s\(.*?\n    res = VariantResult\(total=1\)\n    attempts: list\[dict\] = \[\]\n    t0 = time\.perf_counter\(\)\n" % fn, s)
    if m and "sim_lat = 0.0\n" not in s[m.end(): m.end() + 150]:
        s = s[: m.end()] + "    sim_lat = 0.0\n" + s[m.end():]

# --- 2) audit hook: drop 'import' branch (restricted __import__ handles it) ---
if '    if event in ("import",):' in s:
    i = s.index('    if event in ("import",):')
    j = s.index('    if event == "open":', i)
    s = s[:i] + s[j:]

# --- 3) pre-import allowlisted modules outside the armed window ------------
marker = "_SANDBOX_ARMED = {\"on\": False}\n_AUDIT_HANDLE: dict = {}\n"
if marker in s and "_SANDBOX_PREIMPORT" not in s:
    s = s.replace(marker, marker + "\n_SANDBOX_PREIMPORT = (\"math\", \"statistics\", \"json\", \"re\", \"itertools\", \"functools\", \"collections\",\n                     \"decimal\", \"fractions\", \"string\", \"datetime\", \"hashlib\", \"heapq\", \"bisect\", \"random\",\n                     \"operator\", \"typing\", \"dataclasses\", \"enum\", \"abc\")\n\n\ndef _preimport_allowlisted() -> None:\n    for name in _SANDBOX_PREIMPORT:\n        try:\n            __import__(name)\n        except Exception:\n            pass\n", 1)

# --- 4) code normalization ---------------------------------------------------
s = s.replace('    code = code.replace("\\r\\n", "\\n")\n    bad = _static_check(code)', '    code = code.replace("\\r\\n", "\\n").replace("\\r", "\\n")\n    bad = _static_check(code)')

# --- 5) allowlisted subprocess via driver file -------------------------------
old_child_fn = re.search(r"def _allowlisted_subprocess_python\(code: str, timeout_ms: int\) -> tuple\[bool, str, str\]:\n.*?\n\n\n", s, re.S)
if not old_child_fn:
    raise SystemExit("allowlisted subprocess fn not found")
new_child = '''_CHILD_MAIN = """import sys
src = sys.stdin.read().replace("\\\\r\\\\n", "\\\\n").replace("\\\\r", "\\\\n")
g = {"__name__": "__main__"}
try:
    exec(compile(src, "<allowlisted>", "exec"), g, g)
except SystemExit as e:
    raise
except BaseException as e:
    print(type(e).__name__ + ": " + str(e), file=sys.stderr)
    sys.exit(2)
"""


def _allowlisted_subprocess_python(code: str, timeout_ms: int, cwd: str | None = None) -> tuple[bool, str, str]:
    """First-principles C4: run code in a Python child process started as
    [python, -I, -B, driver.py] (isolated mode ignores PYTHONPATH/user site; no shell;
    code arrives via stdin).  The driver is a 8-line temp file outside the package.
    NOT an OS sandbox: the child inherits full OS rights of the user."""
    import tempfile as _tf
    code = code.replace("\\r\\n", "\\n").replace("\\r", "\\n")
    fd, drv = None, None
    try:
        fd, drv = _tf.mkstemp(prefix="triad-child-", suffix=".py")
        import os as _os
        with _os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(_CHILD_MAIN)
        fd = None
        p = subprocess.Popen([sys.executable, "-I", "-B", drv], stdin=subprocess.PIPE,
                             stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8", cwd=cwd)
        try:
            out, err = p.communicate(code, timeout=timeout_ms / 1000.0)
            return p.returncode == 0, out, (err or "")
        except subprocess.TimeoutExpired:
            p.kill()
            p.communicate()
            return False, "", "ALLOWLIST_TIMEOUT"
    finally:
        if drv:
            try:
                Path(drv).unlink()
            except OSError:
                pass


'''
s = s[: old_child_fn.start()] + new_child + s[old_child_fn.end():]

# in subprocess_workbench hostile branch use the same driver (so the hostile code really runs)
old = '''                p = subprocess.Popen([sys.executable, "-I", "-B", str(Path(__file__).resolve())], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8", cwd=str(scratch))
                try:
                    out, err = p.communicate(timeout=budget["max_wall_ms"] / 1000.0)
                except subprocess.TimeoutExpired:
                    p.kill(); out, err = p.communicate()
'''
new = '''                ok_h, out_h, err_h = _allowlisted_subprocess_python(code, budget["max_wall_ms"], cwd=str(scratch))
                out, err = out_h, err_h
'''
if old in s:
    s = s.replace(old, new)
# drop the __main__ block (driver is independent now)
m_main = re.search(r'\n\nif __name__ == "__main__":  # pragma: no cover - used only by the allowlisted-subprocess alternative\n    raise SystemExit\(_allowlisted_child_script_main\(\)\)\n', s)
if m_main:
    s = s[: m_main.start()] + "\n" + s[m_main.end():]

# --- 6) FILE_VARIANTS export ------------------------------------------------
if "FILE_VARIANTS = {" not in s:
    s = s.replace("def _fresh_ws(fixture_root: Path, fx: dict) -> Path:", 'FILE_VARIANTS = {"full_rewrite": f_full_rewrite, "anchored_patch": f_anchored_patch, "diff_merge": f_diff_merge}\n\n\ndef _fresh_ws(fixture_root: Path, fx: dict) -> Path:')

# make fixture_file_call default avoid mutating closure var name; fine as is.

# --- 7) preimport hook in _run_sandboxed ------------------------------------
s = s.replace("    _install_audit()\n    out = io.StringIO()", "    _preimport_allowlisted()\n    _install_audit()\n    out = io.StringIO()", 1)

assert s != orig
p.write_text(s, encoding="utf-8")
print("patched", p, "delta chars", len(s) - len(orig))
for needle in ("sim_lat = 0.0\n    if negative", "FILE_VARIANTS = {", "_preimport_allowlisted()", "def _allowlisted_subprocess_python(code: str, timeout_ms: int, cwd"):
    print(needle[:40], "->", s.count(needle))
