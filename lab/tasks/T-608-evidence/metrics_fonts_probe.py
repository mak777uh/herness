"""Own local UI font geometry evidence; no external app windows or capture. Windows Tk GDI drawing only."""
import ctypes as C
from ctypes import wintypes as W
from pathlib import Path
import json,subprocess,sys
u=C.WinDLL('user32');g=C.WinDLL('gdi32');k=C.WinDLL('kernel32');k.GetCurrentProcessId.restype=W.DWORD
class SIZE(C.Structure):_fields_=[('cx',W.LONG),('cy',W.LONG)]
class TM(C.Structure):_fields_=[('tmHeight',W.LONG),('tmAscent',W.LONG),('tmDescent',W.LONG),('tmInternalLeading',W.LONG),('tmExternalLeading',W.LONG),('tmAveCharWidth',W.LONG),('tmMaxCharWidth',W.LONG),('tmWeight',W.LONG),('tmOverhang',W.LONG),('tmDigitizedAspectX',W.LONG),('tmDigitizedAspectY',W.LONG),('tmFirstChar',W.WCHAR),('tmLastChar',W.WCHAR),('tmDefaultChar',W.WCHAR),('tmBreakChar',W.WCHAR),('tmItalic',W.BYTE),('tmUnderlined',W.BYTE),('tmStruckOut',W.BYTE),('tmPitchAndFamily',W.BYTE),('tmCharSet',W.BYTE)]
g.CreateCompatibleDC.argtypes=[W.HDC];g.CreateCompatibleDC.restype=W.HDC
g.CreateFontW.argtypes=[C.c_int,C.c_int,C.c_int,C.c_int,C.c_int,W.DWORD,W.DWORD,W.DWORD,W.DWORD,W.DWORD,W.DWORD,W.DWORD,W.DWORD,W.LPCWSTR];g.CreateFontW.restype=W.HFONT
g.SelectObject.argtypes=[W.HDC,W.HGDIOBJ];g.SelectObject.restype=W.HGDIOBJ
g.DeleteObject.argtypes=[W.HGDIOBJ];g.DeleteObject.restype=C.c_int;g.DeleteDC.argtypes=[W.HDC];g.DeleteDC.restype=C.c_int
g.GetTextExtentPoint32W.argtypes=[W.HDC,W.LPCWSTR,C.c_int,C.POINTER(SIZE)];g.GetTextExtentPoint32W.restype=W.BOOL
g.GetTextFaceW.argtypes=[W.HDC,C.c_int,W.LPWSTR,C.c_int];g.GetTextFaceW.restype=C.c_int
g.GetTextMetricsW.argtypes=[W.HDC,C.POINTER(TM)];g.GetTextMetricsW.restype=W.BOOL
dc=g.CreateCompatibleDC(None);out={}
try:
  for px in [12,13,14,15,16,19,20,24,25,26,27,28,29,30,32,38,40,42,76,80]:
    for text in ['Save','Export saved. Invoice 2026.']:
      for fam in ['Consolas'] if text=='Save' else ['Segoe UI']:
        h=g.CreateFontW(-abs(px),0,0,0,400,0,0,0,1,0,0,0,0,fam);g.SelectObject(dc,h);sz=SIZE();g.GetTextExtentPoint32W(dc,text,len(text),C.byref(sz));buf=C.create_unicode_buffer(72);g.GetTextFaceW(dc,72,buf,72);tm=TM();g.GetTextMetricsW(dc,C.byref(tm));out[f'{fam} {px}px {text}']={'width':sz.cx,'height':sz.cy,'font':buf.value,'tm_height':tm.tmHeight,'tm_ascent':tm.tmAscent,'tm_descent':tm.tmDescent};g.DeleteObject(h)
finally:g.DeleteDC(dc)
p=Path(__file__).resolve().parent/'font-metrics.json';p.write_text(json.dumps({'method':'GDI GetTextExtentPoint32W on same local Windows font names; measured logical extent, not OCR ground truth','results':out},ensure_ascii=False,indent=2),encoding='utf8')
print('Save sizes',[(px,[(v['width'],v['height'],v['font']) for kk,v in out.items() if kk.startswith('Consolas '+str(px)+'px Save')][0]) for px in [12,13,14,15,16,19,20,24,25,26,27,28,29,30,32,38,40,42,76,80]])
print('label',out['Segoe UI 16px Export saved. Invoice 2026.'])
