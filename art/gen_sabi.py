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
m.road([(62, 24), (64, 16), (63, 8), (64, 0)], 2)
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
for (hx, hy, k) in [(49, 25, 'house2'), (63, 26, 'house'), (49, 40, 'house'), (67, 45, 'house2'), (74, 39, 'house'), (52, 46, 'house2'), (75, 11, 'house'), (60, 9, 'house2')]:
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
m.yard(34, 25, 5, 3, 0); dyb = m.bld('shop', 34, 25, 5, 3, '약방')
for o, x, y, w in [('banner', 16, 21, 1), ('banner', 30, 21, 1), ('lantern', 36, 20, 1), ('lantern', 48, 20, 1), ('torch', 52, 24, 1), ('torch', 62, 24, 1),
                   ('fishrack', 13, 46, 2), ('net', 19, 52, 2), ('boat', 9, 40, 2), ('sailboat', 3, 30, 2), ('sailboat', 2, 50, 2), ('dock', 9, 44, 2),
                   ('jars', 20, 47, 1), ('cart', 37, 31, 2), ('firewood', 22, 31, 1), ('pagoda2', 64, 37, 1), ('sotdae', 70, 31, 1), ('sign', 46, 49, 1),
                   ('jangseung', 41, 51, 1), ('rock', 8, 33, 1), ('searock', 4, 20, 1), ('searock', 5, 38, 1), ('stall', 30, 28, 2)]:
    m.obj(o, x, y, w, force=o in ('boat', 'sailboat', 'dock', 'searock'), solid=o not in ('boat', 'sailboat', 'dock'))
m.scatter(['bush'], 18, (10, 8, 82, 62), gap=3)
# 강 남쪽
for y in range(59, H):
    for x in range(10, W):
        if m.g[y][x] == '.' and not m.busy[y][x] and m.rng.random() < .12 and abs(x - BX) > 3: m.obj(m.rng.choice(['pine2', 'oak', 'bush']), x, y)
m.sprinkle('g', .5, 21, .62); m.sprinkle('*', .35, 22, .7)
# ── 사람 ──
m.npc('chief', 42, 18, 0)
for (dx, dy), k in [(dh, 'm_warrior'), (do_, 'm_mage'), (dt, 'm_priest'), (dhd, 'm_rogue'), (dsr, 'shrine'), (dv, 'jumo'), (dsm, 'smith'), (dsh, 'tailor'), (dst, 'storage'), (dyb, 'herbalist')]:
    m.npc(k, dx + 1, dy, 0)
for k, x, y in [('v_guard', 38, 19), ('v_guard', 47, 19), ('gate', BX - 1, r0 - 2), ('v_merchant', 25, 28), ('v_merchant', 30, 34), ('v_child', 46, 36),
                ('v_child', 58, 30), ('v_elder', 36, 47), ('v_woman', 22, 53), ('ferry', 17, 44), ('diver', 15, 30), ('v_farmer', 66, 37), ('v_elder', 51, 31), ('v_woman', 60, 50)]:
    if m.g[y][x] in '~': continue
    m.npc(k, x, y, 0)
