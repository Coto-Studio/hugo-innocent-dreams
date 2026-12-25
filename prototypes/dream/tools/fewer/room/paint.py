import sys; C, S = sys.argv[1:3]; R = C+'/room'; sys.argv = ['x', S, '.02', 'x', 'none', '13']; sys.path.insert(0, C)
from core import *; import common as cm, eng, depth as dm, json
from scipy.spatial import cKDTree
z = np.load(R+'/data/goal.npz'); d = np.load(R+'/data/design.npz'); LUMA = np.array([.299, .587, .114], np.float32); G = lambda a, s: cv2.GaussianBlur(a, (0, 0), s); yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)/1.6
proto = cm.load_proto(C+'/data/proto.js'); room = proto['room']; before = eng.call(room, room[:, 9], 0)[..., :3]
src = open(C+'/data/proto.js').read(); ramp = np.array(json.loads(src[src.index('{'):src.rindex('}')+1])['ramp']); tone = lambda t: np.stack([np.interp(t, np.linspace(0, 1, 9), ramp[:, i]) for i in range(3)], -1).astype(np.float32)
def poly(pts, soft):
    m = np.zeros((H, W), np.uint8); cv2.fillPoly(m, [(np.array(pts, np.float32)*1.6).astype(np.int32)], 255, cv2.LINE_AA); return G(m/255., soft).astype(np.float32)[..., None]
spread = np.ptp(before-tone(before @ LUMA), axis=-1); vivid = cv2.morphologyEx((G(spread.astype(np.float32), 3) > .13).astype(np.uint8), cv2.MORPH_CLOSE, np.ones((31, 31), np.uint8)); vivid[:, :1200] = 0; vivid[int(620*1.6):] = 0
n, lab, st, _ = cv2.connectedComponentsWithStats(vivid); big = np.isin(lab, [i for i in range(1, n) if st[i, 4] > 9000]); print('colored areas', [st[i].tolist() for i in range(1, n) if st[i, 4] > 9000])
pic = G(cv2.dilate(big.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(np.float32), 1.)[..., None]; calm = (~cv2.dilate(big.astype(np.uint8), np.ones((25, 25), np.uint8)).astype(bool)).astype(np.float32)[..., None]
shift = before-tone(before @ LUMA); glow = G(shift*calm, 34)/(G(calm, 34)[..., None]+1e-3); base = np.median(glow[int(300*1.6):int(500*1.6), int(100*1.6):int(300*1.6)].reshape(-1, 3), 0); warm = np.clip(glow-base, -.2, .2); warm *= np.clip((np.ptp(warm, axis=-1, keepdims=True)-.012)/.03, 0, 1)
def color(a): t = (a @ LUMA)[..., None]; return ((a+warm*np.clip(t*2, 0, 1))*(1-pic)+before*pic).clip(0, 1).astype(np.float32)
goal, behind = color(z['room']), color(z['behind']); body = z['body']; np.savez(C+'/data/target.npz', room=goal, behind=behind); v = lambda a: cv2.resize((a[..., :3].clip(0, 1)*255).astype('u1')[..., ::-1], (1600, 1190), interpolation=cv2.INTER_AREA); cv2.imwrite(R+'/shots/target.png', v(goal))
FULL = [(34, (150., 80.), 2, 3), (18, (110., 50.), 3, 5), (10, (80., 36., 16.), 4, 8), (5.5, (56., 26., 11.), 5, 10), (3.2, (42., 20., 8.), 6, 12), (1.9, (34., 16., 7.), 8, 12), (1.25, (26., 12., 5.), 5, 12)]
def lay(T, m, seed, spill):
    inside = (m > .5).astype(np.float32); away = cv2.distanceTransform((m < .5).astype(np.uint8), cv2.DIST_L2, 5); TT = np.where(inside > 0, T, -1).astype(np.float32)
    C0 = np.where(inside > 0, T+np.where(T > .5, -.7, .7), -1).astype(np.float32); return paint(C0, TT, np.where(inside > 0, .9, np.where(away > 2, spill, 2.5)).astype(np.float32), inside, FULL, TAU, False, seed)
all_ = np.ones((H, W), np.float32); ground = lay(G(behind @ LUMA, .6), all_, 70, 25.); chair = lay(goal @ LUMA, (body > .5).astype(np.uint8), 90, 40.); print('ground', len(ground), 'chair', len(chair))
D = dm.depth(d['rail'], d['floor']); seat = poly([(1244, 640), (1330, 640), (1346, 580), (1376, 580), (1372, 800), (1354, 985), (1300, 985), (1236, 955), (1090, 950), (1090, 640), (1180, 622)], 5)[..., 0]; D = D*(1-seat)+.60*seat; hung = poly([(496, 692), (668, 692), (676, 1086), (490, 1086)], 4)[..., 0]; D = D*(1-hung)+.64*hung
bodyD = (.80-.10*np.clip((xx*1.6-700)/1100, 0, 1)+.07*np.clip((yy-800)/390, 0, 1)).astype(np.float32)
def pack(st, d, pic):
    at = lambda a, t: a[np.clip((st[:, 1]+np.sin(st[:, 2])*st[:, 3]*t).astype(int), 0, H-1), np.clip((st[:, 0]+np.cos(st[:, 2])*st[:, 3]*t).astype(int), 0, W-1)]; soft = [G(pic, s) for s in (1, 4, 14)]; k = np.digitize(st[:, 5], [3, 12])
    rgb = np.stack([np.mean([at(s, t) for t in (-.5, 0, .5)], 0) for s in soft])[k, np.arange(len(st))]; rgb = rgb*(st[:, 6]/np.maximum(rgb @ LUMA, .02))[:, None].clip(.4, 2.5); return np.column_stack([st[:, :6], rgb.clip(0, 1), at(d, 0)]).astype(np.float32)
P = np.concatenate([pack(ground, D, behind), pack(chair, bodyD, goal)]); nb = len(ground); full = lambda a: np.dstack([a, np.ones((H, W), np.float32)]).astype(np.float32)
from opt import Layer, Adam, refine
L = Layer('room', P[:1], views=[(0, 0, 0)]); L.targets = [full(behind)]; bg = P[:nb].copy(); print('behind', L.psnr(bg)); refine(L, bg, Adam(nb), 90, .9, .2); print('  ->', L.psnr(bg)); P[:nb] = bg
L.targets = [full(goal)]; print('with chair', L.psnr(P)); ad = Adam(len(P)-nb); top = P[nb:].copy()
for q in range(40): ad.step(top, L.grad(np.concatenate([bg, top]), 0)[1][nb:], .6)
P[nb:] = top; print('  ->', L.psnr(P), len(P)); np.savez(C+'/data/ref2.npz', room=P, **{n: proto[n] for n in ('shadow', 'ghost', 'man')})
I = eng.call(P, P[:, 9], 0); full_ = (I[..., :3].clip(0, 1)*255).astype('u1')[..., ::-1]; cv2.imwrite(R+'/shots/painted_full.png', full_); cv2.imwrite(R+'/shots/painted.png', v(I)); cv2.imwrite(R+'/shots/moved.png', v(eng.call(P, P[:, 9], 0, view=(.12, .9, -.6))))
