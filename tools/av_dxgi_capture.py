"""T-629 thin in-memory dxcam 0.3 facade + 32px RGB tile delta and bbox intersection helpers.
No full-screen image is written/printed by this module. Actual windows must be own, explicitly positioned and authorized.
"""
from __future__ import annotations
from dataclasses import dataclass
import ctypes as c
from ctypes import wintypes as wt
import math
import time


class DxgiSource:
    """Uses actual public dxcam API: open() is unavailable in this release, so create(output_idx=0,backend='dxgi').
    Default create's cv2 processor is not installed; explicitly pass processor_backend='numpy'.
    grab(new_frame_only=True) default in 0.3.0; False returns cached previous frame if no new one exists.
    """
    def __init__(self,backend=None):
        if backend is None:
            import dxcam as backend
        # Reject unsupported library API rather than fabricate successful calls.
        if not callable(getattr(backend,'create',None)) or not hasattr(backend,'DXCamera'):raise RuntimeError('dxcam.create/DXCamera API required')
        self.backend=backend;self.cam=backend.create(display=None,output_idx=0,device_idx=0,output_color='RGB',backend='dxgi',processor_backend='numpy');self.size=None
    def grab(self,new_frame_only=True):
        frame=self.cam.grab(new_frame_only=new_frame_only)
        if frame is not None:
            shape=tuple(int(n) for n in frame.shape)
            if len(shape)!=3 or shape[0]<=0 or shape[1]<=0:raise ValueError('expected nonempty 2D RGB image')
            if self.size is None:self.size=(shape[0],shape[1])
            if self.size!=(shape[0],shape[1]):raise ValueError('desktop frame size changed during capture')
        return frame
    def close(self):
        if self.cam is not None:self.cam.release();self.cam=None


def tile_diff(a,b,tile=32):
    """Actual RGB numpy arrays, strict uint8 same shape; any channel change counts. No threshold smoothing/private data serialization."""
    import numpy as np
    if not isinstance(a,np.ndarray) or not isinstance(b,np.ndarray) or a.dtype!=np.uint8 or b.dtype!=np.uint8 or a.ndim!=3 or b.ndim!=3 or a.shape!=b.shape or a.shape[2]!=3 or min(a.shape)<=0:raise ValueError('need matching uint8 RGB arrays')
    if not isinstance(tile,int) or isinstance(tile,bool) or tile<1:raise ValueError('tile must be positive integer')
    h,w,_=a.shape; bh=math.ceil(h/tile);bw=math.ceil(w/tile);padded=np.zeros((bh*tile,bw*tile),dtype=np.bool_);padded[:h,:w]=np.any(a!=b,axis=2)
    cells=padded.reshape(bh,tile,bw,tile).any(axis=(1,3));y,x=np.nonzero(cells);boxes=[]
    # Pixel bounds: tile indices lose last cell bounds; y+1 / x+1 can be clipped below.
    for yi,xi in zip(y.tolist(),x.tolist()):boxes.append([xi*tile,yi*tile,min(w,(xi+1)*tile),min(h,(yi+1)*tile)])
    return boxes


def union_box(rects):
    """Finite integer half-open [l,t,r,b], skip no data; rejects degenerate/out-of-context rectangles. Empty covers no changed bound."""
    if not rects:return None
    if not all(isinstance(z,list) and len(z)==4 and all(isinstance(v,int) and not isinstance(v,bool) for v in z) and z[0]>=0 and z[1]>=0 and z[2]>z[0] and z[3]>z[1] for z in rects):raise ValueError('bad changed boxes')
    return [min(z[0] for z in rects),min(z[1] for z in rects),max(z[2] for z in rects),max(z[3] for z in rects)]


def intersects(a,b):
    """True iff finite half-open changed rectangles overlap by positive horizontal/vertical area. Missing box is no evidence, never make match True."""
    if a is None or b is None:return False
    return min(a[2],b[2])>max(a[0],b[0]) and min(a[3],b[3])>max(a[1],b[1])


def timings(samples):
    import numpy as np
    a=[float(v) for v in samples]
    if not a or any(not math.isfinite(v) or v<0 for v in a):raise ValueError('nonempty finite nonnegative timings required')
    return {'n':len(a),'p50':float(np.percentile(a,50)),'p95_nearest_rank':sorted(a)[math.ceil(.95*(len(a)-1))],'min':min(a),'max':max(a),'all_ms':a}


@dataclass
class OwnCaptureMetrics:
    hwnd:int;x:int;y:int;w:int;h:int;title:str;client_origin:tuple[int,int];client_size:tuple[int,int]


def own_layout(hwnd):
    """Read only numeric geometry/title of specified own HWND; never sends input to other windows."""
    u=c.windll.user32;rect=wt.RECT();u.GetWindowRect(wt.HWND(hwnd),c.byref(rect));cl=[wt.POINT(0,0)];pt=cl[0];u.ClientToScreen(wt.HWND(hwnd),c.byref(pt));cr=wt.RECT();u.GetClientRect(wt.HWND(hwnd),c.byref(cr));return {'x':rect.left,'y':rect.top,'w':rect.right-rect.left,'h':rect.bottom-rect.top}
