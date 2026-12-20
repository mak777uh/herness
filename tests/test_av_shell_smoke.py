"""T-653 helper tests, pure stdlib; no real capture, OCR, input or running other tests from here.
Fake unittest processes + actual saved contract values exercise fail-closed exit, not proof of apps.
"""
import ast
import copy
import json
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
from tools import av_shell_smoke as s


def unit(rc=0,ran=2,stderr=None):
    return types.SimpleNamespace(returncode=rc,stdout=b'',stderr=(stderr if stderr is not None else f'Ran {ran} tests in 0.01s\n\nOK\n').encode('utf8'))


class SmokeContract(unittest.TestCase):
    def test_01_real_saved_action_confirmed_has_required_counts_failed_verdict_never_confirmed(self):
        import json
        raw=json.loads((ROOT/'lab/tasks/T-631-evidence/run/action-report.json').read_text(encoding='utf8'))
        self.assertIn('CONFIRMED',s.validate_contract(raw,'action'))
        for patch_ in [{'verdict':'UNKNOWN','confirmed':True},{'verdict':'CONFIRMED','confirmed':False},{}]:
            q=copy.deepcopy(raw)
            if patch_:
                q['verdict']['verdict']=patch_['verdict'];q['verdict']['confirmed']=patch_['confirmed']
            else:
                del q['verdict']['verdict']
            with self.assertRaises(s.CheckFailed):s.validate_contract(q,'action')
        q=copy.deepcopy(raw);q['verdict']={'verdict':'CONFIRMED','confirmed':True} # consistent CONFIRMED is the real PASS state, must not raise
        self.assertIn('CONFIRMED',s.validate_contract(q,'action'))
        q=copy.deepcopy(raw);q['verdict']='fail'
        self.assertRaises(s.CheckFailed,s.validate_contract,q,'action')
    def test_02_t635_counts_and_missing_id_or_extra_changed_are_rejected(self):
        raw=json.loads((ROOT/'lab/tasks/T-635-evidence/run/task-report.json').read_text(encoding='utf8'));self.assertIn('final_eids=3',s.validate_contract(raw,'task'))
        q=copy.deepcopy(raw);q['final_state']['elements'].pop('el-2');self.assertRaises(s.CheckFailed,s.validate_contract,q,'task')
        q=copy.deepcopy(raw);q['event_counts']['moved']=0;self.assertRaises(s.CheckFailed,s.validate_contract,q,'task')
        q=copy.deepcopy(raw);q['frames'][1]['changed']=True;self.assertRaises(s.CheckFailed,s.validate_contract,q,'task')
        q=copy.deepcopy(raw);q['frames'][0]['changed_tiles']=[];self.assertRaises(s.CheckFailed,s.validate_contract,q,'task')
        q=copy.deepcopy(raw);q['frames'][1]['changed']=True;q['frames'][1]['changed_tiles']=[];self.assertRaises(s.CheckFailed,s.validate_contract,q,'task')
    def test_03_v1_live_versus_warm_agent_format_counts_and_extra_structure_errors(self):
        raw=json.loads((ROOT/'lab/tasks/T-651-evidence/run/report.json').read_text(encoding='utf8'));self.assertIn('agent_events=2',s.validate_contract(raw,'shell_warm'))
        q=copy.deepcopy(raw);q['action_loop']['verdict']='MISMATCH';q['action_loop']['confirmed']=False;self.assertRaises(s.CheckFailed,s.validate_contract,q,'shell_warm')
        q=copy.deepcopy(raw);q['agent_events']=q['agent_events'][1:];self.assertRaises(s.CheckFailed,s.validate_contract,q,'shell_warm')
        q=copy.deepcopy(raw);q['full_frames_saved']=True;self.assertRaises(s.CheckFailed,s.validate_contract,q,'shell_warm')
        old=json.loads((ROOT/'lab/tasks/T-646-evidence/run/report.json').read_text(encoding='utf8'));self.assertIn('schema=v1.1',s.validate_contract(old,'shell_live'))
    def test_04_attention_checked_as_bounded_partial_not_as_all_passed_accuracy(self):
        raw=json.loads((ROOT/'lab/tasks/T-636-evidence/attention-live.json').read_text(encoding='utf8'));tests=s.validate_attention(raw);self.assertEqual(tests[0]['status'],'PASS');self.assertIn('PARTIAL rows=20 pairs=19 B_changed=16 B_miss=0 C_unknown_tiles=1016 errors=0',tests[0]['detail'])
        q=copy.deepcopy(raw);q['errors']=['own failure'];tests=s.validate_attention(q);self.assertEqual(tests[0]['status'],'FAIL')
        q=copy.deepcopy(raw);q['summary']['B_outer_nonempty']-=1;self.assertEqual(s.validate_attention(q)[0]['status'],'FAIL')
        q=copy.deepcopy(raw);q['rows'][0]['i']=99;self.assertEqual(s.validate_attention(q)[0]['status'],'FAIL')
    def test_05_unittest_ok_no_skip_only_actual_parsed_end_and_failed_is_red(self):
        self.assertEqual(s.parse_unittest('Ran 7 tests in 1.2s\n\nOK\n'),7);self.assertEqual(s.parse_unittest('INFO loading...\nRan 1 test in 0.00s\n\nOK (skipped=0)\n'),1)
        # T-661 regression: plain OK (all regex groups empty) and OK (skipped=0) are PASS; FAILED variants and skips are not.
        self.assertEqual(s.parse_unittest('Ran 3 tests in 0.10s\n\nOK (skipped=0)\n'),3)
        for err in ('Ran 1 test in 0s\n\nOK (skipped=1)\n','Ran 1 test in 0s\n\nOK (skipped=2)\n','Ran 0 tests in 0s\n\nOK\n','Ran 3 tests in 0s\n\nFAILED (errors=1)\n','Ran 3 tests in 0s\n\nFAILED (failures=2, errors=1)\n','not a report','Ran 2 tests in 0s\n\nOK\nmore\nFAILED (failures=1)'):
            with self.assertRaises(s.CheckFailed):s.parse_unittest(err)
        for patched in (unit(1),unit(ran=0,stderr='Ran 0 tests in 0s\nOK\n'),unit(0,'Ran 2 tests in 0s\nOK (skipped=1)\n')):
            with patch.object(s.subprocess,'run',return_value=patched):
                with tempfile.TemporaryDirectory() as td:self.assertEqual(s.run_suite(s.MODULES[0],ROOT,Path(td))['status'],'FAIL')
        with patch.object(s.subprocess,'run',return_value=unit()):
            with tempfile.TemporaryDirectory() as td:
                result=s.run_suite(s.MODULES[0],ROOT,Path(td));self.assertEqual(result['tests'],2);self.assertEqual(result['skipped'],0);self.assertEqual(result['status'],'PASS')
    def test_06_internal_time_budget_missing_module_or_subprocess_error_cannot_be_green(self):
        with patch.object(s.subprocess,'run',return_value=unit(0,ran=2)):
            with tempfile.TemporaryDirectory() as td:
                miss=s.run_suite(s.MODULES[0],Path(td),Path(td));self.assertEqual(miss['status'],'FAIL');self.assertIn('module not found',miss['detail'])
        with patch.object(s.subprocess,'run',side_effect=s.subprocess.TimeoutExpired('fake',45)):
            with tempfile.TemporaryDirectory() as td:
                self.assertEqual(s.run_suite(s.MODULES[0],ROOT,Path(td))['status'],'FAIL')
        with tempfile.TemporaryDirectory() as td:
            self.assertEqual(s.run_suite('tests.fake_live',ROOT,Path(td))['status'],'FAIL')
        self.assertRaises(s.CheckFailed,s.safe_unittest_command,'tests.arbitrary_loader')
        cmd,env=s.safe_unittest_command(s.MODULES[0]);self.assertEqual(env['PYTHONDONTWRITEBYTECODE'],'1');self.assertIn('-m',cmd);self.assertIn('unittest',cmd);self.assertNotIn('av_shell_v1.py',cmd)
    def test_07_xmlrpc_or_variant_external_loader_refused_not_silently_skipped(self):
        self.assertEqual(s.audit_xmlrpc('from unittest import TestCase'),[]);self.assertTrue(s.audit_xmlrpc('import unittest\nunittest.XMLRPCReportTestResult()'));self.assertTrue(s.audit_xmlrpc('runner.get_tests(names)'));self.assertTrue(s.audit_xmlrpc('load.resolve_names(names)'))
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);(root/'tests').mkdir();(root/'tests'/'x.py').write_text('import unittest\nunittest.XMLRPCReportTestResult()\n',encoding='utf8')
            with patch.object(s,'MODULES',('tests.x',)),patch.object(s.subprocess,'run',return_value=unit()) as mock:
                r=s.run_suite('tests.x',root,root);self.assertEqual(r['status'],'FAIL');self.assertFalse(mock.called)
    def test_08_failed_module_or_failed_evidence_changes_aggregate_status_and_return_nonzero(self):
        fake=[{'status':'PASS'},{'status':'FAIL'},{'status':'PASS'}]
        def side(root,log_dir=None,temp_dir=None,timeout=60):
            rows=[dict(val,check='x'+str(i)) for i,val in enumerate(fake)];return {'rows':rows,'passed':sum(v['status']=='PASS' for v in rows),'total':len(rows),'rc':0 if all(v['status']=='PASS' for v in rows) else 1}
        with patch.object(s,'run_smoke',return_value={'rc':1,'table':'FAIL','rows':fake,'passed':1,'total':3}),tempfile.TemporaryDirectory() as td:
            p=s.main(['--root',td,'--out',td]);self.assertTrue(p)
    def test_09_helper_writes_only_output_paths_and_real_repository_tests_are_unmodified(self):
        src=(ROOT/'tools/av_shell_smoke.py').read_text(encoding='utf8');tree=ast.parse(src);self.assertNotIn('shell=True',src);self.assertNotIn('os.system',src);self.assertNotIn('eval(',src)
        self.assertNotIn('XMLRPCReportTestResult(',src) # checks exist only as denied string names, not invoking loader
        import hashlib
        files=['tools/av_shell_v1.py','tools/av_shell_task.py','tools/av_screen_terminal.py','tests/test_av_screen_terminal.py'];before={p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in files}
        # helper-level synthetic root checks cannot pass complete table without fake data, never rewrite originals.
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)/'missing';root.mkdir();(root/'tests').mkdir();out=Path(td)/'out';logs=Path(td)/'logs';logs.mkdir()
            with patch.object(s.subprocess,'run',return_value=unit(0)):
                r=s.run_smoke(root,out,logs);self.assertEqual(r['rc'],1);self.assertGreater(r['total'],0);self.assertEqual(r['passed'],0);self.assertTrue((out/'smoke-table.txt').is_file());self.assertFalse((root/'lab').exists())
        self.assertEqual(before,{p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in files})
    def test_10_table_contains_module_count_and_corrupt_evidence_schema_is_fail_not_crash(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);(root/'tests').mkdir();(root/'tests'/'test_av_shell_v1.py').write_text('x=1\n',encoding='utf8');(root/'lab/tasks/T-631-evidence/run').mkdir(parents=True);(root/'lab/tasks/T-631-evidence/run/action-report.json').write_text(json.dumps({'verdict':False}),encoding='utf8')
            with patch.object(s,'MODULES',('tests.test_av_shell_v1',)),patch.object(s.subprocess,'run',return_value=unit(0)):
                logs=Path(td)/'logs';logs.mkdir();r=s.run_smoke(root,None,logs);self.assertEqual(r['rc'],1);self.assertIn('T-631-action',r['table']);failed=[q for q in r['rows'] if q['status']=='FAIL'];self.assertGreaterEqual(len(failed),5);self.assertTrue(all('detail' in q for q in failed))

if __name__=='__main__':unittest.main()
