"""바닥 굽기 — 맵 JSON(godot/data/map_*.json) + 바닥 그림(godot/img) → 16×16칸 조각 이미지(godot/ground/<맵>/<x>_<y>.webp)

흙길·물·박석·밭·논·모래를 칸 단위가 아니라 맵 전체에서 한 덩어리로 다듬음:
  칸 모양(0/1)을 흐리게 번지게 한 뒤 세계 좌표 잡음을 얹어 문턱값으로 자름 →
  가장자리가 칸 경계에서 끊기지 않고, 갈림길 모서리는 둥글게 벌어지고, 볼록한 모서리는 둥글게 깎임.
경계선 색(RIM)은 경계까지 거리(1~5px)로 안쪽·바깥쪽 띠를 칠함.

사용: python3 art/bake_ground.py            # 전체
      python3 art/bake_ground.py buyeo      # 한 맵만
"""
import json, os, sys
import numpy as np
from PIL import Image
from scipy import ndimage
from statistics import NormalDist

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'godot')
T, CHUNK = 48, 16
PADT = 2                       # 조각 둘레로 더 계산하는 칸 수 (번짐이 이어지도록)
R = (CHUNK + PADT * 2) * T

# 칸 글자 → 바닥 종류
KIND = {'y': 'yard', ',': 'road', '=': 'bridge', '~': 'water', 'p': 'pave', 'h': 'field', 'r': 'paddy', 's': 'sand'}
GRASSY = set('.*g')            # 길 모서리가 살짝 번져 들어가도 되는 풀밭 칸
# 그리는 순서와 종류별 설정
#   join: 같은 덩어리로 보는 칸 / own: 실제로 칠하는 칸 / bleed: 풀밭으로 번짐 허용
#   margin: 곧은 가장자리에서 칸 안쪽으로 물러나는 px / sigma: 둥근 정도 / wob: 울퉁불퉁한 정도(px)
LAYERS = [
    dict(kind='yard', join='yD', own='y', bleed=False, margin=4, sigma=5, wob=1.0),
    dict(kind='field', join='h', own='h', bleed=False, margin=5, sigma=6, wob=1.5),
    dict(kind='paddy', join='r', own='r', bleed=False, margin=5, sigma=6, wob=1.0),
    dict(kind='sand', join='s~=', own='s', bleed=True, margin=9, sigma=20, wob=3.0, also='~='),
    dict(kind='water', join='~=', own='~=', bleed=True, margin=6, sigma=18, wob=2.5, full='=', also='s'),
    dict(kind='road', join=',=p', own=',p', bleed=True, margin=7, sigma=18, wob=3.0),
    dict(kind='pave', join='p,', own='p', bleed=False, margin=3, sigma=4, wob=0.6),
]
RIM = {
    'road': {'in': [[70, 48, 20, .35], [70, 48, 20, .15]], 'out': [[30, 50, 15, .35], [30, 50, 15, .15]]},
    'yard': {'in': [[120, 90, 50, .25]], 'out': [[30, 50, 15, .3]]},
    'pave': {'in': [[40, 36, 30, .55], [255, 255, 240, .12]], 'out': [[30, 50, 15, .35]]},
    'sand': {'in': [[150, 120, 70, .25]], 'out': [[30, 50, 15, .25]]},
    'field': {'in': [[60, 38, 20, .7], [60, 38, 20, .3]], 'out': [[30, 50, 15, .35]]},
    'paddy': {'in': [[110, 90, 60, 1], [140, 118, 80, 1], [110, 90, 60, .6]], 'out': [[30, 50, 15, .35]]},
    'water': {'in': [[235, 245, 255, .85], [190, 220, 245, .55], [120, 170, 220, .35], [0, 20, 60, .1]], 'out': [[210, 190, 140, 1], [196, 173, 116, 1], [170, 150, 100, 1], [60, 80, 40, .35]]},
}

def load_arr(p): return np.asarray(Image.open(p).convert('RGBA')).astype(np.float32) / 255

GROUND = {n: load_arr(f'{ROOT}/img/ground/{n}.png') for n in ['grass', 'road', 'pave', 'yard', 'sand', 'field', 'paddy', 'water']}
TILES = {}
def tile(name):
    if name not in TILES: TILES[name] = load_arr(f'{ROOT}/img/tile/{name}.png')
    return TILES[name]

