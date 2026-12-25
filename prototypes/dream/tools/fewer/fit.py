import numpy as np, math, time
from common import *; from eng import *; from measure import LUMA, G, FACEMASK
import opt; from opt import Adam, CW
WHIRLS = np.array([[440,313,360,-6.5],[680,780,260,5.5],[330,1340,360,-5.5],[2500,580,330,6],[1368,148,300,5],[2040,390,330,-5.5],[2020,1200,400,5],[1250,1450,480,-4.5],[1180,660,320,-5],[1600,850,1100,1.5]], np.float32)
TURNS = dict(room=((.5,.3,.2),(1440,420),(1900,1700),False), shadow=((1.9,.06,.1),(1900,1700),(700,9000),False), ghost=((.05,.12,.4),(2100,1640),(9000,1150),False), man=((.74,.12,.14),(1660,780),(1100,1100),True))
smooth = lambda a, b, v: (lambda t: t*t*(3-2*t))(np.clip((v-a)/(b-a), 0, 1))
golden = lambda n: (np.arange(n)*.618034 % 1).astype(np.float32)
def whirl(p, wind):
    p = p.copy()
    for x, y, reach, turn in WHIRLS:
        away = p-(x, y); near = np.exp(-(away**2).sum(1)/reach**2); t = turn*wind*near; c, s = np.cos(t), np.sin(t); k = 1-.22*near*wind
        p = np.column_stack([x+(c*away[:, 0]-s*away[:, 1])*k, y+(s*away[:, 0]+c*away[:, 1])*k])
    return p.astype(np.float32)
def life(name, P, luck, arrived=1., rise=0., closing=0., offset=0):
    w = np.log(np.maximum(P[:, 5], .9)/.9)/math.log(80/.9); out = np.ones(len(P), np.float32)
    if arrived < 1 or name == 'shadow':
        o, at, reach, inward = TURNS[name]; d = np.minimum(np.hypot((P[:, 0]-at[0])/reach[0], (P[:, 1]-at[1])/reach[1]), 1); spread = 1-.85*w if inward else 1
        turn = o[0]*(1-w)+spread*(o[1]*(1-d if inward else d)+o[2]*luck); out *= smooth(0, .24, arrived*1.24-np.minimum(turn, 2))
    if rise:
        sx = np.abs(np.cos(P[:, 2]))*P[:, 3]*.7+P[:, 5]*1.4; sy = np.abs(np.sin(P[:, 2]))*P[:, 3]*.7+P[:, 5]*1.4
        out *= smooth(0, .7, np.minimum(np.minimum((P[:, 0]-sx)/120, (W-P[:, 0]-sx)/90), (P[:, 1]-sy)/rise)+luck*.6-.35)
    if closing: out *= 1-smooth(.7, 1.1, np.hypot((P[:, 0]-1590)/(400*closing), (P[:, 1]-850)/(580*closing))+(luck-.5)*.45+(1-w)*.12)
    return np.maximum(out, 1e-4).astype(np.float32)
def swirled(P, wind):
    Q = P.copy(); a = np.column_stack([np.cos(P[:, 2]), np.sin(P[:, 2])]); n = np.column_stack([-a[:, 1], a[:, 0]]); h = P[:, 3:4]; b = P[:, 4:5]*h; rest = P[:, :2]; w = np.log(P[:, 5]/.9)/math.log(80/.9)
    mid, tail, head = whirl(rest, wind), whirl(rest-a*h-n*b, wind), whirl(rest+a*h-n*b, wind); chord = head-tail; L = np.maximum(np.hypot(*chord.T), .001); Q[:, :2] = mid; Q[:, 2] = np.arctan2(chord[:, 1], chord[:, 0])
    Q[:, 3] = np.clip(L*.5, P[:, 5], P[:, 3]*(2.6-1.5*w)); along = chord/L[:, None]; B = np.clip(-(((head+tail)*.5-mid)*np.column_stack([-along[:, 1], along[:, 0]])).sum(1), -.7*Q[:, 3], .7*Q[:, 3]); Q[:, 4] = B/Q[:, 3]
    return Q
def through(P, Q, wind, g):
    out = np.zeros_like(g)
    for k, step in enumerate((.5, .5, .01, P[:, 3]*.01, .01, P[:, 5]*.01)):
        M = P.copy(); M[:, k] += step; d = (swirled(M, wind)-Q)[:, :6]; d[:, 2] = (d[:, 2]+np.pi/2) % np.pi-np.pi/2; out[:, k] = (d*g).sum(1)/step
    return np.nan_to_num(np.clip(out, -1e6, 1e6))
REST = [dict(at=(0, 0, 0)), dict(at=(.1, 0, 0)), dict(at=(.045, .7, -.5)), dict(at=(.045, -.7, .5))]
MOVES = dict(room=[dict(rise=460., share=1.), dict(rise=300., share=1.), dict(arrived=.55), dict(arrived=.8), dict(wind=.12), dict(wind=.3), dict(wind=.6)], shadow=[dict(arrived=.3), dict(arrived=.5), dict(arrived=.75), dict(wind=.4)], ghost=[dict(arrived=.6), dict(wind=.12), dict(wind=.5)], man=[dict(arrived=.55), dict(arrived=.72), dict(arrived=.88), dict(closing=1.)])
def trust(art, A):
    d = np.abs(G(art-A[..., :3] @ LUMA, 9)); m = (1-np.clip((d-.02)/.02, 0, 1))*(A[..., 3] > .97); return G(m.astype(np.float32), 4)*m
