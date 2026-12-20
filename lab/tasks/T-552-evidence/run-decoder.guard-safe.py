"""Contained cargo test runner for the recorded raw fixture; TEMP/CARGO_TARGET_DIR in own temp."""
import os
from pathlib import Path
import subprocess

e = Path(__file__).parent
env = os.environ.copy()
env['RUSTUP_TOOLCHAIN'] = 'stable-x86_64-pc-windows-gnu'
target = r'C:\111\herness-ui-rs\target-t552-ui'
run = Path(target) / 'ui-test-tmp'
run.mkdir(parents=True, exist_ok=True)
env['CARGO_TARGET_DIR'] = target
env['TEMP'] = str(run)
env['TMP'] = str(run)
log = e / 'lib-final.log'
err = e / 'lib-final.err'
with log.open('wb') as out, err.open('wb') as bad:
    r = subprocess.run([r'C:\Users\Admin\.cargo\bin\cargo.exe', 'test', '--lib', 't549_decode_output_bytes_tests', '--', '--nocapture'], cwd=r'C:\111\herness-ui-rs', env=env, stdout=out, stderr=bad, timeout=50)
print('cargo_test_rc', r.returncode)
print(log.read_text(encoding='utf-8', errors='replace')[-2500:])
if r.returncode != 0:
    print(err.read_text(encoding='utf-8', errors='replace')[-8500:])
raise SystemExit(r.returncode)
