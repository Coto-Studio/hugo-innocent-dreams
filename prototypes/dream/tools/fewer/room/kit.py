import cv2, numpy as np, sys, math
from numba import njit, prange
C, S = sys.argv[1:3]; R = C+'/room'
K = 1.6; W, H0, H = 2560, 1664, 1904; rng = np.random.default_rng(7)
pad = lambda a, v=0.: np.concatenate([a, np.full((H-H0,)+a.shape[1:], v, np.float32)]) if v is not None else np.concatenate([a, a[-1:].repeat(H-H0, 0)])
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)/K
B = lambda a, s: cv2.GaussianBlur(np.asarray(a, np.float32), (0, 0), s)
step = lambda v, a, b: np.clip((v-a)/(b-a), 0, 1)**2*(3-2*np.clip((v-a)/(b-a), 0, 1))
def mask(pts, soft=1.):
    m = np.zeros((H, W), np.uint8); cv2.fillPoly(m, [np.round(np.array(pts, np.float32)*K*16).astype(np.int32)], 255, cv2.LINE_AA, 4)
    return B(m/255., soft)
def curve(pts, n=160):
    p = np.array(pts, np.float32); t = np.linspace(0, len(p)-1, n); i = np.clip(t.astype(int), 0, len(p)-2); f = (t-i)[:, None]; g = lambda j: p[np.clip(j, 0, len(p)-1)]
    return .5*(2*g(i)+(g(i+1)-g(i-1))*f+(2*g(i-1)-5*g(i)+4*g(i+1)-g(i+2))*f**2+(3*g(i)-g(i-1)-3*g(i+1)+g(i+2))*f**3)
def ink(P, pts, width, tone=.05, alpha=.85, passes=3, smooth=True, wob=1.2):
    c = curve(pts) if smooth else np.array(pts, np.float32)
    if not smooth: c = np.concatenate([np.linspace(a, b, 40) for a, b in zip(c[:-1], c[1:])])
    m = np.zeros((H, W), np.uint8)
    for _ in range(passes):
        q = c+np.stack([np.convolve(rng.normal(0, 1, len(c)+14), np.ones(15)/15, 'valid')*wob*2.2 for _ in range(2)], 1); u = np.linspace(0, 1, len(c))
        ww = width*(.55+.45*np.sin(u*math.pi*rng.uniform(.8, 1.4)+rng.uniform(0, .6)))
        for a, b, w in zip(q[:-1], q[1:], ww): cv2.line(m, tuple(int(v) for v in a*K*16), tuple(int(v) for v in b*K*16), 255, max(1, int(round(w*K/passes**.5))), cv2.LINE_AA, 4)
    a = B(m/255., .8)*alpha
    return P*(1-a)+tone*a
def lay_on(P, m, v): return P*(1-m)+v*m
def save(name, a, w=1600):
    a = np.clip(a, 0, 1); cv2.imwrite(f'{R}/shots/{name}.png', cv2.resize((a*255).astype(np.uint8), (w, int(a.shape[0]*w/a.shape[1])), interpolation=cv2.INTER_AREA))
