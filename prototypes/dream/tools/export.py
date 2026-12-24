import cv2, numpy as np, sys, math, base64, json, gzip
S, OUT, DST = sys.argv[1:4]
sc = np.load(S+'/work/scene.npz'); room, man, rail = sc['room'], sc['man'], sc['rail']
lay = np.load(S+'/work/layers.npz'); man0 = np.load(S+'/work/man.npy')
im = cv2.imread(S+'/ref/bg1.jpg').astype(np.float32)[..., ::-1]/255
H, W = room.shape; h0 = im.shape[0]; k = W/1600
RMIN, RMAX, LMIN, LMAX = .9, 80., 2., 420.
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)/k
B = lambda a, s: cv2.GaussianBlur(a.astype(np.float32), (0, 0), s)
def poly(pts, soft):
    m = np.zeros((H, W), np.uint8); cv2.fillPoly(m, [(np.array(pts, np.float32)*k).astype(np.int32)], 255); return B(m/255., soft*k)
D = np.where(xx < 1030, .30+.18*(1030-xx)/1030, .30+.17*(xx-1030)/570).astype(np.float32)
def put(m, v):
    global D
    D = D*(1-m)+v*m
put(poly([(215,70),(680,70),(680,330),(600,560),(470,600),(400,390),(300,200),(215,130)], 14), D+.05)
put(poly([(630,190),(746,190),(746,336),(630,336)], 4), D+.06); put(poly([(1180,165),(1385,130),(1392,335),(1190,350)], 4), D+.03)
put(poly([(0,0),(80,0),(60,540),(0,560)], 12), .56)
put(poly([(0,560),(300,540),(420,430),(640,545),(716,600),(720,930),(300,1000),(0,1010)], 8), np.clip(.50+.10*(yy-540)/440, .5, .6))
put(poly([(985,580),(1130,520),(1440,440),(1600,520),(1600,936),(1515,958),(1300,902),(1000,858)], 5), .43+.07*(xx-985)/615)
fl = sc['floor']; D = D*(1-fl)+np.clip(.50+.50*(yy-rail[None])/(1190-rail[None]), .46, 1.0)*fl
put(poly([(90,740),(225,900),(205,985),(165,1022),(128,1036),(104,1024)], 3), .60)
put(poly([(432,960),(432,825),(448,716),(502,640),(592,611),(785,604),(985,611),(1070,636),(1112,702),(1135,850),(1140,1190),(426,1190)], 3), .76+.06*np.clip((yy-800)/390, 0, 1))
Dman = np.clip(.93+.10*np.clip((yy-700)/340, 0, 1), .9, 1.03)
Dbeast = np.clip(.50+.50*(yy-930)/260, .5, 1.0)

L0 = im @ np.array([.299, .587, .114], np.float32); g = lay['ghost']
stops = np.linspace(0, 1, 9); flat = (g < .02) & (lay['hole'] == 0) | (man0 > .9)
A = np.maximum(0, 1-np.abs(L0[flat][::7, None]*8-np.arange(9)))
ramp = np.stack([np.linalg.lstsq(A, im[flat][::7, c], rcond=None)[0] for c in range(3)], 1).clip(0, 1)
base = lambda t: np.stack([np.interp(t, stops, ramp[:, i]) for i in range(3)], -1)
res = im-base(L0); ext = lambda a: np.concatenate([a, a[::-1][:H-h0]]).astype(np.float32)
known = (np.abs(room[:h0]-L0) < .03) & (man0 < .02) & (g < .03)
rng = np.random.default_rng(5); rz = B(res, 2.5); u0, v0 = [(-rz[..., c]/q)[known].std() for c, q in ((2, 2.623), (1, .509))]
def mottle(sd): n = B(rng.standard_normal((H, W)), 7); return n/n.std()*sd
u1, v1 = mottle(u0), mottle(v0); syn = np.stack([u1+v1, -.509*v1, -2.623*u1], -1)
kn = ext(B(known*1., 3))[..., None]; kn[h0:] = 0
rm = lay['plate']; al = np.clip((lay['L']-rm)/(1-rm+1e-3), 0, 1); Rm = base(rm)
kk = np.stack([(B((im[..., i]-Rm[..., i])*(1-Rm[..., i])*al, 4)+2e-3)/(B(((1-Rm[..., i])*al)**2, 4)+2e-3) for i in range(3)], -1)
kk = kk/(kk @ np.array([.299, .587, .114], np.float32))[..., None]-1
flecks = dict(room=ext(rz)*kn+syn*(1-kn), man=np.where((yy < 1000)[..., None], ext(B(res*man0[..., None], 2.5)/(B(man0, 2.5)[..., None]+.05)), syn), ghost=ext(kk), beast=np.zeros((H, W, 3), np.float32))
SPAN = dict(room=.07, man=.07, ghost=.14, beast=.14)
nib = lambda v, span: np.clip(np.round(v/span*7.5+7.5), 0, 15)
def fleck(name, st):
    acc = 0
    for t in (-.6, -.3, 0, .3, .6):
        px = st[:, 0]+np.cos(st[:, 2])*st[:, 3]*t+np.sin(st[:, 2])*st[:, 4]*st[:, 3]*t*t
        py = st[:, 1]+np.sin(st[:, 2])*st[:, 3]*t-np.cos(st[:, 2])*st[:, 4]*st[:, 3]*t*t
        acc = acc+flecks[name][np.clip(py.astype(int), 0, H-1), np.clip(px.astype(int), 0, W-1)]/5
    return nib(-acc[:, 2]/2.623, SPAN[name])*16+nib(-acc[:, 1]/.509, SPAN[name])
