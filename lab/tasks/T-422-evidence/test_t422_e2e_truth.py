import json, os, sys, tempfile, time, unittest, importlib
from pathlib import Path
ROOT = Path(r'C:\111\herness')
sys.path.insert(0, str(ROOT))
from core.lead_cycle import Check, summarize, render_markdown
import bin.lead_cycle as lc

def write_result(base: Path, stamp: str, data: dict):
    d = base / stamp
    d.mkdir(parents=True, exist_ok=True)
    p = d / 'result.json'
    p.write_text(json.dumps(data, ensure_ascii=False), encoding='utf-8')
    return p

def row(verdict='PASS', kind='ok', **kw):
    r = {'index': 1, 'task': 't', 'answer': 'a', 'verdict': verdict, 'kind': kind}
    r.update(kw)
    return r

class T422(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix='t422-'))
        self.base = self.tmp / 'results' / 'E2E-PERIODIC'

    def tearDown(self):
        import shutil; shutil.rmtree(self.tmp, ignore_errors=True)

    def test_missing_is_not_run(self):
        r = lc._e2e_overall(self.tmp)
        self.assertEqual(r['status'], 'not_run'); self.assertFalse(r['ok']); self.assertTrue(r['degraded'])

    def test_fresh_pass_ok(self):
        write_result(self.base, '20261219-120000', {'stamp': '20261219-120000', 'verdict': 'PASS', 'rows': [row(), row()]})
        r = lc._e2e_overall(self.tmp)
        self.assertEqual(r['status'], 'ok'); self.assertTrue(r['ok']); self.assertFalse(r['degraded'])
        self.assertEqual(r['chosen']['rows'], 2)

    def test_fresh_fail_beats_newer_pass_other_stamp(self):
        # old PASS result but mtime newer? use explicit mtimes: pass is newest by mtime but fail content
        p_ok = write_result(self.base, '20261219-110000', {'stamp': '20261219-110000', 'verdict': 'PASS', 'rows': [row()]})
        p_fail = write_result(self.base, '20261219-120000', {'stamp': '20261219-120000', 'verdict': 'FAIL', 'rows': [row('FAIL', 'fail')]})
        now = time.time()
        os.utime(p_ok, (now - 60, now - 60))
        os.utime(p_fail, (now - 120, now - 120))
        r = lc._e2e_overall(self.tmp)
        self.assertEqual(r['status'], 'fail', r)
        self.assertFalse(r['ok'])
        self.assertEqual(r['chosen']['ident']['stamp_dir'], '20261219-120000')

    def test_row_level_fail_and_aborted_and_empty_rows_are_not_green(self):
        write_result(self.base, '20261219-100000', {'stamp': '20261219-100000', 'verdict': 'PASS', 'rows': [row('PASS'), row('FAIL', 'fail')]})
        r = lc._e2e_overall(self.tmp)
        self.assertEqual(r['status'], 'fail', r)
        for i, data in enumerate([
            {'stamp': 'a', 'status': 'ABORTED_BEFORE_TASKS', 'rows': []},
            {'stamp': 'b', 'rows': []},
            {'stamp': 'c', 'verdict': 'PASS', 'rows': [row('PASS', 'ok', delivery_failed=True)]},
            {'stamp': 'd', 'verdict': 'UNKNOWN', 'rows': [row()]},
        ]):
            t = self.tmp / f'case{i}'; base = t / 'results' / 'E2E-PERIODIC'
            write_result(base, data['stamp'], data)
            r = lc._e2e_overall(t)
            self.assertEqual(r['status'], 'fail', (data, r.get('chosen', {}).get('reasons')))
            self.assertFalse(r['ok'])

    def test_stale_pass_is_warn_not_ok(self):
        p = write_result(self.base, '20261219-000000', {'stamp': '20261219-000000', 'verdict': 'PASS', 'rows': [row()]})
        old = time.time() - 5 * 3600
        os.utime(p, (old, old))
        r = lc._e2e_overall(self.tmp)
        self.assertEqual(r['status'], 'stale', r); self.assertFalse(r['ok']); self.assertTrue(r['degraded'])
        self.assertEqual(r['chosen']['age_h'] > 2.0, True)

    def test_identity_content_not_only_mtime(self):
        # corrupt json is never green even with fresh mtime and newest file
        p_good = write_result(self.base, '20261219-110000', {'stamp': '20261219-110000', 'verdict': 'PASS', 'rows': [row()]})
        bad = self.base / '20261219-120000'; bad.mkdir(parents=True, exist_ok=True)
        p_bad = bad / 'result.json'; p_bad.write_text('{ broken', encoding='utf-8')
        now = time.time(); os.utime(p_good, (now - 50, now - 50)); os.utime(p_bad, (now, now))
        r = lc._e2e_overall(self.tmp)
        self.assertEqual(r['status'], 'fail', r)
        self.assertIn(r['chosen'].get('reason'), ('unreadable', None), r['chosen'])
        self.assertFalse(r['ok'])
        ids = r['identities']
        self.assertTrue(all(len(x['sha256']) == 64 for x in ids if x.get('sha256')))
        self.assertTrue(any(x['stamp'] == '20261219-110000' for x in ids))

    def test_check_summary_semantics(self):
        c = summarize([Check('root', True, 'info', 'ok'), Check('e2e', True, 'ok', 'fine'), Check('ui', False, 'warn', 'degraded')])
        self.assertTrue(c['ok']); self.assertFalse(c['green']); self.assertEqual(c['status'], 'DEGRADED')
        self.assertEqual([x['id'] for x in c['degraded']], ['ui'])
        c2 = summarize([Check('root', True, 'info', 'ok'), Check('e2e', False, 'fail', 'bad')])
        self.assertFalse(c2['ok']); self.assertEqual(c2['status'], 'FAIL')
        c3 = summarize([Check('root', True, 'info', 'ok')])
        self.assertTrue(c3['ok']); self.assertTrue(c3['green']); self.assertEqual(c3['status'], 'OK')
        # unknown severity with ok=False is degradation, not info
        c4 = summarize([Check('x', False, 'weird', 'd')])
        self.assertFalse(c4['green']); self.assertTrue(c4['degraded'])
        md = render_markdown(c, '2026-12-19T00:00:00+00:00', 'r', 'l')
        self.assertIn('**Итог: DEGRADED**', md)

if __name__ == '__main__':
    unittest.main(verbosity=2)
