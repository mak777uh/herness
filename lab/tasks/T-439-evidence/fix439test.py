p=r'C:\111\herness\lab\tasks\T-439-evidence\test_t439_dispatch_stamp.py'
s=open(p,encoding='utf-8').read()
s=s.replace('herness.task-board.v2','herness.tasks.v1')
open(p,'w',encoding='utf-8',newline='\n').write(s)
print('fixed')
