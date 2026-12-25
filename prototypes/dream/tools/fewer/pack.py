import numpy as np, zlib, zopfli.gzip
from quant import whole, real, step_of, SIZES, W, H
BAND = 64; CELL = 64; ACROSS, DOWN = W//CELL+1, H//CELL+1; NAMES_ = ('size', 'gap', 'gap2', 'gap3', 'gap4', 'angle', 'half', 'bend', 'tone', 'red', 'blue', 'near')
def place(Q, spec):
    s = step_of(Q[:, 0], spec['pos']); cols = (W/s).astype(np.int64)+1; x, y = Q[:, 1].astype(np.int64), Q[:, 2].astype(np.int64); return ((y//BAND)*cols+x)*BAND+y % BAND
def order(P, spec): Q = whole(P, spec); return np.lexsort((place(Q, spec), -Q[:, 0]))
def cell_of(Q, spec): s = step_of(Q[:, 0], spec['pos']); return (Q[:, 2]*s//CELL).astype(int)*ACROSS+(Q[:, 1]*s//CELL).astype(int)
def depth_map(Q, spec):
    c = cell_of(Q, spec); m = np.full(ACROSS*DOWN, -1)
    for i in np.unique(c): v = np.bincount(Q[c == i, 9], minlength=spec['near']); near = np.convolve(v, np.ones(5), 'same'); k = near.argmax(); lo = max(k-2, 0); m[i] = lo+v[lo:k+3].argmax()
    last = np.bincount(Q[:, 9]).argmax()
    for i in range(len(m)): last = m[i] = m[i] if m[i] >= 0 else last
    return m
def settle(P, spec, tol=.015, paint=True):
    Q = whole(P, spec, paint); near = depth_map(Q, spec)[cell_of(Q, spec)]; k = spec['near']-1; d = np.where(np.abs(Q[:, 9]-near) <= tol/1.1*k, near, Q[:, 9]); P = P.copy(); P[:, 9] = d*1.1/k; return P
def planes(layers, spec):
    out = [[] for _ in NAMES_]; maps = []
    for Q, paint in layers:
        code = place(Q, spec); c = Q[:, 0]; gap = np.diff(code, prepend=0); first = np.r_[True, c[1:] != c[:-1]]; gap[first] = code[first]; m = depth_map(Q, spec); maps.append(m)
        for k, v in enumerate([c, *[gap >> s & 255 for s in (0, 8, 16, 24)], Q[:, 3], Q[:, 4], Q[:, 5] % 256, Q[:, 6], Q[:, 7] % 256, Q[:, 8] % 256, (Q[:, 9]-m[cell_of(Q, spec)]) % 256]): out[k].append(v)
    return [np.concatenate(maps).astype('u1')]+[np.concatenate(p).astype('u1') for p in out]
def size(b): return len(zlib.compress(b.tobytes(), 9))
def price(P, spec, paint=True):
    p = planes([(whole(P, spec, paint), paint)], spec); return len(zlib.compress(b''.join(q.tobytes() for q in p), 9)), dict(zip(('map',)+NAMES_, [round(size(q)*8/len(P), 2) for q in p]))
def write(path, layers, spec):
    L = [(whole(P, spec, k in (0, 3)), k in (0, 3)) for k, P in enumerate(layers)]; data = np.array([len(P) for P in layers], '<u4').tobytes()+b''.join(p.tobytes() for p in planes(L, spec)); z = zopfli.gzip.compress(data, numiterations=60, blocksplittingmax=60); open(path, 'wb').write(z); return len(z)