# ── 출구 ──
for x in range(BX - 1, BX + 3): m.exits.append([x, H - 1, 'baekma', 34 + (x - BX), 1, 0])
for x in range(63, 66): m.exits.append([x, 0, 'busosan', 40 + (x - 64), 62, 3])
for y in range(31, 36): m.locks.append([W - 1, y, '웅진 가는 길 — 아직 갈 수 없어요 (다음 빌드)'])
m.zones = [{'y0': 0, 'y1': 8, 'name': '부소산 기슭'}, {'y0': 9, 'y1': 52, 'name': '사비성'}, {'y0': 53, 'y1': 99, 'name': '백마강 나루터'}]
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
f.spawns = [{'mon': 'rabbit', 'n': 12, 'x': 10, 'y': 3, 'w': 58, 'h': 18}, {'mon': 'squirrel', 'n': 9, 'x': 10, 'y': 3, 'w': 58, 'h': 18},
            {'mon': 'kkwong', 'n': 6, 'x': 10, 'y': 3, 'w': 58, 'h': 18}, {'mon': 'rat', 'n': 7, 'x': 10, 'y': 20, 'w': 58, 'h': 16},
            {'mon': 'dukkeobi', 'n': 6, 'x': 18, 'y': 22, 'w': 44, 'h': 18}, {'mon': 'snake', 'n': 5, 'x': 18, 'y': 22, 'w': 44, 'h': 18},
            {'mon': 'sudal', 'n': 4, 'x': 8, 'y': 4, 'w': 10, 'h': 56}, {'mon': 'neoguri', 'n': 6, 'x': 10, 'y': 40, 'w': 58, 'h': 20},
            {'mon': 'fox', 'n': 6, 'x': 10, 'y': 40, 'w': 58, 'h': 20}, {'mon': 'wild_dog', 'n': 4, 'x': 10, 'y': 42, 'w': 58, 'h': 18}]
def cave_door(mm, x, y, target, tx, ty):
    for xx in range(x - 1, x + 2):
        for yy in range(y - 3, y + 1):
            if mm.ok(xx, yy): mm.busy[yy][xx] = 1; mm.sol[yy][xx] = 1 if not (xx == x and yy == y) else 0
            if mm.ok(xx, yy) and mm.g[yy][xx] in '~gs*': mm.g[yy][xx] = '.'
    mm.objs.append(['cave', x - 1, y, 3]); mm.exits.append([x, y, target, tx, ty, 0])
    for yy in range(y + 1, y + 3):
        if mm.ok(x, yy): mm.busy[yy][x] = 1
cave_door(f, 60, 9, 'jat_1', 0, 0); cave_door(f, 21, 35, 'snake_1', 0, 0)
f.obj('sign', 37, 4); f.obj('sign', 57, 11)
for x in range(35, 40): f.exits.append([x, H - 1, 'getbeol', 40 + (x - 37), 1, 0])
for x in range(33, 37): f.exits.append([x, 0, 'sabi', 43 + (x - 34), 64, 3])
for y in range(23, 28): f.locks.append([W - 1, y, '금강 상류 — 아직 갈 수 없어요 (다음 빌드)'])
f.zones = [{'y0': 0, 'y1': 19, 'name': '나루 들판'}, {'y0': 20, 'y1': 39, 'name': '갈대 늪'}, {'y0': 40, 'y1': 99, 'name': '솔밭 언덕'}]
f.dump(None, fx='leaves')


# ═════════ 부소산 뒷산 (사비성 북쪽, 7~15) ═════════
W, H = 80, 64
b = M('busosan', '부소산 뒷산', W, H, 21)
b.road([(40, H - 1), (41, 52), (36, 44), (40, 34), (46, 26), (44, 16), (40, 8)], 2)
b.road([(40, 34), (24, 30), (14, 22)], 2); b.road([(46, 26), (62, 22), (70, 12)], 2)
b.blob(58, 44, 5, 3, '~', seed=8)
cave_door(b, 14, 20, 'fox_1', 0, 0); cave_door(b, 70, 10, 'bear_1', 0, 0); cave_door(b, 40, 6, 'tomb_1', 0, 0)
for (x, y) in [(13, 23), (69, 13), (42, 9)]: b.obj('sign', x, y)
b.obj('jangseung', 38, 9); b.obj('torch', 37, 7); b.obj('torch', 43, 7); b.obj('stonewall', 34, 10, 2); b.obj('stonewall', 44, 10, 2)
for y in range(H):
    for x in range(W):
        if b.g[y][x] == '.' and not b.busy[y][x] and b.rng.random() < (.3 if (x < 10 or x > 72 or y < 4) else .1) and (x * 3 + y) % 2 == 0:
            b.obj(b.rng.choice(['pine', 'pine', 'pine2', 'oak', 'oak', 'bush']), x, y)
