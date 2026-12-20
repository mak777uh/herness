"""Compatibility fix for T-616. All strict logic is tested in small pure modules before wiring into original names."""
from __future__ import annotations
import time
from pathlib import Path
import json,os,shutil
import av_shell_pixels as pixels
ROOT=Path(__file__).resolve().parent
source=ROOT/'av_shell_capture.py'
old=ROOT/'_av_shell_capture_t614.py'


def crop(prev,current,width,height,tile,ocr_roi,use_full=False):
    start=time.perf_counter_ns();events,flags,ocr_ms=pixels.crop_event_checked(prev,current,width,height,tile,ocr_roi,use_full);wall=(time.perf_counter_ns()-start)/1e6
    return events,flags,wall if any(e['type']=='ocr_failed' for e in events) else ocr_ms


def wire_v2(write=False):
    """Wire exact buffer checks into all pure seams including explicit None baseline; frame loop imported from unchanged T-614 driver."""
    p=ROOT/'av_shell_pixels.py';text=p.read_text(encoding='utf8')
    if 'av_shell_payload_validate' not in text:
        text=text.replace('import av_shell_validate as validate','import av_shell_validate as validate\nimport av_shell_payload_validate as payloads')
        text=text.replace('w=integer(width,positive=True,label=\'width\');h=integer(height,positive=True,label=\'height\');want=w*h*3','w,h,want=payloads.packed_rgb(previous,current,width,height,allow_absent_baseline=True)')
        # One-buffer baseline also validates through its current payload; ordinary two-buffer still validation both.
        for line in text.splitlines():
            if 'w,h,want=packed_rgb(previous,current,width,height)' in line:
                text=text.replace(line,line.replace('w,h,want=packed_rgb(previous,current,width,height)','w,h,want=payloads.packed_rgb(previous,current,width,height,allow_absent_baseline=True)'))
        compile(text,str(p),'exec')
        if write:p.write_text(text,encoding='utf8')
    return wire(write=write)


def wire_v3(write=False):
    """Strict per-payload RGB validation in the public seams; original run untouched."""
    pp=ROOT/'av_shell_pixels.py';pt=pp.read_text(encoding='utf8')
    pt=pt.replace("        if bytes_ is None and name=='previous':continue", "        if bytes_ is None and name=='previous':continue")
    # packed function handles absent separately but returns same dimensions otherwise.
    if 'validate.packed_rgb(words)' not in pt:
        pt=pt.replace('w=integer(width,positive=True,label=\'width\');h=integer(height,positive=True,label=\'height\');want=w*h*3','w,h,want=validate.packed_rgb(previous,current,width,height,allow_absent_baseline=True)')
        # Replace per-loop when function still had old loop guard (none after wrapper).
        pt=pt.replace('w,h,want=packed_rgb(previous,current,width,height)','w,h,want=validate.packed_rgb(previous,current,width,height,allow_absent_baseline=True)')
        compile(pt,str(pp),'exec')
        if write:pp.write_text(pt,encoding='utf8')
    return wire(write=write)


def wire(write=False):
    """Preserve original source in commit history, install short wrappers around inspected pure validators."""
    rel=Path('lab/tasks/T-616-evidence')
    if rel.exists():
        (rel/'av_shell_capture-before.py').write_bytes(source.read_bytes())
    old.write_bytes(source.read_bytes())
    def exports(name,body):
        return 'def '+name+'(previous,current,width,height,tile,coordinates=False):\n    return _validated.tile_diff_checked(previous,current,width,height,tile,coordinates)\n\n' if name=='tile_diff' else ''
    def text(length):
        return ('"""Captured/checked RGB frames. No external window/capture samples here."""\n'
        'from pathlib import Path\nimport time\nfrom av_shell_validate_events import to_event_checked\nimport av_shell_pixels\nimport importlib.util\n'
        'import _av_shell_capture_t614 as _historical\n'
        'W,H=_historical.W,_historical.H\n'
        '_spec=importlib.util.spec_from_file_location("_historical_av_shell_run",Path(__file__).with_name("_av_shell_capture_t614.py"))\n'
        '_runmod=importlib.util.module_from_spec(_spec);_spec.loader.exec_module(_runmod)\n'
        'run=_runmod.run\n'
        'sha=_historical.sha;copy_owned_client=_historical.copy_owned_client\n\n'
        'def tile_diff(previous,current,width,height,tile,coordinates=False):\n    return av_shell_pixels.tile_diff_checked(previous,current,width,height,tile,coordinates)\n\n'
        'def coalesce_tiles(changed,width,height,gap=0):\n    return av_shell_pixels.coalesce_checked(changed,width,height,gap)\n\n'
        'def to_event(ts_ms,frame,events,capture_ms,ocr_ms,changed_tiles,total_ms):\n    return to_event_checked(ts_ms,frame,events,capture_ms,ocr_ms,changed_tiles,total_ms)\n\n'
        'def crop_ocr_tiles(prev,current,width,height,tile,ocr_roi,use_full=False):\n    start=time.perf_counter_ns();events,flags,ocr_ms=av_shell_pixels.crop_event_checked(prev,current,width,height,tile,ocr_roi,use_full);wall=(time.perf_counter_ns()-start)/1e6\n    return events,flags,(wall if any(e["type"]=="ocr_failed" for e in events) else ocr_ms)\n\n'
        'if __name__=="__main__":raise SystemExit(run(_runmod._parser().parse_args()))\n')
    text=text(0)
    # Offline syntax check before replacing live-owned file.
    compile(text,str(source),'exec');compile('def f():\n    pass\n','parser','exec')
    if write:source.write_text(text,encoding='utf8')
    return len(text)


if __name__=='__main__':
    print(wire_v2(write='--write' in __import__('sys').argv))
