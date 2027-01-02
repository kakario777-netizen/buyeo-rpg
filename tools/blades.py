"""칼마다 다른 칼날: 쇠칼 든 주인공 시트(_iron)에서 칼날(회색 쇠)만 골라 색을 바꿔 칼별 시트를 만듦. 칠지도(_chil)는 픽셀랩으로 따로 뽑음(pack_walk.py)
쇠칼은 _iron 그대로, 환두대도는 푸르게 벼린 날+금빛 점"""
import numpy as np, cv2, os
from PIL import Image
D = 'godot/img/chr/'
L = dict(musoe=((.55, .62, .80), 0), ring=((1.02, 1.18, 1.46), 3), wood=((1.12, .80, .50), 0), bronze=((1.08, .86, .42), 0), yongbong=((1.28, 1.26, 1.12), 1), geumdong=((1.45, 1.12, .42), 0), sangun=((1.45, .86, .40), 2), haeryong=((.52, 1.22, 1.22), 0))
CELL = {'': (160, 144), '_walk': (160, 144), '_act': (192, 180)}
def mask(vs, cw, ch, warm=6):
    """옷 색 네 벌에서 똑같은 쇠빛 가운데, 칸마다 길쭉한 조각 하나(칼날)"""
    a = vs[0].astype(int); r, g, b, al = [a[..., i] for i in range(4)]; same = np.all([np.abs(v[..., :3].astype(int) - a[..., :3]).max(-1) < 4 for v in vs[1:]], 0)
    st0 = (al > 100) & (abs(r - g) < 24) & (abs(g - b) < 32) & (b >= r - warm) & (r > 66) & same; out = np.zeros(st0.shape, bool); body = st0.copy()
    for cy in range(0, a.shape[0], ch):
        for cx in range(0, a.shape[1], cw):
            if cw == 192 and cx // cw >= 8: continue            # 기술 동작은 맨손
            al_ = np.where((al[cy:cy + ch, cx:cx + cw] > 100).any(1))[0]; top, bot = al_[0] / 2, al_[-1] / 2
            m = st0[cy:cy + ch, cx:cx + cw]; h = m[::2, ::2].astype('uint8'); n, lb, st, cen = cv2.connectedComponentsWithStats(h, connectivity=8); best = None
            for i in range(1, n):
                ys, xs = np.where(lb == i)
                if len(ys) < 9: continue
                ev = np.sqrt(np.maximum(np.linalg.eigvalsh(np.cov(np.stack([xs, ys]).astype(float))), .05)); q = ev[1] / ev[0]
                up = cw == 192 and cx // cw in (1, 2) and ys.mean() < top + .2 * (bot - top)   # 머리 위로 치켜든 칸
                if (q < 2.3 or ev[1] < 2.6) and not up: continue
                if up: best = (99, i); continue
                if abs(xs.mean() - cw / 4) < 9 and top + .36 * (bot - top) < ys.mean() < top + .78 * (bot - top) and not (cw == 192 and cx // cw == 3): continue   # 몸통 위 옷
                sc = ev[1] * min(q, 6) * (1 + abs(xs.mean() - cw / 4) / 30)
                if best is None or sc > best[0]: best = (sc, i)
            if best:
                k = cv2.dilate((lb == best[1]).astype('uint8'), np.ones((3, 3))) > 0; big = np.kron(k, np.ones((2, 2), bool))[:ch, :cw]
                out[cy:cy + ch, cx:cx + cw] = m & big
    return out
if __name__ == '__main__':
    for g in 'mf':
        for s in CELL:
            V = [np.array(Image.open(f'{D}player_{g}_{n}_iron{s}.png').convert('RGBA')) for n in range(4)]; m = mask(V, *CELL[s], 20 if g == 'm' else 6); print(g, s, '칼을 못 찾은 칸', sum(not m[y:y + CELL[s][1], x:x + CELL[s][0]].any() for y in range(0, m.shape[0], CELL[s][1]) for x in range(0, m.shape[1], CELL[s][0])))
            for n in range(4):
                a = V[n]; Y, X = np.mgrid[0:a.shape[0], 0:a.shape[1]] // 2
                for k, (c, sp) in L.items():
                    o = a.astype(float).copy(); lum = a[..., :3].mean(-1)
                    for i in range(3): o[..., i] = np.where(m, lum * c[i], o[..., i])
                    if sp == 1: t = m & ((X + Y) % 5 == 0); o[t, :3] = (222, 178, 74)      # 금 상감
                    if sp == 3: t = m & ((X + Y) % 11 == 0); o[t, :3] = (236, 190, 86)     # 고리칼: 드문 금 점
                    if sp == 2: t = m & ((X + Y) % 5 < 2); o[t, :3] = (58, 34, 24)           # 호랑이 줄무늬
                    Image.fromarray(o.clip(0, 255).astype('uint8')).save(f'{D}player_{g}_{n}_{k}{s}.png')
    import runpy; runpy.run_path('tools/fix_wood.py')   # 목검 옆걸음 8번째 칸 바로잡기까지
