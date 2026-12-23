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
# 큰 짜임 (옛 고을처럼): 북쪽 가운데 사비궁(성벽) → 궁문 앞 마당 → 그 아래 넓은 장터.
# 마당·장터에서 굽은 길이 거미줄처럼 사방으로 뻗고, 갈림목마다 우물, 길가에 초가가 샛길로 붙음.
# 대감댁은 궁 곁에 두 채뿐. 서쪽 바닷가는 모래톱(덕장·그물·소금·나루), 북서 곶에 수성당. 동쪽 정림사·궁남지, 남쪽 백마강 다리.
W, H = 110, 84; SH = H
m = M('sabi', '사비성', W, H, 7)
cn = noise(W, H, 6, 11); rv = noise(W, H, 5, 12)
def coast(y): return 9 + 2.5 * math.sin(y / 8.0) + (cn[y][0] - .5) * 3 - (3.5 if 6 <= y <= 15 else 0)   # 북서쪽은 곶이 튀어나옴
def river(x): return 71 + 1.6 * math.sin(x / 11.0) + (rv[0][x] - .5) * 1.5
for y in range(H):
    c = coast(y)
    for x in range(W):
        if x < c: m.set(x, y, '~')
        elif x < c + 3 + cn[y][x] * 2 and not (6 <= y <= 15): m.set(x, y, 's')
        elif x < c + 1.2: m.set(x, y, 's')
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
def put(kind, x, y, w=1, solid=True):
    m.objs.append([kind, x, y, w]); busy(x, y, x + w - 1, y)
    if solid:
        for xx in range(x, x + w): m.sol[y][xx] = 1
def walls(x0, y0, x1, y1, kind, gate=None):
    """담 두르기. 세로 조각은 아래 모서리 칸까지 내려와 가로 담과 이어지게 (세로 먼저 넣고 가로를 위에 덮음)"""
    h = {'fence': 'fence', 'stone': 'swall', 'earth': 'ewall', 'swall': 'swall'}[kind]
    for y in range(y0 + 1, y1 + 1):
        piece(h + '_v', x0, y); piece(h + '_v', x1, y)
    for x in range(x0, x1 + 1):
        hp = (h + '_h2') if h == 'fence' and x % 2 else h + '_h'
        piece(hp, x, y0)
        if gate and gate[0] <= x < gate[0] + gate[1]: continue
        piece(hp, x, y1)

