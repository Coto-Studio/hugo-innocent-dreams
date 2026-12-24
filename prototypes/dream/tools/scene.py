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

man = pad(man0); G = pad(lay['ghost']); L = pad(L0); oldp = pad(old)
star = ((xx-1530)**2+(yy-970)**2 < 42**2).astype(np.float32)
corner = 1029+3*np.sin(yy/70)
wallknown = ((man < .01) & (G < .02) & (yy < 545)).astype(np.float32)
for box in ((195, 60, 690, 640), (625, 185, 750, 312), (790, 155, 1026, 240), (1175, 125, 1402, 355), (425, 0, 720, 85), (0, 0, 85, 600), (860, 0, 1200, 45), (1455, 290, 1600, 560), (0, 530, 330, 640)):
    wallknown[int(box[1]*K):int(box[3]*K), int(box[0]*K):int(box[2]*K)] = 0
side = (xx < corner).astype(np.float32)
def spread(m, s): return (B(L*m, s)+B(L*m, s*3)*.05+1e-5)/(B(m, s)+B(m, s*3)*.05+2e-5)
wallT = spread(wallknown*side, 90)*side + spread(wallknown*(1-side), 70)*(1-side)
wallT = np.clip(wallT - .10*np.exp(-np.abs(xx-corner)/26.)*(xx < corner) - .03*np.exp(-np.abs(xx-corner)/14.), .25, .7)
wf = flow(np.where(xx < corner, 2.15+.25*np.sin(yy/110), 2.0+.2*np.sin(xx/90)), [(740, 415, 95, 1, .25), (905, 455, 70, -1, .3), (850, 300, 60, 1, .2)])
g1, s1 = grain(wf, 15); fine = B(rng.standard_normal((H, W)), .9); fine /= fine.std()
amp = np.where(xx < corner, 1., .38+.6*step(xx, 1230, 1460))
P = wallT + (g1*.030 - np.clip(s1, 0, 5)*.03)*amp + fine*.012
diff = (oldp - wallT)*wallknown; acc = np.zeros((H, W), np.float32); wt = acc.copy()
for sg in (6, 14, 32, 70, 150):
    for sd in (side, 1-side):
        w = B(wallknown*sd, sg)*sd; acc += B(diff*sd, sg)*sd*(1/sg**2); wt += w*(1/sg**2)
P = (P + acc/(wt+1e-9)).clip(.12, .8)
P = P + .08*np.exp(-np.clip(xx-604-10*np.sin(yy/23), 0, None)/80)*step(yy, 305, 350)*(1-step(yy, 545, 600))*(xx < corner)
P = ink(P, [(1028, 28), (1030, 130), (1027, 240), (1031, 370), (1027, 480), (1029, 625)], 4.5, .1, .75)
win = [(806, 168), (998, 206), (995, 352), (809, 326)]
P = lay_on(P, mask(win), .88+g1*.02)
P = ink(P, [(800, 163), (1004, 202)], 5, .06, .85, smooth=False); P = ink(P, [(1001, 203), (999, 356)], 4, .08, .8, smooth=False); P = ink(P, [(1000, 356), (804, 330), (803, 164)], 4, .1, .8, smooth=False)
P = ink(P, [(901, 188), (900, 340)], 2.4, .3, .6, smooth=False)
P = lay_on(P, mask([(664, 197), (722, 201), (744, 303), (636, 300)]), .62+g1*.03-.12*step(xx, 700, 745)); P = ink(P, [(664, 197), (722, 201), (744, 303)], 2.6, .1, .8, smooth=False); P = ink(P, [(744, 303), (690, 309), (636, 300)], 2.6, .1, .75); P = ink(P, [(692, 309), (694, 332), (712, 336)], 3, .12, .8)

vg, vs = grain(flow(np.full((H, W), 1.52), []), 22); hg, hs = grain(flow(np.full((H, W), .04)+.05*np.sin(yy/30), []), 26)
P = lay_on(P, mask([(560, 562), (636, 549), (694, 568), (716, 640), (720, 922), (540, 940)], 1.5), .15+vg*.035)
for x in range(575, 712, 24): P = lay_on(P, mask([(x, 590), (x+9, 590), (x+12, 800), (x+2, 800)], 1.6), .33+vg*.04)
P = ink(P, [(560, 562), (636, 549), (694, 568), (716, 640), (720, 922)], 3.5, .05, .85)

