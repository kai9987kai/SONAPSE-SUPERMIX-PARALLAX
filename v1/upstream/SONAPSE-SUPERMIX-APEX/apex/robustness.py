"""Exploratory static polarity correction with a bounded, sensor-only record."""

import numpy as np
from .world import Sensor


class ColumnCalibration:
    """Two anomalous overlap boundaries imply a flipped interior column."""

    def __init__(self, n):
        self.prev = np.full((n, 5, 5), -1, np.int8)
        self.errors = np.zeros((n, 4), np.uint8)
        self.counts = np.zeros_like(self.errors)

    def correct(self, s: Sensor):
        cur = s.occupancy.reshape(-1, 5, 5)
        # A rightward move shifts old columns 1..4 onto new columns 0..3.
        for a, left, right in [
            (1, self.prev[:, :, 1:], cur[:, :, :4]),
            (3, self.prev[:, :, :4], cur[:, :, 1:]),
        ]:
            valid = (left >= 0) & (right >= 0) & (s.motion[:, a, None, None] > 0)
            valid &= self.counts[:, None, :] < 125
            self.counts += valid.sum(1, dtype="u1")
            self.errors += ((left != right) & valid).sum(1, dtype="u1")
        self.prev[:] = cur
        suspect = (self.counts >= 5) & (
            self.errors.astype(int) * 5 >= self.counts.astype(int) * 4
        )
        invert = suspect[:, :-1] & suspect[:, 1:] & (suspect.sum(1, keepdims=True) == 2)
        obs = cur.copy()
        obs[:, :, 1:4] ^= invert[:, None, :] & (cur[:, :, 1:4] >= 0)
        return Sensor(obs.reshape(-1, 25), s.beacon, s.motion)
