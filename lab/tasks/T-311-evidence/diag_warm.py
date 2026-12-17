import sys, os
sys.path.insert(0, r'C:\111\herness-lab\tmp\T-311-root\bin')
import warm_room
print('ROOT',warm_room.ROOT,'PORT',warm_room.PORT)
w=warm_room.WarmRoom(8896)
try:
    w._initramfs(); print('INITRAMFS_OK')
except Exception as e:
    print('INITRAMFS_ERR',type(e).__name__,str(e)[:800])
try:
    print('IMAGE',w._image())
except Exception as e: print('IMAGE_ERR',type(e).__name__,str(e)[:400])
