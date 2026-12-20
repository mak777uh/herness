"""T-636 read-only final audit + derived numeric table from measured rows. Does not alter original capture data."""
from pathlib import Path
import json,hashlib,sys
p=Path(__file__).resolve().parents[1]/'lab/tasks/T-636-evidence/attention-live.json';d=json.loads(p.read_text(encoding='utf8'));s=d['summary'];rows=d['rows'];assert s['returned']==20 and s['pairs']==19 and s['clock_ticks_total']==83 and s['full_target_change_events']==16 and s['full_outer_nonempty']==19 and s['B_outer_nonempty']==16 and s['B_diff_miss']==0 and s['C_background_routed']==0;assert not d['errors'];actual=[];proxy=[]
for q in rows:
 if 'target_OCR' in q:
  t=q['target_OCR'];exact=t['raw'] if 'raw' in t else t['text'];actual.append({'i':q['i'],'text':exact,'expected':t['expected'],'exact':exact==t['expected'],'period_extension_only':exact==t['expected']+'.','ms':t['seconds_ms']});assert exact==t['text'];t['punctuation_trim_exact_is_invalid_as_written']=True;t['raw_exact_match']=exact==t['expected'];t['raw_only_trailing_period_extra']=exact==t['expected']+'.'
 if 'A_background_triggered_target_ocr_as_baseline_proxy' in q:
  t=q['A_background_triggered_target_ocr_as_baseline_proxy'];proxy.append({'i':q['i'],'text':t['text'],'expected':t['expected'],'exact':t['text']==t['expected'],'ms':t['seconds_ms']})
report={'schema':'herness.attention.audit.r0','receipts':{'raw_exact':sum(x['exact'] for x in actual),'period_extension':sum(x['period_extension_only'] for x in actual),'n':len(actual),'samples':actual},'proxy_A_background':proxy,'measured_summary':s,'box_geometry_caveat':'Measured local_bbox_rel in raw rows remain correct observed boundary from buggy shape argument clipped to224 width and96 height. Raw local_tile counts for mask unaffected; do not invent corrected per-row rectangle or retime. Used for downstream cropped own window pixels containing text.','background_unknown':sum(x.get('C_unknown_tiles',0) for x in rows[1:])}
(p.parent/'attention-receipts.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print('sha256',hashlib.sha256(p.read_bytes()).hexdigest())