def wisps():
    ref = B(sc['man_ref'], 1.5); gx, gy = cv2.Sobel(ref, cv2.CV_32F, 1, 0), cv2.Sobel(ref, cv2.CV_32F, 0, 1)
    fa = .5*np.arctan2(2*B(gx*gy, 6), B(gx*gx, 6)-B(gy*gy, 6))+np.pi/2
    c = max(cv2.findContours((man > .5).astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0], key=len)[:, 0].astype(np.float32)
    sm = np.stack([np.convolve(np.r_[c[-15:, i], c[:, i], c[:15, i]], np.ones(31)/31, 'valid') for i in (0, 1)], 1); t = np.gradient(sm, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]+1e-6
    n = np.stack([t[:, 1], -t[:, 0]], 1); probe = (sm+n*8).astype(int); inside = man[probe[:, 1].clip(0, H-1), probe[:, 0].clip(0, W-1)] > .5; n[inside] *= -1
    u = c/k; hair = (u[:, 1] < 694) & ((u[:, 0] < 720) | (u[:, 1] < 350)) & (u[:, 1] > 150); idx = np.nonzero(hair)[0]
    out = []
    for i in rng.choice(idx, 1200):
        q = (sm[i]-n[i]*7).astype(int); f = fa[q[1], q[0]]; d = np.array([np.cos(f), np.sin(f)]); d *= np.sign(d @ n[i]+1e-6)
        d = d+n[i]*rng.uniform(.1, .5); d /= np.linalg.norm(d); h = rng.uniform(5, 15)*(1.5 if rng.random() < .12 else 1); m = sm[i]+d*h*rng.uniform(-.15, .55)
        out.append((m[0], m[1], np.arctan2(d[1], d[0]) % np.pi, h, rng.uniform(-.28, .28), rng.uniform(.9, 1.7), np.clip(ref[q[1], q[0]]*rng.uniform(.4, 1.1), .02, .35)))
    return np.array(out)
def footing():
    out = []
    for _ in range(210):
        a, d = rng.uniform(0, 2*math.pi), rng.random()**.55
        out.append((1312+math.cos(a)*d*128, 1008+math.sin(a)*d*13, rng.normal(0, .07) % math.pi, rng.uniform(10, 38), rng.uniform(-.2, .2), rng.uniform(1.4, 4.2), rng.uniform(.05, .17)*(1.2-d*.8)))
    for x, y in ((1262, 985), (1316, 994), (1366, 978)):
        for _ in range(20):
            t = rng.random(); lean = rng.normal(0, .12)
            out.append((x+rng.normal(0, 7)+lean*30*t, y-26+t*42, (math.pi/2+lean) % math.pi, rng.uniform(10, 24), rng.uniform(-.3, .3), rng.uniform(1.3, 3.4), rng.uniform(.05, .17)))
        for _ in range(9): out.append((x+rng.normal(4, 5), 1003+rng.normal(0, 3), rng.normal(.02, .16) % math.pi, rng.uniform(9, 19), rng.uniform(.05, .35), rng.uniform(1.4, 3.), rng.uniform(.08, .22)))
    out = np.array(out); out[:, [0, 1, 3]] *= k; return out
