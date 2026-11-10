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

# ═════════ 사비성 (110×84) ═════════
# 큰 짜임: 북쪽 부소산 숲 · 성벽 두른 사비궁 · 궁 앞 큰길(남북) · 동서 큰길 두 줄 · 서쪽 장터와 갯마을 · 동쪽 대감댁·정림사·궁남지 · 남쪽 초가 마을 · 백마강 다리
W, H = 110, 84; SH = H
m = M('sabi', '사비성', W, H, 7)
cn = noise(W, H, 6, 11); rv = noise(W, H, 5, 12)
def coast(y): return 9 + 2.5 * math.sin(y / 8.0) + (cn[y][0] - .5) * 3
def river(x): return 71 + 1.6 * math.sin(x / 11.0) + (rv[0][x] - .5) * 1.5
for y in range(H):
    c = coast(y)
    for x in range(W):
        if x < c: m.set(x, y, '~')
        elif x < c + 3 + cn[y][x] * 2: m.set(x, y, 's')
for x in range(W):
    r = river(x)
    for y in range(H):
        if abs(y - r) < 2.4: m.set(x, y, '~')
        elif abs(y - r) < 3.2 + rv[y][x] * .8 and m.g[y][x] == '.': m.set(x, y, 's')

def rect(x0, y0, x1, y1, c, keep='~='):
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            if m.ok(x, y) and m.g[y][x] not in keep: m.g[y][x] = c
def busy(x0, y0, x1, y1):
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            if m.ok(x, y): m.busy[y][x] = 1
def piece(kind, x, y):
    m.objs.append([kind, x, y, 1]); m.sol[y][x] = 1; m.busy[y][x] = 1
def walls(x0, y0, x1, y1, kind, gate=None, top=True):
    """담 두르기: 가로는 _h, 세로는 _v 조각. gate=(x, 너비) 아래쪽 문"""
    h = 'fence' if kind == 'fence' else 'swall'
    for x in range(x0, x1 + 1):
        if top: piece((h + '_h2') if h == 'fence' and x % 2 else h + '_h', x, y0)
        if gate and gate[0] <= x < gate[0] + gate[1]: continue
        piece((h + '_h2') if h == 'fence' and x % 2 else h + '_h', x, y1)
    for y in range(y0 + 1, y1):
        piece(h + '_v', x0, y); piece(h + '_v', x1, y)

def home(x, y, noble, face='s'):
    """담 두른 집 한 채. 초가=나무 울타리(9×8), 기와=돌담(13×10). 문은 아래쪽 가운데, 문에서 집 문까지 흙길"""
    w, hh = (13, 10) if noble else (9, 8)
    rect(x + 1, y + 1, x + w - 2, y + hh - 2, '.', '~')
    bx = x + (w - 5) // 2; by = y + 2
    m.bld('house2' if noble else m.rng.choice(['house', 'house', 'fisher']) if x < 24 else ('house2' if noble else 'house'), bx, by, 5, 3)
    door = bx + 2
    rect(bx - 1, by + 3, bx + 5, by + 3, 'y', '~')                 # 집 앞 마당 한 줄
    gx = door
    for yy in range(by + 3, y + hh): m.set(gx, yy, 'p' if noble else 'y')
    walls(x, y, x + w - 1, y + hh - 1, 'swall' if noble else 'fence', (gx, 1))
    busy(x, y, x + w - 1, y + hh - 1)
    # 마당 꾸미기: 구석 나무, 장독, 꽃
    in_l, in_r, in_b = x + 1, x + w - 2, y + hh - 2
    m.objs.append(['ytree_c' if noble else 'ytree_o', in_l, in_b, 1]); m.sol[in_b][in_l] = 1
    m.objs.append(['jars', in_r, by + 3 if noble else in_b, 1]); m.sol[by + 3 if noble else in_b][in_r] = 1
    if noble:
        m.objs.append(['ytree_c', in_r, in_b, 1]); m.sol[in_b][in_r] = 1
        for fx_ in (in_l + 1, in_r - 1): m.set(fx_, in_b, '*')
        m.objs.append(['well', in_l, by + 3, 1]); m.sol[by + 3][in_l] = 1
    else:
        m.objs.append(['firewood', in_r, y + 2, 1]); m.sol[y + 2][in_r] = 1
        m.set(in_l + 1, in_b, '*')
    return gx, y + hh       # 대문 밖 칸

