from pathlib import Path
import json,hashlib,statistics
r=Path(__file__).resolve().parent;d=json.loads((r/'root/ocr-root-results.json').read_text(encoding='utf8'))
assert d['status']=='RECORDED'
rows=d['results'];bad_renders=[x for x in d['renders'] if 'segoe10' in x['tag'] or 'consolas20' in x['tag'] or 'dark' in x['tag']]
print('renders',[(x['tag'],x['control_capture_size'],x['actual_button_font'],x['whole_button_sha256'][:12]) for x in bad_renders]);print('attempts',len(rows),'success5',sum(x['exact_save_count']==5 for x in rows),'errors',d['errors']);print('total OCR measured',sum(len(j['samples']) for j in rows));
md=['| Actual Tk render (same bitmap) | OCR config (eng/rus/osd; OEM; PSM; whitespace rules) | Exact Save over 5 raw outputs | Raw responses | Median ms |','|---|---|---|---|---:|']
for tag in ['native96_consolas20_light','native192_segoe20_dark','native96_segoe10_light']:
    for x in rows:
        if x['render']!=tag:continue
        if x['case'] not in ('raw_primary_lstm_psm7','raw_lstm_psm10','raw_lstm_psm11','raw_lstm_psm13','raw_psm6','whitelist_psm7','whitelist_psm10','model_osd_oem1_psm7','sharpen_lstm_psm7','invert_lstm_psm7','x4_lanczos_lstm_psm7','x6_lanczos_lstm_psm7','x6_sharp_psm7','gray_th160_psm7','gray_th220_psm7','x4_sharp_gray_th160_psm7','x6_sharp_gray_th220_psm10'):continue
        vals=' / '.join(sorted({s['raw_stdout'].strip() or 'empty' for s in x['samples']})).replace('|','\\|')
        md.append('| '+tag+' | '+x['case']+' | '+str(x['exact_save_count'])+'/5 | '+vals+' | '+str(round(x['median_ms'],1))+' |')
(r/'table.md').write_text('\n'.join(md)+'\n',encoding='utf8')
# native96 Consolas20 vs native larger? Note first native96 Consolas20 whole-button is actual 95x64 vs Segoe20 90x73. Capture & OCR outputs raw 5/5.
for x in rows:
    if x['render'] in ('native192_segoe20_dark','native96_segoe20_light') and x['case'].startswith('raw_'):
        print('light/dark equivalent source',x['render'],x['case'],x['exact_save_count'],x['raw_values'],round(x['median_ms'],1))
