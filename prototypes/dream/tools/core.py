import cv2, numpy as np, sys, time, math
from numba import njit, prange, set_num_threads

S = sys.argv[1]; TAU = float(sys.argv[2]); OUT = sys.argv[3]; STAGE = sys.argv[4]; set_num_threads(int(sys.argv[5]))
z = np.load(S + '/work/scene.npz'); room_t, man_ref, man = z['room'], z['man_ref'], z['man']
H, W = room_t.shape; k = W/1600
RMIN, RMAX, LMIN, LMAX = .9, 80., 2., 420.
def flow(img, sg, si):
    g = cv2.GaussianBlur(img, (0,0), sg)
    gx = cv2.Sobel(g, cv2.CV_32F, 1, 0, scale=.125); gy = cv2.Sobel(g, cv2.CV_32F, 0, 1, scale=.125)
    a, b, c = [cv2.GaussianBlur(v, (0,0), si) for v in (gx*gx, gx*gy, gy*gy)]
    for s2, w in ((si*3, .05), (si*8, .01)):
        a += w*cv2.GaussianBlur(gx*gx,(0,0),s2); b += w*cv2.GaussianBlur(gx*gy,(0,0),s2); c += w*cv2.GaussianBlur(gy*gy,(0,0),s2)
    return (.5*np.arctan2(2*b, a-c) + np.pi/2).astype(np.float32)

@njit(cache=True, fastmath=True, inline='always')
def quant(p):
    p[0] = round(p[0]*16)/16; p[1] = round(p[1]*16)/16
    a = p[2] % math.pi; p[2] = (int(round(a/math.pi*256)) % 256)*math.pi/256
    p[3] = LMIN*(LMAX/LMIN)**(round(255*min(1., max(0., math.log(p[3]/LMIN)/math.log(LMAX/LMIN))))/255)
    p[4] = round(min(1., max(-1., p[4]/.6))*127)/127*.6
    p[5] = RMIN*(RMAX/RMIN)**(round(255*min(1., max(0., math.log(p[5]/RMIN)/math.log(RMAX/RMIN))))/255)

@njit(cache=True, fastmath=True, inline='always')
def opac(r): return 1. if r > 24 else (.62 + .38*r/24)

@njit(cache=True, fastmath=True)
def walk(p, C, T, WT, screen, mode, s):
    H, W = C.shape
    m0, m1, a, h, br, r = p[0], p[1], p[2], p[3], p[4], p[5]
    ca, sa = math.cos(a), math.sin(a); b = br*h; op = opac(r)
    ex = abs(ca)*h + abs(sa)*(abs(b)+r) + r + 1; ey = abs(sa)*h + abs(ca)*(abs(b)+r) + r + 1
    x0, x1 = max(0, int(m0-ex)), min(W-1, int(m0+ex)+1); y0, y1 = max(0, int(m1-ey)), min(H-1, int(m1+ey)+1)
    n0 = 0.; n1 = 0.; e0 = 0.; e1 = 0.; ih = 1/h
    for y in range(y0, y1+1):
        dy = y+.5-m1
        xa, xb = float(x0), float(x1)
        if abs(ca) > 1e-6:
            l1 = (-h-dy*sa)/ca; l2 = (h-dy*sa)/ca
            xa = max(xa, min(l1,l2)+m0-1.); xb = min(xb, max(l1,l2)+m0+1.)
        elif abs(dy) > h: continue
        lo = -r-max(b,0.); hi = r-min(b,0.)
        if abs(sa) > 1e-6:
            l1 = (dy*ca-lo)/sa; l2 = (dy*ca-hi)/sa
            xa = max(xa, min(l1,l2)+m0-1.); xb = min(xb, max(l1,l2)+m0+1.)
        elif dy*ca < lo or dy*ca > hi: continue
        for x in range(int(xa), int(xb)+1):
            dx = x+.5-m0
            u = (dx*ca+dy*sa)*ih
            if u <= -1 or u >= 1: continue
            v = -dx*sa+dy*ca + b*u*u
            sl = 2*b*u*ih
            u2 = u*u
            rr = r*(1-u2)*(1+.6*u2)
            d = abs(v)/math.sqrt(1+sl*sl)
            if d >= rr: continue
            q = (rr-d)/(.7*r)
            if q > 1: q = 1.
            al = op*q*q*(3-2*q)
            c = C[y, x]
            if mode == 0:
                w = WT[y, x]; t = T[y, x]
                if t < -.5: continue
                if screen: g = al*(1-c); n0 += w*g*(t-c); n1 += w*g*g
                else: n0 += w*al*(t-c*(1-al)); n1 += w*al*al
            elif mode == 1:
                w = WT[y, x]; t = T[y, x]
                c2 = c+al*s*(1-c) if screen else c+al*(s-c)
                e0 += w*(c-t)**2; e1 += w*(c2-t)**2*(3.5 if screen and c2 > t else 1.)
            else:
                C[y, x] = c+al*s*(1-c) if screen else c+al*(s-c)
    if mode == 0: return n0/n1 if n1 > 1e-9 else -1.
    return e0-e1

