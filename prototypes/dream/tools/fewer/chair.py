import cv2, numpy as np, sys, math
from numba import njit, prange
S = sys.argv[1]; K = 1.6; W, H0, H = 2560, 1664, 1904
rng = np.random.default_rng(7)
lay = np.load(S + '/work/layers.npz'); L0 = lay['L']; old = lay['plate']; man0 = np.load(S + '/work/man.npy')
pad = lambda a, v=0.: np.concatenate([a, np.full((H-H0, W), v, np.float32)]) if v is not None else np.concatenate([a, a[-1:].repeat(H-H0, 0)])
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)/K
B = lambda a, s: cv2.GaussianBlur(a.astype(np.float32), (0, 0), s)
step = lambda v, a, b: np.clip((v-a)/(b-a), 0, 1)**2*(3-2*np.clip((v-a)/(b-a), 0, 1))

@njit(parallel=True, fastmath=True, cache=True)
def lic(N, A, n):
    H, W = N.shape; out = np.zeros((H, W), np.float32)
    for y in prange(H):
        for x in range(W):
            s = N[y, x]; c = 1.
            for sg in (0., math.pi):
                px, py, a = x+.5, y+.5, A[y, x]+sg
                for i in range(n):
                    px += math.cos(a)*1.5; py += math.sin(a)*1.5
                    ix, iy = int(px), int(py)
                    if ix < 0 or iy < 0 or ix >= W or iy >= H: break
                    f = A[iy, ix]
                    if math.cos(f-a) < 0: f += math.pi
                    a = f; w = 1-i/n; s += N[iy, ix]*w; c += w
            out[y, x] = s/c
    return out
def flow(base, vort):
    vx, vy = np.cos(base), np.sin(base)
    for cx, cy, r, turn, inward in vort:
        dx, dy = xx-cx, yy-cy; d = np.sqrt(dx*dx+dy*dy)+1e-3; w = np.exp(-(d/r)**2)*2.2
        tx, ty = (-dy*turn-dx*inward)/d, (dx*turn-dy*inward)/d
        vx = vx*(1-np.clip(w, 0, 1))+tx*w; vy = vy*(1-np.clip(w, 0, 1))+ty*w
    return np.arctan2(vy, vx).astype(np.float32)
def grain(angle, n, size=1.1):
    a = lic(B(rng.standard_normal((H, W)), size), angle, n); a = a/B(a*a, 40)**.5
    sp = lic(B((rng.random((H, W)) > .9985)*1., 1.6), angle, int(n*1.6)); return a, sp/sp.std()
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
    a = B(m/255., .8)*alpha*(.86+.14*B(rng.standard_normal((H, W)), 1.2)*3).clip(0, 1)
    return P*(1-a)+tone*a
def lay_on(P, m, v): return P*(1-m)+v*m


rng = np.random.default_rng(23)
OUT = sys.argv[2]
R = np.load(OUT+'/data/behind.npz')['R'].astype(np.float32)
FOCAL, HORIZON, SHIFT, FAR, TURN, LEAN = 2222., 505., .0605, 5.11, math.radians(40), .14
DEEP = .09
def place(s, y, back=0.):
    s = np.asarray(s, np.float32); y = np.asarray(y, np.float32); near = FAR-math.sin(TURN); back = back-LEAN*np.clip(y-700, 0, None)**2/(np.clip(y-700, 0, None)+160)/480; z = FAR+s*math.sin(TURN)+back*math.cos(TURN)
    return np.stack([800+FOCAL*(SHIFT+s*math.cos(TURN)-back*math.sin(TURN))/z, HORIZON+(y-HORIZON)*near/z], -1)
def smooth(pts, n=400): return curve(pts, n)
half = [(-.985, 1500), (-.99, 1100), (-1., 900), (-1., 800), (-.985, 735), (-.942, 688), (-.872, 650), (-.769, 622), (-.62, 605), (-.48, 602), (-.36, 598), (-.2, 583), (0, 574)]
outer = smooth(half+[(-s, y) for s, y in half[::-1][1:]], 700)
arch = [(-.872, 1500), (-.868, 1000), (-.863, 830), (-.852, 760), (-.815, 712), (-.75, 678), (-.665, 657), (-.575, 650), (-.488, 657), (-.41, 678), (-.345, 712), (-.29, 765), (-.235, 835), (-.175, 915), (-.147, 990), (-.155, 1070), (-.185, 1170), (-.23, 1290), (-.27, 1500)]
left = smooth(arch, 700); right = left*np.array([-1, 1], np.float32)
def fill(p, back=0., soft=.8): return mask(place(p[:, 0], p[:, 1], back), soft)
def solid(back): return np.clip(fill(outer, back)-fill(left, back)-fill(right, back), 0, 1)
front = solid(0.); body = front.copy()
for b in np.linspace(0, DEEP, 9)[1:]: body = np.maximum(body, solid(b))
side = np.clip(body-front, 0, 1)
vg, vs = grain(flow(np.full((H, W), 1.52), []), 22)

