"""Read-only reproduction of T-602 decoder controls; compile only decode fn's logic into own temp."""
from pathlib import Path
import subprocess,hashlib
r=Path(r'C:\111\herness-ui-rs');ev=Path(__file__).parent; s=(r/'src/room.rs').read_text(encoding='utf8')
a=s.index('pub fn decode_output_bytes('); b=s.index('\n}\n',a)+2
fn=s[a:b]
assert 'first_nul' in fn and 'String::from_utf16' in fn
raw=Path(r'C:\111\herness\lab\tasks\T-552-evidence\child.stdout.bin').read_bytes()
print('real bytes',len(raw),'sha',hashlib.sha256(raw).hexdigest(),'byte45',hex(raw[45]))
# Compile the WIP function verbatim; no production file modified.
src=fn+'\n'+(ev/'probe-cases.rs').read_text(encoding='utf8').replace('T602_FIXTURE',(r/'tests/room-t552-child.stdout.bin').as_posix())
code=ev/'repro-decode.rs';code.write_text(src,encoding='utf8')
gcc=r'C:\Users\Admin\AppData\Local\Microsoft\WinGet\Packages\BrechtSanders.WinLibs.POSIX.UCRT_Microsoft.Winget.Source_8wekyb3d8bbwe\mingw64\bin'
import os
e=os.environ.copy();e['PATH']=r'C:\Users\Admin\.cargo\bin;'+gcc+';'+e['PATH'];e['RUSTUP_TOOLCHAIN']='stable-x86_64-pc-windows-gnu';e['TEMP']=str(ev);e['TMP']=str(ev)
x=subprocess.run([r'C:\Users\Admin\.cargo\bin\rustc.exe','--edition=2021',str(code),'-o',str(ev/'repro-decode.exe')],env=e,capture_output=True,text=True)
print('compile_rc',x.returncode,x.stderr[:1200])
if x.returncode==0:
 y=subprocess.run([str(ev/'repro-decode.exe')],env=e,capture_output=True,text=True,encoding='utf8'); print('run_rc',y.returncode);print(y.stdout);print(y.stderr)
 raise SystemExit(y.returncode)
raise SystemExit(x.returncode)
