"""T-592 regression checks for explicit portable OCR measurement: actual result fixture and probe contract; no browser or live UI."""
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest import TestCase, main
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tools'))
import av_ocr_metrics as metrics

EVIDENCE=ROOT/'lab/tasks/T-592-evidence/tesseract-measurement.json'


class NativeMeasurements(TestCase):
    def test_01_real_ocr_output_not_placeholder(self):
        d=json.loads(EVIDENCE.read_text(encoding='utf-8'))
        self.assertEqual(d['samples'][0]['raw_output'],'Export saved. Invoice 2026.\r\n')
        self.assertEqual(d['reference'],'Export saved. Invoice 2026.')
        self.assertEqual(len(d['samples']),7)
        self.assertEqual(d['status'],'MEASURED_PORTABLE_TESSERACT_SYNTHETIC_PNG')

    def test_02_real_stdout_evaluated_without_normalization(self):
        d=json.loads(EVIDENCE.read_text(encoding='utf-8')); row=d['samples'][0]
        self.assertEqual(row['metrics'],metrics.observe(d['reference'],row['raw_output']))
        self.assertEqual(row['metrics']['edit_distance_codepoints'],2)
        self.assertAlmostEqual(row['metrics']['cer'],2/27)
        self.assertNotEqual(row['metrics']['cer'],0.0)  # CR/LF are not normalized away

    def test_03_observed_raw_control_preprocessing_and_runtime_provenance(self):
        d=json.loads(EVIDENCE.read_text(encoding='utf-8'))
        self.assertEqual(d['engine']['image_sha256'],'747a8fa5b5ea889cce6d7f9ab10210031aae87985739976260f4ea55f14d3d02')
        self.assertEqual(d['engine']['native_first_line'],'tesseract v5.4.0.20240606')
        self.assertEqual(d['engine']['lang'],'eng')
        self.assertEqual(d['engine']['diagnostic']['tesseract_command'],['tesseract.exe',str((ROOT/'lab/tasks/T-580-evidence/synthetic-invoice.png').resolve()),'stdout','-l','eng','--oem','3','--psm','3'])

    def test_04_measurements_are_positive_and_summary_matches(self):
        d=json.loads(EVIDENCE.read_text(encoding='utf-8')); xs=[r['ms_invocation_including_decode_inside_binding'] for r in d['samples']]; s=d['summary']
        self.assertTrue(all(isinstance(t,(float,int)) and t>0 for t in xs));self.assertEqual(s['repeat_count'],7);self.assertEqual(s['min_ms'],min(xs));self.assertEqual(s['max_ms'],max(xs));self.assertAlmostEqual(s['median_ms'],sorted(xs)[len(xs)//2])

    def test_05_non_identifying_diagnostic_retains_original_image_and_no_blackout(self):
        d=json.loads(EVIDENCE.read_text(encoding='utf-8'))
        self.assertEqual(d['engine']['diagnostic']['in_memory_png_roundtrip_band_extrema'],[[0,0],[0,0],[0,0]])
        self.assertNotEqual(d['samples'][0]['raw_output'],'')
        self.assertEqual(d['reference'],'Export saved. Invoice 2026.')

    def test_06_output_nonempty_and_crlf_metric_distinguishable(self):
        d=json.loads(EVIDENCE.read_text(encoding='utf-8')); actual=d['samples'][0]['raw_output']; bare=actual.rstrip('\r\n')
        self.assertEqual(actual,bare+'\r\n'); self.assertGreater(metrics.cer(d['reference'],actual),metrics.cer(d['reference'],bare));self.assertNotEqual(d['summary']['metrics'],metrics.observe(d['reference'],bare))


if __name__=='__main__':main()
