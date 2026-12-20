"""T-630 controlled nonlinearly-coupled GUI-event toy probe: temporal parity/order labels with irrelevant temporal class cues.
Same exogenous feature stream training/logistic/MLP controls. No external capture/download; not universal neural paradigm evidence.
"""
from __future__ import annotations
import argparse,json,time,sys,inspect
from pathlib import Path
import numpy as np
F=4;T=4;RES=48;N_TRAIN=384;N_TEST=192;SEEDS=(630,631,632);LABELS=['transition_class0','transition_class1','transition_class2','transition_class3']

def stream(seed,n):
    r=np.random.default_rng(seed);B=r.integers(0,2,(n,T)).astype(np.float32);A=r.integers(0,2,(n,T)).astype(np.float32);# Nonlinear target: parity of all A bits combined with B's temporal transitions (time order)
    # Auxiliary irrelevant per-timestep bits plus label-correlated single-frame pixels not enough alone to infer chronological AND.
    U=r.uniform(0,1,(n,T));base=r.integers(0,4,n);# Nuisance easier correlation, nonlinear tie broken by history
    labels=(np.sum(A,axis=1)%2 + 2*(B[:,-1]!=B[:,0]) + (A[:,-1]*B[:,-1])).astype(int)%4
    # Provide pixels=two blobs B[0] red, B[1] blue, A[2] green, A[3] other independent; each sample's order matters. No explicit target.
    X=r.normal(0,.035,(n,T,F+1)).astype(np.float32);X[:,:,0]=A*0.8+(A==0)*-.15;X[:,:,1]=B*0.9-(B==0)*.2;X[:,:,2]=U;X[:,:,3]=(B[:,::-1])*.5;X[:,:,4]=labels*.1+U*.1
    # Deliberately 0/1 pulses as pixel-presence proxies not real RGB frames; parity split across 4 steps requires history not one current value.
    return X[:,:,:4],labels

# Stable-tuned MLP (not undertrained) vs leaky state integrator with linear readout trainable using simple recurrence chosen before accuracy.
class Model:
    def __init__(self,x,y,seed,kind,hidden=RES,epochs=900):
        self.kind=kind;self.mu=x.mean((0,1));sd=x.std((0,1));self.sd=np.where(sd>1e-6,sd,1);self.xmean=(x-self.mu)/self.sd;r=np.random.default_rng(seed)
        if kind in ('reservoir','snn_like'):
            self.U=r.normal(0,.9/np.sqrt(F),(F,hidden));self.R=r.normal(0,1,(hidden,hidden));self.R*=.85/max(abs(np.linalg.eigvals(self.R)));self.leak=.9 if kind=='snn_like' else .4;z=self.embed(self.xmean);a=np.zeros((z.shape[1],4));self.readout=(self.Wr,self.br)=[np.zeros((z.shape[1],4),dtype=np.float32),np.zeros(4,dtype=np.float32)];self.fit_head(z,y)
        elif kind=='mlp':
            self.W1=r.normal(0,.8/np.sqrt(F*T),(F*T,hidden));self.b1=np.zeros(hidden);self.W2=r.normal(0,.35/np.sqrt(hidden),(hidden,4));self.b2=np.zeros(4);flat=self.xmean.mean(1);self.flat=flat
            for _ in range(epochs):
                h=np.maximum(0,flat@self.W1+self.b1);lg=h@self.W2+self.b2;lg-=lg.max(1,keepdims=True);p=np.exp(lg);p/=p.sum(1,keepdims=True);p[np.arange(len(y)),y]-=1;self.W2-=.14*(h.T@p/len(y)+.002*self.W2);self.b2-=.14*p.mean(0);gh=(p@self.W2.T)*(flat@self.W1+self.b1>0);self.W1-=.14*(flat.T@gh/len(y)+.002*self.W1);self.b1-=.14*gh.mean(0)
        elif kind=='linear':self.fit_head(self.xmean.mean(1),y)
    def embed(self,z):
        h=np.zeros((len(z),self.R.shape[0]));out=[]
        for t in range(z.shape[1]):h=np.tanh((1-self.leak)*h@self.R+self.leak*z[:,t]@self.U);out.append(h.copy())
        return np.concatenate(out,axis=1)
    def fit_head(self,z,y,epochs=500):
        q=(z-self.fmean)/self.fsd;
        for _ in range(epochs):
            logits=q@self.Wr+self.br;logits-=logits.max(1,keepdims=True);p=np.exp(logits);p/=p.sum(1,keepdims=True);p[np.arange(len(y)),y]-=1;self.Wr-=.2*(q.T@p/len(y)+.002*self.Wr);self.br-=.2*p.mean(0)
    def predict(self,x):
        z=(x-self.mu)/self.sd
        if self.kind=='mlp':return np.argmax(np.maximum(0,z.mean(1)@self.W1+self.b1)@self.W2+self.b2,1)
        features=z.mean(1) if self.kind=='linear' else self.embed(z);return np.argmax((features-self.fmean)/self.fsd@self.Wr+self.br,1)
    @property
    def fmean(self):
        if not hasattr(self,'_fm'):self._fm=self._trainfeat.mean(0)
        return self._fm
    @property
    def fsd(self):
        if not hasattr(self,'_fs'):
            z=self._trainfeat.std(0);self._fs=np.where(z>1e-6,z,1)
        return self._fs
    def __setattr__(self,k,v):
        if k=='self':pass
        if k in ('_fm','_fs'):super().__setattr__(k,v);return
        super().__setattr__(k,v)


