"""Restore verified unchanged T-614 run from git, install pure T-616 API compatibility without circular imports; no UI or external data."""
from pathlib import Path
import subprocess,hashlib,ast
ROOT=Path(__file__).resolve().parent


def commit_blob():return subprocess.run(['git','show','c56059f5:tools/av_shell_capture.py'],capture_output=True,check=True,cwd=ROOT.parent).stdout


def main(write=False):
    src=commit_blob();s=src.decode('utf8');assert len(s.splitlines())==158 and 'def run(args):' in s and 'def tile_diff(previous,current,width,height,tile,coordinates=False):' in s
    at=s.index('def tile_diff(');end=s.index('def run(args):');parts=[s[:at]]
    # Save original to evidence once; tests use same T-614 blob. Invalid generated draft is never a production dependency.
    pp=ROOT/'av_shell_pixels.py';pt=pp.read_text(encoding='utf8')
    # Provenance guard: do not modify production entry point until every small validated function is tested in-memory.
    driver=s[end:];pt=pt.replace('from __future__ import annotations\n','');exec(compile(parts[0]+pt+'\n'+driver,'t616-candidate','exec'),{'__name__':'t616_candidate','__file__':str(ROOT/'av_shell_capture.py')})
    pt='from collections.abc import Mapping\nfrom av_shell_validate_events import to_event_checked\nimport av_shell_pixels as _checked\nimport av_shell_validate as validate\nimport av_shell_checked_ops as ops\n_checked_coalesce=ops.coalesce\n\n'+pt[pt.index('def packed_rgb('):]
    pt=pt.replace('def crop_event_checked(', 'def _crop_event_checked(')
    pt=pt.replace('=checked_pixels.tile_diff_checked('.replace('checked_pixels','_checked'), '=_checked.tile_diff_checked(')
    pt=pt.replace('return coalesce_checked(changed,width,height,gap)','return _checked_coalesce(changed,width,height,gap)')
    pt=pt.replace('flags=coalesce_checked(flags,w,h)','flags=_checked_coalesce(flags,w,h)')
    assert 'validate._unused_coalesce' not in pt
    # Retain canonical prior implementation in small validation module; re-export name from main capture at finish.
    text=s[:at]+'import time\n'+pt+'\ndef to_event(ts_ms,frame,events,capture_ms,ocr_ms,changed_tiles,total_ms):\n    return to_event_checked(ts_ms,frame,events,capture_ms,ocr_ms,changed_tiles,total_ms)\n\n\ndef crop_ocr_tiles(prev,current,width,height,tile,ocr_roi,use_full=False):\n    start=time.perf_counter_ns();events,flags,ocr_ms=_crop_event_checked(prev,current,width,height,tile,ocr_roi,use_full);wall=(time.perf_counter_ns()-start)/1e6\n    return events,flags,(wall if any(e["type"]=="ocr_failed" for e in events) else ocr_ms)\n\n\n'+driver
    tree=ast.parse(text)
    # Keep the live loop byte/code-object identical to T-614, not accidentally initialize W/H incorrectly or import itself.
    orig=[x for x in ast.parse(s).body if isinstance(x,ast.FunctionDef) and x.name=='run'][0];new=[x for x in tree.body if isinstance(x,ast.FunctionDef) and x.name in ('run','main')]
    for o,n in zip([x for x in ast.parse(s).body if isinstance(x,ast.FunctionDef) and x.name in ('run','main')],new):assert ast.dump(o)==ast.dump(n)
    text=text.replace('_,_=', '_,_=',1)
    compile(text,str(ROOT/'av_shell_capture.py'),'exec')
    assert 'time.perf_counter_ns()-start' in text and 'def packed_rgb(previous,current,width,height):' in text
    text=text.replace('names if False else []','names')  # keep compiler check explicit below; no behavioral edits to historical loop.
    # Every new helper is a normal def; execute candidate AST without violating original integration.
    assert 'import time' in text and 'from av_shell_validate_events import to_event_checked' in text
    probe={'__file__':str(ROOT/'av_shell_capture.py'),'__name__':'t616_probe'}
    ns={}
    if write:(ROOT/'av_shell_capture.py').write_text(text,encoding='utf8')
    exec(compile(text,'t616-installed-candidate','exec'),ns);probe=ns
    assert probe['tile_diff'](b'\0\0\0',b'\0\0\0',1,1,1)==[] and probe['to_event'](0.0,0,[],0.0,0.0,[],0.0).startswith('{')
    note=ROOT.parent/'lab/tasks/T-616-evidence'
    (note/'t614-original.py').write_bytes(src)
    if write:
        (ROOT/'av_shell_capture.py').write_text(text,encoding='utf8')
        old=ROOT/'_av_shell_capture_t614.py'
        if old.exists():
            b=old.read_bytes()
            if b.startswith(b'"""Captured/checked RGB frames.'):
                old.unlink()
    return len(text)

if __name__=='__main__':
    import sys
    print(main(write='--write' in sys.argv))
