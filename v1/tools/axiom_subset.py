"""Optional provenance step. The required licensed subset is already included in the release."""
from __future__ import annotations
import argparse
import hashlib
from pathlib import Path
import subprocess
import sys
import io

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from parallax.io import digest,space,atomic,dump,read,filehash

PIN="1817dd936a937b3bb4e17b45033b10b26e7ee896"
FILES="""LICENSE
configs/exchange.json
axiom/__init__.py
axiom/router/__init__.py
axiom/router/exchange.py
axiom/router/alignment.py
axiom/compiler/__init__.py
axiom/compiler/probes.py
axiom/connectome/__init__.py
axiom/connectome/courier.py
axiom/connectome/wiring.py
axiom/memory/__init__.py
axiom/memory/faces.py
axiom/plasticity/__init__.py
axiom/quantisation/__init__.py
axiom/quantisation/fixed.py
axiom/quantisation/courier.py
axiom/quantisation/glyph.py
axiom/quantisation/speech.py
axiom/learning/__init__.py
axiom/learning/glyph.py
axiom/learning/speech.py
axiom/auditing/__init__.py
datasets/__init__.py
datasets/handwriting.py
datasets/utterances.py
datasets/optdigits/README.md
datasets/optdigits/optdigits.tra
datasets/optdigits/optdigits.tes
datasets/speech/README.md
datasets/speech/provenance.json
datasets/speech/speech-8.npz
environments/__init__.py
environments/courier.py
exports/AXIOM-FACES-0123/README.md
exports/AXIOM-FACES-0123/model.axf
exports/AXIOM-FACES-6789/README.md
exports/AXIOM-FACES-6789/model.axf""".splitlines()
BASE=ROOT/"supplement"/"axiom"


def assemble(repo):
    space(True)
    req="".join(PIN+":"+s+"\n" for s in FILES)
    data=subprocess.run(["git","-C",str(repo.resolve()),"cat-file","--batch"],input=req.encode(),
                        check=True,stdout=subprocess.PIPE).stdout
    src=io.BytesIO(data)
    index=[]
    for name in FILES:
        identity,kind,n=src.readline().split()
        payload=src.read(int(n))
        if (kind!=b"blob" or src.read(1)!=b"\n" or
           hashlib.sha1(b"blob "+n+b"\0"+payload).hexdigest()!=identity.decode()):
            raise ValueError("source object mismatch")
        index.append(dict(repo="kai9987kai/SONAPSE-AXIOM",commit=PIN,path=name,size=len(payload),
                    git_blob=identity.decode(),sha256=digest(payload)))
        p=BASE/name
        if p.exists() and p.read_bytes()!=payload:
            raise ValueError("destination changed "+name)
        if not p.exists():
            atomic(p,payload)
    if src.read():
        raise ValueError("unrequested data")
    marker=BASE/"source-index.json"
    if marker.exists() and read(marker)!=index:
        raise ValueError("subset history mismatch")
    dump(marker,index)
    print(len(index),sum(x["size"] for x in index),filehash(marker))


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("repo",type=Path)
    assemble(parser.parse_args().repo)
