import numpy as np, time, math
from common import *; from eng import *
VIEWS = [(0, 0, 0), (.1, 0, 0), (.045, .7, -.5), (.045, -.7, .5)]
ALPHA = dict(room=0., shadow=1., ghost=0., man=.5)
CW = {n: np.array([.6, 1, .5, ALPHA[n]], np.float32) if n != 'shadow' else np.array([0, 0, 0, 1], np.float32) for n in NAMES}
LO = np.array([-60, -60, -1e9, 2, -.6, .9, 0, 0, 0], np.float32); HI = np.array([W+60, H+60, 1e9, 420, .6, 80, 1, 1, 1], np.float32)
class Layer:
    def __init__(s, name, ref, weight=None, views=VIEWS):
        s.name, s.kind, s.views, s.cw = name, KIND[name], views, CW[name]
        s.targets = [call(ref, ref[:, 9], s.kind, v) for v in views]; s.weight = np.ones((H, W), np.float32) if weight is None else F(weight)
        s.scale = 1/float(s.weight.mean()*W*H*(s.cw.sum()))
    def grad(s, P, v, mode=1): return call(P, P[:, 9], s.kind, s.views[v], target=s.targets[v], weight=s.weight, cw=s.cw, mode=mode)
    def psnr(s, P): return [round(-10*math.log10(s.grad(P, v)[0]*s.scale+1e-12), 2) for v in range(len(s.views))]
class Adam:
    LR = np.array([.12, .12, .012, .02, .008, .015, .004, .004, .004, 0, .004], np.float32); fade = False
    def __init__(s, n): s.m = np.zeros((n, 11), np.float32); s.v = np.zeros((n, 11), np.float32); s.t = np.zeros((n, 1), np.float32)
    def keep(s, k): s.m, s.v, s.t = s.m[k], s.v[k], s.t[k]
    def add(s, n): s.m = np.concatenate([s.m, np.zeros((n, 11), np.float32)]); s.v = np.concatenate([s.v, np.zeros((n, 11), np.float32)]); s.t = np.concatenate([s.t, np.zeros((n, 1), np.float32)])
    def step(s, P, g, lr):
        g = g.copy(); g[:, 3] *= P[:, 3]; g[:, 5] *= P[:, 5]; s.t += 1
        s.m += .1*(g-s.m); s.v += .01*(g*g-s.v)
        d = (s.m/(1-.9**s.t))/(np.sqrt(s.v/(1-.99**s.t))+1e-9)*s.LR*lr
        size = np.sqrt(np.clip(P[:, 5:6], 1, 40)/3); d[:, :2] *= size; d[:, 2] *= np.clip(12/P[:, 3], .15, 1.5)
        P[:, [0, 1, 2, 4, 6, 7, 8]] -= d[:, [0, 1, 2, 4, 6, 7, 8]]; P[:, 3] *= np.exp(-d[:, 3]); P[:, 5] *= np.exp(-d[:, 5])
        np.clip(P[:, :9], LO, HI, out=P[:, :9])
        if s.fade: P[:, 10] = np.clip(P[:, 10]-d[:, 10], -.5, .5)
def refine(L, P, ad, steps, lr0=1., lr1=1., rng=None):
    for i in range(steps):
        v = 0 if i % 2 == 0 else 1+(i//2) % (len(L.views)-1) if len(L.views) > 1 else 0
        ad.step(P, L.grad(P, v)[1], lr0+(lr1-lr0)*i/max(1, steps-1))
    return P
def worthless(L, P): return np.max([L.grad(P, v, 2)[1][:, 0] for v in range(len(L.views))], 0)
def prune(L, P, ad, to, frac, steps, log=None, lr=1.):
    while len(P) > to:
        k = min(max(1, int(len(P)*frac)), len(P)-to); w = worthless(L, P); keep = np.ones(len(P), bool); keep[np.argpartition(w, k)[:k]] = False
        P = P[keep].copy(); ad.keep(keep); refine(L, P, ad, steps, lr, lr)
        if log: log(P)
    return P
