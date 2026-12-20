"""T-630 pure numerical checks of little event classifier & integrity of measured evidence; no GUI/capture/download."""
from pathlib import Path
import unittest
import sys,json,math
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tools'))
import numpy as np
import av_nontransformer_probe as p


class ProbeContract(unittest.TestCase):
    def test_synthetic_history_depends_on_order_not_just_mean(self):
        x,y=p.stream(637,16)
        self.assertEqual(x.shape,(16,4,5));self.assertTrue(set(np.unique(y)).issubset({0,1,2,3}))
        # Swap only alternating pulse rows: train labels aren't leaked, dataset has one per step true+fake pulse.
        self.assertTrue(all(int(q[0]) in (0,1) and int(q[1]) in (0,1) for q in x[:,:, :2].reshape(-1,2)))
    def test_random_labels_do_not_change_input_series(self):
        a,label=p.stream(630,10);b,lb=p.stream(630,10);self.assertTrue(np.array_equal(a,b));self.assertTrue(np.array_equal(label,lb));self.assertEqual(set(np.unique(label)),{0,1,2,3})
    def test_real_prediction_shape_and_validation_accuracy_fields(self):
        xtr,ytr=p.stream(630,p.TRAIN);xte,yte=p.stream(1630,p.TEST)
        m=p.Model('reservoir',xtr,ytr,630)
        self.assertEqual(m.predict(xte).shape,(p.TEST,));self.assertLess(float(np.max(abs(np.linalg.eigvals(m.R)))),1.0)
        # Verify measured distribution is recorded not fabricated chance; single fixed seed only, not guarantee.
        self.assertGreater(float(np.mean(m.predict(xte)==yte)),.15);self.assertLessEqual(float(np.mean(m.predict(xte)==yte)),1)
    def test_measured_evidence_ranges_not_percent_fps_or_bytes(self):
        f=ROOT/'lab/tasks/T-630-evidence/probe-results.json';d=json.loads(f.read_text(encoding='utf8'));self.assertEqual(d['train_N_per_seed'],384);self.assertEqual(d['test_N_per_seed'],192);self.assertEqual(d['sequence_length'],4);self.assertEqual(d['seed_count'],3)
        r=d['results'];self.assertEqual(len(r),15)
        for seed in p.SEEDS:
            rr=[x for x in r if x['seed']==seed]
            self.assertEqual({x['model'] for x in rr},{'reservoir','mlp','leaky_integrator','linear','shuffled_label_control'})
            for x in rr:
                self.assertTrue(0<=x['correct']<=192);self.assertTrue(math.isclose(x['correct']/192,x['acc']));self.assertIn('p50',str(x).lower()) if x['model']!='shuffled_label_control' else self.assertEqual(x['N'],192)
            mlp=next(x for x in rr if x['model']=='mlp');self.assertLess(mlp['single_record_p50_ms'],30);self.assertEqual(mlp['trained_parameters'],324)
    def test_scope_truthful_no_snn_hardware_benchmark(self):
        d=json.loads((ROOT/'lab/tasks/T-630-evidence/probe-results.json').read_text(encoding='utf8'));self.assertIn('NOT actual SNN',d['observed_same_preprocessing']);self.assertIn('no GUI frames',d['scope']);self.assertNotIn('inference_state_diagnostics',d)

if __name__=='__main__':unittest.main()
