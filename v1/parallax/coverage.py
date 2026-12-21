"""Supplementary linked null stress test. No cohort input or changes to the frozen procedure."""
import time
import numpy as np
from .io import ROOT,RUNS,REPORTS,dump,filehash,mark,space,read
from .statistics import bootstrap,guarded,ENDPOINTS,ALPHA
from .power import wilson

SEED=6250176
N=1000


def panel(rng,gain,loss):
    def sample(size):
        u=rng.random(size)
        return (u<gain).astype(int)-(u>1-loss)
    # Ordinary outcomes are correlated when the same case has several conditions.
    v=sample((512,3))
    shared=rng.random(512)<.6
    v[shared,1:]=v[shared,:1]
    ordinary=np.zeros((512,6))
    ordinary[:,[0,3,5]]=v
    ordinary[:,1]=v.sum(1)/8
    healthy=np.zeros((512,6))
    healthy[:,2]=sample(512)
    # Eight maps per device. Half of the paired devices share one outcome on all maps.
    raw=sample((96,8))
    same=rng.random(96)<.5
    raw[same,1:]=raw[same,:1]
    structure=np.zeros((96,6))
    structure[:,4]=raw.mean(1)
    structure[:,1]=structure[:,4]/8
    return [("healthy","maze",.25,healthy[:128]),("healthy","rect",.75,healthy[128:]),
            ("ordinary","maze",.25,ordinary[:128]),("ordinary","rect",.75,ordinary[128:]),
            ("structured","column",2/3,structure[:64]),("structured","row",1/3,structure[64:])]


def check(gain,loss,seed,draws,trials):
    rng=np.random.default_rng(seed)
    counts=np.zeros(6,dtype=int)
    sparse=counts.copy()
    family=0
    true=np.array([1,.5,1,1,1,1])*(gain-loss)*100.
    for k in range(trials):
        p=panel(rng,gain,loss)
        _,sim=bootstrap(p,draws,int(rng.integers(1<<62)))
        lower=np.quantile(sim,ALPHA,axis=0,method="lower")
        adjusted=[guarded(p,j,bound) for j,bound in enumerate(lower)]
        sparse+=np.array([x["sparse_guard"] for x in adjusted],int)
        fail=np.array([x["lower_pp"] for x in adjusted])>true+1.e-12
        family+=int(np.any(fail))
        counts+=fail
    return dict(gain=gain,loss=loss,seed=seed,trials=trials,draws=draws,
         family_misses=family,coverage=1-family/trials,wilson_95=wilson(trials-family,trials),
         misses=dict(zip(ENDPOINTS,counts.tolist())),guard_counts=dict(zip(ENDPOINTS,sparse.tolist())))


def run():
    start=time.monotonic()
    space(True)
    results=[]
    for j,(a,b,n,reps) in enumerate(((.1,.1,4096,N),(.0045,.0045,4096,N),
                        (.001,.01,4096,N),(.1,.1,50000,100))):
        out=check(a,b,SEED+j,n,reps)
        results.append(out)
        print(j,out["coverage"],out["wilson_95"],flush=True)
    result=dict(experiment="Linked synthetic checks only. They do not replace the registered tests.",
       ordinary=512,healthy=512,row=32,column=64,maps_per_pair=8,ordinary_shared=.6,
       structured_shared=.5,procedures=filehash(ROOT/"parallax/statistics.py"),results=results)
    path=dump(REPORTS/"coverage-linked.json",result)
    mark("python -m parallax.coverage",start,[path],
         "python -m parallax run --profile confirm --frozen --resume --workers 3",
         "Finite simulations under selected laws are not a general coverage theorem.")


if __name__=="__main__":
    run()
