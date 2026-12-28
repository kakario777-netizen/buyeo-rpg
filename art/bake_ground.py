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
import cv2
cv2.setNumThreads(1)
from statistics import NormalDist

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'godot')
T, CHUNK = 48, 16
PADT = 4                       # 조각 둘레로 더 계산하는 칸 수 (번짐이 이어지도록)
R = (CHUNK + PADT * 2) * T

# 칸 글자 → 바닥 종류
KIND = {'y': 'yard', 'Y': 'yard', ',': 'road', '=': 'bridge', '~': 'water', 'p': 'pave', 'h': 'field', 'r': 'paddy', 's': 'sand'}
GRASSY = set('.*g')            # 길 모서리가 살짝 번져 들어가도 되는 풀밭 칸
# 그리는 순서와 종류별 설정
#   join: 같은 덩어리로 보는 칸 / own: 실제로 칠하는 칸 / bleed: 풀밭으로 번짐 허용
#   margin: 곧은 가장자리에서 칸 안쪽으로 물러나는 px / sigma: 둥근 정도 / wob: 울퉁불퉁한 정도(px)
LAYERS = [
    dict(kind='yard', join='yD,', own='y', bleed=True, margin=6, sigma=20, wob=4.0, meander=9),   # 집 마당: 둥글게 번지듯
    dict(kind='field', join='h', own='h', bleed=True, margin=4, sigma=14, wob=3.0, also='~s'),   # 갯벌: 바다·모래 밑까지 깔아 풀 띠가 안 끼게
    dict(kind='paddy', join='r', own='r', bleed=True, margin=7, sigma=14, wob=3.0),
    dict(kind='sand', join='s~=', own='s', bleed=True, margin=9, sigma=34, wob=3.0, meander=9, also='~=h'),
    dict(kind='water', join='~=', own='~=', bleed=True, margin=5, sigma=32, wob=3.0, meander=9, full='=', also='sh'),
    dict(kind='road', join=',=pY', own=',p', bleed=True, margin=7, sigma=22, wob=3.0, meander=10),
    dict(kind='yard', join='Y', own='Y', bleed=True, margin=6, sigma=14, wob=3.0),   # 넓은 흙마당(장터·궁 앞): 길 끝을 덮으며 둥글게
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

def seamless(a, b=64):
    # 가장자리 b px를 반 바퀴 돌린 자기 그림과 섞어 이음선이 안 보이게
    for ax in (0, 1):
        n = a.shape[ax]; r = np.roll(a, n // 2, ax); i = np.arange(n); d = np.minimum(i, n - 1 - i)
        w = np.clip(1 - d / b, 0, 1); w = w * w * (3 - 2 * w); sh = [1, 1, 1]; sh[ax] = n
        a = a * (1 - w.reshape(sh)) + r * w.reshape(sh)
    return a.astype(np.float32)

GROUND = {n: load_arr(f'{ROOT}/img/ground/{n}.png') for n in ['grass', 'road', 'pave', 'yard', 'sand', 'field', 'paddy', 'water', 'cavefloor', 'cavewall']}
for _n in ('field', 'cavefloor', 'grass', 'road', 'yard', 'sand', 'water'): GROUND[_n] = seamless(GROUND[_n])
for _n in ('pond', 'tombfloor', 'tombwall'):
    if os.path.exists(f'{ROOT}/img/ground/{_n}.png'): GROUND[_n] = load_arr(f'{ROOT}/img/ground/{_n}.png')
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
    # wx, wy 는 격자(meshgrid)이므로 줄 단위로만 계산
    fx, fy = wx[0] / cell, wy[:, 0] / cell
    ix, iy = np.floor(fx).astype(np.int64), np.floor(fy).astype(np.int64)
    tx, ty = fx - ix, fy - iy
    tx, ty = (tx * tx * (3 - 2 * tx)).astype(np.float32), (ty * ty * (3 - 2 * ty)).astype(np.float32)[:, None]
    ux, uy = np.arange(ix[0], ix[-1] + 2), np.arange(iy[0], iy[-1] + 2)
    H = _hash(ux[None, :], uy[:, None], seed).astype(np.float32)
    jx, jy = ix - ix[0], iy - iy[0]
    row = H[:, jx] * (1 - tx) + H[:, jx + 1] * tx
    return row[jy] * (1 - ty) + row[jy + 1] * ty

class Map:
    def __init__(self, d):
        self.id = d['id']; self.w = d['w']; self.h = d['h']; self.g = d['g']
        self.shade = d['shade']; self.bdir = d.get('bdir', {}); self.dark = d.get('fx') == 'dark'
        self.has_mud = any('h' in r for r in self.g); self.tomb = d['id'].startswith('tomb')
        self.roads = d.get('roads')
        self._fresh(); self.ov = self._overlays(); self.ov.sort(key=lambda o: o[3])
    def _fresh(self):
        """민물 칸: 지도 끝에 안 닿는 연못 + 백마강. (바다 그림의 파도·물거품을 안 씀)"""
        self.fresh = np.zeros((self.h, self.w), bool); self.pond = np.zeros((self.h, self.w), bool)
        wm = np.array([[c in '~=' for c in r] for r in self.g]); lb, n = ndimage.label(wm)
        for i in range(1, n + 1):
            m = lb == i
            if not (m[0].any() or m[-1].any() or m[:, 0].any() or m[:, -1].any()): self.fresh |= m; self.pond |= m
        if self.id in ('baekma', 'geumgang'): self.fresh |= wm
        if self.id == 'sabi':
            xx = np.arange(self.w)[None, :]; yy = np.arange(self.h)[:, None]; self.fresh |= wm & (yy >= 60) & (xx >= 12)
        if self.dark: self.fresh |= wm
    def _overlays(self):
        """(왼쪽 px, 위 px, 그림, 아래끝 px) — 칸에 안 묶이는 그림: 들꽃·풀숲(자리·크기 흩뜨림), 다리·선착장·염전"""
        out = []
        for y in range(self.h):
            for x in range(self.w):
                c = self.g[y][x]
                if c not in '*g': continue
                h = [(_hash(np.array(x), np.array(y), 500 + i) + 1) / 2 for i in range(5)]
                if h[0] < .28: continue
                v = int(h[1] * 5.99)
                a = tile(f'flower_{v % 3}') if c == '*' else grass_small(f'tallgrass_{v % 2}', k=(.5, .6, .72)[int(h[2] * 2.99)])
                if v % 2: a = a[:, ::-1]
                px = int(x * T + (h[3] - .5) * 40); py = int(y * T + (h[4] - .5) * 40)
                # 옮긴 자리가 길·마당·물에 걸치면 제자리로
                for dx, dy in ((10, 40), (38, 40), (10, 14), (38, 14)):
                    if self.kind_at((px + dx) // T, (py + dy) // T) != 'grass': px = x * T; py = y * T; break
                out.append((px, py, a, py + T))
        for f in ('bridge', 'pier', 'saltpan', 'hole'):
            p = f'{ROOT}/img/ground/o_{f}.png'
            if os.path.exists(p): getattr(self, '_' + f)(out, Image.open(p).convert('RGBA'))
        return out
    def _hole(self, out, im):
        for y in range(self.h):
            for x in range(self.w):
                if self.g[y][x] == 'O': self._put(out, im, x * T + T // 2 - im.width // 2, y * T + T // 2 + 24 - im.height, 1)
    def _put(self, out, im, px, py, z=0): out.append((int(px), int(py), np.asarray(im).astype(np.float32) / 255, z))
    def _comps(self, ch):
        lb, n = ndimage.label(np.array([[c == ch for c in r] for r in self.g]))
        return [(s[1].start, s[0].start, s[1].stop, s[0].stop) for s in ndimage.find_objects(lb)]
    def _bridge(self, out, im):
        for x0, y0, x1, y1 in self._comps('='):
            if x1 - x0 > y1 - y0: continue
            # 세로 다리: 그림을 위아래로 이어 붙임 (양 끝은 땅에 조금 걸침)
            top, bot = y0 * T - 14, y1 * T + 14; cx = (x0 + x1) * T // 2; y = top
            while y < bot:
                hh = min(im.height, bot - y); self._put(out, im.crop((0, 0, im.width, hh)), cx - im.width // 2, y, -2); y += im.height
    def _pier(self, out, im):
        for x0, y0, x1, y1 in self._comps('='):
            if x1 - x0 <= y1 - y0: continue
            w = (x1 - x0) * T + 20; c = im.crop((0, 0, min(w, im.width), im.height))
            if w > im.width:   # 길면 가운데를 한 번 더 이음
                c = Image.new('RGBA', (w, im.height)); c.paste(im, (0, 0)); r = im.crop((im.width // 2, 0, im.width, im.height)); x = im.width
                while x < w: c.paste(r, (x, 0)); x += r.width
            self._put(out, c, x0 * T - 10, y0 * T + PIER_DY, -2)
    def _saltpan(self, out, im):
        if self.id != 'getbeol': return
        lb, n = ndimage.label(np.array([[c == 's' and x > 45 for x, c in enumerate(r)] for r in self.g]))
        for s in ndimage.find_objects(lb):
            for y in range(s[0].start * T, s[0].stop * T, im.height):
                for x in range(s[1].start * T, s[1].stop * T, im.width):
                    k = ((x - s[1].start * T) // im.width + (y - s[0].start * T) // im.height * 2 + s[0].start) % 4   # 물 찬 칸·말라 가는 칸·소금 앉은 칸을 섞음
                    self._put(out, Image.open(f'{ROOT}/img/ground/o_saltpan{("", "2", "3", "2")[k]}.png').convert('RGBA'), x, y, -3)
    def inside(self, x, y): return 0 <= x < self.w and 0 <= y < self.h
    def ch(self, x, y):   # 맵 밖은 가장 가까운 가장자리 칸을 이어 씀 (출구 길이 끊기지 않게)
        return self.g[min(max(y, 0), self.h - 1)][min(max(x, 0), self.w - 1)]
    def kind_at(self, x, y): return KIND.get(self.g[y][x], 'grass') if self.inside(x, y) else 'grass'
    def is_c(self, ch, x, y): return self.inside(x, y) and self.g[y][x] == ch

def tex_region(name, wx0, wy0, n):
    t = GROUND[name]; th, tw = t.shape[:2]
    ys = (wy0 + np.arange(n)) % th; xs = (wx0 + np.arange(n)) % tw
    return t[ys][:, xs]

PIER_DY = -20
def tex_mix(name, wx0, wy0, n, m):
    # 같은 무늬가 384px마다 줄지어 보이지 않게 엇갈린 자리의 같은 그림을 얼룩으로 섞음
    a = tex_region(name, wx0, wy0, n)
    b = tex_region(name, wx0 + 173, wy0 + 229, n)
    return a * (1 - m[..., None]) + b * m[..., None]

def blur(a, sig):
    # 넓은 번짐은 1/4 크기에서 (결과는 같고 훨씬 빠름)
    b = cv2.resize(a.astype(np.float32), None, fx=.25, fy=.25, interpolation=cv2.INTER_AREA)
    b = cv2.GaussianBlur(b, (0, 0), sig / 4, borderType=cv2.BORDER_REPLICATE)
    return cv2.resize(b, (a.shape[1], a.shape[0]), interpolation=cv2.INTER_CUBIC)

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
        return None if os.path.exists(f'{ROOT}/img/ground/o_bridge.png') else tile('bridge_v' if vert else 'bridge_h')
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

def smax(a, b, k):   # 두 모양을 물 흐르듯 이어 붙임(갈림길 안쪽이 둥글게)
    h = np.maximum(k - np.abs(a - b), 0) / k
    return np.maximum(a, b) + h * h * k / 4

def dirt(mp, img, chars, wx, wy, wx0, wy0, mix):
    """길+마당을 한 덩어리 흙으로: 곡선 길과 마당이 이음매 없이 이어짐. 길 모양 알파를 돌려줌"""
    F = np.full((R, R), -400., np.float32); near = np.full((R, R), 400., np.float32); wid = np.zeros((R, R), np.float32)
    vary = value_noise(wx, wy, 170, 201) * 2.5 + value_noise(wx, wy, 60, 202) * 2.5
    for w, p in mp.roads:
        q = np.asarray(p) * T - (wx0, wy0); pad = w * T + 60
        if q[:, 0].max() < -pad or q[:, 1].max() < -pad or q[:, 0].min() > R + pad or q[:, 1].min() > R + pad: continue
        c = np.full((R + 200, R + 200), 255, np.uint8); cv2.polylines(c, [np.round((q + 100) * 16).astype(np.int32)], False, 0, 1, cv2.LINE_8, 4)
        ds = cv2.distanceTransform(c, cv2.DIST_L2, 5)[100:-100, 100:-100]
        F = smax(F, w * T / 2 + vary * min(1, w / 2) - ds, 64); s = ds < near; near[s] = ds[s]; wid[s] = w * T
    ymask = np.isin(chars, ['y', 'Y', 'D']); Y = np.full((R, R), -400., np.float32)
    if ymask.any():
        g = blur(up(ymask), 32); M = g + (value_noise(wx, wy, 120, 211) * .16 + value_noise(wx, wy, 40, 212) * .05) > .5
        Y = cv2.distanceTransform(M.astype(np.uint8), cv2.DIST_L2, 5) - cv2.distanceTransform((~M).astype(np.uint8), cv2.DIST_L2, 5)
    d = smax(F, Y, 46) + value_noise(wx, wy, 16, 203) * 3.5 + value_noise(wx, wy, 6, 204) * 2.2 + value_noise(wx, wy, 3, 205) * 1.6
    d = d.astype(np.float32); A = np.clip(.5 + d / 3.5, 0, 1)
    # 밟혀 드문드문 드러난 흙: 가장자리 바깥 풀밭에 얼룩으로
    patch = np.clip((value_noise(wx, wy, 13, 206) * .6 + value_noise(wx, wy, 5, 207) * .4 + .12 + d / 26) * 5, 0, 1) * (d < 0)
    yw = np.clip((Y - F * .0 + 6) / 40, 0, 1).astype(np.float32); yw = yw * yw * (3 - 2 * yw)
    tex = tex_mix('road', wx0, wy0, R, mix) * (1 - yw[..., None]) + tex_mix('yard', wx0, wy0, R, mix) * yw[..., None]
    over(img, tex * .93, (patch * .6).astype(np.float32)); over(img, tex, A.astype(np.float32))
    dk = np.broadcast_to(np.array([74, 52, 26], np.float32) / 255, img.shape[:2] + (3,))
    over(img, dk, (np.clip(1 - d / 11, 0, 1) * A * .20).astype(np.float32))            # 가장자리로 갈수록 살짝 진하게
    rut = np.exp(-((near - wid * .24) / 5.5) ** 2) * (wid > 80) * np.clip((F - 8) / 10, 0, 1) * (1 - yw) * np.clip(.65 + value_noise(wx, wy, 70, 208), 0, 1)
    over(img, dk, (rut * A * .17).astype(np.float32))                                      # 큰길 수레바퀴 자국 두 줄
    mid = np.exp(-(near / (wid * .10 + 1)) ** 2) * (wid > 80) * (1 - yw) * A
    img[..., :3] *= (1 + .07 * mid)[..., None]
    return (np.clip(.5 + F / 3.5, 0, 1)).astype(np.float32)

def bake_chunk(mp, cx, cy):
    tx0, ty0 = cx * CHUNK - PADT, cy * CHUNK - PADT
    n = CHUNK + PADT * 2
    wx0, wy0 = tx0 * T, ty0 * T
    chars = np.array([[mp.ch(tx0 + i, ty0 + j) for i in range(n)] for j in range(n)])
    inmap = np.array([[mp.inside(tx0 + i, ty0 + j) for i in range(n)] for j in range(n)])
    wy, wx = np.mgrid[wy0:wy0 + R, wx0:wx0 + R].astype(np.float64)
    # 바탕: 풀. 돌담 칸은 마당 쪽 절반만 마당 (담 바깥은 풀)
    base = ('tombfloor' if mp.tomb and 'tombfloor' in GROUND else 'cavefloor') if mp.dark else 'grass'
    img = tex_region(base, wx0, wy0, R).copy()
    # 같은 무늬가 384px마다 줄지어 보이지 않게: 엇갈린 위치의 같은 그림을 큰 얼룩으로 섞고, 밝기·색을 넓게 흔듦
    mix = np.clip(value_noise(wx, wy, 150, 31) * 1.6 + .5, 0, 1).astype(np.float32)
    if base != 'tombfloor': over(img, tex_region(base, wx0 + 173, wy0 + 229, R), mix)
    lum = (value_noise(wx, wy, 210, 41) * .06 + value_noise(wx, wy, 60, 42) * .03).astype(np.float32)
    img[..., :3] *= (1 + lum)[..., None]
    if not mp.dark: img[..., 0] *= (1 + value_noise(wx, wy, 260, 43) * .05).astype(np.float32)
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
    # 갯벌 지도: 바다·갯벌·모래 사이 틈에 풀이 비치지 않게 밑바탕을 먼저 깔아 둠 (각 층이 가장자리에서 물러나도 아래는 갯벌/모래)
    if mp.has_mud:
        hm = np.isin(chars, ['h']); wm = np.isin(chars, ['~']); sm = np.isin(chars, ['s'])
        near_h = ndimage.binary_dilation(hm, SQ, iterations=2)
        nz = (value_noise(wx, wy, 23, 91) * .07 + value_noise(wx, wy, 7, 92) * .03).astype(np.float32)
        for msk, nm in ((hm | (wm & near_h) | (sm & ndimage.binary_dilation(hm, SQ)), 'field'),):
            m = blur(up(msk), 14) + nz
            over(img, tex_region(nm, wx0, wy0, R), np.clip((m - .45) / .1, 0, 1).astype(np.float32))
    fr = np.array([[mp.fresh[min(max(ty0 + j, 0), mp.h - 1), min(max(tx0 + i, 0), mp.w - 1)] for i in range(n)] for j in range(n)])
    pw = None
    grassy = up(np.isin(chars, list(GRASSY))) & (not mp.dark)
    AR = None
    if mp.roads is not None: AR = dirt(mp, img, chars, wx, wy, wx0, wy0, mix)
    for L in LAYERS:
        k = L['kind']
        if mp.roads is not None and k in ('yard', 'road'): continue   # 곡선 길 맵은 dirt()가 한 번에 그림
        if mp.tomb: continue   # 무덤은 바닥 벽돌이 바탕
        joint = np.isin(chars, list(L['join']))
        if not joint.any(): continue
        own = up(np.isin(chars, list(L['own'])))
        sig = L['sigma']
        mg = L['margin']
        if k == 'water' and mp.dark: sig, mg = 24, 0   # 굴 웅덩이는 한 칸짜리도 남게
        G = blur(up(joint), sig)
        t = NormalDist().cdf(mg / sig) if not (k == 'water' and mp.dark) else .27
        slope = NormalDist().pdf(mg / sig) / sig       # 가장자리에서 1px 당 값 변화
        sd = sum(map(ord, k))
        wob = (value_noise(wx, wy, 26, sd * 7 + 1) * .7 + value_noise(wx, wy, 7, sd * 13 + 5) * .3) * L['wob'] * slope
        allow = own | (grassy if L['bleed'] else False)
        if 'also' in L: allow = allow | up(np.isin(chars, list(L['also'])))
        if k == 'water' and mp.dark: allow = allow | up(np.isin(chars, ['c']))
        if k == 'road': allow = allow | up(np.isin(chars, ['Y', 'y']) & ndimage.binary_dilation(np.isin(chars, [',']), SQ))   # 길 끝이 마당 밑까지 들어가 풀 띠가 안 낌
        if k == 'water' and fr.any():   # 연못: 네모난 칸 모양이 안 보이게 더 둥글고 구불구불하게
            pw = np.clip(blur(up(fr), 40) / np.maximum(blur(up(joint), 40), 1e-3), 0, 1)
            if mp.id == 'sabi': pw = np.where(wy > 60 * T, (lambda q: q * q * (3 - 2 * q))(np.clip((wx / T - 10 + value_noise(wx, wy, 150, 71) * 2) / 30, 0, 1)), pw).astype(np.float32)   # 바다에서 강으로 천천히
        # 경계까지 거리(px, 안쪽 +). 칼로 자른 선 대신: 잘게 들쭉날쭉(풀잎·흙알갱이) + 몇 px 폭으로 섞음
        Aal = ndimage.gaussian_filter(allow.astype(np.float32), 3)
        M0 = ((G + wob - t) > 0) & (Aal > .5)
        d = (cv2.distanceTransform(M0.astype(np.uint8), cv2.DIST_L2, 5) - cv2.distanceTransform((~M0).astype(np.uint8), cv2.DIST_L2, 5)).astype(np.float32)
        rag = value_noise(wx, wy, 3, sd * 17 + 3) * .65 + value_noise(wx, wy, 8, sd * 19 + 4) * .35
        d = d + rag * L.get('rag', 2.5) + value_noise(wx, wy, 110, sd * 23 + 6) * L.get('meander', 0)   # 길 폭이 자로 잰 듯 일정하지 않게
        A = np.clip(.5 + d / L.get('feather', 2.5), 0, 1).astype(np.float32)
        A *= np.clip((Aal - .2) / .5, 0, 1)
        if k == 'sand' and AR is not None: A = A * (1 - .8 * AR)   # 모래밭을 지나는 길은 비쳐 보이게
        if 'full' in L: A = np.maximum(A, up(np.isin(chars, list(L['full']))).astype(np.float32))
        tex = tex_mix(k, wx0, wy0, R, mix) if k in ('field', 'sand', 'yard', 'road') else (tex_region('tombfloor', wx0, wy0, R) if k == 'pave' and mp.tomb and 'tombfloor' in GROUND else tex_region(k, wx0, wy0, R))
        if pw is not None and k == 'water' and 'pond' in GROUND:
            tex = tex * (1 - pw[..., None]) + tex_mix('pond', wx0, wy0, R, mix) * pw[..., None]
        over(img, tex, A)
        M = A > .5
        rc = RIM[k]
        if mp.has_mud and k in ('sand', 'field'): rc = {'in': rc['in'], 'out': [[70, 54, 34, .3]]}
        if mp.tomb and k == 'pave': continue
        if k == 'water' and mp.dark:   # 굴 속 물웅덩이: 모래·거품 테두리 대신 젖은 바위, 물은 어둡게
            rc = {'in': [[150, 170, 165, .35], [90, 120, 120, .25]], 'out': []}
            dep = np.clip(d / 26, 0, 1)[..., None]; wet = np.clip(1 + d / 12, 0, 1)[..., None] * (1 - A[..., None])
            img[..., :3] = np.where(M[..., None], img[..., :3] * (np.array([.62, .54, .56], np.float32) - .26 * dep), img[..., :3] * (1 - .38 * wet))
        if k == 'water':   # 물가는 물거품·젖은 모래 띠를 그대로(조금 흐리게)
            din, dout = rings(M, max(len(rc['in']), len(rc['out'])))
            out_ok = (~M) & allow
            if pw is not None and not mp.dark:   # 민물: 물거품 대신 젖은 흙 물가 + 안쪽은 얕은 물에서 깊은 물로
                bank = np.clip(1 + d / 9, 0, 1) * (1 - A) * pw * out_ok
                over(img, np.broadcast_to(np.array([92, 74, 46], np.float32) / 255, img.shape[:2] + (3,)), (bank * .75).astype(np.float32))
                shal = np.clip(1 - d / 22, 0, 1) * A * pw
                over(img, np.broadcast_to(np.array([128, 140, 96], np.float32) / 255, img.shape[:2] + (3,)), (shal * .38).astype(np.float32))
                lipd = ((d > 0) & (d <= 2)) * A * pw
                over(img, np.broadcast_to(np.array([56, 60, 40], np.float32) / 255, img.shape[:2] + (3,)), (lipd * .45).astype(np.float32))
            for lst, dd, ok in ((rc['in'], din, M), (rc['out'], dout, out_ok)):
                for dn, c in enumerate(lst, 1):
                    sel = (dd == dn) & ok
                    if sel.any():
                        a = np.zeros(sel.shape, np.float32); a[sel] = c[3]
                        a = ndimage.gaussian_filter(a, .7)
                        if pw is not None and not mp.dark: a = a * (1 - pw)
                        over(img, np.broadcast_to(np.array(c[:3], np.float32) / 255, img.shape[:2] + (3,)), a)
        elif k == 'pave':  # 박석: 잘린 돌 대신 가장자리에 긴 테두리돌(밝은 띠)과 그 안쪽 줄눈
            curb = ((d > 0) & (d <= 7)).astype(np.float32) * A
            over(img, np.clip(img[..., :3] * 1.18 + .03, 0, 1), curb * .85)
            gap = ((d > 7) & (d <= 8.5)).astype(np.float32) * A
            over(img, np.broadcast_to(np.array([.16, .14, .11], np.float32), img.shape[:2] + (3,)), gap * .3)
            edge = ((d > -1.5) & (d <= .5)).astype(np.float32)
            over(img, np.broadcast_to(np.array([.2, .18, .12], np.float32), img.shape[:2] + (3,)), edge * .35)
        else:              # 선 대신 부드러운 띠: 안쪽은 가장자리로 갈수록 살짝 진하게, 바깥 풀은 밟힌 듯 살짝 어둡게
            ci = np.array(rc['in'][0][:3], np.float32) / 255
            band_in = np.clip(1 - d / 7, 0, 1) * A * rc['in'][0][3] * .7
            over(img, np.broadcast_to(ci, img.shape[:2] + (3,)), band_in.astype(np.float32))
            co = np.array(rc['out'][0][:3], np.float32) / 255
            band_out = np.clip(1 + d / 6, 0, 1) * (1 - A) * np.clip((Aal - .2) / .5, 0, 1) * rc['out'][0][3] * .55
            over(img, np.broadcast_to(co, img.shape[:2] + (3,)), band_out.astype(np.float32))
            if k == 'paddy':   # 논둑: 둘레와 안쪽 칸막이(6칸×4칸)를 흙 둑으로
                gx = np.abs((wx + value_noise(wx, wy, 40, 61) * 4) % (6 * T) - 3 * T); gy = np.abs((wy + value_noise(wx, wy, 40, 62) * 4) % (4 * T) - 2 * T)
                e = np.minimum(np.abs(d - 7), np.where(d > 7, np.minimum(gx, gy), 999)) + value_noise(wx, wy, 5, 63) * 1.2
                bank = np.clip((8 - e) / 1.5, 0, 1) * A
                bt = tex_mix('yard', wx0, wy0, R, mix)[..., :3] * .86
                over(img, bt, bank.astype(np.float32))
                side = np.clip((8.5 - np.abs(e - 8)) / 8.5, 0, 1) * (np.abs(e - 8) < 1.8) * A
                over(img, np.broadcast_to(np.array([64, 48, 28], np.float32) / 255, img.shape[:2] + (3,)), (side * .6).astype(np.float32))
    # 굴 벽: 위는 어두운 바위, 바닥과 맞닿은 아래쪽 칸은 바위 벽면(위 테두리 밝게, 발치 그늘)
    vm = np.isin(chars, ['v'])
    if vm.any():
        wn = value_noise(wx, wy, 19, 77) * .10 + value_noise(wx, wy, 6, 78) * .04
        Vs = blur(up(vm), 16) + wn
        wall = Vs > .5
        # 아래쪽 바닥까지 거리 → 벽면(FH px)
        FH = 58
        dist = np.full((R, R), 999, np.int32); run = np.full(R, 999, np.int32)
        for y in range(R - 1, -1, -1):
            run = np.where(wall[y], np.minimum(run + 1, 999), 0); dist[y] = run
        F = wall & (dist <= FH)
        wt = GROUND['tombwall' if mp.tomb and 'tombwall' in GROUND else 'cavewall']; th, tw = wt.shape[:2]
        ry = np.clip(((FH - dist) * (th - 1) / FH).astype(int), 0, th - 1)
        rx = (wx.astype(int)) % tw
        facetex = wt[ry, rx][..., :3]
        # 벽 윗면: 반복 격자가 비치지 않게 굴 바닥 무늬 두 장을 엇갈려 섞고 어둡게 + 넓은 얼룩
        t1 = tex_region('cavefloor', wx0 + 97, wy0 + 151, R)[..., :3]; t2 = tex_region('cavefloor', wx0 + 211, wy0 + 37, R)[..., :3]
        mx = np.clip(value_noise(wx, wy, 70, 79) + .5, 0, 1)[..., None]
        top = (t1 * (1 - mx) + t2 * mx) * (.30 + value_noise(wx, wy, 45, 80)[..., None] * .06)
        over(img, top, wall.astype(np.float32))
        k = np.clip(1 - dist / FH, 0, 1)[..., None]          # 아래로 갈수록 밝게, 맨 아래는 살짝 어둡게
        shade = .45 + .5 * k - .25 * (dist < 5)[..., None]
        over(img, facetex * shade, F.astype(np.float32))
        lipm = wall & (dist > FH) & (dist <= FH + 3)
        over(img, np.broadcast_to(np.array([120, 116, 108], np.float32) / 255, img.shape[:2] + (3,)), (lipm * .6).astype(np.float32))
        # 아래쪽 벽: 바닥과 맞닿은 윗모서리에 바위 턱(밝은 띠 → 어두운 윗면)
        under = np.full((R, R), 999, np.int32); run = np.full(R, 999, np.int32)
        for y in range(R):
            run = np.where(wall[y], np.minimum(run + 1, 999), 0); under[y] = run
        jag = value_noise(wx, wy, 9, 81) * 5 + value_noise(wx, wy, 4, 82) * 2.5
        rimk = np.clip((36 + jag - under) / 22, 0, 1) * wall * (under < 60) * (dist > FH)
        over(img, t1 * 1.12, (rimk * .95).astype(np.float32))
        hl = wall & (under >= 1) & (under <= 3) & (dist > FH)
        over(img, np.broadcast_to(np.array([150, 144, 132], np.float32) / 255, img.shape[:2] + (3,)), (hl * .55).astype(np.float32))
        ao = ndimage.gaussian_filter(wall.astype(np.float32), 9) * (~wall)
        over(img, np.zeros(img.shape[:2] + (3,), np.float32), np.clip(ao * 1.6, 0, .75).astype(np.float32))
    # 아래층 구멍 (O): 둥근 구덩이 + 사다리
    om = [] if os.path.exists(f'{ROOT}/img/ground/o_hole.png') else np.argwhere(chars == 'O')
    for (j, i) in om:
        cy_, cx_ = j * T + T * .55, i * T + T * .5
        yy, xx = np.mgrid[0:R, 0:R]
        d = ((xx - cx_) / 34) ** 2 + ((yy - cy_) / 21) ** 2
        rim = (d < 1.35) & (d >= 1.0); pit = d < 1.0
        over(img, np.broadcast_to(np.array([70, 64, 56], np.float32) / 255, img.shape[:2] + (3,)), rim.astype(np.float32) * .9)
        dep = np.clip(1 - d, 0, 1)
        over(img, np.broadcast_to(np.array([6, 5, 4], np.float32) / 255, img.shape[:2] + (3,)), (pit * (.75 + .25 * dep)).astype(np.float32))
        for rx in (cx_ - 7, cx_ + 7):    # 사다리 기둥
            m_ = (np.abs(xx - rx) < 1.6) & (yy > cy_ - 20) & (yy < cy_ + 8)
            over(img, np.broadcast_to(np.array([120, 84, 46], np.float32) / 255, img.shape[:2] + (3,)), m_.astype(np.float32))
        for ry in range(int(cy_ - 16), int(cy_ + 8), 6):
            m_ = (np.abs(yy - ry) < 1.2) & (xx > cx_ - 7) & (xx < cx_ + 7)
            over(img, np.broadcast_to(np.array([140, 100, 58], np.float32) / 255, img.shape[:2] + (3,)), (m_ * (1 - (ry - cy_ + 16) / 30)).astype(np.float32))
    for px, py, a, z in mp.ov:
        x0, y0 = px - wx0, py - wy0; x1, y1 = x0 + a.shape[1], y0 + a.shape[0]
        cx0, cy0, cx1, cy1 = max(0, x0), max(0, y0), min(R, x1), min(R, y1)
        if cx0 >= cx1 or cy0 >= cy1: continue
        s = a[cy0 - y0:cy1 - y0, cx0 - x0:cx1 - x0]; over(img[cy0:cy1, cx0:cx1], s, s[..., 3])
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
    cnt = 0; mini = Image.new('RGB', (mp.w * 4, mp.h * 4))   # 작은 지도용: 진짜 바닥을 한 칸 4px로 줄인 것
    for cy in range((mp.h + CHUNK - 1) // CHUNK):
        for cx in range((mp.w + CHUNK - 1) // CHUNK):
            im = bake_chunk(mp, cx, cy); im.save(f'{out}/{cx}_{cy}.webp', 'WEBP', lossless=True, method=4); cnt += 1
            if mp.roads is not None: mini.paste(im.convert('RGB').resize((CHUNK * 4, CHUNK * 4), Image.BOX), (cx * CHUNK * 4, cy * CHUNK * 4))
    if mp.roads is not None: mini.save(f'{out}/mini.webp', 'WEBP', lossless=True)
    print(mid, cnt, 'chunks')

if __name__ == '__main__':
    ids = sys.argv[1:] or [f[4:-5] for f in sorted(os.listdir(f'{ROOT}/data')) if f.startswith('map_')]
    from multiprocessing import Pool
    with Pool(2) as pl: pl.map(bake, ids, 1)
