import numpy as np
from PIL import Image
a = np.asarray(Image.open(r"C:\111\herness\lab\tasks\T-627-evidence\run\roi_f7_0.png"))
print("roi", a.shape, "min/max", a.min(), a.max())
# list probe frame files
import os
for f in sorted(os.listdir(r"C:\111\herness\lab\tasks\T-627-evidence")):
    if f.startswith("probe_frame_mut3"): print(f)
b = np.asarray(Image.open(r"C:\111\herness\lab\tasks\T-627-evidence\probe_changed_b.png")).astype(int)
print("b mean", b.mean(), "unique colors sample", np.unique(b.reshape(-1,3), axis=0)[:6])
