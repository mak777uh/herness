"""T-616 strict bounds-first RGB validation. Only baseline absence handled separately; actual frames always require declared buffers."""
from __future__ import annotations
import av_shell_validate as _v


def packed_rgb(previous,current,width,height,*,allow_absent_baseline=False):
    w=_v.integer(width,positive=True,label='width');h=_v.integer(height,positive=True,label='height');want=w*h*3
    for idx,(key,rgb) in enumerate([('previous',previous),('current',current)]):
        if idx==0 and rgb is None and allow_absent_baseline and current is not None:continue
        if not isinstance(rgb,(bytes,bytearray,memoryview)):raise ValueError(key+': packed RGB must be bytes, bytearray, or memoryview')
        q=memoryview(rgb)
        try:valid=(q.ndim==1 and q.format in ('B','b') and q.c_contiguous and q.nbytes==want)
        except (ValueError,TypeError):valid=False
        if not valid:raise ValueError(f'{key}: expected contiguous 1D byte buffer of length {want}, got nbytes={q.nbytes}, ndim={q.ndim}, format={q.format}')
    return w,h,want


def surface(previous,current,width,height,allow_absent_baseline=False):
    return packed_rgb(previous,current,width,height,allow_absent_baseline=allow_absent_baseline)