tints = np.load(f'{S}/work/tints.npz'); LUMA = np.array([.299, .587, .114]); painted = {}
def spread(st, picture):
    acc = 0
    for t in (-.6, -.3, 0, .3, .6): acc = acc+picture[np.clip((st[:, 1]+np.sin(st[:, 2])*st[:, 3]*t).astype(int), 0, H-1), np.clip((st[:, 0]+np.cos(st[:, 2])*st[:, 3]*t).astype(int), 0, W-1)]/5
    return acc
def glaze(st):
    fine = np.load(f'{S}/work/{OUT}_sky.npz'); at = lambda a, q: a[q[:, 1].astype(int).clip(0, H-1), q[:, 0].astype(int).clip(0, W-1)]
    st = st[~((at(tints['window'], st) > .5) & (st[:, 5] < 14))]; glass, frame = at(tints['window'], st) > .5, at(tints['frame'], st) > .5
    away = cv2.distanceTransform((tints['window'] < .5).astype(np.uint8), cv2.DIST_L2, 5); near = at(away, st); f = .34*np.clip(1-near/270, 0, 1)**1.6*(st[:, 1] < 900)
    hue = fleck('room', st); shift = (hue//16/7.5-1)[:, None]*np.array([1, 0, -2.623])+(hue % 16/7.5-1)[:, None]*np.array([1, -.509, 0])
    rgb = base(st[:, 6])+shift*.07; warm = np.array([1., .56, .36]); warm = warm/(warm @ LUMA)
    rgb = rgb*(1-f[:, None])+(rgb @ LUMA)[:, None]*1.12*warm*f[:, None]
    rgb[glass] = spread(st, tints['sky'])[glass]; dusk = spread(st, tints['dusk']); dusk = dusk*((.02+st[:, 6]*1.32)/(dusk @ LUMA+1e-3))[:, None]; dusk = dusk+np.clip(dusk.max(1, keepdims=True)-1, 0, 1)*.35; rgb[frame] = dusk[frame]
    painted['on'] = np.r_[(f > .01) | glass | frame, np.ones(len(fine['st']), bool)]; painted['rgb'] = np.concatenate([rgb, fine['rgb']]).clip(0, 1)
    return np.concatenate([st, fine['st']])
def shades(name, st, d):
    tone, deep, hue = np.round(st[:, 6]*255), np.round(d*200), fleck(name, st)
    if name != 'room': return tone, deep, hue
    on = painted['on']; q = np.round(painted['rgb']*np.array([31, 63, 31])).astype(int); code = q[:, 0]*2048+q[:, 1]*32+q[:, 2]
    return np.where(on, code//256, tone), np.where(on, 201+np.round(np.minimum(d, .54)*100), np.minimum(deep, 200)), np.where(on, code % 256, hue)
layers = []; cols = [[] for _ in range(9)]
for name, dm, kind in (('room', D, 'paint'), ('beast', Dbeast, 'shade'), ('ghost', None, 'chalk'), ('man', Dman, 'paint')):
    st = np.load(f'{S}/work/{OUT}_{name}.npz')['st']
    if kind != 'paint': st = st[st[:, 6] > .012]
    if name == 'man': st = np.concatenate([st, wisps()])
    if name == 'ghost': st = np.concatenate([st, footing()])
    if name == 'room': st = glaze(st)
    n = len(st); layers.append(dict(name=name, count=n, kind=kind))
    ix = np.clip(st[:, 0].astype(int), 0, W-1); iy = np.clip(st[:, 1].astype(int), 0, H-1); d = np.full(n, .66) if dm is None else dm[iy, ix]
    for c, v in enumerate((np.round(st[:, 0]*16), np.round(st[:, 1]*16), np.round((st[:, 2] % math.pi)/math.pi*256) % 256, np.round(255*np.log(st[:, 3]/LMIN)/math.log(LMAX/LMIN)), np.round(st[:, 4]/.6*127)+128, np.round(255*np.log(st[:, 5]/RMIN)/math.log(RMAX/RMIN)), *shades(name, st, d))): cols[c].append(v)
c = [np.concatenate(x).clip(0, 65535 if i < 2 else 255).astype('<u2' if i < 2 else 'u1') for i, x in enumerate(cols)]
raw = b''.join(x.tobytes() for x in c)
print([(l['name'], l['count']) for l in layers], 'raw KB', len(raw)//1024, 'gzip KB', len(gzip.compress(raw, 9))//1024)
open(DST+'/strokes.js', 'w').write('window.DREAM_STROKES = '+json.dumps(dict(width=W, height=H, layers=layers, ramp=np.round(ramp, 4).tolist(), data=base64.b64encode(raw).decode()))+';\n')
