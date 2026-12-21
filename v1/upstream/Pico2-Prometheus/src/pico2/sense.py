"""Module A (PICO2-SENSE) & Module D (PICO2-MEMORY).

Implements:
- NoFilter
- LocalWindowFilter (50-byte comparator)
- StaticEgoConsensusFilter (exact algorithmic reproduction of Argon's EgoConsensusWrapper)
- BoundedSparseMemory (LRU + exponential decay bounded hash table; never silently overflows)
- AdaptiveSenseFilter (distinguishes static Bernoulli noise from dynamic/moving objects;
  provides both filtered observations and compact 8-dim spatial memory summaries for H2)
"""
from __future__ import annotations

from collections import OrderedDict
from dataclasses import dataclass
import numpy as np
from .worlds import ACTIONS


@dataclass
class CellRecord:
    ws: float = 0.0
    wc: float = 0.0
    rs: float = 0.0
    rc: float = 0.0
    seen: bool = False
    last_step: int = 0


class BoundedSparseMemory:
    """Bounded-capacity LRU sparse spatial memory with adaptive exponential decay.

    Fixes the 60-step hard limit of sparse_filter.c so arbitrary map sizes and
    longer horizons (Levels B-E) never silently overflow.
    """

    BYTES_PER_SLOT = 16  # key(4) + quantized counts/flags(8) + lru_meta(4) in C representation

    def __init__(self, max_slots: int = 512, decay: float = 1.0):
        self.max_slots = max_slots
        self.decay = decay
        self.table: OrderedDict[tuple[int, int], CellRecord] = OrderedDict()
        self.evictions = 0

    def reset(self) -> None:
        self.table.clear()
        self.evictions = 0

    def get(self, key: tuple[int, int], step: int = 0) -> CellRecord:
        rec = self.table.get(key)
        if rec is not None:
            self.table.move_to_end(key)
            rec.last_step = step
            return rec
        if len(self.table) >= self.max_slots:
            self.table.popitem(last=False)
            self.evictions += 1
        rec = CellRecord(last_step=step)
        self.table[key] = rec
        return rec

    def peek(self, key: tuple[int, int]) -> CellRecord | None:
        return self.table.get(key)

    def memory_bytes(self) -> int:
        return self.max_slots * self.BYTES_PER_SLOT


class NoFilter:
    def reset(self, batch: int = 1) -> None:
        self.noisy = np.zeros(batch, dtype=bool)

    def filter_obs(self, obs_batch: np.ndarray) -> np.ndarray:
        return np.asarray(obs_batch, np.float32)


class LocalWindowFilter:
    """Always-on 50-byte local exponential window filter comparator."""

    def __init__(self, alpha: float = 0.45):
        self.alpha = alpha
        self.buf: np.ndarray | None = None

    def reset(self, batch: int = 1) -> None:
        self.buf = None
        self.noisy = np.ones(batch, dtype=bool)

    def filter_obs(self, obs_batch: np.ndarray) -> np.ndarray:
        x = np.asarray(obs_batch, np.float32).copy()
        if x.ndim == 1:
            x = x[None]
        if self.buf is None or self.buf.shape[0] != x.shape[0]:
            self.buf = x[:, :50].copy()
        else:
            self.buf = (1.0 - self.alpha) * self.buf + self.alpha * x[:, :50]
        x[:, :50] = (self.buf >= 0.5).astype(np.float32)
        return x


