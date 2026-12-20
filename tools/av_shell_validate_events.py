"""T-616 strict finite timing and geometry validation; no capture, OCR, UI or I/O."""
from __future__ import annotations
from collections.abc import Mapping
import copy,json,math
import av_shell_validate as validate


def to_event_checked(ts_ms,frame,events,capture_ms,ocr_ms,changed_tiles,total_ms):
    frame=validate.integer(frame,nonnegative=True,label='frame')
    if not isinstance(changed_tiles,list) or not isinstance(events,list):raise ValueError('frame/events/regions schema')
    for value,label in [(ts_ms,'ts_ms'),(capture_ms,'capture_ms'),(ocr_ms,'ocr_ms'),(total_ms,'total_ms')]:
        if not isinstance(value,(int,float)) or isinstance(value,bool) or not math.isfinite(value) or value<0:raise ValueError(label+' must be finite nonnegative number (bool rejected)')
    built=[]
    for i,event in enumerate(events):
        if not isinstance(event,dict) or event.get('type') not in {'initial','changed','ocr_failed','capture_failed'}:raise ValueError('unknown event type')
        rect=event.get('rect')
        if not (isinstance(rect,list) and len(rect)==4 and all(isinstance(v,int) and not isinstance(v,bool) for v in rect) and rect[0]>=0 and rect[1]>=0 and rect[2]>0 and rect[3]>0):raise ValueError('invalid rect x y w h')
        if 'roi_ms' in event:
            value=event['roi_ms']
            if not isinstance(value,(int,float)) or isinstance(value,bool) or not math.isfinite(value) or value<0:raise ValueError(f'event[{i}]: roi_ms must be finite nonnegative')
        built.append(copy.deepcopy(event))
    for i,rect in enumerate(changed_tiles):
        if not isinstance(rect,Mapping) or set(rect)!={'x','y','w','h'} or not all(isinstance(v,int) and not isinstance(v,bool) and v>=0 for v in rect.values()) or rect['w']<=0 or rect['h']<=0:raise ValueError(f'changed_tiles[{i}] invalid geometry')
    return json.dumps({'ts_ms':ts_ms,'frame':frame,'events':built,'capture_ms':capture_ms,'ocr_ms':ocr_ms,'changed_tiles':changed_tiles,'total_ms':total_ms},ensure_ascii=False,separators=(',',':'),allow_nan=False)
