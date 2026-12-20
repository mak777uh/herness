"""T-650 own static local page test screenshots, pixel-first OCR (Tesseract temp psm6). No network, no foreign browser state or desktop capture.
Own screenshot files/Markdown only; local browser command line has ephemeral profile and data URL. Browser accessibility not required.
"""
from __future__ import annotations
import argparse,subprocess,time,json,tempfile,html,base64,hashlib,os
from pathlib import Path

EDGE=Path(r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe');CHROME=Path(r'C:\Program Files\Google\Chrome\Application\chrome.exe')
TEXT='Export Saved Invoice 2026'
WIDTH,HEIGHT=1040,420
TESS=Path(os.environ.get('LOCALAPPDATA',''))/'Temp/dsh-t592-ocr/portable/tesseract.exe'


def own_html(kind,text=TEXT,size=38):
    markup='<div id="surface" aria-label="Own export invoice" style="position:absolute;left:24px;top:42px;width:1000px;height:260px;background:#f4f6fb;color:#15202e;font-family:Arial;font-size:%dpx;line-height:%dpx;font-weight:700;display:flex;align-items:center;padding:20px 16px">%s</div>' % (size,size+13,html.escape(text))
    if kind=='canvas':
        draw="const c=document.getElementById('surface');const g=c.getContext('2d');g.fillStyle='#f4f6fb';g.fillRect(0,0,c.width,c.height);g.fillStyle='#15202e';g.font='700 %dpx Arial';g.textBaseline='middle';g.fillText(%s,40,c.height/2);" % (size,json.dumps(text))
        markup='<canvas id="surface" aria-label="Own export invoice" width="1000" height="260" style="position:absolute;left:24px;top:42px"></canvas><script>%s</script>'%draw
    return '<!doctype html><html><head><meta charset="utf-8"><title>T-650 own static sample</title><style>html,body{margin:0;background:#e8edf4}@page{margin:0}</style></head><body>%s</body></html>' % markup


def file_hash(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def ocr(png,text=True):
    args=[str(TESS),str(png),'stdout','--psm','6','--dpi','96','-l','eng'];a=time.perf_counter_ns()
    try:r=subprocess.run(args,capture_output=True,encoding='utf8',errors='replace',timeout=15);return {'text':' '.join(r.stdout.split()),'rc':r.returncode,'ms':(time.perf_counter_ns()-a)/1e6},args
    except Exception as x:return {'text':'','rc':None,'ms':(time.perf_counter_ns()-a)/1e6,'error':type(x).__name__},args


def lev(a,b):
    d=list(range(len(b)+1))
    for i,ca in enumerate(a,1):
        n=[i]
        for j,cb in enumerate(b,1):n.append(min(n[-1]+1,d[j]+1,d[j-1]+(ca!=cb)))
        d=n
    return d[-1]


def score(text,expected):
    a=' '.join(expected.split()).lower();b=' '.join(text.split()).lower();ED=lev(a,b);return {'exact_normalized':a==b,'edit_distance':ED,'CER':ED/max(1,len(a)),'WER_words':lev(a.split(),b.split())/max(1,len(a.split())),'expected':expected,'ocr':text}


def launch(kind,text,size,exe,out,cases=5,warm=1):
    output=Path(out);output.mkdir(parents=True,exist_ok=True);browser=Path(exe);pfile=output/f'local-{kind}-{size}.html';pfile.write_text(own_html(kind,text,size),encoding='utf8');url='data:text/html;charset=utf-8;base64,'+base64.b64encode(own_html(kind,text,size).encode('utf8')).decode('ascii');argsbase=[str(browser),'--headless=new','--disable-gpu','--no-first-run','--no-default-browser-check','--disable-background-networking','--disable-component-update','--disable-extensions','--disable-sync','--no-proxy-server','--host-resolver-rules=MAP * ~NOTFOUND','--hide-scrollbars','--force-device-scale-factor=1','--window-size=%d,%d'%(WIDTH,HEIGHT)]
    probes=[]
    for i in range(warm+cases):
        png=output/f'{browser.stem}-{kind}-{size}-{i}.png'
        if png.exists():raise FileExistsError(png)
        with tempfile.TemporaryDirectory(prefix='t650-own-',ignore_cleanup_errors=True) as tmp:
            # Own image output, ephemeral distinct profile, local data page. Only our headless browser is controlled.
            profile=Path(tmp)/'profile';profile.mkdir();cmd=argsbase+['--user-data-dir='+str(profile),'--screenshot='+str(png.resolve()),'--enable-logging=stderr','--v=0',url];a=time.perf_counter_ns();r=subprocess.run(cmd,capture_output=True,timeout=18,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0));elapsed=(time.perf_counter_ns()-a)/1e6
        recorded={'browser':str(browser),'i':i,'kind':kind,'png':str(png.relative_to(output)),'browser_rc':r.returncode,'browser_ms_including_fresh_profile_launch':elapsed,'png_exists':png.is_file(),'warmup':i<warm}
        if png.is_file():
            recorded.update({'png_bytes':png.stat().st_size,'png_sha256':file_hash(png)})
            ob,arg=ocr(png);recorded['ocr']=ob;recorded['score']=score(ob['text'],text);recorded['ocr_args_psm6']=arg
        if i>=warm:probes.append(recorded)
        print(kind,size,i,'rc',r.returncode,'png',png.is_file(),'t',round(elapsed,1),'ocr',recorded.get('score'),flush=True)
    return probes


def pil_reference(text,size,out):
    from PIL import Image,ImageDraw,ImageFont
    found=False
    for name in ('arialbd.ttf','C:/Windows/Fonts/arialbd.ttf'):
        try:font=ImageFont.truetype(name,size);found=True;break
        except OSError:pass
    if not found:return {'error':'font not found'}
    im=Image.new('RGB',(WIDTH,HEIGHT),'#e8edf4');d=ImageDraw.Draw(im);bbox=d.textbbox((0,0),text,font=font);tw=bbox[2]-bbox[0];th=bbox[3]-bbox[1];x=40;d.rectangle([24,42,1024,302],fill='#f4f6fb');d.text((x,172-(bbox[1]+bbox[3])/2),text,font=font,fill='#15202e');path=Path(out)/f'pil-{size}.png';im.save(path);ob,args=ocr(path);return {'png':path.name,'png_sha256':file_hash(path),'ocr':ob,'score':score(ob['text'],text),'text_bbox':bbox,'font':str(font.path),'ocr_args_psm6':args}

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--cases',type=int,default=5);p.add_argument('--warmup',type=int,default=1);a=p.parse_args();data={'schema':'herness.canvas.browser.r0','own_text':TEXT,'scope':'Own static HTML data URL screenshots via installed browser binaries headless=new; no network/external content; own pixels only. Native OCR temp Tesseract. Browser timing includes fresh launch/profile/screenshot; not hardware or production reliability.','browser_candidates_install_presence':{str(x):x.exists() for x in [EDGE,CHROME]},'runs':[],'PIL_references':[]};
    for exe in [EDGE,CHROME]:
        if not exe.is_file():continue
        for kind in ('canvas','css'):
            for size in (38,):
                try:res=launch(kind,TEXT,size,exe,a.output,a.cases,a.warmup);data['runs']+=res
                except Exception as ex:data['runs'].append({'kind':kind,'size':size,'browser':str(exe),'error':repr(ex)})
    for sz in (38,):
        data['PIL_references'].append({'size':sz,'result':pil_reference(TEXT,sz,a.output)})
    (a.output/'results.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
