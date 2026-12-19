import sys, tempfile, json, pathlib
sys.path.insert(0, r"C:\111\herness")
from devmode.registry import dispatch_dev
root = pathlib.Path(tempfile.mkdtemp())
src = root / "src"; src.mkdir()
(src / "test_fail.py").write_text("print('START')\nassert 2 + 2 == 5, 'boom'\nprint('END')\n", encoding="utf-8")
(src / "calc.py").write_text("X = 1\n", encoding="utf-8")
snap = json.loads(dispatch_dev(root, "code_workbench", {"action": "snapshot", "source": str(src)}, dev_mode=True).stdout)
ws_id = snap["ws_id"]; print(snap["files"])
o = dispatch_dev(root, "code_workbench", {"action": "run_tests", "ws_id": ws_id, "command": ["python", "test_fail.py"]}, dev_mode=True); print("exit", o.exit_code); t = json.loads(o.stderr)
print(t.get("stderr"))


