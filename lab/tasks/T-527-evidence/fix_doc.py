p=r'C:\111\herness\docs\TRUST-BOUNDARY-MATRIX-20261220.md'
s=open(p,encoding='utf-8').read()
s=s.replace('`core/network_bridge.py` (R0), `core/egress` (Rust R1), tool map','`core/network_bridge.py` (R0), `core-rs/src/egress.rs` (Rust R1), tool map')
s=s.replace('`herness-ui-rs/src/app.rs`','`herness-ui-rs` (соседний репозиторий): `src/app.rs`')
s=s.replace('`herness-ui-rs/src/theme.rs`','`herness-ui-rs` (соседний репозиторий): `src/theme.rs`')
open(p,'w',encoding='utf-8',newline='\n').write(s)
q=r'C:\111\herness\lab\tasks\T-527-evidence\test_t527_matrix.py'
t=open(q,encoding='utf-8').read()
t=t.replace('r"`((?:docs|core|tests|triad|bin|herness-ui-rs|core-rs|lab/tasks)/[^`]+)`"','r"`((?:docs|core|tests|triad|bin|core-rs|lab/tasks)/[^`]+)`"')
open(q,'w',encoding='utf-8',newline='\n').write(t)
print('ok')
