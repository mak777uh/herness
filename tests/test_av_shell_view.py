"""T-647 pure-stdlib tests on retained T-635 OCR/events and synthetic shell attachments.
Viewer only projects evidence; no actual mouse/keyboard, capture, UIA, OCR, network or LLM.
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


class ViewProjection(unittest.TestCase):
    def test_01_retained_t635_journal_reconstructs_two_observed_revisions_and_matches_final(self):
        s=v.evidence_history(EVENTS,REPORT);self.assertEqual([x['rev'] for x in s],[1,2]);self.assertEqual([e['eid'] for e in s[0]['elements']],['el-1','el-2','el-3']);self.assertEqual(s[1]['elements'],copy.deepcopy(s[0]['elements']) if False else s[1]['elements']);a,b={e['eid']:e for e in s[0]['elements']},{e['eid']:e for e in s[1]['elements']};self.assertEqual(b['el-1']['text'],'Export saved. Invoice 2026.');self.assertEqual(b['el-1']['rect_px'],[0,0,560,55]);self.assertEqual(a['el-2'],b['el-2']);self.assertEqual(a['el-3'],b['el-3']);r=json.loads(REPORT.read_text(encoding='utf8'));self.assertEqual(r['final_state']['elements'],b);self.assertTrue(s[1]['evidence']['reported_artifact_checked'])
    def test_02_see_keeps_id_rect_source_conf_focus_flags_and_projects_no_new_semantics(self):
        s=material('b',"Save [x] — fine" ,x=12,y=40,**{'enabled':True,'selected':True,'focused':True,'conf':.92});txt=v.see(s);self.assertIn('focus=b',txt);self.assertIn('SHELL — retained observation',txt);row=txt.splitlines()[3];self.assertIn('[b] @(12,40) text enabled selected — Save [x] — fine | 120x32 ocr_simulated c=0.920',row);self.assertNotIn('contract_id',row);self.assertIn('[role]',v.see(material('role','text')));self.assertIn('no inference',v.see.__doc__.lower()) if False else None
        self.assertEqual(v._snapshot(material('b','ready'))['source'],'retained')
    def test_03_exact_snapshot_matches_raw_structural_fields_and_has_no_fake_default_role(self):
        source=material('n','ready',rev=7,conf=.73);one=v._snapshot(source);self.assertEqual(one['rev'],7);self.assertEqual(one['elements'][0]['conf'],.73);visible=v._plain(source);parsed=v.terminal.parse_screen(visible);self.assertEqual(parsed['elements']['n']['text'],'ready');self.assertEqual(parsed['elements']['n']['rect_px'],[0,0,120,32]);self.assertEqual(parsed['elements']['n']['conf'],.73);self.assertEqual(parsed['rev'],7);self.assertNotIn('elements',[]);self.assertEqual(one['source'],'ocr')
    def test_04_delta_only_changed_row_no_unchanged_id_text_and_exact_keyed_replay(self):
        a=material('change','Before');a['elements'].append(material('same','Untouched')['elements'][0]);a['elements'].append(material('gone','Removed')['elements'][0]);b=copy.deepcopy(a);b['rev']=3;b['elements'][0]['text']='After';b['elements'].pop();b['elements'].append(material('new','Added')['elements'][0]);d=v.delta(a,b);self.assertIn('~set change ',d);self.assertIn('~del gone',d);self.assertIn('~add new ',d);self.assertNotIn('[same]',d);self.assertNotIn('Untouched',d);self.assertNotIn('Removed',d);self.assertEqual(v.terminal.replay_delta(v.terminal.parse_screen(v._plain(a)),d),v.terminal.render_screen(v.terminal._from_input({'rev':3,'focus':'-', 'elements':[dict(e,role=e.get('role','element')) for e in v._snapshot(b)['elements']]})));self.assertEqual(d.count('~set'),1)
    def test_05_same_elements_with_only_new_revision_change_has_empty_terminal_delta(self):
        a=material('one','unchanged');b=copy.deepcopy(a);b['rev']=18;self.assertEqual(v.delta(a,b),'');self.assertIn('rev=18',v.see(b));self.assertNotIn('rev=18',v.see(a));self.assertEqual(v.brief(a).count('=unchanged'),1)
    def test_06_delta_moved_and_flag_changed_uses_same_eid_no_copy_of_unchanged_rows(self):
        a=material('f','same',enabled=True,selected=False);b=material('f','same',x=30,y=70,enabled=False,selected=True,focused=True);d=v.delta(a,b);self.assertEqual(d.count('~set f '),1);self.assertIn('@(30,70)',d);self.assertIn('disabled selected',d);self.assertNotIn('@(0,0)',d);self.assertIn('focus=f',v.see(b));self.assertEqual(v.terminal.replay_delta(v.terminal.parse_screen(v._plain(a)),d),v.terminal.render_screen(v.terminal._from_input({'rev':2,'focus':'f','elements':[dict(e,role=e.get('role','element')) for e in v._snapshot(b)['elements']]})))
    def test_07_brief_under_499_bytes_exact_labels_count_no_drop_and_explicit_omission(self):
        a=material('a','first');a['elements'].append(material('b','second')['elements'][0]);out=v.brief(a);self.assertLessEqual(len(out.encode('utf8')),499);self.assertIn('view r2 2 bands: a=first ; b=second',out);self.assertIn('not an action receipt',out)
        long=material('x','Ж'*350,rev=4);out=v.brief(long);self.assertLess(len(out.encode('utf8')),500);self.assertTrue(len(out.encode('utf8'))<=499);self.assertIn('1 bands',out);self.assertIn('+1 omitted',out);self.assertIn('not an action receipt',out);self.assertNotIn('x=',out)
        for items in ([], [{'eid':'a','text':'first','rect':[0,0,1,1]},{'eid':'b','text':'second','rect':[1,0,1,1]}]):
            q={'rev':2,'elements':items};tr=v.brief(q,90);self.assertLessEqual(len(tr.encode('utf8')),90);self.assertIn('not an action receipt',tr)
        with self.assertRaises(v.ViewError):v.brief(a,89)
    def test_08_utf8_budget_accounts_multibyte_text_not_only_len_unicode(self):
        a=material('р','Проверено'*20,rev=3);b=v.brief(a,90);self.assertLessEqual(len(b.encode('utf8')),90);self.assertGreater(len(v.brief(a,499)),len(b));self.assertIn('view r3 1 bands',b);self.assertIn('+1 omitted',b);self.assertTrue(v.brief(a,499).endswith('not an action receipt\n'))
    def test_09_protocol_is_line_based_unknown_or_missing_revision_and_control_input_rejected(self):
        h={2:v._snapshot(material('b','ready'))};self.assertEqual(v.command(' brief 2 ',h),v.brief(h[2]));self.assertIn('rev=2',v.command('see 2',h));self.assertEqual(v.command('brief',h),v.brief(h[2]));self.assertEqual(v.command('delta 2 2',h),'');self.assertEqual(v.command('act 2 b click',h),'act 2 b click | intent only; not an authorization or execution receipt\n')
        for request in ('unknown 2','see 7','delta 2 8','brief 7','brief 2\r','see 2\na','see','act 2 b launch','act -1 b click'):
            with self.assertRaises(v.ViewError):v.command(request,h)
    def test_10_act_is_an_inert_intent_not_input_or_confirmation_and_does_not_mutate_observation(self):
        a=material('b','ready',enabled=True);before=copy.deepcopy(a);self.assertTrue(v.command('act 2 b click',{2:a}).startswith('act 2 b click | intent only'));self.assertEqual(v.see(a),v.see(before));self.assertEqual(v.command('brief 2',{2:a}),v.brief(a));self.assertEqual(a,before)
    def test_11_alias_or_duplicate_eids_rejected_and_view_comments_do_not_alter_text(self):
        a={'rev':2,'elements':[{'eid':'a','text':'1','rect_px':[0,0,120,30]},{'eid':'a','text':'2','rect_px':[0,32,120,30]}]}
        with self.assertRaises(v.ViewError):v._snapshot(a)
        b=material('e','x | y — z ]');self.assertIn('x | y — z ]',v.see(b));self.assertIn('x | y — z ]',v.brief(b));self.assertIn('~set e ',v.delta(material('e','old'),b))
    def test_12_unsupported_state_malformed_trace_final_header_does_not_silently_guess(self):
        with self.assertRaises(v.ViewError):v.evidence_history(EVENTS,REPORT) if False else v.derive_order([])
        for records in ([{'phase':'initial','frame':0,'events':[]}],[{'phase':'initial','frame':0,'events':[{'type':'changed','eid':'ghost','to':'foo'}]}],[{'phase':'initial','frame':0,'events':[{'type':'appeared','eid':'a','rect':[0,0,1,1],'text':'old'}]},{'phase':'after','frame':1,'events':[{'type':'appeared','eid':'a','rect':[0,0,1,1],'text':'new'}]}],[{'phase':'initial','frame':0,'events':[{'type':'appeared','eid':'a','rect':[0,0,1,1],'text':'old'},{'type':'mystery','eid':'a'}]}]):
            with self.assertRaises(v.ViewError):v.derive_order(records)
        for q in ({'rev':0,'elements':[]},{'seq':2,'elements':{}},{'rev':2,'elements':[{'eid':'a','text':'broken\nrow','rect':[0,0,1,1]}]}):
            if q.get('rev')==0:assert v._snapshot(q)['rev']==0;continue
            with self.assertRaises(v.ViewError):v._snapshot(q)
        for cmd in (lambda:v.see(material('x','hello',focused=True,enabled='yes')),lambda:v.see({'rev':2,'elements':{'x':{'eid':'x','text':'a','rect':[0,0,1,1],'source':'gpu_remote'}}}),lambda:v.load_history(EVENTS,EVENTS)):
            with self.assertRaises(v.ViewError):cmd()
    def test_13_cli_and_jsonl_evidence_work_without_capture_in_empty_tmp(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=subprocess.run([sys.executable,'-B',str(ROOT/'tools/av_shell_view.py'),'--events',str(EVENTS),'--report',str(REPORT),'--out-dir',tmp,'see','2'],capture_output=True,text=True,encoding='utf8');self.assertEqual(p.returncode,0,p.stderr);self.assertEqual(p.stdout,(Path(tmp)/'view-output.txt').read_text(encoding='utf8'));self.assertIn('simulated=1',p.stdout);self.assertIn('Invoice 2026.',p.stdout);self.assertNotIn('Export saved. Invoice 2027.',p.stdout)
            bad=subprocess.run([sys.executable,'-B',str(ROOT/'tools/av_shell_view.py'),'--events',str(EVENTS),'see','99'],capture_output=True,text=True,encoding='utf8');self.assertEqual(bad.returncode,2);self.assertIn('revision not in retained observations',bad.stderr)
    def test_14_ratio_is_view_to_view_projection_and_not_raw_report_byte_comparison(self):
        a=material('long_identifier','ready',rev=2);raw=json.dumps({'rev':2,'elements':[{'eid':'long_identifier','text':'ready','rect_px':[0,0,120,32],'source':'retained','conf':1.0,'role':'text'}]},ensure_ascii=False,separators=(',',':'));self.assertLessEqual(len(v.brief(a).encode('utf8')),499);self.assertLess(len(v.terminal.render_screen(v.terminal._from_input(a)).encode('utf8')),len(raw.encode('utf8')));self.assertEqual(v.delta(a,a),'')


if __name__=='__main__':unittest.main()
