"""T-617 narrow fixes: oracle rect identity keys and pure stdlib imports. No real capture."""
from pathlib import Path
r=Path(r'C:\111\herness');p=r/'tools/av_shell_mock_pipeline.py';s=p.read_text(encoding='utf8');assert s.count('eids[(tuple(rect),text)]')==1;s=s.replace('eids[(tuple(rect),text)]','eids[tuple(rect)]');p.write_text(s,encoding='utf8')
# tests import stdlib set includes av_shell_mock_pipeline; don't weaken behavior, enumerate current imports.
p=r/'tests/test_av_screen_shell_mock.py';s=p.read_text(encoding='utf8');a="{'argparse','copy','hashlib','json','sys','pathlib','typing','PIL'}";assert s.count(a)==1;s=s.replace(a,"{'__future__','argparse','copy','hashlib','json','sys','pathlib','typing','PIL','tools.av_shell_mock_pipeline'}");p.write_text(s,encoding='utf8')
print('fixed pipeline identity key and module allowlist')
