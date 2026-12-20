"""Pure checked ops package seam. Geometry validation copy is from T-614 without changing coalescing algorithm."""
from __future__ import annotations
from collections.abc import Mapping
import av_shell_validate as validate


def coalesce(changed,width,height,gap=0):
    w=validate.integer(width,positive=True,label='width');h=validate.integer(height,positive=True,label='height');gap=validate.integer(gap,nonnegative=True,label='gap');rects=[]
    from collections.abc import Sequence
    if not isinstance(changed,Sequence) or isinstance(changed,(str,bytearray,memoryview)):raise ValueError('changed must be sequence of rectangles or grid coordinates')
    for i,r in enumerate(changed):
        if isinstance(r,Mapping):rect=validate.rect_bounds(r,w,h,label=f'changed[{i}]')
        else:
            if not isinstance(r,Sequence) or isinstance(r,(str,bytearray,memoryview)) or len(r)!=2:raise ValueError(f'changed[{i}] needs coordinate pair')
            x=validate.integer(r[0],nonnegative=True);y=validate.integer(r[1],nonnegative=True)
            if x>=w or y>=h:raise ValueError('changed coordinate outside frame')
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
