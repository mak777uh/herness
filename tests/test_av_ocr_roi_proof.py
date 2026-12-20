"""T-605 read-only raw evidence assertions: wrong reads stay wrong and preserved PNG/JSON agree."""
from pathlib import Path
import sys,json,hashlib
from unittest import TestCase,main
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tools'))
from av_ocr_metrics import observe
from av_ocr_roi import make_jobs
E=ROOT/'lab/tasks/T-605-evidence'
def load():return json.loads((E/'roi-results.json').read_text(encoding='utf-8'))
class Proof(TestCase):
    def test_01_manifest_has12_runs_six_per_language(self):
        d=load();self.assertEqual(len(d['cases']),12);self.assertEqual(len(d['errors']),0);self.assertEqual({k:sum(c['ocr_lang']==k for c in d['cases']) for k in ['eng','eng+rus']},{'eng':6,'eng+rus':6});self.assertEqual(set(c['size'] for c in d['cases']),{10});self.assertEqual(hashlib.sha256(Path(d['source']['manifest']).read_bytes()).hexdigest(),d['source']['manifest_sha256'])
    def test_02_real_metrics_selected_raw_stdout_extras_and_bytes(self):
        n=0
        for c in load()['cases']:
            for j in c['roi_candidates']:
                self.assertEqual(bytes.fromhex(j['raw_hex']).decode('utf-8'),j['raw_stdout']);self.assertEqual(observe(c['button_reference'],j['raw_stdout']),j['metrics_vs_button_raw']);self.assertGreater(j['ms'],0)
                if c['ocr_lang']!='eng':continue
                n+=1;raw=j['raw_stdout']
                expected=observe(c['button_reference'],raw);self.assertTrue(j['raw_cer']==expected['cer'] and j['raw_word_recall']==expected['whitespace_word_bag_recall']);self.assertNotEqual(expected['cer'],0);self.assertEqual(expected['whitespace_word_bag_recall'],0)
        self.assertEqual(n,180)
    def test_03_bad_binarization_not_success(self):
        d=load();c=next(c for c in d['cases'] if c['config_id']=='Segoe UI/10/light/eng');j=next(j for j in c['roi_candidates'] if j['family']=='lanczos3' and j['psm']==7);self.assertEqual(j['raw_stdout'],'___|\r\n');self.assertEqual(j['raw_cer'],1.5)
    def test_04_no_positive_or_normalized_substitute(self):
        d=load();allrows=[j for c in d['cases'] if c['ocr_lang']=='eng' for j in c['roi_candidates']];self.assertEqual(len(allrows),180)  # 36 distinct size10 English OCR PNGs x5 PSM;self.assertTrue(all(j['raw_cer']>=.75 for j in allrows));self.assertTrue(all(j['raw_word_recall']==0 for j in allrows));self.assertGreater(sum(not j['raw_stdout'] for j in allrows),49)
    def test_05_hash_mismatch_uses_same_processed_file_but_real_byte_dedup(self):
        d=load();groups={}
        for c in d['cases']:
            for j in c['roi_candidates']:groups.setdefault(j['processed_png'],set()).add(j['sha256'])
        self.assertEqual(len(groups),len(list((E/'images').glob('*.png'))));self.assertGreater(len({h for h in groups.values() for h in h}),36)
    def test_06_exact_table_notes_real_failure_and_line_break(self):
        rows=(E/'baseline-vs-roi.md').read_text(encoding='utf-8').splitlines();self.assertEqual(len(rows),16);self.assertEqual(sum(r.startswith('| ') for r in rows[4:]),12);self.assertIn('`a / `',rows[4]);self.assertIn('con \\|',rows[4]);self.assertEqual(observe('Save','a\r\n')['cer'],.75);self.assertEqual(observe('Save','—\r\n')['whitespace_word_bag_recall'],0)
    def test_07_empty_roi_real_and_original_hashes_match_current_bytes(self):
        c=next(c for c in load()['cases'] if c['config_id']=='Times/10/dark/eng');j=next(j for j in c['roi_candidates'] if j['family']=='native_roi' and j['psm']==7);self.assertEqual(j['raw_stdout'],'');self.assertEqual(j['raw_cer'],1.0);matrix=ROOT/'lab/tasks/T-600-evidence/matrix';s=json.loads((matrix/'ocr-scale-results.json').read_text(encoding='utf-8'));row=next(r for r in s['cases'] if r['key']==c['config_id']);self.assertEqual(hashlib.sha256((matrix/row['output']['png']).read_bytes()).hexdigest(),c['source_png_sha256'])
if __name__=='__main__':main()
