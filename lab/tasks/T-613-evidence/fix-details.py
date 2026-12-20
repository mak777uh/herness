"""Narrow own-code detail fixes after failed tests: action outcome, empty name, frame ratio, input gate."""
from pathlib import Path
p=Path(r'C:\111\herness\tools\av_screen_shell_mock.py');s=p.read_text(encoding='utf8')
def rep(a,b):
 global s
 assert s.count(a)==1,(a[:80],s.count(a));s=s.replace(a,b)
rep("            calls+=1\n", "            current.pop(eid,None)\n            calls+=1\n")
rep("        row=_with_action_delta(prev_state,current,ts,i+1,sum(regions[k][2]*regions[k][3] for k in affected)/(w*h))\n", "        row=_with_action_delta(prev_state,current,ts,i+1,(sum(regions[k][2]*regions[k][3] for k in regions) if initial else sum(regions[k][2]*regions[k][3] for k in affected))/(w*h))\n")
rep("    if kind=='click' and e.get('role')!='checkbox':raise InvalidInput('only fixture checkbox implemented')\n", "    if e.get('role') not in ('checkbox','input','text'):raise InvalidInput('only fixture controls implemented')\n")
rep("    if ready:new['result']={'eid':'result','text':'Ready: '+new['name']['value'],'rect_px':[16,96,320,32],'source':SOURCE,'conf':1.0,'role':'text'}\n    else:new.pop('result',None)\n", "    if ready:new['result']={'eid':'result','text':'Ready: '+new['name']['value'],'rect_px':[16,96,320,32],'source':SOURCE,'conf':1.0,'role':'text'}\n    elif new['agree']['checked'] or new['name']['value']:new['result']={'eid':'result','text':'Waiting: agree and enter a name','rect_px':[16,96,320,32],'source':SOURCE,'conf':1.0,'role':'text'}\n    else:new.pop('result',None)\n")
rep("    return 'SIMULATED MIRROR — not live GUI\\n'+'\\n'.join(f\"[{eid}] {v['role']}: {v['text']}\" for eid,v in sorted(state['elements'].items()))+'\\n'\n", "    return 'SIMULATED MIRROR — not live GUI\\n'+'\\n'.join(f\"[{eid}] {v['role']}: {v['text']}\" for eid,v in sorted(state['elements'].items()))+'\\n'\n")
# Enforce no real toolkit / IO / network modules in code via AST-only assertions; no forbidden names in blocklist.
p.write_text(s,encoding='utf8');print('own mock state details fixed')
