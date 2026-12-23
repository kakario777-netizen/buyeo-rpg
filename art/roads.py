"""들판·마을 길: 칸이 아니라 곡선으로. 큰길은 손으로 잡은 곡선, 집으로 가는 골목은 막힌 칸을 피해 자동으로 이음.
fix_maps.py 가 불러 씀 → 맵 json 의 "roads": [[폭(칸), [[x,y]…]]…] (칸 단위, 촘촘한 점) → bake_ground.py 가 그림."""
import heapq, math
import numpy as np
from scipy import ndimage
SOFT = {'pine', 'pine2', 'oak', 'willow', 'cherry', 'bigtree', 'ytree_c', 'ytree_o', 'bush', 'reeds', 'grass', 'rock'}
MAIN = {
 'sabi': [
  (2.7, [(56.5, 28), (56.3, 31), (55.6, 34), (55, 39)]),
  (2.8, [(53.6, 44), (53.6, 48), (54.3, 52), (55.8, 56.5), (56.7, 61), (56.5, 68)]),
  (2.8, [(56.5, 72), (56.4, 76), (56.8, 80), (56.5, 84.8)]),
  (2.2, [(44, 40), (39.5, 39.6), (35, 39), (30.5, 39.6), (26.3, 41.8), (22.8, 45.2), (20, 49.4), (18, 53.3), (15.6, 56.4), (12.4, 58)]),
  (1.7, [(34, 39), (33.2, 36), (32.4, 33), (30.6, 29), (28.2, 25), (26, 21.2), (23.8, 17.6), (22.2, 14)]),
  (2.2, [(62, 40), (65.5, 38.4), (70, 38.1), (74, 36.9), (79, 36.4), (85, 36.6), (92, 37.4), (100, 38.6), (110.8, 39.4)]),
  (2.1, [(76.5, 36.7), (79, 32.6), (80.6, 28.8), (82.6, 25), (84.6, 20.5), (85.9, 15), (86.7, 9), (86.6, 4), (86.5, -.8)]),
  (2.0, [(56.5, 59.6), (61, 59.3), (66, 58.6), (70.5, 57), (75, 55.6), (79.5, 55), (82.4, 53.6), (83.5, 51.6), (83.5, 50.5)])],
 'busosan': [
  (2.4, [(40.5, 64.8), (40.6, 59), (40.9, 54), (39.4, 49.5), (37.6, 45), (37.7, 40), (39.4, 35), (42.4, 30.8), (45.2, 26.6), (46.2, 22.8), (45.4, 18), (43.4, 13), (41.4, 9), (40.5, 6)]),
  (1.8, [(38.9, 36), (36.4, 33.4), (32, 32.3), (27.4, 31), (23.2, 28.4), (19.4, 25.6), (16, 23.4), (14.5, 20)]),
  (1.8, [(45.6, 25.9), (50, 25.5), (55, 23.8), (60, 22.6), (63.6, 19.6), (66.4, 16.2), (69.4, 13.4), (70.5, 10)])],
 'baekma': [
  (2.4, [(35, -.8), (35.2, 4), (35.9, 9), (34.8, 13), (34.2, 16.4), (35.6, 20.2), (38.4, 23.8), (41.2, 27.6), (43.2, 32), (43, 36.6), (41, 41.4), (38.8, 46.4), (37.4, 52), (37.2, 58), (37.5, 64.8)]),
  (2.2, [(38.4, 23.8), (42, 23.4), (47, 23.2), (53, 22.6), (59, 23.4), (65, 24.7), (72.8, 25.4)]),
  (1.7, [(57, 23), (59.6, 21), (60.9, 17.6), (60.4, 13.4), (60.5, 9)]),
  (1.6, [(42.8, 37.4), (39.4, 38.6), (35, 38), (30, 37.4), (25.6, 38.4), (22.6, 37.8), (21.5, 35)])],
 'getbeol': [
  (2.2, [(40.5, -.8), (41.4, 3), (43.6, 7.6), (46.6, 12), (49.4, 16.6), (50.8, 21.6), (51.2, 26.6), (52, 31.6), (51.2, 36.8), (49.4, 41.4), (48.8, 46.4), (49.6, 52), (50.3, 56), (50.3, 60.8)]),
  (1.4, [(46.9, 12.5), (43, 13.8), (38.6, 13.4), (35, 14), (31.6, 14)])]}
ALLEY = {'sabi': ('house', 'house2', 'fisher', 'hideout', 'observatory', 'storage', 'smith', 'beacon'), 'getbeol': ('house', 'house2', 'fisher')}

def curve(p):
    """점들을 지나는 부드러운 곡선(캣멀롬)"""
    p = [np.array(q, float) for q in p]; p = [2 * p[0] - p[1]] + p + [2 * p[-1] - p[-2]]; out = []
    for i in range(1, len(p) - 2):
        a, b, c, d = p[i - 1:i + 3]; n = max(2, int(np.hypot(*(c - b)) * 4))
        for t in np.arange(n) / n: out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
    return np.array(out + [p[-2]])

