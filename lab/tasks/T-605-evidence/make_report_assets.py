from pathlib import Path
import json,statistics
r=Path(__file__).resolve().parent;d=json.loads((r/'roi-results.json').read_text(encoding='utf8'));a=d['cases'];print('cases',len(a),'jobs',sum(len(x['roi_candidates']) for x in a)); print('errors',d['errors'])
print('baseline to ROI psm same table:')
for c in a:
    k=c['config_id'];q=c['roi_candidates'];print(k,repr(c['button_reference']));print(' whole',round(c['baseline_whole_client']['metrics']['cer'],3),round(c['baseline_whole_client']['metrics']['whitespace_word_bag_recall'],3));print(' roi',[(x['psm'],x['raw_stdout'].strip('\r\n'),round(x['raw_cer'],3),round(x['raw_word_recall'],3)) for x in q if x['family']=='native_roi' and x['psm'] in (6,7,11,12)])
print('all variant exact zero',sum(v['zero_raw_cer'] for v in d['variants'].values()),'of',sum(len(x['roi_candidates']) for x in a));print('exact stripped',sum(v['stripped_crlf_exact_button_only'] for v in d['variants'].values()))
print('no empty variants',[(k,v['empty_output']) for k,v in d['variants'].items() if v['empty_output']==0]);print('selected rows summary')
rows=['| Source key | Actual baseline raw whole output | Raw button CER | Raw button word recall | ROI PSM7 native output | ROI raw CER | ROI raw word recall |','|---|---|---:|---:|---|---:|---:|'];
# Escape actual newlines to dots (format not OCR), every extra char stays in raw counts.
def show(t):return t.replace('\r\n',' / ').replace('\n',' / ').replace('|','\\|')
for c in a:
    x=next(z for z in c['roi_candidates'] if z['family']=='native_roi' and z['psm']==7);m=c['baseline_whole_client']['metrics'];
    rows.append(f'| {c["config_id"]} | `{show(c["baseline_whole_client"]["raw_stdout"])}` | {m["cer"]:.3f} | {m["whitespace_word_bag_recall"]:.3f} | `{show(x["raw_stdout"])}` | {x["raw_cer"]:.3f} | {x["raw_word_recall"]:.3f} |')
(r/'baseline-vs-roi.md').write_text('Label/button raw output below is verbatim apart from visual line break notation and Markdown pipe escaping, not score preprocessing.\n\n'+'\n'.join(rows)+'\n',encoding='utf8')
# tests use exact output and honest score, plus compare same-case baseline and ROI on all 180 pairs.
print('first example',c['config_id'],r/'baseline-vs-roi.md')