def lane(pts, c=','): m.road(pts, 1, c)

# ── 큰길 ──
AX = 55                    # 궁 앞 큰길 (55~57)
rect(48, 25, 64, 29, 'p')                          # 궁문 앞 박석 마당
m.road([(AX + 1, 25), (AX + 1, 66)], 3)
r0 = int(min(river(x) for x in range(AX, AX + 3)) - 3); r1 = int(max(river(x) for x in range(AX, AX + 3)) + 3)
for y in range(r0, r1 + 1):
    for x in range(AX, AX + 3):
        if m.g[y][x] in '~s': m.set(x, y, '='); m.bdir[f'{x},{y}'] = 1
m.road([(AX + 1, r1 + 1), (AX + 1, H - 1)], 3)
m.road([(13, 39), (40, 39), (70, 39), (W - 1, 39)], 2)        # 동서 윗길
m.road([(16, 55), (50, 55), (80, 55), (100, 55)], 2)          # 동서 아랫길
m.road([(13, 39), (14, 48), (16, 55)], 2)                    # 바닷가 길
m.road([(88, 39), (88, 30), (86, 16), (86, 0)], 2)           # 부소산 가는 길
m.road([(17, 66), (AX, 66)], 1); m.road([(AX + 3, 66), (98, 66)], 1)   # 강가 골목

# ── 사비궁 (성벽 · 궁문) ──
PX0, PY0, PX1, PY1 = 41, 8, 72, 24
rect(PX0 + 1, PY0 + 1, PX1 - 1, PY1 - 1, '.')
rect(50, 15, 62, 23, 'p'); rect(AX, 16, AX + 2, 23, 'p')
for x in range(PX0, PX1 + 1): piece('swall_h', x, PY0)
for y in range(PY0 + 1, PY1): piece('swall_v', PX0, y); piece('swall_v', PX1, y)
for x in (PX0, PX0 + 4, PX0 + 8, 61, 65, 69):          # 앞 성벽: 4칸 조각
    if x + 3 <= PX1: m.objs.append(['castle4', x, PY1, 4])
for x in range(PX0, PX1 + 1):
    if not (53 <= x <= 59): m.sol[PY1][x] = 1
piece('swall_v', PX1, PY1 - 1) if False else None
m.bld('gate', 53, PY1 - 2, 7, 3)
for y in range(PY1 - 2, PY1 + 1):
    for x in range(AX, AX + 3): m.sol[y][x] = 0
busy(PX0, PY0, PX1, PY1)
dp = m.bld('palace', 51, 11, 11, 3, '사비궁')
dh = m.bld('hall', 42, 16, 9, 3, '관아 무사청')
for (x, y) in [(43, 10), (69, 10), (43, 22), (69, 22), (64, 11), (48, 11)]: m.objs.append(['pine', x, y, 1]); m.sol[y][x] = 1
for (x, y) in [(50, 15), (62, 15)]: m.objs.append(['lantern', x, y, 1]); m.sol[y][x] = 1
for (x, y) in [(64, 17), (67, 17), (70, 17)]: m.objs.append(['banner', x, y, 1]); m.sol[y][x] = 1
m.set(46, 19, 'y'); m.road([(46, 19), (46, 21), (AX, 21)], 1, 'p')
m.objs.append(['pagoda', 66, 20, 1]); m.sol[20][66] = 1

# ── 북서: 바닷가 바위곶 수성당 ──
rect(13, 9, 19, 14, 'y'); dsr = m.bld('shrine', 13, 9, 5, 3, '수성당')
for (x, y) in [(12, 12), (19, 10), (11, 15), (20, 14)]:
    if m.ok(x, y): m.objs.append(['rock', x, y, 1]); m.sol[y][x] = 1
