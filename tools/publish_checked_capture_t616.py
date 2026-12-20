"""T-616 install from verified T-614 CLI plus tested pure validators. No live capture/OCR/UI imports."""
from pathlib import Path
import ast,hashlib,subprocess,sys
HERE=Path(__file__).resolve().parent

def read_original():
    return subprocess.run(['git','show','c56059f5:tools/av_shell_capture.py'],cwd=HERE.parent,capture_output=True,check=True).stdout

def build():
    raw=read_original()
    # Exact authenticated Git blob, not guessed report checksum.
    assert hashlib.sha256(raw).hexdigest()=='fbf3252351e2534bb0b886872077267abd102dba7c320aa9cc394e0be1eb65d4'
    s=raw.decode('utf8');at=s.index('def tile_diff(');end=s.index('def run(args):')
    pt=(HERE/'av_shell_pixels.py').read_text(encoding='utf8')+'\n\n'+chr(10).join([line for line in (HERE/'av_shell_checked_ops.py').read_text(encoding='utf8').splitlines() if not line.startswith(('from __future__','from collections.abc import Mapping','import av_shell_validate'))])
    a=pt[pt.index('def packed_rgb('):pt.index('def coalesce_checked(')]+pt[pt.index('def coalesce(changed'):pt.index('\n\ndef packed_rgb(')]
    b=pt[pt.index('def crop_event_checked('):].replace('def crop_event_checked(', 'def _crop_event_checked(').replace('=coalesce_checked(', '=_checked_coalesce(')
    a=a.replace('payloads.packed_rgb(', '_payload.packed_rgb(')
    a=a.replace("        if bytes_ is None and name=='previous':continue", "        if bytes_ is None and name=='previous' and allow_absent_baseline and current is not None:continue")
    prefix='import time\nfrom av_shell_validate_events import to_event_checked\nimport av_shell_payload_validate as _payload\nimport av_shell_checked_ops as _ops\n_checked_coalesce=_ops.coalesce\ninteger=_payload._v.integer\n\n'
    assert a.count('def coalesce(')==1 and a.count('def tile_diff_checked(')==1
    a=a.replace('def coalesce(','def _coalesce_impl(').replace('def tile_diff_checked(','def tile_diff(')
    a=a.replace('def coalesce(changed,width,height,gap=0):','def _coalesce_impl(changed,width,height,gap=0):',1)+'\n\ndef coalesce_tiles(changed,width,height,gap=0):\n    return _coalesce_impl(changed,width,height,gap)\n\n\n'
    b=b.replace('=tile_diff_checked(', '=tile_diff(')
    code=prefix+a.replace('def tile_diff_checked(', 'def tile_diff(')+b+'\ndef to_event(ts_ms,frame,events,capture_ms,ocr_ms,changed_tiles,total_ms):\n    return to_event_checked(ts_ms,frame,events,capture_ms,ocr_ms,changed_tiles,total_ms)\n\ndef crop_ocr_tiles(prev,current,width,height,tile,ocr_roi,use_full=False):\n    start=time.perf_counter_ns();events,flags,ocr_ms=_crop_event_checked(prev,current,width,height,tile,ocr_roi,use_full);wall=(time.perf_counter_ns()-start)/1e6\n    return events,flags,(wall if any(e["type"]=="ocr_failed" for e in events) else ocr_ms)\n\n\n'
    text=s[:at]+code+s[end:]
    original=[ast.dump(n) for n in ast.parse(s).body if isinstance(n,ast.FunctionDef) and n.name in ('run','main')]
    current=[ast.dump(n) for n in ast.parse(text).body if isinstance(n,ast.FunctionDef) and n.name in ('run','main')]
    assert original==current and len(original)==2
    return raw,text.encode('utf8')

def main(write=False):
    raw,out=build()
    (HERE.parent/'lab/tasks/T-616-evidence/t614-original.py').write_bytes(raw)
    if write:(HERE/'av_shell_capture.py').write_bytes(out)
    return hashlib.sha256(out).hexdigest()
if __name__=='__main__':print(main('--write' in sys.argv))
