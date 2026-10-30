"""바닥 굽기 — 맵 JSON(godot/data/map_*.json) + 바닥 그림(godot/img) → 16×16칸 조각 이미지(godot/ground/<맵>/<x>_<y>.webp)

흙길·물·박석·밭·논·모래의 경계를 둥글고 울퉁불퉁하게 다듬어 하나의 큰 그림으로 미리 합쳐 둠.
(예전 웹 버전 tiles.js 의 edgeMask/drawGroundTile 을 그대로 옮긴 것 — 같은 난수라 결과도 같음)

사용: python3 art/bake_ground.py            # 전체
      python3 art/bake_ground.py buyeo      # 한 맵만
"""
import json, math, os, sys
import numpy as np
from PIL import Image

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'godot')
T, CHUNK, P = 48, 16, 8
SZ = T + P * 2

KIND = {'y': 'yard', ',': 'road', '=': 'bridge', '~': 'water', 'p': 'pave', 'h': 'field', 'r': 'paddy', 's': 'sand'}
JOIN = {'yard': ['yard'], 'road': ['road', 'bridge', 'pave'], 'pave': ['pave', 'road'], 'water': ['water', 'bridge'], 'field': ['field'], 'paddy': ['paddy'], 'sand': ['sand', 'water', 'bridge']}
MARGIN = {'yard': 0, 'road': 8, 'pave': 3, 'water': 6, 'field': 5, 'paddy': 5, 'sand': 9}
RIM = {
    'road': {'in': [[70, 48, 20, .35], [70, 48, 20, .15]], 'out': [[30, 50, 15, .35], [30, 50, 15, .15]]},
    'pave': {'in': [[40, 36, 30, .55], [255, 255, 240, .12]], 'out': [[30, 50, 15, .35]]},
    'yard': {'in': [], 'out': []},
    'sand': {'in': [[150, 120, 70, .25]], 'out': [[30, 50, 15, .25]]},
    'field': {'in': [[60, 38, 20, .7], [60, 38, 20, .3]], 'out': [[30, 50, 15, .35]]},
    'paddy': {'in': [[110, 90, 60, 1], [140, 118, 80, 1], [110, 90, 60, .6]], 'out': [[30, 50, 15, .35]]},
    'water': {'in': [[235, 245, 255, .85], [190, 220, 245, .55], [120, 170, 220, .35], [0, 20, 60, .1]], 'out': [[210, 190, 140, 1], [196, 173, 116, 1], [170, 150, 100, 1], [60, 80, 40, .35]]},
}

M32 = 0xFFFFFFFF
def imul(a, b): return (a * b) & M32
def rng(seed):
    """mulberry32 (웹 버전 sprites.js 의 rng 와 같은 수열)"""
    st = [seed & M32]
    def f():
        a = (st[0] + 0x6D2B79F5) & M32; st[0] = a
        t = imul(a ^ (a >> 15), 1 | a)
        t = ((t + imul(t ^ (t >> 7), 61 | t)) & M32) ^ t
        return ((t ^ (t >> 14)) & M32) / 4294967296
    return f

def load_rgba(p): return Image.open(p).convert('RGBA')

GROUND = {n: load_rgba(f'{ROOT}/img/ground/{n}.png') for n in ['grass', 'road', 'pave', 'yard', 'sand', 'field', 'paddy', 'water']}
TILES = {}
def tile(name):
    if name not in TILES: TILES[name] = load_rgba(f'{ROOT}/img/tile/{name}.png')
    return TILES[name]

def tex_cut(name, wx, wy):
    t = GROUND[name]; tw, th = t.size
    sx, sy = (wx * T) % tw, (wy * T) % th
    return t.crop((sx, sy, sx + T, sy + T))

