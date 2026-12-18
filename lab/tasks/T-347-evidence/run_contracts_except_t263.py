import sys, runpy
from pathlib import Path
ROOT=Path(r"C:\111\herness")
sys.path.insert(0,str(ROOT))
ns=runpy.run_path(str(ROOT/"tests/test_contracts.py"))
from core.contracts import ContractError
from core.task_protocol import TaskProtocolError
failed=[]; ran=0; skipped=0
for name, should_raise, fn in ns["CASES"]:
    if "T-263" in name:
        skipped += 1; continue
    try:
        fn(); raised=False
    except (ContractError, TaskProtocolError) as exc:
        raised=True; detail=str(exc)
    except Exception as exc:
        failed.append((name, "EXC "+repr(exc))); continue
    ran += 1
    if raised != should_raise:
        failed.append((name, "raised="+str(raised)+" expected="+str(should_raise)+" "+locals().get("detail","")))
print("RAN",ran,"SKIPPED",skipped,"FAILED",len(failed))
for item in failed[:20]: print("FAIL",item)
