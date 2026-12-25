import cv2, numpy as np
H, W = 1904, 2560; k = 1.6
def depth(rail, floor):
    global D
    sc = dict(rail=rail, floor=floor)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)/k
    B = lambda a, s: cv2.GaussianBlur(a.astype(np.float32), (0, 0), s)
    def poly(pts, soft):
        m = np.zeros((H, W), np.uint8); cv2.fillPoly(m, [(np.array(pts, np.float32)*k).astype(np.int32)], 255); return B(m/255., soft*k)
    D = np.where(xx < 1030, .30+.18*(1030-xx)/1030, .30+.17*(xx-1030)/570).astype(np.float32)
    def put(m, v):
        global D
        D = D*(1-m)+v*m
    put(poly([(215,70),(680,70),(680,330),(600,560),(470,600),(400,390),(300,200),(215,130)], 14), D+.05)
    put(poly([(630,190),(746,190),(746,336),(630,336)], 4), D+.06); put(poly([(1180,165),(1385,130),(1392,335),(1190,350)], 4), D+.03)
    put(poly([(0,0),(80,0),(60,540),(0,560)], 12), .56)
    put(poly([(0,560),(300,540),(420,430),(640,545),(716,600),(720,930),(300,1000),(0,1010)], 8), np.clip(.50+.10*(yy-540)/440, .5, .6))
    put(poly([(985,580),(1130,520),(1440,440),(1600,520),(1600,936),(1515,958),(1300,902),(1000,858)], 5), .43+.07*(xx-985)/615)
    fl = sc['floor']; D = D*(1-fl)+np.clip(.50+.50*(yy-rail[None])/(1190-rail[None]), .46, 1.0)*fl
    put(poly([(90,740),(225,900),(205,985),(165,1022),(128,1036),(104,1024)], 3), .60)
    return D
