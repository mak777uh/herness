"""T-610 repeatability evidence checks plus exact Wilson math. No OCR or live UI on unit runs."""
import json,math,sys
from pathlib import Path
from unittest import TestCase,main
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tools'))
from av_ocr_robust import wilson,PSMS,SIZES,FONTS,THEMES,N
from av_ocr_metrics import observe
E=ROOT/'lab/tasks/T-610-evidence/measured'
class Robust(TestCase):
    def load(self):return json.loads((E/'robust-summary.json').read_text(encoding='utf8'))
    def test_01_wilson_zero_and_one_bounded_expected_formula(self):
        for hits in range(21):
            w=wilson(hits,20);p=hits/20;z=1.959963984540054;den=1+z*z/20;center=(p+z*z/40)/den;span=z*math.sqrt(p*(1-p)/20+z*z/1600)/den
            self.assertGreaterEqual(w['lower'],0);self.assertLessEqual(w['upper'],1);self.assertAlmostEqual(w['hit_rate'],p);self.assertAlmostEqual(w['upper'],min(1,center+span));self.assertAlmostEqual(w['lower'],max(0,center-span))
        with self.assertRaises(ValueError):wilson(21,20)
    def test_02_actual_sample_counts_complete_required_design(self):
        d=self.load();self.assertEqual(d['status'],'RECORDED_SIX_OWN_CAPTURES');self.assertEqual(d['errors'],[]);expected={(f,t) for f in FONTS for t in THEMES};self.assertEqual({(c['font'],c['theme']) for c in d['cases']},expected);self.assertEqual(len(d['cases']),6)
        for c in d['cases']:
            self.assertEqual(c['status'],'MEASURED');self.assertEqual(len(c['groups']),6);self.assertEqual(len(c['buttons_geometry']),3)
            for g in c['groups']:
                self.assertEqual(g['N'],20);self.assertEqual(len(g['runs']),20);self.assertEqual([k['run'] for k in g['runs']],list(range(1,21)));self.assertLessEqual(g['min_ms'],g['median_ms']);self.assertLessEqual(g['median_ms'],g['max_ms']);self.assertEqual(g['successes'],sum(x['exact_save_after_newline_only'] for x in g['runs']));self.assertEqual(g['wilson_95'],wilson(g['successes'],20));self.assertFalse(g['whitelist']);self.assertEqual(g['model'],'eng');self.assertEqual(g['oem'],1)
    def test_03_actual_captures_hash_pin_each_group(self):
        import hashlib
        d=self.load();seen={};ids=set()
        for c in d['cases']:
            batch=c['capture_png'];ids.add(c['id']);self.assertEqual(hashlib.sha256((E/batch).read_bytes()).hexdigest(),c['png_sha256']);self.assertNotIn(c['png_sha256'],seen);seen[c['png_sha256']]=c['id'];self.assertEqual(c['capture']['returned'],True);self.assertGreater(c['pixels_distinct'],100)
            for g in c['groups']:
                self.assertTrue(g['crop_png'].startswith(batch[:-4]));self.assertEqual(hashlib.sha256((E/g['crop_png']).read_bytes()).hexdigest(),g['crop_sha256']);self.assertGreaterEqual(g['ROI'][0],0);self.assertGreaterEqual(g['ROI'][1],0);self.assertGreater(g['ROI'][2],g['ROI'][0]);self.assertGreater(g['ROI'][3],g['ROI'][1])
        self.assertEqual(len(ids),6);self.assertEqual(len(seen),6)
    def test_04_each_raw_hex_matches_stdout_and_no_output_repaired(self):
        d=self.load()
        for c in d['cases']:
            for g in c['groups']:
                for s in g['runs']:
                    self.assertEqual(bytes.fromhex(s['raw_hex']).decode('utf8'),s['raw_stdout']);self.assertEqual(s['exact_save_after_newline_only'],s['raw_stdout'].strip('\r\n')=='Save');m=observe('Save',s['raw_stdout']);self.assertEqual(s['raw_cer'],m['cer']);self.assertEqual(s['raw_whitespace_word_bag_recall'],m['whitespace_word_bag_recall']);self.assertGreater(s['ms'],0)
    def test_05_size16_20_same_font_is_not_automatically_reliable(self):
        d=self.load();lookup={(c['font'],c['theme'],g['size_Tk_points'],g['PSM']):g for c in d['cases'] for g in c['groups']};dark16=lookup[('Segoe UI','dark',16,7)];self.assertEqual(dark16['successes'],0);self.assertEqual(set(dark16['raw_values']),{'Save |\r\n'});self.assertEqual(dark16['runs'][0]['raw_cer'],dark16['median_raw_cer']);self.assertEqual(observe('Save','Save |\r\n')['whitespace_word_bag_recall'],1);self.assertEqual(lookup[('Segoe UI','light',20,10)]['successes'],20)
    def test_06_zero_success_still_has_measured_latency_and_raw_cer(self):
        d=self.load();g=next(g for c in d['cases'] if c['font']=='Segoe UI' and c['theme']=='dark' for g in c['groups'] if g['size_Tk_points']==16 and g['PSM']==10);self.assertEqual(g['successes'],0);self.assertGreater(g['median_ms'],0);self.assertEqual(g['wilson_95']['hit_rate'],0);self.assertEqual(set(g['raw_values']),{'so |\r\n'});self.assertEqual(g['median_raw_cer'],1.5)
    def test_07_observed_pooling_complete_and_counts20(self):
        d=self.load();pm={(x['size_Tk_points'],x['PSM']):(x['hits'],x['N']) for x in d['pooled_by_size_PSM']};total=0
        for size in SIZES:
            for psm in PSMS:
                hits=sum(g['successes'] for c in d['cases'] for g in c['groups'] if g['size_Tk_points']==size and g['PSM']==psm);self.assertEqual(pm[(size,psm)],(hits,120));total+=hits
        self.assertEqual(total,sum(g['successes'] for c in d['cases'] for g in c['groups']));self.assertLess(total,12*120)
if __name__=='__main__':main()
