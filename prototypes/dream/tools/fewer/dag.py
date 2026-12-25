import numpy as np, math, numba as nb
from quant import whole, SPEC, W, H
import pack
@nb.njit(cache=True)
def assign(P, key, allow, most):
    D = 3.; GW, GH = int(2700/D), int(2050/D); M = np.full((GH, GW), -1, np.int64); n = len(P); out = np.zeros(n, np.int64); BIG = 1 << 40; buf = np.empty(400000, np.int64); py_ = np.empty(400000, np.int64); px_ = np.empty(400000, np.int64)
    for i in range(n):
        x, y, a, h, br, r = P[i, 0]+60, P[i, 1]+60, P[i, 2], P[i, 3], P[i, 4], P[i, 5]; ca, sa = math.cos(a), math.sin(a); b = br*h; R = r*.8; ex = abs(ca)*h+abs(sa)*(R+abs(b))+D; ey = abs(sa)*h+abs(ca)*(R+abs(b))+D; k = 0
        for Y in range(max(int((y-ey)/D), 0), min(int((y+ey)/D)+1, GH-1)+1):
            for X in range(max(int((x-ex)/D), 0), min(int((x+ex)/D)+1, GW-1)+1):
                dx, dy = (X+.5)*D-x, (Y+.5)*D-y; u = (dx*ca+dy*sa)/h
                if abs(u) > .95 or abs(dy*ca-dx*sa+b*u*u) > max(R*(1-u*u)*(1+.6*u*u), D*.5): continue
                buf[k] = M[Y, X]; py_[k] = Y; px_[k] = X; k += 1
        if k:
            s = np.sort(buf[:k]); top = s[min(int(k*(1-allow)), k-1)]; p = 0 if top < 0 else top//BIG+(1 if top % BIG > key[i] else 0)
        else: p = 0
        p = min(p, most-1); out[i] = p; v = p*BIG+key[i]
        for j in range(k): M[py_[j], px_[j]] = max(M[py_[j], px_[j]], v)
    return out
def passes(P, spec, allow=.15, most=255):
    o = pack.order(P, spec); key = np.empty(len(P), np.int64); key[o] = np.arange(len(P)); return assign(P.astype(np.float64), key, allow, most)
def arrange(P, spec, allow=.15, most=255):
    p = passes(P, spec, allow, most); Q = whole(P, spec); return np.lexsort((pack.place(Q, spec), -Q[:, 0], p)), p
