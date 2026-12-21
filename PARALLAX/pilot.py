"""PARALLAX exploratory experiment. Standard library and NumPy, no network or training."""
import os
for key in ('OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS', 'OMP_NUM_THREADS'):
    os.environ[key] = '1'
import argparse
import csv
import hashlib
import json
import platform
from pathlib import Path
from collections import deque
import numpy as np
from apex.memory import Memory, rank
from apex.world import Batch, generate, DIR
from apex.runtime import Agent
from ascent.env import GridWorld, ACTIONS
from ascent.policy import GRUAgent

ROOT = Path(__file__).resolve().parent
FULL = (1 << 25) - 1
VALID = 1 << 25
APEX_HASH = '73400418a90b136e552723104f1265dd8ade809c475faf9e8b8ffca26e88d224'
CORE_HASH = '89bffac63bdcbe52fb4a35d40748ed0b3c07f5fd7c75293870d43aceb2f84453'
MODES = ('passive', 'fixed', 'seek')
DONOR_SEED, TARGET_SEED, MASK_SEED = 74110001, 84220001, 94330001

def verify():
    for f in json.loads((ROOT / 'SOURCES.json').read_text()):
        if hashlib.sha256((ROOT / f['src']).read_bytes()).hexdigest() != f['sha256']:
            raise ValueError('Source mismatch ' + f['src'])
    if hashlib.sha256((ROOT/'ascent/core28_v1.pico').read_bytes()).hexdigest() != CORE_HASH:
        raise ValueError('Wrong Core28 checkpoint')

def code(bits):
    return sum(int(b) << i for i,b in enumerate(bits))

def bits(value):
    return np.array([(int(value) >> i) & 1 for i in range(25)], dtype=np.int8)

def packet(mask):
    # Four-byte little-endian payload. Zero = abstain. Complete masks only.
    if mask is None:
        return bytes(4)
    if not (0 <= mask <= FULL):
        raise ValueError('mask')
    return (VALID | mask).to_bytes(4, 'little')

def decode(payload):
    v = int.from_bytes(payload, 'little')
    if len(payload) != 4 or (v != 0 and v >> 25 != 1):
        raise ValueError('Malformed packet')
    return v & FULL if v else None

class Overlap:
    """Exact only for a static binary scene, fixed inversions and correct registration."""
    def __init__(self):
        self.prev = None
        self.axes = set()
        self.adj = [[] for _ in range(25)]
        self.mask = None
        self.anchor = None
        self.conflict = False
        self.n = 0

    def push(self, patch, delta):
        now = tuple(map(int,patch))
        if len(now) != 25 or any(v not in (0,1) for v in now):
            raise ValueError('Binary occupancy only')
        dr, dc = map(int,delta)
        if abs(dr)+abs(dc) > 1:
            raise ValueError('One cardinal command only')
        if self.anchor is None:
            self.anchor = now[12]
        if self.anchor != now[12]:
            self.conflict = True
            self.mask = None
        prev, self.prev = self.prev, now
        self.n += 1
        if prev is None or self.conflict or self.mask is not None:
            return
        if not dr and not dc:
            return
        # For a current cell (r,c), the same point formerly occupied (r+dr,c+dc).
        self.axes.add(int(dc != 0))
        for j in range(25):
            r, c = divmod(j, 5)
            if 0 <= r+dr < 5 and 0 <= c+dc < 5:
                i = (r+dr)*5 + c+dc
                d = prev[i] ^ now[j]
                self.adj[i].append((j,d))
                self.adj[j].append((i,d))
        if len(self.axes) < 2:
            return
        labels = [None]*25
        labels[12] = self.anchor
        queue = deque([12])
        while queue:
            i = queue.popleft()
            for j,d in self.adj[i]:
                candidate = labels[i] ^ d
                if labels[j] is None:
                    labels[j] = candidate
                    queue.append(j)
                elif labels[j] != candidate:
                    self.conflict = True
                    return
        if None not in labels:
            self.mask = code(labels)

def donor(policy, layout, fault, mode):
    """Courier, ordinary horizon and executed-motion input. No free moves or restarts."""
    world = Batch([layout])
    mem = Memory(1, 'raw')
    cal = Overlap()
    policy.reset()
    changes = 0
    found = -1
    t = 0
    while world.live.any():
        s = world.sense()
        s.occupancy[0] ^= fault
        cal.push(s.occupancy[0], s.motion[0] @ DIR)
        if cal.mask is not None:
            if found == -1:
                found = t
            s.occupancy[0] ^= bits(cal.mask)
        x = mem.encode(s)
        _, logits, _ = policy.predict(x[0])
        scores = rank(logits[None],x)[0]
        base = a = int(scores.argmax())
        if mode == 'fixed' and t < 2:
            a = (1,2)[t]   # east, south, even if blocked
        if mode == 'seek' and t in (2,3) and len(cal.axes)==1:
            # Prefer the higher-ranked direction on the missing axis.
            pair = (0,2) if 1 in cal.axes else (1,3)
            a = max(pair, key=lambda j: scores[j])
        changes += int(a != base)
        world.step([a])
        t += 1
    # No extra observation on the terminal step. Every attempt remains in the ledger.
    return dict(win=int(world.success[0]), steps=t, hits=int(world.hits[0]),
                overrides=changes, found_at=found, sent=packet(cal.mask).hex())

