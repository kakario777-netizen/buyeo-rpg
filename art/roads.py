"""들판·마을 길: 칸이 아니라 곡선으로. 큰길은 손으로 잡은 곡선, 집으로 가는 골목은 막힌 칸을 피해 자동으로 이음.
fix_maps.py 가 불러 씀 → 맵 json 의 "roads": [[폭(칸), [[x,y]…]]…] (칸 단위, 촘촘한 점) → bake_ground.py 가 그림."""
import heapq, math
import numpy as np
from scipy import ndimage
SOFT = {'pine', 'pine2', 'oak', 'willow', 'cherry', 'bigtree', 'ytree_c', 'ytree_o', 'bush', 'reeds', 'grass', 'rock'}
# 4방향 게임이라 큰길은 가로·세로로만. 점은 꺾이는 자리(칸 단위, .5 = 칸 한가운데), 모서리는 curve()가 둥글게 굴림
MAIN = {
 'sabi': [
  (2.8, [(56.5, 28), (56.5, 36.5)]),
  (2.8, [(56.5, 46.5), (56.5, 68)]),
  (2.8, [(56.5, 72), (56.5, 84.8)]),
  (2.2, [(44, 39.5), (19.5, 39.5), (19.5, 58), (12.4, 58)]),
  (1.9, [(29.5, 39.5), (29.5, 16.5), (22.5, 16.5), (22.5, 13)]),
  (2.2, [(62, 38.2), (110.8, 38.2)]),
  (2.2, [(78.5, 38.2), (78.5, 13.5), (86.5, 13.5), (86.5, -.8)]),
  (1.6, [(78.5, 20.5), (97.5, 20.5), (97.5, 16)]),
  (1.4, [(97.5, 38.2), (97.5, 27)]),
  (2.2, [(56.5, 56), (83.5, 56), (83.5, 50.5)])],
 'busosan': [
  (2.4, [(40.5, 64.8), (40.5, 50.5), (33.5, 50.5), (33.5, 34.5), (48.5, 34.5), (48.5, 14.5), (40.5, 14.5), (40.5, 6)]),
  (1.9, [(33.5, 40.5), (23.5, 40.5), (23.5, 27.5), (14.5, 27.5), (14.5, 20)]),
  (1.9, [(48.5, 24.5), (60.5, 24.5), (60.5, 16.5), (70.5, 16.5), (70.5, 10)])],
 'baekma': [
  (2.4, [(35, -.8), (35, 16.5), (43.5, 16.5), (43.5, 38.5), (37.5, 38.5), (37.5, 64.8)]),
  (2.2, [(43.5, 25.5), (72.8, 25.5)]),
  (1.9, [(60.5, 25.5), (60.5, 9)]),
  (1.9, [(37.5, 41.5), (21.5, 41.5), (21.5, 35)])],
 'getbeol': [
  (2.4, [(40.5, -.8), (40.5, 9.5), (50.5, 9.5), (50.5, 60.8)]),
  (1.8, [(40.5, 7), (40.5, 14.5), (31.6, 14.5)])]}
ALLEY = {'sabi': ('house', 'house2', 'fisher', 'hideout', 'observatory', 'storage', 'smith', 'beacon'), 'getbeol': ('house', 'house2', 'fisher')}

