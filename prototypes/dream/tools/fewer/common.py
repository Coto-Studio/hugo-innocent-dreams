import json, base64, gzip, math, numpy as np
W, H = 2560, 1904
NAMES = ['room', 'shadow', 'ghost', 'man']
KINDS = ['paint', 'shade', 'chalk', 'paint']
def load_proto(path):
    src = open(path).read(); o = json.loads(src[src.index('{'):src.rindex('}')+1])
    raw = base64.b64decode(o['data']); n = sum(l['count'] for l in o['layers'])
    x, y = np.frombuffer(raw, np.uint16, 2*n).reshape(2, n)/16.; b = np.frombuffer(raw, np.uint8, offset=4*n).reshape(7, n).astype(float)
    angle, half, bend, radius, tone, depth, fleck = b
    A = angle/256*math.pi; hl = 2*210**(half/255); B = (bend-128)/127*.6*hl; R = .9*(80/.9)**(radius/255)
    ramp = np.array(o['ramp']); t = tone/255; stop = t*8; low = np.minimum(np.floor(stop), 7).astype(int); f = (stop-low)[:, None]
    shift = (np.floor(fleck/16)/7.5-1)[:, None]*np.array([1, 0, -2.623])+(fleck % 16/7.5-1)[:, None]*np.array([1, -.509, 0])
    paint = ramp[low]*(1-f)+ramp[low+1]*f+shift*.07; chalk = t[:, None]*(1+shift*.09)*1.25
    code = (tone*256+fleck).astype(int); dyed = np.stack([code >> 11, code >> 5 & 63, code & 31], 1)/np.array([31, 63, 31])
    near = depth/200; first = o['layers'][0]['count']; on = (np.arange(n) < first) & (depth > 200.5); near[on] = (depth[on]-201)/100
    rgb = paint.copy(); rgb[on] = dyed[on]; i = 0; layers = {}
    for l, name in zip(o['layers'], NAMES):
        s = slice(i, i+l['count']); i += l['count']
        if l['kind'] == 'chalk': rgb[s] = chalk[s]
        if l['kind'] == 'shade': rgb[s] = t[s, None]
        c = rgb[s].clip(0, 1)
        if l['kind'] != 'paint': c = np.repeat(c[:, 1:2], 3, 1)
        layers[name] = np.column_stack([x[s], y[s], A[s], hl[s], B[s]/hl[s], R[s], c, near[s].clip(0, 1.1)]).astype(np.float32)
    return layers
def load_bin(path):
    d = gzip.decompress(open(path, 'rb').read()); counts = np.frombuffer(d, '<u4', 4); n = int(counts.sum()); p = np.frombuffer(d, 'u1', offset=16).reshape(12, n).astype(int)
    un = lambda v: (v >> 1) ^ -(v & 1)
    x = np.cumsum(un(p[0] | p[1] << 8))/2; y = np.cumsum(un(p[2] | p[3] << 8))/2; near = np.cumsum(p[11]) % 32/31*1.1
    lv = lambda v: np.floor((v & 63)*255/63)/255
    A = p[4]*2/255*3.12932; hl = 2*210**lv(p[5]); br = (np.floor((p[6] & 63)*255/63)-128)/127*.6; R = .9*(80/.9)**lv(p[7])
    c = np.stack([lv(p[9]+p[8]), lv(p[9]), lv(p[9]+p[10])], 1); out = {}; i = 0
    for name, k, m in zip(NAMES, KINDS, counts):
        s = slice(i, i+int(m)); i += int(m); q = c[s] if k == 'paint' else np.repeat(c[s][:, 1:2], 3, 1)
        out[name] = np.column_stack([x[s], y[s], A[s], hl[s], br[s], R[s], q, near[s]]).astype(np.float32)
    return out, p, counts
