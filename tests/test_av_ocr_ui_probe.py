"""T-596 checks for captured own-window PNG evidence, not synthetic PIL text replacement or desktop capture."""
import hashlib
import json
from pathlib import Path
import sys
from unittest import TestCase,main
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tools'))
from av_ocr_metrics import observe
from av_ocr_ui_probe import TITLE,LABEL,BUTTON
E=ROOT/'lab/tasks/T-596-evidence'
OLD_SHA='cb223f947a247f3b134876782597193a47835a274a61696f8ed72bd6d3e792fb'
FINAL_SHA='694ea668506a569164b7540ef8132ae295267bb96065a275ed39046a84fff1d1'


def load(n='ui-ocr-measurement.json'):
    return json.loads((E/n).read_text(encoding='utf-8'))


class UIObservations(TestCase):
    def test_01_png_hash_is_fixed_and_matches_measured_pixels(self):
        self.assertEqual(hashlib.sha256((E/'ui-printwindow.png').read_bytes()).hexdigest(),FINAL_SHA)
        self.assertEqual(load()['methods']['printwindow']['output']['sha256'],FINAL_SHA)

    def test_02_raw_cap_ocr_has_both_real_controls(self):
        raw=(E/'ui-printwindow-1.txt').read_bytes()
        self.assertIn(b'Export saved. Invoice 2026.',raw);self.assertIn(b'Save',raw)
        self.assertEqual(raw,b'Export saved. Invoice 2026.\r\n\r\nSave\r\n')

    def test_03_native_crlf_diff_to_label_is_ten_phantom_whitespace_edits(self):
        raw=(E/'ui-printwindow-1.txt').read_bytes().decode('utf-8'); first=load()['methods']['printwindow']['measurements'][0]
        self.assertEqual(observe(LABEL,raw),first['metrics']['label'])
        self.assertEqual(first['metrics']['label']['cer'],10/27);self.assertEqual(first['metrics']['label']['edit_distance_codepoints'],10);self.assertEqual(first['metrics']['label']['whitespace_word_bag_recall'],1)
        self.assertEqual(observe(BUTTON,raw),first['metrics']['button']);self.assertEqual(observe(BUTTON,raw)['edit_distance_codepoints'],33)

    def test_04_blank_line_is_preserved_and_all_five_stdout_hex_matches(self):
        d=load();raw=(E/'ui-printwindow-1.txt').read_bytes();s=d['methods']['printwindow']['measurements']
        for i,x in enumerate(s,1):
            self.assertEqual((E/f'ui-printwindow-{i}.txt').read_bytes(),raw);self.assertEqual(x['raw_stdout_utf8_hex'],raw.hex())
        self.assertEqual(len(raw.splitlines()),3);self.assertEqual(s[0]['metrics']['label']['edit_distance_codepoints'],10)
        tail=raw.split(b'\r\n')[0].decode('ascii');self.assertEqual(tail,LABEL);self.assertLess(observe(LABEL,tail)['cer'],observe(LABEL,raw.decode('utf-8'))['cer'])

    def test_05_five_samples_ordered_positive_and_median_reported(self):
        d=load();vals=d['methods']['printwindow']['measurements'];times=[x['ms'] for x in vals];stat=d['methods']['printwindow']['summary']
        self.assertEqual([x['repeat'] for x in vals],[1,2,3,4,5]);self.assertTrue(all(x>0 for x in times))
        self.assertEqual(stat['median_ms'],sorted(times)[2]);self.assertEqual(stat['min_ms'],min(times));self.assertEqual(stat['max_ms'],max(times))

    def test_06_pixel_sample_is_nonuniform_and_actual_file_is_7426_bytes(self):
        d=load();cap=d['methods']['printwindow']['capture'];self.assertEqual(cap['raw_rect'],[640,204]);self.assertTrue(cap['returned'])
        self.assertEqual(cap['distinct_rgb_values'],522);self.assertEqual(cap['rgb_extrema'],[[0,255],[0,255],[0,255]]);self.assertGreater(cap['channel_mean'][0],200)
        self.assertEqual(len((E/'ui-printwindow.png').read_bytes()),7426)

    def test_07_black_bitblt_not_scored_as_ocr(self):
        d=load('verified-first-run.json');bb=d['methods']['bitblt'];self.assertTrue(bb['capture']['success']);self.assertTrue(bb['capture']['capture_path'][0]['returned'])
        self.assertEqual(bb['capture']['raw_extrema'],[[0,0],[0,0],[0,0]]);self.assertTrue(bb['capture']['uniform']);self.assertEqual(bb['ocr_status'],'OCR_UNAVAILABLE_INVALID_CAPTURE');self.assertIsNone(bb['output']);self.assertEqual(bb['measurements'],[]);self.assertFalse((E/'ui-bitblt.png').exists())

    def test_08_live_window_text_and_no_claim_of_title_in_client_capture(self):
        d=load();w=d['native_window'];self.assertEqual((w['title'],w['label_widget'],w['button_widget']),(TITLE,LABEL,BUTTON));self.assertEqual(w['label_class'],'Label');self.assertEqual(w['button_class'],'Button')
        self.assertIn('label_class',w);self.assertEqual(w['label_class'],'Label');self.assertEqual(d['environment']['cli_arguments'],['stdout','-l','eng','--oem','3','--psm','3']);self.assertEqual(d['environment']['normalization'],'none')

    def test_09_gdi_BGRA_raw_layout_not_rgb_and_positive_dpi_fit(self):
        # BGRX8 little-endian 0xff112233 maps RGB (0x11,0x22,0x33), unlike Image.frombytes('RGB', bytes) order.
        word=0xff112233;px=word.to_bytes(4,'little');self.assertEqual((px[2],px[1],px[0],px[3]),(0x11,0x22,0x33,0xff));self.assertEqual(list(px),[0x33,0x22,0x11,0xff])
        # Exact observed own-window dimensions (96dpi) allow fixture inside 640x204 client.
        d=load(); self.assertGreaterEqual(640,d['native_window']['button_bbox_xywh'][0]+d['native_window']['button_bbox_xywh'][2]);self.assertLessEqual(d['native_window']['button_bbox_xywh'][1]+d['native_window']['button_bbox_xywh'][3],204)

    def test_10_first_verified_run_not_mixed_with_final(self):
        d=load('verified-first-run.json');self.assertEqual(d['methods']['printwindow']['summary']['median_ms'],177.6619)
        self.assertEqual(d['methods']['printwindow']['output']['sha256'],OLD_SHA);self.assertEqual(hashlib.sha256((E/'verified-first-run.png').read_bytes()).hexdigest(),OLD_SHA)


if __name__=='__main__':main()
