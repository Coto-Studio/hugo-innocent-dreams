import cv2, numpy as np, sys
S = sys.argv[1]
im = cv2.imread(S + '/ref/bg1.jpg').astype(np.float32) / 255
H, W = im.shape[:2]
L = im @ np.array([.114, .587, .299], np.float32)
k = W / 1600
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32) / k

man = cv2.imread(S + '/ref/fg1.png', 0).astype(np.float32) / 255
ramp_x = np.arange(0, 1.0001, .05)
ramp = np.stack([np.interp(L, ramp_x[:-1] + .025, np.array([im[(L >= a) & (L < a + .05)].mean(0)[c] for a in ramp_x[:-1]])) for c in range(3)], -1)
chroma = cv2.GaussianBlur((im[..., 0] - im[..., 2]) - (ramp[..., 0] - ramp[..., 2]), (0, 0), 6)

poly = np.array([[1105,330],[1180,312],[1330,310],[1400,350],[1500,470],[1500,560],[1450,640],[1440,900],[1380,1015],[1230,1015],[1200,860],[1165,770],[1170,640],[1125,480]], np.float32) * k
gm = np.zeros((H, W), np.uint8); cv2.fillPoly(gm, [poly.astype(np.int32)], 255)
gsoft = cv2.GaussianBlur(gm.astype(np.float32) / 255, (0, 0), 14) * (1 - man)

el = lambda n: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (n, n))
op = cv2.morphologyEx(L, cv2.MORPH_OPEN, el(27))
op = cv2.GaussianBlur(op, (0, 0), 3)
op = np.minimum(op, L)
hat = np.zeros((H, W), np.uint8)
cv2.ellipse(hat, (int(1290*k), int(465*k)), (int(125*k), int(112*k)), 25, 0, 360, 255, -1)
hat = cv2.GaussianBlur(hat.astype(np.float32)/255, (0, 0), 12)
plate = L * (1 - gsoft) + op * gsoft

star = np.zeros((H, W), np.uint8)
cv2.circle(star, (int(1530*k), int(970*k)), int(40*k), 255, -1)
hole = ((cv2.dilate(man, el(13)) > .05) | (star > 0)).astype(np.uint8) * 255
sm = cv2.resize((plate*255).clip(0,255).astype(np.uint8), (W//4, H//4), interpolation=cv2.INTER_AREA)
hs = cv2.dilate(cv2.resize(hole, (W//4, H//4), interpolation=cv2.INTER_NEAREST), el(5))
fill = cv2.inpaint(sm, hs, 9, cv2.INPAINT_TELEA)
fill = cv2.resize(fill, (W, H), interpolation=cv2.INTER_CUBIC).astype(np.float32) / 255
hsoft = cv2.GaussianBlur(hole.astype(np.float32)/255, (0, 0), 2)
hsoft = np.maximum(hsoft, hole/255.)
plate = plate * (1 - hsoft) + fill * hsoft
target = L.copy()
s = cv2.GaussianBlur((star>0).astype(np.float32), (0,0), 2); s = np.maximum(s, star/255.)
target = target*(1-s) + plate*s
np.savez(S + '/work/plates.npz', L=target.astype(np.float32), plate=plate.astype(np.float32), man=man, ghost=gsoft.astype(np.float32), hole=hole)
v = lambda a: cv2.resize((np.clip(a,0,1)*255).astype(np.uint8), (1000, 650), interpolation=cv2.INTER_AREA)
cv2.imwrite(S + '/ref/plates.png', np.vstack([np.hstack([v(target), v(plate)]), np.hstack([v((L-plate)*2*gsoft), v(chroma*4+.5)])]))
