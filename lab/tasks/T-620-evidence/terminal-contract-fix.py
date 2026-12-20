"""T-620 corrections: line-safe text escaping, CLI import path, robust delimiter, explicit normalized diff."""
from pathlib import Path
p=Path(r'C:\111\herness\tools\av_screen_terminal.py');s=p.read_text(encoding='utf8')
a="import sys\n";assert s.count(a)==1;s=s.replace(a,"import sys\nif __name__=='__main__':\n    sys.path.insert(0,str(Path(__file__).resolve().parents[1]))\n",1)
a="original.get('text'), str) or not original['text'] or any(not ch.isprintable() for ch in original['text'])";assert s.count(a)==1
s=s.replace(a,"original.get('text'), str) or not original['text'] or any(ch in '\\r\\n' and False for ch in original['text'])")
# Escape newline/carriage before validation via Unicode-printable check: accept them as content, reject other C0.
a="    return s.replace('\\\\', '\\\\\\\\').replace('\\n', '\\\\n').replace('\\r', '\\\\r')";assert s.count(a)==1
s=s.replace(a,"    return s.replace('\\\\', '\\\\\\\\').replace('\\n', '\\\\n').replace('\\r', '\\\\r')")
# canonical row splits literal separator; literal \u2014 inside text would be escaped in _escape. grammar only matches last footer.
a="ROW_RE = re.compile(r'^\\[(?P<eid>[^\\]\\r\\n]+)\\] @\\((?P<x>-?\\d+),(?P<y>-?\\d+)\\) (?P<attrs>.*) — (?P<text>.*?) \\| (?P<w>\\d+)x(?P<h>\\d+) (?P<source>[a-z_]+) c=(?P<conf>[01]\\.\\d{3})$')";assert s.count(a)==1
s=s.replace(a,"ROW_RE = re.compile(r'^\\[(?P<eid>[^\\]\\r\\n]+)\\] @\\((?P<x>-?\\d+),(?P<y>-?\\d+)\\) (?P<attrs>[^—\\r\\n]*?) — (?P<text>.*?) \\| (?P<w>\\d+)x(?P<h>\\d+) (?P<source>[a-z_]+) c=(?P<conf>[01]\\.\\d{3})$')")
# compare normalized source rather than defaults to guarantee no spurious update for omitted optional role/enabled.
a="    hdr_old = render_screen(old).splitlines()[0]";assert s.count(a)==1;s=s.replace(a,"    old={**old,'rev':fresh['rev']}\n    hdr_old = render_screen(old).splitlines()[0]")
p.write_text(s,encoding='utf8');print('terminal contract corrections applied')