class Layer:
    def __init__(s, name, ref, moves=True, art=0., even=.6, face=1.):
        s.name, s.kind, s.cw = name, KIND[name], CW[name]; s.views = REST+(MOVES[name] if moves else []); s.calm = len(REST); s.rng = np.random.default_rng(1); s.fixed = False; s.share = .3
        s.targets = [s.render(ref, v, .5) for v in s.views]; A = s.targets[0]
        if art: s.toward(ref, A, art)
        t = (s.targets[0][..., :3] @ LUMA).astype(np.float32)*255; v = np.maximum(G(t*t)-G(t)**2, 0); w = 1/(2*v+58.5); row = np.arange(H, dtype=np.float32)[:, None]; seen = np.clip((1890-row)/200, 0, 1)*np.clip((row-40)/110, 0, 1); s.weight = (((1-even)+even*w/w.mean())*(1+(face-1)*G(FACEMASK.astype(np.float32), 25))*(.12+.88*seen**2)).astype(np.float32); s.scale = 1/float(s.weight.sum()*s.cw.sum())
    def toward(s, ref, A, art):
        q = ref.copy(); q[:, 6:9] = np.clip(q[:, 9:]/1.2, 0, 1); near = call(q, q[:, 9], 0)[..., 0]*1.2; yv, xv = np.mgrid[0:H, 0:W].astype(np.float32); pic = np.load(HERE+'/data/target.npz')['room'] if s.name == 'room' else np.load(HERE+'/data/art.npz')[s.name].astype(np.float32); delta = (pic-A[..., :3])*art if s.name == 'room' else ((pic-A[..., :3] @ LUMA)*trust(pic, A)*art)[..., None].repeat(3, 2)
        for i in range(s.calm): d, cx, cy = s.views[i]['at']; s.targets[i] = s.targets[i].copy(); s.targets[i][..., :3] += cv2.remap(delta, xv-((xv+.5-1500)*d-cx*46)*(near-.62), yv-((yv+.5-950)*d-cy*24)*(near-.62), cv2.INTER_LINEAR)
    def pose(s, P, view, luck=None):
        luck = np.float32(luck) if luck is not None else golden(len(P)) if s.fixed else s.rng.random(len(P), np.float32)
        moving = {k: v for k, v in view.items() if k in ('arrived', 'rise', 'closing')}; solid = life(s.name, P, luck, **moving) if moving or s.name == 'shadow' else None
        return (swirled(P, view['wind']) if 'wind' in view else P), solid
    def render(s, P, view, luck=None): Q, solid = s.pose(P, view, luck); return call(Q, P[:, 9], s.kind, view.get('at', (0, 0, 0)), extra=solid)
    def grad(s, P, i, mode=1):
        view = s.views[i]; Q, solid = s.pose(P, view); loss, g = call(Q, P[:, 9], s.kind, view.get('at', (0, 0, 0)), target=s.targets[i], weight=s.weight, cw=s.cw, mode=mode, extra=solid)
        if mode == 1 and 'wind' in view: g[:, :6] = through(P, Q, view['wind'], g[:, :6])
        return loss, g
    def psnr(s, P): return [round(-10*math.log10(s.grad(P, i)[0]*s.scale+1e-12), 1) for i in range(len(s.views))]
def refine(L, P, ad, steps, lr0=1., lr1=1., snap=None):
    for i in range(steps):
        L.turn = getattr(L, 'turn', -1)+1; j = L.turn; k = j % 10; v = 0 if k in (0, 2, 5, 7) else 1+(j//2) % (L.calm-1) if k in (1, 4, 8) or len(L.views) == L.calm else L.calm+(j//10*3+(3, 6, 9).index(k)) % (len(L.views)-L.calm)
        g = L.grad(P if snap is None else snap(P), v)[1]; ad.step(P, g*(L.views[v].get('share', L.share) if v >= L.calm else 1), lr0+(lr1-lr0)*i/max(1, steps-1))
    return P
def worthless(L, P): return np.max([L.grad(P, i, 2)[1][:, 0]*(1 if i < L.calm else L.views[i].get('share', .35)) for i in range(len(L.views))], 0)
def prune(L, P, ad, to, frac, steps, lr=1., snap=None):
    while len(P) > to:
        k = min(max(1, int(len(P)*frac)), len(P)-to); w = worthless(L, P); keep = np.ones(len(P), bool); keep[np.argpartition(w, k)[:k]] = False
        P = P[keep].copy(); ad.keep(keep); refine(L, P, ad, steps, lr, lr, snap)
    return P
def grow(L, P, ad, n, rng):
    from scipy.spatial import cKDTree
    T = L.targets[0]; I = L.render(P, L.views[0]); e = G(((I-T)**2 @ L.cw)*L.weight, 1.2).ravel(); at = rng.choice(e.size, n, p=e/e.sum()); y, x = np.divmod(at, W)
    t = (T[..., :3] @ LUMA).astype(np.float32) if L.kind != 1 else T[..., 3]; g = G(t, 1.2); gx, gy = cv2.Sobel(g, cv2.CV_32F, 1, 0), cv2.Sobel(g, cv2.CV_32F, 0, 1); a = .5*np.arctan2(2*G(gx*gy, 3), G(gx*gx, 3)-G(gy*gy, 3))+np.pi/2
    near = np.median(P[cKDTree(P[:, :2]).query(np.column_stack([x, y]), k=5)[1], 9], 1); r = np.exp(rng.uniform(np.log(1.2), np.log(4), n))
    new = np.column_stack([x+.5, y+.5, a[y, x], r*rng.uniform(2.5, 6, n), np.zeros(n), r, T[y, x, :3] if L.kind == 0 else np.repeat(t[y, x, None], 3, 1), near, np.zeros(n)]).astype(np.float32); ad.add(n); return np.concatenate([P, new])
import cv2
