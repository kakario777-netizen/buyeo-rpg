"""뒤쪽 다리가 색 없이 새까만 덩어리로 나온 칸을 바지 그늘색으로 채움. python3 tools/fix_black.py [고침]"""
import sys, glob, os
import numpy as np
from PIL import Image
from scipy import ndimage as nd
W = len(sys.argv) > 1
def cells(f):
    if f.endswith('_act.png'): return 192, 180
    if f.endswith('_walk.png'): return 160, 144
    return 160, 144
for f in sorted(glob.glob('godot/img/chr/player_m_*.png') + (glob.glob('godot/img/chr/npc_*.png') if not W else [])):
    im = Image.open(f).convert('RGBA'); A = np.array(im); cw, ch = cells(f); n = 0; big = {}
    if A.shape[0] % ch or A.shape[1] % cw: continue
    for r in range(A.shape[0] // ch):
        for c in range(A.shape[1] // cw):
            C = A[r*ch:(r+1)*ch, c*cw:(c+1)*cw]; op = C[..., 3] > 128
            if not op.any(): continue
            ys = np.where(op.any(1))[0]; y0, y1 = ys[0], ys[-1]; h = y1 - y0
            blk = op & (C[..., :3].max(2) < 12)
            core = nd.binary_opening(blk, np.ones((6, 6)))         # 선 말고 덩어리만(점 3칸 이상)
            L, k = nd.label(core)
            for i in range(1, k + 1):
                m = L == i; yy = np.where(m)[0]
                if yy.mean() < y0 + h * .62 or m.sum() < 48: continue
                n += 1; big[(r, c)] = int(m.sum())
                if W:
                    leg = op.copy(); leg[:int(y0 + h * .66)] = 0; leg[int(y0 + h * .86):] = 0
                    px = C[leg][:, :3].astype(int); lum = px.sum(1); sat = px[:, 2] - px[:, 0]
                    cloth = px[(lum > 90) & (lum < 330)]
                    vals, cnt = np.unique(cloth, axis=0, return_counts=True); order = np.argsort(-cnt)
                    base = None
                    for q in order:
                        v = vals[q]
                        if v[0] - v[2] > 45: continue               # 살색·짚신 색은 뺌
                        base = v; break
                    if base is None: continue
                    reg = nd.binary_dilation(m, np.ones((5, 5))) & blk
                    edge = reg & ~nd.binary_erosion(nd.binary_dilation(op & ~blk | reg, np.ones((1, 1))), np.ones((5, 5)))
                    C[reg, :3] = (base * .62).astype(np.uint8)
                    lo = np.zeros_like(reg); yb = np.where(reg)[0].max(); lo[yb - 5:yb + 1] = 1
                    C[reg & lo.astype(bool), :3] = (base * .48).astype(np.uint8)
                    C[edge, :3] = (36, 6, 6)
    if n: print(os.path.basename(f), n, big if len(big) < 20 else len(big))
    if W and n: Image.fromarray(A).save(f)
