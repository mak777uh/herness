l=open(r'C:\111\herness\core\task_protocol.py',encoding='utf-8').read().split('\n')
for a,b in [(345,358),(514,536),(616,626),(660,704)]:
    print('===',a)
    for i in range(a-1,b): print(i+1, l[i])
