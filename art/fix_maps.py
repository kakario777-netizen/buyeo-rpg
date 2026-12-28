"""맵 배치 다듬기(2026-12-23 어색한 곳 점검 반영). 늘 BASE 커밋의 원본 맵에서 다시 계산하므로 몇 번 돌려도 결과가 같음.
사용: python3 art/fix_maps.py  →  그다음 python3 art/bake_ground.py"""
import json, subprocess, os, collections
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
BASE = '76df5b03'
OD = json.load(open(f'{ROOT}/godot/data/game.json', encoding='utf8'))['OBJ_DEF']
TREES = {'pine', 'pine2', 'oak', 'willow', 'cherry', 'bigtree', 'ytree_c', 'ytree_o'}
SOFT = TREES | {'bush', 'reeds', 'grass', 'rock'}
N4 = ((1, 0), (-1, 0), (0, 1), (0, -1))

import sys; sys.path.insert(0, os.path.join(ROOT, 'art'))
from roads import build as bend

class M:
    def __init__(s, k):
        s.k = k; s.d = json.loads(subprocess.check_output(['git', '-C', ROOT, 'show', f'{BASE}:godot/data/map_{k}.json']))
        s.g = [list(r) for r in s.d['g']]; s.so = [list(r) for r in s.d['solid']]; s.w, s.h = s.d['w'], s.d['h']; s.o = s.d['objs']; s.log = []
    def inn(s, x, y): return 0 <= x < s.w and 0 <= y < s.h
    def cells(s, o): return [(o[1] + i, o[2]) for i in range(o[3])]
    def bld(s, x, y): return any(b[1] <= x < b[1] + b[3] and b[2] <= y < b[2] + b[4] for b in s.d['blds'])
    def rem(s, o):
        s.o.remove(o)
        for c in s.cells(o):
            if not s.inn(*c) or s.bld(*c) or s.g[c[1]][c[0]] in '~v': continue
            if any(c in s.cells(p) and OD.get(p[0], {}).get('solid') for p in s.o): continue
            s.so[c[1]][c[0]] = '0'
    def add(s, kind, x, y, w=1):
        s.o.append([kind, x, y, w])
        if OD.get(kind, {}).get('solid'):
            for c in s.cells(s.o[-1]): s.so[c[1]][c[0]] = '1'
    def at(s, kind, x, y): return next((o for o in s.o if o[0] == kind and o[1] == x and o[2] == y), None)
    def mv(s, kind, x, y, nx, ny):
        o = s.at(kind, x, y)
        if not o: print('없음', s.k, kind, x, y); return
        s.rem(o); s.clear(range(nx, nx + o[3]), (ny,)); s.add(kind, nx, ny, o[3])
    def clear(s, xs, ys, kinds=SOFT):
        for o in [o for o in s.o if o[0] in kinds and any(c[0] in xs and c[1] in ys for c in s.cells(o))]: s.rem(o); s.log.append(o)
    def set(s, x, y, c):
        s.g[y][x] = c
    def save(s):
        s.d['g'] = [''.join(r) for r in s.g]; s.d['solid'] = [''.join(r) for r in s.so]
        json.dump(s.d, open(f'{ROOT}/godot/data/map_{s.k}.json', 'w', encoding='utf8'), ensure_ascii=False, separators=(',', ':'))
        print(s.k, '치운 나무·풀', len(s.log))