MASKS = {}
def edge_mask(kind, m, v):
    key = (kind, m, v)
    if key in MASKS: return MASKS[key]
    N, E2, S2, Wd, NE, SE, SW, NW = [bool(m & b) for b in (1, 2, 4, 8, 16, 32, 64, 128)]
    M = MARGIN[kind]; r = rng(m * 131 + v * 977 + ord(kind[0]) * 31 + len(kind) * 7)
    jit = []
    for s in range(4):
        row = []; cur = 0
        for i in range(SZ):
            if i % 3 == 0 and r() < .5: cur = max(-3, min(3, cur + (-1 if r() < .5 else 1)))
            row.append(cur)
        jit.append(row)
    scale = 1 if M > 2 else .34
    J = lambda s, i: jit[s][max(0, min(SZ - 1, i + P))] * scale
    L, rr, ic = T - 1, 12, M + 5
    def ins(px, py):
        if py < 0 and not N: return False
        if py > L and not S2: return False
        if px < 0 and not Wd: return False
        if px > L and not E2: return False
        if px < 0 and py < 0: return NW
        if px > L and py < 0: return NE
        if px < 0 and py > L: return SW
        if px > L and py > L: return SE
        if not N and py < M + J(0, px): return False
        if not S2 and py > L - M - J(2, px): return False
        if not Wd and px < M + J(3, py): return False
        if not E2 and px > L - M - J(1, py): return False
        out = lambda cx, cy: math.hypot(px - cx, py - cy) > rr + .3
        if not N and not Wd and px < M + rr and py < M + rr and out(M + rr, M + rr): return False
        if not N and not E2 and px > L - M - rr and py < M + rr and out(L - M - rr, M + rr): return False
        if not S2 and not Wd and px < M + rr and py > L - M - rr and out(M + rr, L - M - rr): return False
        if not S2 and not E2 and px > L - M - rr and py > L - M - rr and out(L - M - rr, L - M - rr): return False
        if N and Wd and not NW and math.hypot(px + .5, py + .5) < ic: return False
        if N and E2 and not NE and math.hypot(T - px - .5, py + .5) < ic: return False
        if S2 and Wd and not SW and math.hypot(px + .5, T - py - .5) < ic: return False
        if S2 and E2 and not SE and math.hypot(T - px - .5, T - py - .5) < ic: return False
        return True
    inn = np.array([[1 if ins(x - P, y - P) else 0 for x in range(SZ)] for y in range(SZ)], np.uint8)
    # 경계까지 체스판 거리 (최대 5)
    dist = np.full((SZ, SZ), 9, np.uint8)
    pad = np.pad(inn, 5, constant_values=255)
    for d in range(5, 0, -1):
        hit = np.zeros((SZ, SZ), bool)
        for j in range(-d, d + 1):
            for i in range(-d, d + 1):
                if max(abs(i), abs(j)) != d: continue
                nb = pad[5 + j:5 + j + SZ, 5 + i:5 + i + SZ]
                hit |= (nb != 255) & (nb != inn)
        dist[hit] = d
    a = np.zeros((T, T, 4), np.uint8); rim = np.zeros((T, T, 4), np.uint8)
    sub_in = inn[P:P + T, P:P + T]; sub_d = dist[P:P + T, P:P + T]
    a[..., 3] = sub_in * 255
    rc = RIM[kind]
    for y in range(T):
        for x in range(T):
            lst = rc['in'] if sub_in[y, x] else rc['out']; d = int(sub_d[y, x])
            if 1 <= d <= len(lst):
                c = lst[d - 1]; rim[y, x] = (c[0], c[1], c[2], round(c[3] * 255))
    res = (Image.fromarray(a[..., 3], 'L'), Image.fromarray(rim, 'RGBA'))
    MASKS[key] = res
    return res

class Map:
    def __init__(self, d):
        self.d = d; self.id = d['id']; self.w = d['w']; self.h = d['h']; self.g = d['g']
        self.shade = d['shade']; self.bdir = d.get('bdir', {})
    def inside(self, x, y): return 0 <= x < self.w and 0 <= y < self.h
    def kind_at(self, x, y): return KIND.get(self.g[y][x], 'grass') if self.inside(x, y) else 'grass'
    def is_c(self, ch, x, y): return self.inside(x, y) and self.g[y][x] == ch

