import cv2, numpy as np, sys
S = sys.argv[1]; K = 1.6; rng = np.random.default_rng(11)
z = np.load(S + '/work/scene.npz'); R, ref, man = z['room'], z['man_ref'], z['man']; H, W = R.shape
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)/K
B = lambda a, s: cv2.GaussianBlur(a.astype(np.float32), (0, 0), s)
step = lambda v, a, b: np.clip((v-a)/(b-a), 0, 1)**2*(3-2*np.clip((v-a)/(b-a), 0, 1))
def curve(p, n):
    p = np.array(p, np.float32); t = np.linspace(0, len(p)-1, n); i = np.clip(t.astype(int), 0, len(p)-2); f = (t-i)[:, None]; g = lambda j: p[np.clip(j, 0, len(p)-1)]
    return .5*(2*g(i)+(g(i+1)-g(i-1))*f+(2*g(i-1)-5*g(i)+4*g(i+1)-g(i+2))*f**2+(3*g(i)-g(i-1)-3*g(i+1)+g(i+2))*f**3)
back = [(-110,214),(-78,166),(-40,126),(4,96),(50,66),(94,40),(134,20),(170,8),(204,6),(232,16),(252,34),(266,52)]
head = [(266,52),(260,40),(272,42),(288,54),(308,68),(330,83),(352,97),(370,109),(382,121)]
upper = [(382,121),(368,129),(350,133),(336,138)]
lower = [(336,138),(350,146),(360,156),(354,167),(332,173),(306,176)]
under = [(306,174),(294,186),(290,206),(300,226),(318,240),(330,262),(290,270),(230,270),(150,270),(60,270),(-60,270),(-120,250)]
def tail(p, d, n, w):
    q = p.copy(); out = [q]
    for i in range(n): d = d+rng.normal(0, .06); q = q+np.array([np.cos(d), np.sin(d)])*w; out.append(q)
    return np.array(out)
def make(cx, cy, sx, sy, shear, flip=False):
    big = 4; bw, bh = 640, 340; m = np.zeros((bh*big, bw*big), np.uint8); off = np.array([130, 60], np.float32)
    pts = np.concatenate([curve(back, 300), curve(head, 220), np.array(upper, np.float32), np.array(lower, np.float32), curve(under, 500)])
    cv2.fillPoly(m, [np.round((pts+off)*big*16).astype(np.int32)], 255, cv2.LINE_AA, 4)
    def fur(line, n, l0, l1, lean, width):
        c = curve(line, n); g = np.gradient(c, axis=0); a = np.arctan2(g[:, 1], g[:, 0])
        for i in range(n):
            if rng.random() < .25: continue
            clump = .55+.45*np.sin(i*.21)*np.sin(i*.073+1); L = rng.uniform(l0, l1)*(.5+clump)
            d = a[i]+np.pi+lean+rng.normal(0, .16); s = tail(c[i]+rng.normal(0, 2, 2), d, 7, L/7)
            for j in range(7): cv2.line(m, tuple(int(v) for v in (s[j]+off)*big*16), tuple(int(v) for v in (s[j+1]+off)*big*16), 255, max(1, int(width*big*(1-j/7))), cv2.LINE_AA, 4)
    fur(back[1:], 330, 10, 30, .30, 2.2); fur(back[3:], 220, 8, 22, .55, 2.); fur(head, 120, 5, 16, .4, 1.8)
    fur([(-60,150),(-110,214)], 80, 14, 40, -.1, 1.6)
    s = -1 if flip else 1
    A = np.array([[s*sx/big*K, shear/big*K, (cx-s*sx*off[0]-shear*(off[1]+236))*K], [0, sy/big*K, (cy-sy*(off[1]+236))*K]], np.float32)
    o = cv2.warpAffine(B(m/255., 2), A, (W, H), flags=cv2.INTER_AREA)
    far = step(xx, cx+90, cx+400); o = B(o, 3.5)*(1-far)+B(o, 7.5)*far; o = o*(1-.26*far); n = B(rng.standard_normal((H, W)), 9); n = n/n.std()
    return np.clip(o*(1-.55*step(yy+n*9, cy-52, cy+6)), 0, 1)
PLACE = dict(right=(1118, 1186, 1.14, 1.06, -.16, False), left=(452, 1186, 1.10, 1.06, .16, True))
if __name__ == '__main__':
    lay = np.load(S + '/work/layers.npz'); ghost = lay['ghost']; h0 = ghost.shape[0]
    gt = np.clip((lay['L']-lay['plate'])/(1-lay['plate']+1e-3), 0, 1)*np.clip(ghost*1.15, 0, 1)*(np.load(S+'/work/man.npy') < .02)
    Y, X = yy[:h0], xx[:h0]
    gt = gt*step(Y, 340, 357)*step(X, 1106, 1116)*(1-step(X, 1424, 1436)*step(Y, 490, 505)*(1-step(Y, 600, 620)))
    y0, y1, x0, x1 = [int(v*K) for v in (438, 466, 1284, 1420)]
    t = np.linspace(0, 1, y1-y0)[:, None]; gt[y0:y1, x0:x1] = (gt[y0-14:y0, x0:x1].mean(0)[None]*(1-t)+gt[y1:y1+14, x0:x1].mean(0)[None]*t)*rng.uniform(.75, 1.25, (y1-y0, x1-x0))
    gt = gt*(1-step(np.hypot(X-1165, Y-555), 62, 40)*(X < 1200)); gt = np.where(gt < .035, 0, gt)
    gt = np.concatenate([gt, np.zeros((H-h0, W), np.float32)]).astype(np.float32); np.savez(S + '/work/ghost_alpha.npz', g=gt)
    out = []
    for side, gx, gy, gs in (('right', -1112, 42, 1.),):
        m = make(*PLACE[side]); C = R*(1-m*.92)+.03*m*.92
        g = cv2.warpAffine(gt.astype(np.float32), np.float32([[1, 0, gx*K], [0, 1, gy*K]]), (W, H)); C = 1-(1-C)*(1-np.clip(g*1.35, 0, 1))
        C = C*(1-man)+ref*man; out.append(cv2.resize((C.clip(0, 1)*255).astype(np.uint8), (1290, 959), interpolation=cv2.INTER_AREA))
        np.savez(S + f'/work/beast_{side}.npz', m=m)
    cv2.imwrite(S + '/ref/beast.png', np.hstack(out))
