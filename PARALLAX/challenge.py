"""Follow-up. Fixed donor, matched same-sensor and changed-sensor recipient trials."""
import pilot as p
import hashlib, json, csv, argparse, platform
from pathlib import Path
import numpy as np

MODES = ('self', 'self_L', 'trust', 'revoke', 'verify')
N = 256

def compatible(old, new, move, mask):
    # Compare only cells observed in both patches. A false result under the static
    # model is decisive. A true result is NOT proof the entire mask is correct.
    a = (np.array(old,dtype=np.int8) ^ p.bits(mask)).reshape(5,5)
    b = (np.array(new,dtype=np.int8) ^ p.bits(mask)).reshape(5,5)
    dr,dc = map(int,move)
    return all(a[r+dr,c+dc] == b[r,c] for r in range(5) for c in range(5)
               if 0 <= r+dr < 5 and 0 <= c+dc < 5)

def run(policy, seed, fault, payload, mode):
    # Use no donor field for the independent self-assessment arms.
    hint = p.decode(payload) if mode in ('trust','revoke','verify') else None
    world = p.GridWorld(seed)
    policy.reset()
    cal = p.Overlap()
    last = None
    used = False
    rejected = -1
    checked = False
    t = changes = 0
    while not world.done:
        x = world.obs()
        raw = x[:25].astype(np.int8) ^ fault
        moved = last is not None and tuple(raw) != cal.prev
        direction = p.ACTIONS[last] if moved else (0,0)
        if hint is not None and mode in ('revoke', 'verify'):
            if ((hint >> 12) & 1) != raw[12] or (moved and not compatible(cal.prev,raw,direction,hint)):
                hint = None
                rejected = t
            elif moved:
                checked = True
        cal.push(raw,direction)
        repair = cal.mask
        if hint is not None and (mode != 'verify' or checked):
            repair = hint
            used = True
        x[:25] = raw if repair is None else raw ^ p.bits(repair)
        a = base = int(policy.step(x)[0])
        if mode == 'self_L' and t < 2:
            a = (3,1)[t]  # ASCENT order differs from Courier.
        changes += int(base!=a)
        world.step(a)
        last = a
        t += 1
    return dict(win=int(world.success),steps=t,used=int(used),rejected_at=rejected,overrides=changes)

def cases(n):
    p.verify()
    a = p.Agent(p.ROOT/'apex/w4.apex', p.APEX_HASH)
    g = p.GRUAgent.from_file(p.ROOT/'ascent/core28_v1.pico')
    seen = set()
    rows = []
    for i in range(n):
        rng = np.random.default_rng([7183209,i])
        def sample(center=None):
            while True:
                v = np.zeros(25,dtype=np.int8)
                v[rng.choice(25,5,replace=False)] = 1
                if p.code(v) not in seen and (center is None or v[12]==center):
                    seen.add(p.code(v))
                    return v
        src = sample()
        alt = sample(src[12])
        layout = p.generate(75110001+i)
        seed = 85220001+i
        d = p.donor(a,layout,src,'fixed')
        payload = bytes.fromhex(d['sent'])
        if p.decode(payload) not in (None,p.code(src)):
            raise RuntimeError('Bad source packet')
        row = dict(case=i,source=layout.seed,target=seed,source_map=layout.digest,
                   target_map=p.GridWorld(seed).fingerprint(),mask=p.code(src),changed=p.code(alt))
        row.update({'d_'+k:v for k,v in d.items()})
        for label,fault in [('same',src),('changed',alt)]:
            for m in MODES:
                outcome = run(g,seed,fault,payload,m)
                row.update({label+'_'+m+'_'+k:v for k,v in outcome.items()})
            if label=='same' and row['same_revoke_win'] != row['same_trust_win']:
                raise RuntimeError('Valid calibration changed')
        rows.append(row)
    for field in ('source_map','target_map'):
        if len({r[field] for r in rows})!=n:
            raise ValueError('Repeated map')
    return rows

def report(rows):
    n=len(rows)
    idx = np.random.default_rng(7781).integers(0,n,size=(10000,n),dtype=np.int32)
    get = lambda k: np.array([int(r[k]) for r in rows])
    out={'scope':'preliminary paired stress test, matched centre bit, fixed east/south donor',
         'python':platform.python_version(),'numpy':np.__version__,'n':n,
         'donor_calibrated':int((get('d_found_at')>=0).sum()),'donor_wins':int(get('d_win').sum())}
    for label in ['same','changed']:
        arm=lambda m: get(label+'_'+m+'_win')
        scores = {m:int(arm(m).sum()) for m in MODES}
        out[label]={'wins':scores,'comparisons':{}}
        for m in ('trust','revoke','verify'):
            out[label][m+'_used_count'] = int(get(label+'_'+m+'_used').sum())
            out[label][m+'_reject_count'] = int((get(label+'_'+m+'_rejected_at')>=0).sum())
        for left,right in [('trust','self'),('revoke','self'),('verify','self'),('revoke','trust'),('revoke','self_L')]:
            diff=arm(left)-arm(right)
            out[label]['comparisons'][left+'_minus_'+right] = dict(
                delta_pp=float(diff.mean()*100),bootstrap_95_pp=np.percentile(
                    diff[idx].mean(axis=1)*100,[2.5,97.5]).tolist(),
                wins=int((diff>0).sum()),losses=int((diff<0).sum()),ties=int((diff==0).sum()))
    return out

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--n',type=int,default=N)
    parser.add_argument('--out',type=Path,default=Path('challenge-rerun'))
    args=parser.parse_args()
    if not 2<=args.n<=2048:
        parser.error('n must be in [2,2048]')
    args.out.mkdir(exist_ok=False,parents=True)
    rows=cases(args.n)
    path=args.out/'episodes.csv'
    with path.open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
    result=report(rows)
    result['csv_sha256']=hashlib.sha256(path.read_bytes()).hexdigest()
    data=json.dumps(result,indent=2)+'\n'
    (args.out/'summary.json').write_text(data,encoding='utf-8')
    print(data)
if __name__=='__main__':
    main()
