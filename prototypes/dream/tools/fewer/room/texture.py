from kit import *
window = [(806, 168), (998, 206), (995, 352), (809, 326)]
import time
z = np.load(R+'/data/design.npz'); far = np.load(R+'/data/far.npz'); P, known, floor, wall = z['P'], z['known'], z['floor'], z['wall']
im = pad(cv2.imread(S+'/ref/bg1.jpg').astype(np.float32)/255); LUM = np.array([.114, .587, .299], np.float32); man = pad(np.load(S+'/work/man.npy')); L = im @ LUM
E = lambda r: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2*r+1, 2*r+1))
goal, fixed = im.copy(), known.copy()
cm = (cv2.erode((far['m'] > .5).astype(np.uint8), E(4)) > 0)&(known < .5); goal[cm] = far['rgb'][cm]; fixed[cm] = 1
sm = (far['swirl'] > 2)&(known < .5); low = np.maximum(B(far['srgb'] @ LUM, 40), .1); goal[sm] = (far['srgb']*((wall/low)[..., None]))[sm]; fixed[sm] = 1
fixed = (fixed > .5).astype(np.uint8)
def tensor(a, s1, s2):
    g = B(a, s1); gx, gy = cv2.Sobel(g, cv2.CV_32F, 1, 0, scale=.125), cv2.Sobel(g, cv2.CV_32F, 0, 1, scale=.125); xxx, xy, yyy = B(gx*gx, s2), B(gx*gy, s2), B(gy*gy, s2)
    c, s, t = yyy-xxx, -2*xy, xxx+yyy+2e-5; return c/t, s/t, t
def swirly(base, vort):
    vx, vy = np.cos(base), np.sin(base)
    for cx, cy, r, turn, inward in vort:
        dx, dy = xx-cx, yy-cy; d = np.sqrt(dx*dx+dy*dy)+1e-3; w = np.clip(np.exp(-(d/r)**2)*2.2, 0, 1); vx = vx*(1-w)+w*(-dy*turn-dx*inward)/d; vy = vy*(1-w)+w*(dx*turn-dy*inward)/d
    return np.arctan2(vy, vx)
lines = np.where(xx < 1029, 2.2+.3*np.sin(yy/120+xx/160), 2.05+.2*np.sin(xx/90)); lines = swirly(lines, [(812, 458, 165, 1, .45), (978, 432, 58, -1, .25)])
wave = .05*np.sin(xx/70+yy/40)+.04*np.sin(xx/31); lines = np.where(floor > .5, np.where(xx < 1000, np.arctan((505-yy)/(3220-xx)), 0)*.8+np.arctan((505-yy)/(-820-xx))*step(xx, 900, 1150)*.7+wave, lines)
desk = (xx > 985)&(yy > 606)&(floor < .5)&(z['stand'] < .5); lines = np.where(desk, np.where(xx > 1340, 1.55, .03), lines); lines = np.where((xx < 735)&(yy > 590)&(floor < .5), 1.45, lines); lines = np.where((floor > .5)&(z['stand'] > .5), 1.5, lines)
tc, ts, tt = tensor(P, 2.5, 4); sure = np.clip(tt/6e-5, 0, 1); oc, os_ = tc*sure+np.cos(2*lines)*.55*(1-sure), ts*sure+np.sin(2*lines)*.55*(1-sure)
face = np.zeros((H, W), np.uint8); face[(man > .5)&(yy < 790)] = 1; body = (cv2.erode((man > .98).astype(np.uint8), E(6)) > 0)&(face == 0)&(yy < 1036)
usable = ((known > .5)|body).astype(np.uint8); usable[(yy < 360)&(xx > 1180)&(xx < 1400)] = 0; usable[(yy > 160)&(yy < 235)&(xx > 800)&(xx < 1010)] = 0
@njit(parallel=True, fastmath=True)
def lic(N, A, n):
    H, W = N.shape; out = np.zeros((H, W), np.float32)
    for y in prange(H):
        for x in range(W):
            s = N[y, x]; c = 1.
            for sg in (0., math.pi):
                px, py, a = x+.5, y+.5, A[y, x]+sg
                for i in range(n):
                    px += math.cos(a)*1.5; py += math.sin(a)*1.5; ix, iy = int(px), int(py)
                    if ix < 0 or iy < 0 or ix >= W or iy >= H: break
                    f = A[iy, ix]
                    if math.cos(f-a) < 0: f += math.pi
                    a = f; w = 1-i/n; s += N[iy, ix]*w; c += w
            out[y, x] = s/c
    return out