front = [(996, 616), (1520, 606), (1520, 958), (1400, 925), (1300, 900), (1180, 876), (1000, 856)]
P = lay_on(P, mask([(985, 586), (1190, 578), (1600, 592), (1600, 607), (996, 624)], 1.2), .49+hg*.05-np.clip(hs, 0, 4)*.03)
P = lay_on(P, mask(front, 1.2), .165+hg*.040-np.clip(hs, 0, 4)*.015)
for a, b, t in ((1012, 1090, .27), (1104, 1120, .34), (1296, 1310, .33), (1488, 1504, .36)):
    P = lay_on(P, mask([(a, 634), (min(b, a+15), 634), (min(b, a+15), 905+.0*a), (a, 900)], 1.4)*mask(front, 1), t+vg*.05)
for x0, x1, yb0, yb1 in ((1128, 1286, 836, 868), (1322, 1478, 872, 910)):
    P = ink(P, [(x0, 645), (x1, 642), (x1, yb1), (x0, yb0), (x0, 645)], 3, .03, .85, smooth=False)
    P = ink(P, [(x0+13, 660), (x1-13, 657), (x1-13, yb1-16), (x0+13, yb0-14), (x0+13, 660)], 1.8, .36, .5, smooth=False)
    P = ink(P, [(x0+17, 664), (x1-17, 661)], 2, .04, .7, smooth=False)
for x, y in ((1276, 752), (1332, 760)): P = lay_on(P, (np.hypot(xx-x, yy-y) < 5.5)*1., .5); P = ink(P, [(x-5, y+6), (x+6, y+7)], 2.4, .03, .8)
P = ink(P, [(990, 624), (1200, 620), (1518, 608)], 4.5, .04, .9); P = ink(P, [(985, 586), (1190, 579)], 2.4, .16, .6)
P = ink(P, [(1000, 856), (1180, 876), (1300, 900), (1400, 925), (1520, 958)], 5, .03, .9)

ph = cv2.resize(cv2.imread(S + '/photo/photo.jpg', 0), (W, 1686)).astype(np.float32)/255; ph = np.concatenate([ph, np.zeros((H-1686, W), np.float32)])
fr = [(1290, 449), (1408, 446), (1398, 580), (1272, 584)]
P = lay_on(P, mask(fr), (np.roll(ph, -8, 0)*.80+hg*.025).clip(.08, .8)); P = ink(P, fr+[fr[0]], 3, .06, .85, smooth=False)
P = ink(P, [(1312, 474), (1384, 472), (1377, 552), (1300, 556), (1312, 474)], 2, .1, .7, smooth=False); P = ink(P, [(1272, 584), (1400, 580), (1428, 572)], 4, .07, .7)

sf = [(1149, 533), (1200, 530), (1202, 587), (1152, 590)]
P = lay_on(P, mask(sf), .52+hg*.05); P = lay_on(P, mask([(1160, 544), (1190, 542), (1192, 577), (1162, 579)]), .34+vg*.07); P = ink(P, sf+[sf[0]], 2.6, .07, .85, smooth=False); P = ink(P, [(1166, 574), (1172, 556), (1178, 566), (1188, 549)], 1.8, .1, .7)
P = ink(P, [(1140, 522), (1205, 519)], 2.6, .12, .6); P = lay_on(P, mask([(1208, 548), (1228, 546), (1230, 588), (1210, 590)]), .48+hg*.05); P = ink(P, [(1208, 548), (1228, 546), (1230, 588), (1210, 590), (1208, 548)], 2.2, .1, .8, smooth=False)
P = lay_on(P, mask([(300, 800), (420, 790), (470, 820), (470, 960), (270, 990), (255, 900)], 5), .085+vg*.03+hg*.02)
rail = lambda x: np.interp(x, [0, 100, 170, 300, 520, 716, 1000, 1180, 1300, 1400, 1515, 1600], [1004, 1001, 982, 956, 934, 918, 858, 878, 902, 928, 958, 934])
floor = step(yy-rail(xx), -2, 3)
fa = flow(np.where(xx > 800, .10, -.10)*np.clip((1200-yy)/260, 0, 1).astype(np.float32)+.03*np.sin(xx/60), [])
g2, s2 = grain(fa, 26, 1.3)
depth = yy-rail(xx)
floorT = .50+.09*np.exp(-((xx-1430)/210)**2-((yy-1050)/80)**2)+.05*np.exp(-((xx-120)/200)**2-((yy-1080)/70)**2)-.30*np.exp(-np.clip(depth, 0, None)/17.)-.10*step(yy, 1110, 1200)
F = floorT+g2*.04-np.clip(s2, 0, 5)*.03
leg = pad((old < 2).astype(np.float32))*mask([(150, 740), (225, 900), (205, 950), (165, 1022), (128, 1036), (104, 1024), (118, 960), (90, 740)], 2.5)
R = P.copy()
exist = step(cv2.distanceTransform((man < .02).astype(np.uint8), cv2.DIST_L2, 5), 1, 9)
gc = pad(np.clip((L0-old)/(1-old+1e-3), 0, 1)*lay['ghost'])
hat = mask([(1085, 520), (1085, 330), (1330, 305), (1440, 420), (1445, 560), (1430, 640), (1440, 880), (1400, 925), (1380, 1015), (1232, 1015), (1205, 890), (1130, 860), (1098, 800)], 5)
keepframe = mask([(1170, 120), (1405, 120), (1405, 333), (1392, 334), (1192, 350), (1170, 350)], 2)
echo = np.clip(B(gc, 5)*9, 0, 1)*(1-keepframe); hat = hat*(1-keepframe)
near = cv2.distanceTransform((man < .02).astype(np.uint8), cv2.DIST_L2, 5); wide = mask([(585, 314), (720, 314), (720, 552), (590, 548)], 9)
exist = exist*(1-wide)+step(near, 4, 62)*wide
exist = exist*(1-np.clip(hat+echo, 0, 1))
exist = np.where(yy < 1038, exist, 0)
R = R*(1-exist)+oldp*exist
R = R*(1-floor*(1-leg))+F*floor*(1-leg)
R = lay_on(R, star*0, 0)
R = ink(R, [(1000, 858), (1180, 878), (1300, 902), (1400, 928), (1515, 958), (1600, 936)], 4, .03, .8)

