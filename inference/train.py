"""Train the fixed 15 -> 16 -> 10 demo on ten 3x5 glyphs. NumPy is build-only."""
from pathlib import Path
import json

GLYPHS = [
    '111101101101111', '010110010010111', '111001111100111',
    '111001111001111', '101101111001001', '111100111001111',
    '111100111101111', '111001001001001', '111101111101111',
    '111101111001111',
]

if __name__ == '__main__':
    import numpy as np
    x = np.array([list(g) for g in GLYPHS], dtype=float)
    x = np.c_[x, np.ones(10)]
    rng = np.random.default_rng(49)
    a = rng.normal(0, .3, (16,16))
    b = rng.normal(0, .3, (16,10))
    for _ in range(1800):
        hidden = np.maximum(0, x @ a)
        scores = hidden @ b
        p = np.exp(scores - scores.max(axis=1, keepdims=True))
        delta = p / p.sum(axis=1, keepdims=True) - np.eye(10)
        a -= .05 * x.T @ ((delta @ b.T) * (hidden > 0))
        b -= .05 * hidden.T @ delta
    a,b = [np.rint(w * 32).astype(int) for w in (a,b)]
    assert max(abs(a).max(), abs(b).max()) <= 127
    assert np.array_equal((np.maximum(0,x @ a) @ b).argmax(1), np.arange(10))
    Path(__file__).with_name('weights.json').write_text(json.dumps([a.T.tolist(), b.T.tolist()])+'\n')