hg, hs = grain(flow(np.full((H, W), .04)+.05*np.sin(yy/30), []), 26)
R = lay_on(R, mask([(1032, 722), (1101, 722), (1101, 828), (1026, 828)], 2), .165+hg*.04-np.clip(hs, 0, 4)*.015)
# the striped throw over the end of the sofa
sag = lambda x: 868+9*np.sin(x/31)+5*np.sin(x/13+1)
throw = mask([(470, 690), (520, 668), (600, 655), (690, 660), (716, 676), (722, 760), (727, 866)]+[(x, sag(x)) for x in range(724, 470, -6)], 1.4)
base = mask([(462, 780), (724, 780), (722, 918), (462, 938)], 1.6)
R = lay_on(R, mask([(440, 640), (730, 600), (735, 930), (440, 950)], 6)*(xx < 731), .15+vg*.03)
R = lay_on(R, base, .085+vg*.022)
folds = .60+.075*np.sin(xx/17+np.sin(yy/60)*.8)+.05*np.sin(xx/7.3+1.2+yy/140)-.13*step(yy, 760, 880)-.10*step(xx, 640, 735)
R = lay_on(R, throw, folds+vg*.026-np.clip(vs, 0, 4)*.018)
for i, x in enumerate(range(492, 724, 21)):
    bend = 5*math.sin(i*1.7); R = ink(R, [(x+bend, 668), (x+2+bend*.4, 730), (x-bend*.3, 800), (x+4, sag(x)-4)], 3.4 if i % 3 else 6.5, .27, .62, 2)
R = ink(R, [(x, sag(x)+1) for x in range(474, 726, 9)], 3.2, .06, .8, 2)
R = ink(R, [(716, 640), (722, 760), (727, 866), (723, 920)], 3.2, .05, .8, 2); R = ink(R, [(462, 938), (600, 928), (723, 918)], 4, .04, .85, 2)
R = R*(1-.30*np.exp(-np.clip(yy-931, 0, None)/16)*(yy > 929)*(xx > 440)*(xx < 735))

# the seat back
d = cv2.distanceTransform((body > .5).astype(np.uint8), cv2.DIST_L2, 5); d = B(d, 5); gx, gy = cv2.Sobel(d, cv2.CV_32F, 1, 0), cv2.Sobel(d, cv2.CV_32F, 0, 1)
gx, gy = B(gx*gx-gy*gy, 7), B(2*gx*gy, 7); along = .5*np.arctan2(gy, gx)+np.pi/2
q0, q1 = place(np.zeros(60), np.linspace(560, 1500, 60)).T; mid = np.interp(yy, q1, q0); tilt = np.interp(yy, q1[:-1], np.arctan2(np.diff(q1), np.diff(q0)))
inner = np.clip(1-np.abs(xx-mid)/np.interp(yy, [600, 700, 760, 900, 1190], [150, 175, 120, 90, 110]), 0, 1)*step(yy, 612, 690); inner = np.clip(inner*2.4, 0, 1)
fan = tilt+(xx-mid)*np.interp(yy, [600, 760, 900, 1000, 1190], [-.0032, -.0030, -.0012, .0004, .0014])*-1
cx, cy = np.cos(2*along)*(1-inner)+np.cos(2*fan)*inner, np.sin(2*along)*(1-inner)+np.sin(2*fan)*inner; along = (.5*np.arctan2(B(cy, 5), B(cx, 5))).astype(np.float32)
wg, ws = grain(along, 24, 1.2)
shade = np.exp(-((xx-470)/60)**2)*.012
soft = np.clip(1-B(body, 7), 0, 1)
R = R*(1-.42*np.clip(B(np.roll(np.roll(body, 14, 1), 10, 0), 9)-body, 0, 1))
behind = R.clip(0, 1).astype(np.float32)
R = lay_on(R, side, np.where(xx < 470, .15, .235)+wg*.035-.09*step(yy, 900, 1190))
R = lay_on(R, front, .043+wg*.013+np.clip(ws, 0, 4)*.012+shade)
def rim(p, a, b, width, tone, alpha, n=2, back=0., nudge=(0, 0)):
    q = place(p[a:b, 0], p[a:b, 1], back)+np.array(nudge, np.float32); return ink(R, q[::6], width, tone, alpha, n, wob=.5)
hit = lambda p, y: int(np.argmin(np.abs(p[:350, 1]-y)))
R = rim(outer, hit(outer, 1400), 352, 2.0, .03, .8, 2, DEEP)
R = rim(outer, hit(outer, 1300), hit(outer, 640), 2.6, .50, .75, 2, .012); R = rim(outer, hit(outer, 880), hit(outer, 655), 4.2, .80, .85, 3, .012); R = rim(outer, hit(outer, 648), 345, 1.8, .30, .6, 2, .012); R = rim(outer, 352, 600, 1.8, .22, .55, 2, .01)
for p, a, b in ((left, 330, 640), (right, 30, 330)): R = rim(p, a, b, 1.9, .34, .6, 2)
for p in (left, right): R = rim(p, 20, 680, 1.6, .02, .6, 2, DEEP)
R = rim(outer, 420, 690, 2.2, .03, .7, 2)
bead = outer.copy(); bead[:, 0] *= .962; bead[:, 1] += np.interp(np.abs(outer[:, 0]), [0, .7, 1], [17, 15, 3]); R = rim(bead, hit(bead, 1300), 700-hit(bead, 1300), 1.5, .15, .5, 2)
for s0, a, b in ((-.055, 1190, 960), (.055, 1190, 960)): R = ink(R, place([s0*1.25, s0*.75, s0*.8, s0*1.7], [1190, 1010, 900, 760]), 1.5, .15, .5, 2, wob=.5)
R = R.clip(0, 1).astype(np.float32)
np.savez(OUT+'/data/chair.npz', room=R, behind=behind, body=body.astype(np.float32), front=front.astype(np.float32), throw=np.maximum(throw, base).astype(np.float32))
sc = np.load(S+'/work/scene.npz'); comp = R*(1-sc['man'])+sc['man_ref']*sc['man']
v = lambda a: cv2.resize((a.clip(0, 1)*255).astype(np.uint8), (1280, 952), interpolation=cv2.INTER_AREA)
cv2.imwrite(OUT+'/shots/chair_room.png', v(R)); cv2.imwrite(OUT+'/shots/chair_man.png', v(comp))