outer = curve([(426, 1215), (429, 930), (432, 825), (437, 768), (448, 716), (471, 672), (502, 640), (542, 619), (592, 611), (690, 606), (785, 604), (880, 607), (985, 611), (1034, 619), (1070, 636), (1096, 664), (1112, 702), (1124, 748), (1131, 800), (1135, 850), (1137, 930), (1140, 1215)], 400)
hole = curve([(503, 1215), (506, 800), (512, 755), (531, 712), (561, 685), (602, 675), (690, 671), (785, 669), (880, 671), (972, 676), (1012, 686), (1042, 712), (1060, 755), (1066, 800), (1069, 1215)], 300)
hm = mask(hole, 1)
ch = mask(outer, 1)*(1-hm); seen = exist*0
back = .57-.15*step(xx, 640, 1060)-.34*step(yy, 830, 1190)+vg*.022-np.clip(vs, 0, 4)*.03
for x in range(560, 1060, 62): back = back-.16*np.exp(-((xx-x-2*np.sin(yy/37))/2.4)**2)
back = back-.22*np.exp(-np.clip(cv2.distanceTransform((hm > .5).astype(np.uint8), cv2.DIST_L2, 5)/K, 0, 60)/9)
R = lay_on(R, hm*(1-seen), back); R = lay_on(R, ch*(1-seen), .045+vg*.014); R = ink(R, outer[62:176]+np.array([9, 3]), 3.2, .62, .75, 3); R = ink(R, outer[70:120]+np.array([17, 6]), 1.6, .4, .5, 2); R = ink(R, hole, 2.4, .03, .7, 2)
R = R*(1-seen)+(ink(R, outer[60:200], 2.2, .5, .35, 2))*seen*0+R*seen
R = np.where(seen > .98, R*(1-seen)+oldp*seen, R).clip(0, 1).astype(np.float32)

ref = L.copy()
J = [cv2.Sobel(B(L0, 2), cv2.CV_32F, *d) for d in ((1, 0), (0, 1))]
q = [B(v, 9)[H0-60:H0-10].mean(0) for v in (J[0]*J[0], J[0]*J[1], J[1]*J[1])]
th = .5*np.arctan2(2*q[1], q[0]-q[2])+np.pi/2; slope = np.clip(np.cos(th)/np.where(np.abs(np.sin(th)) < .25, .25*np.sign(np.sin(th)+1e-6), np.sin(th)), -.9, .9)
slope = cv2.GaussianBlur((slope*q[0]).reshape(1, -1).astype(np.float32), (0, 1), 26)[0]/(cv2.GaussianBlur(q[0].reshape(1, -1).astype(np.float32), (0, 1), 26)[0]+1e-6) if False else np.convolve(slope*(q[0]+q[2]), np.ones(61), 'same')/np.convolve(q[0]+q[2]+1e-6, np.ones(61), 'same')
mx, my = np.zeros((H, W), np.float32), np.zeros((H, W), np.float32); px = np.arange(W, dtype=np.float32)
for y in range(H0-14, H): mx[y] = np.arange(W)-np.interp(np.arange(W), np.arange(W)+slope*(y-(H0-14)), slope)*(y-(H0-14)); my[y] = H0-14-6*np.abs(np.sin((y-H0+14)/37))
flip = cv2.remap(L0, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)+B(rng.standard_normal((H, W)), 1.2)*.09
ref = np.where(yy*K > H0-14, flip, ref)*(1-.72*step(yy, 985, 1185)); 
mm = man.copy(); edge = man0[H0-12]
for y in range(H0-12, H):
    d = (y-(H0-12))/K; row = np.interp(np.arange(W)/K-790, (np.arange(W)/K-790)*(1+d*.00042), edge); mm[y] = row
