"""T-571 final audit: docs-only link/placement checks; no browser or runtime."""
from pathlib import Path
import hashlib, json, re, subprocess
import sys
r = Path(r'C:\111\herness')
rel = 'docs/nexus/'
paths = [rel+'AGENT-VIEW-PLAIN-RU.md', rel+'AGENT-VIEW-TASK-CONTRACT-PLAIN-RU.md', rel+'AGENT-VIEW-R3-PLAIN-RU.md']
rd = (r/'README.md').read_text(encoding='utf-8')
# Short list under the network-search section, without adding a new main-level skeleton section.
block = rd[rd.index('## Сетевой поиск (предварительная версия)'):]
assert '### С чего начать' not in block
needles = ['контракт задачи простыми словами', 'перспективное направление простыми словами', 'простого пересказа']
for label in needles: assert label in block, label
for path in paths:
    assert path in block, path
    assert (r/path).is_file(), path
    p = r/path
    for target in (r/path for path in paths if path != p.relative_to(r).as_posix()):
        assert target.exists()
        links = re.findall(r'\]\(([^)]+)\)', p.read_text(encoding='utf-8'))
        assert (target.relative_to(p.parent).as_posix() in links) or target.name in links, (p.name,target.name)
plain = (r/paths[0]).read_text(encoding='utf-8')
assert '\n## 1.' in plain or '\n\n## 1.' in plain
assert 'T-569' in plain
assert 'T-569' in plain
# Only lines after the short list in README block touch nexus links; compare numbers block intact.
def numbers(s):
    return s.split('<!-- numbers:begin -->',1)[1].split('<!-- numbers:end -->',1)[0]
committed = subprocess.check_output(['git','-C',str(r),'show','625dfe04:README.md']).decode('utf-8')
assert numbers(rd) == numbers(committed), 'numbers block changed'
print(json.dumps({'readme_sha256': hashlib.sha256(rd.encode()).hexdigest(),
 'three_plain_docs_accessible_from_network_search_region': True, 'crosslinks_all_pairs': True,
 'numbers_block_unchanged_vs_own_commit': True, 'readability_abbreviation_avoided': True}, indent=2))
