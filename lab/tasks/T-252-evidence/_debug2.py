import sys, tempfile, json, pathlib
sys.path.insert(0, r"C:\111\herness")
from devmode.registry import dispatch_dev
root = pathlib.Path(tempfile.mkdtemp())
src = root / "src"; src.mkdir()
(src / "calc.py").write_text("def add(a, b):\n    return a + b\n", encoding="utf-8")
(src / "test_calc.py").write_text("def add(a, b):\n    return a + b\n\ndef test_add():\n    assert add(2, 3) == 5\n\ntest_add()\nprint('CALC_OK')\n", encoding="utf-8")
snap = json.loads(dispatch_dev(root, "code_workbench", {"action": "snapshot", "source": str(src)}, dev_mode=True).stdout)
h = snap["files"]["calc.py"]; ws_id = snap["ws_id"]
ap = json.loads(dispatch_dev(root, "code_workbench", {"action": "apply_patch", "ws_id": ws_id, "path": "calc.py", "base_hash": h, "old": "return a + b", "new": "return a - b"}, dev_mode=True).stdout)
print("apply", ap["ok"], ap.get("new_hash"))
print("disk:", (root/".herness-dev"/"wb"/"ws"/ws_id/"calc.py").read_text(encoding="utf-8"))
t = json.loads(dispatch_dev(root, "code_workbench", {"action": "run_tests", "ws_id": ws_id, "command": ["python", "test_calc.py"]}, dev_mode=True).stdout)
print(json.dumps(t, ensure_ascii=False)[:1200])
