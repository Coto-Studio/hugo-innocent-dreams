from core import *
FULL = [(60,(200.,110.),2,2),(34,(150.,80.),2,3),(18,(110.,50.),3,5),(10,(80.,36.,16.),4,8),(5.5,(56.,26.,11.),5,10),(3.2,(42.,20.,8.),6,12),(1.9,(34.,16.,7.),8,12),(1.25,(26.,12.,5.),6,12)]
CHALK = [(4.,(30.,16.,8.),5,14),(2.6,(28.,14.,7.),7,14),(1.8,(22.,11.,6.),9,14),(1.2,(16.,8.,4.),9,12)]
one = np.ones((H, W), np.float32); t0 = time.time()
opposite = lambda T: (T + np.where(T > .5, -.7, .7)).astype(np.float32)
comp = room_t*(1-man)+man_ref*man
if STAGE == 'room':
    hid = cv2.erode((man > .5).astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (61,61)))
    T = room_t; st = paint(opposite(T), T, np.where(hid > 0, .4, .8).astype(np.float32), one, FULL[:-1]+[(1.25,(26.,12.,5.),3,10)], TAU, False, 1)
if STAGE == 'man':
    core_px = (man > .97).astype(np.uint8); core_px = cv2.erode(core_px, np.ones((3, 3), np.uint8))
    _, lab = cv2.distanceTransformWithLabels(1-core_px, cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
    look = np.zeros(lab.max()+1, np.float32); look[lab[core_px > 0]] = man_ref[core_px > 0]
    comp = np.where(core_px > 0, man_ref, look[lab]).astype(np.float32)
    away = cv2.distanceTransform((man < .5).astype(np.uint8), cv2.DIST_L2, 5)
    face = np.zeros((H, W), np.float32); cv2.ellipse(face, (int(1010*k), int(560*k)), (int(170*k), int(230*k)), -8, 0, 360, 1., -1)
    T = comp; mm = (man > .5).astype(np.float32); out = 1-cv2.dilate(mm, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3,3)))
    off = np.float32(-1); st = paint(np.where(man > .5, opposite(T), off).astype(np.float32), np.where(man > .5, T, off).astype(np.float32), np.where(man > .5, .95 + cv2.GaussianBlur(face, (0,0), 40)*1.1, np.where(away > 2.5, 40., 2.5)).astype(np.float32), mm, FULL[1:], TAU, False, 500)
if STAGE == 'ghost':
    T = np.load(S + '/work/ghost_alpha.npz')['g']; st = paint(np.zeros((H, W), np.float32), T, one*1.5, (T > .02).astype(np.float32), CHALK, TAU*.32, True, 900)
if STAGE == 'beast':
    T = (np.load(S + '/work/beast_right.npz')['m']*.93).astype(np.float32); rng = np.random.default_rng(1700); rows = []
    deep = cv2.distanceTransform((T > .12).astype(np.uint8), cv2.DIST_L2, 5); soft = cv2.GaussianBlur(deep, (0, 0), 14); gy, gx = np.gradient(soft)
    for gap, r0, r1 in ((30, 34, 46), (22, 22, 32), (18, 14, 20)):
        for y in np.arange(0, H, gap):
            for x in np.arange(0, W, gap):
                px, py = x+rng.uniform(0, gap), y+rng.uniform(0, gap); ix, iy = min(int(px), W-1), min(int(py), H-1); d = deep[iy, ix]
                if d < 4: continue
                r = min(rng.uniform(r0, r1), max(9., d*1.1)); h = min(r*rng.uniform(1.8, 2.8), max(20., d*2.4)); edge = np.clip(1-d/70, 0, 1)
                a = math.atan2(gx[iy, ix], -gy[iy, ix]); a = (a+math.pi/2) % math.pi-math.pi/2; rows.append((px, py, (a*edge+rng.normal(0, .12)) % math.pi, h, rng.uniform(-.12, .12), r, .3))
    st = np.array(rows, np.float64)
print(STAGE, len(st), round(time.time()-t0, 1))
screen = STAGE in ('ghost', 'beast')
base = room_t if STAGE == 'man' else np.zeros((H, W), np.float32)
from fit import refit
C = refit(st, T, base.astype(np.float32), screen, man if STAGE == 'man' else None)
np.savez(S + f'/work/{OUT}_{STAGE}.npz', st=st, C=C)
d = (C-T)*(man if STAGE == 'man' else 1); print(STAGE, 'PSNR', round(float(-10*np.log10((d*d).sum()/(man.sum() if STAGE == 'man' else d.size))), 2), round(time.time()-t0, 1))