def roads(m):
    """마당 안 외줄 흙길 → 마당, 길 속 작은 풀 구멍 → 길"""
    for y in range(m.h):
        for x in range(1, m.w - 1):
            if m.g[y][x] == ',' and m.g[y][x - 1] in 'yY' and m.g[y][x + 1] in 'yY': m.set(x, y, m.g[y][x - 1])
    seen = set()
    for y in range(m.h):
        for x in range(m.w):
            if m.g[y][x] not in '.*g' or (x, y) in seen: continue
            q = [(x, y)]; seen.add((x, y)); edge = False
            for c in q:
                for d in N4:
                    n = (c[0] + d[0], c[1] + d[1])
                    if not m.inn(*n): edge = True; continue
                    if n in seen or m.g[n[1]][n[0]] not in '.*g': continue
                    seen.add(n); q.append(n)
            if len(q) <= 7 and not edge:
                nb = collections.Counter(m.g[c[1] + d[1]][c[0] + d[0]] for c in q for d in N4 if m.g[c[1] + d[1]][c[0] + d[0]] not in '.*g')
                f = nb.most_common(1)[0][0]
                if f in ',yYsp':
                    for c in q: m.set(*c, f)
    for _ in range(2):
        for y in range(1, m.h - 1):
            for x in range(1, m.w - 1):
                if m.g[y][x] in '.*g' and sum(m.g[y + b][x + a] == ',' for a, b in N4) >= 3: m.set(x, y, ',')

def trees(m):
    # 길·돌바닥·논 위, 집 둘레, 사람·이정표·횃불·굴 앞의 나무 치우기
    for o in list(m.o):
        if o[0] in TREES and any(m.inn(*c) and m.g[c[1]][c[0]] in ',pr=' for c in m.cells(o)): m.rem(o); m.log.append(o)
        elif o[0] in ('bush', 'rock') and any(m.g[c[1]][c[0]] in ',p' for c in m.cells(o)): m.rem(o); m.log.append(o)
    for o in list(m.o):   # 논·염전을 가리는 나무
        if o[0] in TREES and any(m.inn(c[0] + a, c[1] - b) and (m.g[c[1] - b][c[0] + a] == 'r' or (m.k == 'getbeol' and c[0] > 48 and m.g[c[1] - b][c[0] + a] in 'hs')) for c in m.cells(o) for a in (-1, 0, 1) for b in (0, 1, 2)): m.rem(o); m.log.append(o)
        elif o[0] == 'bush' and m.k == 'getbeol' and o[1] > 48 and m.g[o[2]][o[1]] in 'hs': m.rem(o)
    for b in m.d['blds']: m.clear(range(b[1] - 1, b[1] + b[3] + 1), range(b[2], b[2] + b[4] + 2), TREES)
    for n in m.d['npcs']: m.clear(range(n[1] - 1, n[1] + 2), range(n[2] + 1, n[2] + 3), TREES)
    for o in list(m.o):
        if o[0] in ('sign', 'torch', 'jangseung', 'laundry', 'well', 'pyeongsang', 'garden', 'mill', 'coop', 'barn'): m.clear(range(o[1] - 1, o[1] + o[3] + 1), range(o[2] - 1, o[2] + (4 if o[0] in ('sign', 'torch') else 3)), TREES)
        if o[0] == 'cave': m.clear(range(o[1] - 1, o[1] + o[3] + 1), range(o[2], o[2] + 4))

def cave_road(m):
    for e in m.d['exits']:
        if not e[2].endswith('_1') or m.k == 'getbeol': continue
        s0 = (e[0], e[1] + 1); prev = {s0: None}; q = [s0]; end = None
        for c in q:
            if m.g[c[1]][c[0]] == ',': end = c; break
            for d in ((0, 1), (1, 0), (-1, 0), (0, -1)):
                n = (c[0] + d[0], c[1] + d[1])
                if n in prev or not m.inn(*n) or n[1] <= e[1] or m.g[n[1]][n[0]] in '~r' or m.bld(*n): continue
                if any(n in m.cells(o) and o[0] not in SOFT for o in m.o): continue
                prev[n] = c; q.append(n)
        for y in (e[1], e[1] + 1):   # 굴 문턱까지 길
            for x in (e[0] - 1, e[0], e[0] + 1): m.set(x, y, ',')
        c = end
        while c:
            for n in (c, (c[0] + 1, c[1])):
                if m.inn(*n) and m.g[n[1]][n[0]] in '.*g': m.set(*n, ','); m.clear((n[0],), (n[1],))
            c = prev[c]

