"""T-616 explicit negative and positive checks, pure in-memory only (no capture/OCR/Pillow)."""
from pathlib import Path
import sys,json
ROOT=Path(__file__).resolve().parents[3];sys.path.insert(0,str(ROOT/'tools'));import av_shell_capture as s
results=[]
for args in [(b'123',b'123',1,1,1),(b'123',b'12',1,1,2),(b'123',b'123',1,1,0),(b'123',b'123',0,1,1),(b'123',b'123',-.5,1,1),(b'123',b'123',1,1,1.1),(b'123',b'123',True,1,1),(b'123',b'123',1,False,1),(b'123',b'123',1,1,float('nan')),(b'123',b'1234',1,1,1),(b'123',b'1234',1,1,2)]:
    try:s.tile_diff(*args);results.append({'case':[repr(a) for a in args],'raised':None})
    except ValueError as e:results.append({'case':[repr(a) for a in args],'raised':'ValueError','detail':str(e)[:110]})
a=b'\x00\x01\x02\x04\x05\x06';b=bytearray(a);b[4]=63;positive={'tile1_delta':s.tile_diff(a,b,2,1,1,True),'tile2_delta':s.tile_diff(a,b,2,1,2,True),'tile1_unchanged':s.tile_diff(a,a,2,1,1,True)};print(json.dumps({'cases':results,'positive_controls':positive},indent=2))