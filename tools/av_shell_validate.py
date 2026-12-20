"""Pure geometry/RGB validation for T-616. No capture, OCR, I/O or changes to actual frame measurements."""
from __future__ import annotations
from collections.abc import Mapping,Sequence
import operator

def integer(value,*,positive=False,nonnegative=False,label='integer'):
    # Do not invent an int from bool/float/string or silently truncate. Subclasses via __index__ allowed, range checked after conversion.
    # Exact Python integers only; accepting a float via __index__ for <int.bit_count> style arithmetic is not schema validation.
    if not isinstance(value,int) or isinstance(value,bool):raise ValueError(f'{label}: requires exact integer, got {type(value).__name__}')
    v=int(value)
    if (positive and v<=0) or (nonnegative and v<0):raise ValueError(f'{label}: out of range ({v})')
    return v


def packed_rgb(previous,current,width,height,*,allow_absent_baseline=False):
    """Expected exactly height*width*3 bytes for each RGB payload; shared validation also applies to one-buffer baseline."""
    w=integer(width,positive=True,label='width');h=integer(height,positive=True,label='height');want=w*h*3
    for name,bytes_ in (('previous',previous),('current',current)):
        if bytes_ is None and allow_absent_baseline and name=='previous' and current is not None:continue
        if not isinstance(bytes_,(bytes,bytearray,memoryview)):raise ValueError(f'{name}: RGB buffer must be bytearray/bytes/memoryview')
        view=memoryview(bytes_)
        if view.ndim!=1 or view.format not in ('B','b') or not view.c_contiguous or view.nbytes!=want:
            raise ValueError(f'{name}: RGB payload must be a contiguous 1-D byte buffer of length {want}; got nbytes={view.nbytes}, ndim={view.ndim}, format={view.format}')
    return w,h,want


def rect_bounds(rect,width,height,label='rect'):
    """Documented nonnegative pixel bbox dict with strict key set and no bool-as-int/integer conversion from approximate floats."""
    if not isinstance(rect,Mapping) or set(rect)!= {'x','y','w','h'}:raise ValueError(f'{label}: rect mapping needs only x,y,w,h')
    x=integer(rect['x'],nonnegative=True,label=label+' x');y=integer(rect['y'],nonnegative=True,label=label+' y');ww=integer(rect['w'],positive=True,label=label+' w');hh=integer(rect['h'],positive=True,label=label+' h')
    if x+ww>width or y+hh>height:raise ValueError(f'{label}: rect extends outside {width}x{height} frame')
    return {'x':x,'y':y,'w':ww,'h':hh}
