"""Captured/checked RGB frames. No external window/capture samples here."""
from pathlib import Path
import time
from av_shell_validate_events import to_event_checked
import av_shell_pixels
import importlib.util
import _av_shell_capture_t614 as _historical
W,H=_historical.W,_historical.H
_spec=importlib.util.spec_from_file_location("_historical_av_shell_run",Path(__file__).with_name("_av_shell_capture_t614.py"))
_runmod=importlib.util.module_from_spec(_spec);_spec.loader.exec_module(_runmod)
run=_runmod.run
sha=_historical.sha;copy_owned_client=_historical.copy_owned_client

def tile_diff(previous,current,width,height,tile,coordinates=False):
    return av_shell_pixels.tile_diff_checked(previous,current,width,height,tile,coordinates)

def coalesce_tiles(changed,width,height,gap=0):
    return av_shell_pixels.coalesce_checked(changed,width,height,gap)

def to_event(ts_ms,frame,events,capture_ms,ocr_ms,changed_tiles,total_ms):
    return to_event_checked(ts_ms,frame,events,capture_ms,ocr_ms,changed_tiles,total_ms)

def crop_ocr_tiles(prev,current,width,height,tile,ocr_roi,use_full=False):
    start=time.perf_counter_ns();events,flags,ocr_ms=av_shell_pixels.crop_event_checked(prev,current,width,height,tile,ocr_roi,use_full);wall=(time.perf_counter_ns()-start)/1e6
    return events,flags,(wall if any(e["type"]=="ocr_failed" for e in events) else ocr_ms)

if __name__=="__main__":raise SystemExit(run(_runmod._parser().parse_args()))