m.objs.append(['sotdae', 19, 12, 1]); m.sol[12][19] = 1
busy(11, 6, 21, 15); m.road([(15, 12), (16, 20), (14, 30), (13, 39)], 1)

# ── 북서 들: 밭 · 허수아비 · 도둑 은신처(솔숲 속) ──
rect(22, 27, 34, 34, 'h'); rect(24, 18, 33, 23, 'h')
for y in (29, 32): 
    for x in range(23, 34, 2): m.set(x, y, 'y')
m.objs.append(['scarecrow', 28, 30, 1]); m.sol[30][28] = 1
busy(22, 18, 34, 34)
rect(29, 11, 35, 15, 'y'); dhd = m.bld('hideout', 30, 11, 5, 3, '')
busy(28, 9, 37, 16); m.road([(32, 14), (36, 20), (38, 30), (38, 39)], 1)

# ── 대감댁 (돌담 기와집): 궁 동쪽 · 윗길 북쪽 ──
nob = []
for (x, y) in [(74, 10), (74, 26), (92, 26), (40, 27)]:
    gx, gy = home(x, y, True); nob.append((gx, gy))
lane([(80, 36), (80, 39)], 'p'); lane([(98, 36), (98, 39)], 'p'); lane([(46, 37), (46, 39)], 'p'); lane([(80, 20), (80, 25), (88, 25)], 'p')

# ── 일관대 · 봉수대 (북동 언덕) ──
rect(94, 12, 101, 18, 'y'); do_ = m.bld('observatory', 95, 13, 5, 3, '일관대')
busy(93, 11, 103, 19); m.road([(97, 16), (97, 22), (88, 22)], 1)
m.bld('beacon', 100, 3, 3, 2)

# ── 장터 (큰길 서쪽, 두 길 사이) ──
rect(24, 41, 52, 53, 'y'); rect(30, 45, 47, 50, 'p')
dv = m.bld('tavern', 24, 42, 7, 3, '나루 주막')
dsh = m.bld('shop', 33, 42, 5, 3, '고운이네 저잣가게')
dyb = m.bld('shop', 40, 42, 5, 3, '약방')
dsm = m.bld('smith', 47, 42, 5, 3, '쇠돌네 대장간')
dst = m.bld('storage', 24, 49, 5, 3, '나루 창고')
for (o, x, y) in [('stall_r', 31, 47), ('stall_b', 35, 47), ('stall_g', 39, 47), ('stall', 43, 47), ('stall_r', 33, 50), ('stall_b', 41, 50)]:
    m.objs.append([o, x, y, 2]); m.sol[y][x] = m.sol[y][x + 1] = 1
m.objs.append(['well', 37, 51, 1]); m.sol[51][37] = 1
for (o, x, y) in [('banner', 23, 41), ('banner', 52, 41), ('cart', 48, 51), ('jars', 30, 51), ('firewood', 52, 45), ('lantern', 31, 44), ('lantern', 46, 44), ('sign', 53, 40)]:
    m.objs.append([o, x, y, 2 if o == 'cart' else 1]); m.sol[y][x] = 1
    if o == 'cart': m.sol[y][x + 1] = 1
busy(23, 40, 53, 53)

# ── 갯마을 (서쪽 바닷가): 어부 초가 · 나루 · 배 ──
for (x, y) in [(14, 24), (15, 43)]:
    if x + 8 < 24: home(x, y, False)
lane([(18, 32), (16, 36), (14, 39)]); lane([(19, 51), (17, 54)])
# 나루: 모래톱에서 바다 쪽으로 뻗은 나무 다리, 그 옆 물 위에 배
DY = 58
cx0 = int(coast(DY))
for x in range(cx0 - 4, cx0 + 4): m.set(x, DY, '=' if x < cx0 + 1 else 's'); m.bdir[f'{x},{DY}'] = 0
for x in range(cx0 - 4, cx0 + 1):
    m.sol[DY][x] = 0