def flo(m, x, y, r=1): return all(m.inn(x + i, y + j) and m.g[y + j][x + i] in 'cp' for i in range(-r, r + 1) for j in range(-r, r + 1))
def near(m, x, y, ok): return min(((a, b) for a in range(m.w) for b in range(m.h) if ok(a, b)), key=lambda c: (c[0] - x) ** 2 + (c[1] - y) ** 2)

def cave(m, allm):
    for y in range(m.h):
        for x in range(m.w):
            if m.g[y][x] != 'O': continue
            fl = 'p' if m.k.startswith('tomb') else 'c'
            m.set(x, y, fl); busy = {c for o in m.o for c in m.cells(o)}
            nx, ny = near(m, x, y, lambda a, b: flo(m, a, b) and (a, b) not in busy and (a, b + 1) not in busy)
            m.set(nx, ny, 'O'); m.so[y][x] = '0'; m.so[ny][nx] = '0'
            for e in m.d['exits']:
                if (e[0], e[1]) == (x, y): e[0], e[1] = nx, ny
            for o in allm.values():
                for e in o.d['exits']:
                    if e[2] == m.k and abs(e[3] - x) + abs(e[4] - y) <= 2: e[3], e[4] = nx, ny + 1
            print(' 구멍', m.k, (x, y), '→', (nx, ny)); break
        else: continue
        break
    sw = {'reeds': 'shroom', 'searock': 'stalag', 'stump': 'stalag' if not m.k.startswith('jat') else 'shroom'}
    for i, o in enumerate(list(m.o)):
        if o[0] in sw: m.rem(o); m.add('bones' if (m.k[:4] in ('bear', 'fox_') and i % 2) else sw[o[0]], *o[1:])
        elif o[0] == 'torch':
            m.rem(o); st = m.d['start']
            nx, ny = near(m, o[1], o[2], lambda a, b: m.g[b][a] in 'cp' and a != st['x'] and abs(a - st['x']) >= 2 and sum(m.g[b + j][a + i] in 'cp' for i in (-1, 0, 1) for j in (-1, 0, 1)) >= 6)
            m.add('brazier', nx, ny)
    for i, o in enumerate(list(m.o)):
        if o[0] == 'rock' and i % 3 == 0 and not m.k.startswith('tomb'): m.rem(o); m.add('stalag', *o[1:])
        elif o[0] == 'rock' and i % 3 == 0: m.rem(o); m.add('bones', *o[1:])
    for s in m.d['spawns']:
        if s['w'] == 4:
            cx, cy = s['x'] + 1.5, s['y'] + 1
            for r in (2, 1):
                x, y = near(m, cx, cy, lambda a, b: flo(m, a, b, r) and m.so[b][a] == '0')
                if abs(x - cx) + abs(y - cy) <= 6: break
            print(' 우두머리', m.k, s['mon'], (s['x'], s['y']), '→', (x, y)); s.update(x=x, y=y, w=1, h=1)

ids = [f[4:-5] for f in sorted(os.listdir(f'{ROOT}/godot/data')) if f.startswith('map_') and f[4:-5] not in ('ungjin', 'geumgang', 'gogunsan', 'dogul_1', 'dogul_2', 'haejeok_1', 'haejeok_2')]   # 새 지역은 new_maps.py
A = {k: M(k) for k in ids}
# ── 사비성
m = A['sabi']
for y in range(67, 73):
    for x in (55, 56, 57): m.set(x, y, '='); m.so[y][x] = '0'
for x in range(49, 64): m.set(x, 14, 'p')
for x in range(7, 13): m.set(x, 57, '='); m.so[57][x] = '0'   # 선착장 두 칸 폭
for y in range(36, 39):
    for x in range(51, 55):
        if m.g[y][x] == ',': m.set(x, y, 'Y')
m.set(68, 42, '.')
for y, w in ((6, 9), (7, 8), (14, 9), (15, 10)):   # 바닷가가 한 번에 서너 칸씩 꺾이던 곳을 비스듬히
    for x in range(w): m.set(x, y, '~'); m.so[y][x] = '1'
