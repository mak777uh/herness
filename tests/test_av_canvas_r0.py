"""T-650 stdlib HTML provenance, edit scoring and own evidence integrity; no browser IO."""
import sys,json,hashlib,struct
from pathlib import Path
from unittest import TestCase,main
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tools'));import av_canvas_probe as p


class CanvasOwnEvidence(TestCase):
 def test_own_canvas_js_is_paint_not_dom_text(self):
  s=p.own_html('canvas');self.assertIn('id="surface"',s);self.assertIn('getContext(\'2d\')',s);self.assertIn('fillText("Export Saved Invoice 2026"',s);self.assertIn('width="1000" height="260"',s);self.assertNotIn('><span>Export',s);self.assertEqual(s.count('>Export '),0)
 def test_separate_css_has_visible_text_node(self):
  s=p.own_html('css');self.assertIn('>Export Saved Invoice 2026</div>',s);self.assertNotIn('<script>',s);self.assertIn('font-size:38px',s)
 def test_html_escape_defeats_injected_markup(self):
  for text in ('<img src="external.test">','<script>','<b>'):
   s=p.own_html('canvas',text);self.assertEqual(s.count('</script></body></html>'),1);raw=s.split('</canvas><script>',1)[0].split('<canvas id="surface"',1)[0]+s.split('</script></body></html>',1)[0].split('</canvas><script>',1)[1].split('g.fillText(',1)[0];self.assertNotIn('<img ',raw);self.assertNotIn('<b>',raw);self.assertIn("g=c.getContext('2d')",s)
 def test_scores_real_edit_distances_and_casefold_contract(self):
  e='Export Saved Invoice 2026';self.assertEqual(p.lev('abc','abd'),1);self.assertEqual(p.lev('','a'),1);self.assertEqual(p.lev('a',''),1);self.assertEqual(p.lev('kitten','sitting'),3)
  good=p.score(e,e);self.assertTrue(good['exact_normalized']);self.assertEqual(good['CER'],0);self.assertEqual(good['WER_words'],0)
  sub=p.score('Export Saved Invoice 2027',e);self.assertEqual(sub['edit_distance'],1);self.assertFalse(sub['exact_normalized']);self.assertAlmostEqual(sub['CER'],1/len(e));self.assertAlmostEqual(sub['WER_words'],1/4)
  self.assertFalse(p.score('',e)['exact_normalized']);self.assertFalse(p.score(e,e+' extra')['exact_normalized']);self.assertEqual(p.lev('café','cafe'),1)
 def test_actual_measured_five_per_edge_style_twenty_or_more_claims_rejected(self):
  d=json.loads((ROOT/'lab/tasks/T-650-evidence/own-image-check.json').read_text(encoding='utf8'));rows=d['own_images'];self.assertEqual(len(rows),10);self.assertEqual({r['file'].split('-')[0] for r in rows},{'canvas','css'});self.assertEqual(len({r['file'] for r in rows}),10);self.assertEqual(sum(not r['warmup_record'] for r in rows),10);assert all(r['rc']==0 and r['CER']==0 and r['exact_normalized'] and r['ocr']==r['expected']==p.TEXT and r['native_ms_new']>0 and r['actual_browser_ms_original']>0 for r in rows);self.assertEqual(len({r['actual_sha'] for r in rows}),2);self.assertEqual(len({r['actual_sha'] for r in rows if r['file'].startswith('canvas')}),1)
  for r in rows:
   self.assertEqual(r['ocr'],p.TEXT);self.assertEqual(r['original_sha_value'],r['actual_sha']);path=ROOT/'lab/tasks/T-650-evidence/measured'/r['file'];b=path.read_bytes();self.assertEqual(hashlib.sha256(b).hexdigest(),r['actual_sha']);self.assertEqual(struct.unpack('>II',b[16:24]),(1040,420))
  raw=json.loads((ROOT/'lab/tasks/T-650-evidence/measured/results.json').read_text(encoding='utf8'));css=['p']*0;errored=[x for x in raw['runs'] if 'error' in x];self.assertEqual(len(errored),2);self.assertTrue(all('Chrome' in x['browser'] and 'FileExistsError' in x['error'] for x in errored));self.assertFalse(any('browser_rc' in x for x in errored))
 def test_no_external_url_in_own_html(self):
  s=p.own_html('canvas');self.assertNotIn('http://',s);self.assertNotIn('https://',s);self.assertNotIn('<script src=',s);self.assertNotIn('<img',s)
if __name__=='__main__':main()
