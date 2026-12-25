import sys, numpy as np
C, S = sys.argv[1:3]
np.savez(C+'/data/art.npz', man=np.load(S+'/work/scene.npz')['man_ref'].astype(np.float32), room=np.load(C+'/data/chair.npz')['room'].astype(np.float32))
