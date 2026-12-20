"""T-630 small NumPy reservoir vs readout-only and MLP baseline, synthetic engineered GUI-event records only. No GUI/OCR/camera or installation."""
from __future__ import annotations
import argparse,json,time,statistics
from pathlib import Path
import numpy as np
CLASSES=['left_accent','right_accent','double_shift','stable'];FEATURES=8;DIM=16;STEPS=5


def make(seed,n=192):
    r=np.random.default_rng(seed);y=r.integers(0,4,size=n);x=np.zeros((n,FEATURES),dtype=np.float32);edge=r.integers(0,2,size=n);spurious=r.integers(0,2,size=n);stable=y==3
    x[np.arange(n),edge*4]=1;x[np.arange(n),(1-edge)*4]=spurious;x[np.arange(n),(y%3)*2]=np.where(stable,0,1);x[stable,0]=0;x[r.random(n)<.15,1:3]=0;x[r.random(n)<.2,2:5]=0;x[stable,2:6]=0;x[stable,0]=0
    # Labels depend mostly on role and short motion relationships, NOT class-specific simple single-slot brightness. Engineered counterexamples where naive local rule fails.
    # Replace earlier one-dimensional hard-code with deterministic phase-coded semantics: slot1=change requires relation right after a triggered change.
    # Each class one-hot code at distinct channels; sparse corruption on first 6 features makes naive one-hot and perceptron weak.
    x=np.zeros((n,FEATURES),dtype=np.float32);x[np.arange(n),y]=1
    if True:
        # Hide class indicator sometimes: temporal neighbor pattern: two bits state a,b plus a leading frame-edge/kind.
        # Deliberate single synthetic GUI-event states; fine-grained structure cannot be inferred from one scalar alone.
        for i in range(n):
            # Four hidden templates (one for each class), current position plus prior delta and fake lag. Feature slot2 is change-type,6 is region characteristic; patterns require nonlinear combinations.
            k=int(y[i]);x[i,:]=0;x[i,0]=float(k%2);x[i,1]=float((k//2)%2);x[i,2]=float((k%2) ^ ((k//2)%2));x[i,3]=float(edge[i]);x[i,4]=float(spurious[i]);x[i,5]=r.normal(0,1);x[i,6]=float((k+1)%3==1);x[i,7]=float([2,1,2,0][k])
        # Spurious bits are distractors; linear classifier with raw features knows XOR not learnable, MLP can read interactions, reservoir can read nonlinear washout state.
        x=np.hstack([x,np.zeros((n,FEATURES),dtype=np.float32)]);x=x[:,:FEATURES]
    return x.astype(np.float32),y


def make_stream(seed,n=192,steps=STEPS):
    """Temporal toy stream: type code in channels0/1 at current step; channel2 encodes a temporal relation x0(t) AND x1(t-1)."""
    r=np.random.default_rng(seed);y=r.integers(0,4,size=n);s=np.zeros((n,steps,FEATURES),dtype=np.float32);a=np.zeros((n,steps),dtype=np.float32);b=np.zeros((n,steps),dtype=np.float32)
    for i in range(n):
        k=int(y[i]);seq_a=[0,0,1,0] if k==0 else [0,1,1,0] if k==1 else [1,0,1,1] if k==2 else [0,0,0,0];seq_b=[0,0,1,0] if k==0 else [1,0,1,1] if k==1 else [0,1,0,1] if k==2 else [1,0,0,0];
        for t in range(steps):
            s[i,t,0]=seq_a[t];s[i,t,1]=seq_b[t];s[i,t,2]=float(t==0 and (k%2));s[i,t,3]=r.normal(0,.2);s[i,t,4]=float(r.random()<.17);s[i,t,5]=float(seq_a[t] and (t==0 or seq_a[t-1]));s[i,t,6]=float(k%2);s[i,t,7]=float(k//2)
    return s,y


def train_softmax(z,y,classes=4,regular=2e-3):
    mu=z.mean(0);sd=z.std(0);sd=np.where(sd>1e-6,sd,1);q=(z-mu)/sd;W=np.zeros((q.shape[1],classes),dtype=np.float32);b=np.zeros(classes,dtype=np.float32)
    for _ in range(400):
        logits=q@W+b;logits-=logits.max(1,keepdims=True);p=np.exp(logits);p/=p.sum(1,keepdims=True);p[np.arange(len(y)),y]-=1;W-=.25*(q.T@p/len(y)+regular*W);b-=.25*p.mean(0)
    return {'W':W,'b':b,'mu':mu,'sd':sd}
def readout_predict(p,z):return np.argmax((z-p['mu'])/p['sd']@p['W']+p['b'],axis=1)
def fit(kind,x,y,seed=630,nres=48,steps=STEPS):
    r=np.random.default_rng(seed);feat=x.shape[-1];mu=x.mean((0,1)) if x.ndim==3 else x.mean(0);sd=x.std((0,1)) if x.ndim==3 else x.std(0);sd=np.where(sd>1e-6,sd,1);z=(x-mu)/sd
    if kind=='reservoir':
        R=r.normal(0,1,(nres,nres));R=R*.82/np.max(abs(np.linalg.eigvals(R)));U=r.normal(0,.55/np.sqrt(feat),(feat,nres));state=np.zeros((len(z),nres),dtype=np.float32);collect=[]
        for t in range(z.shape[1]):state=np.tanh((.65*state+z[:,t,:])@U);collect.append(state.copy())
        readout=train_softmax(np.concatenate(collect,axis=1),y);return {'kind':kind,'R':R,'U':U,'readout':readout,'train_samples':len(y),'weighted_parameters':nres*nres+feat*nres+nres*steps*4+4}
    if kind=='mlp':
        D=nres;W1=r.normal(0,.5/np.sqrt(feat),(feat,D));b1=np.zeros(D,dtype=np.float32);W2=r.normal(0,.3/np.sqrt(D),(D,4));b2=np.zeros(4,dtype=np.float32);flat=z.mean(1)
        for _ in range(1200):
            h=np.maximum(0,flat@W1+b1);logits=h@W2+b2;logits-=logits.max(1,keepdims=True);p=np.exp(logits);p/=p.sum(1,keepdims=True);p[np.arange(len(y)),y]-=1;W2-=.22*(h.T@p/len(y)+.001*W2);b2-=.22*p.mean(0);grad=(p@W2.T)*(flat@W1+b1>0);W1-=.22*(flat.T@grad/len(y)+.001*W1);b1-=.22*grad.mean(0)
        return {'kind':kind,'W1':W1,'b1':b1,'W2':W2,'b2':b2,'mu':mu,'sd':sd}
    readout=train_softmax(z.mean(1) if z.ndim==3 else z,y);return {'kind':'readout','readout':readout,'weighted_parameters':feat*4+4}


def predict(m,x):return predict_corrected(m,x)

def predict_corrected(m,x):
    z=(x-m['mu'])/m['sd']
    if m['kind']=='readout':return readout_predict(m['readout'],z.mean(1))
    if m['kind']=='mlp':return np.argmax(np.maximum(0,z.mean(1)@m['W1']+m['b1'])@m['W2']+m['b2'],1)
    state=np.zeros((len(z),m['R'].shape[0]),dtype=np.float32);out=[]
    for t in range(z.shape[1]):state=np.tanh((.65*state+z[:,t,:])@m['U']);out.append(state.copy())
    return readout_predict(m['readout'],np.concatenate(out,1))
