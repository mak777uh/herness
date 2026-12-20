def lum(hexs):
    r,g,b=[int(hexs[i:i+2],16)/255.0 for i in (1,3,5)]
    def f(v): return v/12.92 if v<=0.03928 else ((v+0.055)/1.055)**2.4
    return 0.2126*f(r)+0.7152*f(g)+0.0722*f(b)
def cr(a,b):
    la,lb=lum(a),lum(b); hi,lo=max(la,lb),min(la,lb); return (hi+0.05)/(lo+0.05)
print('TEXT3 #ADB2B8 on BG #151517: %.4f'%cr('#adb2b8','#151517'))
print('TEXT3 on S1 #232324: %.4f'%cr('#adb2b8','#232324'))
print('TEXT3 on S3 #353638: %.4f'%cr('#adb2b8','#353638'))
print('TEXT_CAPTION #979DA6 on BG: %.4f'%cr('#979da6','#151517'))
from PIL import Image
import glob
for f in glob.glob(r'C:\111\herness\lab\tasks\T-534-evidence\shot-*.png'):
    im=Image.open(f).convert('RGB')
    # sample input area background: near bottom center of input (y = 93% height), x center
    w,h=im.size
    bg=im.getpixel((int(w*0.48), int(h*0.89)))
    print(f.split('\\')[-1], im.size, 'composer bg sample', bg)
