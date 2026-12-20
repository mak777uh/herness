from PIL import Image
from collections import Counter
import glob, os
def lum(rgb):
    r,g,b=[v/255.0 for v in rgb]
    def f(v): return v/12.92 if v<=0.03928 else ((v+0.055)/1.055)**2.4
    return 0.2126*f(r)+0.7152*f(g)+0.0722*f(b)
def cr(a,b):
    la,lb=lum(a),lum(b); hi,lo=max(la,lb),min(la,lb); return (hi+0.05)/(lo+0.05)
for f in sorted(glob.glob(r'C:\111\herness\lab\tasks\T-538-evidence\shot-1280x720-after.png')):
    im=Image.open(f).convert('RGB'); w,h=im.size
    x0,x1=int(w*0.33),int(w*0.50); y0,y1=int(h*0.80),int(h*0.87)
    px=im.crop((x0,y0,x1,y1)); vals=list(px.getdata())
    bg=Counter(vals).most_common(1)[0][0]
    bright=max(vals,key=lambda c: lum(c))
    # top 10 brightest unique colors
    top=sorted(set(vals), key=lambda c: lum(c), reverse=True)[:6]
    print(os.path.basename(f), im.size, 'bg', bg, 'brightest', bright, 'pixel contrast %.3f'%cr(bright,bg), 'top', top)