b.scatter(['rock'], 10, (4, 4, 76, 60), gap=3)
b.sprinkle('g', .55, 51, .55); b.sprinkle('*', .25, 52, .7)
b.spawns = [{'mon': 'gorani', 'n': 8, 'x': 6, 'y': 40, 'w': 68, 'h': 20}, {'mon': 'ojeori', 'n': 7, 'x': 6, 'y': 40, 'w': 68, 'h': 20},
            {'mon': 'salkwaengi', 'n': 7, 'x': 6, 'y': 20, 'w': 68, 'h': 20}, {'mon': 'wolf', 'n': 6, 'x': 6, 'y': 6, 'w': 68, 'h': 16},
            {'mon': 'fox', 'n': 5, 'x': 6, 'y': 20, 'w': 30, 'h': 20}, {'mon': 'boar', 'n': 1, 'x': 60, 'y': 30, 'w': 12, 'h': 10}]
for x in range(39, 42): b.exits.append([x, H - 1, 'sabi', 64 + (x - 40), 1, 0])
b.zones = [{'y0': 0, 'y1': 19, 'name': '왕릉 골짜기 어귀'}, {'y0': 20, 'y1': 39, 'name': '삵 바위 고개'}, {'y0': 40, 'y1': 99, 'name': '고라니 숲'}]
b.dump(None, fx='leaves')

# ═════════ 서해 갯벌 (백마강 들판 남쪽, 9~18) ═════════
W, H = 80, 60
e = M('getbeol', '서해 갯벌', W, H, 31)
cn = noise(W, H, 6, 61)
for y in range(H):
    for x in range(W):
        sea = 30 - y * .15 + (cn[y][x] - .5) * 6
        if x < sea - 10: e.set(x, y, '~')
        elif x < sea: e.set(x, y, 'h')        # 갯벌
        elif x < sea + 4: e.set(x, y, 's')
for (cx, cy) in [(60, 20), (66, 36), (58, 50)]:      # 염전 (네모난 모래 칸)
    for y in range(cy - 3, cy + 3):
        for x in range(cx - 5, cx + 5): e.set(x, y, 's')
e.road([(40, 0), (44, 10), (50, 20), (52, 34), (48, 46), (50, H - 1)], 2)
cave_door(e, 18, 46, 'sea_1', 0, 0); e.obj('sign', 20, 48)
for o, x, y, w in [('saltpile', 58, 19, 1), ('saltpile', 62, 21, 1), ('saltpile', 65, 35, 1), ('saltpile', 56, 49, 1), ('fishrack', 46, 26, 2),
                   ('net', 55, 30, 2), ('dock', 26, 14, 2), ('boat', 22, 15, 2), ('wreck', 12, 30, 3), ('sailboat', 6, 8, 2), ('sailboat', 4, 40, 2),
                   ('searock', 10, 20, 1), ('searock', 14, 52, 1), ('firewood', 70, 28, 1), ('jars', 72, 44, 1)]:
    e.obj(o, x, y, w, force=True, solid=o not in ('boat', 'sailboat', 'dock'))
for (hx, hy, k) in [(64, 8, 'fisher'), (70, 46, 'fisher'), (72, 24, 'house')]:
    e.yard(hx, hy, 5, 3, 0); e.bld(k, hx, hy, 5, 3)
e.scatter(['pine'], 22, (54, 2, 78, 58), gap=3); e.scatter(['bush'], 10, (54, 2, 78, 58), gap=3)
e.npc('diver', 50, 12, 0); e.npc('ferry', 60, 40, 0)
e.spawns = [{'mon': 'galmaegi', 'n': 9, 'x': 30, 'y': 2, 'w': 26, 'h': 56}, {'mon': 'kkotge', 'n': 10, 'x': 16, 'y': 6, 'w': 24, 'h': 50},
            {'mon': 'gaetgajae', 'n': 5, 'x': 14, 'y': 30, 'w': 22, 'h': 26}]
