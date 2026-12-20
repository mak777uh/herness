from pathlib import Path
import json
r=Path(__file__).resolve().parent; d=json.loads((r/'root/ocr-root-results.json').read_text(encoding='utf8'))
print('small controls',[(x['case'],x['exact_save_count'],x['raw_values'],round(x['median_ms'],1)) for x in d['results'] if x['render']=='native96_segoe10_light']);
print('all calls',sum(len(x['samples']) for x in d['results']),'returns',sum(len(x['samples']) for x in d['results'] if not x.get('error')));print('true success rows',sum(x['exact_save_count']==5 for x in d['results']));print('all osd errors',[(x['raw_values'],x['exact_save_count']) for x in d['results'] if x['case']=='model_osd_oem1_psm7']);
for tag in ['native96_segoe20_light','native96_segoe10_light','native192_segoe10_light','native192_segoe20_dark']:
    t=next(x for x in d['renders'] if x['tag']==tag);print(tag,t['tk_scaling'],t['dpi'],t['control_capture_size'],t['actual_button_font'],t['whole_button_sha256'][:12],repr(t['whole_roi_native']['raw_stdout']))
