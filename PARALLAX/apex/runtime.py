"""NumPy reference runtime. Uses expanded float32 for convenient batched research."""

from __future__ import annotations
import struct, zlib
from hashlib import sha256
from pathlib import Path
import numpy as np

HEADER = struct.Struct("<4sBBBBII")
SHAPES = ((96, 37), (96, 32), (4, 32))
BITS = (2, 4, 8, 32)


def pack(weights, bits=4):
    if bits not in BITS:
        raise ValueError("precision")
    body = bytearray()
    if len(weights) != 6:
        raise ValueError("expected three matrices then three biases")
    for i, (w, shape) in enumerate(
        zip(weights, SHAPES + tuple((s[0],) for s in SHAPES))
    ):
        w = np.asarray(w, dtype="<f4")
        if w.shape != shape or not np.isfinite(w).all():
            raise ValueError("weight layout")
        if bits == 32 or i >= 3:
            body.extend(w.tobytes())
            continue
        qmax = (1 << (bits - 1)) - 1
        for row in w:
            scale = np.float32(max(1.0e-9, np.abs(row).max() / qmax))
            q = np.clip(np.rint(row / scale), -qmax, qmax).astype(int)
            code = sum(
                (int(v) & ((1 << bits) - 1)) << (j * bits) for j, v in enumerate(q)
            )
            body.extend(struct.pack("<f", scale))
            body.extend(code.to_bytes((len(row) * bits + 7) // 8, "little"))
    return HEADER.pack(b"APX1", 37, 32, 4, bits, len(body), zlib.crc32(body)) + body


def unpack(raw: bytes):
    if not HEADER.size < len(raw) <= 27808:
        raise ValueError("invalid model length")
    magic, x, h, a, bits, n, crc = HEADER.unpack_from(raw)
    if (magic, x, h, a) != (b"APX1", 37, 32, 4) or bits not in BITS:
        raise ValueError("incompatible APX1 header")
    body = raw[HEADER.size :]
    expected = 784 + sum(
        r * (c * 4 if bits == 32 else 4 + (c * bits + 7) // 8) for r, c in SHAPES
    )
    if n != len(body) or n != expected or zlib.crc32(body) != crc:
        raise ValueError("bad length or CRC")
    out = []
    off = 0
    for r, c in SHAPES:
        if bits == 32:
            out.append(np.frombuffer(body, "<f4", r * c, off).reshape(r, c))
            off += 4 * r * c
            continue
        w = np.empty((r, c), np.float32)
        width = (c * bits + 7) // 8
        half = 1 << (bits - 1)
        for i in range(r):
            (scale,) = struct.unpack_from("<f", body, off)
            off += 4
            code = int.from_bytes(body[off : off + width], "little")
            if code >> (bits * c) or not (0 < scale <= np.finfo("f").max / half):
                raise ValueError("invalid scale or padding")
            w[i] = [
                (((code >> (bits * j)) & (2 * half - 1)) ^ half) - half
                for j in range(c)
            ]
            w[i] *= scale
            off += width
        out.append(w)
    for r, _ in SHAPES:
        out.append(np.frombuffer(body, "<f4", r, off))
        off += 4 * r
    if not all(np.isfinite(w).all() for w in out):
        raise ValueError("nonfinite")
    return tuple(out)


def step(weights, x, h, ablate=0):
    wi, wh, wo, bi, bh, bo = weights
    if ablate:
        keep = np.array([not (ablate >> i) & 1 for i in range(32)])
        h = h * keep
    u = x @ wi.T + bi
    v = h @ wh.T + bh
    r, z = np.split(
        1 / (1 + np.exp(-np.clip(u[:, :64] + v[:, :64], -80, 80))), 2, axis=1
    )
    n = np.tanh(u[:, 64:] + r * v[:, 64:])
    h = (1 - z) * n + z * h
    if ablate:
        h *= keep
    return h @ wo.T + bo, h


class Agent:
    """One independent policy stream. Check SHA against a trusted manifest."""

    def __init__(self, path: Path | str, expected: str | None = None):
        with open(path, "rb") as file:
            raw = file.read(27809)
        self.sha256 = sha256(raw).hexdigest()
        if expected is not None and self.sha256 != expected:
            raise ValueError("identity mismatch")
        self.weights = unpack(raw)
        self.info = dict(
            inputs=37,
            actions=["N", "E", "S", "W"],
            state_bytes=128,
            bits=raw[7],
            file_bytes=len(raw),
            expanded_bytes=sum(w.nbytes for w in self.weights),
        )
        self.reset()

    def reset(self):
        self.h = np.zeros((1, 32), np.float32)

    def save(self):
        return bytes.fromhex(self.sha256) + self.h.astype("<f4").tobytes()

    def restore(self, data: bytes):
        if len(data) != 160 or data[:32].hex() != self.sha256:
            raise ValueError("incompatible state")
        h = np.frombuffer(data, "<f4", 32, 32)
        if not (np.abs(h) <= 1).all():
            raise ValueError("invalid recurrent state")
        self.h = h[None].copy()

    def predict(self, observation):
        x = np.asarray(observation, np.float32)
        if x.shape != (37,) or not ((x >= 0) & (x <= 1)).all():
            raise ValueError("expected 37 values in [0,1]")
        scores, self.h = step(self.weights, x[None], self.h)
        prob = np.exp(scores[0] - scores.max())
        return int(scores.argmax()), scores[0], prob / prob.sum()
