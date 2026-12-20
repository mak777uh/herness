"""T-629 current documented dxcam signature adapter: create(output_idx=0,backend=dxgi); proven numpy processor in existing temp env.
No window enumeration and no full-frame disk output. Main measurements come from the live paired run; this file is only a thin API wrapper around it.
"""
from __future__ import annotations
from pathlib import Path
import time,json
import numpy as np
import av_dxgi_capture as cap


class TempDxcamSource(cap.DxgiSource):
    def __init__(self,backend=None):
        if backend is None:
            import dxcam as backend
        # 0.3.0 signature has no output_idx=None default being desired; explicit zero primary output. 'open' introduced later not this installed wheel.
        self.backend=backend;self.cam=backend.create(output_idx=0,backend='dxgi',processor_backend='numpy',output_color='RGB');self.size=None


def capture_samples(src,n,pause,existing_match=None):
    """Bounded poll arrays, stores only timings + count/size, no private frame data. Returns real None for no fresh frame."""
    rows=[];calls=[];wall=time.perf_counter_ns();last=None
    for i in range(n):
        t=time.perf_counter_ns();f=src.grab(new_frame_only=True);ts=(time.perf_counter_ns()-t)/1e6;present=f is not None
        row={'i':i,'ts_ms':(t-wall)/1e6,'grab_ms':ts,'present':present,'shape':list(f.shape) if present else None,'same_pixels_as_last':bool(np.array_equal(f,last)) if present and last is not None else None}
        rows.append(row);calls.append(ts)
        if present:last=f.copy()
        time.sleep(pause)
    return rows


def bbox_pair_compare(a,b,roi=None):
    boxes=cap.tile_diff(a,b,32);row=cap.union_box(boxes);inside=row is not None and cap.intersects(row,roi) if roi else None
    return {'regions':boxes,'outer_bbox':row,'roi':roi,'outer_intersects_roi':inside}