class AdaptiveSenseFilter:
    """PICO2-SENSE: Adaptive invariant-gated spatial-temporal consensus filter.

    Modes:
      - 'static_ego': exact behavior of Argon's invariant-gated EgoConsensusWrapper
      - 'adaptive': generalizes to dynamic worlds!
          * Tracks wall contradictions vs. resource-only contradictions separately.
          * If wall contradictions occur OR impossible center bits occur -> static sensor noise mode.
          * If ONLY resource bits contradict while walls & center remain 100% consistent ->
            infers dynamic/moving resources and switches to fast-decay resource tracking
            instead of locking visited cells permanently to 0!
      - 'always_on': ablates the invariant gate (always filters, even on clean grids).
    """

    def __init__(
        self,
        mode: str = "adaptive",
        max_slots: int = 512,
        dynamic_decay: float = 0.55,
    ):
        self.mode = mode
        self.max_slots = max_slots
        self.dynamic_decay = dynamic_decay
        self.mems: list[BoundedSparseMemory] = []
        self.pos: np.ndarray | None = None
        self.noisy: np.ndarray | None = None
        self.dynamic_res: np.ndarray | None = None
        self.wall_contradictions: np.ndarray | None = None
        self.res_contradictions: np.ndarray | None = None
        self.steps: np.ndarray | None = None

    def reset(self, batch: int = 1) -> None:
        self.mems = [BoundedSparseMemory(self.max_slots) for _ in range(batch)]
        self.pos = np.zeros((batch, 2), dtype=np.int32)
        self.noisy = np.full(batch, self.mode == "always_on", dtype=bool)
        self.dynamic_res = np.zeros(batch, dtype=bool)
        self.wall_contradictions = np.zeros(batch, dtype=np.int32)
        self.res_contradictions = np.zeros(batch, dtype=np.int32)
        self.steps = np.zeros(batch, dtype=np.int32)
        self.prev_walls: list[np.ndarray | None] = [None for _ in range(batch)]

    @staticmethod
    def _infer_visual_displacement(
        prev_w: np.ndarray,
        cur_w: np.ndarray,
        prior_dy: int,
        prior_dx: int,
        mem: BoundedSparseMemory,
        ry: int,
        rx: int,
    ) -> tuple[int, int]:
        """Register 5x5 wall overlap across candidate steps {(0,0), (-1,0), (1,0), (0,-1), (0,1)}."""
        cands = [(0, 0), (-1, 0), (1, 0), (0, -1), (0, 1)]
        best_d = (prior_dy, prior_dx)
        best_err = 1e9
        p_bin = prev_w > 0.5
        c_bin = cur_w > 0.5
        for dy, dx in cands:
            if (dy, dx) != (0, 0):
                dest = mem.peek((ry + dy, rx + dx))
                if dest is not None and dest.wc >= 2.0 and (dest.ws / dest.wc >= 0.6):
                    continue
            # Overlap slices in prev_w [py0:py1, px0:px1] vs cur_w [cy0:cy1, cx0:cx1]
            py0, py1 = max(0, dy), min(5, 5 + dy)
            px0, px1 = max(0, dx), min(5, 5 + dx)
            cy0, cy1 = max(0, -dy), min(5, 5 - dy)
            cx0, cx1 = max(0, -dx), min(5, 5 - dx)
            sub_p = p_bin[py0:py1, px0:px1]
            sub_c = c_bin[cy0:cy1, cx0:cx1]
            err = float(np.mean(sub_p != sub_c))
            if dy == prior_dy and dx == prior_dx:
                err -= 0.06  # mild prior toward reported motor command on ties
            if err < best_err:
                best_err = err
                best_d = (dy, dx)
        return best_d

    def filter_obs(self, obs_batch: np.ndarray) -> np.ndarray:
        x = np.asarray(obs_batch, np.float32).copy()
        single = x.ndim == 1
        if single:
            x = x[None]
        B = x.shape[0]
        if self.pos is None or len(self.mems) != B:
            self.reset(B)

        v, W = 2, 5
        for b in range(B):
            self.steps[b] += 1
            step = int(self.steps[b])
            mem = self.mems[b]
            o = x[b, :50].reshape(2, W, W)
            la = x[b, 50:55]

            # Estimate ego-displacement from last action + known walls (or visual overlap in v2!)
            last_a = -1
            for a_i in range(4):
                if la[a_i] > 0.5:
                    last_a = a_i
                    break
            prior_dy, prior_dx = 0, 0
            if last_a >= 0:
                dy, dx = int(ACTIONS[last_a, 0]), int(ACTIONS[last_a, 1])
                ny, nx = int(self.pos[b, 0]) + dy, int(self.pos[b, 1]) + dx
                dest = mem.peek((ny, nx))
                is_wall = (dest.ws / dest.wc >= 0.5) if (dest is not None and dest.wc > 0) else False
                if not is_wall:
                    prior_dy, prior_dx = dy, dx

            if self.mode == "visual_odom_v2" and self.prev_walls[b] is not None and not self.noisy[b]:
                # Visual-overlap cross-correlation resists corrupted action bits & stochastic slip!
                vdy, vdx = self._infer_visual_displacement(
                    self.prev_walls[b], o[0], prior_dy, prior_dx,
                    mem, int(self.pos[b, 0]), int(self.pos[b, 1]),
                )
                self.pos[b, 0] += vdy
                self.pos[b, 1] += vdx
            else:
                self.pos[b, 0] += prior_dy
                self.pos[b, 1] += prior_dx

            self.prev_walls[b] = o[0].copy()

            ry, rx = int(self.pos[b, 0]), int(self.pos[b, 1])
            center = mem.get((ry, rx), step)
            center.seen = True

            # Check physical & overlap invariants BEFORE updating votes
            impossible_center = (o[0, 2, 2] > 0.5) or (o[1, 2, 2] > 0.5)
            w_contra = 0
            r_contra = 0
            for i in range(W):
                for j in range(W):
                    gy, gx = ry + i - v, rx + j - v
                    rec = mem.peek((gy, gx))
                    if rec is None:
                        continue
                    if rec.wc >= 1.0:
                        prev_w = 1.0 if (rec.ws / rec.wc >= 0.5) else 0.0
                        if abs(o[0, i, j] - prev_w) > 0.5:
                            w_contra += 1
                    if not rec.seen and rec.rc >= 1.0:
                        prev_r = 1.0 if (rec.rs / rec.rc >= 0.5) else 0.0
                        if abs(o[1, i, j] - prev_r) > 0.5:
                            r_contra += 1

            self.wall_contradictions[b] += w_contra
            self.res_contradictions[b] += r_contra

            if self.mode == "static_ego":
                if impossible_center or w_contra > 0 or r_contra > 0:
                    self.noisy[b] = True
            elif self.mode == "adaptive":
                if impossible_center or w_contra > 0:
                    self.noisy[b] = True
                    self.dynamic_res[b] = False
                elif r_contra > 0 and not self.noisy[b]:
                    if r_contra >= 2 and self.wall_contradictions[b] == 0:
                        self.dynamic_res[b] = True
                    else:
                        self.noisy[b] = True
            elif self.mode == "visual_odom_v2":
                # Dynamic-safe split gate: moving/respawning resources NEVER flip center (2,2)
                # or static walls! Gate ON only on impossible center or wall contradictions.
                if impossible_center or w_contra > 0:
                    self.noisy[b] = True
                    self.dynamic_res[b] = False
                elif r_contra > 0 and self.wall_contradictions[b] == 0:
                    # Clean dynamic resource drift -> stay in zero-intervention pass-through!
                    self.dynamic_res[b] = True

            # Update votes
            use_decay = self.dynamic_res[b]
            for i in range(W):
                for j in range(W):
                    gy, gx = ry + i - v, rx + j - v
                    rec = mem.get((gy, gx), step)
                    if i == 2 and j == 2:
                        rec.ws, rec.wc = 0.0, 100.0
                        rec.rs, rec.rc = 0.0, 100.0
                    else:
                        rec.ws += float(o[0, i, j])
                        rec.wc += 1.0
                        if rec.seen and not use_decay:
                            rec.rs, rec.rc = 0.0, 100.0
                        elif use_decay:
                            rec.rs = rec.rs * self.dynamic_decay + float(o[1, i, j])
                            rec.rc = rec.rc * self.dynamic_decay + 1.0
                        else:
                            rec.rs += float(o[1, i, j])
                            rec.rc += 1.0

            # Apply filtering if gated ON
            if self.noisy[b]:
                o_clean = np.zeros_like(o)
                for i in range(W):
                    for j in range(W):
                        gy, gx = ry + i - v, rx + j - v
                        if i == 2 and j == 2:
                            o_clean[0, i, j] = 0.0
                            o_clean[1, i, j] = 0.0
                        else:
                            rec = mem.get((gy, gx), step)
                            o_clean[0, i, j] = 1.0 if (rec.ws / max(rec.wc, 1e-6) >= 0.5) else 0.0
                            if (rec.seen and not use_decay) or o_clean[0, i, j] > 0.5:
                                o_clean[1, i, j] = 0.0
                            else:
                                if use_decay:
                                    o_clean[1, i, j] = 1.0 if (rec.rs / max(rec.rc, 1e-6) >= 0.5) else 0.0
                                else:
                                    o_clean[1, i, j] = 1.0 if (rec.rs >= 1.5 and (rec.rs / max(rec.rc, 1e-6)) >= 0.35) else 0.0
                x[b, :50] = o_clean.ravel()

        return x[0] if single else x

    def memory_summary_features(self) -> np.ndarray:
        """Compact 8-dim spatial memory summary per batch element (for H2).

        Features:
          [0..3]: directional hint (up, down, left, right) toward nearest remembered unvisited resource
          [4..7]: directional hint (up, down, left, right) toward nearest unvisited frontier cell
        """
        assert self.pos is not None
        B = len(self.mems)
        feats = np.zeros((B, 8), dtype=np.float32)
        for b in range(B):
            ry, rx = int(self.pos[b, 0]), int(self.pos[b, 1])
            mem = self.mems[b]
            best_r_dist = 999
            best_r_vec = (0, 0)
            best_f_dist = 999
            best_f_vec = (0, 0)
            for (gy, gx), rec in mem.table.items():
                is_wall = rec.wc > 0 and (rec.ws / rec.wc >= 0.5)
                if is_wall:
                    continue
                dist = abs(gy - ry) + abs(gx - rx)
                if dist == 0:
                    continue
                has_res = (not rec.seen) and rec.rc > 0 and (rec.rs / rec.rc >= 0.35) and (rec.rs >= 1.0)
                if has_res and dist < best_r_dist:
                    best_r_dist = dist
                    best_r_vec = (gy - ry, gx - rx)
                if not rec.seen and dist < best_f_dist:
                    best_f_dist = dist
                    best_f_vec = (gy - ry, gx - rx)
            if best_r_dist < 999:
                dy, dx = best_r_vec
                feats[b, 0] = 1.0 if dy < 0 else 0.0
                feats[b, 1] = 1.0 if dy > 0 else 0.0
                feats[b, 2] = 1.0 if dx < 0 else 0.0
                feats[b, 3] = 1.0 if dx > 0 else 0.0
            if best_f_dist < 999:
                dy, dx = best_f_vec
                feats[b, 4] = 1.0 if dy < 0 else 0.0
                feats[b, 5] = 1.0 if dy > 0 else 0.0
                feats[b, 6] = 1.0 if dx < 0 else 0.0
                feats[b, 7] = 1.0 if dx > 0 else 0.0
        return feats

    def state_bytes(self) -> int:
        return self.max_slots * BoundedSparseMemory.BYTES_PER_SLOT + 32


class SenseWrappedAgent:
    """Wraps any policy with a PICO2-SENSE filter (zero weight changes)."""

    def __init__(self, agent, sense: AdaptiveSenseFilter | LocalWindowFilter | NoFilter):
        self.agent = agent
        self.sense = sense

    def reset(self, batch: int = 1) -> None:
        self.agent.reset(batch)
        self.sense.reset(batch)

    def step(self, obs_batch: np.ndarray) -> np.ndarray:
        clean_obs = self.sense.filter_obs(obs_batch)
        return self.agent.step(clean_obs)
