"""Check source/evidence, run every study in fresh folders, compare raw CSV digests."""
from pathlib import Path
import hashlib, subprocess, sys, tempfile
ROOT=Path(__file__).resolve().parent
def call(*args):
    subprocess.run([sys.executable,*args],cwd=ROOT,check=True)

def main():
    call('-m','unittest','-v','test_research')
    with tempfile.TemporaryDirectory() as tmp:
        for program,folder in [('pilot','evidence'),('challenge','stress'),('bridge','bridge'),('twins','twins')]:
            out=Path(tmp)/folder
            cmd=[program+'.py','--out',str(out)]
            if program=='bridge':
                cmd+=['--source',str(Path(tmp)/'stress'/'episodes.csv')]
            call(*cmd)
            actual=hashlib.sha256((out/'episodes.csv').read_bytes()).hexdigest()
            expected=hashlib.sha256((ROOT/folder/'episodes.csv').read_bytes()).hexdigest()
            if actual!=expected:
                raise SystemExit(f'{folder} diverged. Expected {expected}, got {actual}. Use the individual run command to retain the new rows.')
            print(f'{folder} reproduced {actual}',flush=True)
    print('All four CSV files reproduced exactly.')

if __name__=='__main__':
    main()
