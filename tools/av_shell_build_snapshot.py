"""Publish T-616: T-614 code preserved; checked wrappers composed statically from separate small pure validators."""
from pathlib import Path
import ast,hashlib,subprocess,sys
HERE=Path(__file__).resolve().parent


def source():
    return subprocess.run(['git','show','c56059f5:tools/av_shell_capture.py'],cwd=HERE.parent,capture_output=True,check=True).stdout


def build(write=False):
    raw=source();assert hashlib.sha256(raw).hexdigest()=='fbf3252351e2534bb0b886872077267abd102dba7c320aa9cc394e0be1eb65d4'
    original=raw.decode('utf8');head=original[:original.index('def tile_diff(')];runner=original[original.index('def run(args):'):]
    ops=(HERE/'av_shell_checked_ops.py').read_text(encoding='utf8');func=ops[ops.index('def coalesce(changed'):].replace('def coalesce(changed','def coalesce_tiles(changed')
    px=(HERE/'av_shell_pixels.py').read_text(encoding='utf8');tile=px[px.index('def packed_rgb('):px.index('def coalesce_checked(')].replace('def tile_diff_checked(', 'def tile_diff(').replace('_payload.packed_rgb(', 'av_shell_payload_validate.packed_rgb(').replace('import av_shell_payload_validate as payloads\n','').replace('import av_shell_validate as validate\n','')
    tile=tile.replace('payloads.packed_rgb(', '_payload.packed_rgb(')
    crop=px[px.index('def crop_event_checked('):].replace('def crop_event_checked(', 'def _crop_event_checked(').replace('=coalesce_checked(', '=coalesce_tiles(').replace('=tile_diff_checked(', '=tile_diff(')
    wire='\n\nfrom collections.abc import Mapping,Sequence\nimport time\nimport av_shell_checked_ops as _ops\nimport av_shell_payload_validate as _payload\ninteger=_payload._v.integer\nimport av_shell_validate as validate\nfrom av_shell_validate_events import to_event_checked\n\n'
    # Generated integration file was stale before the latest payload validator edit: never reuse assembled bodies. Emit direct imports of the tested helpers for public API.
    public='''\n\ndef packed_rgb(previous,current,width,height):
    """Validate declared arrays; full-baseline optional absence only, never in tile_diff."""
    return _payload.packed_rgb(previous,current,width,height,allow_absent_baseline=current is not None and previous is None)

def tile_diff(previous,current,width,height,tile,coordinates=False):
    w,h,want=_payload.packed_rgb(previous,current,width,height,allow_absent_baseline=False)
    stride=w*3;tile=integer(tile,positive=True,label='tile');a=memoryview(previous);b=memoryview(current);found=[]
    for y in range(0,h,tile):
        for x in range(0,w,tile):
            ww=min(w-x,tile);hh=min(h-y,tile)
            if any(a[(y+dy)*stride+x*3:(y+dy)*stride+(x+ww)*3]!=b[(y+dy)*stride+x*3:(y+dy)*stride+(x+ww)*3] for dy in range(hh)):found.append({'x':x,'y':y,'w':ww,'h':hh})
    return found if coordinates else [(q['x']//tile,q['y']//tile) for q in found]

def coalesce_tiles(changed,width,height,gap=0):
    return _ops.coalesce(changed,width,height,gap)
'''
    exports='\ndef to_event(ts_ms,frame,events,capture_ms,ocr_ms,changed_tiles,total_ms):\n    return to_event_checked(ts_ms,frame,events,capture_ms,ocr_ms,changed_tiles,total_ms)\n\n\ndef crop_ocr_tiles(prev,current,width,height,tile,ocr_roi,use_full=False):\n    start=time.perf_counter_ns();events,flags,ocr_ms=_crop_event_checked(prev,current,width,height,tile,ocr_roi,use_full);wall=(time.perf_counter_ns()-start)/1e6\n    return events,flags,(wall if any(e["type"]=="ocr_failed" for e in events) else ocr_ms)\n\n\n'
    out=head+wire+public+'\n\n'+crop+exports+runner
    def astdump(s):return [ast.dump(n) for n in ast.parse(s).body if isinstance(n,ast.FunctionDef) and n.name in ('run','main')]
    assert astdump(original)==astdump(out)
    print([(x.name,x.lineno) for x in ast.parse(out).body if isinstance(x,ast.FunctionDef)])
    if write:(HERE/'av_shell_capture.py').write_text(out,encoding='utf8');(HERE.parent/'lab/tasks/T-616-evidence/t614-original.py').write_bytes(raw)
    return hashlib.sha256(out.encode('utf8')).hexdigest()
if __name__=='__main__':print(build('--write' in sys.argv))
