import ctypes as C, time
u=C.windll.user32
print("GetCapture:", u.GetCapture())
print("GetDoubleClickTime:", u.GetDoubleClickTime())
print("SwapMouseButton state:", u.GetSystemMetrics(23))
print("Cursor visible?", u.GetCursor())
