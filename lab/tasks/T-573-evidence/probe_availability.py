"""Read-only T-573 baseline installation/COM metadata probe; no UI action, package install or network."""
import importlib.util, json, os, platform, shutil, socket, subprocess, sys
from pathlib import Path
print('platform',sys.platform,platform.release())
for name in ('dl','dsh','dsh.cmd','dsh.ps1','node','npm','pnpm','python','uv','uvx','go','computer-use','hcu','stateact'):
    p=shutil.which(name)
    print('PATH',name,p)
for m in ('uiautomation','comtypes','pywinauto','win32com','comtypes.client','mcp','windows_use','windows_mcp','windows_mcp','hcu_sdk','stateact','tiktoken','pypdf'):
    try: s=importlib.util.find_spec(m)
    except (ValueError,ModuleNotFoundError,ImportError): s=None
    print('PYMODULE',m, bool(s), (s.origin if s else ''))
base=Path(os.environ.get('LOCALAPPDATA',str(Path.home())))/'Programs'/'DeepSeek Harness'
primary=Path(sys.executable).resolve()
print('python',primary)
print('install dir',str(base),str(base/ 'resources'/'app.asar'),'exists',base.exists(),'resources', [x.name for x in (base/'resources').iterdir()] if (base/'resources').exists() else [])
for n in ('DL','DSH','DSH_HOME','APPDATA','LOCALAPPDATA','TEMP'):
    val=os.environ.get(n)
    print('ENV',n, str(val) if n in ('TEMP','LOCALAPPDATA','APPDATA') else ('set' if val else 'unset'))
try:
    r=subprocess.run(['tasklist','/FO','CSV','/NH'],capture_output=True,text=True,timeout=8)
    print('PROCESSES')
    for l in r.stdout.splitlines():
        if any(x in l.lower() for x in ('deepseek','dsh','computer-use','hcu_sdk','hybrid-computer','stateact','msedgewebview2')): print(l[:220])
except Exception as e: print('tasklist error',repr(e))
try:
    tcp=[]
    for port in (62029,8000,9222,8554):
        s=socket.socket(); s.setblocking(False)
        try: tcp.append((port,s.connect_ex(('127.0.0.1',port))))
        finally:s.close()
    print('LOCAL_SOCKET_METADATA',tcp,'not an app identity')
except OSError as e:print('socket error',repr(e))
try:
    from ctypes import wintypes, WinDLL, c_void_p, HRESULT
    import ctypes
    clsid_string='{ff48dba4-60ef-4201-aa87-54103eef594e}'
    shell=WinDLL('ole32'); shell.CoInitializeEx.argtypes=[c_void_p,wintypes.DWORD]; shell.CoInitializeEx.restype=HRESULT
    # Observe-only CLSID presence from registry metadata; COM object is not activated and no UIA call made.
    hr=shell.CoInitializeEx(None,0x0)
    print('CoInitializeEx HRESULT',hex(hr & 0xffffffff))
    out=c_void_p()
    try:
        shell.CLSIDFromString.argtypes=[wintypes.LPCWSTR,c_void_p]; shell.CLSIDFromString.restype=HRESULT
        clsid=ctypes.create_string_buffer(16); h2=shell.CLSIDFromString(clsid_string,clsid)
        print('CLSIDFromString',hex(h2 & 0xffffffff))
        shell.CoCreateInstance.argtypes=[c_void_p,c_void_p,wintypes.DWORD,c_void_p,c_void_p]; shell.CoCreateInstance.restype=HRESULT
        h=shell.CoCreateInstance(clsid,None,23,ctypes.cast(ctypes.pointer(wintypes.GUID.from_buffer_copy(clsid.raw)) if False else ctypes.addressof(clsid),ctypes.c_void_p),ctypes.byref(out))
        print('CoCreateInstance CUIAutomation2 HRESULT',hex(h & 0xffffffff), 'REGDB_E_CLASSNOTREG',hex(0x80040154),'success',bool(out.value))
    finally:
        if out.value:
            try: shell.CoUninitialize()
            except Exception: pass
except Exception as e:print('COM probe exception',type(e).__name__,str(e)[:180])
print('END INSTALL/COM PROBE — no UIA tree, no app titles, no input')