def fit(kind,x,y,seed,hidden=RES,epochs=900):
    model=object.__new__(Model);model.kind=kind;model.mu=x.mean((0,1));sd=x.std((0,1));model.sd=np.where(sd>1e-6,sd,1);z=(x-model.mu)/model.sd;r=np.random.default_rng(seed)
    if kind in ('reservoir','snn_like'):
        model.U=r.normal(0,.9/np.sqrt(F),(F,hidden));R=r.normal(0,1,(hidden,hidden));model.R=R*.85/max(abs(np.linalg.eigvals(R)));model.leak=.8 if kind=='snn_like' else .4;features=model.embed(z);model._trainfeat=features;model.Wr=np.zeros((features.shape[1],4));model.br=np.zeros(4);model.fit_head(features,y)
    elif kind=='mlp':
        D=hidden;model.W1=r.normal(0,.8/np.sqrt(F*T),(F*T,D));model.b1=np.zeros(D);model.W2=r.normal(0,.35/np.sqrt(D),(D,4));model.b2=np.zeros(4);flat=z.mean(1)
        for _ in range(epochs):
            h=np.maximum(0,flat@model.W1+model.b1);lg=h@model.W2+model.b2;lg-=lg.max(1,keepdims=True);p=np.exp(lg);p/=p.sum(1,keepdims=True);p[np.arange(len(y)),y]-=1;model.W2-=.12*(h.T@p/len(y)+.002*model.W2);model.b2-=.12*p.mean(0);gh=(p@model.W2.T)*(flat@model.W1+model.b1>0);model.W1-=.12*(flat.T@gh/len(y)+.002*model.W1);model.b1-=.12*gh.mean(0)
    elif kind=='linear':model._trainfeat=z.mean(1);model.Wr=np.zeros((F,4));model.br=np.zeros(4);model.fit_head(model._trainfeat,y)
    return model


def timing(model,x,repeats=70):
    tmp=np.asarray(x[:1]);ts=[]
    for i in range(repeats+4):
        a=time.perf_counter_ns();model.predict(tmp);v=(time.perf_counter_ns()-a)/1e6
        if i>=4:ts.append(v)
    return {'single_record_ms_p50':float(np.median(ts)),'single_record_ms_p95':float(np.percentile(ts,95)),'runs':repeats}


def train_only_seconds(kind,x,y,seed):
    a=time.perf_counter_ns();fit(kind,x,y,seed);return (time.perf_counter_ns()-a)/1e6


def count(m):
    if m.kind=='mlp':return {'learned_parameters':int(m.W1.size+m.b1.size+m.W2.size+m.b2.size),'state_per_sample':RES,'fixed_recurrent':0}
    if m.kind=='linear':return {'learned_parameters':int(m.Wr.size+m.br.size),'state_per_sample':0,'fixed_recurrent':0}
    return {'learned_readout_parameters':int(m.Wr.size+m.br.size),'recurrent_fixed':int(m.R.size+m.U.size),'state_per_sample':RES,'floating_fixed_recurrent_floats':int(m.R.size+m.U.size)}


def run():
    rows=[]
    for seed in SEEDS:
        xtr,ytr=stream(seed,N_TRAIN);xte,yte=stream(seed+1000,N_TEST)
        for j,kind in enumerate(['reservoir','mlp','snn_like','linear']):
            m=fit(kind,xtr,ytr,seed+41+j);pred=m.predict(xte);ok=int(np.sum(pred==yte));r={'seed':seed,'model':kind,'correct':ok,'N':N_TEST,'accuracy':float(ok/N_TEST),'correct_by_label':{str(k):int(np.sum(pred[yte==k]==k)) for k in range(4)},'counts_by_label':{str(k):int(np.sum(yte==k)) for k in range(4)},'weights':count(m),**timing(m,xte)};rows.append(r)
    return {'scope':'Toy synthetic four-step temporal event/presence feature stream with temporal parity and order-coded labels; no actual images/OCR/read text and no proof large GUI tasks. No external trained weights or downloads. Numeric comparisons include MLP + linear baseline constraints.','input_shape':[N_TRAIN,T,F],'sensing':'No pixel capture. Stream generated as engineered bits/gaussian features independent/coupled label.','PARAMETER_explicit':'snn_like is only a leaky recurrent state transition with tanh applied to combined drive; NOT a biologically real neuron membrane or spiking gradient model. No spike count/energy measured.','actual_trainable_shape':{'hidden':RES,'epochs':900,'nonlinear_MLP_joint_backprop':True,'reservoir_snn_like_frozen_dynamics':True,'linear_readout':True},'results':rows}


if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True);o=ap.parse_args().output;o.mkdir(parents=True,exist_ok=True);d=run();(o/'probe-results.json').write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print([(q['seed'],q['model'],q['correct'],q['single_record_ms_p50'],q['weights']) for q in d['results']])