@njit(cache=True, fastmath=True)
def score(p, C, T, WT, screen):
    s = walk(p, C, T, WT, screen, 0, 0.)
    if s < 0: s = 0.
    if s > 1: s = 1.
    s = round(s*255)/255
    return walk(p, C, T, WT, screen, 1, s), s

@njit(cache=True, fastmath=True)
def trace(F, x, y, a0, h):
    H, W = F.shape; st = 2.; n = max(1, int(h/st)); ends = np.zeros(4)
    for sgn in (0, 1):
        a = a0 + math.pi*sgn; px, py = x, y
        for i in range(n):
            ix, iy = int(px), int(py)
            if ix < 0 or iy < 0 or ix >= W or iy >= H: break
            f = F[iy, ix]
            if math.cos(f-a) < 0: f += math.pi
            a = math.atan2(math.sin(a)*.4+math.sin(f)*.6, math.cos(a)*.4+math.cos(f)*.6)
            px += st*math.cos(a); py += st*math.sin(a)
        ends[sgn*2] = px; ends[sgn*2+1] = py
    return ends

@njit(cache=True, fastmath=True)
def tile(C, T, WT, E, F, seedmask, r0, lens, cell, tau, screen, hill, seed, X0, Y0, X1, Y1, out):
    np.random.seed(seed); nout = 0; hmax = lens[0]*1.15; rmax = r0*1.6
    H, W = C.shape
    gx, gy = int((X1-X0)/cell)+1, int((Y1-Y0)/cell)+1
    order = np.random.permutation(gx*gy); p = np.zeros(6); best = np.zeros(6); bs = 0.
    for o in order:
        cx, cy = X0+(o % gx)*cell, Y0+(o//gx)*cell
        ix, iy = min(W-1, int(cx+cell/2)), min(H-1, int(cy+cell/2))
        if E[iy, ix]*4*r0*lens[0] < tau: continue
        be = 0.; sx = sy = -1
        for t in range(8):
            x = int(cx+np.random.random()*cell); y = int(cy+np.random.random()*cell)
            if x < X0 or y < Y0 or x >= X1 or y >= Y1 or seedmask[y, x] < .5: continue
            if screen and T[y, x] < C[y, x]: continue
            e = WT[y, x]*(C[y, x]-T[y, x])**2
            if e > be: be = e; sx = x; sy = y
        if sx < 0: continue
        bg = 0.
        for hl in lens:
            en = trace(F, sx+.5, sy+.5, F[sy, sx], hl)
            hx, hy = (en[0]-en[2])/2, (en[1]-en[3])/2; h = math.sqrt(hx*hx+hy*hy)
            if h < LMIN: continue
            mx, my = (en[0]+en[2])/2, (en[1]+en[3])/2
            a = math.atan2(hy, hx)
            bend = -((mx-sx-.5)*-hy/h + (my-sy-.5)*hx/h)
            sgn = 1.
            if a < 0: a += math.pi; sgn = -1.
            if a >= math.pi: a -= math.pi; sgn = -1.
            p[0] = sx+.5; p[1] = sy+.5; p[2] = a; p[3] = h; p[4] = sgn*bend/h; p[5] = r0
            quant(p)
            if p[4] > .55 or p[4] < -.55: continue
            g, s = score(p, C, T, WT, screen)
            if g > bg: bg = g; best[:] = p; bs = s
        if bg <= tau*.3: continue
        for i in range(hill):
            q = 1.-.6*i/hill
            p[0] = best[0]+np.random.normal()*r0*.7*q; p[1] = best[1]+np.random.normal()*r0*.7*q
            p[2] = best[2]+np.random.normal()*.14*q; p[3] = min(hmax, max(LMIN, best[3]*math.exp(np.random.normal()*.3*q)))
            p[4] = best[4]+np.random.normal()*.08*q; p[5] = min(rmax, max(RMIN, best[5]*math.exp(np.random.normal()*.25*q)))
            quant(p)
            if p[0] < X0 or p[1] < Y0 or p[0] >= X1 or p[1] >= Y1: continue
            g, s = score(p, C, T, WT, screen)
            if g > bg: bg = g; best[:] = p; bs = s
        if bg > tau and nout < out.shape[0]:
            walk(best, C, T, WT, screen, 2, bs)
            out[nout, :6] = best; out[nout, 6] = bs; nout += 1
    return nout

@njit(cache=True, fastmath=True, parallel=True)
def level(C, T, WT, E, F, seedmask, r0, lens, cell, tau, screen, hill, seed, ts, ox, oy, buf, cnt):
    H, W = C.shape; tx, ty = W//ts+2, H//ts+2
    for col in range(4):
        for i in prange(tx*ty):
            a, b = i % tx, i//tx
            cnt[col, i] = 0
            if (a & 1)+2*(b & 1) != col: continue
            X0, Y0 = max(0, a*ts-ox), max(0, b*ts-oy); X1, Y1 = min(W, (a+1)*ts-ox), min(H, (b+1)*ts-oy)
            if X1 <= X0 or Y1 <= Y0: continue
            cnt[col, i] = tile(C, T, WT, E, F, seedmask, r0, lens, cell, tau, screen, hill, seed*7919+i, X0, Y0, X1, Y1, buf[i])

def paint(C, T, WT, mask, plan, tau, screen, seed):
    outs = []; n = 0; rng = np.random.default_rng(seed); t0 = time.time()
    for i, (r, lens, passes, hill) in enumerate(plan):
        F = flow(T, max(1., r*.35), max(2.5, r*1.1))
        reach = lens[0]*1.15*1.2 + r*1.6*2 + 4; ts = int(max(160, 2*reach+8)); cell = max(3., r*1.5)
        nt = (W//ts+2)*(H//ts+2); per = int((ts/cell+1)**2)+4
        buf = np.zeros((nt, per, 7)); cnt = np.zeros((4, nt), np.int64)
        for j in range(passes):
            E = cv2.blur(WT*(C-T)**2*mask, (int(cell*2)|1, int(cell*2)|1))
            level(C, T, WT, E, F, mask, r, np.array(lens, float), cell, tau*(1 if r < 20 else .5), screen, hill, seed+i*31+j, ts, int(rng.integers(0, ts)), int(rng.integers(0, ts)), buf, cnt)
            for c in range(4):
                for t in np.nonzero(cnt[c])[0]: outs.append(buf[t, :cnt[c, t]].copy()); n += cnt[c, t]
        print(f'  r={r:<5} n={n} {time.time()-t0:.1f}s', flush=True)
    return np.concatenate(outs)