def build(m):
    g, W, H = m.g, m.w, m.h
    for y in range(H):
        for x in range(W):
            if g[y][x] == ',': g[y][x] = '.'
    for c in 'yY':    # 마당 가장자리에 이가 빠진 칸 메우기
        a = np.array([[q == c for q in r] for r in g]); f = ndimage.binary_closing(np.pad(a, 3), np.ones((3, 3)), iterations=2)[3:-3, 3:-3]
        for y, x in np.argwhere(f & ~a):
            if g[y][x] in '.*g': g[y][x] = c
    roads = [[w, curve(p)] for w, p in MAIN[m.k]]
    soft = set(); hard = set()
    for o in m.o:
        for q in m.cells(o): (soft if o[0] in SOFT else hard).add(q)
    def block(x, y): return m.so[y][x] == '1' and ((x, y) not in soft or (x, y) in hard or m.bld(x, y) or g[y][x] in '~v')
    B = np.array([[block(x, y) for x in range(W)] for y in range(H)]); near = ndimage.binary_dilation(B, np.ones((3, 3)))
    items = np.zeros((H, W), bool)
    for x, y in hard:
        if 0 <= x < W and 0 <= y < H: items[y, x] = True
    for b in m.d['blds']:
        if b[0] not in ALLEY.get(m.k, ()): continue
        cen = np.array([[q == 'Y' for q in r] for r in g])   # 장터 마당에 닿아도 이어진 것
        for w, p in roads:
            for x, y in p:
                if 0 <= int(x) < W and 0 <= int(y) < H: cen[int(y), int(x)] = True
        gated = any(o[0] in ('ewall_h', 'fence_h', 'fence_h2', 'gwall_h') and b[1] - 3 <= o[1] <= b[1] + b[3] + 3 and b[2] + b[4] <= o[2] <= b[2] + b[4] + 6 for o in m.o)   # 담·울타리 집은 앞문으로만
        s = (b[1] + b[3] // 2, b[2] + b[4]); D = {s: 0}; P = {s: None}; Q = [(0, s)]; end = None
        while Q:
            c, (x, y) = heapq.heappop(Q)
            if c > D[(x, y)]: continue
            if cen[y, x]: end = (x, y); break
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    n = (x + dx, y + dy)
                    if n == (x, y) or not (0 <= n[0] < W and 0 <= n[1] < H) or B[n[1], n[0]]: continue
                    if gated and n[1] < s[1] and abs(n[0] - s[0]) <= 6: continue
                    if dx and dy and (B[y, n[0]] or B[n[1], x]): continue
                    ch = g[n[1]][n[0]]
                    k = c + math.hypot(dx, dy) * (1 + 1.6 * near[n[1], n[0]] + 6 * items[n[1], n[0]] + (n in soft) * 1.5 + (8 if ch in 'hsrp' else 0) - (.3 if ch in 'yY' else 0))
                    if k < D.get(n, 1e9): D[n] = k; P[n] = (x, y); heapq.heappush(Q, (k, n))
        if not end: print('  길 못 이음', m.k, b[0], s); continue
        path = []; c = end
        while c: path.append((c[0] + .5, c[1] + .5)); c = P[c]
        if len(path) < 3: continue   # 문 앞이 바로 길·마당
        path = np.array(path[::-1]); ends = path[0].copy(), path[-1].copy(); best = path
        for sg in (2.6, 1.8, 1.1, .6):
            q = np.stack([ndimage.gaussian_filter1d(path[:, i], sg, mode='nearest') for i in (0, 1)], 1); q[0], q[-1] = ends
            if not any(B[int(y), int(x)] for x, y in q): best = q; break
        q = curve(best[::2] if len(best) > 5 and len(best) % 2 else best)
        roads.append([1.25 if b[0] != 'beacon' else 1.0, q])
    # 길에 덮인 칸을 길로, 그 위의 나무·풀 치우기
    yy, xx = np.mgrid[0:H, 0:W] + .5; cov = np.full((H, W), 9.)
    for w, p in roads:
        for x, y in p: cov = np.minimum(cov, np.hypot(xx - x, yy - y) - w / 2)
    for y, x in np.argwhere(cov < .12):
        if g[y][x] in '.*g': g[y][x] = ','
    clr = {(x, y) for y, x in np.argwhere(cov < .55)}
    for o in list(m.o):
        if o[0] in SOFT and any(q in clr for q in m.cells(o)): m.rem(o); m.log.append(o)
        elif any(q[0] < W and q[1] < H and cov[q[1], q[0]] < -.35 for q in m.cells(o)): print('  길 위 물건', m.k, o)
    m.d['roads'] = [[round(w, 2), [[round(float(x), 2), round(float(y), 2)] for x, y in p]] for w, p in roads]
