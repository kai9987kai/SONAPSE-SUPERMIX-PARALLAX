"""Independent paired scorer. No controller code, training labels, or online estimates."""
from __future__ import annotations
from collections import defaultdict, Counter
import math
import numpy as np
from .worlds import PRIMARY

ENDPOINTS=("transfer","joint","healthy","random","structured","scene")
ALPHA=.05/6
TOL=(0.,0.,-1.,-2.,-2.,-2.)


def summary(left,right,scale=100):
    a=np.asarray(left,dtype=float)
    b=np.asarray(right,dtype=float)
    if a.shape!=b.shape or a.ndim!=1 or not len(a):
        raise ValueError("unmatched groups")
    diff=a-b
    return dict(n=len(a),left=int(a.sum()),right=int(b.sum()),
                left_pct=float(a.mean()*100),right_pct=float(b.mean()*100),
                wins=int((diff>0).sum()),ties=int((diff==0).sum()),losses=int((diff<0).sum()),
                delta_pp=float(scale*diff.mean()))


class Panel:
    """Keep only binary endpoints and aggregated resource counters for all methods."""
    def __init__(self,groups,rows):
        self.groups=groups
        self.by=defaultdict(dict)
        self.costs=defaultdict(Counter)
        self.methods=set()
        self.regimes=set()
        self.donors={}
        for r in rows:
            k,m,g=r["r"],r["m"],r["g"]
            if g in self.by[m,k]:
                raise ValueError("duplicate result")
            if g in self.donors and self.donors[g]!=r["D"]:
                raise ValueError("unmatched donor")
            self.donors[g]=r["D"]
            self.by[m,k][g]=r["win"]
            self.methods.add(m)
            self.regimes.add(k)
            self.costs[m,k].update(steps=r["steps"],probes=r["probes"],calls=r["calls"],
                   hits=r["hits"],overrides=r["overrides"],bytes=r["bytes"],n=1,
                   rejections=int(r["reject"]>=0),used=int(r["used"]>0),
                   agree_blocked=r["agree_blocked"],agreements=r["agree"],
                   blocked_probes=r["blocked_probes"],visible=r.get("door_visible",0))

    def paired(self,left,right,regime,keep=None):
        a,b=self.by[left,regime],self.by[right,regime]
        ga={i for i in a if keep is None or keep(self.groups[i])}
        gb={i for i in b if keep is None or keep(self.groups[i])}
        if ga!=gb or not ga:
            raise ValueError(f"unmatched {left}-{right} {regime}")
        ids=sorted(ga)
        av=[a[i] for i in ids]
        bv=[b[i] for i in ids]
        result=summary(av,bv)
        d=sum(self.donors[i] for i in ids)
        result.update(donor_wins=d,independent_clusters=len({self.groups[i]["cluster"] for i in ids}),
                      joint_left_pct=50*(d+sum(av))/len(ids),joint_right_pct=50*(d+sum(bv))/len(ids))
        joint=result["joint_left_pct"]-result["joint_right_pct"]
        if not math.isclose(joint,result["delta_pp"]/2,abs_tol=1.e-10):
            raise ValueError("joint identity")
        result["joint_delta_pp"]=joint
        return result

    def win_rates(self,subset=None):
        result={}
        for (m,r),items in self.by.items():
            values=[v for i,v in items.items() if subset is None or subset(self.groups[i])]
            if not values:
                continue
            result.setdefault(m,{})[r]=dict(wins=sum(values),n=len(values),pct=100*sum(values)/len(values))
        for m,table in result.items():
            if all(r in table for r in PRIMARY):
                table["primary_pct"]=sum(table[r]["pct"] for r in PRIMARY)/4
        return result


def cluster_parts(panel,c,l,b):
    """Columns are six estimands. Linked conditions use the same draw of the same group."""
    families=defaultdict(lambda:defaultdict(lambda:defaultdict(list)))
    for g in panel.groups:
        idx,k=g["id"],g["family"]
        def delta(regime,control):
            return panel.by[c,regime][idx]-panel.by[control,regime][idx]
        if k=="ordinary":
            u=[delta("persistent",l),sum(delta(r,b) for r in ("persistent","random","scene"))/8,
               0,delta("random",l),0,delta("scene",l)]
            families[k][g["topology"]][g["cluster"]].append(u)
        elif k=="healthy":
            families[k][g["topology"]][g["cluster"]].append([0,0,delta("healthy",l),0,0,0])
        else:
            families["structured"][k][g["cluster"]].append(
                [0,delta("structured",b)/8,0,0,delta("structured",l),0])
    parts=[]
    if set(families)!={"ordinary","healthy","structured"}:
        raise ValueError("incomplete primary strata")
    for family,tables in sorted(families.items()):
        n=sum(len(sub) for sub in tables.values())
        for stratum,sub in sorted(tables.items()):
            mat=np.array([np.mean(sub[key],axis=0) for key in sorted(sub)])
            parts.append((family,stratum,len(sub)/n,mat))
    return parts


