"""PICO2-WORLDS: Modular Environment Research Platform (Levels A through H) + Corruption Suite.

Splits (group split by seed range before any data generation):
  TRAIN: [0, 1_000_000)
  DEV:   [1_000_000, 2_000_000)
  TEST:  [2_000_000, 3_000_000)
  FROZEN_INDEPENDENT_TEST: [2_473_000, 2_473_256)  # NEVER used for training/tuning!
"""
from __future__ import annotations

from collections import deque
from dataclasses import dataclass
import math
import numpy as np

ACTIONS = np.array([[-1, 0], [1, 0], [0, -1], [0, 1]], dtype=np.int32)
N_ACT = 4
TRAIN0, VAL0, TEST0 = 0, 1_000_000, 2_000_000
FROZEN_TEST_SEEDS = range(2_473_000, 2_473_256)


def bfs_dist(walls: np.ndarray, start: tuple[int, int]) -> np.ndarray:
    d = -np.ones(walls.shape, dtype=np.int32)
    d[start] = 0
    q = deque([start])
    h, w = walls.shape
    while q:
        y, x = q.popleft()
        nd = d[y, x] + 1
        for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            ny, nx = y + dy, x + dx
            if 0 <= ny < h and 0 <= nx < w and not walls[ny, nx] and d[ny, nx] < 0:
                d[ny, nx] = nd
                q.append((ny, nx))
    return d


@dataclass
class CorruptionConfig:
    """Comprehensive sensory & action corruption specification (Section 13)."""
    mode: str = "none"
    # Modes: none, bernoulli, fp_only, fn_only, wall_only, res_only,
    #        count_matched_fp, count_matched_fn, spatial_corr,
    #        persistent, burst, missing, drift, noisy_action, delayed
    rate: float = 0.0
    burst_prob: float = 0.15
    burst_len: int = 3
    delay_steps: int = 1
    fixed_flips: int = 2  # for count-matched FP vs FN experiments


