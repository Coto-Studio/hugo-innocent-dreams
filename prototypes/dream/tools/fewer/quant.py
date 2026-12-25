import numpy as np, math, numba as nb
from common import W, H
SIZES = 64; WARM, COOL = 1.06, .91; SPEC = dict(pos=.0625, angle=180, half=64, bend=41, tone=96, tint=64, near=128, fade=31)
radius_of = lambda c: .9*(80/.9)**(c/(SIZES-1))
def step_of(c, k): return 2.**np.clip(np.round(np.log2(radius_of(c)*k)), -1, 3)
def whole(P, spec, paint=True):
    c = np.clip(np.round(np.log(np.maximum(P[:, 5], .9)/.9)/math.log(80/.9)*(SIZES-1)), 0, SIZES-1).astype(int); s = step_of(c, spec['pos'])
    x = np.clip(np.round(P[:, 0]/s), 0, W/s).astype(int); y = np.clip(np.round(P[:, 1]/s), 0, H/s).astype(int); B = spec['bend']//2; T = spec['tone']-1; K = spec['tint']-1
    g = np.clip(np.round(P[:, 7]*T), 0, T).astype(int); r, b = [np.clip(np.round((P[:, k]-g/T*lean)*K), -K, K).astype(int) if paint else g*0 for k, lean in ((6, WARM), (8, COOL))]
    return np.column_stack([c, x, y, np.round(P[:, 2]/math.pi*spec['angle']).astype(int) % spec['angle'], np.clip(np.round(np.log(P[:, 3]/2)/math.log(210)*(spec['half']-1)), 0, spec['half']-1).astype(int), np.clip(np.round(P[:, 4]/.6*B), -B, B).astype(int), g, r, b, np.clip(np.round(P[:, 9]/1.1*(spec['near']-1)), 0, spec['near']-1).astype(int), np.clip(np.round(P[:, 10]/.5*(spec['fade']//2)), -(spec['fade']//2), spec['fade']//2).astype(int) if P.shape[1] == 11 else g*0])
def real(Q, spec, paint=True):
    c = Q[:, 0]; s = step_of(c, spec['pos']); g = Q[:, 6]/(spec['tone']-1); K = spec['tint']-1; col = np.column_stack([g*WARM+Q[:, 7]/K, g, g*COOL+Q[:, 8]/K]).clip(0, 1) if paint else np.repeat(g[:, None], 3, 1)
    return np.column_stack([Q[:, 1]*s, Q[:, 2]*s, Q[:, 3]*math.pi/spec['angle'], 2*210**(Q[:, 4]/(spec['half']-1)), Q[:, 5]/(spec['bend']//2)*.6, radius_of(c), col, Q[:, 9]*1.1/(spec['near']-1), Q[:, 10]/(spec['fade']//2)*.5]).astype(np.float32)
def spread(v):
    v = v.astype(np.int64); out = np.zeros_like(v)
    for i in range(13): out |= (v >> i & 1) << 2*i
    return out
def order(P, spec): Q = whole(P, spec); return np.lexsort((spread(Q[:, 1]) | spread(Q[:, 2]) << 1, -Q[:, 0]))
def snapper(spec, paint=True): return lambda P: real(whole(P, spec, paint), spec, paint)
@nb.njit(cache=True)
def tree(m, ctx, sym, bits):
    cost = 0.; node = 1
    for i in range(bits-1, -1, -1):
        b = sym >> i & 1; a = m[ctx, node]; p = (a[0]+a[1])*.5; cost -= math.log2(p if b else 1-p); n = a[2]; r = max(1/(n+1.6), .02); q = max(1/(n+1.6), .006); a[0] += (b-a[0])*r; a[1] += (b-a[1])*q; a[2] = n+1; a[0] = min(max(a[0], .002), .998); a[1] = min(max(a[1], .002), .998); node = node*2+b
    return cost
@nb.njit(cache=True)
def positions(x, y, c, bits):
    m = np.full((200, 256, 3), .5); m[:, :, 2] = 0; cost = 0.; n = len(x); i = 0
    code = np.zeros(n, np.int64)
    for j in range(n):
        v = 0
        for b in range(bits): v |= ((x[j] >> b & 1) << 2*b) | ((y[j] >> b & 1) << 2*b+1)
        code[j] = v
    while i < n:
        e = i
        while e < n and c[e] == c[i]: e += 1
        stack = [(i, e, 2*bits-1)]
        while stack:
            a, z, lv = stack.pop(); k = z-a
            if k == 0 or lv < 0: continue
            if k == 1: cost += lv+1; continue
            s = a
            while s < z and not (code[s] >> lv & 1): s += 1
            left = s-a
            if k <= 12: nb_ = 1 if k < 2 else 2 if k < 4 else 3 if k < 8 else 4; cost += tree(m, k*8+min(lv//3, 7), left, nb_)
            else:
                sd = math.sqrt(k)/2; z0 = (left-k/2)/sd; cost += min(math.log2(sd*2.5066)+z0*z0*.72+.4, math.log2(k+1)+.5)
            stack.append((a, s, lv-1)); stack.append((s, z, lv-1))
        i = e
    return cost
@nb.njit(cache=True)
def looks(Q, px, py, h, ang, spec, paint):
    NA, NH, NB, NT, NK, NN = spec; GW, GH = 162, 121; last = np.zeros((GH, GW, 5), np.int64); last[:, :, 1] = NT//3; ms = [np.full((64, 256, 3), .5) for _ in range(7)]
    for m in ms: m[:, :, 2] = 0
    cost = np.zeros(7); bitsA = int(math.ceil(math.log2(NA))); bitsH = int(math.ceil(math.log2(NH))); bitsB = int(math.ceil(math.log2(NB))); bitsT = int(math.ceil(math.log2(NT))); bitsN = int(math.ceil(math.log2(NN)))
    pt = pr = pb = 0
    for i in range(len(Q)):
        c, _, _, a, hh, b, g, r, bl, n = Q[i]; X = min(max(int(px[i]/16), 0), GW-1); Y = min(max(int(py[i]/16), 0), GH-1); q = last[Y, X]; sz = c//4
        cost[0] += tree(ms[0], sz+8*min(pt//3, 3), (g-q[1]) % NT, bitsT); pt = abs(g-q[1])
        if paint:
            cost[1] += tree(ms[1], min(pr, 7), (r-q[2]) % 64, 6); cost[2] += tree(ms[2], min(pb, 7), (bl-q[3]) % 64, 6); pr = abs(r-q[2]); pb = abs(bl-q[3])
        cost[3] += tree(ms[3], sz+8*(q[0] > 0), (a-q[0]) % NA, bitsA); cost[4] += tree(ms[4], c, hh, bitsH); cost[5] += tree(ms[5], sz*8+min(hh//6, 7), b+NB//2, bitsB); cost[6] += tree(ms[6], min(sz, 7), (n-q[4]) % NN, bitsN)
        ca, sa = math.cos(ang[i]), math.sin(ang[i])
        for t in (-.6, -.3, 0., .3, .6):
            X = int((px[i]+ca*h[i]*t)/16); Y = int((py[i]+sa*h[i]*t)/16)
            if 0 <= X < GW and 0 <= Y < GH: q = last[Y, X]; q[0] = a; q[1] = g; q[2] = r; q[3] = bl; q[4] = n
    return cost
def price(P, spec, paint=True):
    P = P[order(P, spec)]; Q = whole(P, spec, paint).astype(np.int64); R = real(Q, spec, paint); pos = positions(Q[:, 1], Q[:, 2], Q[:, 0], 13); rest = looks(Q, R[:, 0], R[:, 1], R[:, 3], R[:, 2], tuple(spec[k] for k in ('angle', 'half', 'bend', 'tone', 'tint', 'near')), paint)
    return (pos+rest.sum())/8, dict(zip(('pos+size', 'tone', 'red', 'blue', 'angle', 'half', 'bend', 'near'), np.round(np.r_[pos, rest]/len(P), 2).tolist()))
