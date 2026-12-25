import ctypes, numpy as np, os, subprocess
from common import W, H
HERE = os.path.dirname(os.path.abspath(__file__)); LIB = HERE+'/engine.dylib'
if not os.path.exists(LIB) or os.path.getmtime(LIB) < os.path.getmtime(HERE+'/engine.c'):
    subprocess.run(['clang', '-Ofast', '-Wno-deprecated-ofast', '-mcpu=native', '-shared', '-o', LIB, HERE+'/engine.c'], check=True)
L = ctypes.CDLL(LIB); f = ctypes.POINTER(ctypes.c_float); L.engine.restype = ctypes.c_double
ptr = lambda a: None if a is None else a.ctypes.data_as(f)
THREADS = int(os.environ.get('THREADS', 12)); KIND = dict(room=0, shadow=1, ghost=2, man=0); PIVOT = np.array([1500, 950], np.float32)
F = lambda a: None if a is None else np.ascontiguousarray(a, np.float32)
def where(P, near, view):
    dolly, cx, cy = view
    return F(P[:, :2]+((P[:, :2]-PIVOT)*dolly-np.array([cx*46, cy*24], np.float32))*(near[:, None]-.62))
def call(P, near, kind, view=(0, 0, 0), pixel=1., target=None, weight=None, cw=None, base=None, mode=0, extra=None, threads=None):
    P = F(P if P.shape[1] == 11 else np.column_stack([P, np.zeros(len(P), np.float32)])); n = len(P); img = np.empty((H, W, 4), np.float32) if mode == 0 else None; g = np.zeros((n, 11), np.float32) if mode else None; cw = F(np.array([.6, 1, .5, 0] if cw is None else cw))
    pos = where(P, near, view); extra, target, weight, base = F(extra), F(target), F(weight), F(base)
    loss = L.engine(n, ptr(P), ptr(pos), ptr(extra), kind, W, H, ctypes.c_float(pixel), ptr(target), ptr(weight), ptr(cw), ptr(base), ptr(img), ptr(g), mode, threads or THREADS)
    return img if mode == 0 else (loss, g)
