from core import *
rng = np.random.default_rng(41); yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); one = np.ones((H, W), np.float32)
B = lambda a, s: cv2.GaussianBlur(a.astype(np.float32), (0, 0), s)
LUMA = np.array([.299, .587, .114], np.float32)
hexes = lambda *v: np.array([[int(h[i:i+2], 16) for i in (0, 2, 4)] for h in v], np.float32)/255
mix = lambda a, b, t: a*(1-t[..., None])+b*t[..., None]
step = lambda v, a, b: np.clip((v-a)/(b-a), 0, 1)**2*(3-2*np.clip((v-a)/(b-a), 0, 1))
def cloud(sx, sy, seed):
    r = np.random.default_rng(seed); n = sum(w*(lambda a: a/a.std())(cv2.GaussianBlur(r.standard_normal((H, W)).astype(np.float32), (0, 0), sigmaX=sx*f, sigmaY=sy*f)) for f, w in ((1, 1.), (.5, .55), (.25, .3)))
    return n/n.std()
def ramp(v, stops, colors):
    return np.stack([np.interp(v, stops, colors[:, i]) for i in range(3)], -1).astype(np.float32)
def quad(pts, soft):
    m = np.zeros((H, W), np.uint8); cv2.fillPoly(m, [np.round(np.array(pts, np.float32)*16).astype(np.int32)], 255, cv2.LINE_AA, 4); return B(m/255., soft)
def sky(x0, y0, w, h, scale, seed):
    u, v = (xx-x0)/w, (yy-y0)/h; a = cloud(46*scale, 15*scale, seed); b = cloud(30*scale, 9*scale, seed+1); lean = v+.10*a+.05*np.sin(u*5)
    c = ramp(lean, [0, .16, .34, .52, .72, .9, 1.05], hexes('2f6fd0', '5a8fe6', 'b58be0', 'f0708c', 'ff7a45', 'ffb52e', 'ffe08a'))
    c = mix(c, ramp(v, [0, .3, .6, 1], hexes('ff9a5c', 'ff6f61', 'ffb347', 'fff0b8')), step(b, .15, 1.0)*.92)
    c = mix(c, ramp(v, [0, .5, 1], hexes('ffe2b0', 'ffd9a0', 'fff6d6')), step(b, 1.05, 1.9)*.9)
    return mix(c, ramp(v, [0, .5, 1], hexes('3a3f9e', 'b3245a', 'd1432f')), step(-b, .75, 1.7)*.7)
SPOTS = dict(
    sky=dict(at=quad([(1289,282),(1312,288),(1440,305),(1597,330),(1595,563),(1291,521)], 1.2)*step(room_t, .55, .78), color=sky(1289, 282, 308, 262, 1., 3), plan=[(20,(80.,44.),4,6),(11,(60.,30.),5,9),(6.5,(44.,22.,11.),6,11),(3.8,(30.,15.,8.),7,12),(2.3,(20.,10.,6.),7,12)]))
from fit import refit
for name, spot in SPOTS.items():
    at, color = spot['at'], spot['color'].astype(np.float32); inside = (at > .5).astype(np.float32); T = (color @ LUMA).astype(np.float32)
    away = cv2.distanceTransform((at < .5).astype(np.uint8), cv2.DIST_L2, 5); out = np.float32(-1)
    st = paint(np.where(inside > 0, T+np.where(T > .5, -.7, .7), out).astype(np.float32), np.where(inside > 0, T, out).astype(np.float32), np.where(inside > 0, 1.2, np.where(away > 2, 40., 3.)).astype(np.float32), inside, spot['plan'], TAU, False, 60)
    refit(st, T, one*0, False, inside); rgb = np.zeros((len(st), 3))
    for t in (-.6, -.3, 0, .3, .6):
        px = st[:, 0]+np.cos(st[:, 2])*st[:, 3]*t; py = st[:, 1]+np.sin(st[:, 2])*st[:, 3]*t; rgb += color[np.clip(py.astype(int), 0, H-1), np.clip(px.astype(int), 0, W-1)]/5
    rgb = np.clip(rgb*np.clip(st[:, 6]/(rgb @ LUMA+1e-3), .75, 1.3)[:, None], 0, 1)
    np.savez(f'{S}/work/{OUT}_{name}.npz', st=st, rgb=rgb); print(name, len(st))
window = SPOTS['sky']; frame = quad([(1953,319),(2162,289),(2167,472),(1956,491)], 1.2)
np.savez(f'{S}/work/tints.npz', window=window['at'].astype(np.float32), sky=window['color'].astype(np.float32), frame=frame.astype(np.float32), dusk=(sky(1953, 268, 214, 236, .62, 9)*np.array([1., .94, .80])).astype(np.float32))
