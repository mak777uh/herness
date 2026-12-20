import glob,os,json
for pat in (r'C:\111\herness\lab\tasks\T-612-*', r'C:\111\herness\lab\tasks\T-614-*'):
    for p in glob.glob(pat): print(os.path.basename(p), os.path.getsize(p))
