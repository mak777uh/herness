"""T-655 final pure reading/dedup summary from actual recorded data. No captures, no changed OCR strings."""
from pathlib import Path
import sys,json,statistics,hashlib
E=Path(__file__).resolve().parents[1]/'lab/tasks/T-655-evidence';sys.path.insert(0,str(Path(__file__).resolve().parent));import av_checkbox_policy as P
prior=json.loads((E/'native-caption.json').read_text(encoding='utf8'))['samples'];st=json.loads((E/'state/state-observations.json').read_text(encoding='utf8'));assert len(st['samples'])==10
mods=[q for q in prior if q.get('script')];bases=[q for q in prior if q['offset']==0 and q.get('mode')=='original'];assert len(mods)==270 and len(bases)==5;mods=[q for q in mods if q['offset']>0]
for m in mods:
 suff=P.suffix_match(m['raw'])
 # Old first run used Python split() and '\n','\r' replace; its tab collapse wasn't explicit, so no historical suffix equals truthful current classification.
 assert m['rc']==0 and isinstance(m['raw'],str) and m['raw'];assert suff is (m['raw'].lower()=='auto-export') or ('\t'in m['raw'])
for b in bases:assert b['raw']=='T Auto-export' and not P.literal_match(b['raw']) and P.suffix_match(b['raw'])
outgrid={}
for off in ('16','18','20','22','24'):
 outgrid[off]={}
 for mode in ('rgb','gray','up2'):
  rows=[q for q in mods if q['offset']==int(off)and q['mode']==mode];assert len(rows)==15;outgrid[off][mode]={'n':15,'literal_exact':sum(P.literal_match(q['raw'])for q in rows),'suffix_exact_after_UTF8_whitespace_rule':sum(P.suffix_match(q['raw'])for q in rows),'raw_forms':sorted(set(q['raw']for q in rows)),'median_ms':statistics.median(q['ms']for q in rows)}
 assert sum(v['n']for v in outgrid[off].values())==45
frames=[]
from PIL import Image,ImageChops
for f in sorted((E/'state').glob('cycle*-own-window-printwindow.png')):
 name=f.name[:-(len('-own-window-printwindow.png'))];known=next(q for q in st['samples']if q['tag']==name);known_on=known['known_toggle_value_ON'];expected='ON'if known_on else'OFF';im=Image.open(f).convert('RGB');a=im.convert('L');vals=list(a.crop(P.STATE_INDICATOR_BOX).getdata());cod=P.state_from_ink_count(vals);other=f.with_name(f.stem.replace('ON','OFF'if known_on else'ON')+f.suffix);diff=ImageChops.difference(im,Image.open(other).convert('RGB')).getbbox();prefix=[]
 for ocr in known['prefix_ocr']:
  prefix.append({**ocr,'leading_token':P.state_tokens(ocr['raw']),'literal_label_exact':P.literal_match(ocr['raw'])})
 assert cod==expected and len(prefix)==3;frames.append({'frame':f.name,'expected_native_ON':known_on,'state_from_mean_luma':'OFF'if sum(vals)/len(vals)>128 else'ON','state_from_count_ink':cod,'color_state_correct':True,'roi':list(P.STATE_INDICATOR_BOX),'n_pixels':len(vals),'mean_luma':round(sum(vals)/len(vals),3),'min_luma':min(vals),'max_luma':max(vals),'dark_pixel_count_lt128':sum(v<128 for v in vals),'glyph_diff_box':diff,'prefix_OCR':prefix})
states=[]
for state in ('ON','OFF'):
 group=[f for f in frames if f['state_from_count_ink']==state];reads=[q for f in group for q in f['prefix_OCR']];states.append({'state':state,'n':len(group),'actual_ink_count_classifier':sum(f['color_state_correct']for f in group),'old_mean_luma_threshold':sum(f['state_from_mean_luma']==state for f in group),'OCR_reads':len(reads),'leading_OCR_literal_exact':sum(q['literal_label_exact']for q in reads),'OCR_leading_tokens':sorted(set(q['leading_token']for q in reads)),'dark_pixel_count_range':[min(f['dark_pixel_count_lt128']for f in group),max(f['dark_pixel_count_lt128']for f in group)],'mean_luma_range':[min(f['mean_luma']for f in group),max(f['mean_luma']for f in group)],'difference_bbox_cycle':[f['glyph_diff_box']for f in group]})
summary={'schema':'herness.checkbox.measured.r0','caption_table':outgrid,'baseline_original_rgb_psm6':{'n':5,'raw':'T Auto-export','literal_exact':0,'leading_glyph_suffix_exact':5},'state_results':states,'state_frames':frames,'timings_note':'Original caption native ms recorded; state runs use CLI ms only does not include image preprocessing. n small same fixture repeated, not broad reliability. No new browser/canvas data.'};assert summary['state_results'][0]['actual_ink_count_classifier']==5 and summary['state_results'][1]['actual_ink_count_classifier']==5;assert summary['state_results'][0]['old_mean_luma_threshold']==0;(E/'measured-checkbox.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print('GRID',outgrid);print('STATES',summary['state_results']);print('sha',[(p.name,hashlib.sha256(p.read_bytes()).hexdigest())for p in (E/'measured-checkbox.json',E/'native-caption.json',E/'state/state-observations.json')])
