"""Fixed-size translated edge evidence. All bit indices are north-up, row major."""
from .packet import FULL

H = sum(15 << (5*r) for r in range(5))
V = (1 << 20) - 1
EDGE = (V,H)
CENTER = 1 << 12
NEAR = (7,17,11,13)
MOVES = ((-1,0),(1,0),(0,-1),(0,1))
TTL = 16


def difference(old, new, cmd):
    """Edge set indexed by its smaller endpoint. Positive moves shift the old view."""
    if cmd not in (0,1,2,3):
        raise ValueError("command")
    axis = cmd >> 1
    shift = 1 if axis else 5
    return (((old >> shift)^new) if cmd & 1 else (old^(new >> shift))) & EDGE[axis]


def signature(mask, axis):
    return (mask^(mask >> (1 if axis else 5))) & EDGE[axis]


def propagate(anchor, seen, diff):
    """Parallel frontier expansion. Return only bits justified from the centre."""
    known, bits = CENTER, anchor & CENTER
    for _ in range(25):
        before = known
        for axis, stride in ((0,5),(1,1)):
            allow = seen[axis]
            left = (known & allow) << stride
            right = (known >> stride) & allow
            incoming = (((bits ^ diff[axis]) << stride) & left) | (
                        ((bits >> stride) ^ diff[axis]) & right)
            bits |= incoming & ~known
            known |= left | right
        if before == known or known == FULL:
            break
    for axis, stride in ((0,5),(1,1)):
        if (signature(bits,axis)^diff[axis]) & seen[axis] & known & (known >> stride):
            raise ValueError("inconsistent path")
    return known, bits


class Evidence:
    """One last complete translation per axis, conflict flags and an anchor.

    APEX supplies executed motion and needs no ageing for its static mission.
    For PICO identical walls do not prove a collision. Unknown patches break the
    chain. Non-static mechanisms are hypotheses, never a movement oracle.
    """
    __slots__ = ("prev","anchor","seen","diff","flags","counts","age","ttl","known",
                 "bits","conflicts","axes","moved","mismatch","ambiguous","reason",
                 "stationary","translated","world_edit","invalid","resource_bad")

    def __init__(self,ttl=TTL):
        self.ttl = ttl
        self.prev = self.anchor = None
        self.seen = [0,0]
        self.diff = [0,0]
        self.flags = [0,0]
        self.counts = [0,0]
        self.age = [0,0]
        self.known = self.bits = self.axes = self.conflicts = 0
        self.ambiguous = self.moved = self.mismatch = self.world_edit = False
        self.invalid = self.resource_bad = False
        self.stationary = self.translated = -1
        self.reason = "new"

    @property
    def mask(self):
        return self.bits if self.known == FULL else None

    def _restart(self, raw, reason):
        self.seen[:] = (0,0)
        self.diff[:] = (0,0)
        self.age[:] = (0,0)
        self.axes = 0
        self.known = CENTER if raw is not None else 0
        self.anchor = raw & CENTER if raw is not None else None
        self.bits = self.anchor or 0
        self.reason = reason

    def update(self, raw, command, hint=None, resources=0, executed=False):
        """command is the previous PICO index or None. Missing cells invalidate the frame."""
        if raw is not None and not 0 <= raw <= FULL:
            raise ValueError("wall word")
        if command is not None and command not in range(4):
            raise ValueError("command")
        old, self.prev = self.prev, raw
        self.moved = self.ambiguous = self.mismatch = self.world_edit = self.resource_bad = False
        self.stationary = self.translated = -1
        self.invalid = raw is None
        if raw is None:
            self._restart(None,"missing")
            return
        if hint is not None:
            self.resource_bad = bool((raw^hint) & resources)
            self.mismatch = bool((raw^hint) & CENTER) or self.resource_bad
        if old is None or self.anchor is None:
            self._restart(raw,"anchor")
            return
        if self.anchor != (raw & CENTER):
            self.conflicts += 1
            self.mismatch = True
            self._restart(raw,"sensor change at anchor")
            return
        dirty = False
        for a in (0,1):
            if self.seen[a]:
                self.age[a] += 1
                if self.age[a] > self.ttl:
                    self.axes &= ~(1<<a)
                    self.seen[a] = self.diff[a] = 0
                    dirty = True
        self.stationary = (old^raw).bit_count()
        self.ambiguous = not executed and old == raw and command is not None
        self.moved = command is not None and (executed or old != raw)
        self.reason = "unchanged, ambiguous" if self.ambiguous else "no displacement"
        if self.moved:
            a = command >> 1
            d = difference(old,raw,command)
            against = self.mask if self.mask is not None else hint
            if against is not None:
                self.translated = (d ^ signature(against,a)).bit_count()
            self.world_edit = not executed and (self.stationary==1 or self.translated==1)
            if hint is not None and d != signature(hint,a):
                self.mismatch = True
            self.counts[a] += 1
            conflicts = (self.diff[a]^d) & self.seen[a]
            if conflicts:
                self.flags[a] |= conflicts
                self.conflicts += conflicts.bit_count()
                self._restart(raw,"edit or blocked with change" if self.world_edit else "sensor or timing conflict")
                return
            self.reason = "possible edit" if self.world_edit else "translated"
            if not self.seen[a]:
                self.diff[a], self.seen[a] = d, EDGE[a]
                self.axes |= 1 << a
                dirty = True
            self.age[a] = 0
        if dirty:
            try:
                self.known,self.bits = propagate(self.anchor,self.seen,self.diff)
            except ValueError:
                self.conflicts += 1
                self._restart(raw,"inconsistent translation cycle")
                return
        if (raw^self.bits) & resources & self.known:
            self.conflicts += 1
            self._restart(raw,"resource conflict")
