import cv2, numpy as np, sys
S = sys.argv[1]
auto = cv2.imread(S + '/ref/fg1.png', 0).astype(np.float32) / 255
H, W = auto.shape
prof = np.array([(268,-6),(284,28),(297,52),(312,78),(326,104),(334,135),(340,170),(343,205),(343,240),(341,262),(352,284),(376,305),(404,328),(428,354),(447,384),(461,415),(469,448),(470,480),(463,506),(445,526),(420,541),(394,552),(379,562),(371,582),(364,612),(355,648),(347,686),(335,718),(322,742),(314,760),(319,788),(319,832),(311,866),(303,902),(300,950),(299,1000),(296,1038),(286,1066),(268,1094),(238,1119),(196,1142),(156,1168),(116,1198),(86,1226),(66,1250)], np.float32)
pts = prof/2 + np.array([1600, 640], np.float32)
t = np.arange(len(pts)); tt = np.linspace(0, len(pts)-1, 1400)
def cat(v):
    i = np.clip(tt.astype(int), 0, len(v)-2); f = tt-i; p = lambda j: v[np.clip(j, 0, len(v)-1)]
    return .5*((2*p(i))+(-p(i-1)+p(i+1))*f+(2*p(i-1)-5*p(i)+4*p(i+1)-p(i+2))*f**2+(-p(i-1)+3*p(i)-3*p(i+1)+p(i+2))*f**3)
cur = np.stack([cat(pts[:, 0]), cat(pts[:, 1])], 1)
y0, y1 = 640, 1262
side = np.zeros((H, W), np.uint8)
poly = np.concatenate([cur, [[1634, y1], [1500, y1], [1500, y0]]]).astype(np.float32)
cv2.fillPoly(side, [np.round(poly*16).astype(np.int32)], 255, cv2.LINE_AA, 4)
win = np.zeros((H, W), np.float32); win[y0:y1, 1500:1900] = 1
man = auto*(1-win) + side.astype(np.float32)/255*win
grow = cv2.GaussianBlur(cv2.dilate(auto, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))), (0, 0), .8)
man = np.where(win > 0, man, grow)
np.save(S + '/work/man.npy', man.astype(np.float32))
im = cv2.imread(S + '/ref/bg1.jpg')
def o(x, y, w, h, s):
    r = cv2.resize(im[y:y+h, x:x+w], None, fx=s, fy=s, interpolation=cv2.INTER_CUBIC); m = cv2.resize(man[y:y+h, x:x+w], None, fx=s, fy=s)
    cv2.drawContours(r, cv2.findContours((m > .5).astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0], -1, (0, 0, 255), 1); return r
cv2.imwrite(S + '/ref/outline.png', np.hstack([o(1600, 640, 320, 640, 2), cv2.resize(o(400, 300, 1750, 1364, 1), (1642, 1280))]))
