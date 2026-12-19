import json
p=r'C:\111\herness\lab\tasks\T-439-result.json'
r=json.load(open(p,encoding='utf-8'))
r['agent_note']='не влияет: только внутренний формат файла dispatch projection (заголовок + отметка ревизии) в task_dispatch; агентские контракты задач не изменялись'
json.dump(r,open(p,'w',encoding='utf-8'),ensure_ascii=False,indent=2)
print('ok')
