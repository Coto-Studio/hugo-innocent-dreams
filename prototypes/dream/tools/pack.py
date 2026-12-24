import json, base64, gzip, sys, math, numpy as np, numba as nb
SRC, DST = sys.argv[1:3]
src = open(SRC).read(); o = json.loads(src[src.index('{'):src.rindex('}')+1])
raw = base64.b64decode(o['data']); n = sum(l['count'] for l in o['layers']); W, H = o['width'], o['height']
x, y = np.frombuffer(raw, np.uint16, 2*n).reshape(2, n)/16.; b = np.frombuffer(raw, np.uint8, offset=4*n).reshape(7, n).astype(float)
angle, half, bend, radius, tone, depth, fleck = b
@nb.njit(cache=True)
def before(x, y, a, h, bd, r, W, H):
    last = np.full((H//2+1, W//2+1), -1, np.int32); src, dst = [], []; seen = np.full(len(x), -1, np.int32)
    for i in range(len(x)):
        ca, sa = math.cos(a[i]), math.sin(a[i]); rr = r[i]*1.3+4; reach = h[i]+rr+abs(bd[i])
        x0, x1 = max(0, int((x[i]-reach)/2)), min(W//2, int((x[i]+reach)/2)+1); y0, y1 = max(0, int((y[i]-reach)/2)), min(H//2, int((y[i]+reach)/2)+1)
        for v in range(y0, y1+1):
            for u in range(x0, x1+1):
                dx, dy = u*2-x[i], v*2-y[i]; p, q = dx*ca+dy*sa, -dx*sa+dy*ca
                if abs(p) > h[i]+3 or abs(q+bd[i]*(p/h[i])**2) > rr: continue
                k = last[v, u]
                if k >= 0 and k != i and seen[k] != i: seen[k] = i; src.append(k); dst.append(i)
                last[v, u] = i
    return np.array(src), np.array(dst)
@nb.njit(cache=True)
def walk(x, y, src, dst, W, H, C=32):
    n = len(x); need = np.zeros(n, np.int32); start = np.zeros(n+1, np.int64)
    for k in range(len(src)): need[dst[k]] += 1; start[src[k]+1] += 1
    start = np.cumsum(start); fill = start.copy(); after = np.zeros(len(src), np.int32)
    for k in range(len(src)): after[fill[src[k]]] = dst[k]; fill[src[k]] += 1
    gw, gh = W//C+1, H//C+1; head = np.full((gh, gw), -1, np.int32); nxt = np.full(n, -1, np.int32); out = np.zeros(n, np.int32)
    def cell(i): return min(max(int(y[i])//C, 0), gh-1), min(max(int(x[i])//C, 0), gw-1)
    for i in range(n):
        if need[i] == 0: c = cell(i); nxt[i] = head[c]; head[c] = i
    px, py = 0., 0.
    for m in range(n):
        cx, cy = min(int(px)//C, gw-1), min(int(py)//C, gh-1); best, bd = -1, 1e18; ring = 0
        while ring < max(gw, gh):
            for v in range(max(0, cy-ring), min(gh, cy+ring+1)):
                edge = abs(v-cy) == ring
                for u in range(max(0, cx-ring), min(gw, cx+ring+1)):
                    if not edge and abs(u-cx) != ring: continue
                    k = head[v, u]
                    while k >= 0:
                        d = (x[k]-px)**2+(y[k]-py)**2
                        if d < bd: bd, best = d, k
                        k = nxt[k]
            if best >= 0 and bd <= (ring*C)**2: break
            ring += 1
        c = cell(best); k = head[c]
        if k == best: head[c] = nxt[best]
        else:
            while nxt[k] != best: k = nxt[k]
            nxt[k] = nxt[best]
        out[m] = best; px, py = x[best], y[best]
        for e in range(start[best], start[best+1]):
            j = after[e]; need[j] -= 1
            if need[j] == 0: c = cell(j); nxt[j] = head[c]; head[c] = j
    return out
A = angle/256*math.pi; hl = 2*210**(half/255); B = (bend-128)/127*.6*hl; R = .9*(80/.9)**(radius/255)
order = []; i = 0
for l in o['layers']:
    s = slice(i, i+l['count']); src, dst = before(x[s], y[s], A[s], hl[s], B[s], R[s], W, H); w = walk(x[s], y[s], src, dst, W, H)
    pos = np.empty(len(w), int); pos[w] = np.arange(len(w)); assert (pos[src] < pos[dst]).all() and len(set(w)) == l['count']
    order.append(i+w); print(l['name'], 'links', len(src), 'typical step', np.median(np.hypot(np.diff(x[s][w]), np.diff(y[s][w]))).round(1)); i += l['count']
order = np.concatenate(order)
ramp = np.array(o['ramp']); t = tone/255; stop = t*8; low = np.minimum(np.floor(stop), 7).astype(int); f = (stop-low)[:, None]
shift = (np.floor(fleck/16)/7.5-1)[:, None]*np.array([1, 0, -2.623])+(fleck % 16/7.5-1)[:, None]*np.array([1, -.509, 0])
paint = ramp[low]*(1-f)+ramp[low+1]*f+shift*.07; chalk = t[:, None]*(1+shift*.09)*1.25
code = (tone*256+fleck).astype(int); dyed = np.stack([code >> 11, code >> 5 & 63, code & 31], 1)/np.array([31, 63, 31])
near = depth/200; first = o['layers'][0]['count']; on = (np.arange(n) < first) & (depth > 200.5); near[on] = (depth[on]-201)/100
rgb = paint.copy(); rgb[on] = dyed[on]; i = 0
for l in o['layers']:
    s = slice(i, i+l['count']); i += l['count']
    if l['kind'] == 'chalk': rgb[s] = chalk[s]
    if l['kind'] == 'shade': rgb[s] = t[s, None]
rgb = rgb.clip(0, 1)
from worth import worth
SHARE = float(sys.argv[3]); keep = np.ones(n, bool); i = 0; canvas = np.zeros((H, W, 3), np.float32)
for l in o['layers']:
    s = slice(i, i+l['count']); i += l['count']
    seen, gain, _, canvas = worth(x[s], y[s], A[s], hl[s], B[s], R[s], rgb[s], W, H, 0 if l['kind'] == 'paint' else 1, canvas)
    thin = R[s] < 10; score = np.where(thin, seen*gain, np.inf); drop = np.argsort(score)[:int(thin.sum()*SHARE)]; keep[np.arange(n)[s][drop]] = False
order = order[keep[order]]; i = 0; counts = []
for l in o['layers']: counts.append(int(keep[i:i+l['count']].sum())); i += l['count']
bits = lambda v, k: np.round(v*(2**k-1)).astype(int)[order]
def steps(v): d = np.diff(np.round(v*2).astype(int)[order], prepend=0); return np.where(d >= 0, 2*d, -2*d-1)
X, Y = steps(x), steps(y); red, green, blue = (bits(rgb[:, c], 6) for c in range(3)); near = np.diff(bits(near.clip(0, 1.1)/1.1, 5), prepend=0) % 32
planes = [X & 255, X >> 8, Y & 255, Y >> 8, np.round(angle/2).astype(int)[order] % 128, bits(half/255, 6), bits(bend/255, 6), bits(radius/255, 6), (red-green) % 64, green, (blue-green) % 64, near]
data = np.array(counts, '<u4').tobytes()+b''.join(q.astype('u1').tobytes() for q in planes)
import os; os.makedirs(os.path.dirname(DST), exist_ok=True); open(DST, 'wb').write(gzip.compress(data, 9, mtime=0)); print(counts, sum(counts), 'KB', os.path.getsize(DST)//1024)
