"""새 지역: 웅진성(ungjin)·금강 상류(geumgang)·고군산 섬(gogunsan) + 도굴꾼 굴(dogul_1·2)·해적 소굴(haejeok_1·2)
사용: python3 art/new_maps.py  (fix_maps.py 까지 함께 돌림) → python3 art/bake_ground.py ungjin geumgang gogunsan dogul_1 dogul_2 haejeok_1 haejeok_2"""
import json, math, os, random, sys, copy
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fix_maps as F, roads
import numpy as np
from scipy import ndimage
ROOT = F.ROOT
def noise(w, h, sc, seed): return ndimage.zoom(np.random.default_rng(seed).random((h // sc + 3, w // sc + 3)), sc, order=3)[:h, :w]
class N(F.M):
    def __init__(s, k, name, w, h, seed, fx='petals'):
        s.k = k; s.w, s.h = w, h; s.g = [['.'] * w for _ in range(h)]; s.so = [['0'] * w for _ in range(h)]; s.o = []; s.log = []; s.R = random.Random(seed); s.nz = noise(w, h, 5, seed)
        s.d = dict(id=k, name=name, w=w, h=h, fx=fx, g=None, solid=None, objs=s.o, blds=[], npcs=[], exits=[], locks=[], shade=['0' * w] * h, bdir={}, zones=[dict(y0=0, y1=99, name=name)], spawns=[], start=None)
    def rect(s, x0, y0, x1, y1, c, keep='~='):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                if s.inn(x, y) and s.g[y][x] not in keep: s.g[y][x] = c
    def bld2(s, key, x, y, w, h, label='', yard=True):
        s.d['blds'].append([key, x, y, w, h, label])
        for yy in range(y, y + h):
            for xx in range(x, x + w): s.so[yy][xx] = '1'
        if yard: s.rect(x, y + h, x + w - 1, y + h + 1, 'y', '~=,pY'); s.rect(x + 1, y + h + 2, x + w - 2, y + h + 2, 'y', '~=,pY')
    def npc(s, k, x, y, d=0): s.d['npcs'].append([k, x, y, d])
    def water(s):
        for y in range(s.h):
            for x in range(s.w):
                if s.g[y][x] == '~': s.so[y][x] = '1'
                elif s.g[y][x] == '=': s.so[y][x] = '0'
    def wood(s, kinds, frac, area=None, edge=0, gap=1):
        """숲: 가장자리는 빽빽하게(edge 칸), 안쪽은 잡음으로 뭉쳐서. 길·집·출구·굴 앞은 비움"""
        road = {(int(x) + a, int(y) + b) for w, p in roads.MAIN.get(s.k, []) for x, y in roads.curve(p) for a in range(-2, 3) for b in range(-2, 3)}
        used = {c for o in s.o for c in s.cells(o)} | {(n[1] + a, n[2] + b) for n in s.d['npcs'] for a in (-1, 0, 1) for b in (-1, 0, 1, 2)} | {(e[0] + a, e[1] + b) for e in s.d['exits'] for a in range(-3, 4) for b in range(-3, 5)}
        x0, y0, x1, y1 = area or (0, 0, s.w - 1, s.h - 1)
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                if s.g[y][x] not in '.*g' or (x, y) in road or (x, y) in used or s.so[y][x] == '1': continue
                if any(b[1] - 2 <= x < b[1] + b[3] + 2 and b[2] - 1 <= y < b[2] + b[4] + 4 for b in s.d['blds']): continue
                e = min(x, y, s.w - 1 - x, s.h - 1 - y); p = .55 if e < edge and (x + y) % 2 == 0 else (frac * 4 if s.nz[y][x] > .62 else frac * .25)
                if s.R.random() < p and not any((x + a, y + b) in used for a in range(-gap, gap + 1) for b in range(-gap, gap + 1) if (a, b) != (0, 0) and e >= edge): s.add(s.R.choice(kinds), x, y); used.add((x, y))
        for y in range(s.h):
            for x in range(s.w):
                if s.g[y][x] == '.' and s.so[y][x] == '0' and s.nz[y][x] < .3 and s.R.random() < .3: s.g[y][x] = s.R.choice('g*')
    def yardwall(s, x0, y0, x1, y1, h, gate):   # 담 두르기(아래쪽 gate=(시작, 폭) 비움)
        for y in range(y0 + 1, y1 + 1): s.add(h + '_v', x0, y); s.add(h + '_v', x1, y)
        for x in range(x0, x1 + 1):
            s.add(h + '_h', x, y0)
            if not gate[0] <= x < gate[0] + gate[1]: s.add(h + '_h', x, y1)
A = F.A
roads.MAIN.update({
 'ungjin': [(2.8, [(-.8, 38.5), (41.5, 38.5)]), (2.8, [(41.5, 38.5), (41.5, 64.8)]), (2.4, [(41.5, 38.5), (41.5, 21)]), (2.2, [(41.5, 38.5), (68.5, 38.5), (68.5, 29)]), (1.9, [(41.5, 50.5), (62.5, 50.5)]), (1.9, [(20.5, 38.5), (20.5, 26)])],
 'geumgang': [(2.4, [(-.8, 33.5), (38.5, 33.5), (38.5, -.8)]), (2.0, [(38.5, 33.5), (62.5, 33.5), (62.5, 24)]), (2.0, [(62.5, 33.5), (80.8, 33.5)]), (1.9, [(24.5, 33.5), (24.5, 47.5), (54.5, 47.5)])],
 'unbong': [(2.2, [(-.8, 36.5), (34.5, 36.5), (34.5, 19)]), (2.0, [(34.5, 36.5), (62.5, 36.5), (62.5, 15)]), (1.9, [(34.5, 26.5), (18.5, 26.5)]), (1.9, [(34.5, 26.5), (48.5, 26.5)]), (1.9, [(34.5, 36.5), (34.5, 50.5), (52.5, 50.5)])],
 'gogunsan': [(2.4, [(35.5, 7), (35.5, 27.5), (35.5, 38.5), (50.5, 38.5), (50.5, 45)]), (1.9, [(35.5, 24.5), (22.5, 24.5)])]})
roads.ALLEY.update({'ungjin': ('house', 'fisher'), 'gogunsan': ('fisher',)})
G = {}
# ═════ 웅진성 84×64 — 서쪽 사비성 길, 남쪽 금강 상류. 가운데 장터, 북쪽 관아(돌담), 동쪽 대통사, 서쪽 곰사당 ═════
m = G['ungjin'] = N('ungjin', '웅진성', 84, 64, 31)
m.d['zones'] = [dict(y0=0, y1=22, name='웅진 관아'), dict(y0=23, y1=54, name='웅진성'), dict(y0=55, y1=99, name='웅진 남쪽 들머리')]; m.d['start'] = dict(x=41, y=42, dir=0)
m.rect(32, 32, 51, 45, 'Y'); m.rect(34, 10, 49, 20, 'p')
m.bld2('palace', 36, 8, 11, 3, '웅진 관아', False); m.yardwall(32, 6, 51, 21, 'swall', (40, 3))
m.bld2('tavern', 22, 31, 7, 3, '곰나루 주막'); m.bld2('smith', 53, 31, 5, 3, '웅진 대장간'); m.bld2('shop', 32, 27, 5, 3, '웅진 약방'); m.bld2('storage', 46, 27, 5, 3, '웅진 창고')
m.bld2('temple', 64, 25, 9, 3, '대통사'); m.bld2('shrine', 18, 22, 5, 3, '곰사당'); m.bld2('observatory', 62, 45, 5, 3, '무령 별당')
for x, y in ((8, 28), (7, 44), (18, 46), (27, 50), (52, 53), (70, 40), (74, 52), (8, 54)): m.bld2('house', x, y, 5, 3)
for a in (('pagoda', 71, 31), ('lantern', 65, 30), ('lantern', 72, 30), ('stall_r', 33, 40, 2), ('stall_b', 33, 43, 2), ('stall_y', 47, 40, 2), ('stall_g', 47, 43, 2), ('well', 45, 35), ('cart', 48, 34, 2), ('jars', 30, 34), ('board', 40, 33, 2), ('banner', 38, 24), ('banner', 44, 24), ('lantern', 39, 13), ('lantern', 43, 13), ('jangseung', 5, 36), ('jangseung', 39, 58), ('sign', 44, 57), ('sotdae', 24, 26), ('haystack', 14, 30), ('firewood', 24, 48, 2), ('jars', 58, 55), ('laundry', 12, 46, 2), ('garden', 77, 42, 2), ('coop', 13, 56, 2), ('banner', 53, 36), ('firewood', 59, 33, 2), ('bigtree', 37, 42, 2), ('pyeongsang', 36, 44, 2), ('pyeongsang', 45, 42, 2), ('stall_w', 36, 36, 2), ('stall', 47, 37, 2), ('jars', 36, 33), ('sotdae', 33, 34), ('sotdae', 50, 34), ('mill', 5, 49, 2), ('haystack', 10, 51), ('laundry', 74, 46, 2), ('coop', 72, 43, 2), ('jars', 59, 55), ('fence_h', 19, 51, 2)): m.add(*a)
for a in (('u_lord', 41, 12), ('u_guard', 38, 22), ('u_guard', 44, 22), ('u_jumo', 25, 34), ('u_smith', 55, 34), ('u_herb', 34, 30), ('u_storage', 48, 30), ('u_priest', 68, 28), ('u_shrine', 20, 25), ('board2', 39, 33), ('v_merchant', 35, 41), ('v_merchant', 49, 41), ('u_granny', 23, 41), ('v_woman', 29, 44), ('v_child', 40, 47), ('u_hunter', 44, 60), ('v_guard', 3, 41), ('v_farmer', 14, 48), ('v_elder', 58, 41)): m.npc(*a)
for y in range(37, 41): m.d['exits'].append([0, y, 'sabi', 108, y, 1])
for x in range(40, 44): m.d['exits'].append([x, 63, 'geumgang', x - 3, 1, 0])
roads.build(m); m.wood(['pine', 'pine2', 'oak', 'cherry'], .05, edge=4, gap=2); F.trees(m); m.water(); F.deco(m, 60, 34, 4)
# ═════ 금강 상류 80×60 — 북쪽 강과 다리, 동쪽 도굴꾼 굴, 남쪽 산군 골짜기 ═════
m = G['geumgang'] = N('geumgang', '금강 상류', 80, 60, 47, 'leaves')
m.d['zones'] = [dict(y0=0, y1=20, name='금강 나루목'), dict(y0=21, y1=41, name='금강 상류'), dict(y0=42, y1=99, name='산군 골짜기')]
for x in range(80):
    r = 13 + 1.6 * math.sin(x / 9) + (m.nz[4][x] - .5) * 2
    for y in range(60):
        if abs(y - r) < 2.5: m.set(x, y, '~')
        elif abs(y - r) < 3.6 + m.nz[y][x]: m.set(x, y, 's')
for y in range(8, 19):
    for x in (37, 38, 39):
        if m.g[y][x] == '~': m.set(x, y, '=')
ys = [y for y in range(60) if m.g[y][38] == '=']
for y in range(ys[0], ys[-1] + 1):
    for x in (37, 38, 39): m.set(x, y, '=')
m.o.append(['cave', 61, 23, 3])
for a in (('torch', 60, 24), ('torch', 64, 24), ('sign', 41, 31), ('sign', 74, 31), ('jangseung', 76, 37), ('jangseung', 6, 31), ('sign', 26, 45), ('bones', 57, 45), ('bones', 52, 50), ('cairn3', 56, 44), ('cairn5', 50, 45), ('stump', 66, 27), ('log', 58, 28), ('boat', 31, 12, 2), ('net', 42, 18, 2), ('fishrack', 44, 20, 2), ('pyeongsang', 34, 21, 2), ('firewood', 32, 21, 2), ('cart', 65, 26, 2), ('in_crates', 57, 26, 2), ('brazier', 60, 28), ('in_crates', 65, 29, 2), ('firewood', 20, 40, 2), ('garden', 12, 40, 2), ('jars', 19, 38)): m.add(*a)
m.bld2('house', 14, 35, 5, 3)
for a in (('g_hermit', 20, 36), ('g_ferry', 41, 20)): m.npc(*a)
for y in range(32, 36): m.d['exits'].append([0, y, 'baekma', 70, y - 9, 1])
for x in range(37, 40): m.d['exits'].append([x, 0, 'ungjin', x + 3, 62, 3])
m.d['exits'].append([62, 23, 'dogul_1', 20, 28, 3])
for y in range(32, 36): m.d['exits'].append([79, y, 'unbong', 1, y + 3, 2])
S = lambda mon, x, y, w, h, n=1: dict(mon=mon, n=n, x=x, y=y, w=w, h=h)
m.d['spawns'] = [S('metdwaeji', 3, 20, 32, 36), S('jaetwolf', 40, 18, 36, 20), S('pyobeom', 26, 38, 50, 18), S('dogul', 46, 26, 30, 14), S('sangun', 55, 45, 1, 1)]
roads.build(m); m.wood(['pine', 'pine2', 'oak', 'pine'], .1, edge=3); F.trees(m); m.water(); F.deco(m, 40, 60, 6)
F.herd(m, dict(metdwaeji=(5, 4), jaetwolf=(5, 4), pyobeom=(5, 3), dogul=(3, 3)))
# ═════ 고군산 섬 72×56 — 사방이 바다. 북쪽 선착장, 가운데 어촌, 남동쪽 해적 소굴 ═════
m = G['gogunsan'] = N('gogunsan', '고군산 섬', 72, 56, 63)
m.d['zones'] = [dict(y0=0, y1=30, name='고군산 섬'), dict(y0=31, y1=99, name='해적 바위 언덕')]
for y in range(56):
    for x in range(72):
        q = ((x - 36) / 31) ** 2 + ((y - 29) / 23) ** 2 + (m.nz[y][x] - .5) * .38
        m.set(x, y, '~' if q > 1 else ('s' if q > .74 else ('h' if q > .66 and y > 30 else '.')))
for y in range(0, 9):
    for x in (34, 35, 36):
        if m.g[y][x] == '~': m.set(x, y, '=')
m.bld2('fisher', 15, 20, 5, 3); m.bld2('fisher', 25, 18, 5, 3); m.bld2('fisher', 41, 18, 5, 3); m.bld2('fisher', 47, 24, 5, 3)
m.o.append(['cave', 49, 43, 3])
for a in (('torch', 48, 44), ('torch', 52, 44), ('fishrack', 20, 25, 2), ('fishrack', 44, 23, 2), ('net', 28, 26, 2), ('sotdae', 41, 13), ('sign', 38, 25), ('jars', 31, 21), ('firewood', 53, 29, 2), ('bones', 46, 40), ('wreck', 12, 38, 3), ('searock', 60, 30), ('searock', 57, 45), ('flag_black', 53, 41), ('flag_black', 47, 42), ('laundry', 24, 30, 2), ('garden', 44, 29, 2), ('coop', 22, 27, 2), ('jars', 46, 27), ('firewood', 31, 27, 2), ('boat', 39, 5, 2), ('sailboat', 26, 3, 3), ('sailboat', 50, 4, 3), ('stump', 40, 33), ('in_crates', 53, 47, 2)): m.add(*a)
for a in (('i_chief', 33, 23), ('i_boat', 38, 9), ('v_woman', 28, 22), ('i_girl', 43, 22), ('diver2', 19, 27)): m.npc(*a)
for x in (34, 35, 36): m.d['exits'].append([x, 0, 'getbeol', x + 15, 58, 3])
m.d['exits'].append([50, 43, 'haejeok_1', 19, 28, 3])
m.d['spawns'] = [S('wanggajae', 6, 26, 58, 26), S('goeae', 8, 10, 56, 24), S('haejeok', 16, 32, 46, 16), S('haejeok_bow', 24, 34, 38, 14)]
roads.build(m); m.wood(['pine', 'pine2', 'bush'], .09); F.trees(m); m.water(); F.deco(m, 34, 26, 4)
F.herd(m, dict(wanggajae=(5, 4), goeae=(4, 5), haejeok=(4, 3), haejeok_bow=(3, 2)))
# ═════ 운봉 고원 80×60 — 서쪽 금강 상류. 가운데 가야 쇠마을 무쇠골, 북동쪽 무쇠 굴, 남쪽 산양 비탈 ═════
m = G['unbong'] = N('unbong', '운봉 고원', 80, 60, 88, 'leaves')
m.d['zones'] = [dict(y0=0, y1=30, name='가야 무쇠골'), dict(y0=31, y1=43, name='운봉 고원'), dict(y0=44, y1=99, name='산양 비탈')]; m.d['start'] = dict(x=3, y=37, dir=2)
for y in range(60):
    for x in range(80):
        q = ((x - 14) / 6.5) ** 2 + ((y - 49) / 4) ** 2 + (m.nz[y][x] - .5) * .5
        if q < 1: m.set(x, y, '~')
        elif q < 1.5: m.set(x, y, 's')
m.rect(29, 20, 40, 29, 'Y')
m.bld2('smith', 15, 20, 5, 3, '무쇠골 대장간'); m.bld2('storage', 44, 20, 5, 3, '쇠 곳간'); m.bld2('house', 31, 14, 5, 3, '촌장 집')
for x, y in ((22, 14), (42, 12), (8, 27), (50, 27)): m.bld2('house', x, y, 5, 3)
m.o.append(['cave', 61, 14, 3])
for a in (('furnace', 22, 24, 2), ('furnace', 12, 24, 2), ('ironpile', 25, 23, 2), ('ironpile', 42, 23, 2), ('firewood', 20, 29, 2), ('firewood', 10, 23, 2), ('cart', 38, 21, 2), ('well', 30, 21), ('sotdae', 30, 31), ('sotdae', 39, 31), ('jangseung', 31, 34), ('board', 38, 27, 2), ('pyeongsang', 29, 25, 2), ('jars', 37, 15), ('laundry', 28, 17, 2), ('garden', 48, 16, 2), ('coop', 8, 32, 2), ('haystack', 56, 31), ('brazier', 59, 17), ('brazier', 65, 17), ('ironpile', 57, 18, 2),
          ('ironpile', 66, 19, 2), ('cart', 58, 21, 2), ('in_crates', 65, 22, 2), ('cairn3', 56, 48), ('cairn5', 50, 53), ('cairn1', 26, 46), ('stump', 68, 31), ('log', 24, 41), ('bones', 70, 44), ('sign', 37, 38), ('sign', 64, 33), ('sign', 4, 34), ('bigtree', 41, 28, 2)): m.put(*a) if hasattr(m, 'put') else m.add(*a)
for a in (('y_chief', 33, 18), ('y_smith', 18, 24), ('y_storage', 46, 24), ('y_kid', 37, 24), ('y_granny', 52, 31), ('y_herder', 40, 47), ('y_shrine', 33, 22), ('board3', 37, 27)): m.npc(*a)
for y in range(35, 39): m.d['exits'].append([0, y, 'geumgang', 78, y - 3, 1])
m.d['exits'].append([62, 14, 'mine_1', 18, 28, 3])
m.d['spawns'] = [S('sanyang', 4, 40, 72, 18), S('seurasoni', 44, 34, 34, 24), S('dokkaebi', 52, 16, 26, 16)]
roads.build(m); m.wood(['pine', 'pine2', 'oak', 'pine'], .08, edge=3, gap=2); F.trees(m); m.water(); F.deco(m, 44, 50, 6)
F.herd(m, dict(sanyang=(6, 4), seurasoni=(6, 3), dokkaebi=(4, 3)))
# ═════ 굴: 있던 굴을 좌우로 뒤집어 새 굴로 ═════
def flip(src, k, name, exits, start, spawns):
    s = A[src]; q = N(k, name, s.w, s.h, 1, 'dark'); q.d['fx'] = s.d['fx']
    q.g = [r[::-1] for r in copy.deepcopy(s.g)]; q.so = [r[::-1] for r in copy.deepcopy(s.so)]; q.o[:] = [[o[0], s.w - o[1] - o[3], o[2], o[3]] for o in s.o]; q.d['shade'] = [r[::-1] for r in s.d['shade']]
    q.d['zones'] = [dict(y0=0, y1=99, name=name)]; q.d['exits'] = exits; q.d['start'] = dict(x=start[0], y=start[1], dir=3); q.d['bdir'] = {}
    keep = {(e[0], e[1]) for e in exits}
    for y in range(q.h):
        for x in range(q.w):
            if q.g[y][x] == 'O' and (x, y) not in keep: q.g[y][x] = 'c'
    q.d['spawns'] = spawns(q); return q
def sp(kinds, n, boss=None):
    """바닥에 고르게 퍼뜨림. 입구에서 6칸은 비움"""
    def f(q):
        R = random.Random(q.k); st = q.d['start']; out = []; cs = [(x, y) for y in range(2, q.h - 4) for x in range(2, q.w - 4) if F.flo(q, x + 1, y + 1) and abs(x - st['x']) + abs(y - st['y']) > 7]; R.shuffle(cs)
        if boss: out.append(S(boss[0], *near_floor(q, *boss[1:]), 1, 1))
        for x, y in cs:
            if len(out) >= n: break
            if any(max(abs(x - o['x']), abs(y - o['y'])) < 4 for o in out): continue
            out.append(S(kinds[len(out) % len(kinds)], x, y, 3, 3))
        print(' 굴 짐승', q.k, len(out)); return out
    return f
def near_floor(q, x, y): return F.near(q, x, y, lambda a, b: F.flo(q, a, b, 2) and q.so[b][a] == '0')
G['dogul_1'] = flip('bear_1', 'dogul_1', '도굴꾼 굴 1층', [[20, 29, 'geumgang', 62, 24, 0], [4, 7, 'dogul_2', 20, 28, 3]], (20, 28), sp(['dogul', 'dogul', 'bakjwi2'], 14))
G['dogul_2'] = flip('bear_2', 'dogul_2', '도굴꾼 굴 2층', [[20, 29, 'dogul_1', 4, 8, 0]], (20, 28), sp(['dogul'], 15, ('dogul_boss', 33, 8)))
G['haejeok_1'] = flip('sea_1', 'haejeok_1', '해적 소굴 1층', [[19, 29, 'gogunsan', 50, 44, 0], [4, 6, 'haejeok_2', 23, 28, 3]], (19, 28), sp(['haejeok', 'haejeok_bow', 'haejeok'], 14))
G['haejeok_2'] = flip('sea_2', 'haejeok_2', '해적 소굴 2층', [[23, 29, 'haejeok_1', 4, 7, 0]], (23, 28), sp(['haejeok', 'haejeok_bow'], 16, ('haejeok_boss', 5, 9)))
G['mine_1'] = flip('fox_1', 'mine_1', '무쇠 굴 1층', [[18, 29, 'unbong', 62, 15, 0], [34, 4, 'mine_2', 10, 28, 3]], (18, 28), sp(['dokkaebi'], 13))
G['mine_2'] = flip('fox_2', 'mine_2', '무쇠 굴 2층', [[10, 29, 'mine_1', 34, 5, 0], [32, 4, 'mine_3', 18, 28, 3]], (10, 28), sp(['dokkaebi', 'bingapot', 'bingapot'], 15))
G['mine_3'] = flip('fox_3', 'mine_3', '무쇠 굴 3층', [[18, 29, 'mine_2', 32, 5, 0]], (18, 28), sp(['bingapot'], 14, ('bulgasari_boss', 7, 6)))
# ═════ 옛 지도: 막힌 길을 뚫고, 방 붙이는 나졸 ═════
m = A['sabi']; m.d['locks'] = []; m.d['exits'] += [[109, y, 'ungjin', 1, y, 2] for y in range(37, 41)]; m.npc = None; m.d['npcs'].append(['board1', 53, 33, 0]); m.d['objs'].append(['board', 54, 33, 2])
m = A['baekma']; m.d['locks'] = []; m.d['exits'] += [[71, y, 'geumgang', 1, y + 9, 2] for y in range(23, 27)]
m = A['getbeol']; [q.update(x=72, y=53) for q in m.d['spawns'] if q['mon'] == 'gaetgajae' and (q['x'], q['y']) == (24, 45)]; m.d['locks'] = []; m.d['exits'] += [[x, 59, 'gogunsan', x - 15, 1, 0] for x in (49, 50, 51)]
# ═════ 꾸미기: 도굴꾼 굴은 훔친 짐더미, 해적 소굴은 노략질한 물건. 벽 아래에 붙이고, 통로는 절대 막지 않음 ═════
def reach(q):
    st = q.d['start']; Q = [(st['x'], st['y'])]; seen = set(Q)
    for x, y in Q:
        for a, b in F.N4:
            c = (x + a, y + b)
            if 0 <= c[0] < q.w and 0 <= c[1] < q.h and c not in seen and q.so[c[1]][c[0]] == '0': seen.add(c); Q.append(c)
    return seen
def put(q, kind, x, y, w):
    q.o.append([kind, x, y, w])
    for i in range(w): q.so[y][x + i] = '1'
def dress(q, kinds, n, lights, boss=None):
    R = random.Random(q.k + '꾸밈'); st = q.d['start']; used = {c for o in q.o for c in q.cells(o)}; free0 = reach(q); keep = {(e[0] + a, e[1] + b) for e in q.d['exits'] for a in range(-2, 3) for b in range(-2, 3)} | {(st['x'] + a, st['y'] + b) for a in (-1, 0, 1) for b in (-3, -2, -1, 0, 1)}
    if boss: keep |= {(boss[0] + a, boss[1] + b) for a in (-1, 0, 1) for b in (-1, 0, 1)}
    cs = sorted(c for c in free0 if q.so[c[1] - 1][c[0]] == '1' and q.g[c[1]][c[0]] != '~'); R.shuffle(cs)
    if boss: cs.sort(key=lambda c: abs(c[0] - boss[0]) + abs(c[1] - boss[1]) > 6)          # 두목 곁을 먼저 채움
    done = []; i = 0
    for x, y in cs:
        if len(done) >= n: break
        k, w = (lights, 1) if len(done) % 4 == 1 else kinds[i % len(kinds)]
        C = [(x + j, y) for j in range(w)]
        if any(c not in free0 or c in used or c in keep or q.so[c[1] - 1][c[0]] != '1' or q.so[c[1] + 1][c[0]] == '1' for c in C) or any(abs(x - a) + abs(y - b) < (3 if boss and len(done) < 6 else 5) for a, b in done): continue
        before = len(reach(q)); put(q, k, x, y, w)
        if len(reach(q)) != before - w:
            q.o.pop()
            for c in C: q.so[c[1]][c[0]] = '0'
            continue
        used |= set(C); done.append((x, y)); i += k != lights
    if boss:                                                     # 두목 둘레에 훔친 보물(벽에서 떨어져도 됨)
        for k, w, dx, dy in (('in_crates', 2, -4, -2), ('in_jars', 1, -2, -3), ('in_silk', 2, 0, -3), ('in_crates', 2, 2, -2), ('brazier', 1, -3, 0), ('brazier', 1, 3, 0), ('in_weapons', 2, -5, 1), ('in_jars', 1, 4, 1), ('in_crates', 2, 3, 2)):
            C = [(boss[0] + dx + j, boss[1] + dy) for j in range(w)]
            if any(c not in reach(q) or c in used or c in keep for c in C): continue
            before = len(reach(q)); put(q, k, C[0][0], C[0][1], w)
            if len(reach(q)) != before - w:
                q.o.pop()
                for c in C: q.so[c[1]][c[0]] = '0'
                continue
            used |= set(C); done.append(C[0])
    print(' 꾸밈', q.k, len(done))
B = {k: next(((s['x'], s['y']) for s in G[k].d['spawns'] if 'boss' in s['mon']), None) for k in G}
RB = [('in_crates', 2), ('in_jars', 1), ('cart', 2), ('bones', 1), ('in_crates', 2), ('firewood', 2)]; PR = [('in_crates', 2), ('net', 2), ('in_jars', 1), ('in_weapons', 2), ('fishrack', 2), ('in_crates', 2)]
dress(G['dogul_1'], RB, 13, 'torch'); dress(G['dogul_2'], [('in_crates', 2), ('in_silk', 2), ('in_weapons', 2), ('in_jars', 1), ('pagoda2', 1), ('cart', 2)], 15, 'torch', B['dogul_2'])
dress(G['haejeok_1'], PR, 13, 'torch'); dress(G['haejeok_2'], [('in_crates', 2), ('in_silk', 2), ('flag_black', 1), ('in_weapons', 2), ('in_jars', 1), ('net', 2)], 15, 'torch', B['haejeok_2'])
MN = [('ironpile', 2), ('cart', 2), ('in_crates', 2), ('ironpile', 2), ('in_jars', 1), ('firewood', 2)]
dress(G['mine_1'], MN, 13, 'torch'); dress(G['mine_2'], [('ironpile', 2), ('in_weapons', 2), ('bones', 1), ('ironpile', 2), ('cart', 2)], 14, 'torch'); dress(G['mine_3'], [('ironpile', 2), ('in_weapons', 2), ('ironpile', 2), ('bones', 1)], 14, 'torch')
for k in ('sabi', 'baekma', 'getbeol'):
    q = A[k]
    for e in q.d['exits']:
        if e[2] in G: print('출구', k, e, '막힘' if q.so[e[1]][e[0]] == '1' else '열림', q.g[e[1]][e[0]]); q.so[e[1]][e[0]] = '0'
    q.save()
for q in G.values(): q.save()
import wide_caves; wide_caves.run()
# 확인: 시작 칸에서 모든 출구·사람·우두머리까지 걸어갈 수 있는가
D = {f[4:-5]: json.load(open(f'{ROOT}/godot/data/{f}')) for f in os.listdir(f'{ROOT}/godot/data') if f.startswith('map_')}
OD = F.OD
for k, d in D.items():
    for e in d['exits']:
        t = D[e[2]]
        if t['solid'][e[4]][e[3]] == '1' or any((x[0], x[1]) == (e[3], e[4]) for x in t['exits']): print('!! 도착 칸 이상', k, e, t['g'][e[4]][e[3]])
    if k not in list(G) + ['sabi', 'baekma', 'getbeol']: continue
    q = [(d['exits'][0][0], d['exits'][0][1])]; seen = set(q)
    for x, y in q:
        for a, b in F.N4:
            c = (x + a, y + b)
            if 0 <= c[0] < d['w'] and 0 <= c[1] < d['h'] and c not in seen and d['solid'][c[1]][c[0]] == '0': seen.add(c); q.append(c)
    for e in d['exits']:
        if (e[0], e[1]) not in seen: print('!! 못 가는 출구', k, e)
    for n in d['npcs']:
        if not any((n[1] + a, n[2] + b) in seen for a, b in F.N4): print('!! 못 가는 사람', k, n)
    for s in d['spawns']:
        if not any((x, y) in seen for x in range(s['x'], s['x'] + s['w']) for y in range(s['y'], s['y'] + s['h'])): print('!! 못 가는 짐승', k, s)
