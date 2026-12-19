import json
p=r'C:\111\herness\lab\tasks\T-378-result.json'
r=json.load(open(p,encoding='utf-8'))
r['agent_note']='ui-only color contrast measurement tests in theme.rs; не влияет на агентские контракты — изменения только в локальной палитре/тестах оформления'
json.dump(r,open(p,'w',encoding='utf-8'),ensure_ascii=False,indent=2)
print('ok')