def target(policy, seed, fault, payload, local):
    """PICO reads 55 floats. Never given position, movement status or hidden walls."""
    world = GridWorld(seed)
    policy.reset()
    repair = decode(payload)
    cal = Overlap()
    last = None
    found = 0 if repair is not None else -1
    while not world.done:
        x = world.obs()
        raw = x[:25].astype(np.int8) ^ fault
        if local and repair is None:
            # A changed static patch proves the previous command moved us under this
            # exact fault model. Identical patches are ambiguous and are skipped.
            moved = last is not None and tuple(raw) != cal.prev
            cal.push(raw, ACTIONS[last] if moved else (0,0))
            repair = cal.mask
            if repair is not None:
                found = cal.n-1
        x[:25] = raw if repair is None else raw ^ bits(repair)
        last = int(policy.step(x)[0])
        world.step(last)
    return dict(win=int(world.success),steps=world.t,found_at=found,
                estimated=packet(repair).hex())

def panel(n):
    verify()
    a = Agent(ROOT/'apex/w4.apex', APEX_HASH)
    p = GRUAgent.from_file(ROOT/'ascent/core28_v1.pico')
    seen = set()
    rows = []
    for i in range(n):
        rng = np.random.default_rng([MASK_SEED,i])
        while True:
            fault = np.zeros(25,dtype=np.int8)
            fault[rng.choice(25,5,replace=False)] = 1
            if code(fault) not in seen:
                break
        seen.add(code(fault))
        layout = generate(DONOR_SEED+i)
        row = dict(case=i, source=layout.seed, target=TARGET_SEED+i,
                   source_map=layout.digest, target_map=GridWorld(TARGET_SEED+i).fingerprint(),
                   mask=code(fault))
        for mode in MODES:
            d = donor(a,layout,fault,mode)
            if decode(bytes.fromhex(d['sent'])) not in (None, row['mask']):
                raise RuntimeError('Incorrect donor estimate in exact-condition run')
            row.update({'d_'+mode+'_'+k:v for k,v in d.items()})
        rows.append(row)
    for k in ('source_map','target_map'):
        if len({r[k] for r in rows}) != n:
            raise ValueError('Duplicate map')
    for i,row in enumerate(rows):
        fault = bits(row['mask'])
        arms = {
            'raw': (fault, bytes(4), False),
            'clean': (np.zeros(25,dtype=np.int8), bytes(4), False),
            'self': (fault, bytes(4), True),
            'wrong': (fault, bytes.fromhex(rows[(i+1)%n]['d_passive_sent']), True)
        }
        for mode in MODES:
            arms[mode] = (fault,bytes.fromhex(row['d_'+mode+'_sent']),True)
        for name, (noise, packet_in, local) in arms.items():
            r = target(p,row['target'],noise,packet_in,local)
            if name not in ('wrong','clean','raw') and decode(bytes.fromhex(r['estimated'])) not in (None,row['mask']):
                raise RuntimeError('Incorrect estimate under exact assumptions')
            row.update({'r_'+name+'_'+k:v for k,v in r.items()})
    return rows

def summarise(rows):
    n = len(rows)
    col = lambda k: np.array([r[k] for r in rows],dtype=int)
    result = {'scope':'exploratory, one frozen checkpoint per task, static walls, five fixed inversions',
              'n':n,'python':platform.python_version(),'numpy':np.__version__,
              'donor':{},'recipient_wins':{},'combined_wins':{},'comparisons':{}}
    for m in MODES:
        result['donor'][m] = dict(wins=int(col('d_'+m+'_win').sum()),
            calibrated=int((col('d_'+m+'_found_at')>=0).sum()),
            overrides=int(col('d_'+m+'_overrides').sum()), steps=int(col('d_'+m+'_steps').sum()))
    for m in ['clean','raw','self','wrong',*MODES]:
        result['recipient_wins'][m] = int(col('r_'+m+'_win').sum())
    for m in MODES:
        result['combined_wins'][m] = int((col('d_'+m+'_win')+col('r_'+m+'_win')).sum())
    result['combined_wins']['no_message'] = int((col('d_passive_win')+col('r_self_win')).sum())
    rng = np.random.default_rng(71461)
    idx = rng.integers(0,n,size=(10000,n),dtype=np.int32)
    for left,right,both in [('self','raw',False),('passive','self',False),('seek','passive',False),
                            ('seek','passive',True),('fixed','passive',True)]:
        diff = col('r_'+left+'_win')-col('r_'+right+'_win')
        if both:
            diff = diff+col('d_'+left+'_win')-col('d_'+right+'_win')
        mult = 50 if both else 100
        interval = np.percentile(diff[idx].mean(axis=1)*mult,[2.5,97.5])
        key = ('joint_' if both else 'target_')+left+'_minus_'+right
        result['comparisons'][key] = dict(delta_pp=float(diff.mean()*mult),
            bootstrap_95_pp=interval.tolist(),wins=int((diff>0).sum()),
            losses=int((diff<0).sum()),ties=int((diff==0).sum()))
    return result

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--n',type=int,default=256)
    parser.add_argument('--out',type=Path,default=Path('rerun'))
    args = parser.parse_args()
    if not 2 <= args.n <= 2048:
        parser.error('n must be in [2,2048]')
    args.out.mkdir(exist_ok=False,parents=True)
    rows = panel(args.n)
    with (args.out/'episodes.csv').open('w',newline='',encoding='utf-8') as file:
        writer = csv.DictWriter(file,fieldnames=list(rows[0]),lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    stats = summarise(rows)
    stats['csv_sha256'] = hashlib.sha256((args.out/'episodes.csv').read_bytes()).hexdigest()
    data = json.dumps(stats, indent=2)+'\n'
    (args.out/'summary.json').write_text(data,encoding='utf-8')
    print(data)

if __name__ == '__main__':
    main()
