"""Courier v1. The simulator owns the map. The policy only receives Sensor fields."""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from hashlib import sha256
import numpy as np

MOVES = ((-1, 0), (0, 1), (1, 0), (0, -1))
DIR = np.array(MOVES, np.int16)
VIEW = np.array([(r, c) for r in range(-2, 3) for c in range(-2, 3)], np.int16)
NEAR = [7, 13, 17, 11]
HISTORY = 16


@dataclass(frozen=True)
class Layout:
    seed: int
    family: str
    rows: tuple[str, ...]
    points: tuple[tuple[int, int], ...]  # shelter, blue, amber

    @property
    def digest(self) -> str:
        return sha256(
            str((self.rows, self.points, self.family == "torus")).encode()
        ).hexdigest()

    def distances(self, start):
        """Full-map teacher. Never called by a controller."""
        d = {start: 0}
        q = deque([start])
        height, width = len(self.rows), len(self.rows[0])
        while q:
            r, c = q.popleft()
            for dr, dc in MOVES:
                nxt = (r + dr) % height, (c + dc) % width
                if self.rows[nxt[0]][nxt[1]] == "." and nxt not in d:
                    d[nxt] = d[r, c] + 1
                    q.append(nxt)
        return d


class Random32:
    def __init__(self, seed: int):
        if not 1 <= seed <= 0xFFFFFFFF:
            raise ValueError("positive uint32 seed required")
        self.state = seed

    def draw(self, n: int) -> int:
        x = self.state
        x ^= (x << 13) & 0xFFFFFFFF
        x ^= x >> 17
        x ^= (x << 5) & 0xFFFFFFFF
        self.state = x
        return x % n


def generate(seed: int, family: str = "rect") -> Layout:
    """Xorshift32 layouts. # denotes rock, ! is an impassable hazard."""
    if family not in ("rect", "ring", "torus"):
        raise ValueError(family)
    rng = Random32(seed)
    h, w = (
        (9 + rng.draw(5), 9 + rng.draw(6))
        if family == "rect"
        else (17 + rng.draw(5), 19 + rng.draw(6))
    )
    for _ in range(128):
        floor = []
        rows = []
        for r in range(h):
            row = ""
            for c in range(w):
                roll = rng.draw(100)
                edge = family != "torus" and (r in (0, h - 1) or c in (0, w - 1))
                hole = (
                    family == "ring"
                    and h // 3 <= r < 2 * h // 3
                    and w // 3 <= c < 2 * w // 3
                )
                tile = "#" if edge or hole or roll < 14 else "!" if roll < 18 else "."
                row += tile
                if tile == ".":
                    floor.append((r, c))
            rows.append(row)
        if len(floor) < 3:
            continue
        points = tuple(floor.pop(rng.draw(len(floor))) for _ in range(3))
        layout = Layout(seed, family, tuple(rows), points)
        d = layout.distances(points[0])
        if all(d.get(pos, -1) >= 4 for pos in points[1:]):
            return layout
    raise RuntimeError("generation limit")


@dataclass
class Sensor:
    occupancy: np.ndarray  # -1 missing, 0 clear, 1 blocked
    beacon: np.ndarray  # north, east, south, west components
    motion: np.ndarray  # executed movement, all zero on collision or reset


class Batch:
    """Independent lanes. Always freezes completed lanes. No hidden fields in Sensor."""

    def __init__(self, layouts: list[Layout], condition="clean", target=1, home=True):
        if condition not in ("clean", "flip", "missing", "stripe", "delay", "burst"):
            raise ValueError(condition)
        if target not in (1, 2) or not layouts:
            raise ValueError("invalid target or empty batch")
        self.n = n = len(layouts)
        self.idx = np.arange(n)
        self.size = np.array([[len(l.rows), len(l.rows[0])] for l in layouts], np.int16)
        self.wrap = np.array([l.family == "torus" for l in layouts])
        self.grid = np.ones((n, *self.size.max(axis=0)), np.int8)
        for i, l in enumerate(layouts):
            self.grid[i, : self.size[i, 0], : self.size[i, 1]] = (
                np.array([list(row) for row in l.rows]) != "."
            )
        self.base = np.array([l.points[0] for l in layouts], np.int16)
        self.goal = np.array([l.points[target] for l in layouts], np.int16)
        self.pos = self.base.copy()
        self.motion = np.zeros((n, 4), np.int8)
        self.home = home
        self.collected = np.zeros(n, bool)
        self.success = np.zeros(n, bool)
        self.steps = np.zeros(n, np.int16)
        self.hits = self.steps.copy()
        self.limit = self.size.sum(axis=1) * 2
        self.condition = condition
        self.t = 0
        if condition != "clean":
            self.noise = np.stack(
                [
                    np.random.default_rng(l.seed + 71000000).random(
                        (self.limit.max() + 1, 25), dtype=np.float32
                    )
                    for l in layouts
                ]
            )
        self.last = None

    @property
    def live(self):
        return ~self.success & (self.steps < self.limit)

    def sense(self) -> Sensor:
        y, x = ((self.pos[:, None, :] + VIEW) % self.size[:, None, :]).transpose(
            2, 0, 1
        )
        occ = self.grid[self.idx[:, None], y, x].copy()
        if self.condition != "clean":
            u = self.noise[:, self.t]
            if self.condition == "flip":
                occ ^= u < 0.15
            if self.condition == "missing":
                occ[u < 0.3] = -1
            if self.condition == "burst" and self.t % 6 in (2, 3):
                occ[:] = -1
            if self.condition == "stripe":
                occ[:, 1::5] ^= 1
            if self.condition == "delay":
                now = occ
                if self.last is not None:
                    occ = self.last
                self.last = now
        delta = np.where(self.collected[:, None], self.base, self.goal) - self.pos
        delta = np.where(
            self.wrap[:, None],
            (delta + self.size // 2) % self.size - self.size // 2,
            delta,
        )
        bearing = np.maximum(0, delta @ DIR.T).astype(np.float32)
        bearing /= np.maximum(1, bearing.sum(axis=1, keepdims=True))
        return Sensor(occ, bearing, self.motion.copy())

    def step(self, actions: np.ndarray):
        a = np.asarray(actions)
        if (
            a.shape != (self.n,)
            or a.dtype.kind not in "iu"
            or ((a < 0) | (a > 3)).any()
        ):
            raise ValueError("actions must be N integers 0..3")
        live = self.live
        candidate = (self.pos + DIR[a]) % self.size
        blocked = self.grid[self.idx, *candidate.T].astype(bool)
        moved = live & ~blocked
        self.motion.fill(0)
        self.motion[self.idx[moved], a[moved]] = 1
        self.pos[moved] = candidate[moved]
        self.hits += live & blocked
        self.steps += live
        self.collected |= (self.pos == self.goal).all(axis=1)
        self.success |= self.collected & (
            (self.pos == self.base).all(axis=1) if self.home else True
        )
        self.t += 1
