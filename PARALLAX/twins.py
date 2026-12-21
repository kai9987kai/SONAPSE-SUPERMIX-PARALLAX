"""Equal-weight, two-row stress test designed after inspecting the first two panels."""
import pilot as p
import challenge,bridge
from pathlib import Path
from itertools import combinations
import argparse,hashlib,json,csv
import numpy as np

def make_pairs(n):
    # Exclude earlier development masks and reversed duplicates. Exactly five
    # inversions in a pair of noncentral rows. Toggling both rows keeps weight five.
    excluded=set()
    for panel,keys in [('evidence',['mask']),('stress',['mask','changed']),('bridge',['alias_mask'])]:
        with (p.ROOT/panel/'episodes.csv').open(encoding='utf-8') as f:
            for r in csv.DictReader(f):
                excluded.update(int(r[key]) for key in keys)
    rng=np.random.default_rng(817325)
    pool=[]
    for i,j in combinations([0,1,3,4],2):
        group=list(range(5*i,5*i+5))+list(range(5*j,5*j+5))
        toggle=sum(1<<x for x in group)
        for five in combinations(group,5):
            a=sum(1<<x for x in five)
            b=a^toggle
            if a>=b or a in excluded or b in excluded:
                continue
            pool.append((a,b) if rng.integers(2) else (b,a))
    rng.shuffle(pool)
    picked=[]
    for a,b in pool:
        if a in excluded or b in excluded:
            continue
        excluded.update((a,b))
        picked.append((a,b))
        if len(picked)==n:
            return picked
    raise ValueError('Not enough disjoint pairs')

def run(n):
    p.verify()
    policy=p.GRUAgent.from_file(p.ROOT/'ascent/core28_v1.pico')
    courier=p.Agent(p.ROOT/'apex/w4.apex',p.APEX_HASH)
    rows=[]
    for i,(a,b) in enumerate(make_pairs(n)):
        src=p.generate(76110001+i)
        seed=86220001+i
        d=p.donor(courier,src,p.bits(a),'fixed')
        packet=bytes.fromhex(d['sent'])
        if p.decode(packet) not in (None,a):
            raise ValueError('Invalid calibration')
        row={'case':i,'source':src.seed,'target':seed,'source_map':src.digest,
             'target_map':p.GridWorld(seed).fingerprint(),'mask':a,'changed':b,
             'sent':d['sent'],'donor_win':d['win']}
        for label,fault in [('same',a),('changed',b)]:
            noise=p.bits(fault)
            for m in ('self_L','revoke','verify','trust'):
                res=challenge.run(policy,seed,noise,packet,m)
                for key in ('win','used','rejected_at','steps'):
                    row[label+'_'+m+'_'+key]=res[key]
            win,took=bridge.receiver(policy,seed,noise,packet)
            row[label+'_bridge_win']=win
            row[label+'_bridge_used']=took
        if row['same_bridge_used']!=row['changed_bridge_used']:
            raise ValueError('Horizontal symmetry violated')
        rows.append(row)
    return rows

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',type=Path,default=Path('twins-rerun'))
    parser.add_argument('--n',type=int,default=256)
    args=parser.parse_args()
    if not 2<=args.n<=256:
        parser.error('n must be in [2,256]')
    args.out.mkdir(exist_ok=False,parents=True)
    rows=run(args.n)
    path=args.out/'episodes.csv'
    with path.open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
    result={'n':args.n,'scope':'post-hoc two-row overlap ambiguity challenge',
            'donor_wins':sum(r['donor_win'] for r in rows),
            'valid_packets':sum(r['sent']!='00000000' for r in rows)}
    for key in ('same','changed'):
        result[key]={m:{s:sum(r[key+'_'+m+'_'+s] for r in rows) for s in ['win','used']}
                     for m in ['self_L','trust','revoke','verify','bridge']}
    result['csv_sha256']=hashlib.sha256(path.read_bytes()).hexdigest()
    data=json.dumps(result,indent=2)+'\n'
    (args.out/'summary.json').write_text(data,encoding='utf-8')
    print(data)
if __name__=='__main__':
    main()
