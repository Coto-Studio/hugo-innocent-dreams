import sys, numpy as np
C = sys.argv[1]; LUMA = np.array([.299, .587, .114]); COLORED = [(1445, 425, 420), (2062, 390, 330)]
for name in ('room', 'man'):
    P = np.load(f'{C}/out/{name}.npy'); tone = P[:, 6:9] @ LUMA; plain = np.stack([tone*1.03, tone, tone*.84], 1); tint = P[:, 6:9]-plain; most = np.abs(tint).max(1); green = P[:, 7]-np.maximum(P[:, 6], P[:, 8])
    paper = np.all([np.hypot(P[:, 0]-x, P[:, 1]-y) > r for x, y, r in COLORED], 0) if name == 'room' else np.ones(len(P), bool)
    odd = paper & ((most > .07) | (green > .03)); keep = np.where(green > .03, .25, .05/np.maximum(most, 1e-6))
    P[odd, 6:9] = np.clip(plain[odd]+tint[odd]*keep[odd, None], 0, 1); np.save(f'{C}/out/{name}.npy', P); print(name, 'calmed', int(odd.sum()))
