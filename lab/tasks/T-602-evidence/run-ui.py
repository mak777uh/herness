"""T-602 full GNU UI release lib test; no UI deployment itself."""
from pathlib import Path
import hashlib,os,subprocess,sys,re
r=Path(r'C:\111\herness-ui-rs'); ev=Path(r'C:\111\herness\lab\tasks\T-602-evidence')
gcc=r'C:\Users\Admin\AppData\Local\Microsoft\WinGet\Packages\BrechtSanders.WinLibs.POSIX.UCRT_Microsoft.Winget.Source_8wekyb3d8bbwe\mingw64\bin'
env=os.environ.copy(); env['PATH']=r'C:\Users\Admin\.cargo\bin;'+gcc+';'+env.get('PATH',''); env['CARGO_TARGET_DIR']=str(r/'target-t435')
temp=(ev/'temp30602').resolve(); temp.mkdir(exist_ok=True);env['TEMP']=str(temp);env['TMP']=str(temp);env['RUSTUP_TOOLCHAIN']='stable-x86_64-pc-windows-gnu'
for rel in ('src/room.rs','tests/room-t552-child.stdout.bin'):
 p=r/rel;assert p.is_file(),rel;print(rel,len(p.read_bytes()),hashlib.sha256(p.read_bytes()).hexdigest())
head=subprocess.check_output(['git','-C',str(r),'rev-parse','HEAD']).decode().strip();print('HEAD',head)
work=subprocess.check_output(['git','-C',str(r),'status','--short']).decode('utf8');print(work[:2000]);(ev/'git-status-before.txt').write_text(work,encoding='utf8')
cmd=[r'C:\Users\Admin\.cargo\bin\cargo.exe','+stable-x86_64-pc-windows-gnu','test','--release','--lib']
p=subprocess.run(cmd,env=env,cwd=r,capture_output=True,timeout=150)
(ev/'cargo-test-release-lib.out.log').write_bytes(p.stdout);(ev/'cargo-test-release-lib.err.log').write_bytes(p.stderr)
print('cargo test rc',p.returncode)
text=p.stdout.decode('utf8',errors='replace').splitlines()+p.stderr.decode('utf8',errors='replace').splitlines()
print('\n'.join([line for line in text if re.search(r'^test result:|^error|^failures:|^    [a-z_:]+$',line)][-40:]))
print('error detail',p.stderr.decode('utf8',errors='replace')[-500:])
raise SystemExit(p.returncode)
