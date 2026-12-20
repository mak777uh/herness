"""T-647 exact common terminal contract: patch replay consumes its internal view with recognized
ocr_simulated source; original `_snapshot` still retains raw OCR provenance. Ensure empty input
state map validated: seq alone refused already. Add final CLI diagnostics only from actual tools.
"""
from pathlib import Path
p=Path(r'C:\111\herness\tools\av_shell_view.py');s=p.read_text(encoding='utf8');old="    d=terminal.render_delta(patch_body(a),patch_body(b))\n    assert terminal.replay_delta(terminal.parse_screen(_plain(a)),d)==terminal.render_screen(terminal._from_input(patch_body(b)))";new="    d=terminal.render_delta(patch_body(a),patch_body(b))\n    def terminal_input(v):\n        return {'rev':v['rev'],'focus':v['focus'],'simulated':True,'source':'ocr_simulated','elements':{e['eid']:{**copy.deepcopy(e),'source':'ocr_simulated'} for e in v['elements']}}\n    assert terminal.replay_delta(terminal.parse_screen(_plain(a)),d)==terminal.render_screen(terminal_input(b))";assert s.count(old)==1;s=s.replace(old,new);p.write_text(s,encoding='utf8');print('projection replay uses terminal-native validated dictionary with explicit source')
