# 사비의 바다: 사비성(첫 마을)과 백마강 나루(첫 사냥터) 지도 만들기
import json, math, random
import numpy as np
from scipy import ndimage

def noise(w, h, scale, seed):
    r = np.random.default_rng(seed).random((h // scale + 3, w // scale + 3))
    return ndimage.zoom(r, scale, order=3)[:h, :w]

class M:
    def __init__(s, mid, name, w, h, seed):
        s.id, s.name, s.w, s.h = mid, name, w, h
        s.g = [['.'] * w for _ in range(h)]; s.sol = [[0] * w for _ in range(h)]
        s.objs, s.blds, s.npcs, s.exits, s.locks, s.spawns, s.zones = [], [], [], [], [], [], []
        s.bdir = {}; s.rng = random.Random(seed); s.busy = [[0] * w for _ in range(h)]
    def ok(s, x, y): return 0 <= x < s.w and 0 <= y < s.h
    def set(s, x, y, c):
        if s.ok(x, y): s.g[y][x] = c
    def road(s, pts, width=2, c=','):
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            n = max(abs(x1 - x0), abs(y1 - y0)) * 3 + 1
            for i in range(n + 1):
                x = x0 + (x1 - x0) * i / n; y = y0 + (y1 - y0) * i / n
                for dx in range(width):
                    for dy in range(width):
                        xx, yy = int(round(x - width / 2 + .5 + dx)), int(round(y - width / 2 + .5 + dy))
                        if s.ok(xx, yy) and s.g[yy][xx] not in '~=': s.g[yy][xx] = c
    def blob(s, cx, cy, rx, ry, c, keep='', wob=.25, seed=0):
        nz = noise(s.w, s.h, 4, seed)
        for y in range(int(cy - ry - 2), int(cy + ry + 3)):
            for x in range(int(cx - rx - 2), int(cx + rx + 3)):
                if s.ok(x, y) and ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 < 1 + (nz[y][x] - .5) * wob * 2 and s.g[y][x] not in keep:
                    s.g[y][x] = c
    def bld(s, key, x, y, w, h, label=''):
        s.blds.append([key, x, y, w, h, label])
        for yy in range(y, y + h):
            for xx in range(x, x + w): s.sol[yy][xx] = 1; s.busy[yy][xx] = 1
        for yy in range(y - 3, y + h + 2):
            for xx in range(x - 1, x + w + 1):
                if s.ok(xx, yy): s.busy[yy][xx] = 1
        dx = x + w // 2
        return dx, y + h       # 문 앞 칸
    def yard(s, x, y, w, h, pad=1):
        for yy in range(y - 1, y + h + pad + 1):
            for xx in range(x - pad, x + w + pad):
                if s.ok(xx, yy) and s.g[yy][xx] in '.g*': s.g[yy][xx] = 'y'
    def obj(s, kind, x, y, w=1, solid=True, force=False):
        if not force:
            for xx in range(x, x + w):
                if not s.ok(xx, y) or s.busy[y][xx] or s.g[y][xx] not in '.g*': return False
        s.objs.append([kind, x, y, w])
        for xx in range(x, x + w):
            s.busy[y][xx] = 1
            if solid: s.sol[y][xx] = 1
        return True
    def scatter(s, kinds, n, area, solid=True, gap=2, tries=4000):
        x0, y0, x1, y1 = area; placed = 0
        for _ in range(tries):
            if placed >= n: break
            x, y = s.rng.randint(x0, x1), s.rng.randint(y0, y1)
            if not s.ok(x, y): continue
            if any(s.ok(x + i, y + j) and s.busy[y + j][x + i] == 2 for i in range(-gap, gap + 1) for j in range(-gap, gap + 1)): continue
            if s.obj(s.rng.choice(kinds), x, y, solid=solid):
                s.busy[y][x] = 2; placed += 1
    def sprinkle(s, ch, frac, seed, thr):
        nz = noise(s.w, s.h, 5, seed)
        for y in range(s.h):
            for x in range(s.w):
                if s.g[y][x] == '.' and not s.busy[y][x] and nz[y][x] > thr and s.rng.random() < frac: s.g[y][x] = ch
    def npc(s, key, x, y, d=0):
        s.npcs.append([key, x, y, d]); s.busy[y][x] = 1
    def dump(s, start, fx='petals'):
        for y in range(s.h):
            for x in range(s.w):
                if s.g[y][x] == '~': s.sol[y][x] = 1
                if s.g[y][x] == '=': s.sol[y][x] = 0
        d = {'id': s.id, 'name': s.name, 'w': s.w, 'h': s.h, 'fx': fx,
             'g': [''.join(r) for r in s.g], 'solid': [''.join(map(str, r)) for r in s.sol],
             'objs': s.objs, 'blds': s.blds, 'npcs': s.npcs, 'exits': s.exits, 'locks': s.locks,
             'shade': ['0' * s.w for _ in range(s.h)], 'bdir': s.bdir, 'zones': s.zones, 'spawns': s.spawns, 'start': start}
        json.dump(d, open(f'godot/data/map_{s.id}.json', 'w'), ensure_ascii=False, separators=(',', ':'))

# ═════════ 사비성 ═════════
W, H = 84, 66
m = M('sabi', '사비성', W, H, 7)
cn = noise(W, H, 6, 11); rv = noise(W, H, 5, 12)
def coast(y): return 8 + 3 * math.sin(y / 7.0) + (cn[y][0] - .5) * 4
def river(x): return 55 + 3 * math.sin(x / 9.0) + (rv[0][x] - .5) * 2
# 바다·모래
for y in range(H):
    c = coast(y)
    for x in range(W):
        if x < c: m.set(x, y, '~')
        elif x < c + 3 + cn[y][x] * 2: m.set(x, y, 's')
# 백마강 (동→서, 바다로)
for x in range(W):
    r = river(x)
    for y in range(H):
        if abs(y - r) < 2.3: m.set(x, y, '~')
        elif abs(y - r) < 3.3 + rv[y][x] and m.g[y][x] == '.': m.set(x, y, 's')
# 궁남지
m.blob(31, 47, 4.5, 2.6, '~', seed=3)
# 길: 남북 큰길(궁 → 다리), 동서 길, 장터 길, 바닷가 길
BX = 44
m.road([(42, 17), (43, 24), (41, 31), (43, 38), (42, 45), (BX, 51)], 2)
m.road([(13, 34), (22, 33), (32, 35), (42, 34), (55, 32), (68, 34), (W - 1, 33)], 2)
m.road([(22, 33), (21, 27), (24, 22)], 2)
m.road([(13, 34), (14, 42), (16, 47)], 2)
m.road([(55, 32), (60, 38), (61, 42)], 2)
m.road([(68, 34), (72, 28)], 2)
m.road([(BX, 59), (BX, H - 1)], 2)
# 다리
r0 = int(river(BX) - 2.5); r1 = int(river(BX) + 2.5)
for y in range(r0 - 1, r1 + 2):
    for x in (BX, BX + 1):
        if m.g[y][x] in '~s': m.set(x, y, '='); m.bdir[f'{x},{y}'] = 1
m.road([(BX, 50), (BX, r0)], 2); m.road([(BX, r1 + 1), (BX, 60)], 2)
# 궁 앞 박석 마당
for y in range(15, 21):
    for x in range(34, 51): m.set(x, y, 'p')
# ── 건물 ──
m.yard(37, 12, 11, 3, 0); d = m.bld('palace', 37, 12, 11, 3, '사비궁')
m.yard(53, 20, 9, 3); dh = m.bld('hall', 53, 20, 9, 3, '관아 무사청')
m.yard(70, 21, 5, 3); do_ = m.bld('observatory', 70, 21, 5, 3, '일관대')
m.yard(58, 39, 9, 3); dt = m.bld('temple', 58, 39, 9, 3, '정림사')
m.yard(17, 22, 15, 14, 1)   # 장터 마당
dv = m.bld('tavern', 17, 22, 7, 3, '나루 주막')
dsh = m.bld('shop', 26, 22, 5, 3, '고운이네 저잣가게')
dsm = m.bld('smith', 17, 30, 5, 3, '쇠돌네 대장간')
dst = m.bld('storage', 26, 30, 5, 3, '나루 창고')
m.yard(12, 40, 5, 3); dhd = m.bld('hideout', 12, 40, 5, 3, '')
m.yard(13, 10, 5, 3); dsr = m.bld('shrine', 13, 10, 5, 3, '수성당')
m.yard(14, 49, 5, 3); m.bld('fisher', 14, 49, 5, 3)
m.yard(19, 17, 5, 2); m.bld('fisher', 19, 15, 5, 3)
m.bld('beacon', 72, 4, 3, 2)
for (hx, hy, k) in [(49, 25, 'house2'), (63, 26, 'house'), (49, 40, 'house'), (67, 45, 'house2'), (74, 39, 'house'), (34, 25, 'house'), (52, 46, 'house2'), (75, 11, 'house'), (60, 9, 'house2')]:
    m.yard(hx, hy, 5, 3, 0); m.bld(k, hx, hy, 5, 3)
# ── 나무·풀 ──
# 부소산 숲 (북쪽)
for y in range(0, 9):
    for x in range(10, W):
        if m.g[y][x] == '.' and not m.busy[y][x] and m.rng.random() < (.55 if y < 5 else .25) and (x + y) % 2 == 0:
            m.obj(m.rng.choice(['pine', 'pine', 'pine2', 'oak']), x, y)
m.scatter(['cherry'], 10, (30, 20, 70, 50), gap=4)
m.scatter(['oak', 'pine2'], 8, (12, 10, 80, 50), gap=5)
m.scatter(['pine'], 8, (8, 0, 20, 60), gap=3)          # 바닷가 해송
for x in range(10, W, 3):   # 강가 버드나무
    y = int(river(x) - 4.5)
    if m.rng.random() < .55: m.obj('willow', x, y)
for a in range(0, 360, 50):  # 궁남지 둘레
    x = int(31 + 6.5 * math.cos(math.radians(a))); y = int(47 + 4 * math.sin(math.radians(a)))
    m.obj('willow' if a % 100 else 'cherry', x, y)
for (x, y) in [(29, 47), (32, 46), (33, 48)]: m.obj('lily', x, y, solid=False, force=True)
m.obj('bigtree', 47, 29, 2)
m.obj('pagoda', 62, 44)
for (x, y) in [(20, 27), (24, 27), (28, 27)]: m.obj(m.rng.choice(['stall_r', 'stall_b', 'stall_g']), x, y, 2)
m.obj('well', 32, 31); m.obj('jars', 22, 35); m.obj('well', 56, 35)
m.scatter(['bush'], 18, (10, 8, 82, 62), gap=3)
# 강 남쪽
for y in range(59, H):
    for x in range(10, W):
        if m.g[y][x] == '.' and not m.busy[y][x] and m.rng.random() < .12 and abs(x - BX) > 3: m.obj(m.rng.choice(['pine2', 'oak', 'bush']), x, y)
m.sprinkle('g', .5, 21, .62); m.sprinkle('*', .35, 22, .7)
# ── 사람 ──
m.npc('chief', 42, 18, 0)
for (dx, dy), k in [(dh, 'm_warrior'), (do_, 'm_mage'), (dt, 'm_priest'), (dhd, 'm_rogue'), (dsr, 'shrine'), (dv, 'jumo'), (dsm, 'smith'), (dsh, 'tailor'), (dst, 'storage')]:
    m.npc(k, dx + 1, dy, 0)
for k, x, y in [('v_guard', 38, 19), ('v_guard', 47, 19), ('gate', BX - 1, r0 - 2), ('v_merchant', 25, 28), ('v_merchant', 30, 34), ('v_child', 46, 36),
                ('v_child', 58, 30), ('v_elder', 36, 47), ('v_woman', 22, 53), ('v_farmer', 66, 37), ('v_elder', 51, 31), ('v_woman', 60, 50)]:
    if m.g[y][x] in '~': continue
    m.npc(k, x, y, 0)
# ── 출구 ──
for x in range(BX - 1, BX + 3): m.exits.append([x, H - 1, 'baekma', 34 + (x - BX), 1, 0])
for y in range(31, 36): m.locks.append([W - 1, y, '웅진 가는 길 — 아직 갈 수 없어요 (다음 빌드)'])
m.zones = [{'y0': 0, 'y1': 8, 'name': '부소산'}, {'y0': 9, 'y1': 52, 'name': '사비성'}, {'y0': 53, 'y1': 99, 'name': '백마강 나루터'}]
m.dump({'x': 43, 'y': 24, 'dir': 0})

# ═════════ 백마강 나루 (첫 사냥터) ═════════
W, H = 72, 64
f = M('baekma', '백마강 들판', W, H, 9)
cn = noise(W, H, 6, 31)
for y in range(H):
    c = 6 + 2 * math.sin(y / 6.0) + (cn[y][0] - .5) * 3
    for x in range(W):
        if x < c: f.set(x, y, '~')
        elif x < c + 2 + cn[y][x] * 2: f.set(x, y, 's')
f.blob(30, 30, 7, 3.5, '~', seed=5)           # 갈대 늪
f.blob(52, 46, 5, 2.5, '~', seed=6)
f.road([(34, 0), (36, 8), (33, 16), (38, 24), (44, 32), (40, 42), (36, 52), (37, H - 1)], 2)
f.road([(38, 24), (52, 22), (W - 1, 25)], 2)
for a in range(0, 360, 20):
    for cx, cy, rx, ry in [(30, 30, 9, 5), (52, 46, 7, 4)]:
        x = int(cx + rx * math.cos(math.radians(a))); y = int(cy + ry * math.sin(math.radians(a)))
        f.obj('reeds', x, y, solid=False)
f.scatter(['oak', 'pine2', 'cherry'], 14, (8, 2, 70, 20), gap=3)
f.scatter(['pine2', 'pine', 'oak'], 30, (8, 40, 70, 62), gap=2)
f.scatter(['bush'], 24, (8, 2, 70, 62), gap=2)
f.sprinkle('g', .55, 41, .55); f.sprinkle('*', .3, 42, .68)
f.spawns = [{'mon': 'rabbit', 'n': 14, 'x': 10, 'y': 3, 'w': 58, 'h': 18}, {'mon': 'squirrel', 'n': 10, 'x': 10, 'y': 3, 'w': 58, 'h': 18},
            {'mon': 'rat', 'n': 8, 'x': 10, 'y': 20, 'w': 58, 'h': 16}, {'mon': 'snake', 'n': 6, 'x': 18, 'y': 22, 'w': 44, 'h': 18},
            {'mon': 'fox', 'n': 8, 'x': 10, 'y': 40, 'w': 58, 'h': 20}, {'mon': 'wild_dog', 'n': 5, 'x': 10, 'y': 42, 'w': 58, 'h': 18}]
for x in range(33, 37): f.exits.append([x, 0, 'sabi', 43 + (x - 34), 64, 3])
for x in range(35, 40): f.locks.append([x, H - 1, '갯벌 마을 — 아직 갈 수 없어요 (다음 빌드)'])
for y in range(23, 28): f.locks.append([W - 1, y, '금강 상류 — 아직 갈 수 없어요 (다음 빌드)'])
f.zones = [{'y0': 0, 'y1': 19, 'name': '나루 들판'}, {'y0': 20, 'y1': 39, 'name': '갈대 늪'}, {'y0': 40, 'y1': 99, 'name': '솔밭 언덕'}]
f.dump(None, fx='leaves')
print('maps ok', len(m.objs), len(f.objs))
