"""Frozen upstream models. The receiver gets only bytes and serialized float32 arrays."""
from functools import lru_cache
import sys
import numpy as np
from .io import PILOT, CORE, APEX, filehash
from .packet import encode, unpack_transcript
from .evidence import Evidence

if str(PILOT) not in sys.path:
    sys.path.insert(0, str(PILOT))
from apex.memory import Memory as Visits, rank
from apex.world import Sensor
from apex.runtime import Agent
from ascent.policy import GRUAgent

APEX_TO_PICO = (0,3,1,2)
PICO_TO_APEX = (0,2,3,1)
PICO_NAMES = "NSWE"


def bits(word):
    return np.unpackbits(np.frombuffer(word.to_bytes(4,"little"), np.uint8),
                         bitorder="little",count=25).view(np.int8)


def pack(values):
    return int.from_bytes(np.packbits(values,bitorder="little").tobytes(),"little")


@lru_cache(maxsize=1)
def weights():
    path=PILOT/"ascent/core28_v1.pico"
    if filehash(path) != CORE:
        raise ValueError("Core28 mismatch")
    g=GRUAgent.from_file(path)
    for tensor in g.T.values():
        tensor.flags.writeable=False
    return g.T


class Metered(GRUAgent):
    """Count every Core28 call, including overwritten outputs and replay."""
    forwards=0

    def step(self, obs):
        self.forwards+=1
        return super().step(obs)

    def __deepcopy__(self, memo):
        other=core()
        other.forwards=self.forwards
        other.h=self.h.copy()
        other.logits=None if self.logits is None else self.logits.copy()
        memo[id(self)]=other
        return other


def core():
    g=Metered(weights())
    g.reset()
    return g


@lru_cache(maxsize=1)
def courier_weights():
    agent=Agent(PILOT/"apex/w4.apex",APEX)
    for tensor in agent.weights:
        tensor.flags.writeable=False
    return agent.weights


def new_courier():
    agent=Agent.__new__(Agent)
    agent.weights=courier_weights()
    agent.sha256=APEX
    agent.reset()
    return agent


class Sender:
    """Only the two permitted fields enter the packet estimator."""
    def __init__(self):
        self.cal=Evidence(ttl=128)
        self.finished=False

    def observe(self, walls, motion):
        if self.finished:
            raise RuntimeError("sender disconnected")
        if len(walls)!=25 or len(motion)!=4 or sum(motion)>1 or max(walls)>1:
            raise ValueError("binary wall and executed movement input")
        cmd=APEX_TO_PICO[motion.index(1)] if 1 in motion else None
        self.cal.update(pack(np.frombuffer(walls,np.uint8)),cmd,executed=True)
        return self.cal.mask

    def finish(self):
        if self.finished:
            raise RuntimeError("packet already sent")
        self.finished=True
        return encode(self.cal.mask)


class Courier:
    """Observation-only fixed east/south policy. No layout or known mask."""
    def __init__(self):
        self.encoder=Sender()
        self.policy=new_courier()
        self.visits=Visits(1,"raw")
        self.t=0
        self.overrides=0

    def step(self,walls,beacon,motion):
        mask=self.encoder.observe(walls,motion)
        occ=np.frombuffer(walls,np.int8).copy()
        if mask is not None:
            occ ^= bits(mask)
        sensor=Sensor(occ[None],np.frombuffer(beacon,"<f4")[None],np.frombuffer(motion,np.int8)[None])
        x=self.visits.encode(sensor)
        _,logits,_=self.policy.predict(x[0])
        self.base=int(rank(logits[None],x)[0].argmax())
        action=(1,2)[self.t] if self.t<2 else self.base
        self.t+=1
        self.overrides+=int(action!=self.base)
        return action


def decode_transcript(payload):
    patches, commands, motion = unpack_transcript(payload)
    ev=Evidence()
    ev.update(patches[0],None,executed=True)
    for y,a,did_move in zip(patches[1:],commands,motion,strict=True):
        ev.update(y,APEX_TO_PICO[a] if did_move else None,executed=True)
    return encode(ev.mask)


def observation(value):
    """Copy at the trust boundary. -1 is an erasure, never converted to observed free."""
    if isinstance(value, bytes):
        if len(value)!=220:
            raise ValueError("obs55 float32 bytes")
        x=np.frombuffer(value,"<f4")
    else:
        a=np.asarray(value,dtype="<f4")
        if a.shape!=(55,):
            raise ValueError("obs55")
        x=np.frombuffer(a.tobytes(),"<f4")
    if not all(v in (0.,1.) or (v==-1. and i<25) for i,v in enumerate(x.tolist())):
        raise ValueError("invalid binary observation")
    if x[50:54].sum()>1:
        raise ValueError("invalid command one-hot")
    return x