def curve(p, R=2.6):
    """곧은 구간 + 둥근 모서리(반지름 R칸, 짧은 구간에선 그 절반까지)"""
    p = [np.array(q, float) for q in p]; key = [p[0]]
    for i in range(1, len(p) - 1):
        a, b, c = p[i - 1:i + 2]; la, lc = np.hypot(*(a - b)), np.hypot(*(c - b)); r = min(R, la * (1 if i == 1 else .5), lc * (1 if i == len(p) - 2 else .5))
        u, v = (a - b) / la, (c - b) / lc; o = b + (u + v) * r
        for t in np.linspace(0, np.pi / 2, 14): key.append(o - v * r * np.cos(t) - u * r * np.sin(t))
    key.append(p[-1]); out = []
    for a, b in zip(key, key[1:]):
        n = max(1, int(np.hypot(*(b - a)) * 4)); out += [a + (b - a) * k / n for k in range(n)]
    return np.array(out + [p[-1]])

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
        if b[0] not in ALLEY.get(m.k, ()) or (m.k == 'sabi' and (b[1], b[2]) in ((95, 23), (95, 13))): continue
        cen = np.array([[q == 'Y' for q in r] for r in g])   # 장터 마당에 닿아도 이어진 것
        for w, p in roads:
            for x, y in p:
                if 0 <= int(x) < W and 0 <= int(y) < H: cen[int(y), int(x)] = True
        gated = any(o[0] in ('ewall_h', 'fence_h', 'fence_h2', 'gwall_h') and b[1] - 3 <= o[1] <= b[1] + b[3] + 3 and b[2] + b[4] <= o[2] <= b[2] + b[4] + 6 for o in m.o)   # 담·울타리 집은 앞문으로만
        s = (b[1] + b[3] // 2, b[2] + b[4]); st = (s[0], s[1], 0); D = {st: 0}; P = {st: None}; Q = [(0, st)]; end = None   # 상태 = 칸 + 가던 방향(0세로 1가로)
        while Q:
            c, (x, y, d) = heapq.heappop(Q)
            if c > D[(x, y, d)]: continue
            if cen[y, x]: end = (x, y, d); break
            for dx, dy in ((0, 1), (1, 0), (-1, 0), (0, -1)):
                n = (x + dx, y + dy); e = (n[0], n[1], int(dx != 0))
                if not (0 <= n[0] < W and 0 <= n[1] < H) or B[n[1], n[0]]: continue
                if gated and n[1] < s[1] and abs(n[0] - s[0]) <= 6: continue
                ch = g[n[1]][n[0]]
                k = c + 1 + 1.6 * near[n[1], n[0]] + 6 * items[n[1], n[0]] + (n in soft) * 1.0 + (8 if ch in 'hsrp' else 0) + (7 if e[2] != d else 0)   # 꺾는 횟수를 줄여 길답게
                if k < D.get(e, 1e9): D[e] = k; P[e] = (x, y, d); heapq.heappush(Q, (k, e))
        if not end: print('  길 못 이음', m.k, b[0], s); continue
        path = []; c = end
        while c: path.append((c[0], c[1])); c = P[c]
        path = path[::-1]
        if len(path) < 3: continue   # 문 앞이 바로 길·마당
        # 마지막은 닿은 길의 한가운데 줄까지 곧게
        turn = [path[0]] + [q for a, q, r in zip(path, path[1:], path[2:]) if (q[0] - a[0], q[1] - a[1]) != (r[0] - q[0], r[1] - q[1])] + [path[-1]]
        roads.append([1.3 if b[0] != 'beacon' else 1.1, curve([(x + .5, y + .5) for x, y in turn], 1.6)])
    # 길에 덮인 칸을 길로, 그 위의 나무·풀 치우기
    yy, xx = np.mgrid[0:H, 0:W] + .5; cov = np.full((H, W), 9.)
    for w, p in roads:
        for x, y in p: cov = np.minimum(cov, np.hypot(xx - x, yy - y) - w / 2)
    for y, x in np.argwhere(cov < .12):
        if g[y][x] in '.*g': g[y][x] = ','
    clr = {(x, y) for y, x in np.argwhere(cov < .55)}
    for o in list(m.o):
        if o[0] in SOFT and any(q in clr for q in m.cells(o)): m.rem(o); m.log.append(o)
        elif o[0] != 'cave' and any(q[0] < W and q[1] < H and cov[q[1], q[0]] < -.35 for q in m.cells(o)): print('  길 위 물건', m.k, o)
    for w, p in roads:
        bad = sorted({(int(x), int(y)) for x, y in p if 0 <= x < W and 0 <= y < H and B[int(y), int(x)]})
        if bad: print('  길이 막힌 칸을 지남', m.k, w, bad)
    m.d['roads'] = [[round(w, 2), [[round(float(x), 2), round(float(y), 2)] for x, y in p]] for w, p in roads]
