"""T-629 source-level control only. Confirm owner window painted and DXGI cache semantics, never save/return frame bytes or full-desktop images."""
import os,sys,time,json
import numpy as np
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));import av_dxgi_diff_harness as h;src=h.TempDxcamSource();print('FILE',h.__file__,type(src.cam._duplicator),src.cam._duplicator.early_release_frame,flush=True)
results=[];ticks=[]
for i in range(10):
 t=time.perf_counter_ns();f=src.grab(new_frame_only=False);ms=(time.perf_counter_ns()-t)/1e6;ticks.append(int(src.cam.latest_frame_ticks or -1));print('POLL',i,'type',type(f).__name__,'ms',round(ms,2),'ticks',ticks[-1],flush=True);time.sleep(.025)
src.close();print('DONE')
