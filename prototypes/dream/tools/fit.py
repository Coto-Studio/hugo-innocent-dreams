from core import *
@njit(cache=True, fastmath=True)
def cover(p, T, E, s, screen, Cb):
    H, W = T.shape
    m0, m1, a, h, br, r = p[0], p[1], p[2], p[3], p[4], p[5]
    ca, sa = math.cos(a), math.sin(a); b = br*h; op = opac(r); ih = 1/h
    ex = abs(ca)*h + abs(sa)*(abs(b)+r) + r + 1; ey = abs(sa)*h + abs(ca)*(abs(b)+r) + r + 1
    n0 = 0.; n1 = 0.
    for y in range(max(0, int(m1-ey)), min(H-1, int(m1+ey)+1)+1):
        dy = y+.5-m1; xa, xb = max(0., m0-ex), min(W-1., m0+ex+1)
        if abs(ca) > 1e-6:
            l1 = (-h-dy*sa)/ca; l2 = (h-dy*sa)/ca; xa = max(xa, min(l1,l2)+m0-1.); xb = min(xb, max(l1,l2)+m0+1.)
        lo = -r-max(b,0.); hi = r-min(b,0.)
        if abs(sa) > 1e-6:
            l1 = (dy*ca-lo)/sa; l2 = (dy*ca-hi)/sa; xa = max(xa, min(l1,l2)+m0-1.); xb = min(xb, max(l1,l2)+m0+1.)
        for x in range(int(xa), int(xb)+1):
            dx = x+.5-m0; u = (dx*ca+dy*sa)*ih
            if u <= -1 or u >= 1: continue
            v = -dx*sa+dy*ca + b*u*u; sl = 2*b*u*ih; u2 = u*u; rr = r*(1-u2)*(1+.6*u2); d = abs(v)/math.sqrt(1+sl*sl)
            if d >= rr: continue
            q = min(1., (rr-d)/(.7*r)); al = op*q*q*(3-2*q); w = al*T[y, x]
            if screen: w *= 1-Cb[y, x]
            n0 += w*E[y, x]; n1 += w
            if not screen: T[y, x] *= 1-al
    return n0, n1
@njit(cache=True, fastmath=True)
def back(A, T, E, screen, Cb, lr, mind):
    for i in range(A.shape[0]-1, -1, -1):
        n0, n1 = cover(A[i], T, E, A[i, 6], screen, Cb)
        if n1 > mind: A[i, 6] = min(1., max(0., A[i, 6]+lr*n0/n1))
@njit(cache=True, fastmath=True)
def draw(A, C, screen):
    for i in range(A.shape[0]): walk(A[i], C, C, C, screen, 2, A[i, 6])
def refit(A, T, base, screen, only, n=10):
    for it in range(n+1):
        C = base.copy(); draw(A, C, screen)
        if it == n: break
        E = (T-C).astype(np.float32)
        if only is not None: E *= (only > .5)
        back(A, np.ones((H, W), np.float32), E, screen, base*0, (.6 if screen else 1.1)*(1 if it < 7 else .65), .5)
        if it == n-1: A[:, 6] = np.round(A[:, 6]*255)/255
    return C
