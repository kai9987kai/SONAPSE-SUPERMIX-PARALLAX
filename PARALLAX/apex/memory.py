"""Sensor-only executive. No simulator or absolute positions."""

import numpy as np
from .world import DIR, HISTORY, NEAR, Sensor


class Memory:
    def __init__(self, n: int, mode: str = "vote"):
        if mode not in ("vote", "last", "raw"):
            raise ValueError(mode)
        self.mode = mode
        self.trail = np.full((n, HISTORY, 2), -1000, np.int16)
        self.map = np.zeros((n, 5, 5), np.int8)
        self.idx = np.arange(n)[:, None]
        self.rc = np.arange(5, dtype=np.int16)

    def encode(self, sensor: Sensor) -> np.ndarray:
        motion = sensor.motion @ DIR
        self.trail[:, 1:] = self.trail[:, :-1] - motion[:, None, :]
        self.trail[:, 0] = 0
        visits = np.stack(
            [(self.trail == d).all(axis=2).sum(axis=1) for d in DIR], axis=1
        )
        obs = sensor.occupancy
        if self.mode != "raw":
            # Translate the last patch by *executed* displacement; drop non-overlap.
            y = self.rc + motion[:, 0, None]
            x = self.rc + motion[:, 1, None]
            prev = self.map[self.idx[:, :, None], y[:, :, None] % 5, x[:, None, :] % 5]
            prev *= ((y >= 0) & (y < 5))[:, :, None] & ((x >= 0) & (x < 5))[:, None, :]
            prev = prev.reshape(-1, 25)
            v = np.where(obs == -1, 0, 2 * obs - 1)
            score = (
                np.clip(prev + v, -4, 4)
                if self.mode == "vote"
                else np.where(v == 0, prev, v)
            )
            # The footprint is known free from odometry.
            score[:, 12] = -4
            self.map[:] = score.reshape(-1, 5, 5)
            obs = np.where(score == 0, obs, (score > 0).astype(np.int8))
        return np.concatenate(
            (
                np.where(obs == -1, 0.5, obs),
                sensor.beacon,
                sensor.motion,
                np.minimum(2, visits) * 0.5,
            ),
            axis=1,
        ).astype(np.float32)


def rank(logits: np.ndarray, x: np.ndarray, mask=True, history=True) -> np.ndarray:
    scores = logits.copy()
    if history:
        scores -= 3 * x[:, 33:37]
    if mask:
        blocked = x[:, NEAR] > 0.5
        scores[blocked & ~blocked.all(axis=1, keepdims=True)] = -1e6
    return scores
