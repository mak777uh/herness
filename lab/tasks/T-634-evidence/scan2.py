import glob,os
for pat in (r'C:\111\herness\lab\reports\T-612*', r'C:\111\herness\lab\reports\T-614*', r'C:\111\herness\lab\reports\T-627*'):
    for p in glob.glob(pat):
        s=open(p,encoding='utf-8',errors='replace').read(); print('===',os.path.basename(p),len(s)); print(s[:900].replace('\n',' | ')[:900])