m.objs.append(['boat', cx0 - 3, DY + 1, 2]); m.objs.append(['boat', cx0 - 2, DY - 1, 2])
m.objs.append(['sailboat', 2, 46, 2]); m.objs.append(['sailboat', 3, 70, 2]); m.objs.append(['wreck', 1, 30, 3])
for (o, x, y, w) in [('fishrack', cx0 + 4, DY - 3, 2), ('net', cx0 + 4, DY + 2, 2), ('saltpile', cx0 + 7, DY + 3, 1), ('jars', cx0 + 7, DY - 2, 1)]:
    m.obj(o, x, y, w, force=True)
for (x, y) in [(4, 20), (5, 38), (3, 58), (6, 64)]: m.objs.append(['searock', x, y, 1]); m.sol[y][x] = 1
busy(cx0 - 5, DY - 4, cx0 + 9, DY + 4)
m.road([(cx0 + 3, DY), (16, 55)], 1)

# ── 정림사 (돌담 안 절 · 오층석탑) ──
TX0, TY0, TX1, TY1 = 64, 42, 86, 53
rect(TX0 + 1, TY0 + 1, TX1 - 1, TY1 - 1, '.'); rect(TX0 + 2, 46, TX1 - 2, 50, 'y')
walls(TX0, TY0, TX1, TY1, 'swall', (75, 1))
dt = m.bld('temple', 71, 43, 9, 3, '정림사')
for y in range(46, TY1 + 1): m.set(75, y, 'p')
m.objs.append(['pagoda', 75, 49, 1]); m.sol[49][75] = 1
m.set(74, 49, 'p'); m.set(76, 49, 'p')
for (o, x, y) in [('lantern', 73, 47), ('lantern', 77, 47), ('pine', 66, 44), ('pine', 84, 44), ('ytree_c', 66, 51), ('ytree_c', 84, 51), ('jars', 82, 47)]:
    m.objs.append([o, x, y, 1]); m.sol[y][x] = 1
for (x, y) in [(68, 50), (69, 51), (81, 51), (82, 50)]: m.set(x, y, '*')
busy(TX0, TY0, TX1, TY1)

# ── 궁남지 (연못 · 버드나무 · 연꽃) ──
m.blob(97, 47, 6, 3.6, '~', seed=3)
for a in range(0, 360, 40):
    x = int(97 + 8.5 * math.cos(math.radians(a))); y = int(47 + 5.4 * math.sin(math.radians(a)))
    m.obj('willow' if a % 80 else 'cherry', x, y)
for (x, y) in [(95, 46), (99, 48), (97, 45)]: m.obj('lily', x, y, solid=False, force=True)
for (x, y) in [(93, 49), (101, 46)]: m.obj('lotus', x, y, solid=False, force=True)

# ── 초가 마을 (아랫길 남쪽 · 강가 골목으로 대문) ──
for x in [17, 27, 37, 46, 60, 70, 80, 90]:
    if x + 8 < W - 2: home(x, 57, False)
for x in [17, 27, 37, 46, 60, 70, 80, 90]:
    lane([(x + 4, 65), (x + 4, 66)])

# ── 큰 느티나무 (마을 당산나무) · 장승 · 솟대 ──
m.obj('bigtree', 58, 31, 2, force=True); m.sol[31][59] = 1
m.obj('jangseung', 53, r1 + 2, force=True); m.obj('jangseung', 59, r1 + 2, force=True)
m.obj('sign', 54, 36, force=True)
for (x, y) in [(52, 31), (61, 33), (62, 37)]: m.obj('bush', x, y)

# ── 사람 ──
m.npc('chief', 53, 26, 0)
for (dx, dy), k in [(dh, 'm_warrior'), (do_, 'm_mage'), (dt, 'm_priest'), (dhd, 'm_rogue'), (dsr, 'shrine'), (dv, 'jumo'), (dsm, 'smith'), (dsh, 'tailor'), (dst, 'storage'), (dyb, 'herbalist')]:
    m.npc(k, dx + 1, dy, 0)
