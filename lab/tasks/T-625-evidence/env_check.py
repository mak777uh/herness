import glob, os, sys, tkinter as tk
r = tk.Tk(); r.withdraw()
print("tk", r.tk.call("info", "patchlevel"))
fams = r.tk.call("font", "families")
print("font families", len(fams), "segoe ui" in [str(f).lower() for f in fams])
r.destroy()
base = os.environ.get("TEMP", "")
for pat in ("av-ocr-env-*/tesseract/tesseract.exe", "av-ocr-env-*/tesseract-extracted/tesseract.exe", "av-ocr-env-*/*/tesseract.exe"):
    hits = glob.glob(os.path.join(base, pat))
    if hits:
        print("tess", hits[:2])
try:
    import PIL
    print("PIL", PIL.__version__)
except Exception as e:
    print("no PIL", e)
