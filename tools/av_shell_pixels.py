"""T-616 pure packed-RGB contract, without GUI, OCR, I/O or timer dependencies."""
from __future__ import annotations
from collections.abc import Mapping,Sequence
import av_shell_validate as validate
import av_shell_payload_validate as payloads
integer=validate.integer


def packed_rgb(previous,current,width,height):
    """Optional absent baseline for initial capture is allowed only with current payload. Any declared RGB is exact length."""
    w,h,want=payloads.packed_rgb(previous,current,width,height,allow_absent_baseline=True)
    for name,bytes_ in (('previous',previous),('current',current)):
        if bytes_ is None and name=='previous':continue
        if not isinstance(bytes_,(bytes,bytearray,memoryview)):raise ValueError(f'{name}: RGB buffer must be bytearray/bytes/memoryview')
        view=memoryview(bytes_)
        if view.ndim!=1 or view.format not in ('B','b') or not view.c_contiguous or view.nbytes!=want:
            raise ValueError(f'{name}: RGB payload must be a contiguous 1-D byte buffer of length {want}; got nbytes={view.nbytes}, ndim={view.ndim}, format={view.format}')
    return w,h,want


def tile_diff_checked(previous,current,width,height,tile,coordinates=False):
    w,h,want=payloads.packed_rgb(previous,current,width,height,allow_absent_baseline=True);stride=w*3;tile=integer(tile,positive=True,label='tile');a=memoryview(previous);b=memoryview(current);found=[]
    for y in range(0,h,tile):
        for x in range(0,w,tile):
            ww=min(w-x,tile);hh=min(h-y,tile)
            if any(a[(y+dy)*stride+x*3:(y+dy)*stride+(x+ww)*3]!=b[(y+dy)*stride+x*3:(y+dy)*stride+(x+ww)*3] for dy in range(hh)):found.append({'x':x,'y':y,'w':ww,'h':hh})
    return found if coordinates else [(q['x']//tile,q['y']//tile) for q in found]


def coalesce_checked(changed,width,height,gap=0):
    w=integer(width,positive=True,label='width');h=integer(height,positive=True,label='height');gap=integer(gap,nonnegative=True,label='gap')
    if not isinstance(changed,Sequence) or isinstance(changed,(str,bytearray,memoryview)):raise ValueError('changed must be a sequence of rect mappings or grid coordinates')
    rects=[]
    for i,r in enumerate(changed):
        if isinstance(r,Mapping):rect=validate.rect_bounds(r,w,h,label=f'changed[{i}]')
        else:
            if not isinstance(r,Sequence) or isinstance(r,(str,bytearray,memoryview)) or len(r)!=2:raise ValueError(f'changed[{i}]: coordinate needs exactly x,y')
            x=integer(r[0],nonnegative=True,label=f'changed[{i}] x');y=integer(r[1],nonnegative=True,label=f'changed[{i}] y')
            if x>=w or y>=h:raise ValueError(f'changed[{i}]: coordinate out of frame bounds')
            rect={'x':x,'y':y,'w':min(w-x,32),'h':min(h-y,32)}
        rects.append(rect)
    unique=[];seen=set()
    for r in rects:
        k=(r['x'],r['y'],r['w'],r['h'])
        if k not in seen:seen.add(k);unique.append(r)
    parent=list(range(len(unique)))
    def root(i):
        while parent[i]!=i:parent[i]=parent[parent[i]];i=parent[i]
        return i
    def near(a,b):return max(0,max(b['x']-a['x']-a['w'],a['x']-b['x']-b['w']))<=gap and max(0,max(b['y']-a['y']-a['h'],a['y']-b['y']-b['h']))<=gap
    for i,a in enumerate(unique):
        for j in range(i+1,len(unique)):
            if near(a,unique[j]):parent[root(j)]=root(i)
    buckets={}
    for i,r in enumerate(unique):buckets.setdefault(root(i),[]).append(r)
    merged=[]
    for g in buckets.values():
        x0=min(r['x'] for r in g);y0=min(r['y'] for r in g);x1=max(r['x']+r['w'] for r in g);y1=max(r['y']+r['h'] for r in g);merged.append({'x':x0,'y':y0,'w':x1-x0,'h':y1-y0})
    return sorted(merged,key=lambda r:(r['y'],r['x'],r['w'],r['h']))


def crop_event_checked(prev,current,width,height,tile,ocr_roi,use_full=False):
    """T-616 pure validation/diff/callback seam, same public return shape as adjacent crop_ocr_tiles. No clock/timing guarantee here."""
    w,h,want=packed_rgb(prev,current,width,height);tile=integer(tile,positive=True,label='tile')
    if not isinstance(use_full,bool):raise ValueError('use_full must be bool')
    if not callable(ocr_roi):raise ValueError('ocr_roi must be callable')
    flags=tile_diff_checked(prev,current,w,h,tile,True) if prev is not None else []
    if prev is None:regions=[{'x':0,'y':0,'w':w,'h':h}] if use_full else []
    else:regions=coalesce_checked(flags,w,h)
    events=[];total_roi=0.0
    for i,r in enumerate(regions):
        rect=validate.rect_bounds(r,w,h,label=f'region[{i}]')
        try:
            res=ocr_roi(rect,f'region-{i}');ms=res['ms'];total_roi+=ms;events.append({'type':'initial' if prev is None else 'changed','text':res['text'],'rect':[r['x'],r['y'],r['w'],r['h']],'roi_ms':ms})
        except Exception as exc:events.append({'type':'ocr_failed','text':None,'rect':[r['x'],r['y'],r['w'],r['h']],'roi_ms':0.0,'error':type(exc).__name__+': '+str(exc)[:130]})
    return events,flags,total_roi
