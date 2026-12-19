import pathlib, tempfile, json, sys
sys.path.insert(0, r"C:\111\herness")
from core import workbench as wb

src = pathlib.Path(tempfile.mkdtemp())
(src / "test_x.py").write_text(
    "def add(a,b):\n    return a-b\nassert add(2,3) == 5, 'fail'\nprint('RAN')\n",
    encoding="utf-8")
ws = wb.snapshot(src)
print(type(ws), ws.root)
r = wb.run_tests(ws, ["python", "test_x.py"])
print(json.dumps({k: r.get(k) for k in ("ok", "returncode", "error", "stdout", "stderr")}, ensure_ascii=False))
wb.close_workspace(ws)
