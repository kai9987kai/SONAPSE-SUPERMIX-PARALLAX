"""Post-hoc baseline on the same stress maps, plus a deliberately ambiguous replacement."""
import pilot as p
from challenge import compatible
import argparse,csv,hashlib,json
from pathlib import Path
import numpy as np

def receiver(policy, seed, fault, payload):
    # Reuse the first east probe of self_L. Cancel south and accept the donor
    # immediately after an informative and consistent east step. Otherwise finish
    # self_L. No privileged collision sensor. No further donor use after rejection.
    hint = p.decode(payload)
    world = p.GridWorld(seed)
    policy.reset()
    cal = p.Overlap()
    accepted = False
    last = None
    t = 0
    while not world.done:
        x = world.obs()
        raw = x[:25].astype(np.int8) ^ fault
        moved = last is not None and tuple(raw) != cal.prev
        delta = p.ACTIONS[last] if moved else (0,0)
        if t==1 and moved and hint is not None:
            accepted = (raw[12]==((hint>>12)&1) and compatible(cal.prev,raw,delta,hint))
        cal.push(raw,delta)
        repair = hint if accepted else cal.mask
        x[:25] = raw if repair is None else raw ^ p.bits(repair)
        a = int(policy.step(x)[0])
        if t==0:
            a=3
        elif t==1 and not accepted:
            a=1
        world.step(a)
        t+=1
        last=a
    return int(world.success),int(accepted)

def analyse(source):
    p.verify()
    policy = p.GRUAgent.from_file(p.ROOT/'ascent/core28_v1.pico')
    rows = []
    with source.open(encoding='utf-8') as f:
        for record in csv.DictReader(f):
            payload = bytes.fromhex(record['d_sent'])
            seed = int(record['target'])
            fault = p.bits(int(record['mask']))
            # Across a horizontal translation, toggling whole non-centre rows is
            # undetectable by overlap alone. Use a single row to show the mechanism.
            alias = fault.copy()
            alias[5:10] ^= 1
            row = {'case':int(record['case']), 'target':seed, 'alias_mask':p.code(alias)}
            for label,noise in [('same',fault),('changed',p.bits(int(record['changed']))),('row_alias',alias)]:
                win,accepted = receiver(policy,seed,noise,payload)
                ref = (int(record[label+'_self_L_win']) if label!='row_alias' else
                       local_ref(policy,seed,noise))
                if not accepted and win!=ref:
                    raise RuntimeError('Fallback diverged from self_L')
                row.update({label+'_win':win, label+'_accepted':accepted,label+'_baseline':ref})
            rows.append(row)
    return rows

def local_ref(policy,seed,noise):
    from challenge import run
    return run(policy,seed,noise,bytes(4),'self_L')['win']

def stats(rows):
    s = {'n':len(rows),'status':'post-hoc, same follow-up layouts, no fresh confirmation'}
    for label in ('same','changed','row_alias'):
        get = lambda k: np.array([int(r[label+'_'+k]) for r in rows])
        d = get('win')-get('baseline')
        s[label] = dict(wins=int(get('win').sum()),local_L=int(get('baseline').sum()),
                        accepted=int(get('accepted').sum()),gained=int((d>0).sum()),
                        lost=int((d<0).sum()),tied=int((d==0).sum()),delta_pp=float(d.mean()*100))
    return s

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source',type=Path,default=p.ROOT/'stress/episodes.csv')
    parser.add_argument('--out',type=Path,default=Path('bridge-rerun'))
    args=parser.parse_args()
    args.out.mkdir(exist_ok=False,parents=True)
    rows=analyse(args.source)
    path=args.out/'episodes.csv'
    with path.open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
    result=stats(rows)
    result['source_sha256']=hashlib.sha256(args.source.read_bytes()).hexdigest()
    result['csv_sha256']=hashlib.sha256(path.read_bytes()).hexdigest()
    data=json.dumps(result,indent=2)+'\n'
    (args.out/'summary.json').write_text(data,encoding='utf-8')
    print(data)
if __name__=='__main__':
    main()
