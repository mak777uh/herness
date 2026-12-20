"""T-655 ≥8 pure stdlib policy/normalization + measured own fixture data checks; no GUI/capture/OCR processes."""
from pathlib import Path
from unittest import TestCase,main
import json,sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tools'));import av_checkbox_policy as p


class CheckboxPolicy(TestCase):
 def test_literal_exact_caption_rejects_leading_ocr_marks(self):
  self.assertTrue(p.literal_match('Auto-export'));self.assertFalse(p.literal_match('T Auto-export'));self.assertFalse(p.literal_match('\u2018Auto-export'));self.assertFalse(p.literal_match('Auto export'))
 def test_known_prefixes_removed_only_as_explicit_normalization(self):
  for s in ('T Auto-export','F Auto-export','IT Auto-export','it  auto-export',' t\nauto-export '.replace('\n',' ')):
   self.assertTrue(p.suffix_match(s));self.assertEqual(p.strip_leading_glyph(s).lower(),'auto-export')
 def test_suffix_non_identifier_whitespace_case_but_not_text_corruption_normalization(self):
  self.assertTrue(p.suffix_match('  AUTO-exporT\n'));self.assertFalse(p.suffix_match('T Auto export'));self.assertFalse(p.suffix_match(''));self.assertFalse(p.suffix_match('Auto-export',expected=''))
 def test_token_signal_is_advisory_case_and_unknown(self):
  for s in ('T Auto-export','t something','F Auto-export','f x','IT reading','it chinese'):self.assertEqual(p.state_tokens(s),'OFF')
  for s in ('','Auto-export','Auto-export T','✔ Auto-export','Image T'):self.assertEqual(p.state_tokens(s),'UNKNOWN')
 def test_ambiguous_legit_label_suffix_can_false_match_so_whitelist_required(self):
  for s in ('True','true','False'):self.assertEqual(p.strip_leading_glyph(s),'');self.assertFalse(p.suffix_match(s))
  for s in ('true Auto-export','it Auto-export'):self.assertTrue(p.suffix_match(s))
  self.assertEqual(p.strip_leading_glyph('True'),'')
  self.assertTrue(p.suffix_match('True Auto-export'))
  self.assertFalse(p.suffix_match('True Auto-export','Auto-export or false'))
  self.assertEqual(p.strip_leading_glyph('False',expected='Auto-export'),'')
  self.assertTrue(p.suffix_match('Auto-export',expected='Auto-export'));self.assertFalse(p.suffix_match('True',expected='False'))
 def test_center_ink_rule_uses_count_not_mean_dim_spot(self):
  self.assertEqual(p.state_from_ink_count([255]*35),'OFF');self.assertEqual(p.state_from_ink_count([180]*35),'OFF');self.assertEqual(p.state_from_ink_count([0,26,29,4,0,26,29]+[255]*28),'ON');self.assertEqual(p.state_from_ink_count([0]*7),'UNKNOWN');self.assertEqual(p.state_from_ink_count([0]*8+[255]*27),'ON');self.assertEqual(p.state_from_ink_count([0]*7+[255]*28),'UNKNOWN');self.assertEqual(p.state_from_ink_count([0]*8+[200]*27),'ON') # calibrated threshold only; mean-luma policy rejected on actual sample
 def test_invalid_or_empty_pixels_not_recognized(self):
  for v in ([],[True]*35,[100.5]*49,[-1]*35,[256]*35,[None]*35):self.assertEqual(p.state_from_ink_count(v),'UNKNOWN')
 def test_state_unknown_when_ocr_only_clean_caption_without_indicator_evidence(self):
  self.assertEqual(p.state_tokens('Auto-export'),'UNKNOWN');self.assertEqual(p.state_tokens('T Auto-export'),'OFF');self.assertEqual(p.state_from_ink_count([255]*35),'OFF');self.assertNotEqual(p.state_tokens('Auto-export'),p.state_from_ink_count([255]*35))
 def test_actual_raw_caption_grid_verifies_44_100_tokens_not_normalization_falseclaim(self):
  E=ROOT/'lab/tasks/T-655-evidence';d=json.loads((E/'measured-checkbox.json').read_text(encoding='utf8'));g=d['caption_table'];raw=json.loads((E/'native-caption.json').read_text(encoding='utf8'))['samples'];mods=[q for q in raw if q.get('script') and q['offset']>0];base=[q for q in raw if q.get('mode')=='original'];self.assertEqual(len(mods),225);self.assertEqual(len(base),5);self.assertTrue(all(q['raw']=='T Auto-export' and q['literal_exact'] is False and q['suffix_exact'] is True for q in base));
  for off in (16,18,20):
   for mode in ('rgb','gray'):
    for psm in (6,7,11):
     v=[q for q in mods if(q['offset'],q['mode'],q['psm'])==(off,mode,psm)];self.assertEqual(len(v),5);self.assertEqual({q['raw'] for q in v},{'\u2018Auto-export'});self.assertTrue(all(q['literal_exact'] is False and q['suffix_exact'] is False and q['rc']==0 for q in v));self.assertEqual(g[str(off)][mode]['literal_exact'],0)
   self.assertEqual(g[str(off)]['up2']['literal_exact'],15);self.assertEqual(g[str(off)]['up2']['n'],15)
  for off in (22,24):
   for mode in ('rgb','gray','up2'):self.assertEqual(g[str(off)][mode]['literal_exact'],15);self.assertTrue(all(q['raw']=='Auto-export' and q['suffix_exact'] is True for q in mods if(q['offset'],q['mode'])==(off,mode)))
 def test_actual_on_off_separate_evidence_old_mean_rejected_and_tokens_not_equal_meaning(self):
  d=json.loads((ROOT/'lab/tasks/T-655-evidence/measured-checkbox.json').read_text(encoding='utf8'));self.assertEqual(len(d['state_frames']),10);on=[q for q in d['state_frames'] if q['expected_native_ON']];off=[q for q in d['state_frames'] if not q['expected_native_ON']];self.assertEqual(len(on),5);self.assertEqual(len(off),5);self.assertTrue(all(q['dark_pixel_count_lt128']==15 and q['state_from_count_ink']=='ON' and q['color_state_correct'] and q['state_from_mean_luma']=='OFF' for q in on));self.assertTrue(all(q['state_from_count_ink']=='OFF' and q['state_from_mean_luma']=='OFF' and q['dark_pixel_count_lt128']==0 for q in off));self.assertEqual([x['raw'] for x in on[0]['prefix_OCR']],['Auto-export']*3);self.assertEqual([x['raw'] for x in off[0]['prefix_OCR']],['T Auto-export']*3);self.assertEqual(d['state_results'][0]['OCR_leading_tokens'],['UNKNOWN']);self.assertEqual(d['state_results'][1]['OCR_leading_tokens'],['OFF']);self.assertEqual(d['state_results'][0]['leading_OCR_literal_exact'],15);self.assertEqual(d['state_results'][1]['leading_OCR_literal_exact'],0)
if __name__=='__main__':main()