way = (.5*np.arctan2(B(os_, 3), B(oc, 3))).astype(np.float32); unit = lambda a: a/np.sqrt(B(a*a, 40)+1e-9)
dense = .55+1.1*step(unit(B(rng.standard_normal((H, W)), 34)), -.9, 1.5)
streak = unit(lic(B(rng.standard_normal((H, W)), 1.5), way, 46))*.62+unit(lic(B(rng.standard_normal((H, W)), .9), way, 22))*.50+.3*unit(lic(B(rng.standard_normal((H, W)), 2.6), way, 40))+unit(B(rng.standard_normal((H, W)), 9))*.40-.95*np.clip(unit(lic(B((rng.random((H, W)) > .9990)*1., 1.4), way, 52)), 0, 4); streak = np.where(streak < 0, streak*1.25, streak*.8)*dense
rough = lambda a: np.sqrt(np.maximum(B(a*a, 9)-B(a, 9)**2, 0)); plain = (known > .5)&(cv2.erode((known > .5).astype(np.uint8), E(14)) > 0)&(yy < 1000); slow = B(L, 9); own = rough(L); bins = np.linspace(.05, .7, 14)
typical = np.array([np.percentile(own[plain&(np.abs(slow-b) < .03)], 52) for b in bins]); print('roughness', dict(zip(bins.round(2), typical.round(3))))
amp = np.interp(B(P, 4), bins, typical)*(1-.85*mask(window))*(1-.72*z['quiet'])*(.45+.55*step(cv2.distanceTransform((known < .5).astype(np.uint8), cv2.DIST_L2, 5), 0, 90)); have = rough(P); T0 = P+np.sqrt(np.maximum(amp**2-(.6*have)**2, (.35*amp)**2))*streak*.95; T0 = T0-B(T0-P, 9)
T0 = np.where(fixed > 0, goal @ LUM, T0).clip(.02, .97).astype(np.float32); save('rough', T0)
TURNS = 12; D = int(math.hypot(W, H))+8
def level(q):
    a = cv2.resize(L, (W//q, H//q), interpolation=cv2.INTER_AREA); v = (cv2.resize(usable.astype(np.float32), (W//q, H//q), interpolation=cv2.INTER_AREA) > .99).astype(np.uint8); d = D//q; out = []
    for t in range(TURNS):
        M = cv2.getRotationMatrix2D((W/q/2, H/q/2), 360*t/TURNS, 1); M[:, 2] += d/2-np.array([W/q/2, H/q/2]); r = cv2.warpAffine(a, M, (d, d), flags=cv2.INTER_CUBIC); u = cv2.warpAffine(v, M, (d, d), flags=cv2.INTER_NEAREST); u = cv2.erode(u, E(5))
        c, s, _ = tensor(cv2.resize(r, None, fx=1, fy=1), max(.6, 2.5/q), max(1., 5/q)); out.append((r, B(r, SLOW/q), c.astype(np.float32), s.astype(np.float32), u))
    return [np.stack(x) for x in zip(*out)]
SLOW = 2.0; RAD = 3
@njit(fastmath=True, inline='always')
def cost(It, Gt, ct, st, known, Is, Gs, cs, ss, us, y, x, r, v, u, wg, wc, wo, best):
    h, w = It.shape; d = Is.shape[1]
    if v < 6 or u < 6 or v >= d-6 or u >= d-6 or us[r, v, u] == 0: return 1e9
    e = wo*((ct[y, x]-cs[r, v, u])**2+(st[y, x]-ss[r, v, u])**2); n = 0.
    for j in range(-3, 4):
        yj = y+j
        if yj < 0 or yj >= h: continue
        for i in range(-3, 4):
            xi = x+i
            if xi < 0 or xi >= w: continue
            a = Gt[yj, xi]-Gs[r, v+j, u+i]; b = It[yj, xi]-Is[r, v+j, u+i]; k = 3. if known[yj, xi] else 1.; e += (wg*a*a+wc*k*b*b)/49.
        if e > best: return e
    return e
@njit(parallel=True, fastmath=True)
def search(N, Q, todo, It, Gt, ct, st, known, Is, Gs, cs, ss, us, wg, wc, wo, reach, jump, seed, tries):
    h, w = It.shape; d = Is.shape[1]; M = N.copy(); Z = Q.copy(); TN = Is.shape[0]
    for y in prange(h):
        np.random.seed(seed*7919+y)
        for x in range(w):
            if not todo[y, x]: continue
            r, v, u = N[y, x]; b = cost(It, Gt, ct, st, known, Is, Gs, cs, ss, us, y, x, r, v, u, wg, wc, wo, 1e9)
            for j, i in ((0, jump), (0, -jump), (jump, 0), (-jump, 0), (jump, jump), (-jump, -jump)):
                yy, xx = y+j, x+i
                if yy < 0 or xx < 0 or yy >= h or xx >= w or not todo[yy, xx]: continue
                r2, v2, u2 = N[yy, xx]; v2 -= j; u2 -= i; c = cost(It, Gt, ct, st, known, Is, Gs, cs, ss, us, y, x, r2, v2, u2, wg, wc, wo, b)
                if c < b: b = c; r, v, u = r2, v2, u2
            R = reach
            while R >= 1:
                v2 = v+int(np.random.uniform(-R, R+1)); u2 = u+int(np.random.uniform(-R, R+1)); c = cost(It, Gt, ct, st, known, Is, Gs, cs, ss, us, y, x, r, v2, u2, wg, wc, wo, b)
                if c < b: b = c; v, u = v2, u2
                R //= 3
            for t in range(tries):
                r2 = np.random.randint(TN); v2 = np.random.randint(6, d-6); u2 = np.random.randint(6, d-6); c = cost(It, Gt, ct, st, known, Is, Gs, cs, ss, us, y, x, r2, v2, u2, wg, wc, wo, b)
                if c < b: b = c; r, v, u = r2, v2, u2
            M[y, x, 0] = r; M[y, x, 1] = v; M[y, x, 2] = u; Z[y, x] = b
    return M, Z
@njit(parallel=True, fastmath=True)
def vote(N, Q, todo, It, Is, sharp):
    h, w = It.shape; O = It.copy(); d = Is.shape[1]
    for y in prange(h):
        for x in range(w):
            if not todo[y, x]: continue
            a = 0.; n = 0.
            for j in range(-2, 3):
                for i in range(-2, 3):
                    yy, xx = y+j, x+i
                    if yy < 0 or xx < 0 or yy >= h or xx >= w or not todo[yy, xx]: continue
                    r, v, u = N[yy, xx]; v -= j; u -= i
                    if v < 0 or u < 0 or v >= d or u >= d: continue
                    k = math.exp(-(j*j+i*i)*sharp); a += k*Is[r, v, u]; n += k
            if n > 0: O[y, x] = a/n
    return O
t0 = time.time(); N = None
for q, rounds in ((8, 14), (4, 10), (2, 8), (1, 6)):
    small = lambda a: cv2.resize(a, (W//q, H//q), interpolation=cv2.INTER_AREA).astype(np.float32); src = level(q); Is, Gs, cs, ss, us = src; h, w = H//q, W//q
    base = small(T0); Gt = cv2.resize(B(T0, SLOW), (w, h), interpolation=cv2.INTER_AREA); fx = small(fixed.astype(np.float32)) > .5; todo = ~fx; ct, st = small(oc), small(os_)
    if N is None: N = np.stack([np.random.default_rng(1).integers(0, TURNS, (h, w)), *np.random.default_rng(2).integers(6, D//q-6, (2, h, w))], -1).astype(np.int32); It = base.copy(); first = 40
    else:
        yq, xq = np.mgrid[0:h, 0:w]; o = N[np.minimum(yq//2, N.shape[0]-1), np.minimum(xq//2, N.shape[1]-1)]; N = np.stack([o[..., 0], o[..., 1]*2+yq % 2, o[..., 2]*2+xq % 2], -1).astype(np.int32); first = 0; It = base.copy(); It = np.where(fx, base, vote(N, np.zeros((h, w), np.float32), todo, It, Is, .6))
    Q = np.full((h, w), 1e9, np.float32)
    for k in range(rounds):
        wc = 0. if first and k < 4 else .45; jump = (8, 4, 2, 1)[k % 4] if q > 1 else (4, 2, 1)[k % 3]
        N, Q = search(N, Q, todo, It, Gt, ct, st, fx, Is, Gs, cs, ss, us, 2.2, wc, .0022, 40 if q > 1 else 12, jump, k+q*100, 30 if first and k < 6 else 4 if q > 2 else 1)
        if k % 2 or k > rounds-3: It = np.where(fx, base, vote(N, Q, todo, It, Is, .5 if q > 1 else 2.5)).astype(np.float32)
    print(q, f'{time.time()-t0:.0f}s', float(np.sqrt(Q[todo]).mean()), flush=True)
rot = []
for t in range(TURNS):
    M = cv2.getRotationMatrix2D((W/2, H/2), 360*t/TURNS, 1); M[:, 2] += D/2-np.array([W/2, H/2]); rot.append((cv2.warpAffine(im, M, (D, D), flags=cv2.INTER_CUBIC).clip(0, 1)*255).astype(np.uint8))
rot = np.stack(rot); out = goal.copy(); todo = fixed == 0; n = N[todo]
col = np.zeros((H, W, 3), np.float32); wsum = np.zeros((H, W, 1), np.float32)
for j, i, k in ((0, 0, 1.), (0, 1, .3), (0, -1, .3), (1, 0, .3), (-1, 0, .3)):
    M = np.roll(np.roll(N, j, 0), i, 1); ok = todo&np.roll(np.roll(todo, j, 0), i, 1); r, v, u = M[..., 0], np.clip(M[..., 1]+j, 0, D-1), np.clip(M[..., 2]+i, 0, D-1); col[ok] += k*rot[r[ok], v[ok], u[ok]]/255.; wsum[ok] += k
out[todo] = (col/np.maximum(wsum, 1e-6))[todo]
now = B(out @ LUM, 9); want = B(T0, 9); gain = np.clip(want/np.maximum(now, .02), .6, 1.7); out[todo] = (out*gain[..., None])[todo]; seam = B(todo.astype(np.float32), 1.2)
e = np.arange(0, .9, .04); ramp = np.array([im[(L >= a)&(L < a+.04)&(known > .5)].mean(0) for a in e]); tone = lambda v: np.stack([np.interp(v, e+.02, ramp[:, c]) for c in range(3)], -1).astype(np.float32)
paper = ((known > .5)&(L > .3)&(L < .62)).astype(np.float32); B3 = lambda a, s: cv2.GaussianBlur(a.astype(np.float32), (0, 0), s); lean = out-tone(out @ LUM); far_lean = B3((im-tone(L))*paper[..., None], 45)/(B3(paper, 45)[..., None]+1e-3); mine = todo.astype(np.float32)
out = np.where(todo[..., None], out+(far_lean*np.clip(B3(paper, 45)*8, 0, 1)[..., None]-B3(lean*mine[..., None], 14)/(B3(mine, 14)[..., None]+1e-3)), out)
np.savez(R+'/data/behind.npz', rgb=out.clip(0, 1).astype(np.float32), hole=todo); cv2.imwrite(R+'/shots/behind.png', cv2.resize((out.clip(0, 1)*255).astype(np.uint8), (1600, 1190), interpolation=cv2.INTER_AREA)); cv2.imwrite(R+'/shots/behind_full.png', (out.clip(0, 1)*255).astype(np.uint8))
