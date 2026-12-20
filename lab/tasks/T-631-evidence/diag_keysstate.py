import ctypes as C
u=C.windll.user32
u.GetAsyncKeyState.restype=C.c_short
for name, vk in (("VK_LSHIFT",0xA0),("VK_RSHIFT",0xA1),("VK_LCONTROL",0xA2),("VK_LMENU",0xA4),("VK_RMENU",0xA5),("VK_CAPITAL",0x14),("VK_SHIFT",0x10),("VK_MENU",0x12),("VK_CONTROL",0x11)):
    print(name, "async", u.GetAsyncKeyState(vk), "key", u.GetKeyState(vk))