brow = curve([(1742,512),(1741,528),(1734,541),(1727,552),(1728,568),(1729,582),(1726,594),(1718,603),(1717,613),(1722,627),(1732,640),(1739,654),(1744,667),(1753,678),(1761,690),(1767,707),(1770,725)], 400)
mm = mm*(1-mask(np.concatenate([brow, [(1800,725),(1800,512)]])/K, .9))
beast = np.array([(-40,232),(-34,176),(-6,140),(24,112),(48,88),(82,60),(118,36),(152,20),(188,12),(218,17),(243,31),(258,47),(262,30),(256,8),(272,20),(284,44),(296,40),(300,20),(310,36),(314,56),(334,66),(356,72),(378,82),(396,88),(408,98),(406,110),(392,113),(388,130),(379,113),(366,112),(352,111),(347,124),(338,111),(322,112),(306,118),(318,130),(332,134),(337,121),(345,136),(360,141),(372,143),(378,128),(386,146),(394,155),(386,165),(362,166),(334,161),(308,154),(292,158),(286,176),(300,192),(322,208),(344,214),(352,226),(336,223),(330,232),(318,225),(308,232),(290,228),(272,212),(256,192),(244,196),(240,212),(252,226),(236,223),(228,232),(214,226),(206,206),(196,182),(168,176),(138,182),(122,196),(118,212),(134,228),(116,224),(106,232),(90,226),(84,204),(72,188),(48,196),(40,214),(50,230),(20,232)], np.float32)
def shadow(cx, cy, sx, sy, shear):
    p = curve(np.concatenate([beast, beast[:1]]), 1500); hump = (p[:, 1] < 130) & (p[:, 0] < 262)
    nrm = np.gradient(p, axis=0); nrm = np.stack([nrm[:, 1], -nrm[:, 0]], 1)/np.linalg.norm(nrm, axis=1)[:, None].clip(1e-3)
    spike = np.abs(((np.arange(len(p))*.083+np.convolve(rng.normal(0, .5, len(p)+30), np.ones(31)/31, 'valid')*3) % 1)-.25)
    p = p+nrm*((spike*15-2)*hump+rng.normal(0, .3, len(p)))[:, None]+np.stack([-spike*9*hump, 0*spike], 1)
    q = np.stack([cx+p[:, 0]*sx+(p[:, 1]-232)*shear, cy+(p[:, 1]-232)*sy], 1); return mask(q, .8), q
bm, bq = shadow(1236, 1168, 1.02, 1.0, -.12)
far = step(yy, 930, 1170); bm = B(bm, 5)*(1-far)+B(bm, 1.6)*far
fa2 = flow(np.full((H, W), .25), [(1430, 1040, 150, 1, .1)]); g3, s3 = grain(fa2, 16)
bm = np.clip(bm*(1+g3*.05), 0, 1)
np.savez(S + '/work/beast.npz', m=bm.astype(np.float32), tex=(g3*.02).astype(np.float32))
np.savez(S + '/work/scene.npz', room=R, man_ref=ref.astype(np.float32), man=mm.astype(np.float32), floor=floor.astype(np.float32), rail=rail(np.arange(W)/K).astype(np.float32))
comp = (R*(1-bm*.9)+.035*bm*.9)*(1-mm)+ref*mm
v = lambda a: cv2.resize((a.clip(0, 1)*255).astype(np.uint8), (1500, 1116), interpolation=cv2.INTER_AREA)
cv2.imwrite(S + '/ref/scene_room.png', v(R)); cv2.imwrite(S + '/ref/scene_comp.png', v(comp))
