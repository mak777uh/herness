"""T-574 pure stdlib identity matching tests (offline synthetic signatures)."""
import copy, hashlib, random, unittest
from itertools import permutations
from core import agent_view_identity as ident
from core.agent_view_identity import associate


def ent(eid, aid, x, name='OK'):
    return {'eid': eid, 'sig': {'aid': aid, 'cls': 'Button', 'ct': 50000, 'nm': name, 'rect': [x,0,40,40], 'pkey': 'root'}}


def items(es):
    return [{'key': i, 'sig': copy.deepcopy(s)} for i, s in enumerate(es)]


class T574Identity(unittest.TestCase):
    def test_01_exact_signature_keeps_eid(self):
        p=ent('e_a','',8); mp,h=associate([p],items([p['sig']]),2)
        self.assertEqual(mp[0],('e_a',0.75,False)); self.assertEqual(h,[])

    def test_02_new_eid_content_hash_does_not_use_seq(self):
        p=ent('e_a','aidA',0); c=ent('x','aidB',500)
        mp,h=associate([p],items([c['sig']]),2)
        expected='e_'+hashlib.sha256(ident._cj(c['sig']).encode('utf-8')).hexdigest()[:8]
        self.assertEqual(mp[0],(expected,1.0,True)); self.assertNotEqual(expected,'e_a')

    def test_03_inclusive_zero_threshold(self):
        p=ent('e_a','a',0); mp,_=associate([p],items([p['sig']]),2,threshold=0)
        self.assertEqual(mp[0][0],'e_a')

    def test_04_reject_above_threshold(self):
        p=ent('e_a','',0); mp,_=associate([p],items([p['sig']]),2,threshold=.20)
        self.assertNotEqual(mp[0][0],'e_a'); self.assertTrue(mp[0][2])

    def test_05_empty_prior_and_empty_current(self):
        a=ent('x','a',0); b=ent('y','b',60)
        mp,h=associate([], items([a['sig'],b['sig']]),1)
        self.assertEqual(len(mp),2); self.assertTrue(all(v[2] for v in mp.values())); self.assertEqual(h,[])
        self.assertEqual(associate([a], [], 3),({},[]))

    def test_06_consistent_ties_are_permutation_independent(self):
        # same geometric/name relation: choose lowest canonical signature strictly.
        p=[ent('a','',0),ent('b','',20)]; c=items([p[0]['sig'],p[1]['sig']])
        expected=associate(p,c,1)
        self.assertEqual({v[0] for v in expected[0].values()},{'a','b'})
        for prior in [p[::-1],p]:
            mp,h=associate(prior,c[::-1],1)
            by_sig={ident._cj(x['sig']):v[0] for x,v in [(z,mp[z['key']]) for z in c]}
            self.assertEqual(by_sig,{ident._cj(z['sig']):v[0] for z in c for v in [expected[0][z['key']]]})
            self.assertEqual(h,expected[1])

    def test_07_duplicate_ids_and_bad_threshold(self):
        p=ent('a','a',0); c=items([p['sig']])
        with self.assertRaises(ValueError): associate([p,p],c,1)
        with self.assertRaises(ValueError): associate([p],c+c,1)
        for v in (-.01,1.01,float('nan')):
            with self.assertRaises(ValueError): associate([p],c,1,threshold=v)

    def test_08_two_allowed_edges_match_one_to_one(self):
        p=[ent('a','',0),ent('b','',12)]
        mp,h=associate(p,items([p[0]['sig'],p[1]['sig']]),1)
        self.assertEqual({k:v[0] for k,v in mp.items()},{0:'a',1:'b'})
        self.assertEqual(len({v[0] for v in mp.values()}),2); self.assertEqual(h,[])

    def test_09_substitution_vs_partial_match_min_cost(self):
        # A and B both allowed; B uniquely exact, A can only match B's old spot with weaker similarity.
        p=[ent('a','',0,'Check'),ent('b','',0,'OK')]
        q=copy.deepcopy(p[1]); q['sig']['rect']=[0,0,40,40]
        r=copy.deepcopy(p[0]['sig']); r['nm']='chock'; r['rect']=[0,0,42,40]
        mp,_=associate(p,[{'key':1,'sig':q['sig']},{'key':2,'sig':r}],1,threshold=.70)
        self.assertEqual(mp[1][0],'b'); self.assertEqual(mp[2][0],'a')  # unique exact is not consumed by a weaker match

    def test_10_cost_bounds_and_safe_iou_similarity(self):
        sigs=[ent('a','',0)['sig'],ent('b','',80)['sig'],ent('c','',0,'Different')['sig']]
        for a in sigs:
            for b in sigs:
                self.assertTrue(0<=ident.assoc_cost(a,b)<=1)
        self.assertGreaterEqual(ident._iou([0,0,0,0],[0,0,0,0]),0)
        self.assertEqual(ident._sim('','abc'),0)

    def test_11_gated_outside_edges_never_match(self):
        p=ent('a','aidA',0); c=ent('b','aidB',500)
        mp,h=associate([p],items([c['sig']]),1,threshold=.44)
        self.assertTrue(mp[0][2]); self.assertEqual(h,[])

    def test_12_split_emitted_for_new_replacement_only_with_eligible_prior(self):
        old=ent('old','aidB',0); new=copy.deepcopy(old); new['sig']['aid']='aidA'; new['sig']['rect']=[0,0,10,10]
        new2=copy.deepcopy(old); new2['sig']['aid']='aidB'; new2['sig']['rect']=[0,0,11,10]
        mp,h=associate([old],[{'key':1,'sig':new['sig']},{'key':2,'sig':new2['sig']}],1,threshold=.55)
        self.assertTrue(any(v[0]=='old' for v in mp.values()))
        # One eligible exact anchor suppresses a split from the non-eligible other candidate.
        self.assertEqual(h,[])
        similar={'sig':dict(new2['sig'],nm='DIFFERENT',rect=[0,0,11,10])}
        admitted,h_admitted=associate([old],[{'key':0,'sig':similar['sig']}],1,threshold=.75)
        # Similar names with the same aid are admitted by the existing score; do not invent newness.
        self.assertAlmostEqual(ident.assoc_cost(old['sig'],similar['sig']), .38625)
        self.assertEqual(admitted[0],('old',round(1-.38625,3),False)); self.assertEqual(h_admitted,[])
        replacement={'sig':dict(new2['sig'],aid='newAid',ct=50004,nm='Совершенно другое название',rect=[60,80,19,13])}
        self.assertEqual(ident.assoc_cost(old['sig'],replacement['sig']), 1.0)
        mp2,h2=associate([old],[{'key':0,'sig':replacement['sig']}],1,threshold=.75)
        self.assertTrue(mp2[0][2]); self.assertEqual(h2,[])
        # Split hypotheses arise when an unmatched strong candidate exists, not for
        # every unrelated object replacement. Build the explicit near-conflict signal.
        near=dict(old['sig'],aid='aidB',ct=50004,nm='DIFFERENT',rect=[50,50,13,19])
        other=dict(old['sig'],ct=50004,nm='DIFFERENT',rect=[100,100,10,10])
        near2=dict(other,rect=[75,75,10,10])
        self.assertGreater(ident.assoc_cost(old['sig'],near), ident.ACCEPT_THRESHOLD)
        self.assertLessEqual(ident.assoc_cost(old['sig'],near), .75)
        mp3,h3=associate([old],[{'key':0,'sig':near},{'key':1,'sig':near2}],1,threshold=.75)
        # Equal 0.55 costs: the canonical signature order selects the first enabled
        # candidate, not simply the smaller incoming key. Both second candidates are new.
        self.assertEqual(mp3[0][0], 'old'); self.assertTrue(mp3[1][2]); self.assertEqual(len(h3),1)
        self.assertEqual(set(h3[0]),{'type','eid','prev_eid','conf'})
        self.assertEqual((h3[0]['type'],h3[0]['prev_eid'],h3[0]['eid']),('identity_split','old',mp3[1][0]))
        self.assertTrue(0<=h3[0]['conf']<=1)

    def test_13_no_persisted_identity_merge_on_only_one_current_object(self):
        p=ent('a','bid',0); mp,_=associate([p],items([p['sig']]),1)
        self.assertEqual(mp[0][0],'a'); self.assertEqual(len(mp),1)

    def test_14_only_same_matching_count_no_duplicate_new_ids(self):
        p=[ent('a','x',0),ent('b','y',60)]; c=items([p[0]['sig'],p[1]['sig']])
        mp,_=associate(p,c,4)
        self.assertEqual(len(mp),len(c)); self.assertEqual(len({v[0] for v in mp.values()}),len(p))
        self.assertTrue(all(0.0 <= v[1] <= 1.0 for v in mp.values()))
        self.assertTrue(all(v[2] is False for v in mp.values()))

if __name__=='__main__': unittest.main(verbosity=2)
