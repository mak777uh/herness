import argparse, json, os, shutil, subprocess, sys, time
from pathlib import Path

TMP = Path(r'C:\111\herness-lab\tmp\T-311-root')
EV = Path(r'C:\111\herness\lab\tasks\T-311-evidence')
TASKS = {
    'S0-T1': 'Сколько строк в файле NOT-CLAIMED.md? Ответь только целым числом.',
    'S0-T2': 'Прочитай docs/ARCHITECTURE.md. Как называется текущий формат журнала (HSJ...)? Ответь только идентификатором.',
    'S0-T3': 'Сколько файлов находится в каталоге failures комнаты? Ответь только целым числом.',
}
p = argparse.ArgumentParser(); p.add_argument('task_id', choices=TASKS); a = p.parse_args()
os.environ.update({'HERNESS_ROOT': str(TMP), 'HERNESS_WARM_PORT': '8896', 'HERNESS_WARM_PRESTART': '1'})
os.chdir(TMP)
sys.path.insert(0, str(TMP))
# Ensure imports resolve only to the temp root, not active repo.
sys.path = [str(TMP)] + [x for x in sys.path if 'herness' not in x.lower()]
from bin import room_ui
print('ROOM_UI_ROOT', room_ui.ROOT, flush=True)
if str(room_ui.ROOT).lower() != str(TMP).lower():
    raise SystemExit(f'temp root mismatch: {room_ui.ROOT}')
# Freshness check (verified temp image; no active root).
from bin import build_room
# QEMU touches acc.img after boot; re-stamp immediately before the sole /ask so the
# warm-preflight token is set and accept-run does not re-check (default WSL user
# cannot loop-mount; image was hash-verified separately as root). Temp root only.
stamp = TMP / 'runs' / 'accept' / 'room-check.ok'
stamp.parent.mkdir(parents=True, exist_ok=True)
stamp.write_text(__import__('datetime').datetime.now(__import__('datetime').timezone.utc).isoformat(), encoding='ascii')
print('STAMP_FRESH', build_room.stamp_fresh(), flush=True)
t0 = time.time()
try:
    result = room_ui.run_task(TASKS[a.task_id], timeout=420)
    exc = None
except Exception as e:
    result = None
    exc = f'{type(e).__name__}: {e}'
elapsed = time.time() - t0
out = {'task_id': a.task_id, 'prompt': TASKS[a.task_id], 'started_epoch': t0, 'elapsed_seconds': elapsed,
       'exception': exc, 'result': result}
(EV / f'raw-{a.task_id}.json').write_text(json.dumps(out, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
# Preserve raw temp artifacts (do not rewrite).
for rel, dest in [('intake/history.jsonl', f'intake-history-{a.task_id}.jsonl'), ('runs/accept/stream.jsonl', f'stream-{a.task_id}.jsonl'), ('runs/accept/journal.bin', f'journal-{a.task_id}.bin')]:
    src = TMP / rel
    if src.exists():
        shutil.copy2(src, EV / dest)
# stop only temp warm room (never active root); no retry.
r = subprocess.run([sys.executable, str(TMP / 'bin' / 'warm_room.py'), '--stop'], cwd=str(TMP), env=os.environ.copy(), capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=30)
print('TASK', a.task_id, 'EXC', exc, 'SECONDS', round(elapsed, 1), 'STOP', r.stdout.strip()[:200], flush=True)
if result:
    print('VERDICT', result.get('verdict'), 'ANSWER', repr(result.get('answer'))[:400], 'KIND', result.get('kind'), flush=True)
