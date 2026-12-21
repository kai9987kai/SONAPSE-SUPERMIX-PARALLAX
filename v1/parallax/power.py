"""Planning from development discordance only. No test seeds or test samples."""
from statistics import NormalDist
import time
import numpy as np
from .io import REPORTS, RUNS, read, dump, mark
from .statistics import Panel, ENDPOINTS, ALPHA, TOL, guarded, kl_limit
from .audit import read_rows,records
from .worlds import PRIMARY

REGIMES=PRIMARY+("healthy",)
PLAN_SEED=715631
Z=NormalDist().inv_cdf(1-ALPHA)


def wilson(k,n):
    z=1.96
    u=k/n
    center=(u+z*z/2/n)/(1+z*z/n)
    margin=z*np.sqrt(u*(1-u)/n+z*z/4/n/n)/(1+z*z/n)
    return [float(max(0,center-margin)),float(min(1,center+margin))]


def effects(panel,c,l):
    out={}
    for r in REGIMES:
        res=panel.paired(c,l,r)
        n,k=res["n"],res["wins"]+res["losses"]
        res["discordance"]=k/n
        res["wilson_95_discordance"]=wilson(k,n)
        res["planning_smoothing"]=(k+1)/(n+2)
        res["effect_se_pp"]=100*np.sqrt(max(0,(k/n-(res["delta_pp"]/100.)**2)/n))
        out[r]=res
    return out


def planning(panel,c,l,b,n,healthy,pairs,repeats,rho,seed=PLAN_SEED,trials=30000):
    if b!=l:
        raise ValueError("this plan requires coincident B and L")
    stats=effects(panel,c,l)
    d=np.array([stats[k]["delta_pp"]/100 for k in REGIMES])
    q=np.array([stats[k]["planning_smoothing"] for k in REGIMES])
    # Clustered ordinary regimes share source, map and mechanism. Estimate that correlation directly.
    keys=sorted(panel.by[c,"persistent"])
    linked=np.array([[panel.by[c,r][i]-panel.by[l,r][i] for r in ("persistent","random","scene")]
                     for i in keys])
    R=np.eye(5)
    R[np.ix_([0,1,3],[0,1,3])]=np.nan_to_num(np.corrcoef(linked.T))
    np.fill_diagonal(R,1.)
    R=.95*R+.05*np.eye(5)
    rng=np.random.default_rng(seed)
    z=rng.multivariate_normal(np.zeros(5),R,size=trials)
    n_eff=np.array([n,n,pairs*repeats/(1+(repeats-1)*rho),n,healthy])
    A=np.array([[1,0,0,0,0],[1/8,1/8,1/8,1/8,0],[0,0,0,0,1],
                [0,1,0,0,0],[0,0,1,0,0],[0,0,0,1,0]])
    cases={}
    for label,mu in (("empirical",d),("neutral",np.zeros(5)),
        ("transfer_only",np.array([.08,0,0,0,0])),
        ("both_at_boundary",np.array([.05,.06,.06,.07,0])),
        ("broad_gain",np.array([.08,.06,.04,.08,0])),
        ("adverse",np.array([.06,-.02,-.04,-.015,-.01]))):
        # Set discordance at least as large as the hypothesised effect.
        qc=np.maximum(q,np.abs(mu)+.005)
        se=np.sqrt((qc-mu**2)/n_eff)
        joint_se=np.sqrt(np.diag(A@(R*np.outer(se,se))@A.T))
        est=(mu+z*se)@A.T
        good=est-Z*joint_se>np.array(TOL)/100
        good[:,0]&=est[:,0]>=.05
        good[:,1]&=est[:,1]>=.03
        cases[label]=dict(recipient_delta_pp=dict(zip(REGIMES,(100*mu).tolist())),
           se_pp=(100*joint_se).tolist(),pass_fraction=dict(zip(ENDPOINTS,good.mean(axis=0).tolist())),
           all_six=float(np.all(good,axis=1).mean()))
    return dict(groups=dict(ordinary=n,healthy=healthy,structural_pairs=pairs,repeats=repeats),
                linked_correlation=R.tolist(),assumed_ICC=rho,variance_equivalent_n=n_eff.tolist(),
                scenarios=cases,trials=trials,seed=seed)


def coverage(seed=415072,trials=1000,draws=4096):
    """Six null contrasts, recomputing each empirical paired percentile from its counts."""
    rng=np.random.default_rng(seed)
    out={}
    for q in (.20,.009,0.):
        n=512
        failures=0
        p_false=0
        zero=0
        for _ in range(trials):
            errors=0
            for a,b,rest in rng.multinomial(n,[q/2,q/2,1-q],size=6):
                a,b=int(a),int(b)
                if not b:
                    zero+=1
                if a<=b:
                    continue
                boot=rng.multinomial(n,[a/n,b/n,1-(a+b)/n],size=draws)
                sample=boot[:,0]-boot[:,1]
                k=int((draws-1)*ALPHA)
                lo=np.partition(sample,k)[k]/n
                if min(a,b)<12:
                    lo=min(lo,kl_limit(a/n,n,ALPHA/2,False)-kl_limit(b/n,n,ALPHA/2,True))
                errors+=int(lo>0)
            failures+=int(errors>0)
            p_false+=errors
        out[str(q)]=dict(n=n,trials=trials,draws=draws,family_false_positives=failures,
            false_positives=p_false,zero_adverse=zero,coverage=1-failures/trials,
            wilson_95=wilson(trials-failures,trials))
    return out


def power():
    start=time.monotonic()
    choice=read(REPORTS/"development.json")["selected"]
    c,l,b=(choice[k] for k in ("C","L","B"))
    panel=Panel(records("development"),(row for row in read_rows("development") if row["m"] in {c,l,b}))
    scenarios={}
    for name,n,h,p,r,rho in (("start",2048,2048,512,4,.25),
        ("balanced",4096,4096,768,4,.25),("adopted",4096,4096,768,8,.25),
        ("independent_maps",4096,4096,768,8,0),("saturated_devices",4096,4096,768,8,1.)):
        scenarios[name]=planning(panel,c,l,b,n,h,p,r,rho)
    report=dict(candidate=c,local=l,competitor=b,stats=effects(panel,c,l),designs=scenarios,
      note="Normal paired planning approximation with shared-map correlation and assumed ICC. No test outcomes. "
           "Sparse safeguards may reduce power. Unseen topologies, columns and repeated-device ICC are extrapolations.",
      coverage=coverage(),coverage_seed=415072)
    path=dump(REPORTS/"power.json",report)
    mark("python -m parallax power",start,[path],"python -m parallax freeze --config configs/confirm.json",
       "Internal planning only. More maps cannot increase independent structured sensor identities.")
    for name,p in scenarios.items():
        print(name,[(s,round(v["all_six"],4)) for s,v in p["scenarios"].items()])
    print(report["coverage"])
    return report
