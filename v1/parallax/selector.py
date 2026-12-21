"""Intervention decisions use only information available at the beginning of the tick."""
from .evidence import NEAR, signature

# Frozen before development. Integers also define an unambiguous C99 ordering.
MIN_BENEFIT = 35
FEATURES=("age","ticks_left","budget","axis_v","axis_h","conflicts","repeats",
          "free_local","free_advice","new_axis","residual","task_cost","gain",
          "is_local","is_advice","local_margin","advice_margin","resource_exit",
          "exit_disputes","action_agrees")


def options(local, donor, lv, dv, ev, hint):
    """Rank missing informative axes. Chance weights are heuristics, not fitted probabilities."""
    rivals=hint^ev.bits
    near=[i for i in NEAR if lv[i]!=dv[i]]
    relevant=[i for i in near if i in (NEAR[local],NEAR[donor])]
    out=[]
    for a,i in enumerate(NEAR):
        axis=a>>1
        unseen=int(not ev.axes & (1<<axis))
        # Only boundary differences discriminate hypotheses. An entire row cancels horizontally.
        diff=signature(rivals,axis)
        stride=1 if axis else 5
        count=sum(bool((diff|(diff<<stride)) & (1<<j)) for j in relevant)
        gain=unseen*(count*4+min(3,diff.bit_count()))
        left,right=int(lv[i]<.5),int(dv[i]<.5)
        chance=100 if lv[25+i] else (10,50,90)[left+right]
        cost=(0 if a==local else 1 if a==donor else 2)+int(
              bool(lv[25+NEAR[local]]) and a!=local)*2
        out.append(dict(action=a,axis=axis,unseen=unseen,probability=chance,
                    relevant=count,distinct=diff.bit_count(),gain=gain,cost=cost,
                    left=left,right=right,exit_disputes=len(near)))
    return out


def rank_diagnostic(choices,local,blind=False):
    def priority(row):
        return (int(row["gain"]>0) if not blind else 0,
                row["unseen"] if not blind else 0,row["probability"],
                int(row["action"]==local),-row["cost"],-row["action"])
    return max(choices, key=priority)


def choose(name,choices,local,donor,ev,budget,t):
    if local==donor:
        return local,False,"agree"
    if name=="agreement":
        return local,False,"prefer local on disagreement"
    test=rank_diagnostic(choices,local,name=="ignorant")
    worth=test["probability"]*test["gain"]-70*test["cost"]
    if budget and t<8:
        if name=="ignorant":
            return test["action"],True,"check regardless of benefit"
        if name=="axis" and test["gain"]:
            return test["action"],True,"test missing axis"
        if name=="benefit" and test["relevant"] and worth>=MIN_BENEFIT:
            return test["action"],True,"test disputed exit"
    if name=="task_first" or any(v["gain"] for v in choices):
        return donor,False,"corrected task move"
    return local,False,"local task move"


def features(choice, t, budget, ev, repeats, local, donor, lv, logits, other):
    def margin(values):
        top=sorted(float(x) for x in values)
        return min(127,int(8*(top[-1]-top[-2])))
    return (min(t,8),60-t,budget,int(bool(ev.axes&1)),int(bool(ev.axes&2)),
            min(ev.conflicts,10),min(repeats,8),choice["left"],choice["right"],
            choice["unseen"],choice["distinct"],choice["cost"],choice["gain"],
            int(choice["action"]==local),int(choice["action"]==donor),
            margin(logits),margin(other),int(lv[NEAR[choice["action"]]+25]),
            choice["exit_disputes"],int(local==donor))
