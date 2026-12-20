import inspect
try:
    import dxcam
    print("create sig:", inspect.signature(dxcam.create))
    print(inspect.getsource(dxcam.create)[:1200])
except Exception as e:
    print("err", e)
