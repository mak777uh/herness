import json
from pathlib import Path
p=Path(r'C:\111\herness\lab\kernel_profile.json')
d=json.loads(p.read_text(encoding='utf-8'))
for row in d['syscalls']:
    if row['name']=='close':
        row['call_sites']=[{'loc':f'sandbox.rs:{n}','token':'libc::close('} for n in (105,131,143)]
    elif row['name']=='prctl':
        row['call_sites']=[{'loc':f'sandbox.rs:{n}','token':'libc::prctl('} for n in (80,83)]
    elif row['name']=='socket':
        row['call_sites']=[{'loc':f'sandbox.rs:{n}','token':tok} for n,tok in ((54,'libc::SYS_socket'),(103,'libc::socket('),(129,'libc::socket('),(141,'libc::socket('),(205,'libc::SYS_socket'),(236,'libc::SYS_socket'))]
        row['note']='sandbox.rs:54 — константа allowlist-фильтра; 103/129/141 — пробы; 205/236 — BPF unit test; TCP не фильтром, а Landlock-правилами'
d['socket_filter']['sources']=['sandbox.rs:54']
d['socket_filter']['rule']='seccomp-BPF allowlist: AF_UNIX любой тип -> ALLOW; AF_INET/AF_INET6 SOCK_STREAM с маской -> ALLOW; иные family/type -> EACCES; намеренно закрывает UDP/raw/иные семейства'
p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('kernel_profile updated')
