"""T-580 validated metrics/typed-failure surface only; Windows OCR runtime is not certified by these unit tests."""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import hashlib
import json
import sys
from unittest import TestCase, main

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'tools'))
import av_ocr_metrics as m


class OCRMetrics(TestCase):
    def test_exact_recall_no_error(self):
        self.assertEqual(m.observe('Export saved.','Export saved.'), {'cer':0.0,'character_bag_recall':1.0,'whitespace_word_bag_recall':1.0,'edit_distance_codepoints':0,'normalization':'none'})

    def test_unicode_codepoints_and_no_normalization(self):
        self.assertEqual(m.edit_distance('акт','акт'),0)
        self.assertEqual(m.cer('акт','актe'),1/3)
        self.assertEqual(m.edit_distance('e','é'),1)

    def test_substitution_known(self):
        self.assertEqual(m.cer('saved.', 'savod.'),1/6)
        self.assertEqual(m.whitespace_word_bag_recall('Export saved.','Export saved.'),1)
        self.assertLess(m.whitespace_word_bag_recall('Export saved.','Export'),1)

    def test_missing_word_not_recalled(self):
        self.assertEqual(m.character_bag_recall('abc','abc'),1.0)
        self.assertEqual(m.character_bag_recall('abc','cba'),1.0)
        self.assertEqual(m.whitespace_word_bag_recall('one two','one'),.5)

    def test_whitespace_counts_against_cer_not_word_bag(self):
        self.assertAlmostEqual(m.cer('one two','one  two'),1/7)
        self.assertEqual(m.whitespace_word_bag_recall('one two','one  two'),1.0)

    def test_empty_ground_truth_is_not_percentage(self):
        self.assertEqual(m.cer('', ''),0)
        self.assertIsNone(m.cer('', 'hallucinated'))
        self.assertIsNone(m.character_bag_recall('', ''))

    def test_repeated_characters_multiset_not_membership(self):
        self.assertEqual(m.character_bag_recall('aaa','a'),1/3)

    def test_unavailable_is_typed_and_never_fabricates_output(self):
        f=m.decode_failure('Windows.Media.Ocr','no bridge')
        self.assertEqual(f.code,'OCR_UNAVAILABLE')
        self.assertEqual(f.engine,'Windows.Media.Ocr')
        buf=StringIO()
        with redirect_stdout(buf): rc=m.main(['--reference','truth','--unavailable'])
        self.assertEqual(rc,20)
        obj=json.loads(buf.getvalue())
        self.assertEqual(obj['status'],'OCR_UNAVAILABLE'); self.assertIsNone(obj['metrics'])
        self.assertNotIn('truth',buf.getvalue())

    def test_observer_requires_hypothesis_not_reference_echo(self):
        buf=StringIO()
        with redirect_stdout(buf):rc=m.main(['--reference','truth'])
        self.assertEqual(rc,20)
        self.assertIsNone(json.loads(buf.getvalue())['metrics'])

    def test_synthetic_fixture_only_local_png(self):
        d=ROOT/'lab/tasks/T-580-evidence'
        img=(d/'synthetic-invoice.png').read_bytes()
        self.assertEqual(img[:8],b'\x89PNG\r\n\x1a\n')
        self.assertEqual(hashlib.sha256(img).hexdigest(),'747a8fa5b5ea889cce6d7f9ab10210031aae87985739976260f4ea55f14d3d02')
        report=json.loads((d/'ocr-result.json').read_text(encoding='utf-8'))
        self.assertEqual(report['status'],'OCR_UNAVAILABLE')
        self.assertIsNone(report['metrics'])
        self.assertIsNone(report['latency_warmup_excluded_ms'])
        self.assertTrue(report['ocr']['windows_ocr_api_query_succeeded'])
        self.assertEqual(report['ocr']['recognizer_available_languages'], ['en-US', 'ru'])
        self.assertIsNone(report['ocr']['real_ocr_text'])


if __name__=='__main__':main()
