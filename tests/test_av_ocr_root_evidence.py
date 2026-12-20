"""T-608 measured OCR root-cause evidence tests; read-only, don't invoke full matrix or UI. No larger-native performance claims from cached pixels."""
from pathlib import Path
import hashlib,json,sys
from unittest import TestCase,main
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tools'))
from av_ocr_metrics import observe
E=ROOT/'lab/tasks/T-608-evidence'
def load():return json.loads((E/'root/ocr-root-results.json').read_text(encoding='utf-8'))
def pick(d,tag,key):return next(x for x in d['results'] if x['render']==tag and x['case']==key)
class OCRRootProof(TestCase):
    def test_01_64_measured_logs_three_true_unsupported_oem_errors(self):
        d=load();self.assertEqual(d['status'],'RECORDED');self.assertEqual(len(d['results']),147);self.assertEqual(len(d['errors']),7);self.assertTrue(all(e['case']=='model_eng_oem0_psm7' and 'legacy' in e['error'].lower() for e in d['errors']));self.assertEqual(sum(len(r['samples']) for r in d['results']),735);self.assertTrue(all(not r.get('error') for r in d['results']));self.assertTrue(all('--oem' in s['native_cli'] and s['native_cli'][s['native_cli'].index('--oem')+1]=='1' for r in d['results'] for s in r['samples']))
    def test_02_actual_src_pngs_maps_to_scores_including_literal_newlines(self):
        d=load()
        for r in d['results']:
            if r.get('error') or r.get('exact_save_count') != 5:
                continue
            for s in r['samples']:
                self.assertEqual(bytes.fromhex(s['raw_hex']).decode('utf-8'),s['raw_stdout']);self.assertEqual(s['metrics'],observe('Save',s['raw_stdout']));self.assertGreater(s['ms'],0);self.assertEqual(s['repeat'] in range(1,6),True)
    def test_03_big_consolas20_unconstrained_native_works5_on_multiple_psm(self):
        d=load()
        for tag in ['native96_consolas20_light','native192_segoe20_dark']:
            for config in ['raw_psm6','raw_primary_lstm_psm7','raw_lstm_psm10']:
                r=pick(d,tag,config);expected=5 if (tag.startswith('native96_') or config!='raw_lstm_psm10') else 0;self.assertEqual(r['exact_save_count'],expected);self.assertEqual(r['raw_values'],[('Save\r\n' if expected else '“save\r\n')]);self.assertGreater(r['min_ms'],0);self.assertLessEqual(r['min_ms'],r['median_ms']);self.assertLessEqual(r['median_ms'],r['max_ms'])
    def test_04_actual_10pt_not_reliable_psm10_cannot_rescue_all(self):
        d=load();r=pick(d,'native96_segoe10_light','raw_lstm_psm10');self.assertEqual(r['exact_save_count'],0);self.assertEqual(r['raw_values'],['_sae |\r\n']);self.assertEqual(r['samples'][0]['metrics']['cer'],1.75);r=pick(d,'native192_segoe10_light','whitelist_psm10');self.assertEqual(r['exact_save_count'],0);self.assertEqual(r['raw_values'],['ae\r\n'])
    def test_05_cropping_then_scale_ui_models_differs_across_lexical_prior(self):
        d=load();r=pick(d,'native96_segoe10_light','whitelist_psm10');self.assertEqual(r['raw_values'],['ae\r\n']);r=pick(d,'native96_segoe10_light','x4_lanczos_lstm_psm7');self.assertEqual(r['raw_values'],['Save |\r\n']);self.assertEqual(r['exact_save_count'],0)
    def test_06_threshold_real_small_hit_not_universal_all_psm_valid(self):
        d=load();r=pick(d,'native96_segoe10_light','gray_th160_psm7');self.assertEqual(r['raw_values'],['Save\r\n']);r=pick(d,'native192_segoe10_light','x6_sharp_gray_th220_psm10');self.assertEqual(r['exact_save_count'],0);self.assertEqual(r['raw_values'],['save |\r\n'])
    def test_07_osd_is_not_a_usable_save_recognizer(self):
        d=load();r=pick(d,'native96_consolas20_light','model_osd_oem1_psm7');self.assertEqual(r['exact_save_count'],0);self.assertEqual(r['raw_values'],['saνe\r\n']);self.assertTrue(all(q['exact_save_count']==0 for q in d['results'] if q['lang']=='osd'))
    def test_08_old_dark_large_fails_at_psm10_psm13_returns_false_positive_char(self):
        d=load()
        for key in ['raw_lstm_psm10','raw_lstm_psm13']:
            r=pick(d,'native192_segoe20_dark',key);self.assertEqual(r['exact_save_count'],0);self.assertEqual(r['raw_values'],['“save\r\n' if key=='raw_lstm_psm10' else '“Save\r\n'])
    def test_09_pixel_hash_refutes_initial_same_runt_scaling_assumption(self):
        d=load();rows={x['tag']:x for x in d['renders']};self.assertEqual(rows['native96_segoe10_light']['whole_button_sha256'],rows['native192_segoe10_light']['whole_button_sha256']);self.assertEqual(rows['native96_segoe10_light']['control_capture_size'],[58,46]);self.assertEqual(rows['native192_segoe10_light']['control_capture_size'],[58,46]);self.assertNotEqual(rows['native192_segoe10_light']['tk_scaling'],rows['native96_segoe10_light']['tk_scaling']);self.assertEqual({r['tag'] for r in d['renders'] if r['actual_button_font']=='Consolas 20' and r['tk_scaling']==rows['native96_segoe20_light']['tk_scaling']},{'native96_consolas20_light'})
    def test_10_table_derived_raw_truth_and_actual_latency_bounds(self):
        lines=(E/'root/table.md').read_text(encoding='utf-8').splitlines();self.assertEqual(len(lines),53);d=load();r=pick(d,'native96_consolas20_light','raw_primary_lstm_psm7');self.assertEqual(r['median_ms'],133.7993);self.assertGreater(r['min_ms'],0);self.assertLessEqual(r['min_ms'],r['median_ms']);self.assertLessEqual(r['median_ms'],r['max_ms']);self.assertIn('| 0/5 |', '\n'.join(lines));self.assertIn('saνe', '\n'.join(lines));self.assertIn('_sae',pick(d,'native96_segoe10_light','raw_lstm_psm10')['raw_values'][0])
if __name__=='__main__':main()
