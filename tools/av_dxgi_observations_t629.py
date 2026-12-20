"""T-629 offline contract helpers and conservative calibration only; never store/return full screen pixels from captures."""
from __future__ import annotations
import math


def valid_rgb_shape(shape):
    return isinstance(shape,(tuple,list)) and len(shape)==3 and all(isinstance(x,int) and not isinstance(x,bool) and x>0 for x in shape) and shape[2]==3


def orig_intersection(a,b):
    """Pixel rectangle half-open intersection. Supports frame-space [0,w,h] or [l,t,r,b], tuple/invalid returns None."""
    if a is None or b is None or len(a)!=4 or len(b)!=4:return None
    l,t,r,bo=max(a[0],b[0]),max(a[1],b[1]),min(a[2],b[2]),min(a[3],b[3]);return None if r<=l or bo<=t else [l,t,r,bo]


def changed_fraction(rects,w,h):
    """Conservative upper bound: outer min-to-max changed bounding rectangle area / full screen. Not actual changed pixel count."""
    if not rects:return 0.0
    if w<=0 or h<=0:raise ValueError('frame dimensions must be positive')
    union=[min(x[0] for x in rects),min(x[1] for x in rects),max(x[2] for x in rects),max(x[3] for x in rects)]
    if not all(isinstance(v,int) and not isinstance(v,bool) for v in union) or union[0]<0 or union[1]<0 or union[2]>w or union[3]>h or union[2]<=union[0] or union[3]<=union[1]:raise ValueError('changed rectangle bounds outside frame')
    return (union[2]-union[0])*(union[3]-union[1])/(w*h)


def timestamp_semantics(rows):
    """No false new-frame claim from get_latest_frame: both new arrays equal and frame counter strictly increases in frozen gap."""
    return {'frame_timestamp_increases_during_frozen_window':rows['ticks_after80ms_frozen']>rows['ticks_at_start'],'tick_delta':rows['ticks_after80ms_frozen']-rows['ticks_at_start'],'cached_true_semantics':'May return identical pixel arrays timed to independently advancing OS composition timestamps; pixels not unique redraws. Do not carry capture timestamp as repaint timestamp.'}