for k, x, y in [('v_guard', 54, 25), ('v_guard', 58, 25), ('gate', AX + 3, r0 - 2), ('v_merchant', 34, 46), ('v_merchant', 44, 49), ('v_child', 50, 37),
                ('v_child', 68, 56), ('v_elder', 92, 52), ('v_woman', 30, 56), ('ferry', cx0 + 2, DY + 1), ('diver', 13, 50), ('v_farmer', 27, 26), ('v_elder', 60, 36), ('v_woman', 84, 56)]:
    if m.g[y][x] in '~' or m.sol[y][x]: print('npc skip', k, x, y); continue
    m.npc(k, x, y, 0)
# ── 숲 · 나무 ──
for y in range(0, 8):
    for x in range(10, W):
        if m.g[y][x] == '.' and not m.busy[y][x] and m.rng.random() < (.5 if y < 4 else .25) and (x + y) % 2 == 0:
            m.obj(m.rng.choice(['pine', 'pine', 'pine2', 'oak']), x, y)
m.scatter(['pine'], 8, (10, 14, 22, 70), gap=3)                     # 해송
m.scatter(['oak', 'pine2', 'cherry'], 16, (20, 9, 108, 66), gap=4)
for x in range(12, W, 3):                                          # 강가 버드나무
    y = int(river(x) - 4.6)
    if m.rng.random() < .5: m.obj('willow', x, y)
for y in range(r1 + 2, H):                                          # 강 남쪽 숲
    for x in range(10, W):
        if m.g[y][x] == '.' and not m.busy[y][x] and m.rng.random() < .1 and abs(x - AX - 1) > 3: m.obj(m.rng.choice(['pine2', 'oak', 'bush']), x, y)
m.scatter(['bush'], 24, (10, 8, 108, 66), gap=3)
m.scatter(['rock'], 6, (10, 8, 108, 80), gap=4)
m.sprinkle('g', .35, 21, .66); m.sprinkle('*', .3, 22, .7)

# ── 출구 ──
for x in range(AX, AX + 3): m.exits.append([x, H - 1, 'baekma', 34 + (x - AX), 1, 0])
for x in range(85, 88): m.exits.append([x, 0, 'busosan', 40 + (x - 86), 62, 3])
for y in range(37, 42): m.locks.append([W - 1, y, '웅진 가는 길 — 아직 갈 수 없어요 (다음 빌드)'])
m.zones = [{'y0': 0, 'y1': 7, 'name': '부소산 기슭'}, {'y0': 8, 'y1': 24, 'name': '사비궁'}, {'y0': 25, 'y1': 66, 'name': '사비성'}, {'y0': 67, 'y1': 99, 'name': '백마강 나루터'}]
m.dump({'x': AX + 1, 'y': 27, 'dir': 0})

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
            # 굴 그림이 실제로 덮는 아래 두 줄만 막음 (입구 칸은 열림)
            if mm.ok(xx, yy): mm.busy[yy][xx] = 1; mm.sol[yy][xx] = 1 if (yy >= y - 1 and not (xx == x and yy == y)) else 0
            if mm.ok(xx, yy) and mm.g[yy][xx] in '~gs*': mm.g[yy][xx] = '.'
    mm.objs.append(['cave', x - 1, y, 3]); mm.exits.append([x, y, target, tx, ty, 0])
    for yy in range(y + 1, y + 3):
        if mm.ok(x, yy): mm.busy[yy][x] = 1
cave_door(f, 60, 9, 'jat_1', 0, 0); cave_door(f, 21, 35, 'snake_1', 0, 0)
f.obj('sign', 37, 4); f.obj('sign', 57, 11)
for x in range(35, 40): f.exits.append([x, H - 1, 'getbeol', 40 + (x - 37), 1, 0])
for x in range(33, 37): f.exits.append([x, 0, 'sabi', 56 + (x - 34), SH - 2, 3])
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
for x in range(39, 42): b.exits.append([x, H - 1, 'sabi', 86 + (x - 40), 1, 0])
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
