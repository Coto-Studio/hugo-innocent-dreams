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
    u = c/k; hair = (u[:, 1] < 640) & ((u[:, 0] < 720) | (u[:, 1] < 350)) & (u[:, 1] > 150); idx = np.nonzero(hair)[0]
    out = []
    for i in rng.choice(idx, 1100):
        q = (sm[i]-n[i]*7).astype(int); f = fa[q[1], q[0]]; d = np.array([np.cos(f), np.sin(f)]); d *= np.sign(d @ n[i]+1e-6)
        d = d+n[i]*rng.uniform(.1, .5); d /= np.linalg.norm(d); h = rng.uniform(5, 15)*(1.5 if rng.random() < .12 else 1); m = sm[i]+d*h*rng.uniform(-.15, .55)
        out.append((m[0], m[1], np.arctan2(d[1], d[0]) % np.pi, h, rng.uniform(-.28, .28), rng.uniform(.9, 1.7), np.clip(ref[q[1], q[0]]*rng.uniform(.4, 1.1), .02, .35)))
    return np.array(out)
MATERIALS = ['wall', 'lit', 'drape', 'mirror', 'light', 'frame', 'wood', 'floor', 'chair', 'cushion', 'skin', 'hair', 'shirt']
ident = {name: i for i, name in enumerate(MATERIALS)}
def regions(base, shapes):
    m = np.full((H, W), ident[base], np.uint8)
    for name, pts in shapes:
        if isinstance(pts, np.ndarray): m[pts] = ident[name]
        else: cv2.fillPoly(m, [(np.array(pts, np.float32)*k).astype(np.int32)], ident[name])
    return m
where_room = regions('wall', [
    ('lit', [(1029, 0), (1600, 0), (1600, 600), (1029, 600)]),
    ('drape', [(0, 0), (95, 0), (92, 200), (62, 420), (28, 540), (0, 560)]),
    ('mirror', [(222, 78), (400, 78), (560, 108), (690, 98), (690, 135), (612, 172), (604, 340), (590, 400), (532, 440), (600, 480), (562, 560), (522, 602), (450, 592), (455, 560), (538, 500), (488, 430), (500, 392), (440, 396), (380, 350), (384, 230), (340, 128), (222, 128)]),
    ('light', [(800, 163), (1004, 202), (1001, 358), (803, 332)]), ('light', [(662, 193), (724, 197), (748, 306), (632, 303)]),
    ('frame', [(1183, 163), (1382, 133), (1394, 332), (1200, 347)]), ('frame', [(1288, 445), (1411, 442), (1402, 584), (1268, 587)]), ('frame', [(1146, 518), (1206, 518), (1234, 590), (1148, 592)]),
    ('frame', [(1450, 512), (1600, 512), (1600, 600), (1450, 600)]),
    ('floor', fl > .5),
    ('wood', [(0, 560), (330, 545), (420, 430), (442, 442), (400, 500), (470, 560), (600, 575), (650, 545), (715, 600), (430, 800), (430, 935), (300, 958), (205, 985), (165, 1022), (128, 1036), (100, 1020), (90, 985), (0, 1003)]),
    ('wood', [(985, 578), (1450, 588), (1600, 592), (1600, 934), (1515, 958), (1400, 928), (1300, 902), (1180, 878), (1000, 858)]),
    ('chair', [(426, 1190), (430, 850), (437, 768), (448, 716), (471, 672), (502, 640), (542, 619), (592, 611), (785, 604), (985, 611), (1034, 619), (1070, 636), (1096, 664), (1112, 702), (1131, 800), (1140, 1190)]),
    ('cushion', [(503, 1190), (506, 800), (512, 755), (531, 712), (561, 685), (602, 675), (785, 669), (972, 676), (1012, 686), (1042, 712), (1060, 755), (1066, 800), (1069, 1190)])])
where_man = regions('skin', [
    ('hair', [(560, 120), (1140, 120), (1120, 392), (1092, 388), (1072, 365), (1060, 336), (1030, 328), (1000, 319), (960, 311), (905, 311), (900, 330), (903, 380), (903, 430), (892, 480), (872, 520), (850, 539), (820, 529), (805, 512), (800, 500), (786, 488), (765, 476), (754, 463), (735, 461), (721, 480), (713, 510), (720, 540), (744, 576), (758, 600), (754, 630), (735, 664), (725, 684), (702, 690), (696, 706), (560, 706)]),
    ('shirt', [(0, 1190), (0, 730), (600, 742), (650, 757), (700, 785), (760, 812), (830, 845), (895, 863), (915, 842), (950, 820), (1000, 793), (1020, 786), (1600, 800), (1600, 1190)])])
materials = dict(room=where_room, man=where_man)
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
layers = []; cols = [[] for _ in range(10)]
for name, dm, kind in (('room', D, 'paint'), ('beast', Dbeast, 'shade'), ('ghost', None, 'chalk'), ('man', Dman, 'paint')):
    st = np.load(f'{S}/work/{OUT}_{name}.npz')['st']
    if kind != 'paint': st = st[st[:, 6] > .012]
    if name == 'man': st = np.concatenate([st, wisps()])
    if name == 'ghost': st = np.concatenate([st, footing()])
    n = len(st); layers.append(dict(name=name, count=n, kind=kind))
    ix = np.clip(st[:, 0].astype(int), 0, W-1); iy = np.clip(st[:, 1].astype(int), 0, H-1); d = np.full(n, .66) if dm is None else dm[iy, ix]
    for c, v in enumerate((np.round(st[:, 0]*16), np.round(st[:, 1]*16), np.round((st[:, 2] % math.pi)/math.pi*256) % 256, np.round(255*np.log(st[:, 3]/LMIN)/math.log(LMAX/LMIN)), np.round(st[:, 4]/.6*127)+128, np.round(255*np.log(st[:, 5]/RMIN)/math.log(RMAX/RMIN)), np.round(st[:, 6]*255), np.round(d*200), fleck(name, st), materials[name][iy, ix] if name in materials else np.zeros(n))): cols[c].append(v)
c = [np.concatenate(x).clip(0, 65535 if i < 2 else 255).astype('<u2' if i < 2 else 'u1') for i, x in enumerate(cols)]
raw = b''.join(x.tobytes() for x in c)
print([(l['name'], l['count']) for l in layers], 'raw KB', len(raw)//1024, 'gzip KB', len(gzip.compress(raw, 9))//1024)
open(DST+'/strokes.js', 'w').write('window.DREAM_STROKES = '+json.dumps(dict(width=W, height=H, layers=layers, materials=MATERIALS, ramp=np.round(ramp, 4).tolist(), data=base64.b64encode(raw).decode()))+';\n')
