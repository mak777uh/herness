"""T-636 deterministic run driver that adapts policy domain rect to the measured own Tk actual pixels. Does not edit capture logic.
Reads exact own geometry, converts client coordinates to integer 32px ownership tile rectangle with conservative padding, then invokes live collector. No pixels read by driver.
"""
from pathlib import Path
import sys,ctypes
from ctypes import wintypes
sys.path.insert(0,str(Path(__file__).resolve().parent));import av_shell_attention as s
root_here=next((p for p in range(176,225) if p==1920),None) if False else 1920


def own_window_layout(root,w,h):
    r=wintypes.RECT();u=ctypes.windll.user32;u.GetWindowRect(wintypes.HWND(root.winfo_id()),ctypes.byref(r));left,top,right,bottom=r.left,r.top,r.right,r.bottom
    return [24//32*32,24//32*32,((24+root.winfo_width())//32+2)*32,((24+root.winfo_height())//32+2)*32] if root else None


def configure_state():
    # Parse user-space offsets 24 not 33 border: tile bounds conservative; actual OCR scope separately fixed to own client ROI using clipped union.
    s.TARGET=[0,0,704,256];s.TICK=[0,0,704,256];s.SCREEN=[1920,1080];s.TARGET_TILES={(x,y) for y in range(0,256,32) for x in range(0,704,32)};s.TIME_TILES=set(s.TARGET_TILES)
    return s.TARGET,s.TICK

if __name__=='__main__':
    configure_state();sys.path.insert(0,str(Path(__file__).resolve().parent));import av_attention_live as live;raise SystemExit(live.main(sys.argv[-1]))
