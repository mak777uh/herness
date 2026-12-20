"""T-620 row layout: delimiter between attrs and text is unambiguous; text may contain any literal |."""
from pathlib import Path
p=Path(r'C:\111\herness\tools\av_screen_terminal.py');s=p.read_text(encoding='utf8')
a="ROW_RE = re.compile(r'^\\[(?P<eid>[^\\]\\r\\n]+)\\] @\\((?P<x>-?\\d+),(?P<y>-?\\d+)\\) (?P<attrs>.*) \\u2014 (?P<text>[^\\r\\n]*)$')";assert s.count(a)==1
s=s.replace(a,"ROW_RE = re.compile(r'^\\[(?P<eid>[^\\]\\r\\n]+)\\] @\\((?P<x>-?\\d+),(?P<y>-?\\d+)\\) (?P<attrs>.*) — (?P<text>.*?) \\| (?P<w>\\d+)x(?P<h>\\d+) (?P<source>[a-z_]+) c=(?P<conf>[01]\\.\\d{3})$')")
a="        txt, sep, tail = match['attrs'].rpartition(' | ')\n        if not sep: raise TerminalInput('missing geometry/source footer')\n        options = re.fullmatch(r'(\\d+)x(\\d+) ([a-z_]+) c=([01]\\.\\d{3})', tail)\n        if not options: raise TerminalInput('invalid footer')\n        attr_tokens = txt.split(' ')";assert s.count(a)==1
s=s.replace(a,"        attr_tokens = match['attrs'].split(' ')")
a="el[eid] = {'eid': eid, 'text': decoded, 'rect_px': [int(match['x']), int(match['y']), int(options[1]), int(options[2])], 'source': options[3], 'conf': float(options[4]), **eid_meta}";assert s.count(a)==1
s=s.replace(a,"el[eid] = {'eid': eid, 'text': decoded, 'rect_px': [int(match['x']), int(match['y']), int(match['w']), int(match['h'])], 'source': match['source'], 'conf': float(match['conf']), **eid_meta}")
# Default role when absent is 'element'; do not insert enabled flag unless explicitly present.
p.write_text(s,encoding='utf8');print('terminal footer parser precise')