def curve(pts, steps=6, jit=0.0, seed=0):
    """굽은 길: 점들을 부드럽게 잇고(캣멀롬) 살짝 흔들기"""
    r = random.Random(seed); P = [pts[0]] + pts + [pts[-1]]; out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        n = max(2, int(math.hypot(p2[0] - p1[0], p2[1] - p1[1]) / 2))
        for k in range(n):
            t = k / n; t2, t3 = t * t, t * t * t
            x = .5 * (2 * p1[0] + (-p0[0] + p2[0]) * t + (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * t2 + (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * t3)
            y = .5 * (2 * p1[1] + (-p0[1] + p2[1]) * t + (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * t2 + (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * t3)
            out.append((x + r.uniform(-jit, jit), y + r.uniform(-jit, jit)))
    out.append(pts[-1]); return out
ROADS = []
def way(pts, w=2, seed=0, c=','):
    p = curve(pts, jit=.35, seed=seed); m.road([(round(x), round(y)) for x, y in p], w, c); ROADS.append((p, w))

def path_to_road(sx, sy, maxlen=18, ex=None):
    """대문 앞에서 가장 가까운 길까지 샛길 (막힌 곳·건물 피해서)"""
    from collections import deque
    q = deque([(sx, sy)]); prev = {(sx, sy): None}
    while q:
        x, y = q.popleft()
        if m.g[y][x] in ',pY' and (x, y) != (sx, sy) and not (ex and ex[0] <= x <= ex[2] and ex[1] <= y <= ex[3]):
            while (x, y) != (sx, sy):
                x, y = prev[(x, y)]
                if m.g[y][x] not in ',p=': m.g[y][x] = ','
            return True
        n = 0; pp = (x, y)
        while prev[pp]: pp = prev[pp]; n += 1
        if n > maxlen: continue
        for dx, dy in ((0, 1), (1, 0), (-1, 0), (0, -1)):
            nx, ny = x + dx, y + dy
            if m.ok(nx, ny) and (nx, ny) not in prev and not m.sol[ny][nx] and m.g[ny][nx] not in '~s' and not (m.busy[ny][nx] and m.g[ny][nx] not in ',pY'):
                prev[(nx, ny)] = (x, y); q.append((nx, ny))
    return False

def free(x0, y0, x1, y1, ok_c='.g*'):
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            if not m.ok(x, y) or m.busy[y][x] or m.g[y][x] not in ok_c: return False
    return True

HOMES = []
def home(x, y, noble=False, kind=None, size=None):
    """(x,y)=집 왼쪽 위. 네모 담 대신: 집 앞 둥근 흙마당 + 짧은 울타리/흙담 몇 토막(집마다 모양 다름), 텃꽃·장독·닭 등 한 덩어리"""
    r = m.rng
    if noble:
        w, hh = 12, 9
        if not free(x - 1, y - 1, x + w, y + hh + 1): return False
        rect(x, y, x + w - 1, y + hh - 1, 'y', '~'); bx = x + 3; by = y + 2
        m.bld('house2', bx, by, 5, 3); gx = bx + 2
        for yy in range(by + 3, y + hh + 1): m.set(gx, yy, 'p')
        walls(x, y, x + w - 1, y + hh - 1, 'stone', (gx, 1)); busy(x, y, x + w - 1, y + hh - 1)
        put('ytree_c', x + 1, y + hh - 2); put('ytree_c', x + w - 2, y + hh - 2); put('well', x + 1, by + 3); put('jars', x + w - 2, by + 3)
        path_to_road(gx, y + hh, 18, (x, y, x + w - 1, y + hh)); return True
    bx, by = x + 2, y + 1                       # 집 자리
    ry = r.choice([2, 3, 3])                    # 앞마당 깊이
    if not free(bx - 2, by - 1, bx + 6, by + 3 + ry, '.g*y'): return False
    m.bld(kind or 'house', bx, by, 5, 3)
    gx = bx + 2; fy = by + 3 + ry               # 대문 줄
    # 마당: 집 앞을 둥글게, 좌우 폭·깊이 제각각 (집 밑에서부터)
    cx_, cy_ = bx + 2 + r.uniform(-.8, .8), by + 2.6 + ry / 2
    rx_, ry_ = r.uniform(3.2, 4.6), ry / 2 + r.uniform(.7, 1.3)
    for yy in range(by + 2, fy + 1):
        for xx in range(bx - 3, bx + 8):
            if m.ok(xx, yy) and not m.sol[yy][xx] and ((xx - cx_) / rx_) ** 2 + ((yy - cy_) / ry_) ** 2 <= 1 and m.g[yy][xx] in '.g*': m.set(xx, yy, 'y')
    for yy in range(by + 3, fy + 1): m.set(gx, yy, ',')
    for yy in range(by - 1, fy + 1):
        for xx in range(bx - 2, bx + 7):
            if m.ok(xx, yy) and m.g[yy][xx] in 'y.g*': m.busy[yy][xx] = 1
    busy(bx, by + 3, bx + 4, fy)
    # 울타리 모양: 앞 양쪽 토막 / ㄱ자 / 흙담 ㄷ자 / 없음(대신 덤불)
    style = r.choice(['front', 'front', 'L', 'U_earth', 'none'])
    fk = 'ewall' if style == 'U_earth' else 'fence'
    def hp(xx): return (fk + '_h2') if fk == 'fence' and xx % 2 else fk + '_h'
    if style in ('front', 'L', 'U_earth'):
        lx0, lx1 = bx - (2 if style != 'front' else r.randint(1, 2)), bx + 6 - (0 if style != 'front' else r.randint(0, 1))
        for xx in range(lx0, lx1 + 1):
            if xx in (gx,) or not m.ok(xx, fy) or m.g[fy][xx] not in 'y.g*' or m.sol[fy][xx]: continue
            if style == 'front' and abs(xx - gx) > 3 and r.random() < .5: continue   # 끝이 들쭉날쭉
            piece(hp(xx), xx, fy)
        sides = {'L': [r.choice([lx0, lx1])], 'U_earth': [lx0, lx1]}.get(style, [])
        for sx in sides:
            for yy in range(by + 1, fy + 1):
                if m.ok(sx, yy) and m.g[yy][sx] in 'y.g*' and not m.sol[yy][sx]: piece(fk + '_v', sx, yy)
            for xx in [i for i in range(lx0, lx1 + 1) if i != gx]:
                pass
        # 세로 조각이 앞 담과 겹치면 가로를 위에 다시 덮어 모서리 이음
        for sx in sides:
            if m.ok(sx, fy) and m.g[fy][sx] in 'y.g*': m.objs.append([hp(sx), sx, fy, 1])
    else:
        for (dx, o) in [(-2, 'bush'), (6, 'bush')]:
            if m.ok(bx + dx, fy) and not m.sol[fy][bx + dx]: put(o, bx + dx, fy)
    # 마당 살림: 집 양옆과 앞마당 구석
    spots = [(xx, yy) for yy in range(by + 1, fy) for xx in range(bx - 2, bx + 7)
             if m.g[yy][xx] in 'y.g*' and not m.sol[yy][xx] and not (bx <= xx < bx + 5 and by <= yy < by + 3) and xx != gx]
    r.shuffle(spots)
    for (xx, yy) in spots[:r.randint(2, 4)]:
        o = r.choice(['jars', 'firewood', 'ytree_c', 'ytree_o', 'chicken', 'laundry', 'flower', 'flower', 'cart'])
        if o == 'flower':
            for dx in range(r.randint(1, 3)):
                if m.ok(xx + dx, yy) and not m.sol[yy][xx + dx] and xx + dx != gx: m.set(xx + dx, yy, '*')
        elif o == 'chicken': m.objs.append(['chicken', xx, yy, 1])
        elif o == 'cart':
            if m.ok(xx + 1, yy) and not m.sol[yy][xx + 1] and xx + 1 != gx: put('cart', xx, yy, 2)
        else: put(o, xx, yy)
    # 집 뒤·옆에 나무 한두 그루 (마을이 숲에 안긴 느낌)
    for (tx, ty) in [(bx - 2, by), (bx + 6, by - 1)]:
        if r.random() < .5 and m.ok(tx, ty) and m.g[ty][tx] in '.g*' and not m.sol[ty][tx]: put(r.choice(['oak', 'cherry', 'pine2']), tx, ty)
    path_to_road(gx, fy + 1, 18, (bx - 3, by - 1, bx + 7, fy))
    HOMES.append((bx, by)); return True

# ── 사비궁 (성벽 · 궁문) ──
AX = 55
PX0, PY0, PX1, PY1 = 41, 8, 72, 24
rect(PX0 + 1, PY0 + 1, PX1 - 1, PY1 - 1, '.')
rect(49, 15, 63, 23, 'p'); rect(53, 24, 59, 24, 'p')
m.objs.append(['castle4', PX0, PY0, PX1 - PX0 + 1])
for x in range(PX0, PX1 + 1): m.sol[PY0][x] = 1
for y in range(PY0 + 1, PY1): piece('cwall_v', PX0, y); piece('cwall_v', PX1, y)   # 궁성 옆 성벽(위에서 본 띠)
m.objs += [['castle4', PX0, PY1, 13], ['castle4', 59, PY1, PX1 - 58]]   # 문루 몸체 안쪽에서 끝남(문 안은 뚫려 있음)
for x in range(PX0, PX1 + 1):
    if not (53 <= x <= 59): m.sol[PY1][x] = 1
m.bld('gate', 53, PY1 - 2, 7, 3)
for y in range(PY1 - 2, PY1 + 1):
    for x in range(AX, AX + 3): m.sol[y][x] = 0 if x == AX + 1 else 1   # 보이는 문 폭만큼만 지나감
busy(PX0, PY0, PX1, PY1)
dp = m.bld('palace', 51, 11, 11, 3, '사비궁')
dh = m.bld('hall', 42, 16, 9, 3, '관아 무사청')
for (x, y) in [(43, 10), (69, 10), (43, 22), (69, 22), (64, 11), (48, 11)]: put('pine', x, y)
for (x, y) in [(50, 15), (62, 15)]: put('lantern', x, y)
for (x, y) in [(65, 17), (68, 17)]: put('banner', x, y)
m.road([(46, 19), (46, 21), (52, 21)], 1, 'p')
put('pagoda', 66, 20)

# ── 궁문 앞 마당 · 장터 (넓은 흙마당, 반듯하지 않게) ──
m.blob(56, 28, 8, 3.2, 'Y', seed=5)
m.blob(52, 42, 12, 6.5, 'Y', seed=6)                     # 장터 마당
# ── 큰길은 다섯 갈래만, 완만하게 굽게 (사람이 실제로 다니는 길) ──
way([(56, 25), (55, 31), (53, 36)], 3, 1)                                          # 궁문 → 장터
way([(53, 47), (55, 54), (57, 60), (56, 66)], 3, 2)                                # 장터 → 백마강 다리
way([(42, 41), (33, 38), (24, 42), (18, 50), (16, 56)], 2, 3)                      # 장터 → 서쪽 갯마을·나루
way([(64, 40), (75, 36), (88, 37), (100, 38), (109, 39)], 2, 4)                    # 장터 → 동쪽 웅진 길
way([(75, 36), (82, 27), (86, 15), (86, 0)], 2, 5)                                 # 부소산 가는 길
way([(57, 60), (68, 58), (78, 55), (83, 53)], 2, 6)                                # 정림사 가는 길
way([(33, 38), (29, 28), (24, 18), (21, 14)], 1, 7)                                # 수성당 오솔길
# 다리
r0 = int(min(river(x) for x in range(AX, AX + 3)) - 3); r1 = int(max(river(x) for x in range(AX, AX + 3)) + 3)
m.road([(AX + 1, 64), (AX + 1, r0)], 3)
for y in range(r0, r1 + 1):
    for x in range(AX, AX + 3):
        if m.g[y][x] in '~s': m.set(x, y, '='); m.bdir[f'{x},{y}'] = 1
m.road([(AX + 1, r1 + 1), (AX + 1, H - 1)], 3)

# ── 장터 가게 (장터를 바라보며 둘러섬) ──
dv = m.bld('tavern', 37, 36, 7, 3, '나루 주막')
dsh = m.bld('shop', 45, 34, 5, 3, '고운이네 저잣가게')
dyb = m.bld('shop', 60, 35, 5, 3, '약방')
dsm = m.bld('smith', 66, 39, 5, 3, '쇠돌네 대장간')
dst = m.bld('storage', 41, 49, 5, 3, '나루 창고')
for d in (dv, dsh, dyb, dsm): m.set(d[0], d[1], 'Y')
path_to_road(dst[0], dst[1])
for (o, x, y) in [('stall_r', 46, 40), ('stall_b', 51, 39), ('stall_g', 56, 41), ('stall', 48, 44), ('stall_r', 58, 45), ('stall_b', 53, 45)]:
    put(o, x, y, 2)
for (o, x, y) in [('banner', 44, 38), ('banner', 62, 42), ('cart', 61, 47), ('sign', 52, 37)]: put(o, x, y, 2 if o == 'cart' else 1)

# ── 우물: 갈림목 곁마다 ──
for (x, y) in [(47, 47), (60, 31)]:
    if m.g[y][x] in '.g*Y' and not m.busy[y][x]: put('well', x, y)


# ── 일관대 · 은신처 · 봉수대 ──
m.blob(97, 16, 5, 3, 'Y', seed=9); do_ = m.bld('observatory', 95, 13, 5, 3, '일관대'); busy(92, 10, 103, 19); path_to_road(97, 16)
m.blob(33, 14, 4, 2.5, 'Y', seed=10); dhd = m.bld('hideout', 31, 11, 5, 3, ''); busy(29, 9, 37, 16); path_to_road(33, 14)
m.bld('beacon', 100, 3, 3, 2)

# ── 북서 곶: 수성당 (풀밭 언덕 위, 둘레에 갯바위) ──
m.blob(21, 12, 4, 2.4, 'Y', seed=13)
dsr = m.bld('shrine', 19, 9, 5, 3, '수성당'); busy(16, 6, 25, 15)
put('sotdae', 24, 11)
for (x, y) in [(13, 9), (12, 13), (14, 16), (11, 7)]:
    if m.ok(x, y) and m.g[y][x] != '~': put('rock', x, y)
    elif m.ok(x, y): put('searock', x, y)
path_to_road(21, 12)

# ── 정림사 (돌담 안 절 · 오층석탑) ──
TX0, TY0, TX1, TY1 = 74, 40, 92, 51
rect(TX0 + 1, TY0 + 1, TX1 - 1, TY1 - 1, 'y')
walls(TX0, TY0, TX1, TY1, 'swall', (83, 1))
dt = m.bld('temple', 79, 41, 9, 3, '정림사')
for y in range(44, TY1 + 1): m.set(83, y, 'p')
put('pagoda', 83, 47); m.set(82, 47, 'p'); m.set(84, 47, 'p')
for (o, x, y) in [('lantern', 81, 45), ('lantern', 85, 45), ('pine', 76, 42), ('pine', 90, 42), ('ytree_c', 76, 49), ('ytree_c', 90, 49)]: put(o, x, y)
for (x, y) in [(78, 49), (79, 50), (87, 50), (88, 49)]: m.set(x, y, '*')
busy(TX0 - 1, TY0 - 1, TX1 + 1, TY1 + 1)
m.busy[TY1 + 1][83] = 0; path_to_road(83, TY1 + 1)

# ── 궁남지 ──
m.blob(100, 49, 5, 3.4, '~', seed=3)
for a in range(0, 360, 45):
    x = int(100 + 7.5 * math.cos(math.radians(a))); y = int(49 + 5 * math.sin(math.radians(a)))
    m.obj('willow' if a % 90 else 'cherry', x, y)
for (x, y) in [(99, 48), (101, 50)]: m.obj('lily', x, y, solid=False, force=True)
busy(92, 43, 108, 55)

# ── 바닷가: 모래톱에 덕장·그물·소금 무더기, 나루는 물로 뻗고 배는 물 위 ──
DY = 58; cx0 = int(coast(DY))
for x in range(cx0 - 4, cx0 + 2):
    m.set(x, DY, '='); m.bdir[f'{x},{DY}'] = 0
put('boat', cx0 - 3, DY + 1, 2, False); put('boat', cx0 - 2, DY - 1, 2, False)
for (x, y) in [(2, 46), (3, 72)]: put('sailboat', x, y, 2, False)
put('wreck', 1, 30, 3, False)
for yy, items in [(26, [('fishrack', 2), ('net', 2)]), (40, [('fishrack', 2), ('saltpile', 1)]), (DY - 3, [('fishrack', 2)]), (DY + 3, [('net', 2), ('saltpile', 1)]), (66, [('fishrack', 2)])]:
    x = int(coast(yy)) + 1
    for o, w in items:
        if all(m.g[yy][x + i] == 's' and not m.busy[yy][x + i] for i in range(w)): put(o, x, yy, w)
        x += w + 1
for (x, y) in [(4, 20), (5, 38), (3, 54), (6, 64)]: put('searock', x, y)
busy(cx0 - 5, DY - 2, cx0 + 3, DY + 2)

# ── 동네: 집 2~4채가 공동 마당(우물·평상·장독대)을 둘러싸고, 텃밭·짚더미·닭장·외양간이 붙음 ──
def lane_to(x0, y0, x1, y1, seed):
    p = curve([(x0, y0), ((x0 + x1) / 2 + random.Random(seed).uniform(-2, 2), (y0 + y1) / 2), (x1, y1)], jit=.3, seed=seed)
    m.road([(round(x), round(y)) for x, y in p], 1, ',')
def ok_spot(x, y, w=1, h=1):
    return all(m.ok(x + i, y + j) and not m.sol[y + j][x + i] and not m.busy[y + j][x + i] and m.g[y + j][x + i] in '.g*y' for i in range(w) for j in range(h))
def hamlet(cx, cy, n, seed, fisher=False, join=None):
    r = random.Random(seed)
    if join: lane_to(cx, cy + 1, join[0], join[1], seed + 50)                      # 큰길에서 동네로 드는 길 먼저
    m.blob(cx, cy, r.uniform(3.5, 5), r.uniform(2.2, 3), 'y', seed=seed)            # 공동 마당
    # 집 자리: 마당 둘레 위·좌·우 (문은 모두 남쪽, 마당 쪽)
    # 마당 둘레(위·옆)에서 가까운 빈자리부터 — 자리마다 조금씩 어긋나게
    slots = [(dx, dy) for dy in range(-12, 1) for dx in range(-16, 13)]
    slots.sort(key=lambda d: (abs(d[0] + 2) * .7 + abs(d[1] + 6) + r.random() * 3))
    made = 0
    for (dx, dy) in slots:
        if made >= n: break
        if home(cx + dx, cy + dy, False, 'fisher' if fisher else None): made += 1
    # 공동 마당 살림
    for o, w in [('well', 1), ('pyeongsang', 2), ('jars', 1), ('jars', 1), ('haystack', 1), ('chicken', 1), ('chicken', 1)]:
        for _ in range(12):
            x, y = cx + r.randint(-4, 4), cy + r.randint(-2, 2)
            if ok_spot(x, y, w):
                if o == 'chicken': m.objs.append(['chicken', x, y, 1])
                else: put(o, x, y, w)
                break
    # 둘레: 텃밭·외양간·닭장·짚더미·디딜방아·빨래터
    extra = ['garden', 'garden', 'barn', 'coop', 'haystack', 'mill'] + (['net', 'fishrack'] if fisher else [])
    r.shuffle(extra)
    for o in extra[:r.randint(3, 5)]:
        w = {'garden': 3, 'barn': 3, 'pyeongsang': 2, 'mill': 2, 'net': 2, 'fishrack': 2}.get(o, 1)
        h = {'garden': 2, 'barn': 2}.get(o, 1)
        for _ in range(30):
            x, y = cx + r.randint(-14, 12), cy + r.randint(-3, 6)
            if ok_spot(x - 1, y - h, w + 2, h + 2):
                put(o, x, y, w)
                if h > 1: busy(x, y - h + 1, x + w - 1, y)
                for j in range(h):
                    for i in range(w): m.sol[y - j][x + i] = 1 if o != 'garden' else m.sol[y - j][x + i]
                break
    # 동네 나무 무리 (뒤편)
    for _ in range(r.randint(3, 6)):
        x, y = cx + r.randint(-14, 14), cy + r.randint(-12, -6)
        if ok_spot(x, y): put(r.choice(['oak', 'cherry', 'pine2', 'oak']), x, y)
    busy(cx - 4, cy - 2, cx + 4, cy + 2)

HAMLETS = [  # (마당 가운데, 집 수, 갯마을?, 이어질 큰길 지점)
    ((34, 28), 3, False, (31, 34)),     # 북서 동네 (수성당 오솔길 곁)
    ((28, 54), 4, True, (20, 50)),      # 서남 갯마을 (나루 쪽)
    ((42, 62), 3, False, (55, 58)),     # 강가 서쪽 동네
    ((72, 63), 3, False, (66, 59)),     # 강가 동쪽 동네
    ((94, 28), 4, False, (94, 37)),     # 동쪽 동네 (웅진 길 위)
    ((98, 62), 3, False, (93, 58)),    # 궁남지 아래 동네
]
for i, (c, n, fish, j) in enumerate(HAMLETS): hamlet(c[0], c[1], n, 300 + i, fish, j)
print('집', len(HOMES))
# 정림사·궁남지 곁 큰길 끝에서 동네로
way([(78, 55), (93, 58)], 1, 21)

# ── 당산나무 · 장승 ──
m.obj('bigtree', 60, 30, 2); m.obj('jangseung', 53, r1 + 2, force=True); m.obj('jangseung', 59, r1 + 2, force=True)
m.obj('sign', 54, 64)

# ── 사람 ──
def spot(x, y):
    for r in range(0, 6):
        for dy in range(-r, r + 1):
            for dx in range(-r, r + 1):
                xx, yy = x + dx, y + dy
                if m.ok(xx, yy) and not m.sol[yy][xx] and not m.busy[yy][xx] and m.g[yy][xx] not in '~=':
                    return xx, yy
    return x, y
m.npc('chief', *spot(53, 27), 0)
for (dx, dy), k in [(dh, 'm_warrior'), (do_, 'm_mage'), (dt, 'm_priest'), (dhd, 'm_rogue'), (dsr, 'shrine'), (dv, 'jumo'), (dsm, 'smith'), (dsh, 'tailor'), (dst, 'storage'), (dyb, 'herbalist')]:
    m.npc(k, dx + 1, dy, 0)
for k, x, y in [('v_guard', 54, 25), ('v_guard', 58, 25), ('gate', AX + 3, r0 - 2), ('v_merchant', 50, 42), ('v_merchant', 56, 44), ('v_child', 47, 47),
                ('v_child', 66, 60), ('v_girl', 68, 60), ('v_elder', 34, 36), ('v_woman', 30, 50), ('ferry', cx0 + 2, DY + 1), ('diver', int(coast(48)) + 2, 48), ('v_farmer', 72, 62), ('v_elder', 88, 36), ('v_woman', 62, 52)]:
    m.npc(k, *spot(x, y), 0)

# ── 빈 땅에 쓰임새: 강가 논, 밭, 나무 무리, 들꽃밭, 풀숲 ──
def empty(x, y, r_=1):
    return all(m.ok(x + i, y + j) and not m.busy[y + j][x + i] and m.g[y + j][x + i] in '.g*' for i in range(-r_, r_ + 1) for j in range(-r_, r_ + 1))
rr = random.Random(77)
for (x, y, a_, b_) in [(30, 78, 6, 2.5), (44, 77, 5, 2.4), (70, 78, 6, 2.6), (86, 77, 5, 2.3), (100, 76, 5, 2.4)]:   # 강 남쪽 논
    if empty(x, y, 2): m.blob(x, y, a_, b_, 'r', seed=x); busy(int(x - a_), int(y - b_), int(x + a_), int(y + b_))
for k in range(36):                                                             # 나무 무리 (3~5그루)
    x, y = rr.randint(13, W - 4), rr.randint(9, 66)
    if not empty(x, y, 2): continue
    for _ in range(rr.randint(3, 5)):
        xx, yy = x + rr.randint(-2, 2), y + rr.randint(-1, 2)
        if empty(xx, yy, 0): put(rr.choice(['oak', 'pine2', 'cherry', 'oak', 'pine']), xx, yy)
    busy(x - 2, y - 1, x + 2, y + 2)
for k in range(50):                                                             # 들꽃·풀숲·바위 덤불
    x, y = rr.randint(13, W - 3), rr.randint(9, 80)
    if not empty(x, y, 1): continue
    t = rr.choice(['flowers', 'flowers', 'grass', 'grass', 'rocks', 'log'])
    if t == 'flowers': m.blob(x, y, rr.uniform(1.5, 3), rr.uniform(1, 2), '*', seed=k)
    elif t == 'grass': m.blob(x, y, rr.uniform(1.5, 3), rr.uniform(1, 2), 'g', seed=k + 100); m.objs.append(['grass', x, y, 1])
    elif t == 'rocks': put('rock', x, y); put('bush', x + 1, y)
    else: put('log', x, y); put('stump', x + 1, y)
    busy(x - 1, y - 1, x + 1, y + 1)

# ── 숲 · 나무 (마을 둘레는 빽빽하게, 안쪽은 드문드문) ──
for y in range(0, 8):
    for x in range(10, W):
        if m.g[y][x] == '.' and not m.busy[y][x] and m.rng.random() < (.5 if y < 4 else .25) and (x + y) % 2 == 0:
            m.obj(m.rng.choice(['pine', 'pine', 'pine2', 'oak']), x, y)
m.scatter(['pine'], 8, (12, 16, 24, 70), gap=3)
m.scatter(['oak', 'pine2', 'cherry'], 8, (14, 8, 108, 66), gap=5)
for x in range(12, W, 3):
    y = int(river(x) - 4.6)
    if m.rng.random() < .5: m.obj('willow', x, y)
for y in range(r1 + 2, H):
    for x in range(10, W):
        if m.g[y][x] == '.' and not m.busy[y][x] and m.rng.random() < .1 and abs(x - AX - 1) > 3: m.obj(m.rng.choice(['pine2', 'oak', 'bush']), x, y)
m.scatter(['bush'], 14, (12, 8, 108, 66), gap=4)
m.scatter(['rock'], 6, (12, 8, 108, 80), gap=4)
m.sprinkle('g', .3, 21, .66); m.sprinkle('*', .3, 22, .7)

# ── 출구 ──
for x in range(AX, AX + 3): m.exits.append([x, H - 1, 'baekma', 34 + (x - AX), 1, 0])
for x in range(85, 88): m.exits.append([x, 0, 'busosan', 40 + (x - 86), 62, 3])
for y in range(37, 42): m.locks.append([W - 1, y, '웅진 가는 길 — 아직 갈 수 없어요 (다음 빌드)'])
m.zones = [{'y0': 0, 'y1': 7, 'name': '부소산 기슭'}, {'y0': 8, 'y1': 24, 'name': '사비궁'}, {'y0': 25, 'y1': 66, 'name': '사비성'}, {'y0': 67, 'y1': 99, 'name': '백마강 나루터'}]
# ── 시작 장면(궁문 앞 마당)은 손으로 꾸밈: 자동 배치를 지우고 정해 둔 자리대로 ──
HX0, HY0, HX1, HY1 = 44, 25, 68, 33
m.objs = [o for o in m.objs if not (HX0 <= o[1] <= HX1 and HY0 <= o[2] <= HY1)]
m.npcs = [n for n in m.npcs if not (HX0 <= n[1] <= HX1 and HY0 - 1 <= n[2] <= HY1)]
for y in range(HY0, HY1 + 1):
    for x in range(HX0, HX1 + 1):
        m.g[y][x] = '.'; m.sol[y][x] = 0; m.busy[y][x] = 0
for y, (a_, b_) in zip(range(25, 30), [(50, 62), (48, 64), (47, 65), (48, 64), (50, 62)]):   # 돌바닥 마당 (모서리 둥글게)
    for x in range(a_, b_ + 1): m.g[y][x] = 'p'
for y in range(30, HY1 + 1):
    for x in range(55, 58): m.g[y][x] = ','                                              # 장터로 내려가는 길
for (x, y) in [(44, 25), (45, 26), (44, 26), (68, 25), (67, 26), (68, 26), (46, 29), (66, 29), (47, 30), (65, 30),
               (54, 31), (58, 31), (54, 33), (58, 33), (49, 32), (50, 33), (62, 32), (61, 33)]: m.g[y][x] = '*'      # 꽃밭
for (x, y) in [(44, 27), (44, 28), (68, 27), (68, 28), (45, 33), (67, 33), (52, 32), (60, 31)]: m.g[y][x] = 'g'
HERO = [('lantern', 49, 26), ('lantern', 63, 26), ('lantern', 54, 30), ('lantern', 58, 30), ('banner', 51, 25), ('banner', 61, 25),
        ('cherry', 46, 27), ('cherry', 66, 27), ('bush', 45, 25), ('bush', 67, 25), ('bush', 45, 30), ('bush', 67, 30),
        ('well', 64, 32), ('jars', 66, 32), ('sign', 59, 33), ('pine', 44, 31), ('pine', 68, 31)]
for o, x, y in HERO: m.objs.append([o, x, y, 1]); m.sol[y][x] = 1; m.busy[y][x] = 1
m.objs.append(['bigtree', 47, 32, 2]); m.sol[32][47] = m.sol[32][48] = 1
for k, x, y in [('chief', 53, 26), ('v_guard', 54, 25), ('v_guard', 58, 25), ('v_woman', 50, 28), ('v_child', 61, 28), ('v_girl', 63, 28), ('v_merchant', 60, 30), ('v_elder', 51, 31)]:
    m.npc(k, x, y, 0)
# ── 장터도 손으로: 가운데 길 양옆으로 천막 두 줄이 엇갈리고, 둘레에 수레·장독·장작, 장사꾼과 손님 ──
MX0, MY0, MX1, MY1 = 41, 39, 64, 47
KEEP_NPC = ('jumo', 'smith', 'tailor', 'herbalist', 'storage')
m.objs = [o for o in m.objs if not (MX0 <= o[1] <= MX1 and MY0 <= o[2] <= MY1)]
m.npcs = [n for n in m.npcs if not (MX0 <= n[1] <= MX1 and MY0 <= n[2] <= MY1) or n[0] in KEEP_NPC]
for y in range(MY0, MY1 + 1):
    for x in range(MX0, MX1 + 1):
        m.g[y][x] = 'Y'; m.sol[y][x] = 0; m.busy[y][x] = 0
for y in list(range(36, MY0)) + list(range(MY1 + 1, 50)):
    for x in range(52, 55): m.g[y][x] = ','                                                 # 장터 위아래로 큰길이 들어옴 (장터 안은 흙마당)
MARKET = [('stall_r', 43, 41, 2), ('stall_b', 46, 41, 2), ('stall_g', 49, 41, 2), ('stall', 56, 41, 2), ('stall_r', 59, 41, 2), ('stall_b', 62, 41, 2),
          ('stall_g', 44, 44, 2), ('stall', 47, 44, 2), ('stall_b', 57, 44, 2), ('stall_g', 60, 44, 2),
          ('cart', 41, 46, 2), ('jars', 50, 39, 1), ('jars', 51, 39, 1), ('jars', 63, 47, 1), ('firewood', 64, 46, 1),
          ('lantern', 51, 43, 1), ('lantern', 55, 43, 1), ('banner', 42, 39, 1), ('banner', 64, 39, 1), ('well', 48, 47, 1), ('sign', 56, 38, 1)]
for o, x, y, w in MARKET:
    m.objs.append([o, x, y, w])
    for i in range(w): m.sol[y][x + i] = 1; m.busy[y][x + i] = 1
for (x, y) in [(41, 39), (58, 47), (59, 47)]: m.g[y][x] = '*'
for k, x, y in [('v_merchant', 44, 40), ('v_merchant', 57, 40), ('v_merchant', 61, 43), ('v_woman', 50, 42), ('v_child', 54, 45), ('v_elder', 46, 46)]:
    m.npc(k, x, y, 0)
# 부소산 가는 북쪽 출구 바로 아래는 비워 둠 (세 칸 모두 밑에서 바로 들어가게)
m.objs = [o for o in m.objs if not (85 <= o[1] <= 87 and o[2] <= 2)]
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
                if edge and rng.random() < .05 and y < h - 1 and fl[min(y + 1, h - 1), x]: pass
    for (x, y) in [(sx, h - 1), (sx, h - 2)]: c.g[y][x] = floor; c.sol[y][x] = 0
    c.exits.append([sx, h - 1, up[0], up[1], up[2], 0]); c.busy[h - 2][sx] = 1
    c.objs.append(['torch', sx - 1, h - 3, 1]) if fl[h - 3, sx - 1] else None
    if down:
        fx_, fy_ = far
        c.g[fy_][fx_] = 'O'; c.exits.append([fx_, fy_, down, 0, 0, 0]); c.busy[fy_][fx_] = 1   # 바닥 구멍(사다리)
        c.hole_back = min([(x, y) for (x, y) in dist if abs(x - fx_) + abs(y - fy_) == 1], key=lambda p: -p[1])
    floor_cells = [(x, y) for (x, y), d in dist.items() if d > 6 and c.g[y][x] == floor]
    for (x, y) in floor_cells:
        if rng.random() < .025 and not c.busy[y][x] and all(fl[y + j, x + i] for i in (-1, 0, 1) for j in (-1, 0, 1)):
            c.objs.append([deco[(x * 7 + y) % len(deco)], x, y, 1]); c.sol[y][x] = 1; c.busy[y][x] = 1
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
 ('jat', '잣나무 굴', 'baekma', (60, 10), 'c', [[('squirrel', 10), ('rat', 8)], [('big_squirrel', 10), ('squirrel', 6)]], 'old_squirrel', ('rock', 'stump')),
 ('snake', '갈대 늪 뱀굴', 'baekma', (21, 36), 'c', [[('snake', 8), ('dukkeobi', 6)], [('watersnake', 10), ('snake', 6)], [('salmosa', 10), ('watersnake', 6)]], 'baeksa', ('rock', 'reeds')),
 ('fox', '불여우 바위굴', 'busosan', (14, 21), 'c', [[('fox', 8), ('bulyeou', 5)], [('bulyeou', 10), ('yeoubul', 6)], [('bulyeou', 8), ('yeoubul', 10)]], 'sekkori', ('rock',)),
 ('sea', '갯바위 동굴', 'getbeol', (18, 47), 'c', [[('kkotge', 10), ('bakjwi', 5)], [('gaetgajae', 8), ('seasnake', 6), ('bakjwi', 4)], [('gaetgajae', 8), ('seasnake', 8)]], 'muneo', ('searock', 'rock')),
 ('bear', '곰나루 굴', 'busosan', (70, 11), 'c', [[('bear_m', 8), ('wolf', 6)], [('bear_m', 8), ('wolf', 6), ('bakjwi', 4)], [('bear_m', 6), ('bear', 2)]], 'heukgom', ('rock', 'stump')),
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
