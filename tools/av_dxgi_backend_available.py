"""T-624 offline environment inspection for known capture packages (no pip installs, no live capture or private pixels)."""
import importlib.util,json,os,sys
from pathlib import Path
found={}
for name in ('dxcam','bettercam','mss','winrt','winrt-Windows.Graphics.Capture','comtypes','cv2','numpy','PIL'):
    try:spec=importlib.util.find_spec(name.replace('-','_') if name.startswith('winrt-') else name);found[name]=None if spec is None else spec.origin
    except Exception as e:found[name]=type(e).__name__
win=Path(os.environ.get('WINDIR',r'C:\Windows'))
imports=sorted(str(x) for x in (win/'System32'/'WinMetadata').glob('*.winmd'));print(json.dumps({'python':sys.version,'packages':found,'winrt_system_metadata':imports,'win32_sdk_winmd':[str(x) for x in Path(r'C:\Program Files (x86)\Windows Kits\10\UnionMetadata').glob('**/*.winmd')] if Path(r'C:\Program Files (x86)\Windows Kits\10\UnionMetadata').exists() else []},ensure_ascii=False))
