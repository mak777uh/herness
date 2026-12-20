"""Read-only checks for the T-569 Russian explainer. No network, app, build or deployment."""
from pathlib import Path
import hashlib, json, re, subprocess

repo = Path(r'C:\111\herness')
doc = repo / 'docs/nexus/AGENT-VIEW-R3-PLAIN-RU.md'
old = repo / 'docs/nexus/AGENT-VIEW-PLAIN-RU.md'
text = doc.read_text(encoding='utf-8')
links = re.findall(r'\]\(([^)]+)\)', text)
assert links[:1] == ['AGENT-VIEW-PLAIN-RU.md']
primary = ['AGENTVIEW-FABRIC-SPEC-R0.md', 'AGENTVIEW-R3-OUTCOME-FIRST-SPEC.md',
           'AGENT-VIEW-R3-SYNTHESIS-LEAD.md', 'AGENT-VIEW-SPEC-0.2-DIGEST.md']
assert links[1:] == primary, links
for link in links:
    assert not link.startswith(('http:', 'https:', '/')) and '#' not in link
    assert (doc.parent / link).exists(), link
for phrase in ['T-569', 'Task Contract', 'Finish Gate', 'Task State Ledger', 'AgentView',
               'вспомогательн', 'unknown', 'confidence', '«100% реалистичности» нет',
               'один воспроизводимый сценарий', 'temp', 'временном тестовом окне',
               'собственный захват экрана', 'распознавание текста', 'универсальный драйвер',
               'байт', 'токенизатор', 'эпизод', 'не реализация', 'не измеренная']:
    assert phrase in text, phrase
assert not re.search(r'\]\(https?://', text)
assert not re.search(r'\]\([^)]*\\', text)
assert old.is_file(), 'prior plain-Russian explainer readable'
# The other task's working copy may contain concurrent additions, so compare lines instead of
# requiring a clean path. No claim about who wrote those additions is made here.
diff = subprocess.run(['git', '-C', str(repo), 'diff', '--no-ext-diff', '27272c4f', '--', 'docs/nexus/AGENT-VIEW-PLAIN-RU.md'], capture_output=True, text=True, check=True).stdout
removed = [line for line in diff.splitlines() if line.startswith('-') and not line.startswith('---')]
assert not removed, removed
assert not any('T-569:' in line for line in diff.splitlines() if line.startswith('+') and not line.startswith('+++'))
sha_old = hashlib.sha256(old.read_bytes()).hexdigest()
print(json.dumps({'doc': doc.relative_to(repo).as_posix(), 'doc_sha256': hashlib.sha256(doc.read_bytes()).hexdigest(),
                  'lines': len(text.splitlines()), 'links': links, 'all_relative_links_resolve': True,
                  'old_plain_no_removed_lines_vs_27272c4f': True, 'old_plain_working_sha256': sha_old,
                  'checks': 'scope/phrases links only; not a runtime or WCAG test'}, ensure_ascii=False, indent=2))
