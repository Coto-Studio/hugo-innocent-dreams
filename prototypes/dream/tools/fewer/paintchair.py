import sys; HERE, S = sys.argv[1:3]; sys.argv = ['x', S, '.02', 'x', 'none', '14']; sys.path.insert(0, HERE)
from core import *; import common as cm, eng, depth as dm
z = np.load(HERE+'/data/chair.npz'); old = np.load(S+'/work/scene.npz')['room']; bz = np.load(HERE+'/data/behind.npz')
new, behind, body = z['room'], z['behind'], z['body']; proto = cm.load_proto(HERE+'/data/proto.js'); room = proto['room']
E = lambda r: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2*r+1, 2*r+1))
yy, xx = np.mgrid[0:H, 0:W]; near = (xx > 640) & (xx < 1960) & (yy > 860)
diff = ((np.abs(cv2.GaussianBlur(new-old, (0, 0), 2)) > .02) & near).astype(np.uint8); diff = cv2.morphologyEx(diff, cv2.MORPH_OPEN, E(3)); diff = cv2.morphologyEx(diff, cv2.MORPH_CLOSE, E(12))
zone = cv2.dilate(np.maximum(diff, (body > .05).astype(np.uint8)), E(16)); print('zone share', zone.mean().round(3))
share = 0
for t in np.linspace(-.8, .8, 9):
    px = room[:, 0]+np.cos(room[:, 2])*room[:, 3]*t; py = room[:, 1]+np.sin(room[:, 2])*room[:, 3]*t; share = share+zone[np.clip(py.astype(int), 0, H-1), np.clip(px.astype(int), 0, W-1)]/9
gone = share > .34; keep = room[~gone]; print('old strokes replaced', int(gone.sum()), 'kept', len(keep))
under = eng.call(keep, keep[:, 9], 0)[..., :3]; LUMA = np.array([.299, .587, .114], np.float32); one = np.ones((H, W), np.float32)
FULL = [(34, (150., 80.), 2, 3), (18, (110., 50.), 3, 5), (10, (80., 36., 16.), 4, 8), (5.5, (56., 26., 11.), 5, 10), (3.2, (42., 20., 8.), 6, 12), (1.9, (34., 16., 7.), 8, 12), (1.25, (26., 12., 5.), 5, 12)]
def lay(T, m, seed, spill):
    inside = (m > .5).astype(np.float32); away = cv2.distanceTransform((m < .5).astype(np.uint8), cv2.DIST_L2, 5)
    C0 = np.where(inside > 0, T+np.where(T > .5, -.7, .7), -1).astype(np.float32); TT = np.where(inside > 0, T, -1).astype(np.float32)
    WT = np.where(inside > 0, .9, np.where(away > 2, spill, 2.5)).astype(np.float32); st = paint(C0, TT, WT, inside, FULL, TAU, False, seed)
    q = np.column_stack([st[:, :6], st[:, 6], st[:, 6], st[:, 6], st[:, 6]*0]); C1 = eng.call(q, q[:, 9], 0, base=np.dstack([np.where(inside > 0, C0, TT)]*4).astype(np.float32))[..., 0].astype(np.float32)
    return np.concatenate([st, paint(C1, TT, WT, inside, FULL[2:5], TAU, False, seed+5)])
ground = lay(behind, zone, 70, 25.); chair = lay(new, (body > .5).astype(np.uint8), 90, 40.); print('ground', len(ground), 'chair', len(chair))
from scipy.spatial import cKDTree
src = open(HERE+'/data/proto.js').read(); import json; ramp = np.array(json.loads(src[src.index('{'):src.rindex('}')+1])['ramp'])
tone = lambda t: np.stack([np.interp(t, np.linspace(0, 1, 9), ramp[:, i]) for i in range(3)], -1)
flat = room[(room[:, 5] < 30) & (np.ptp(room[:, 6:9], axis=1) < .25)]; tint = flat[:, 6:9]-tone(flat[:, 6:9] @ LUMA); tree = cKDTree(flat[:, :2])
D = dm.depth(bz['rail'], bz['floor']); bodyD = (.80-.10*np.clip((xx-700)/1100, 0, 1)+.07*np.clip((yy/1.6-800)/390, 0, 1)).astype(np.float32)
def pack(st, d):
    _, i = tree.query(st[:, :2], k=3); rgb = (tone(st[:, 6])+tint[i].mean(1)).clip(0, 1); at = lambda a: a[np.clip(st[:, 1].astype(int), 0, H-1), np.clip(st[:, 0].astype(int), 0, W-1)]
    return np.column_stack([st[:, :6], rgb, at(d)]).astype(np.float32)
out = np.concatenate([keep, pack(ground, D), pack(chair, bodyD)]); print('room strokes', len(room), '->', len(out))
from opt import Layer, Adam, refine
o = room; before = eng.call(o, o[:, 9], 0); gy, gx = np.mgrid[0:H:16, 0:W:16]; _, i = tree.query(np.column_stack([gx.ravel(), gy.ravel()]), k=14)
wash = cv2.resize(tint[i].mean(1).reshape(gx.shape+(3,)).astype(np.float32), (W, H), interpolation=cv2.INTER_CUBIC); a = cv2.GaussianBlur((cv2.erode(zone, E(10)) > 0).astype(np.float32), (0, 0), 9)[..., None]
paper = lambda t: np.dstack([(tone(t)+wash).clip(0, 1)*a+before[..., :3]*(1-a), np.ones((H, W))]).astype(np.float32)
goal = paper(new); np.save(HERE+'/data/goal_room.npy', goal[..., :3].astype(np.float16)); nb = len(keep)+len(ground)
L = Layer('room', out[:1], views=[(0, 0, 0)]); L.targets = [paper(behind)]; bg = out[:nb].copy(); print('behind', L.psnr(bg)); refine(L, bg, Adam(nb), 80, .8, .15); print('  ->', L.psnr(bg)); out[:nb] = bg
L.targets = [goal]; print('with chair', L.psnr(out)); ad = Adam(len(out)-nb); top = out[nb:].copy()
for q in range(30): ad.step(top, L.grad(np.concatenate([bg, top]), 0)[1][nb:], .5); 
out[nb:] = top; print('  ->', L.psnr(out))
np.savez(HERE+'/data/ref2.npz', room=out, **{n: proto[n] for n in ('shadow', 'ghost', 'man')}); np.save(HERE+'/data/zone.npy', zone)
v = lambda a: cv2.resize((a[..., :3].clip(0, 1)*255).astype('u1')[..., ::-1], (1280, 952), interpolation=cv2.INTER_AREA)
I = eng.call(out, out[:, 9], 0); cv2.imwrite(HERE+'/shots/ref2_room.png', v(I)); cv2.imwrite(HERE+'/shots/ref2_man.png', v(eng.call(proto['man'], proto['man'][:, 9], 0, base=I)))
cv2.imwrite(HERE+'/shots/ref2_room_moved.png', v(eng.call(out, out[:, 9], 0, view=(.12, .9, -.6))))
