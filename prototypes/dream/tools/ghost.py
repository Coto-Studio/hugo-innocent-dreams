import cv2, numpy as np, sys
S = sys.argv[1]
z = dict(np.load(S + '/work/plates.npz'))
im = cv2.imread(S + '/ref/bg1.jpg').astype(np.float32) / 255
H, W = im.shape[:2]; k = W/1600
L0 = im @ np.array([.114, .587, .299], np.float32)
edges = np.arange(0, 1.0001, .05); cen = edges[:-1] + .025
d0 = im[..., 0] - im[..., 2]
rd = np.array([d0[(L0 >= a) & (L0 < a+.05)].mean() for a in edges[:-1]])
def gf(I, p, r, e):
    b = lambda a: cv2.blur(a, (2*r+1, 2*r+1))
    mI, mp = b(I), b(p); a = (b(I*p)-mI*mp)/(b(I*I)-mI*mI+e); c = mp-a*mI
    return b(a)*I + b(c)
x0,x1,y0,y1 = [int(v*k) for v in (1085,1520,290,1030)]
L = L0[y0:y1, x0:x1]; d = gf(L, d0[y0:y1, x0:x1], 7, 2e-4)
g = z['ghost'][y0:y1, x0:x1]
hi = (g > .9) & (L > .82)
print('chalk colour RGB', (im[y0:y1, x0:x1][hi].mean(0)[::-1]*255).round())
Wl, Wd = .93, .02
best = np.full(L.shape, 9., np.float32); A = np.zeros_like(L)
for a in np.arange(0, .92, .02):
    B = (L - a*Wl)/(1-a)
    pen = np.where(B < .02, (.02-B)*2.5, 0)
    e = np.abs((1-a)*np.interp(np.clip(B,0,1), cen, rd) + a*Wd - d) + pen + a*.004
    m = e < best; best[m] = e[m]; A[m] = a
A = cv2.GaussianBlur(A, (0,0), 1.2)
A = np.clip((A-.05)*1.12, 0, .9)*g
B = np.clip((L - A*Wl)/(1-A), 0.015, 1)
B = np.minimum(B, L)
med = cv2.medianBlur((B*255).astype(np.uint8), 9).astype(np.float32)/255
Bs = cv2.bilateralFilter(med, 0, .12, 5)
m = np.clip(cv2.GaussianBlur(A,(0,0),5)*5, 0, 1)*g
B = np.minimum(L*(1-m) + Bs*m, L)
el = lambda n: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (n, n))
bo = cv2.GaussianBlur(cv2.morphologyEx(B, cv2.MORPH_OPEN, el(33)), (0,0), 5)
t = np.clip((cv2.GaussianBlur(A,(0,0),9)-.05)*9, 0, 1)*g
B = B*(1-t) + np.minimum(B, bo+.015)*t
pl = z['plate'].copy(); hole = z['hole'][y0:y1, x0:x1] > 0
new = np.where(hole, pl[y0:y1, x0:x1], z['L'][y0:y1,x0:x1]*(1-g) + B*g)
pl[y0:y1, x0:x1] = new
np.savez(S + '/work/layers.npz', L=z['L'], plate=pl.astype(np.float32), man=z['man'], ghost=z['ghost'], hole=z['hole'])
v = lambda a: (np.clip(a,0,1)*255).astype(np.uint8)
cv2.imwrite(S+'/ref/ghost.png', cv2.resize(np.hstack([v(L), v(new), v((L-new)/(1-new+1e-3))]), None, fx=.9, fy=.9, interpolation=cv2.INTER_AREA))
