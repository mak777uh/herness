p=r'C:\111\herness\core\task_dispatch.py'
s=open(p,encoding='utf-8').read()
old='''def _write_dispatch_file(path: Path, result: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = (json.dumps(result, ensure_ascii=False, indent=2) + "\\n").encode("utf-8")'''
assert s.count(old)==1
new='''def _write_dispatch_file(path: Path, result: dict) -> None:
    # T-439/T-438 integration: stamp dispatch projection with board source revision/sha256 and
    # consistency counts so check_projection() can reject stale/legacy unstamped projections.
    board_path = path.parent / "board.json"
    try:
        from core.dispatch_projection import SCHEMA, board_stamp
        stamp = board_stamp(board_path)
        board_data = json.loads(board_path.read_text(encoding="utf-8"))
        live_open = sum(1 for t in (board_data.get("tasks") or []) if t.get("status") == "open")
        remaining = sum(1 for t in (board_data.get("tasks") or []) if t.get("status") == "open")
        result = dict(result)
        result["schema"] = SCHEMA
        result["source"] = stamp
        result["open"] = live_open
        result["remaining_open"] = remaining
    except Exception:
        # stamping best-effort only when board is readable; never mask original dispatch data
        pass
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = (json.dumps(result, ensure_ascii=False, indent=2) + "\\n").encode("utf-8")'''
s=s.replace(old,new)
open(p,'w',encoding='utf-8',newline='\n').write(s)
print('patched')