def ground_tile(mp, x, y):
    c = mp.g[y][x]; v = (x * 7 + y * 13) % 4; k = KIND.get(c)
    base = 'grass'
    if c == 'D' and 'yard' in (mp.kind_at(x, y - 1), mp.kind_at(x, y + 1), mp.kind_at(x - 1, y), mp.kind_at(x + 1, y)): base = 'yard'
    img = tex_cut(base, x, y)
    if k and k != 'bridge':
        jn = JOIN[k]; at = lambda i, j: 1 if mp.kind_at(x + i, y + j) in jn else 0
        m = at(0, -1) | at(1, 0) << 1 | at(0, 1) << 2 | at(-1, 0) << 3 | at(1, -1) << 4 | at(1, 1) << 5 | at(-1, 1) << 6 | at(-1, -1) << 7
        if k == 'yard': return tex_cut('yard', x, y)
        mask, rim = edge_mask(k, m, v)
        top = tex_cut(k, x, y); top.putalpha(mask)
        img.alpha_composite(top); img.alpha_composite(rim)
        return img
    if c == '=':
        def run(dx, dy):
            n = 1
            for sg in (1, -1):
                i = 1
                while mp.is_c('=', x + dx * i * sg, y + dy * i * sg): n += 1; i += 1
            return n
        rh, rv = run(1, 0), run(0, 1)
        bd = mp.bdir.get(f'{x},{y}')
        vert = bool(bd) if bd is not None else (rv > rh or (rv == rh and (mp.is_c(',', x, y - 1) or mp.is_c(',', x, y + 1))))
        img = tex_cut('water', x, y); img.alpha_composite(tile('bridge_v' if vert else 'bridge_h'))
    elif c == '*': img.alpha_composite(tile(f'flower_{v % 3}'))
    elif c == 'g': img.alpha_composite(tile(f'tallgrass_{v % 2}'))
    elif c == 'o': img.alpha_composite(tile(f'rock_{v % 2}'))
    elif c == 'F': img.alpha_composite(tile('fence'))
    elif c == 'C': img.alpha_composite(tile('cave'))
    elif c == 'D':
        b = lambda i, j: str(int(mp.is_c('D', x + i, y + j)))
        img.alpha_composite(tile(f'dwall_{b(0, -1)}{b(0, 1)}{b(-1, 0)}{b(1, 0)}'))
    elif c == 'W':
        def isW(i, j): return (j <= 0) if not mp.inside(x + i, y + j) else mp.g[y + j][x + i] == 'W'
        img.alpha_composite(tile(f'wall_{int(isW(0, 1))}{int(isW(0, -1))}{int(isW(-1, 0))}{int(isW(1, 0))}{(x + y) % 2}'))
    elif c == 'K':
        isK = lambda i, j: mp.inside(x + i, y + j) and mp.g[y + j][x + i] in 'KC'
        f1 = not isK(0, 1); f2 = isK(0, 1) and not isK(0, 2); face = f1 or f2; lip = face and not (f1 and isK(0, -1))
        img.alpha_composite(tile(f'cliff_{int(f1)}{int(f2)}{int(lip)}{int(isK(-1, 0))}{int(isK(1, 0))}{x % 3}'))
    return img

# 건물·성벽 아래쪽 그림자 (위 20px 위에서 아래로 옅어짐)
_sh = np.zeros((20, T, 4), np.uint8)
for rr in range(20): _sh[rr, :, 3] = round(.32 * (1 - (rr + .5) / 20) * 255)
SHADOW = Image.fromarray(_sh, 'RGBA')

def bake(mid):
    mp = Map(json.load(open(f'{ROOT}/data/map_{mid}.json', encoding='utf8')))
    out = f'{ROOT}/ground/{mid}'; os.makedirs(out, exist_ok=True)
    for f in os.listdir(out):
        if f.endswith('.webp'): os.remove(os.path.join(out, f))
    n = 0
    for cy in range((mp.h + CHUNK - 1) // CHUNK):
        for cx in range((mp.w + CHUNK - 1) // CHUNK):
            ch = Image.new('RGBA', (CHUNK * T, CHUNK * T), (27, 42, 27, 255))
            for j in range(CHUNK):
                for i in range(CHUNK):
                    x, y = cx * CHUNK + i, cy * CHUNK + j
                    if not mp.inside(x, y): continue
                    ch.paste(ground_tile(mp, x, y), (i * T, j * T))
                    if y > 0 and mp.shade[y - 1][x] == '1' and mp.shade[y][x] != '1':
                        ch.alpha_composite(SHADOW, (i * T, j * T))
            ch.save(f'{out}/{cx}_{cy}.webp', 'WEBP', lossless=True, method=4); n += 1
    print(mid, n, 'chunks')

if __name__ == '__main__':
    ids = sys.argv[1:] or ['buyeo', 'solsup', 'namfield', 'westhill', 'eastroad', 'gungnae']
    for mid in ids: bake(mid)