class CorruptionChannel:
    """Stateful corruption injector applied to observations with matched RNG streams."""

    def __init__(self, cfg: CorruptionConfig, seed: int):
        self.cfg = cfg
        self.rng = np.random.default_rng(seed ^ 0x5A3C9E17)
        self.persistent_mask: np.ndarray | None = None
        self.burst_left = 0
        self.delay_buf: deque[np.ndarray] = deque(maxlen=max(1, cfg.delay_steps + 1))
        self.step_idx = 0

    def apply(self, o: np.ndarray, la: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        self.step_idx += 1
        m = self.cfg.mode
        r = self.cfg.rate
        o = o.copy()
        la = la.copy()

        if m == "none" or (r <= 0.0 and m not in ("count_matched_fp", "count_matched_fn", "delayed")):
            return o, la

        if m == "bernoulli":
            flip = self.rng.random(o.shape) < r
            o = np.where(flip, 1.0 - o, o).astype(np.float32)
        elif m == "fp_only":
            flip = (o < 0.5) & (self.rng.random(o.shape) < r)
            o = np.where(flip, 1.0, o).astype(np.float32)
        elif m == "fn_only":
            flip = (o > 0.5) & (self.rng.random(o.shape) < r)
            o = np.where(flip, 0.0, o).astype(np.float32)
        elif m == "wall_only":
            flip = self.rng.random(o[0].shape) < r
            o[0] = np.where(flip, 1.0 - o[0], o[0]).astype(np.float32)
        elif m == "res_only":
            flip = self.rng.random(o[1].shape) < r
            o[1] = np.where(flip, 1.0 - o[1], o[1]).astype(np.float32)
        elif m == "count_matched_fp":
            # Flip exactly k zero resource bits to 1 (if available)
            zeros = np.argwhere(o[1] < 0.5)
            k = min(self.cfg.fixed_flips, len(zeros))
            if k > 0:
                chosen = self.rng.choice(len(zeros), size=k, replace=False)
                for idx in chosen:
                    y, x = zeros[idx]
                    o[1, y, x] = 1.0
        elif m == "count_matched_fn":
            # Flip up to k one resource bits to 0 (if present)
            ones = np.argwhere(o[1] > 0.5)
            k = min(self.cfg.fixed_flips, len(ones))
            if k > 0:
                chosen = self.rng.choice(len(ones), size=k, replace=False)
                for idx in chosen:
                    y, x = ones[idx]
                    o[1, y, x] = 0.0
        elif m == "spatial_corr":
            # 2x2 patch flips
            if self.rng.random() < r * 4.0:
                ch = int(self.rng.integers(0, 2))
                y = int(self.rng.integers(0, o.shape[1] - 1))
                x = int(self.rng.integers(0, o.shape[2] - 1))
                o[ch, y : y + 2, x : x + 2] = 1.0 - o[ch, y : y + 2, x : x + 2]
        elif m == "persistent":
            if self.persistent_mask is None:
                self.persistent_mask = self.rng.random(o.shape) < r
            o = np.where(self.persistent_mask, 1.0 - o, o).astype(np.float32)
        elif m == "burst":
            if self.burst_left > 0:
                self.burst_left -= 1
                flip = self.rng.random(o.shape) < max(r, 0.20)
                o = np.where(flip, 1.0 - o, o).astype(np.float32)
            elif self.rng.random() < self.cfg.burst_prob:
                self.burst_left = self.cfg.burst_len - 1
                flip = self.rng.random(o.shape) < max(r, 0.20)
                o = np.where(flip, 1.0 - o, o).astype(np.float32)
        elif m == "missing":
            if self.rng.random() < r:
                o[:] = 0.0
        elif m == "drift":
            eff_r = min(0.30, r * (1.0 + 0.03 * self.step_idx))
            flip = self.rng.random(o.shape) < eff_r
            o = np.where(flip, 1.0 - o, o).astype(np.float32)
        elif m == "noisy_action":
            if self.rng.random() < r and la[:4].sum() > 0.5:
                la[:4] = 0.0
                la[int(self.rng.integers(0, 4))] = 1.0
        elif m == "delayed":
            self.delay_buf.append(o.copy())
            o = self.delay_buf[0].copy()

        return o, la


# ---------------------------------------------------------------------------
# Level A: Exact PICO-1 Reproduction
# ---------------------------------------------------------------------------
class GridWorldA:
    """Bit-for-bit reproduction of SONAPSE-PICO-1 13x13 gridworld."""

    def __init__(
        self,
        seed: int,
        size: int = 13,
        n_res: int = 5,
        wall_p: float = 0.18,
        max_steps: int = 60,
        view: int = 2,
        noise: float = 0.0,
        corruption: CorruptionConfig | None = None,
    ):
        self.seed = seed
        self.size, self.n_res, self.wall_p = size, n_res, wall_p
        self.max_steps, self.view, self.noise = max_steps, view, noise
        self.rng = np.random.default_rng(seed)
        self.corruption = CorruptionChannel(corruption, seed) if corruption is not None else None
        self._gen()

    def _gen(self) -> None:
        s = self.size
        while True:
            w = self.rng.random((s, s)) < self.wall_p
            w[0, :] = w[-1, :] = w[:, 0] = w[:, -1] = True
            free = np.argwhere(~w)
            if len(free) < self.n_res + 5:
                continue
            idx = self.rng.choice(len(free), self.n_res + 1, replace=False)
            pos = tuple(int(x) for x in free[idx[0]])
            res = {tuple(int(x) for x in free[i]) for i in idx[1:]}
            reach = bfs_dist(w, pos)
            if all(reach[r] >= 0 for r in res):
                break
        self.walls, self.pos, self.res = w, pos, res
        self.t, self.last_a, self.got = 0, -1, 0.0
        self.collected = 0

    def obs(self) -> np.ndarray:
        v, s = self.view, self.size
        W = 2 * v + 1
        o = np.zeros((2, W, W), np.float32)
        for i in range(W):
            for j in range(W):
                y, x = self.pos[0] + i - v, self.pos[1] + j - v
                if 0 <= y < s and 0 <= x < s:
                    o[0, i, j] = float(self.walls[y, x])
                    o[1, i, j] = 1.0 if (y, x) in self.res else 0.0
                else:
                    o[0, i, j] = 1.0
        la = np.zeros(N_ACT + 1, np.float32)
        if self.last_a >= 0:
            la[self.last_a] = 1.0
        la[-1] = self.got
        if self.corruption is not None:
            o, la = self.corruption.apply(o, la)
        elif self.noise > 0:
            flip = self.rng.random(o.shape) < self.noise
            o = np.where(flip, 1.0 - o, o).astype(np.float32)
        return np.concatenate([o.ravel(), la])

    def step(self, a: int) -> bool:
        dy, dx = int(ACTIONS[a, 0]), int(ACTIONS[a, 1])
        ny, nx = self.pos[0] + dy, self.pos[1] + dx
        if not self.walls[ny, nx]:
            self.pos = (ny, nx)
        self.got = 0.0
        if self.pos in self.res:
            self.res.discard(self.pos)
            self.got = 1.0
            self.collected += 1
        self.t += 1
        self.last_a = a
        return self.done

    @property
    def success(self) -> bool:
        return len(self.res) == 0

    @property
    def done(self) -> bool:
        return self.success or self.t >= self.max_steps


# ---------------------------------------------------------------------------
# Level B: Spatial Generalization (Variable Size, Maze Corridors, Longer Horizon)
# ---------------------------------------------------------------------------
class SpatialGenWorldB(GridWorldA):
    """Variable map sizes (11..19), higher wall density / maze corridors, 6-8 resources, longer horizon."""

    def __init__(self, seed: int, noise: float = 0.0, corruption: CorruptionConfig | None = None):
        meta_rng = np.random.default_rng(seed ^ 0x1B2C3D4E)
        size = int(meta_rng.choice([11, 15, 17, 19]))
        n_res = int(meta_rng.integers(5, 9))
        wall_p = float(meta_rng.uniform(0.18, 0.28))
        max_steps = int(size * 6 + 20)
        super().__init__(seed=seed, size=size, n_res=n_res, wall_p=wall_p, max_steps=max_steps, noise=noise, corruption=corruption)


# ---------------------------------------------------------------------------
# Level C: Dynamic Environments (Moving Resources, Stochastic Slip, Respawn)
# ---------------------------------------------------------------------------
class DynamicWorldC(GridWorldA):
    """Dynamic world where resources drift every move_period steps and movement can slip."""

    def __init__(
        self,
        seed: int,
        size: int = 13,
        n_res: int = 5,
        max_steps: int = 75,
        move_period: int = 3,
        slip_prob: float = 0.05,
        respawn_prob: float = 0.0,
        noise: float = 0.0,
        corruption: CorruptionConfig | None = None,
    ):
        self.move_period = move_period
        self.slip_prob = slip_prob
        self.respawn_prob = respawn_prob
        self.dyn_rng = np.random.default_rng(seed ^ 0x7F4A7C15)
        self.target_collected = n_res
        super().__init__(seed=seed, size=size, n_res=n_res, max_steps=max_steps, noise=noise, corruption=corruption)

    def step(self, a: int) -> bool:
        # Optional stochastic movement slip
        if self.slip_prob > 0 and self.dyn_rng.random() < self.slip_prob:
            a_exec = int(self.dyn_rng.integers(0, N_ACT))
        else:
            a_exec = a
        dy, dx = int(ACTIONS[a_exec, 0]), int(ACTIONS[a_exec, 1])
        ny, nx = self.pos[0] + dy, self.pos[1] + dx
        if not self.walls[ny, nx]:
            self.pos = (ny, nx)
        self.got = 0.0
        if self.pos in self.res:
            self.res.discard(self.pos)
            self.got = 1.0
            self.collected += 1
        self.t += 1
        self.last_a = a

        # Move remaining resources periodically (violates static-grid invariant!)
        if self.move_period > 0 and (self.t % self.move_period == 0) and self.res:
            new_res = set()
            for ry, rx in sorted(self.res):
                cands = [(ry, rx)]
                for ddy, ddx in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                    nry, nrx = ry + ddy, rx + ddx
                    if not self.walls[nry, nrx] and (nry, nrx) != self.pos and (nry, nrx) not in new_res:
                        cands.append((nry, nrx))
                chosen = cands[int(self.dyn_rng.integers(0, len(cands)))]
                new_res.add(chosen)
            self.res = new_res

        # Optional respawn into previously visited cell
        if self.respawn_prob > 0 and len(self.res) < self.n_res and self.collected < self.target_collected:
            if self.dyn_rng.random() < self.respawn_prob:
                free = np.argwhere(~self.walls)
                cand = tuple(int(x) for x in free[int(self.dyn_rng.integers(0, len(free)))])
                if cand != self.pos:
                    self.res.add(cand)

        return self.done

    @property
    def success(self) -> bool:
        return self.collected >= self.target_collected


# ---------------------------------------------------------------------------
# Level D: Temporal Reasoning (Key-Door Ordered Objective + Delayed Reward)
# ---------------------------------------------------------------------------
class TemporalWorldD(GridWorldA):
    """Requires collecting a key first (encoded in initial resource set) before unlocking the vault resource."""

    def __init__(self, seed: int, size: int = 13, max_steps: int = 75, noise: float = 0.0):
        super().__init__(seed=seed, size=size, n_res=4, max_steps=max_steps, noise=noise)
        # Split 4 resources into 1 key (collected first) + 3 vault targets (appear only after key is picked up!)
        ordered = sorted(self.res)
        self.key_pos = ordered[0]
        self.vault_res = set(ordered[1:])
        self.has_key = False
        self.res = {self.key_pos}
        self.n_res = 4

    def step(self, a: int) -> bool:
        super().step(a)
        if not self.has_key and self.collected >= 1:
            self.has_key = True
            self.res = set(self.vault_res)
            self.vault_res.clear()
        return self.done

    @property
    def success(self) -> bool:
        return self.has_key and len(self.res) == 0


# ---------------------------------------------------------------------------
# Level E: Continual Learning (Sequential Rule Shift: Action Permutation)
# ---------------------------------------------------------------------------
class ContinualWorldE(GridWorldA):
    """Supports rule phase shifts (e.g., phase 0 = normal, phase 1 = horizontal flip, phase 2 = 90-deg rotation)."""

    ACTION_PERMS = {
        0: (0, 1, 2, 3),  # identity
        1: (0, 1, 3, 2),  # left/right swapped
        2: (2, 3, 1, 0),  # 90-deg rotated
    }

    def __init__(self, seed: int, phase: int = 0, max_steps: int = 65, noise: float = 0.0):
        self.phase = phase
        self.perm = self.ACTION_PERMS[phase % 3]
        super().__init__(seed=seed, max_steps=max_steps, noise=noise)

    def step(self, a: int) -> bool:
        mapped_a = self.perm[a]
        return super().step(mapped_a)


# ---------------------------------------------------------------------------
# Level F: Multi-Agent Cooperative Resource Gathering (2 Agents + 2-bit Comm)
# ---------------------------------------------------------------------------
class MultiAgentWorldF:
    """Two agents cooperatively collect 6 resources on a 13x13 grid with limited 2-bit messaging."""

    def __init__(self, seed: int, size: int = 13, n_res: int = 6, max_steps: int = 55):
        self.base = GridWorldA(seed=seed, size=size, n_res=n_res, max_steps=max_steps)
        free = np.argwhere(~self.base.walls)
        rng = np.random.default_rng(seed ^ 0x998877)
        idx = int(rng.integers(0, len(free)))
        self.positions = [self.base.pos, tuple(int(x) for x in free[idx])]
        self.last_actions = [-1, -1]
        self.gots = [0.0, 0.0]
        self.msgs = [0, 0]  # 2-bit message per agent (0..3)
        self.t = 0
        self.max_steps = max_steps
        self.collected = 0
        self.n_res = n_res

    def obs(self, agent_id: int) -> np.ndarray:
        self.base.pos = self.positions[agent_id]
        self.base.last_a = self.last_actions[agent_id]
        self.base.got = self.gots[agent_id]
        return self.base.obs()

    def step(self, actions: tuple[int, int], msgs: tuple[int, int] = (0, 0)) -> bool:
        for i in range(2):
            a = int(actions[i])
            dy, dx = int(ACTIONS[a, 0]), int(ACTIONS[a, 1])
            ny, nx = self.positions[i][0] + dy, self.positions[i][1] + dx
            if not self.base.walls[ny, nx]:
                self.positions[i] = (ny, nx)
            self.gots[i] = 0.0
            if self.positions[i] in self.base.res:
                self.base.res.discard(self.positions[i])
                self.gots[i] = 1.0
                self.collected += 1
            self.last_actions[i] = a
            self.msgs[i] = int(msgs[i]) & 3
        self.t += 1
        return self.done

    @property
    def success(self) -> bool:
        return len(self.base.res) == 0

    @property
    def done(self) -> bool:
        return self.success or self.t >= self.max_steps


# ---------------------------------------------------------------------------
# Level G: Lightweight CPU 3D / Raycast Navigation World
# ---------------------------------------------------------------------------
class Raycast3DWorldG:
    """Continuous-pose 2.5D/3D raycast navigation world (12 rays x 2 channels + pose delta -> 55-dim compatible pad)."""

    def __init__(self, seed: int, size: int = 13, n_res: int = 4, max_steps: int = 80, n_rays: int = 12, noise: float = 0.0):
        self.grid = GridWorldA(seed=seed, size=size, n_res=n_res, max_steps=max_steps, noise=noise)
        self.y = float(self.grid.pos[0]) + 0.5
        self.x = float(self.grid.pos[1]) + 0.5
        self.theta = 0.0  # radians
        self.n_rays = n_rays
        self.t = 0
        self.max_steps = max_steps
        self.last_a = -1
        self.got = 0.0
        self.collected = 0
        self.n_res = n_res

    def obs(self) -> np.ndarray:
        # 12 rays across 360 deg: [wall_prox, res_prox] -> 24 features, padded into 55-dim unified vector
        out = np.zeros(55, np.float32)
        fov = 2.0 * math.pi
        for k in range(self.n_rays):
            ang = self.theta + (k / self.n_rays) * fov
            dy, dx = math.sin(ang), math.cos(ang)
            wall_d, res_d = 6.0, 6.0
            for step in range(1, 25):
                dist = step * 0.25
                ry, rx = int(self.y + dy * dist), int(self.x + dx * dist)
                if not (0 <= ry < self.grid.size and 0 <= rx < self.grid.size) or self.grid.walls[ry, rx]:
                    wall_d = dist
                    break
                if (ry, rx) in self.grid.res and res_d == 6.0:
                    res_d = dist
            out[k] = 1.0 - min(wall_d, 6.0) / 6.0
            out[25 + k] = 1.0 - min(res_d, 6.0) / 6.0
        if self.last_a >= 0:
            out[50 + self.last_a] = 1.0
        out[54] = self.got
        return out

    def step(self, a: int) -> bool:
        # 0: forward, 1: turn left, 2: turn right, 3: backward
        if a == 0:
            ny, nx = self.y + 0.65 * math.sin(self.theta), self.x + 0.65 * math.cos(self.theta)
        elif a == 1:
            self.theta -= math.pi / 4.0
            ny, nx = self.y, self.x
        elif a == 2:
            self.theta += math.pi / 4.0
            ny, nx = self.y, self.x
        else:
            ny, nx = self.y - 0.5 * math.sin(self.theta), self.x - 0.5 * math.cos(self.theta)
        iy, ix = int(ny), int(nx)
        if 0 <= iy < self.grid.size and 0 <= ix < self.grid.size and not self.grid.walls[iy, ix]:
            self.y, self.x = ny, nx
        self.got = 0.0
        cell = (int(self.y), int(self.x))
        if cell in self.grid.res:
            self.grid.res.discard(cell)
            self.got = 1.0
            self.collected += 1
        self.t += 1
        self.last_a = a
        return self.done

    @property
    def success(self) -> bool:
        return len(self.grid.res) == 0

    @property
    def done(self) -> bool:
        return self.success or self.t >= self.max_steps


# ---------------------------------------------------------------------------
# Level H: Compact Multimodal Environment (Spatial + Symbolic Goal Instruction)
# ---------------------------------------------------------------------------
class MultimodalWorldH(GridWorldA):
    """Spatial 5x5 view + 4-token constrained symbolic goal instruction ('collect type A' vs 'collect type B')."""

    def __init__(self, seed: int, max_steps: int = 65, noise: float = 0.0):
        super().__init__(seed=seed, n_res=6, max_steps=max_steps, noise=noise)
        rng = np.random.default_rng(seed ^ 0xCAFEBABE)
        ordered = sorted(self.res)
        self.goal_token = int(rng.integers(0, 2))  # 0 = type A, 1 = type B
        self.type_a = set(ordered[:3])
        self.type_b = set(ordered[3:])
        self.target_set = self.type_a if self.goal_token == 0 else self.type_b
        self.n_res = 3

    def obs(self) -> np.ndarray:
        # Standard 55-dim obs + 4-dim one-hot instruction token = 59-dim multimodal vector
        base_o = super().obs()
        instr = np.zeros(4, np.float32)
        instr[self.goal_token] = 1.0
        return np.concatenate([base_o, instr])

    def step(self, a: int) -> bool:
        dy, dx = int(ACTIONS[a, 0]), int(ACTIONS[a, 1])
        ny, nx = self.pos[0] + dy, self.pos[1] + dx
        if not self.walls[ny, nx]:
            self.pos = (ny, nx)
        self.got = 0.0
        if self.pos in self.target_set:
            self.target_set.discard(self.pos)
            self.res.discard(self.pos)
            self.got = 1.0
            self.collected += 1
        self.t += 1
        self.last_a = a
        return self.done

    @property
    def success(self) -> bool:
        return len(self.target_set) == 0