for x in range(39, 42): e.exits.append([x, 0, 'baekma', 37 + (x - 40), 62, 3])
for x in range(49, 52): e.locks.append([x, H - 1, '고군산 가는 배 — 아직 뜨지 않아요 (다음 빌드)'])
e.zones = [{'y0': 0, 'y1': 99, 'name': '서해 갯벌'}]
e.dump(None, fx='leaves')

# ═════════ 던전 (굴) ═════════
from collections import deque
def cave(mid, name, w, h, seed, floor, mons, up, down=None, boss=None, deco=('rock',), puddle=False):
    c = M(mid, name, w, h, seed)
    rng = np.random.default_rng(seed)
    a = rng.random((h, w)) < .47
    a[0, :] = a[-1, :] = True; a[:, 0] = a[:, -1] = True
    for _ in range(5):
        n = ndimage.convolve(a.astype(int), np.ones((3, 3), int), mode='constant', cval=1)
        a = n >= 5
        a[0, :] = a[-1, :] = True; a[:, 0] = a[:, -1] = True
    lab, k = ndimage.label(~a); big = np.argmax(ndimage.sum(~a, lab, range(1, k + 1))) + 1
    fl = lab == big
    # 입구: 아래쪽 가운데에서 가장 가까운 바닥
    ys, xs = np.nonzero(fl)
    i = np.argmin((xs - w / 2) ** 2 + (ys - (h - 3)) ** 2 * 3); sx, sy = int(xs[i]), int(ys[i])
    for y in range(sy, h): fl[y, sx] = True
    dist = {(sx, sy): 0}; q = deque([(sx, sy)])
    while q:
        x, y = q.popleft()
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nx, ny = x + dx, y + dy
            if 0 <= nx < w and 0 <= ny < h and fl[ny, nx] and (nx, ny) not in dist: dist[(nx, ny)] = dist[(x, y)] + 1; q.append((nx, ny))
    far = max(dist, key=dist.get)
    for y in range(h):
        for x in range(w):
            if fl[y, x]:
                c.g[y][x] = floor
                if puddle and rng.random() < .04: c.g[y][x] = '~'
            else:
                edge = any(0 <= y + j < h and 0 <= x + i < w and fl[y + j, x + i] for i in (-1, 0, 1) for j in (-1, 0, 1))
                c.g[y][x] = 'v'; c.sol[y][x] = 1; c.busy[y][x] = 1
                if edge and (x + y) % 2 == 0: c.objs.append([deco[(x * 7 + y) % len(deco)], x, y, 1])
    for (x, y) in [(sx, h - 1), (sx, h - 2)]: c.g[y][x] = floor; c.sol[y][x] = 0
    c.exits.append([sx, h - 1, up[0], up[1], up[2], 0]); c.busy[h - 2][sx] = 1
    c.objs.append(['torch', sx - 1, h - 3, 1]) if fl[h - 3, sx - 1] else None
    if down:
        fx_, fy_ = far
        c.objs.append(['cave', fx_ - 1, fy_, 3]); c.exits.append([fx_, fy_, down, 0, 0, 0]); c.busy[fy_][fx_] = 1
        c.hole_back = min([(x, y) for (x, y) in dist if abs(x - fx_) + abs(y - fy_) == 1], key=lambda p: -p[1])
    floor_cells = [(x, y) for (x, y), d in dist.items() if d > 6 and c.g[y][x] == floor]
    for mon, n in mons:
        for _ in range(n):
            x, y = floor_cells[rng.integers(len(floor_cells))]
            c.spawns.append({'mon': mon, 'n': 1, 'x': x - 1, 'y': y - 1, 'w': 3, 'h': 3})
    if boss:
        x, y = far; c.spawns.append({'mon': boss, 'n': 1, 'x': x - 2, 'y': y - 3, 'w': 4, 'h': 3})
    c.zones = [{'y0': 0, 'y1': 999, 'name': name}]
    c.start_xy = (sx, h - 2)
    return c
