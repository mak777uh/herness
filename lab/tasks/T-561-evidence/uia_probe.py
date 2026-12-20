import ctypes, ctypes.wintypes as wt, winreg, json
class GUID(ctypes.Structure):
    _fields_ = [("Data1", wt.DWORD), ("Data2", wt.WORD), ("Data3", wt.WORD), ("Data4", ctypes.c_ubyte * 8)]
def guid(a,b,c,d): return GUID(a,b,c,(ctypes.c_ubyte*8)(*[int(d[i:i+2],16) for i in range(0,16,2)]))
ole32 = ctypes.WinDLL("ole32", use_last_error=True)
ole32.CoInitializeEx.argtypes = [ctypes.c_void_p, wt.DWORD]; ole32.CoInitializeEx.restype = ctypes.c_long
coinit = ole32.CoInitializeEx(None, 0) & 0xFFFFFFFF
ole32.CoCreateInstance.argtypes = [ctypes.POINTER(GUID), ctypes.c_void_p, wt.DWORD, ctypes.POINTER(GUID), ctypes.POINTER(ctypes.c_void_p)]
ole32.CoCreateInstance.restype = ctypes.c_long
out = {"co_initialize_ex_mta_hresult": "0x%08X" % coinit}
for name, clsid, data in (("CUIAutomation","FF48DBA4-60EF-4201-AA87-540905B7C0D2","AA87540905B7C0D2"), ("CUIAutomation8","E22AD333-BACD-4603-83F0-110C179F24F5","83F0110C179F24F5")):
    try:
        k = winreg.OpenKey(winreg.HKEY_CLASSES_ROOT, r"CLSID\{" + clsid + "}")
        out[name + "_registry"] = winreg.QueryValue(k, None)
    except OSError as e:
        out[name + "_registry"] = "missing: " + str(e)
    p = ctypes.c_void_p()
    hr = ole32.CoCreateInstance(ctypes.byref(guid(int(clsid[0:8],16), int(clsid[9:13],16), int(clsid[14:18],16), data)), None, 1, ctypes.byref(guid(0x30CBE57D, 0xD9D0, 0x452A, "AB130C7A5AC13B7A")), ctypes.byref(p))
    out[name + "_cocreate_hresult"] = "0x%08X" % (hr & 0xFFFFFFFF)
    out[name + "_ptr_nonzero"] = bool(p.value)
print(json.dumps(out, indent=1))
