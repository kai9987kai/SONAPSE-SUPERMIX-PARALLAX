import hashlib as h, json, sys, shutil, pathlib
P=pathlib.Path
base=P.cwd()
src=P(sys.argv[1])
names='''README (1).md
SONAPSE-SUPERMIX-PARALLAX.md
SOURCES.json
LICENSE
memory.py
runtime.py
w4.apex
world.py
LICENSE (1)
core28_v1.pico
env.py
pico.py
policy.py
episodes.csv
summary.json
bridge.py
challenge.py
episodes (3).csv
summary (4).json
explore.html
pilot.py
portfolio.csv
reproduce.py
reproduction.log
requirements (1).txt
episodes (5).csv
summary (6).json
test_research.py
episodes (7).csv
summary (8).json
twins.py'''.splitlines()
m=(src/'SHA256SUMS').read_bytes()
assert h.sha256(m).hexdigest()=='af1b37f317984d6c78f3da6c134574475c964047696dcfb1665e43e57e321531'
found={h.sha256((src/f).read_bytes()).hexdigest():f for f in names}
found[h.sha256(b'').hexdigest()]=None
out={'SHA256SUMS':m}
origin={}
for line in m.decode().splitlines():
    sha,rel=line.split('  ')
    f=found.get(sha,'MISSING')
    if f=='MISSING':
        print(rel,'MISSING'); continue
    out[rel]=(src/f).read_bytes() if f else b''
    origin[rel]=f
    assert h.sha256(out[rel]).hexdigest()==sha
    print(f,'->',rel)
assert len(out)==34
refs=json.loads(out['SOURCES.json'])
for ref in refs:
    data=out[ref['src']]
    assert h.sha256(data).hexdigest()==ref['sha256']
    assert h.sha1(b'blob %d\0'%len(data)+data).hexdigest()==ref['sha']
for rel,n,sha in [('apex/w4.apex',5008,'73400418a90b136e552723104f1265dd8ade809c475faf9e8b8ffca26e88d224'),('ascent/core28_v1.pico',4888,'89bffac63bdcbe52fb4a35d40748ed0b3c07f5fd7c75293870d43aceb2f84453')]:
    assert len(out[rel])==n and h.sha256(out[rel]).hexdigest()==sha
print('Bytes:',sum(map(len,out.values())), 'source blobs verified:',len(refs),'free:',shutil.disk_usage('.').free)
if '--write' in sys.argv:
    assert shutil.disk_usage('.').free > 15100000000
    assert not (base/'PARALLAX').exists() and not (base/'v1').exists()
    for rel,data in out.items():
        dest=base/'PARALLAX'/rel
        dest.parent.mkdir(exist_ok=True,parents=True)
        with dest.open('xb') as stream: stream.write(data)
        assert dest.read_bytes()==data
    v=base/'v1'
    for d in ['parallax','tests','configs','native','studio','reports','runs','tools','upstream']:
        (v/d).mkdir(exist_ok=True,parents=True)
    for name in ['SONAPSE-SUPERMIX-PARALLAX-CODEX-PROMPT.md','START-HERE.md']:
        (v/'upstream'/name).write_bytes((src/name).read_bytes())
    (v/'reports'/'assembly.json').write_text(json.dumps(dict(origin=origin,empty_initializers='Recreated from the pinned empty blob',free_before=shutil.disk_usage('.').free),indent=2)+'\n')
    (v/'requirements.txt').write_bytes(out['requirements.txt'])
