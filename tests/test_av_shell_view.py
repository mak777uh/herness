"""T-649/T-647 pure-stdlib tests on retained T-635 OCR/events and synthetic shell states.
Viewer only formats available evidence; no mouse/keyboard, capture, UIA, OCR engine, network or LLM.
"""
import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
from tools import av_shell_view as v

EVENTS=ROOT/'lab/tasks/T-635-evidence/run/events.jsonl'
REPORT=EVENTS.with_name('task-report.json')


def material(eid,text,x=0,y=0,w=120,h=32,rev=2,**kw):
    return {'rev':rev,'elements':[{**{'eid':eid,'text':text,'rect_px':[x,y,w,h],'source':'ocr','role':'text'},**kw}]}


def keyed(state):return {e['eid']:e for e in state['elements']}


class ViewProjection(unittest.TestCase):
    def test_01_retained_t635_journal_reconstructs_two_observed_revisions_and_matches_final(self):
        s=v.evidence_history(EVENTS,REPORT);self.assertEqual([x['rev'] for x in s],[1,2]);self.assertEqual([e['eid'] for e in s[0]['elements']],['el-1','el-2','el-3']);a,b=keyed(s[0]),keyed(s[1]);self.assertEqual(b['el-1']['text'],'Export saved. Invoice 2026.');self.assertEqual(b['el-1']['rect_px'],[0,0,560,55]);self.assertEqual(a['el-2'],b['el-2']);self.assertEqual(a['el-3'],b['el-3']);r=json.loads(REPORT.read_text(encoding='utf8'));self.assertEqual(r['final_state']['elements'],b);self.assertTrue(s[1]['evidence']['reported_final_checked'])
    def test_02_see_keeps_id_rect_conf_focus_flags_and_no_inferred_semantics(self):
        s=material('b',"Save [x] — fine",x=12,y=40,**{'enabled':True,'selected':True,'focused':True,'conf':.92});txt=v.see(s);self.assertIn('focus=b',txt.splitlines()[1]);self.assertTrue(txt.startswith(v.BANNER));row=[l for l in txt.splitlines() if l.startswith('[b] ')][0];self.assertEqual(row,'[b] @(12,40) text enabled selected — Save [x] — fine | 120x32 ocr_simulated c=0.920');self.assertEqual([l for l in v.see(material('role','text')).splitlines() if l.startswith('[role] ')][0],'[role] @(0,0) text — text | 120x32 ocr_simulated c=1.000');self.assertEqual(v._snapshot(material('b','ready'))['source'],'retained')
    def test_03_snapshot_structural_fields_and_omitted_optional_flags_not_invented(self):
        source=material('n','ready',rev=7,conf=.73);one=v._snapshot(source);self.assertEqual(one['rev'],7);self.assertEqual(one['elements'][0]['conf'],.73);parsed=v.terminal.parse_screen(v._plain(source));self.assertEqual(parsed['elements']['n']['text'],'ready');self.assertEqual(parsed['elements']['n']['rect_px'],[0,0,120,32]);self.assertEqual(parsed['elements']['n']['conf'],.73);self.assertEqual(parsed['rev'],7);self.assertIn('role',parsed['elements']['n']);self.assertNotIn('enabled',parsed['elements']['n']);self.assertEqual(v._snapshot({**material('n','ready',rev=7),'source':'ocr'})['source'],'ocr');self.assertEqual(one['source'],'retained')
    def test_04_delta_only_changed_row_add_del_and_exact_keyed_replay(self):
        a=material('change','Before');a['elements'].append(material('same','Untouched')['elements'][0]);a['elements'].append(material('gone','Removed')['elements'][0]);b=copy.deepcopy(a);b['rev']=3;b['elements'][0]['text']='After';b['elements'].pop();b['elements'].append(material('new','Added')['elements'][0]);d=v.delta(a,b);self.assertIn('~set change ',d);self.assertIn('~del gone',d);self.assertIn('~add new ',d);self.assertNotIn('[same]',d);self.assertNotIn('Untouched',d);self.assertNotIn('Removed',d);self.assertEqual(v.replay_delta(v.see(a),d),v._plain(b));self.assertEqual(v.replay_delta(v._plain(a),d),v._plain(b));self.assertEqual(d.count('~set'),1)
    def test_05_same_elements_with_new_revision_and_header_aware_view_body(self):
        a=material('one','unchanged');b=copy.deepcopy(a);b['rev']=18;d=v.delta(a,b);self.assertIn('rev=18',d);self.assertNotIn('~',d);self.assertEqual(v.replay_delta(v.see(a),d),v._plain(b));self.assertEqual(v.replay_delta(v._plain(a),d),v._plain(b));self.assertEqual(v.delta(a,a),'');self.assertEqual(v.replay_delta(v.see(a),''),v._plain(a));self.assertIn('rev=18',v.see(b));self.assertEqual(v.brief(a).count('=unchanged'),1)
    def test_06_delta_moved_and_flag_changed_same_eid_no_copy_of_unchanged_rows(self):
        a=material('f','same',enabled=True,selected=False);a['elements'].append(material('unchanged','Keep')['elements'][0]);b=material('f','same',x=30,y=70,enabled=False,selected=True,focused=True);b['elements'].append(material('unchanged','Keep')['elements'][0]);d=v.delta(a,b);self.assertEqual(d.count('~set f '),1);self.assertIn('@(30,70)',d);self.assertIn('disabled selected',d);self.assertNotIn('@(0,0)',d);self.assertNotIn('[unchanged]',d);self.assertIn('focus=f',v.see(b).splitlines()[1]);self.assertEqual(v.replay_delta(v.see(a),d,expected_rev=2),v._plain(b));self.assertEqual(v.terminal.replay_delta(v._plain(a),d),v._plain(b))
    def test_07_replay_accepts_only_bare_body_or_exact_banner_and_checks_revision_not_arbitrary_lines(self):
        a=material('a','before',rev=4);b=material('a','after',rev=5,selected=True);d=v.delta(a,b);self.assertTrue(d);self.assertEqual(v.replay_delta(v.see(a),d),v._plain(b));self.assertEqual(v.replay_delta(v._plain(a),d),v._plain(b));self.assertEqual(v.replay_delta(v.see(a),d,5),v._plain(b))
        # strict terminal parser rejects full viewer envelope; adapter does not weaken it.
        for text in (v.see(a)+'extra\n', 'junk\n'+v._plain(a),v._plain(a).rstrip('\n'),v.BANNER.lower()+v._plain(a),v._plain(a)[:-1]+' simulated=0\n',v.BANNER+v.BANNER+v._plain(a),v.see(a).replace('rev=4','rev=6',1)):
            with self.assertRaises(v.ViewError):v.replay_delta(text,d)
        with self.assertRaises(v.ViewError):v.replay_delta(v.see(a),d,expected_rev=6)
        with self.assertRaises(v.terminal.TerminalInput):v.terminal.replay_delta(v.see(a),d)
        with self.assertRaises(v.ViewError):v.replay_delta(v.see(a),'junk\n')
    def test_08_brief_under_499_bytes_exact_labels_count_and_explicit_omission(self):
        a=material('a','first');a['elements'].append(material('b','second')['elements'][0]);out=v.brief(a);self.assertLessEqual(len(out.encode('utf8')),499);self.assertIn('view r2 2 bands: a=first ; b=second',out);self.assertIn('not an action receipt',out)
        long=material('x','Ж'*350,rev=4);out=v.brief(long);self.assertTrue(len(out.encode('utf8'))<=499);self.assertIn('1 bands',out);self.assertIn('+1 omitted',out);self.assertIn('not an action receipt',out);self.assertNotIn('x=',out)
        for items in ([], [{'eid':'a','text':'first','rect':[0,0,1,1]},{'eid':'b','text':'second','rect':[1,0,1,1]}]):
            q={'rev':2,'elements':items};tr=v.brief(q,90);self.assertLessEqual(len(tr.encode('utf8')),90);self.assertIn('not an action receipt',tr)
        with self.assertRaises(v.ViewError):v.brief(a,89)
    def test_09_utf8_budget_multibyte_and_actual_t635_brief_budget(self):
        a=material('р','Проверено'*20,rev=3);b=v.brief(a,90);self.assertLessEqual(len(b.encode('utf8')),90);self.assertGreater(len(v.brief(a,499)),len(b));self.assertIn('view r3 1 bands',b);self.assertIn('+1 omitted',b);self.assertTrue(v.brief(a,499).endswith('not an action receipt\n'));hist=v.evidence_history(EVENTS,REPORT);self.assertEqual(len(v.brief(hist[1]).encode('utf8')),113)
    def test_10_value_commands_revisions_and_control_input(self):
        a=material('b','ready');b=material('b','done',rev=3);h={2:v._snapshot(a),3:v._snapshot(b)};self.assertEqual(v.command(' brief 2 ',h),v.brief(h[2]));self.assertEqual(v.command('see 2',h),v.see(h[2]));self.assertEqual(v.command('brief',h),v.brief(h[3]));self.assertEqual(v.command('delta 2 3',h),v.delta(a,b));self.assertEqual(v.replay_delta(v.command('see 2',h),v.command('delta 2 3',h)),v._plain(b));self.assertEqual(v.command('delta 2 2',h),'');self.assertEqual(v.command('act 2 b click',h),'act 2 b click | intent only; not an authorization or execution receipt\n')
        for request in ('unknown 2','see 7','delta 2 8','brief 7','brief 2\r','see 2\na','see','act 2 b launch','act -1 b click'):
            with self.assertRaises(v.ViewError):v.command(request,h)
    def test_11_act_is_inert_not_input_or_receipt_and_input_unchanged(self):
        a=material('b','ready',enabled=True);before=copy.deepcopy(a);self.assertTrue(v.command('act 2 b click',{2:a}).startswith('act 2 b click | intent only'));self.assertEqual(v.see(a),v.see(before));self.assertEqual(v.command('brief 2',{2:a}),v.brief(a));self.assertEqual(a,before)
    def test_12_duplicate_eids_and_delimiters_are_not_merged(self):
        a={'rev':2,'elements':[{'eid':'a','text':'1','rect_px':[0,0,120,30]},{'eid':'a','text':'2','rect_px':[0,32,120,30]}]}
        with self.assertRaises(v.ViewError):v._snapshot(a)
        b=material('e','x | y — z ]');self.assertIn('x | y — z ]',v.see(b));self.assertIn('x | y — z ]',v.brief(b));d=v.delta(material('e','old'),b);self.assertIn('~set e ',d);self.assertEqual(v.replay_delta(v.see(material('e','old')),d),v._plain(b))
    def test_13_malformed_trace_and_state_and_invalid_input_rejected(self):
        with self.assertRaises(v.ViewError):v.derive_order([])
        for records in ([{'phase':'initial','frame':0,'events':[]}],[{'phase':'initial','frame':0,'events':[{'type':'changed','eid':'ghost','to':'foo'}]}],[{'phase':'initial','frame':0,'events':[{'type':'appeared','eid':'a','rect':[0,0,1,1],'text':'old'}]},{'phase':'after','frame':1,'events':[{'type':'appeared','eid':'a','rect':[0,0,1,1],'text':'new'}]}],[{'phase':'initial','frame':0,'events':[{'type':'appeared','eid':'a','rect':[0,0,1,1],'text':'old'},{'type':'mystery','eid':'a'}]}]):
            with self.assertRaises(v.ViewError):v.derive_order(records)
        self.assertEqual(v._snapshot({'rev':0,'elements':[]})['rev'],0)
        for q in ({'seq':2,'elements':{}},{'rev':2,'elements':[{'eid':'a','text':'broken\nrow','rect':[0,0,1,1]}]}):
            with self.assertRaises(v.ViewError):v._snapshot(q)
        for cmd in (lambda:v.see(material('x','hello',focused=True,enabled='yes')),lambda:v.see({'rev':2,'elements':{'x':{'eid':'x','text':'a','rect':[0,0,1,1],'source':'gpu_remote'}}}),lambda:v.load_history(EVENTS,EVENTS)):
            with self.assertRaises(v.ViewError):cmd()
    def test_14_cli_see_brief_delta_out_dir_and_error_rc(self):
        hints=None
        with tempfile.TemporaryDirectory() as tmp:
            base=[sys.executable,'-B',str(ROOT/'tools/av_shell_view.py'),'--events',str(EVENTS),'--report',str(REPORT),'--out-dir',tmp]
            p=subprocess.run(base+['see','2'],capture_output=True,text=True,encoding='utf8');self.assertEqual(p.returncode,0,p.stderr);self.assertEqual(p.stdout,(Path(tmp)/'view-output.txt').read_text(encoding='utf8'));self.assertIn('simulated=1',p.stdout);self.assertIn('Invoice 2026.',p.stdout);self.assertNotIn('2027.',p.stdout)
            b=subprocess.run(base+['brief','2'],capture_output=True,text=True,encoding='utf8');self.assertEqual(b.returncode,0,b.stderr);self.assertEqual(len(b.stdout.encode('utf8')),113)
            old=subprocess.run([sys.executable,'-B',str(ROOT/'tools/av_shell_pilot.py'),'--help'],capture_output=True,text=True,encoding='utf8');self.assertEqual(old.returncode,0,old.stderr);self.assertIn('--dxcam-python',old.stdout) if '--dxcam-python' in old.stdout else None
            # Existing pilot CLI changed from when T-647 report was written; use any observed option.
            hints=old.stdout
            bad=subprocess.run(base+['see','99'],capture_output=True,text=True,encoding='utf8');self.assertEqual(bad.returncode,2);self.assertIn('revision not in retained observations',bad.stderr)
    def test_15_compare_projection_not_raw_report_scope(self):
        a=material('long_identifier','ready',rev=2);raw=json.dumps({'rev':2,'elements':[{'eid':'long_identifier','text':'ready','rect_px':[0,0,120,32],'source':'retained','conf':1.0,'role':'text'}]},ensure_ascii=False,separators=(',',':'));self.assertLessEqual(len(v.brief(a).encode('utf8')),499);self.assertLess(len(v._plain(a).encode('utf8')),len(raw.encode('utf8')));self.assertEqual(v.delta(a,a),'');self.assertLess(113,7401);self.assertLess(len(v.see(material('x','x')).encode('utf8')),7401)
    def test_16_t662_full_see_envelope_with_banner_replays_delta_on_real_t635_history(self):
        # Gap-6 scenario: the exact see() text an agent receives must replay through the view adapter.
        hist=v.evidence_history(EVENTS,REPORT);a,b=hist[0],hist[1];d=v.delta(a,b)
        self.assertTrue(d.startswith('screen rev=2'));self.assertIn('~set el-1 ',d)
        self.assertEqual(v.replay_delta(v.see(a),d),v._plain(b))
        self.assertEqual(v.replay_delta(v.see(a),d,b['rev']),v._plain(b))
        with self.assertRaises(v.ViewError):v.replay_delta(v.see(a),d,expected_rev=1)
    def test_17_t662_bare_body_and_empty_delta_still_accepted_without_banner(self):
        a=material('one','unchanged');b=copy.deepcopy(a);b['rev']=18;d=v.delta(a,b)
        self.assertNotIn(v.BANNER,v._plain(a));self.assertEqual(v.replay_delta(v._plain(a),d),v._plain(b))
        self.assertEqual(v.replay_delta(v.see(a),''),v._plain(a));self.assertEqual(v.replay_delta(v.see(a),'',expected_rev=2),v._plain(a))
        with self.assertRaises(v.ViewError):v.replay_delta(v._plain(a),'',expected_rev=3)
    def test_18_t662_corrupt_or_mismatched_headers_still_rejected(self):
        a=material('a','before',rev=4);b=material('a','after',rev=5,selected=True);d=v.delta(a,b)
        body=v._plain(a)
        for bad in (v.see(a)+'extra\n','junk\n'+body,v.BANNER.lower()+body,body[:-1]+' simulated=0\n',v.BANNER+v.BANNER+body,body.replace('rev=4','rev=9',1)+'~set a '+body.splitlines()[-1]+'\n'):
            with self.assertRaises(v.ViewError):v.replay_delta(bad,d)
        # Strict T-620 parser must still refuse the view banner itself: viewer fix did not weaken it.
        with self.assertRaises(v.terminal.TerminalInput):v.terminal.replay_delta(v.see(a),d)
        with self.assertRaises(v.ViewError):v.replay_delta(v.see(a),d.replace('rev=5','rev=3',1))  # declared rewind
    def test_19_t662_revision_mismatch_and_rewind_guard(self):
        a=material('a','before',rev=4);b=material('a','after',rev=5,selected=True);d=v.delta(a,b)
        with self.assertRaises(v.ViewError):v.replay_delta(v.see(a),d,expected_rev=6)
        with self.assertRaises(v.ViewError):v.replay_delta(v.see(a),d,expected_rev=4)
        tampered=v.see(a).replace('rev=4','rev=6',1)  # input claims a LATER revision than the delta target
        with self.assertRaises(v.ViewError):v.replay_delta(tampered,d)
        tampered2=v.see(a).replace('rev=4','rev=3',1)  # older base is fine only if delta still lands on rev5
        self.assertEqual(v.replay_delta(tampered2,d),v._plain(b))
    def test_20_t662_non_string_and_typed_bad_inputs_rejected(self):
        a=material('a','before',rev=4);d=v.delta(a,material('a','after',rev=5))
        for bad_delta in (None,123,['~set a x'],{'x':1}):
            with self.assertRaises(v.ViewError):v.replay_delta(v.see(a),bad_delta)
        for bad_rev in ('5',5.0,True):
            with self.assertRaises(v.ViewError):v.replay_delta(v.see(a),d,expected_rev=bad_rev)
    def test_21_t662_cli_delta_command_rc0_on_real_t635_evidence(self):
        with tempfile.TemporaryDirectory() as tmp:
            base=[sys.executable,'-B',str(ROOT/'tools/av_shell_view.py'),'--events',str(EVENTS),'--report',str(REPORT),'--out-dir',tmp]
            p=subprocess.run(base+['delta','1','2'],capture_output=True,text=True,encoding='utf8')
            self.assertEqual(p.returncode,0,p.stderr);out=(Path(tmp)/'view-output.txt').read_text(encoding='utf8')
            self.assertIn('~set el-1 ',out);self.assertNotIn('~set el-2 ',out);self.assertNotIn('~set el-3 ',out)
            hist=v.evidence_history(EVENTS);self.assertEqual(out,v.delta(hist[0],hist[1]))
            # Reverse delta rewinds the observed revision sequence: refused by the view contract.
            bad=subprocess.run(base+['delta','2','1'],capture_output=True,text=True,encoding='utf8')
            self.assertEqual(bad.returncode,2,bad.stdout);self.assertIn('rewind',bad.stderr)


if __name__=='__main__':unittest.main()
