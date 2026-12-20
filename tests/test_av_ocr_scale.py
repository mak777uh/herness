"""T-600 retained own-window PNG captures and bilingual/small-label error controls; no live UI in unit runs."""
import sys,json,hashlib,zipfile
from pathlib import Path
from unittest import TestCase,main
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tools'))
from av_tk_ocr_matrix import make_cases,FAMILIES,SIZES,THEMES,LANGS,RULABEL,RUBUTTON
from av_ocr_metrics import observe
E=ROOT/'lab/tasks/T-600-evidence'

def rows():return json.loads((E/'matrix/ocr-scale-results.json').read_text(encoding='utf-8'))
def timings():return {x['key']:x for x in json.loads((E/'repeat/repeat-timings.json').read_text(encoding='utf-8'))}
class OCRScale(TestCase):
    def test_01_native_36_configs_combine_all_dimensions(self):
        d=rows();expected=[c['key'] for c in make_cases(None)];self.assertEqual(len(expected),36);self.assertEqual([c['key'] for c in d['cases']],expected);self.assertFalse(d['errors']);self.assertEqual(d['environment']['available_langs'],['eng','rus']);self.assertEqual(d['environment']['pillow'],'13.0.0');self.assertIn('5.4.0.20240606',d['environment']['native_version'])
    def test_02_each_case_retains_a_measured_tk_png_with_hash(self):
        d=rows()
        for c in d['cases']:
            with self.subTest(c=c['key']):
                self.assertEqual(c['status'],'MEASURED_FULL_CLIENT_CAPTURE');self.assertEqual(c['capture']['method'],'printwindow');self.assertTrue(c['capture']['returned']);self.assertEqual(c['output']['png'],(E/'matrix'/c['output']['png']).name)
                self.assertEqual(hashlib.sha256((E/'matrix'/c['output']['png']).read_bytes()).hexdigest(),c['output']['sha256'])
                self.assertGreater(c['capture']['distinct_rgb_values'],256);self.assertFalse(c['capture']['uniform']);self.assertEqual(c['observed_window']['label_class'],'Label');self.assertEqual(c['observed_window']['button_class'],'Button')
    def test_03_primary_measurement_uses_actual_nonempty_stdout_and_no_hidden_replacement(self):
        d=rows()
        for c in d['cases']:
            s=c['samples'][0];self.assertGreater(len(s['raw_stdout']),0);self.assertEqual(bytes.fromhex(s['raw_stdout_utf8_hex']).decode('utf-8'),s['raw_stdout']);self.assertIn('Export saved. Invoice 2026.',s['raw_stdout']);self.assertEqual(s['views']['raw_whole_client_vs_component']['label'],observe(c['label'],s['raw_stdout']));self.assertEqual(s['views']['raw_whole_client_vs_component']['button'],observe(c['button'],s['raw_stdout']))
    def test_04_real_english_buttons_miss_at_small_size(self):
        d=rows();small=[c for c in d['cases'] if c['size']==10 and c['ocr_lang']=='eng'];self.assertEqual(len(small),6);exact=[c['key'] for c in small if c['samples'][0]['views']['raw_whole_client_vs_component']['button']['cer']==0];self.assertEqual(exact,[]);self.assertIn('con |',d['cases'][0]['samples'][0]['raw_stdout']);self.assertIn('so',[c['samples'][0]['raw_stdout'] for c in small if c['family']=='Consolas' and c['theme']=='light'][0])
    def test_05_high_contrast_button_words_sometimes_correct_native_russian(self):
        d=rows();good=[c for c in d['cases'] if c['ocr_lang']=='eng+rus' and c['size']>10 and c['theme']=='light'];self.assertEqual(len(good),6)
        self.assertEqual(sum('\r\n'+RUBUTTON+'\r\n' in c['samples'][0]['raw_stdout'] for c in good),5)
        bad=[c for c in good if '‘' in c['samples'][0]['raw_stdout']];self.assertEqual([c['key'] for c in bad],['Times/14/light/eng+rus']); self.assertEqual(bad[0]['samples'][0]['views']['raw_whole_client_vs_component']['button']['cer'],3.7777777777777777)
    def test_06_mixed_control_has_real_russian_output_and_label_miss(self):
        # Russian is shown in the public proof only where requested, not claimed under English-only Tesseract.
        d=rows();r=d['cases'][1];self.assertEqual((r['text_lang'],r['ocr_lang']),( 'russian','eng+rus'));self.assertIn('Экспорт',r['label']);self.assertIn('‘',r['samples'][0]['raw_stdout']);self.assertLess(r['samples'][0]['views']['raw_whole_client_vs_component']['label']['whitespace_word_bag_recall'],1);self.assertAlmostEqual(r['samples'][0]['views']['raw_whole_client_vs_component']['label']['character_bag_recall'],4/7)
    def test_07_raw_whole_client_metrics_not_inline_proxy(self):
        c=rows()['cases'][4];s=c['samples'][0];self.assertEqual(s['raw_stdout'],'Export saved. Invoice 2026.\r\n\r\nSave\r\n');self.assertAlmostEqual(s['views']['raw_whole_client_vs_component']['label']['cer'],10/27);self.assertAlmostEqual(s['views']['inline_view']['label']['cer'],7/27)
        self.assertEqual(s['views']['raw_whole_client_vs_component']['label']['whitespace_word_bag_recall'],1.0);self.assertEqual(s['views']['raw_whole_client_vs_component']['label']['character_bag_recall'],1);self.assertNotEqual(s['views']['raw_whole_client_vs_component']['button']['cer'],0)
    def test_08_independent_timing_replays_match_saved_stdout_all_36(self):
        d=rows();t=timings();all_cases=d['cases'];self.assertEqual(len(t),36)
        for c in all_cases:
            s=c['samples'][0];r=t[c['key']];self.assertEqual(len(r['repetitions']),3);self.assertNotEqual(s['ms'],r['repetitions'][0]['ms']);self.assertTrue(all(x['raw_stdout']==s['raw_stdout'] for x in r['repetitions']));self.assertEqual(r['median_ms'],sorted(x['ms'] for x in r['repetitions'])[1])
    def test_09_report_rows_derived_from_retained_observed_controls(self):
        lines=(E/'table.md').read_text(encoding='utf-8').splitlines();self.assertEqual(len(lines),38);self.assertTrue(lines[0].startswith('| Font |'));self.assertIn(RUBUTTON,lines[7]);self.assertIn('con \\|',lines[2]);self.assertIn('`Export saved. Invoice 2026. / =`',lines[32]);self.assertEqual(sum(line.startswith('| ') for line in lines[2:]),36)
    def test_10_bundle_contains_nonempty_observed_png_and_results_not_all_synthetic_black(self):
        z=zipfile.ZipFile(E/'T-600-matrix.zip');names=z.namelist();self.assertEqual(sum(x.endswith('.png') for x in names),36);self.assertEqual(z.read('matrix/ocr-scale-results.json'),(E/'matrix/ocr-scale-results.json').read_bytes());self.assertEqual(z.read('table.md'),(E/'table.md').read_bytes());self.assertTrue(z.testzip() is None)
        for n in [x for x in names if x.endswith('.png')]:
            content=z.read(n);self.assertGreater(len(content),1024);self.assertEqual(content[:8],b'\x89PNG\r\n\x1a\n')

if __name__=='__main__':main()
