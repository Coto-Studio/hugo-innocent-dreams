import sys; sys.path.insert(0, sys.argv[1]); from common import *; from quant import SPEC; from pack import write
C, target = sys.argv[1:3]; layers = [np.load(f'{C}/out/{name}.npy') for name in NAMES]
print(sum(map(len, layers)), 'strokes', write(target, layers, SPEC)//1024, 'KB')
