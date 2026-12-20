"""Actual T608 first-pass measurement reconciliation. Hash verification, no OCR, no claims that uncounted snapshot is accepted."""
from pathlib import Path
import hashlib,json,collections,statistics
r=Path(__file__).resolve().parent; p=r/'root/ocr-root-results.json'; d=json.loads(p.read_text(encoding='utf8'))
print('status:',d['status'],'case jobs:',len(d['results']),'errors',len(d['errors']));print('render identifiability',[(x['tag'],x['whole_button_sha256'][:10],x['control_capture_size'],x['dpi'],x['tk_scaling'],x['actual_button_font']) for x in d['renders']]);
for x in d['results']:
    if x.get('exact_save_count',0)==5 or any(k in x['case'] for k in ('psm10','psm13','psm6','whitelist','model_osd','x4_lanczos','x6_sharp')):
        print(x['render'],x['case'], x.get('exact_save_count'),x.get('raw_values'),round(x.get('median_ms',-1),1))
# Group acceptance by exact method and sources
for x in sorted(d['results'],key=lambda x:(x['case'],x['render'])):
    if all(s['raw_stdout'].strip('\r\n')=='Save' for s in x['samples']) and x['render'] in ('native96_segoe10_light','native192_segoe10_light'):
        print('small_exact',x['render'],x['case'],x['raw_values'],x['median_ms'])
print('metrics_10',[(x['render'],x['case'],x['raw_values'],x['exact_save_count']) for x in sorted(d['results'],key=lambda x:(x['render'],x['case'])) if x['render']=='native96_segoe10_light' and x['case'] in ('raw_lstm_psm10','x4_lanczos_lstm_psm7','x6_lanczos_lstm_psm10','whitelist_psm10','raw_lstm_psm13','raw_lstm_psm11','x6_sharp_psm7','sharpen_lstm_psm10')]);print('raw exact-case-empty', [(x['render'],x['case']) for x in d['results'] if x['render']=='native96_segoe10_light' and not x['raw_values'][0].strip()]);