for y in range(5, 17):
    x = m.g[y].index('s') if 's' in m.g[y] else m.g[y].index('g')
    x = max(i for i in range(14) if m.g[y][i] == '~') + 1
    for i in range(x, x + 4):
        if m.g[y][i] in '.*g': m.set(i, y, 's'); m.clear((i,), (y,), TREES | {'bush'})
m.rem(m.at('pagoda', 66, 20)); m.mv('banner', 65, 17, 48, 18); m.mv('banner', 68, 17, 64, 18)
m.mv('firewood', 79, 61, 77, 60); m.mv('laundry', 79, 62, 75, 63); m.rem(m.at('laundry', 42, 56)); m.rem(m.at('laundry', 103, 58)); m.mv('boat', 9, 57, 8, 55); m.mv('boat', 8, 59, 6, 61); m.o[:] = [['stall_w' if o[0] == 'stall' else ('stall_y' if o[:3] in (['stall_r', 59, 41], ['stall_b', 57, 44]) else o[0])] + o[1:] for o in m.o]
m.mv('well', 30, 27, 28, 28); m.mv('jars', 30, 28, 37, 27); m.mv('haystack', 30, 26, 30, 25)
m.mv('jars', 68, 63, 66, 63); m.mv('jars', 68, 65, 66, 62)
for a, b, c, d in ((44, 40, 45, 41), (57, 40, 58, 41), (61, 43, 61, 41)):
    n = next(n for n in m.d['npcs'] if n[0] == 'v_merchant' and (n[1], n[2]) == (a, b)); n[1], n[2] = c, d
for o in [o for o in m.o if o[0] == 'fishrack']:
    x = o[1]
    while any(m.g[o[2] + j][x + i] == '~' for i in (-1, 0, 1) for j in (-1, 0, 1)): x += 1
    if x != o[1]: m.mv('fishrack', o[1], o[2], x, o[2])
for y in range(19, 22):   # 관아 앞 ㄴ자 돌길 → 안뜰과 한 바닥으로
    for x in range(45, 50):
        if m.g[y][x] in '.*g': m.set(x, y, 'p'); m.clear((x,), (y,))
for y in range(24, 31):   # 성문 앞 광장: 계단처럼 깎인 마름모 → 안뜰과 같은 폭의 네모
    for x in range(44, 70):
        if m.g[y][x] == 'p': m.set(x, y, '.')
for y in range(25, 29):
    for x in range(49, 64):
        if m.g[y][x] in '.*g': m.set(x, y, 'p'); m.clear((x,), (y,))
for x in range(53, 60): m.set(x, 24, 'p')
m.mv('banner', 42, 39, 41, 42); m.mv('mill', 97, 34, 99, 34); m.mv('banner', 64, 39, 64, 42)
bend(m); trees(m)
# ── 부소산
m = A['busosan']
for o in [o for o in m.o if o[0] == 'stonewall']: m.rem(o)
m.mv('sign', 42, 9, 44, 9); bend(m); trees(m)
# ── 백마강
m = A['baekma']; bend(m); trees(m)
# ── 갯벌
m = A['getbeol']
m.rem(m.at('dock', 26, 14))
for y in (13, 14):
    for x in range(13, 20): m.set(x, y, '='); m.so[y][x] = '0'
m.mv('boat', 22, 15, 14, 16)
S = {(x, y) for y in range(m.h) for x in range(46, m.w) if m.g[y][x] == 's'}   # 염전 둘레 뻘
for x, y in S:
    for a in (-1, 0, 1):
        for b in (-1, 0, 1):
            if m.g[y + b][x + a] in '.*g': m.set(x + a, y + b, 'h')
for (x, y) in ((10, 20), (14, 52)):
    X = x
    while any(m.g[y + j][min(m.w - 1, X + i)] != '~' for i in (-1, 0, 1, 2) for j in (-1, 0, 1)): X -= 1
    if X != x: m.mv('searock', x, y, X, y); m.so[y][X] = '1'
