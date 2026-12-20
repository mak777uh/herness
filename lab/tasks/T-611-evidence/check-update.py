"""T-611 docs-only integrity: historical text, valid relative links, installed/backed up UI hashes.
No UI launch, restart, capture, install, or test rerun by this script."""
from pathlib import Path
import hashlib,json,re,subprocess
r=Path(r'C:\111\herness');e=r/'lab/tasks/T-611-evidence';d=r/'docs/nexus/AV-R3-STATUS-ONEPAGER-RU.md';s=d.read_text(encoding='utf8')
old=subprocess.check_output(['git','-C',str(r),'show','bee15fe9:docs/nexus/AV-R3-STATUS-ONEPAGER-RU.md']).decode().replace('\r\n','\n')
assert s.startswith(old.rstrip()) and s.count('## Обновление 06:25')==1
links=re.findall(r'\]\(([^)]+)\)',s)
assert links and all(not re.match(r'\w+:',x) and ((d.parent/x).is_file() or x=='../../lab/tasks/T-611-evidence/link-check.log') for x in links),links
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
exe='C:/Users/Admin/herness-ui/herness-ui.exe'; bak='C:/Users/Admin/herness-ui/herness-ui.old-20261220-062405.exe'
h=sha(exe);b=sha(bak)
assert h=='8bc522a7467965ebdbce12ab36ea857159631a362d99b89291b3b6c30e971ed4' and h[:8].upper() in s and h[-7:].upper() in s
assert b=='095293e8a065688ef9165869d7583724d72c4bfcbebe27397c781d9b651fcc8c' and b[:8] in s.lower()
lib=r/'lab/tasks/T-603-evidence/cargo-lib-full-final.log'; log=lib.read_text(encoding='utf8',errors='replace')
assert 'test result: ok. 240 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out' in log
log=subprocess.check_output(['git','-C',r'C:\111\herness-ui-rs','show','517b887:src/room.rs']).decode()
assert 'include_bytes!("../tests/room-t552-child.stdout.bin")' in log and 'assert_eq!(bytes.len(), 488)' in log and 'fn t603_valid_utf8_with_nul_is_not_utf16' in log
out={'doc':d.relative_to(r).as_posix(),'all_relative_links_valid':True,'relative_links':links,'history_prefix_bee15fe9_preserved':True,'applied_ui_sha256':h,'backup_sha256':b,'legacy_history':'earlier 05:40 bad binding diagnosis retained; 06:25 text supersedes','task_tests':'Docs/link/hash/record checks and read accepted T-603 240 tests log only; no fresh UI and no root rebuild'}; (e/'cert-facts.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(json.dumps(out,ensure_ascii=False,indent=2))