DUN = [
 ('jat', '잣나무 굴', 'baekma', (60, 10), 's', [[('squirrel', 10), ('rat', 8)], [('big_squirrel', 10), ('squirrel', 6)]], 'old_squirrel', ('rock', 'stump')),
 ('snake', '갈대 늪 뱀굴', 'baekma', (21, 36), 'h', [[('snake', 8), ('dukkeobi', 6)], [('watersnake', 10), ('snake', 6)], [('salmosa', 10), ('watersnake', 6)]], 'baeksa', ('rock', 'reeds')),
 ('fox', '불여우 바위굴', 'busosan', (14, 21), 'y', [[('fox', 8), ('bulyeou', 5)], [('bulyeou', 10), ('yeoubul', 6)], [('bulyeou', 8), ('yeoubul', 10)]], 'sekkori', ('rock',)),
 ('sea', '갯바위 동굴', 'getbeol', (18, 47), 's', [[('kkotge', 10), ('bakjwi', 5)], [('gaetgajae', 8), ('seasnake', 6), ('bakjwi', 4)], [('gaetgajae', 8), ('seasnake', 8)]], 'muneo', ('searock', 'rock')),
 ('bear', '곰나루 굴', 'busosan', (70, 11), 'h', [[('bear_m', 8), ('wolf', 6)], [('bear_m', 8), ('wolf', 6), ('bakjwi', 4)], [('bear_m', 6), ('bear', 2)]], 'heukgom', ('rock', 'stump')),
 ('tomb', '옛 왕릉 석실', 'busosan', (40, 7), 'p', [[('haegol_byeongsa', 8), ('bakjwi', 6)], [('haegol_byeongsa', 8), ('haegol_gungsu', 6)], [('haegol_gungsu', 6), ('haegol_byeongsa', 6), ('dokkaebibul', 6)]], 'jinmyosu', ('rock', 'lantern'))]
starts = {}
for key, name, field, (ex, ey), floor, floors, boss, deco in DUN:
    nf = len(floors); cs = []
    for i in range(nf):
        mid = f'{key}_{i + 1}'
        up = (field, ex, ey) if i == 0 else (f'{key}_{i}', 0, 0)
        cs.append(cave(mid, f'{name} {i + 1}층', 38, 30, sum(map(ord, mid)) * 37 + i, floor, floors[i], up,
                       down=f'{key}_{i + 2}' if i < nf - 1 else None, boss=boss if i == nf - 1 else None, deco=deco, puddle=key in ('snake', 'sea')))
    for i, c in enumerate(cs):
        # 아래층으로 내려가면 그 층 입구에, 위로 올라가면 윗층 내려가는 구멍 앞에
        for exn in c.exits:
            if exn[2].startswith(key + '_'):
                tgt = cs[int(exn[2].split('_')[-1]) - 1]
                if int(exn[2].split('_')[-1]) > i + 1: exn[3], exn[4] = tgt.start_xy
                else:
                    exn[3], exn[4] = tgt.hole_back
        c.dump({'x': c.start_xy[0], 'y': c.start_xy[1], 'dir': 3}, fx='dark')
    starts[key + '_1'] = cs[0].start_xy
starts = starts
for fid in ['baekma', 'busosan', 'getbeol']:
    pth = f'godot/data/map_{fid}.json'; d = json.load(open(pth))
    for exn in d['exits']:
        if exn[2] in starts: exn[3], exn[4] = starts[exn[2]]
    json.dump(d, open(pth, 'w'), ensure_ascii=False, separators=(',', ':'))
print('maps ok')