for (x0, y0) in ((63, 7), (69, 23), (68, 45)):   # 네모 흙 방석 → 모서리 깎인 마당
    xs = [x for x in range(x0 - 2, x0 + 8) if m.g[y0][min(x, m.w - 1)] in 'yY']
    a, b = xs[0], xs[-1]
    for y in range(y0, y0 + 5):
        for x in range(a, b + 1): m.set(x, y, '.')
    for dy, (l, r) in enumerate(((1, 1), (0, 0), (-1, 0), (0, -1), (0, 0), (1, 0))):
        for x in range(a + l, b + 1 - r):
            if m.inn(x, y0 + dy) : m.set(x, y0 + dy, 'y')
bend(m); trees(m)
for k in ids:
    if A[k].d.get('fx') == 'dark': cave(A[k], A)
for sp in A['tomb_1'].d['spawns']:   # 1층은 한 단계 약한 '낡은 해골 병사' 위주(안쪽 두 마리만 진짜 해골 병사)
    if sp['mon'] == 'haegol_byeongsa' and (sp['x'], sp['y']) not in ((10, 12), (5, 25)): sp['mon'] = 'nalgeun_haegol'
    to = {(12, 16): (24, 10), (16, 18): (28, 19)}.get((sp['x'], sp['y']))   # 가운데 방에 몰려 있던 둘을 빈 오른쪽 방으로
    if to and sp['mon'] == 'nalgeun_haegol': sp['x'], sp['y'] = to
import random
def deco(m, nf, nb, nc):
    """들꽃 무더기(길가·집 둘레), 산기슭 풀·버섯, 문 옆 화분, 길가 돌탑"""
    R = random.Random(m.k)
    road = set()
    for w, p in m.d['roads']:
        for x, y in p:
            for a in range(-2, 3):
                for b in range(-2, 3):
                    if (int(x) + .5 + a - x) ** 2 + (int(y) + .5 + b - y) ** 2 < (w / 2 + .45) ** 2: road.add((int(x) + a, int(y) + b))
    used = {c for o in m.o for c in m.cells(o)} | {(n[1], n[2]) for n in m.d['npcs']} | {(e[0] + a, e[1] + b) for e in m.d['exits'] for a in (-1, 0, 1) for b in (-1, 0, 1)}
    free = lambda x, y: m.inn(x, y) and m.g[y][x] in '.*g' and m.so[y][x] == '0' and (x, y) not in road and (x, y) not in used
    def dist(x, y, S, r=3): return any((x + a, y + b) in S for a in range(-r, r + 1) for b in range(-r, r + 1))
    home = {(x, y) for b in m.d['blds'] for x in range(b[1], b[1] + b[3]) for y in range(b[2] + 1, b[2] + b[4] + 1)}
    tree = {c for o in m.o if o[0] in TREES for c in m.cells(o)}
    allc = [(x, y) for y in range(1, m.h - 1) for x in range(1, m.w - 1) if free(x, y)]; R.shuffle(allc)
    FAM = [[0, 3, 8, 13], [1, 5, 11, 12], [2, 9, 15], [4, 14, 2], [6, 0, 9], [7, 12, 1]]
    cen = []
    for x, y in allc:   # 들꽃: 길가와 집 둘레에 서너 포기씩 모여 핌
        if len(cen) >= nf: break
        if not (dist(x, y, road, 2) or dist(x, y, home, 2)) or any(abs(x - a) + abs(y - b) < 6 for a, b in cen): continue
        cen.append((x, y)); fam = R.choice(FAM); around = [(0, 0), (1, 0), (0, 1), (-1, 0), (1, 1), (-1, 1), (0, -1)]
        for a, b in around[:R.randint(2, 5)]:
            if free(x + a, y + b): m.add(f'flw{R.choice(fam)}', x + a, y + b); used.add((x + a, y + b))
    n = 0; cen = []
    for x, y in allc:   # 고사리·산딸기·버섯: 나무 곁
        if n >= nb: break
        if not free(x, y) or not dist(x, y, tree, 1) or any(abs(x - a) + abs(y - b) < 4 for a, b in cen): continue
        m.add(f'fern{R.randrange(16)}', x, y); used.add((x, y)); cen.append((x, y)); n += 1
    for b in m.d['blds']:   # 집 앞 문 양옆 화분
        if b[0] in ('gate', 'palace'): continue
        y = b[2] + b[4]; mid = b[1] + b[3] // 2
        for x in (mid - 2, mid + 2):
            if b[1] <= x < b[1] + b[3] and m.inn(x, y) and m.so[y][x] == '0' and m.g[y][x] not in '~v' and (x, y) not in used and R.random() < .8: m.add(f'pot{R.randrange(9)}', x, y); used.add((x, y))
    n = 0; cen = []
    for x, y in allc:   # 소원 돌탑: 길가(지나갈 자리는 남기고)
        if n >= nc: break
        if not dist(x, y, road, 2) or any(abs(x - a) + abs(y - b) < 12 for a, b in cen) or not all(m.inn(x + a, y + b) and m.so[y + b][x + a] == '0' and m.g[y + b][x + a] != '~' for a in (-1, 0, 1) for b in (-1, 0, 1)) or not free(x, y): continue
        m.add(f'cairn{R.randrange(9)}', x, y); used.add((x, y)); cen.append((x, y)); n += 1
