from kit import *
b = np.load(R+'/data/behind.npz')['rgb']; ch = np.load(C+'/data/chair.npz'); body, room, old = ch['body'], ch['room'], ch['behind']; im = cv2.imread(S+'/ref/bg1.jpg').astype(np.float32)/255; L = im @ np.array([.114, .587, .299], np.float32)
e = np.arange(0, .9, .04); ramp = np.array([im[(L >= a)&(L < a+.04)].mean(0) for a in e]); tone = lambda t: np.stack([np.interp(t, e+.02, ramp[:, c]) for c in range(3)], -1)
cast = np.clip(B(np.roll(np.roll(body, 14, 1), 10, 0), 9)-body, 0, 1); b = b*(1-.45*cast[..., None]); m = np.clip(body, 0, 1)[..., None]
t = np.where(body > .5, room, room); out = b*(1-m)+tone(np.clip(room*1.06, 0, .9))*m
np.savez(R+'/data/goal.npz', behind=b[..., ::-1].astype(np.float32), room=out[..., ::-1].astype(np.float32), body=body)
v = (out.clip(0, 1)*255).astype(np.uint8); cv2.imwrite(R+'/shots/room_full.png', v); cv2.imwrite(R+'/shots/room.png', cv2.resize(v, (1600, 1190), interpolation=cv2.INTER_AREA))
