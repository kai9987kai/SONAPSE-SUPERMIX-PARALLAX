"""Group-bootstrap signed-value regressors. Inference uses only the exported integers."""
import struct
import numpy as np
from .selector import FEATURES

SCALES=(8,60,2,1,1,10,8,1,1,1,20,4,11,1,1,127,127,1,4,1)
METHODS=("tree","linear","mlp","shuffled","prior")
WIDTH=6
SEED_COUNT=5
MLP_COUNT=(len(FEATURES)+2)*WIDTH+1
GAIN_FLOOR=4  # hundredths
MAGIC=b"PXV1"


def normalise(row):
    if len(row)!=len(SCALES):
        raise ValueError("feature count")
    return [(int(x)*64+d//2)//d for x,d in zip(row,SCALES,strict=True)]


def tree(x,y):
    # Complete depth-three layout. Repeated leaf means implement early stops.
    nodes=[0]*14
    leaves=[0]*8
    def build(i,ids):
        m=float(y[ids].mean())
        if i>=7:
            leaves[i-7]=int(round(127*m))
            return
        best=1.e-12
        children=(ids,ids)
        if len(ids)>=24:
            for j in range(x.shape[1]):
                values=x[ids,j]
                for t in np.unique(values)[:-1]:
                    lo=ids[values<=t]
                    hi=ids[values>t]
                    if min(len(lo),len(hi))<12:
                        continue
                    gain=len(lo)*(y[lo].mean()-m)**2+len(hi)*(y[hi].mean()-m)**2
                    if gain>best:
                        best=gain
                        nodes[2*i:2*i+2]=[j,int(t)]
                        children=(lo,hi)
        build(i*2+1,children[0])
        build(i*2+2,children[1])
    build(0,np.arange(len(y)))
    return nodes+leaves


def ridge(x,y):
    reg=np.eye(x.shape[1])*(len(y)*.012)
    reg[-1,-1]=0.
    return np.linalg.solve(x.T@x+reg,x.T@y)


def neural(x,y,rng):
    """One hidden layer, six ReLUs. Full-batch Adam with a fixed stopping epoch."""
    a=rng.normal(0,.24,(WIDTH,x.shape[1]))
    b=rng.normal(0,.2,WIDTH+1)
    m=[np.zeros_like(a),np.zeros_like(b)]
    v=[np.zeros_like(a),np.zeros_like(b)]
    for i in range(1,181):
        h=np.maximum(x@a.T,0)
        err=(h@b[:-1]+b[-1]-y)*2/len(y)
        ga=((err[:,None]*b[:-1])*(h>0)).T@x+.002*a
        gb=np.r_[err@h,err.sum()]+.002*b
        for k,(param,grad) in enumerate(((a,ga),(b,gb))):
            m[k]=.9*m[k]+.1*grad
            v[k]=.999*v[k]+.001*grad**2
            param-=.012*(m[k]/(1-.9**i))/(np.sqrt(v[k]/(1-.999**i))+1.e-8)
    return np.rint(np.r_[a.ravel(),b]*32).clip(-127,127).astype(int).tolist()


def fit(frames,seeds):
    if len(seeds)!=SEED_COUNT or len(set(seeds))!=SEED_COUNT:
        raise ValueError("five distinct seeds required")
    if any(not f["cluster"].startswith("development/") for f in frames):
        raise ValueError("forbidden training partition")
    ids=sorted(set(f["cluster"] for f in frames))
    grouped={key:[i for i,f in enumerate(frames) if f["cluster"]==key] for key in ids}
    data={k:[] for k in METHODS}
    for seed in seeds:
        rng=np.random.default_rng(seed)
        chosen=rng.integers(len(ids),size=len(ids))
        sampled=[frames[i] for j in chosen for i in grouped[ids[j]]]
        raw=np.array([v for f in sampled for v in f["x"]],int)
        y=np.array([v for f in sampled for v in f["y"]],float)
        x=np.array([normalise(row)+[64] for row in raw],float)/64
        data["tree"].extend(tree(raw,y))
        data["mlp"].extend(neural(x,y,np.random.default_rng([seed,19])))
        data["linear"].append(ridge(x,y))
        data["shuffled"].append(ridge(x,np.random.default_rng([seed,23]).permutation(y)))
    for key in ("linear","shuffled"):
        data[key]=np.rint(np.mean(data[key],axis=0)*4096).clip(-32767,32767).astype(int).tolist()
    return {name:dict(kind=name,values=values) for name,values in data.items()}


def shape(kind):
    return {"linear":"21h","shuffled":"21h","tree":"110b",
            "mlp":f"{MLP_COUNT*SEED_COUNT}b","prior":"0b"}[kind]


def export_artifact(model):
    name=model["kind"]
    return MAGIC+bytes([METHODS.index(name),len(FEATURES)])+struct.pack("<"+shape(name),*model["values"])


def decode_artifact(data):
    if len(data)<6 or data[:4]!=MAGIC or data[4]>=len(METHODS) or data[5]!=len(FEATURES):
        raise ValueError("PXV1 header")
    name=METHODS[data[4]]
    try:
        values=list(struct.unpack("<"+shape(name),data[6:]))
    except struct.error as ex:
        raise ValueError("PXV1 size") from ex
    if name=="tree" and any(not 0<=values[base+i]<len(FEATURES) for base in range(0,len(values),22)
                            for i in range(0,14,2)):
        raise ValueError("tree node")
    return dict(kind=name,values=values)


def value(model,row):
    """Exact integer numerator and scale. No runtime randomness."""
    name,v=model["kind"],model["values"]
    if name=="prior":
        return 0,1
    if name=="tree":
        total=0
        for base in range(0,len(v),22):
            j=0
            for _ in range(3):
                feature,cut=v[base+2*j:base+2*j+2]
                j=2*j+1+int(row[feature]>cut)
            total+=v[base+14+j-7]
        return total,127*SEED_COUNT
    x=normalise(row)+[64]
    if name in ("linear","shuffled"):
        return sum(a*b for a,b in zip(x,v,strict=True)),64*4096
    if name!="mlp":
        raise ValueError(name)
    total=0
    for base in range(0,len(v),MLP_COUNT):
        total+=v[base+MLP_COUNT-1]*2048
        for h in range(WIDTH):
            j=base+h*len(x)
            z=sum(a*b for a,b in zip(x,v[j:j+len(x)],strict=True))
            total+=max(z,0)*v[base+WIDTH*len(x)+h]
    return total,65536*SEED_COUNT


def predict_action(model,features,local,donor):
    values=[value(model,f) for f in features]
    # The reference is the observed local counterfactual, always zero by definition.
    values[local]=(0,values[local][1])
    best=max(range(4),key=lambda i:(values[i][0],int(i==local),int(i==donor),-i))
    score,scale=values[best]
    if 100*score<=GAIN_FLOOR*scale:
        best=local
    return best,best not in (local,donor),"signed value "+model["kind"]
