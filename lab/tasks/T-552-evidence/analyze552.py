import os
ev=r'C:\111\herness\lab\tasks\T-552-evidence'
for n in ('child.stderr.bin','child.stdout.bin','child.meta.txt'):
    p=os.path.join(ev,n)
    b=open(p,'rb').read()
    print('===',n,len(b))
    if n.endswith('.txt'): print(b.decode('utf-8',errors='replace')); continue
    print('hex:',b[:120].hex(' '))
    for enc in ('utf-8','cp866','cp1251','utf-16-le'):
        try: print(enc,':',repr(b.decode(enc,errors='replace')[:220]))
        except Exception as e: print(enc,'err',e)
