"""T-630 minimal frozen recurrent reservoir vs MLP on deterministic synthetic GUI-event toy samples; not actual UI understanding.
No training of recurrence, no external data, no package downloads/GUI. Deliberately basic purely-NumPy test.
"""
from __future__ import annotations
import argparse,json,platform,time
from pathlib import Path
import numpy as np

F=6;T=4;C=4;RES=48;N_TRAIN=192;N_TEST=96;LABELS=['accent_left','accent_right','large_change','status_note']


def data(seed,n):
    r=np.random.default_rng(seed);labels=r.integers(0,C,size=n);x=np.zeros((n,T,F),dtype=np.float32)
    for i in range(n):
        y=int(labels[i]);pulse=np.zeros((T,F),dtype=np.float32)
        kinds=[[1,0,0,0],[0,1,0,0],[1,1,1,0],[0,0,0,0]][y];role=[[0,0],[1,1],[0,1],[0,0]][y];shape=[0,0,1,-1][y]
        for t in range(T):
            a=kinds[t];pulse[t,0]=a;pulse[t,1]=role[0] if a else 0;pulse[t,2]=role[1] if a else 0;pulse[t,3]=1 if t==0 else 0;pulse[t,4]=r.normal(0,.22) if a else r.normal(0,.1);pulse[t,5]=r.normal(0,1)
        x[i]=pulse
        # Label requires nonlinear AND of current/previous bit plus role; no explicit label/value encoded in one feature. Not real OCR/object model.
        x[i,:,1]=0;x[i,:,2]=0
        for t in range(T):
            early=int(np.sum(kinds[:t+1])%2);x[i,t,1]=float(early and kinds[t]);x[i,t,2]=float(early*shape if shape>=0 else early and kinds[max(0,t-1)]==1);x[i,t,3]=float((y in (0,2)) and (kinds[t] or t==0));x[i,t,4]=float((y in (1,2)) and kinds[t]);x[i,t,5]=float(role[1])*float(np.sum(kinds[:t+1])>=1)
    return x,labels


class Model:
    def __init__(self,x,y,seed,kind='reservoir',hidden=RES):
        self.kind=kind;r=np.random.default_rng(seed);self.mu=x.mean((0,1));s=x.std((0,1));self.sd=np.where(s>1e-6,s,1);z=(x-self.mu)/self.sd;D=F*hidden if False else hidden
        if kind=='reservoir':
            raw=r.normal(0,1,(hidden,hidden));radius=float(max(abs(np.linalg.eigvals(raw))));self.R=np.float32(.80/radius)*raw;self.U=r.normal(0,.46/np.sqrt(F),(F,hidden));features=self.encode(z)
        elif kind=='mlp':
            self.W1=r.normal(0,.45/np.sqrt(F),(F,hidden));self.b1=np.zeros(hidden);self.W2=r.normal(0,.35/np.sqrt(hidden),(hidden,C));self.b2=np.zeros(C);features=z.mean(1);zraw=features
            # Unpenalized bias and small L2. This is one hidden layer MLP trained jointly, not strictly linear baseline.
            for step in range(1600):
                h=np.maximum(0,features@self.W1+self.b1);lg=h@self.W2+self.b2;lg-=lg.max(1,keepdims=True);p=np.exp(lg);p/=p.sum(1,keepdims=True);p[np.arange(len(y)),y]-=1;self.W2-=.14*(h.T@p/len(y)+.002*self.W2);self.b2-=.14*p.mean(0);g2=(p@self.W2.T)*(features@self.W1+self.b1>0);self.W1-=.14*(features.T@g2/len(y)+.002*self.W1);self.b1-=.14*g2.mean(0)
            return
        elif kind=='linear':
            features=z.mean(1)
        elif kind=='shuffled_reservoir':
            R=raw;self.R=np.float32(.80/radius)*R;self.U=r.normal(0,.46/np.sqrt(F),(F,hidden));features=self.encode(z)
            # Learn readout to predict randomized labels, not valid spatial-temporal class evidence.
            y=r.permutation(y)
        self.Wr=np.zeros((features.shape[1],C));self.br=np.zeros(C)
        for step in range(900):
            lg=features@self.Wr+self.br;lg-=lg.max(1,keepdims=True);p=np.exp(lg);p/=p.sum(1,keepdims=True);p[np.arange(len(y)),y]-=1;self.Wr-=.19*(features.T@p/len(y)+.004*self.Wr);self.br-=.19*p.mean(0)
    def encode(self,z):
        h=np.zeros((len(z),self.R.shape[0]));out=[]
        for t in range(z.shape[1]):h=np.tanh(.7*(h@self.R)+z[:,t]@self.U);out.append(h.copy())
        return np.concatenate(out,axis=1)
    def score(self,x):return self.predict(x)
    def predict(self,x):
        z=(x-self.mu)/self.sd
        if self.kind=='mlp':return np.argmax(np.maximum(0,z.mean(1)@self.W1+self.b1)@self.W2+self.b2,axis=1)
        features=z.mean(1) if self.kind=='linear' else self.encode(z);return np.argmax(features@self.Wr+self.br,axis=1)