def bootstrap(parts,draws=50000,seed=6185903):
    """Multinomial counts of *joint* unique vectors are exact empirical cluster resampling."""
    rng=np.random.default_rng(seed)
    estimates=np.zeros(6)
    replicates=np.zeros((draws,6))
    for _,_,weight,data in parts:
        n=len(data)
        estimates+=data.mean(axis=0)*weight
        values,count=np.unique(data,axis=0,return_counts=True)
        prob=count/n
        for i in range(0,draws,1000):
            k=min(draws-i,1000)
            replicates[i:i+k]+=weight*(rng.multinomial(n,prob,size=k)@values)/n
    return estimates,replicates


def kl_limit(x,n,alpha,upper):
    """Invert a one-sided Chernoff bound for a mean of independent [0,1] variables."""
    if n<1 or not 0<=x<=1:
        raise ValueError("support")
    if not upper:
        return 1-kl_limit(1-x,n,alpha,True)
    if x==0:
        return -math.expm1(math.log(alpha)/n)
    if x==1:
        return 1.
    lo,hi=x,1.
    for _ in range(54):
        mid=(lo+hi)/2
        if mid==1:
            return 1.
        if n*(x*math.log(x/mid)+(1-x)*math.log((1-x)/(1-mid)))>-math.log(alpha):
            hi=mid
        else:
            lo=mid
    return hi


def guarded(parts,j,percentile,alpha=ALPHA):
    """Cap a sparse percentile bound with a finite-sample gain-minus-loss bound."""
    support=({"ordinary":1},{"ordinary":3/8,"structured":1/8},{"healthy":1},
             {"ordinary":1},{"structured":1},{"ordinary":1})[j]
    strata=[]
    bound=0.
    sparse=False
    for family,scale in support.items():
        x=np.concatenate([data[:,j] for k,_,_,data in parts if k==family])/scale
        # Non-identical cluster means can differ. Every cluster within a family has equal weight.
        n=len(x)
        if min(int((x<0).sum()),int((x>0).sum()))<12:
            sparse=True
        gain=float(np.maximum(x,0).mean())
        loss=float(np.maximum(-x,0).mean())
        a=alpha/(2*len(support))
        finite=kl_limit(gain,n,a,False)-kl_limit(loss,n,a,True)
        bound+=scale*finite
        strata.append(dict(family=family,clusters=n,net_negative_clusters=int((x<0).sum()),
                  net_positive_clusters=int((x>0).sum()),zero_net_adverse_upper_pct=(
                       100*kl_limit(0,n,alpha/len(support),True) if not loss else None)))
    return dict(bootstrap_lower_pp=100*float(percentile),finite_lower_pp=100*bound,
               sparse_guard=sparse,support=strata,
               lower_pp=100*min(float(percentile),bound) if sparse else 100*float(percentile))


def decision(panel,c,l,b,draws=50000,seed=6185903):
    parts=cluster_parts(panel,c,l,b)
    est,reps=bootstrap(parts,draws,seed)
    lower=np.quantile(reps,ALPHA,axis=0,method="lower")
    tests={}
    for j,name in enumerate(ENDPOINTS):
        info=guarded(parts,j,lower[j])
        value=float(est[j])*100
        minimum=(5.,3.,None,None,None,None)[j]
        tests[name]=dict(delta_pp=value,**info,threshold_pp=TOL[j],minimum_pp=minimum,
                  passed=bool((minimum is None or value>=minimum) and info["lower_pp"]>TOL[j]))
    contrasts={base:{r:panel.paired(c,method,r) for r in sorted(panel.regimes)
                         if panel.by.get((c,r)) and panel.by.get((method,r))}
               for base,method in (("L",l),("B",b))}
    joint=sum(contrasts["B"][r]["joint_delta_pp"] for r in PRIMARY)/4
    if not math.isclose(joint,tests["joint"]["delta_pp"],abs_tol=1.e-9):
        raise ValueError("unequally repeated clusters require reweighting")
    return dict(candidate=c,local=l,competitor=b,draws=draws,seed=seed,alpha=ALPHA,
                tests=tests,contrasts=contrasts,statistical_pass=all(x["passed"] for x in tests.values()))


def factorial(panel,prefix=""):
    result={}
    for r in sorted(panel.regimes):
        m=lambda name:prefix+name
        if not all(panel.by.get((m(name),r)) for name in ("I1","I2","D1","D2")):
            continue
        i=panel.paired(m("I2"),m("I1"),r)
        d=panel.paired(m("D2"),m("D1"),r)
        result[r]=dict(immediate=i,delayed=d,interaction_i_minus_d_pp=i["delta_pp"]-d["delta_pp"])
    return result


def projections(panel,c,l,b):
    """Traffic projections, never passed off as new multi-recipient deployments."""
    rows=[]
    for r in ("random","structured"):
        for retention in (0,.25,.5,.75,1.):
            for reuse in (1,2,4,8):
                row=dict(alternative=r,retention=retention,recipients=reuse)
                for m in sorted({c,l,b}):
                    def score(k):
                        a=panel.by[m,k]
                        return 100*sum(panel.donors[i]+reuse*v for i,v in a.items())/((reuse+1)*len(a))
                    row[m]=retention*score("persistent")+(1-retention)*score(r)
                rows.append(row)
    return rows
