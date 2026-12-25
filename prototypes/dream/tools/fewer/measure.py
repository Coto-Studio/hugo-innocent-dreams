import numpy as np, cv2, math
from common import *; from eng import *
LUMA = np.array([.299, .587, .114], np.float32); FACE = (1590, 850, 330, 420)
yy, xx = np.mgrid[0:H, 0:W]; FACEMASK = (((xx-FACE[0])/FACE[2])**2+((yy-FACE[1])/FACE[3])**2 < 1)
G = lambda a, s=1.5: cv2.GaussianBlur(a, (0, 0), s)
def ssim(a, b):
    a, b = a*255, b*255; ma, mb = G(a), G(b); va, vb, c = G(a*a)-ma*ma, G(b*b)-mb*mb, G(a*b)-ma*mb
    return ((2*ma*mb+6.5)*(2*c+58.5))/((ma*ma+mb*mb+6.5)*(va+vb+58.5))
def detail(a): return np.abs(a-G(a, 2.))
def compare(A, B, m=None):
    a, b = [(x[..., :3].clip(0, 1) @ LUMA).astype(np.float32) for x in (A, B)]; m = np.ones((H, W), bool) if m is None else m
    s = ssim(a, b)[m]; col = np.abs((A[..., :3]-a[..., None])-(B[..., :3]-b[..., None])).mean(-1)[m].mean()
    return dict(psnr=-10*math.log10(((a-b)[m]**2).mean()+1e-12), ssim=float(s.mean()), low=float(np.percentile(s[::7], 1)), sharp=float(detail(b)[m].mean()/detail(a)[m].mean()), color=float(col*1000))
show = lambda d: '  '.join(f'{k} {v:.4f}' if k in ('ssim', 'low') else f'{k} {v:.2f}' for k, v in d.items())
