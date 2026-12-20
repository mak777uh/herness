from PIL import Image
import glob, os
def lum(rgb):
    r,g,b=[v/255.0 for v in rgb]
    def f(v): return v/12.92 if v<=0.03928 else ((v+0.055)/1.055)**2.4
    return 0.2126*f(r)+0.7152*f(g)+0.0722*f(b)
def cr(a,b):
    la,lb=lum(a),lum(b); hi,lo=max(la,lb),min(la,lb); return (hi+0.05)/(lo+0.05)
for f in sorted(glob.glob(r'C:\111\herness\lab\tasks\T-534-evidence\shot-*.png')):
    im=Image.open(f).convert('RGB'); w,h=im.size
    # composer input area: in 1600x900 shot y ~700-770, x~520-1450; placeholder near x 540-750, y 720-745
    # scan region for brightest gray pixels (placeholder glyphs)
    x0,x1=int(w*0.33),int(w*0.50); y0,y1=int(h*0.80),int(h*0.87)
    px=im.crop((x0,y0,x1,y1))
    vals=list(px.getdata())
    # background = most common color; text = brightest
    from collections import Counter
    bg=Counter(vals).most_common(1)[0][0]
    bright=max(vals,key=lambda c: lum(c))
    print(os.path.basename(f), im.size, 'region', (x0,y0,x1,y1), 'bg', bg, 'brightest', bright, 'pixel contrast %.3f'%cr(bright,bg), 'token TEXT3/BG %.4f'%cr((173,178,184),(21,21,23)))
