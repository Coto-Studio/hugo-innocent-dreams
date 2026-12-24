import numpy as np, numba as nb, math
@nb.njit(cache=True)
def soft(px, py, ca, sa, h, bd, r):
    p, q = px*ca+py*sa, -px*sa+py*ca; u = p/h; u2 = u*u
    if u2 >= 1: return 0.
    slope = 2*bd*u/h; dist = abs(q+bd*u2)/math.sqrt(1+slope*slope); width = r*(1-u2)*(1+.6*u2); fe = max(.7*r, .8); e = min(max((width-dist+.5*(fe-.7*r))/fe, 0.), 1.)
    return e*e*(3-2*e)*(1. if r > 24 else .62+.38*r/24)
@nb.njit(cache=True)
def worth(x, y, a, h, bd, r, rgb, W, H, kind, under):
    n = len(x); left = np.ones((H, W), np.float32); seen = np.zeros(n); gain = np.zeros(n); area = np.zeros(n)
    for way in range(2):
        for j in range(n):
            i = n-1-j if way == 0 else j; ca, sa = math.cos(a[i]), math.sin(a[i]); reach = h[i]+r[i]*1.4+abs(bd[i])+1; rr = r[i]*1.4+abs(bd[i])+1
            ex, ey = abs(ca)*h[i]+rr, abs(sa)*h[i]+rr
            for v in range(max(0, int(y[i]-ey)), min(H, int(y[i]+ey)+2)):
                for u in range(max(0, int(x[i]-ex)), min(W, int(x[i]+ex)+2)):
                    al = soft(u-x[i], v-y[i], ca, sa, h[i], bd[i], r[i])
                    if al < .004: continue
                    if way == 0:
                        seen[i] += al*left[v, u]; area[i] += al
                        if kind == 0: left[v, u] *= 1-al
                        else: left[v, u] *= 1-al*rgb[i, 0]
                    else:
                        d = 0.
                        for c in range(3):
                            t = under[v, u, c]; d += abs(rgb[i, c]-t) if kind == 0 else rgb[i, c]*(1-t); under[v, u, c] = t+al*((rgb[i, c]-t) if kind == 0 else rgb[i, c]*(1-t))
                        gain[i] += al*d/3
    return seen, gain/np.maximum(area, 1e-3), area, under