def summarize(model,X,Y,trials=200):
    pred=model.predict(X);correct=pred==Y;acc=float(correct.mean());per={cls:int(correct[Y==i].sum()) for i,cls in enumerate(LABELS)};ni={cls:int((Y==i).sum()) for i,cls in enumerate(LABELS)}
    times=[]
    for i in range(trials+3):
        t=time.perf_counter_ns();model.predict(X);ms=(time.perf_counter_ns()-t)/1e6
        if i>=3:times.append(ms)
    tt=np.array(times);return {'n':len(Y),'accuracy':acc,'correct':int(correct.sum()),'correct_per_class_counts':per,'n_per_class':ni,'batch_latency_ms':{'runs':trials,'p50':float(np.percentile(tt,50)),'p95':float(np.percentile(tt,95))},'single_record_latency_ms':latency_single(model,X)}


def latency_single(model,x,trials=300):
    timings=[]
    for i in range(trials+5):
        a=time.perf_counter_ns();model.predict(x[:1]);dt=(time.perf_counter_ns()-a)/1e6
        if i>=5:timings.append(dt)
    v=np.asarray(timings);return {'runs':trials,'p50':float(np.median(v)),'p95':float(np.percentile(v,95)),'min':float(v.min()),'max':float(v.max())}


def parameters(model):
    if model.kind=='mlp':return {'trained_float_values':sum(v.size for v in [model.W1,model.b1,model.W2,model.b2]),'floating_state_per_stream':RES,'fixed_recurrent_float_values':0}
    if model.kind=='linear':return {'trained_weights':int(model.Wr.size+model.br.size),'fixed_recurrent_floats':0,'state_per_stream':0}
    return {'trained_readout_float_values':int(model.Wr.size+model.br.size),'fixed_recurrent_float_values':int(model.R.size+model.U.size),'floating_recurrent_state_per_stream':RES,'normalization_train_floats':2*F}


def run(seeds=(630,631,632)):
    rows=[];data_shape=None
    for seed in seeds:
        xtr,ytr=data(seed,N_TRAIN);xte,yte=data(seed+1000,N_TEST);data_shape=list(xtr.shape)
        for idx,kind in enumerate(['reservoir','mlp','linear']):
            model=Model(xtr,ytr,seed+idx+7,kind);result=summarize(model,xte,yte);result.update({'seed':seed,'model':kind});result['weights']=parameters(model);rows.append(result)
    return {'schema':'herness.t630.synthetic-reservoir.r0','scope':'Engineered synthetic 4-step event-feature toy benchmark; no full-screen/text/UI files, no OCR output or roles verified on real GUIs. Both learned baselines comparable access to same temporal inputs, no external trained model.','why':'Tests nonlinear class separation possible with simple frozen recurrence while showing not universal superiority over vanilla MLP/linear.','data':{'train':N_TRAIN,'test':N_TEST,'steps_per_sequence':T,'features_per_step':F,'feature_interpretation':'engineered pulse/blackout ghost/direction bits + Gaussian nuisance; deterministic synthetic labels, not raw pixel RGB','note':'label-role coupling is from deliberately synthetic parity/state relation; not claim class-wise role semantics/box localization or exact Screen IR compression.'},'torch_installed':False,'starts_download':False,'seeds':list(seeds),'cpu':platform.machine(),'model_reservoir_units':RES,'verdict_scope':'probe only; compare accuracy and actual CPU latency per model; no ideal-size/speed promise','results':rows} if False else {'schema':'herness.t630.synthetic-reservoir.r0','scope':'Engineered synthetic four-step temporal event-feature toy benchmark. Does not prove full-screen/text/UI understanding or roles on real GUIs. No actual GUI capture/OCR or external trained model used.','data':{'train':N_TRAIN,'test':N_TEST,'steps':T,'features_per_step':F,'interpretation':'Synthetic pulse/blackout ghost/direction bits and nuisance noise, deterministic engineered labels; not real RGB pixels or verified semantic roles.'},'seeds':list(seeds),'input_shape':data_shape,'cpu':platform.machine(),'reservoir_units':RES,'results':rows}


def main():
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args();result=run();a.output.mkdir(parents=True,exist_ok=True);(a.output/'reservoir-results.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(json.dumps({'shape':result['input_shape'],'runs':[(q['seed'],q['model'],q['accuracy'],q['batch_latency_ms']['p50'],q['single_record_latency_ms']['p50']) for q in result['results']]},ensure_ascii=False))
if __name__=='__main__':main()
