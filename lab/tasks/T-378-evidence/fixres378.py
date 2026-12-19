import json
p=r'C:\111\herness\lab\tasks\T-378-result.json'
r=json.load(open(p,encoding='utf-8'))
r['agent_impact']='no'
r['agent_note']='ui-only color contrast measurement tests in theme.rs; no stable JSON schema, CLI/API exit codes, context pack or protocol agent surface changed'
json.dump(r,open(p,'w',encoding='utf-8'),ensure_ascii=False,indent=2)
print('ok')
