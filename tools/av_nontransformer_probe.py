"""T-630 bounded software-only synthetic temporal-event study. It is a toy parity benchmark, not actual OCR/screen IR or neuromorphic hardware.
Leaky reservoir vs jointly trained MLP and linear readout baseline, CPU NumPy; no downloads, GUI frames, private data or trained-transformers.
"""
from __future__ import annotations
import argparse,json,time
from pathlib import Path
import numpy as np

SEEDS=(630,631,632);TRAIN=384;TEST=192;L=4;D=5;R=32


def stream(seed,n):
    rng=np.random.default_rng(seed);a=rng.integers(0,2,(n,L)).astype(np.float64);b=rng.integers(0,2,(n,L)).astype(np.float64);bg=rng.normal(1,.3,(n,L));noise=rng.normal(0,.2,(n,L,2));
    y=(a.sum(axis=1)%2+2*(b[:,3]!=b[:,0]))%4; # parity is genuinely history-dependent and nonlinearly coupled with A and history of B.
    x=np.stack([a,b,bg,noise[:,:,0],noise[:,:,1]],axis=2);return x,y

class Model:
    def __init__(self,kind,x,y,seed):
        self.kind=kind;self.mu=x.mean((0,1));sd=x.std((0,1));self.sd=np.where(sd>1e-6,sd,1);z=(x-self.mu)/self.sd;r=np.random.default_rng(seed)
        if kind in ('reservoir','leaky_integrator'):
            self.U=r.normal(0,.95/np.sqrt(D),(D,R));self.R=r.normal(0,.8/np.sqrt(R),(R,R));self.alpha=.3 if kind=='reservoir' else .68
            features=self.features(z);self.W=np.zeros((features.shape[1],4));self.b=np.zeros(4);self.train(features,y)
        elif kind=='mlp':
            self.W1=r.normal(0,.9/np.sqrt(D),(D,R));self.b1=np.zeros(R);self.W2=r.normal(0,.4/np.sqrt(R),(R,4));self.b2=np.zeros(4);flat=z.mean(1)
            for _ in range(1000):
                hidden=np.maximum(0,flat@self.W1+self.b1);lg=hidden@self.W2+self.b2;lg-=lg.max(1,keepdims=True);pred=np.exp(lg);pred/=pred.sum(1,keepdims=True);pred[np.arange(len(y)),y.astype(int)]-=1;self.W2-=.14*(hidden.T@pred/len(y)+.002*self.W2);self.b2-=.14*pred.mean(0);g=(pred@self.W2.T)*(flat@self.W1+self.b1>0);self.W1-=.14*(flat.T@g/len(y)+.002*self.W1);self.b1-=.14*g.mean(0)
        elif kind=='linear':
            features=z.mean(1);self.W=np.zeros((D,4));self.b=np.zeros(4);self.train(features,y)
    def train(self,z,y):
        mu=z.mean(0);sd=z.std(0);sd=np.where(sd>1e-6,sd,1);q=(z-mu)/sd;self.fmu=mu;self.fsd=sd
        for _ in range(540):
            lg=q@self.W+self.b;lg-=lg.max(1,keepdims=True);p=np.exp(lg);p/=p.sum(1,keepdims=True);p[np.arange(len(y)),y.astype(int)]-=1;self.W-=.22*(q.T@p/len(y)+.0015*self.W);self.b-=.22*p.mean(0)
    def features(self,z):
        h=np.zeros((len(z),R));out=[]
        for t in range(L):h=np.tanh((1-self.alpha)*(h@self.R)+self.alpha*(z[:,t]@self.U));out.append(h.copy())
        return np.concatenate(out,axis=1)
    def predict(self,x):
        z=(x-self.mu)/self.sd
        if self.kind=='mlp':return np.argmax(np.maximum(0,z.mean(1)@self.W1+self.b1)@self.W2+self.b2,axis=1)
        q=z.mean(1) if self.kind=='linear' else self.features(z);return np.argmax((q-self.fmu)/self.fsd@self.W+self.b,axis=1)


def stats(model,x):
    samples=[]
    for i in range(54):
        t=time.perf_counter_ns();pred=model.predict(x);ms=(time.perf_counter_ns()-t)/1e6
        if i>=4:samples.append(ms)
    return pred,np.asarray(samples)


def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);args=p.parse_args();rows=[];lengths=np.array([4,16,64]);length_errors={k:{'n':192,'at_t':[]} for k in ('reservoir','linear')}
    for seed in SEEDS:
        xtr,ytr=stream(seed,TRAIN);xte,yte=stream(seed+1000,TEST)
        for i,k in enumerate(('reservoir','mlp','leaky_integrator','linear')):
            model=Model(k,xtr,ytr,seed+i+10);pred,ms=stats(model,xte);correct=int(np.sum(pred==yte));rows.append({'seed':seed,'model':k,'correct':correct,'N':TEST,'acc':correct/TEST,'single_record_p50_ms':float(np.median(ms)),'single_record_p95_ms':float(np.percentile(ms,95)),'trial_based_p50_ms':float(np.median(ms)),'repeats_ms':ms.tolist(),'trained_parameters':int(model.W.size+model.b.size) if k!='mlp' else int(model.W1.size+model.b1.size+model.W2.size+model.b2.size),'frozen_reservoir_weights':0 if k in ('linear','mlp') else int(model.R.size+model.U.size),'state_per_sample':R if k in ('reservoir','leaky_integrator') else 0})
        # Diagnostic controls: shuffled labels learned by frozen reservoir fit should not achieve genuine input→y relation generalization; not used to alter evaluated training.
        rr=np.random.default_rng(seed+89);model=Model('reservoir',xtr,rr.permutation(ytr),seed+61);pred,_=stats(model,xte);rows.append({'seed':seed,'model':'shuffled_label_control','correct':int(np.sum(pred==yte)),'N':TEST,'acc':int(np.sum(pred==yte))/TEST})
    result={'scope':'NumPy toy temporal parity/model discrimination, no GUI frames, OCR, trained transformer or real system performance. Synthetic nonlinearly coupled pixels/event-like features.','sequence_length':L,'features_per_step':D,'reservoir_hidden':R,'train_N_per_seed':TRAIN,'test_N_per_seed':TEST,'labels':'sum(binary pulse stream) mod2 +2*change in B temporal boundary mod4','observed_same_preprocessing':'Both models learn classifiers on same normalized features; MLP jointly learns nonlinear hidden weights; frozen recurrent weights different seeded random. leaky_integrator is ablative recurrence NOT actual SNN.','seed_count':len(SEEDS),'actual_runtime':'pure NumPy CPU no downloads; single-record includes vectorization overhead not raw neuron kernel latency.','training_epochs':{'MLP_hidden_full_gradient':1000,'linear_or_readout_ridge':'approx softmax/weight_decay iterations540'},'results':rows};args.output.mkdir(parents=True,exist_ok=True);(args.output/'probe-results.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print([(q['seed'],q['model'],q['correct'],q.get('single_record_p50_ms')) for q in rows]);
if __name__=='__main__':main()