def grass_small(name, k=.68, dark=.8):
    # 풀숲은 나무보다 확실히 작고 살짝 어둡게 (칸 아래 가운데 기준)
    key = name + '_s'
    if key not in TILES:
        a = tile(name); h, w = a.shape[:2]
        im = Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8), 'RGBA')
        nw, nh = int(w * k), int(h * k)
        im = im.resize((nw, nh), Image.NEAREST)
        out = Image.new('RGBA', (w, h)); out.paste(im, ((w - nw) // 2, h - nh - 2))
        b = np.asarray(out).astype(np.float32) / 255; b[..., :3] *= dark
        TILES[key] = b
    return TILES[key]

# ───────── 세계 좌표 잡음 (조각이 달라도 이어짐) ─────────
def _hash(ix, iy, seed):
    h = (ix.astype(np.int64) * 374761393 + iy.astype(np.int64) * 668265263 + seed * 2147483647) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((h ^ (h >> 16)) & 0xFFFF) / 65535.0 * 2 - 1

def value_noise(wx, wy, cell, seed):
    fx, fy = wx / cell, wy / cell
    ix, iy = np.floor(fx).astype(np.int64), np.floor(fy).astype(np.int64)
    tx, ty = fx - ix, fy - iy
    tx, ty = tx * tx * (3 - 2 * tx), ty * ty * (3 - 2 * ty)
    a, b = _hash(ix, iy, seed), _hash(ix + 1, iy, seed)
    c, d = _hash(ix, iy + 1, seed), _hash(ix + 1, iy + 1, seed)
    return (a + (b - a) * tx) + ((c + (d - c) * tx) - (a + (b - a) * tx)) * ty

class Map:
    def __init__(self, d):
        self.id = d['id']; self.w = d['w']; self.h = d['h']; self.g = d['g']
        self.shade = d['shade']; self.bdir = d.get('bdir', {})
    def inside(self, x, y): return 0 <= x < self.w and 0 <= y < self.h
    def ch(self, x, y):   # 맵 밖은 가장 가까운 가장자리 칸을 이어 씀 (출구 길이 끊기지 않게)
        return self.g[min(max(y, 0), self.h - 1)][min(max(x, 0), self.w - 1)]
    def kind_at(self, x, y): return KIND.get(self.g[y][x], 'grass') if self.inside(x, y) else 'grass'
    def is_c(self, ch, x, y): return self.inside(x, y) and self.g[y][x] == ch

def tex_region(name, wx0, wy0, n):
    t = GROUND[name]; th, tw = t.shape[:2]
    ys = (wy0 + np.arange(n)) % th; xs = (wx0 + np.arange(n)) % tw
    return t[ys][:, xs]

def up(a): return np.repeat(np.repeat(a, T, 0), T, 1)

def over(dst, src, alpha):
    """dst(RGB) 위에 src(RGB)를 alpha(H×W)로 덮기"""
    a = alpha[..., None]
    dst[..., :3] = dst[..., :3] * (1 - a) + src[..., :3] * a

def sprite_tile(mp, x, y):
    """칸 단위로 얹는 그림 (다리·꽃·긴풀·바위·울타리·동굴·돌담·성벽·절벽) — 없으면 None"""
    c = mp.g[y][x]; v = (x * 7 + y * 13) % 4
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
        return tile('bridge_v' if vert else 'bridge_h')
    if c == '*': return tile(f'flower_{v % 3}')
    if c == 'g': return grass_small(f'tallgrass_{v % 2}')
    if c == 'o': return tile(f'rock_{v % 2}')
    if c == 'F': return tile('fence')
    if c == 'C': return tile('cave')
    if c == 'D':
        b = lambda i, j: str(int(mp.is_c('D', x + i, y + j)))
        return tile(f'dwall_{b(0, -1)}{b(0, 1)}{b(-1, 0)}{b(1, 0)}')
    if c == 'W':
        def isW(i, j): return (j <= 0) if not mp.inside(x + i, y + j) else mp.g[y + j][x + i] == 'W'
        return tile(f'wall_{int(isW(0, 1))}{int(isW(0, -1))}{int(isW(-1, 0))}{int(isW(1, 0))}{(x + y) % 2}')
    if c == 'K':
        isK = lambda i, j: mp.inside(x + i, y + j) and mp.g[y + j][x + i] in 'KC'
        f1 = not isK(0, 1); f2 = isK(0, 1) and not isK(0, 2); face = f1 or f2; lip = face and not (f1 and isK(0, -1))
        return tile(f'cliff_{int(f1)}{int(f2)}{int(lip)}{int(isK(-1, 0))}{int(isK(1, 0))}{x % 3}')
    return None

SQ = np.ones((3, 3), bool)

def rings(M, n):
    """경계까지 체스판 거리: 안쪽 din, 바깥쪽 dout (1..n, 없으면 0)"""
    din = np.zeros(M.shape, np.uint8); dout = np.zeros(M.shape, np.uint8)
    cur = M
    for d in range(1, n + 1):
        nxt = ndimage.binary_erosion(cur, SQ, border_value=1)
        din[cur & ~nxt] = d; cur = nxt
    cur = M
    for d in range(1, n + 1):
        nxt = ndimage.binary_dilation(cur, SQ)
        dout[nxt & ~cur] = d; cur = nxt
    return din, dout

def bake_chunk(mp, cx, cy):
    tx0, ty0 = cx * CHUNK - PADT, cy * CHUNK - PADT
    n = CHUNK + PADT * 2
    wx0, wy0 = tx0 * T, ty0 * T
    chars = np.array([[mp.ch(tx0 + i, ty0 + j) for i in range(n)] for j in range(n)])
    inmap = np.array([[mp.inside(tx0 + i, ty0 + j) for i in range(n)] for j in range(n)])
    wy, wx = np.mgrid[wy0:wy0 + R, wx0:wx0 + R].astype(np.float64)
    # 바탕: 풀. 돌담 칸은 마당 쪽 절반만 마당 (담 바깥은 풀)
    img = tex_region('grass', wx0, wy0, R).copy()
    ym = np.zeros((R, R), np.float32); h = T // 2
    for j in range(n):
        for i in range(n):
            if chars[j, i] != 'D': continue
            x, y = tx0 + i, ty0 + j; c = ym[j * T:(j + 1) * T, i * T:(i + 1) * T]
            if mp.ch(x, y - 1) == 'y': c[:h] = 1
            if mp.ch(x, y + 1) == 'y': c[h:] = 1
            if mp.ch(x - 1, y) == 'y': c[:, :h] = 1
            if mp.ch(x + 1, y) == 'y': c[:, h:] = 1
    over(img, tex_region('yard', wx0, wy0, R), ym)
    grassy = up(np.isin(chars, list(GRASSY)))
    for L in LAYERS:
        k = L['kind']
        joint = np.isin(chars, list(L['join']))
        if not joint.any(): continue
        own = up(np.isin(chars, list(L['own'])))
        sig = L['sigma']
        G = ndimage.gaussian_filter(up(joint).astype(np.float32), sig, mode='nearest', truncate=4.5)
        t = NormalDist().cdf(L['margin'] / sig)
        slope = NormalDist().pdf(L['margin'] / sig) / sig       # 가장자리에서 1px 당 값 변화
        wob = (value_noise(wx, wy, 26, sum(map(ord, k)) * 7 + 1) * .7 + value_noise(wx, wy, 7, sum(map(ord, k)) * 13 + 5) * .3) * L['wob'] * slope
        allow = own | (grassy if L['bleed'] else False)
        if 'also' in L: allow = allow | up(np.isin(chars, list(L['also'])))
        M = ((G + wob) > t) & allow
        if 'full' in L: M |= up(np.isin(chars, list(L['full'])))
        tex = tex_region(k, wx0, wy0, R)
        over(img, tex, M.astype(np.float32))
        rc = RIM[k]
        din, dout = rings(M, max(len(rc['in']), len(rc['out'])))
        out_ok = (~M) & allow
        for lst, dd, ok in ((rc['in'], din, M), (rc['out'], dout, out_ok)):
            for d, c in enumerate(lst, 1):
                sel = (dd == d) & ok
                if sel.any():
                    a = np.zeros(sel.shape, np.float32); a[sel] = c[3]
                    over(img, np.broadcast_to(np.array(c[:3], np.float32) / 255, img.shape[:2] + (3,)), a)
    # 굴 바깥(빈 곳)은 어둡게
    vm = np.isin(chars, ['v'])
    if vm.any():
        Gv = ndimage.gaussian_filter(up(vm).astype(np.float32), 9, mode='nearest')
        over(img, np.broadcast_to(np.array([12, 9, 7], np.float32) / 255, img.shape[:2] + (3,)), np.clip((Gv - .25) * 2.2, 0, 1).astype(np.float32))
    # 칸 그림 얹기 + 그늘 (조각 안쪽만)
    o = PADT * T
    img = img[o:o + CHUNK * T, o:o + CHUNK * T].copy()
    for j in range(CHUNK):
        for i in range(CHUNK):
            x, y = cx * CHUNK + i, cy * CHUNK + j
            if not mp.inside(x, y):
                img[j * T:(j + 1) * T, i * T:(i + 1) * T, :3] = np.array([27, 42, 27]) / 255; continue
            sp = sprite_tile(mp, x, y)
            if sp is not None:
                cell = img[j * T:(j + 1) * T, i * T:(i + 1) * T]
                over(cell, sp, sp[..., 3])
    img[..., 3] = 1
    return Image.fromarray((np.clip(img, 0, 1) * 255 + .5).astype(np.uint8), 'RGBA').convert('RGB')

def bake(mid):
    mp = Map(json.load(open(f'{ROOT}/data/map_{mid}.json', encoding='utf8')))
    out = f'{ROOT}/ground/{mid}'; os.makedirs(out, exist_ok=True)
    for f in os.listdir(out):
        if f.endswith('.webp'): os.remove(os.path.join(out, f))
    cnt = 0
    for cy in range((mp.h + CHUNK - 1) // CHUNK):
        for cx in range((mp.w + CHUNK - 1) // CHUNK):
            bake_chunk(mp, cx, cy).save(f'{out}/{cx}_{cy}.webp', 'WEBP', lossless=True, method=4); cnt += 1
    print(mid, cnt, 'chunks')

if __name__ == '__main__':
    ids = sys.argv[1:] or [f[4:-5] for f in sorted(os.listdir(f'{ROOT}/data')) if f.startswith('map_')]
    for mid in ids: bake(mid)
