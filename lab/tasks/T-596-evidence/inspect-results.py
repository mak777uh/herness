from pathlib import Path
import json,hashlib
root=Path(__file__).resolve().parent
q=Path(__file__).resolve().parent
for f in ['verified-first-run.json','confirmation-copy.json','ui-ocr-measurement.json']:
    p=root/f; d=json.loads(p.read_text(encoding='utf-8'))
    print(f, list(d.keys())[:6], d.get('scope'),d.get('provenance'))
    if 'methods' in d:
        print('window', {k:d['native_window'][k] for k in ['title','label','button','label_class','button_class','button_bbox_xywh','label_bbox_pixels_nonempty_dark'] if k in d['native_window']}); v=d['methods']['printwindow'];print('summary',v['summary']);print('extrema',(v['capture'].get('rgb_extrema') or v['capture'].get('raw_extrema')),'n',v['capture'].get('distinct_rgb_values',v['capture'].get('distinct_colors')));print('sample',v['measurements'][0]);print('stderr',repr(v.get('stderr_sample')))
print((root/'confirmation-copy.json').read_text(encoding='utf-8')[:550])
print(hashlib.sha256((root/'ui-printwindow.png').read_bytes()).hexdigest(),hashlib.sha256((q/'ui-ocr-measurement.json').read_bytes()).hexdigest())