def herd(m, sizes):
    """들판 짐승: 넓게 흩뿌리지 않고 종류별로 떼 지어 모음. sizes = {짐승: (떼 수, 떼마다 마리)}"""
    R = random.Random('떼' + m.k); cen = []; out = []; ex = [(e[0], e[1]) for e in m.d['exits']]
    hs = lambda k: {'kkotge': 'hs', 'gaetgajae': 'hs'}.get(k)
    for sp in m.d['spawns']:
        k = sp['mon']
        if k not in sizes: out.append(sp); continue
        n, per = sizes[k]; got = 0; w = 7 if per > 3 else 5; h = 5 if per > 3 else 4; gap = 9
        for t in range(6000):
            if got >= n: break
            if t % 1500 == 1499: gap -= 2
            x = R.randint(sp['x'], max(sp['x'], sp['x'] + sp['w'] - w)); y = R.randint(sp['y'], max(sp['y'], sp['y'] + sp['h'] - h))
            cs = [(a, b) for a in range(x, x + w) for b in range(y, y + h) if m.inn(a, b)]
            ok = [c for c in cs if m.so[c[1]][c[0]] == '0' and (not hs(k) or m.g[c[1]][c[0]] in hs(k))]
            if len(ok) < w * h * .7 or any(abs(x + w / 2 - a) + abs(y + h / 2 - b) < 9 for a, b in ex): continue
            if any(max(abs(x - a), abs(y - b) * 1.4) < gap for a, b in cen): continue
            cen.append((x, y)); out.append(dict(mon=k, n=per, x=x, y=y, w=w, h=h)); got += 1
        if got < n: print(' 떼 모자람', m.k, k, got, '/', n)
    m.d['spawns'] = out; print('짐승', m.k, sum(s['n'] for s in out))
herd(A['baekma'], dict(rabbit=(4, 6), squirrel=(3, 6), kkwong=(3, 4), rat=(3, 6), dukkeobi=(3, 5), snake=(3, 3), sudal=(2, 4), neoguri=(3, 5), fox=(4, 3), wild_dog=(3, 3)))
herd(A['busosan'], dict(gorani=(5, 5), ojeori=(4, 5), salkwaengi=(7, 3), wolf=(7, 3), fox=(4, 3)))
herd(A['getbeol'], dict(galmaegi=(5, 5), kkotge=(6, 5), gaetgajae=(5, 3)))
deco(A['sabi'], 95, 40, 5); deco(A['baekma'], 55, 45, 5); deco(A['busosan'], 50, 60, 9); deco(A['getbeol'], 26, 16, 4)
for k in ids: A[k].save()
