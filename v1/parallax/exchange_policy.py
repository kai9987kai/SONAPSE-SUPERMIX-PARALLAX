"""Observation-only adapter. No task labels or erased speech are accepted at this boundary."""
from __future__ import annotations
import math
import numpy as np

from .learning import predict_action
from .selector import choose, FEATURES


def feature_rows(diff,support,streak,rank,frame_gap,prior_gap,distinct):
    """Create the four candidate actions. One time unit is available per new packet."""
    conflict=max(0,int(rank)-6) if rank else 0
    base=(0,60,1,1,int(support==1),min(10,conflict),int(streak))
    proposals=[]
    features=[]
    for act in range(4):
        paid=int(act>=2)
        # Pay only for a different, currently unheard digit. Both slots are symmetric
        # at this boundary. No peeking at the marginal accuracy of either missing voice.
        gain=(4+min(3,support))*diff*paid
        cost=paid
        legal=int(not paid and (act==0 or not diff))
        prior=int(not paid and (act==1 or not diff))
        proposals.append(dict(action=act,gain=gain,cost=cost,unseen=paid,probability=100,
                           relevant=int(diff and paid)))
        features.append((*base,legal,prior,paid,distinct*paid,cost,gain,int(act==0),
                         int(act==(1 if diff else 0)),int(frame_gap),int(prior_gap),
                         0,2*diff,1-diff))
    if any(len(row)!=len(FEATURES) for row in features):
        raise ValueError("feature adapter drift")
    return features,proposals


def incoming(states,initial):
    old=np.full_like(states,initial)
    old[:,1:]=states[:,:-1]
    return old.ravel()


def process(speech,cameras,length,ex,fixed):
    """EX1 bytes summarize free evidence only. All arrays are causal along each stream."""
    if len(speech)%length or len(speech)!=len(cameras):
        raise ValueError("expected complete same-length streams")
    like=fixed.likelihood(speech,cameras)
    states,ranks=ex.stream(like.reshape(-1,length,24))
    old=incoming(states,ex.RESET)
    previous=ex.SUPPORT[old]
    output=dict(state=states.ravel(),rank_value=ranks.ravel(),before=old)
    columns={}
    for i in range(0,len(speech),256):
        sl=slice(i,i+256)
        block=ex.components(speech[sl],cameras[sl])
        digits,images,frame,other=block
        dec=ex.decisions(block,previous[sl])
        # Two exact assignment controls. Sum or maximize over all 24 camera orders
        # for each of 256 words. The first lexicographic word breaks all ties.
        marginal=digits*images.sum(1)
        joint=digits*images.max(1)
        if not np.array_equal(frame,marginal.argmax(1)):
            raise ValueError("frame enumeration")
        best=np.sort(marginal,axis=1)[:,-2:]
        gap=np.rint(127*(1-best[:,0]/best[:,1])).clip(0,127).astype(int)
        left,right=dec["frame_score"],dec["mirror_score"]
        prior_gap=np.rint(127*(1-np.minimum(left,right)/np.maximum(left,right))).clip(0,127).astype(int)
        block_out=dict(frame=frame,mirror=other,joint_map=joint.argmax(1).astype("u1"),
                      strict=dec["strict"],free=dec["free"],frame_gap=gap,prior_gap=prior_gap,
                      rank=np.where(ex.RUN[old[sl]]==ex.STREAK,dec["free"],dec["strict"]))
        for k,a in block_out.items():
            columns.setdefault(k,[]).append(a)
    output.update({k:np.concatenate(vals) for k,vals in columns.items()})
    output["disagree"]=output["frame"]!=output["strict"]
    support=fixed.K[previous].ravel()
    # The two task proposals can only differ in the two unheard positions.
    x=np.empty((len(speech),4,len(FEATURES)),dtype=np.int16)
    action=np.zeros(len(speech),dtype="u1")
    for i in range(len(speech)):
        clash=int(output["disagree"][i])
        features,options=feature_rows(clash,int(support[i]),int(ex.RUN[old[i]]),int(ranks.ravel()[i]),
            output["frame_gap"][i],output["prior_gap"][i],int(clash))
        x[i]=features
        a,paid,_=choose("benefit",options,0,clash,None,1,0)
        if paid!=(a>=2):
            raise ValueError("unaccounted purchase")
        action[i]=a
    output.update(features=x,benefit=action)
    return output


def frozen(model,features,different):
    """Run exactly the exported selector on the mapped features. Commit on agreement."""
    from .learning import value
    action=np.zeros(len(features),dtype="u1")
    for i in np.flatnonzero(different):
        a,paid,_=predict_action(model,features[i].tolist(),0,1)
        if paid!=(a>=2):
            raise ValueError("purchase flag drift")
        action[i]=a
    return action


def paid_choice(frame,other,strict,slot,voice_counts,words):
    """Only a purchased class-count vector is used for this extension to EX1."""
    if voice_counts.shape!=(len(frame),4):
        raise ValueError("one new count vector per acquired observation")
    j=np.arange(len(frame))
    a=voice_counts[j,words[frame,slot]]
    b=voice_counts[j,words[other,slot]]
    return np.where(a>b,frame,np.where(b>a,other,strict)).astype("u1")
