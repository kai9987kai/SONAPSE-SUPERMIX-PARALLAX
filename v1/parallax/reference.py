"""Independent coordinate implementation for geometry and ambiguity checks."""
from collections import deque


def solve(frames, deltas, side=5):
    """Recover all labels connected to the anchor, detecting inconsistent cycles."""
    size = side * side
    if not frames or len(frames) != len(deltas) + 1 or side % 2 != 1:
        raise ValueError("frame alignment")
    if any(len(p)!=size or any(y not in (0,1) for y in p) for p in frames):
        raise ValueError("binary walls required")
    mid = size // 2
    graph = [[] for _ in range(size)]
    if len({int(f[mid]) for f in frames}) != 1:
        raise ValueError("anchor changed")
    for a,b,(dr,dc) in zip(frames[:-1],frames[1:],deltas,strict=True):
        if abs(dr)+abs(dc)>1:
            raise ValueError("bad direction")
        if not (dr or dc):
            continue
        for i in range(size):
            r,c = divmod(i,side)
            if 0 <= r-dr < side and 0 <= c-dc < side:
                j = (r-dr)*side+c-dc
                d = int(a[i]) ^ int(b[j])
                graph[i].append((j,d))
                graph[j].append((i,d))
    values = [None]*size
    values[mid] = int(frames[0][mid])
    todo = deque([mid])
    while todo:
        i=todo.popleft()
        for j,d in graph[i]:
            bit = values[i]^d
            if values[j] is None:
                values[j]=bit
                todo.append(j)
            elif values[j]!=bit:
                raise ValueError("inconsistent translated cycle")
    return values


def twins():
    """Two legal 55-value transcripts. Positions and truth are returned separately."""
    results=[]
    for walls,mask in [(set(),1<<13),({(6,7),(5,6)},1<<7)]:
        pos = (6,6)
        frames,positions = [],[]
        for cmd in (-1,3,0):
            if cmd!=-1:
                dy,dx = ((-1,0),(1,0),(0,-1),(0,1))[cmd]
                q = (pos[0]+dy,pos[1]+dx)
                if q not in walls:
                    pos=q
            raw = [int((pos[0]+i//5-2,pos[1]+i%5-2) in walls)^((mask>>i)&1)
                   for i in range(25)]
            frames.append(raw+[0]*25+[int(cmd==a) for a in range(4)]+[0])
            positions.append(pos)
        results.append(dict(frames=frames,positions=positions,mask=mask))
    return results
