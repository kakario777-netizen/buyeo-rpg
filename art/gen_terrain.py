"""부여전기 지면 텍스처 + 지형 타일 생성기

실행: python3 art/gen_terrain.py   (저장소 어디서 실행해도 됨)
출력: godot/img/ground/*.png (384x384, 이음매 없음), godot/img/tile/*.png (48x48)

이음매 설계:
- 지면 텍스처는 모두 주기 384 잡음 + 손으로 찍는 디테일은 384로 감싸서(모듈로) 그림.
- 성벽은 가로 96px 주기의 '월드 띠'를 그린 뒤 p 로 48px씩 잘라냄. 게임에서 p=(x+y)%2 이므로
  가로로 이어지는 성벽은 p0,p1,p0... 순서 → 이음매 없음.
- 절벽은 가로 144px 주기 월드(위 48줄=f2 윗단, 아래 48줄=f1 아랫단)를 v 로 잘라냄. v=x%3 이면 이음매 없음.
- 돌담은 48px 주기 보로노이 돌 → 이웃 타일과 이어짐.
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *

T = 48
GP = 384  # 지면 텍스처 크기/주기


# ───────────────────────── 공용 도구 ─────────────────────────
def pal(cols):
    return np.array([hexc(c)[:3] for c in cols], np.uint8)


def lv(level, cols):
    """실수 명암 단계 → 팔레트 색 (픽셀아트 양자화)"""
    P = pal(cols) if not isinstance(cols, np.ndarray) else cols
    i = np.clip(np.round(level).astype(int), 0, len(P) - 1)
    return P[i]


def z(n):
    return (n - n.mean()) / (n.std() + 1e-9)


def pnoise(w, h, cx, cy, seed, px=None, py=None):
    """가로/세로 셀 크기·주기를 따로 줄 수 있는 값 잡음 (px%cx==0, py%cy==0 이면 이음매 없음)"""
    px = px or w; py = py or h
    rng = np.random.default_rng(seed)
    gx, gy = max(1, px // cx), max(1, py // cy)
    g = rng.random((gy, gx))
    ys, xs = np.mgrid[0:h, 0:w].astype(float)
    fx, fy = xs / cx, ys / cy
    i = np.floor(fx).astype(int); j = np.floor(fy).astype(int)
    u = fx - i; v = fy - j
    u = u * u * (3 - 2 * u); v = v * v * (3 - 2 * v)
    i0, i1, j0, j1 = i % gx, (i + 1) % gx, j % gy, (j + 1) % gy
    return g[j0, i0] * (1 - u) * (1 - v) + g[j0, i1] * u * (1 - v) + g[j1, i0] * (1 - u) * v + g[j1, i1] * u * v


def pfbm(w, h, cells, seed, px=None, py=None, gain=.55):
    tot, s, amp = 0, 0, 1
    for k, c in enumerate(cells):
        cx, cy = (c, c) if np.isscalar(c) else c
        tot = tot + pnoise(w, h, cx, cy, seed + k * 31, px, py) * amp; s += amp; amp *= gain
    return tot / s


def wput(img, x, y, col):
    """감싸서 찍기 (이음매 없는 텍스처용)"""
    h, w = img.shape[:2]
    img[int(y) % h, int(x) % w] = col[:3] if len(col) > 3 else col


def cput(img, x, y, col):
    """잘라서 찍기 (타일용, 범위 밖 무시)"""
    h, w = img.shape[:2]
    x, y = int(x), int(y)
    if 0 <= x < w and 0 <= y < h: img[y, x] = col[:3] if len(col) > 3 else col


def H(c):
    return np.array(hexc(c)[:3], np.uint8)


def opaque(rgb):
    a = np.zeros(rgb.shape[:2] + (4,), np.uint8); a[..., :3] = rgb; a[..., 3] = 255
    return from_array(a)


def save_rgb(rgb, rel):
    return opaque(rgb).save(rel)


def voronoi(w, h, pts, ax=1.0, ay=1.0, px=None, py=None):
    """주기 보로노이: 각 픽셀의 가장 가까운 점 번호. px/py 주어지면 그 방향으로 감쌈."""
    ys, xs = np.mgrid[0:h, 0:w].astype(float)
    best = np.full((h, w), 1e18); bid = np.zeros((h, w), int)
    for k, (x0, y0) in enumerate(pts):
        dx = np.abs(xs + .5 - x0); dy = np.abs(ys + .5 - y0)
        if px: dx = np.minimum(dx % px, px - dx % px)
        if py: dy = np.minimum(dy % py, py - dy % py)
        d = (dx * ax) ** 2 + (dy * ay) ** 2
        m = d < best; best[m] = d[m]; bid[m] = k
    return bid


def edges(bid, wrapx=False, wrapy=False):
    """같은 셀 경계 판정: (위가 다름, 아래가 다름, 왼쪽 다름, 오른쪽 다름)"""
    def sh(a, dy, dx):
        r = np.roll(a, (dy, dx), (0, 1))
        return r
    up = bid != sh(bid, 1, 0); dn = bid != sh(bid, -1, 0)
    lf = bid != sh(bid, 0, 1); rt = bid != sh(bid, 0, -1)
    if not wrapy: up[0] = False; dn[-1] = False
    if not wrapx: lf[:, 0] = False; rt[:, -1] = False
    return up, dn, lf, rt


BAY = bayer(GP, GP)

# ───────────────────────── 풀 ─────────────────────────
GR = ['#3a5c28', '#456b2c', '#507a31', '#5b8736', '#67933c', '#74a043', '#84ad4d', '#98bc5d']


def make_grass(W, Hh, seed, big_cell):
    """주기 W x Hh 의 풀 이미지 (rgb). big_cell 은 W,Hh 둘 다 나눠야 함."""
    rng = np.random.default_rng(seed)
    big = z(pfbm(W, Hh, [big_cell, big_cell // 2], seed, W, Hh))
    mid = z(pfbm(W, Hh, [16, 8], seed + 7, W, Hh))
    fine = rng.random((Hh, W))
    bay = bayer(W, Hh)
    L = 3.45 + big * .5 + mid * .3 + (fine - .5) * .9 + (bay - .5) * .35
    L = np.clip(L, 1, 5.2)
    img = lv(L, GR).copy()
    Li = np.clip(np.round(L).astype(int), 1, 5)
    # 풀잎 무더기
    n = int(W * Hh / 330)
    for _ in range(n):
        cx, cy = rng.integers(0, W), rng.integers(0, Hh)
        b = Li[cy % Hh, cx % W]
        nb = rng.integers(2, 5)
        for i in range(nb):
            bx = cx + i * 2 - nb + rng.integers(0, 2)
            hgt = rng.integers(2, 5)
            lean = rng.choice([-1, 0, 0, 1])
            wput(img, bx + 1, cy + 1, pal(GR)[max(0, b - 2)])  # 밑동 그늘
            for k in range(hgt):
                xx = bx + (lean if k >= hgt - 1 and hgt > 2 else 0)
                c = b - 1 if k == 0 else (min(7, b + 2) if k == hgt - 1 else min(7, b + 1))
                wput(img, xx, cy - k, pal(GR)[c])
    # 밝은 점 / 클로버 점
    for _ in range(int(W * Hh / 900)):
        x, y = rng.integers(0, W), rng.integers(0, Hh)
        wput(img, x, y, H('#8cbc56')); wput(img, x + 1, y, H('#6a9c3e'))
    # 작은 자갈
    for _ in range(max(1, int(W * Hh / 5500))):
        x, y = rng.integers(0, W), rng.integers(0, Hh)
        w2 = rng.integers(2, 4)
        for i in range(w2):
            wput(img, x + i, y, H('#a39d8a') if i == 0 else H('#8c8676'))
            wput(img, x + i, y + 1, H('#6f6a5c'))
        wput(img, x, y - 1 if rng.random() < .5 else y, H('#bdb7a2'))
        wput(img, x + w2, y + 1, pal(GR)[1])
    return img


def ground_grass():
    return make_grass(GP, GP, 11, 96)


# ───────────────────────── 흙길 ─────────────────────────
RD = ['#8e6a3c', '#9f7a47', '#ae8852', '#bb955d', '#c6a168', '#d0ad74', '#dbba82', '#e6c893']
STONE = ['#5f5a50', '#7d776a', '#989184', '#b3ad9f', '#cdc8ba']


def stamp_stone(img, cx, cy, rx, ry, cols, shadow, put=wput, rng=None):
    P = pal(cols)
    for y in range(int(cy - ry - 1), int(cy + ry + 2)):
        for x in range(int(cx - rx - 1), int(cx + rx + 2)):
            dx, dy = (x + .5 - cx) / rx, (y + .5 - cy) / ry
            d = dx * dx + dy * dy
            if d <= 1:
                s = -(dx * .7 + dy * .9)
                k = 2 + (1 if s > .45 else 0) + (1 if s > .95 else 0) - (1 if s < -.35 else 0) - (1 if s < -.9 else 0)
                put(img, x, y, P[max(0, min(len(P) - 1, k))])
            elif shadow is not None:
                dx2, dy2 = (x - .5 - cx) / rx, (y - .5 - cy) / ry
                if dx2 * dx2 + dy2 * dy2 <= 1: put(img, x, y, shadow)


def ground_road():
    rng = np.random.default_rng(21)
    big = z(pfbm(GP, GP, [96, 48], 21, GP, GP))
    mid = z(pfbm(GP, GP, [16, 8], 25, GP, GP))
    rut = z(pnoise(GP, GP, 96, 4, 27, GP, GP)) + z(pnoise(GP, GP, 4, 96, 28, GP, GP)) * .6
    fine = rng.random((GP, GP))
    L = 4.0 + big * .55 + mid * .35 + rut * .22 + (fine - .5) * 1.0 + (BAY - .5) * .3
    img = lv(np.clip(L, 1, 6.4), RD).copy()
    # 패인 점
    for _ in range(500):
        x, y = rng.integers(0, GP), rng.integers(0, GP)
        wput(img, x, y, H(RD[1])); wput(img, x, y - 1, H(RD[6]))
    # 돌
    for _ in range(95):
        r = rng.random()
        rx = 1 + r * 2.2; ry = rx * (.6 + rng.random() * .3)
        stamp_stone(img, rng.integers(0, GP) + .5, rng.integers(0, GP) + .5, rx, ry, STONE, H(RD[0]))
    for _ in range(260):
        x, y = rng.integers(0, GP), rng.integers(0, GP)
        wput(img, x, y, H(STONE[2])); wput(img, x, y + 1, H(RD[1]))
    return img


# ───────────────────────── 박석 ─────────────────────────
PVc = pal(['#5f584c', '#736b5d', '#878070', '#9b9383', '#aca492', '#b8b09d', '#c5bda9', '#d4ccb9'])
PVw = pal(['#625649', '#776a5a', '#8c7f6c', '#a0927e', '#b2a48d', '#bfb199', '#ccbfa6', '#dacdb4'])


def widths(total, lo, hi, rng):
    for n in range(int(np.ceil(total / hi)), total // lo + 1):
        pass
    ns = [n for n in range(1, total // lo + 1) if lo * n <= total <= hi * n]
    n = int(rng.choice(ns[:max(1, len(ns) // 2 + 1)]))
    w = [lo] * n; rem = total - lo * n
    while rem > 0:
        i = rng.integers(0, n)
        if w[i] < hi: w[i] += 1; rem -= 1
    rng.shuffle(w)
    return w


def ground_pave():
    rng = np.random.default_rng(31)
    fine = rng.random((GP, GP))
    mid = z(pfbm(GP, GP, [8, 4], 33, GP, GP))
    big = z(pfbm(GP, GP, [96, 48], 34, GP, GP))
    L = np.zeros((GP, GP)); warm = np.zeros((GP, GP), bool)
    grout = np.zeros((GP, GP), bool)
    RH = 16
    for r in range(GP // RH):
        y0 = r * RH
        off = int(rng.integers(0, GP))
        ws = widths(GP, 20, 36, rng)
        bx = np.cumsum([0] + ws[:-1]) + off          # 각 돌 왼쪽 이음새 (절대 x)
        kink = rng.choice([-1, 0, 0, 1], len(ws))    # 이음새가 중간에서 1px 꺾임
        ky = rng.integers(5, 11, len(ws))
        for i, w in enumerate(ws):
            tone = 3.5 + rng.random() * 1.7
            wm = rng.random() < .45
            split = rng.random() < .14 and w >= 24
            sy = rng.integers(6, 10)
            nxt = (i + 1) % len(ws)
            for yy in range(RH):
                xl = bx[i] + (kink[i] if yy >= ky[i] else 0)
                xr = (bx[i] + w if i + 1 < len(ws) else bx[0] + GP) + (kink[nxt] if yy >= ky[nxt] else 0)
                Y = y0 + yy
                for X0 in range(xl, xr):
                    X = X0 % GP; xx = X0 - xl; ww = xr - xl
                    if yy == 0 or xx == 0 or (split and yy == sy and 2 < xx):
                        grout[Y, X] = True; continue
                    ty = yy if not split or yy < sy else yy - sy
                    bot = (split and yy == sy - 1) or yy == RH - 1
                    l = tone + mid[Y, X] * .3 + (fine[Y, X] - .5) * .55 + big[Y, X] * .25
                    if split and yy > sy: l -= .35
                    if ty == 1: l += 1.2
                    elif ty == 2: l += .45
                    if xx == 1: l += .6
                    if bot: l -= 1.25
                    if xx == ww - 1: l -= .8
                    if fine[Y, X] < .03: l -= .9
                    L[Y, X] = l; warm[Y, X] = wm
            # 모서리 깨짐 (1~3px)
            xl0 = bx[i]; xr0 = bx[i] + w
            for (cx, cy, sx, sy2) in [(xl0 + 1, y0 + 1, 1, 1), (xr0 - 1, y0 + 1, -1, 1), (xl0 + 1, y0 + RH - 1, 1, -1), (xr0 - 1, y0 + RH - 1, -1, -1)]:
                k = rng.integers(0, 4)
                pts = [(0, 0), (1, 0), (0, 1)][:k]
                for (dx, dy) in pts: grout[cy + dy * sy2, (cx + dx * sx) % GP] = True
            # 금
            if rng.random() < .18:
                px_, py_ = bx[i] + rng.integers(4, w - 4), y0 + rng.integers(3, RH - 3)
                for k in range(rng.integers(4, 9)):
                    L[py_ % GP, px_ % GP] = 1.4
                    px_ += rng.choice([1, 1, 0]); py_ += rng.choice([-1, 0, 1])
                    py_ = min(max(py_, y0 + 2), y0 + RH - 2)
    Lc = np.clip(L, 0, 7)
    img = np.where(warm[..., None], lv(Lc, PVw), lv(Lc, PVc)).astype(np.uint8)
    gl = np.where(fine < .5, 1, 0) + (big > .8)
    gcol = np.where(gl[..., None] > 0, PVc[1], PVc[0])
    img[grout] = gcol[grout]
    # 줄눈 이끼/흙
    moss = (pfbm(GP, GP, [24, 12], 37, GP, GP) > .62) & grout & (fine > .45)
    img[moss] = H('#66713f')
    moss2 = moss & (fine > .8); img[moss2] = H('#7c8a4a')
    return img


# ───────────────────────── 마당 ─────────────────────────
YD = ['#97724a', '#a67f55', '#b48d62', '#be996c', '#c4a575', '#ceb181', '#d8bd8e', '#e2c99d']


def ground_yard():
    rng = np.random.default_rng(41)
    big = z(pfbm(GP, GP, [96, 48], 41, GP, GP))
    mid = z(pfbm(GP, GP, [24, 12], 43, GP, GP))
    fine = rng.random((GP, GP))
    L = 4.1 + big * .5 + mid * .25 + (fine - .5) * .55 + (BAY - .5) * .4
    img = lv(np.clip(L, 1, 6.5), YD).copy()
    # 비질 자국 (아주 약하게)
    for _ in range(40):
        x, y = rng.integers(0, GP), rng.integers(0, GP)
        for k in range(rng.integers(5, 12)):
            wput(img, x + k, y + (k // 4) * (1 if rng.random() < .5 else 0), H(YD[5]))
    for _ in range(300):
        x, y = rng.integers(0, GP), rng.integers(0, GP)
        wput(img, x, y, H(YD[2]))
    for _ in range(26):
        rx = 1 + rng.random() * 1.4
        stamp_stone(img, rng.integers(0, GP) + .5, rng.integers(0, GP) + .5, rx, rx * .7, STONE, H(YD[1]))
    return img


# ───────────────────────── 모래 ─────────────────────────
SD = ['#b89d68', '#c6ab76', '#d3b984', '#dfc994', '#e7d3a2', '#efdeb1', '#f6e9c4']


def ground_sand():
    rng = np.random.default_rng(51)
    big = z(pfbm(GP, GP, [96, 48], 51, GP, GP))
    mid = z(pfbm(GP, GP, [12, 6], 53, GP, GP))
    ys, xs = np.mgrid[0:GP, 0:GP].astype(float)
    warp = pfbm(GP, GP, [64, 32], 55, GP, GP)
    rip = np.sin(2 * np.pi * (ys * 22 / GP + xs * 3 / GP + warp * 2.5))
    fine = rng.random((GP, GP))
    L = 3.2 + big * .45 + mid * .25 + (rip > .82) * .9 - (rip < -.85) * .7 + (BAY - .5) * .3
    L += np.where(fine < .05, -1.2, 0) + np.where(fine > .95, 1.2, 0)
    img = lv(np.clip(L, 0, 6), SD).copy()
    for _ in range(18):
        rx = .9 + rng.random() * 1.2
        stamp_stone(img, rng.integers(0, GP) + .5, rng.integers(0, GP) + .5, rx, rx * .7, STONE[1:], H(SD[1]))
    for _ in range(10):  # 조개 껍데기
        x, y = rng.integers(0, GP), rng.integers(0, GP)
        wput(img, x, y, H('#f4ece0')); wput(img, x + 1, y, H('#e8c8b0')); wput(img, x, y + 1, H(SD[1]))
    return img


# ───────────────────────── 밭 ─────────────────────────
FD = ['#4a321e', '#5a3d24', '#6a4a2c', '#7a5734', '#8a643d', '#9a7247', '#aa8152', '#b98f5e']


def ground_field():
    rng = np.random.default_rng(61)
    xs = np.arange(GP)
    wob = np.round(np.sin(2 * np.pi * xs * 2 / GP + 1.3) * .8 + np.sin(2 * np.pi * xs * 5 / GP) * .5).astype(int)
    prof = np.array([6.3, 5.0, 4.2, 3.6, 3.0, 2.3, 1.6, 1.4, 2.4, 3.4, 4.3, 5.3])
    mid = z(pfbm(GP, GP, [16, 8], 63, GP, GP)); fine = rng.random((GP, GP))
    big = z(pfbm(GP, GP, [96, 48], 64, GP, GP))
    L = np.zeros((GP, GP))
    for y in range(GP):
        L[y] = prof[(y - wob) % 12]
    L += mid * .35 + (fine - .5) * .8 + big * .3
    img = lv(np.clip(L, 0, 7), FD).copy()
    # 흙덩이
    for _ in range(500):
        x, y = rng.integers(0, GP), rng.integers(0, GP)
        if prof[(y - wob[x]) % 12] > 3: wput(img, x, y, H(FD[6])); wput(img, x, y + 1, H(FD[2]))
    # 새싹 줄
    G1, G2, G3, G4 = H('#355f26'), H('#4f8a33'), H('#6fae45'), H('#9ad064')
    for r in range(GP // 12):
        x = rng.integers(0, 8)
        while x < GP:
            if rng.random() < .85:
                y = r * 12 + wob[x % GP] - 1
                s = rng.integers(0, 3)
                wput(img, x + 1, y + 1, H(FD[1]))
                wput(img, x, y, G1)
                wput(img, x, y - 1, G2)
                if s >= 1:
                    wput(img, x - 1, y - 2, G3); wput(img, x + 1, y - 2, G3); wput(img, x, y - 2, G2)
                    wput(img, x - 2, y - 3, G4) if s == 2 else None
                    wput(img, x + 2, y - 3, G4) if s == 2 else wput(img, x + 1, y - 3, G4)
                else:
                    wput(img, x - 1, y - 1, G3); wput(img, x + 1, y - 2, G4)
            x += 7 + rng.integers(0, 4)
    return img


# ───────────────────────── 논 ─────────────────────────
PD = ['#36585a', '#3f6466', '#476f71', '#4f7a7c', '#5a8586', '#689292', '#7aa2a0', '#9cbfbc']


def ground_paddy():
    rng = np.random.default_rng(71)
    big = z(pfbm(GP, GP, [96, 48], 71, GP, GP))
    streak = z(pnoise(GP, GP, 48, 3, 73, GP, GP))
    fine = rng.random((GP, GP))
    L = 3.0 + big * .6 + streak * .35 + (fine - .5) * .5 + (BAY - .5) * .4
    img = lv(np.clip(L, 0, 6), PD).copy()
    # 하늘 반사 반짝
    for _ in range(90):
        x, y = rng.integers(0, GP), rng.integers(0, GP)
        n = rng.integers(2, 6)
        c = H('#d4e8ea') if rng.random() < .3 else H('#a6c8c6')
        for k in range(n): wput(img, x + k, y, c)
    # 모 (12px 격자)
    C = [H('#2f5534'), H('#3f7038'), H('#5a9440'), H('#7cb24e'), H('#a6d26a')]
    for j in range(GP // 12):
        for i in range(GP // 12):
            bx = i * 12 + 6 + rng.integers(-1, 2); by = j * 12 + 9 + rng.integers(0, 2)
            if rng.random() < .04: continue
            # 물 그늘/반사
            for k in range(-2, 3): wput(img, bx + k, by + 1, H(PD[1]))
            wput(img, bx, by + 2, H('#3f6a48')); wput(img, bx, by + 3, H(PD[2]))
            if rng.random() < .25:
                for k in (-3, 3): wput(img, bx + k, by + 1, H(PD[6]))
            hgt = 5 + rng.integers(0, 3)
            for k in range(hgt):  # 가운데 잎
                wput(img, bx, by - k, C[min(4, k * 5 // hgt)])
            for sgn in (-1, 1):  # 옆 잎
                h2 = hgt - 1 - rng.integers(0, 2)
                for k in range(h2):
                    wput(img, bx + sgn * (1 + k // 2), by - k, C[min(4, 1 + k * 4 // h2)])
            if rng.random() < .5: wput(img, bx + rng.choice([-1, 1]), by - hgt, C[4])
    return img


# ───────────────────────── 물 ─────────────────────────
WT = ['#1c4a82', '#225490', '#285e9e', '#2d68aa', '#3274b6', '#3d82c4', '#5296d6', '#78b2e6', '#a8d0f2']


def ground_water():
    rng = np.random.default_rng(81)
    big = z(pfbm(GP, GP, [96, 48], 81, GP, GP))
    band = z(pnoise(GP, GP, 64, 6, 83, GP, GP))
    mid = z(pfbm(GP, GP, [16, 8], 84, GP, GP))
    fine = rng.random((GP, GP))
    L = 3.0 + big * .75 + band * .35 + mid * .2 + (fine - .5) * .3 + (BAY - .5) * .45
    img = lv(np.clip(L, 0, 5), WT).copy()
    Wp = pal(WT)
    # 물결 (︵ 모양)
    for _ in range(420):
        x0, y0 = rng.integers(0, GP), rng.integers(0, GP)
        n = rng.integers(4, 13)
        dep = big[y0, x0]
        hi = Wp[6] if dep > -.6 else Wp[5]
        if dep < -1.0 and rng.random() < .6: continue
        for i in range(n):
            t = i / (n - 1) * 2 - 1
            dy = round(1.4 * t * t)
            wput(img, x0 + i, y0 + dy + 1, Wp[1])
            wput(img, x0 + i, y0 + dy, hi if abs(t) < .75 else Wp[5])
        if n > 7 and dep > 0: wput(img, x0 + n // 2, y0, Wp[7])
    # 반짝
    for _ in range(45):
        x, y = rng.integers(0, GP), rng.integers(0, GP)
        wput(img, x, y, H('#e8f4fc'))
        if rng.random() < .35:
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)): wput(img, x + dx, y + dy, Wp[7])
    return img


# ───────────────────────── 투명 타일 그리기 도구 ─────────────────────────
def shadow_under(cv, mask_fn, a=70):
    """투명한 곳에만 반투명 그림자"""
    for y in range(cv.h):
        for x in range(cv.w):
            if cv.a[y, x, 3] == 0:
                al = mask_fn(x, y)
                if al: cv.a[y, x] = (0, 0, 0, al)


def with_shadow(obj, shadow_ellipses, a=75):
    """obj(Canvas, 외곽선까지 끝난 것) 아래에 타원 그림자 깔기"""
    base = Canvas(obj.w, obj.h)
    for (cx, cy, rx, ry) in shadow_ellipses:
        for y in range(base.h):
            for x in range(base.w):
                dx, dy = (x + .5 - cx) / rx, (y + .5 - cy) / ry
                if dx * dx + dy * dy <= 1: base.a[y, x] = (0, 0, 0, a)
    m = obj.a[..., 3] > 0
    base.a[m] = obj.a[m]
    return base


# ───────────────────────── 꽃 ─────────────────────────
FLOW = {
    'red': ['#a82e2e', '#e04848', '#f27a6a', '#ffb0a0'],
    'yellow': ['#b88a1c', '#f0c434', '#ffe070', '#fff3b8'],
    'white': ['#b8b2a4', '#e8e4da', '#f8f6f0', '#ffffff'],
    'pink': ['#a24e8a', '#dc78c4', '#f2a6dc', '#ffd4f0'],
    'blue': ['#36569e', '#5a86e4', '#8cb2f8', '#c4dcff'],
}
STEM = ['#2f5a22', '#3f7a2c', '#5a9a3c', '#7cb84e']


def flower_tile(seed):
    rng = np.random.default_rng(seed)
    cv = Canvas(T, T); sh = []
    names = list(FLOW)
    n = 3 + rng.integers(0, 3)
    spots = []
    tries = 0
    while len(spots) < n and tries < 200:
        tries += 1
        x, y = rng.integers(7, 41), rng.integers(9, 38)
        if all(abs(x - a) + abs(y - b) > 11 for a, b in spots): spots.append((x, y))
    spots.sort(key=lambda p: p[1])
    for (x, y) in spots:
        c = FLOW[names[rng.integers(0, 5)]]
        st = 4 + rng.integers(0, 4)
        lean = rng.choice([-1, 0, 1])
        # 줄기
        for k in range(st):
            cv.px(x + (lean if k > st // 2 else 0), y + 2 + k, STEM[1] if k % 3 else STEM[2])
        by = y + 2 + st
        # 잎
        for sgn in (-1, 1):
            if rng.random() < .8:
                ly = by - 2 - rng.integers(0, 2)
                cv.px(x + sgn, ly, STEM[2]); cv.px(x + sgn * 2, ly - 1, STEM[3]); cv.px(x + sgn * 2, ly, STEM[1])
        cv.px(x - 1, by, STEM[0]); cv.px(x + 1, by, STEM[0]); cv.px(x, by, STEM[0])
        sh.append((x + 1.5, by + 1, 4, 1.6))
        # 꽃머리
        big = rng.random() < .65
        ctr = '#ffcf40' if c is not FLOW['yellow'] else '#c46a1c'
        if big:
            rot = rng.random() * 6.28
            for k in range(5):
                an = rot + k * 2 * math.pi / 5
                px0, py0 = x + math.cos(an) * 1.9, y + math.sin(an) * 1.7
                for (dx, dy) in ((0, 0), (1, 0), (0, 1), (1, 1)):
                    X, Y = int(math.floor(px0 + dx - .5)), int(math.floor(py0 + dy - .5))
                    s_ = (X - x) + (Y - y)
                    cv.px(X, Y, c[2] if s_ < -1 else (c[0] if s_ > 1 else c[1]))
            cv.px(x - 1, y - 2, c[3]) if rng.random() < .7 else None
            cv.px(x - 1, y - 1, ctr); cv.px(x, y - 1, ctr); cv.px(x - 1, y, ctr); cv.px(x, y, '#b0601c' if c is not FLOW['yellow'] else '#8a4a14')
        else:
            for (dx, dy) in [(0, -1), (-1, 0), (1, 0), (0, 1)]: cv.px(x + dx, y + dy, c[1])
            cv.px(x - 1, y - 1, c[2]); cv.px(x, y - 1, c[3]); cv.px(x + 1, y + 1, c[0])
            cv.px(x, y, '#ffd84a' if c is not FLOW['yellow'] else '#c46a1c')
    outline(cv, f=-0.5)
    return with_shadow(cv, sh, 60)


# ───────────────────────── 긴 풀 ─────────────────────────
TG = ['#2c4f20', '#365e25', '#43702c', '#518334', '#62963c', '#76a947', '#8fbe58', '#a8d26c']


def tallgrass_tile(seed):
    rng = np.random.default_rng(seed)
    cv = Canvas(T, T); sh = []
    clumps = [(14 + rng.integers(-2, 3), 40), (33 + rng.integers(-2, 3), 36)] if seed % 2 == 0 else \
             [(11, 36), (25 + rng.integers(-2, 2), 42), (37, 34)]
    for (cx, cy) in clumps:
        sh.append((cx + 1, cy + 1, 9, 2.6))
    for layer in (0, 1):
        for (cx, cy) in clumps:
            nb = 7 + rng.integers(0, 4)
            for i in range(nb):
                bx = cx + rng.integers(-6, 7)
                hgt = 11 + rng.integers(0, 12) - layer * 3
                lean = (bx - cx) / 6 * (2 + rng.random() * 3) + rng.normal() * .8
                dark = layer == 0
                for k in range(hgt):
                    t = k / hgt
                    xx = bx + lean * t * t
                    yy = cy - k
                    ci = (0 if dark else 1) + int(t * (4 if dark else 6))
                    cv.px(round(xx), yy, TG[min(7, ci)])
                    if k < 3 and not dark: cv.px(round(xx) + 1, yy, TG[2])
    outline(cv, f=-0.45)
    return with_shadow(cv, sh, 70)


# ───────────────────────── 바위 ─────────────────────────
RK = pal(['#3c3934', '#4d4a44', '#605c55', '#747068', '#88847b', '#9d998f', '#b1ada3', '#c6c3b9'])
MOSS = pal(['#2f4a22', '#3d5c2a', '#4c6e30', '#5f8238', '#739744', '#88aa52'])


def rock_tile(seed, mossy):
    rng = np.random.default_rng(seed)
    cx, cy, rx, ry = 24, 26, 20.5, 16.5
    ph = rng.random(4) * 6.28
    ys, xs = np.mgrid[0:T, 0:T].astype(float)
    dx, dy = (xs + .5 - cx) / rx, (ys + .5 - cy) / ry
    th = np.arctan2(dy, dx)
    rr = 1 + .06 * np.sin(2 * th + ph[0]) + .05 * np.sin(3 * th + ph[1]) + .03 * np.sin(5 * th + ph[2])
    d = np.sqrt(dx * dx + dy * dy) / rr
    inside = (d <= 1) & (ys <= 41)
    nz = np.sqrt(np.clip(1 - d * d, 0, 1))
    nx, ny = dx / rr, dy / rr
    # 깎인 면(facet)
    pts = [(cx + rng.normal() * 11, cy + rng.normal() * 8) for _ in range(9)]
    fid = voronoi(T, T, pts)
    fn = []
    for (px_, py_) in pts:
        a, b = (px_ - cx) / rx, (py_ - cy) / ry
        c = math.sqrt(max(.05, 1 - min(.95, a * a + b * b)))
        v = np.array([a + rng.normal() * .25, b + rng.normal() * .25, c]); fn.append(v / np.linalg.norm(v))
    fn = np.array(fn)
    Nx = .5 * fn[fid, 0] + .5 * nx; Ny = .5 * fn[fid, 1] + .5 * ny; Nz = .5 * fn[fid, 2] + .5 * nz
    ln = np.array([-.55, -.75, .6]); ln /= np.linalg.norm(ln)
    Lit = (Nx * ln[0] + Ny * ln[1] + Nz * ln[2]) / np.sqrt(Nx ** 2 + Ny ** 2 + Nz ** 2 + 1e-9)
    noise = z(pnoise(T, T, 6, 6, seed + 3)) * .35 + (np.random.default_rng(seed + 9).random((T, T)) - .5) * .5
    L = .8 + Lit * 6.2 + noise
    up, dn, lf, rt = edges(fid)
    L = L - (rt | dn) * .9 + (up | lf) * .4
    L -= np.clip((ys - 34) / 5, 0, 1.4)
    rgb = lv(np.clip(L, 0, 7), RK).copy()
    # 금
    for _ in range(2):
        x, y = rng.integers(14, 34), rng.integers(16, 30)
        for k in range(rng.integers(5, 10)):
            if inside[y, x]:
                rgb[y, x] = RK[1]
                if x - 1 >= 0 and inside[y, x - 1]: rgb[y, x - 1] = RK[min(7, int(round(L[y, x - 1])) + 1)]
            x += rng.choice([-1, 0, 1]); y += 1
            if y >= T: break
    # 반짝 점
    for _ in range(10):
        x, y = rng.integers(6, 30), rng.integers(10, 26)
        if inside[y, x] and Lit[y, x] > .55: rgb[y, x] = RK[7]
    if mossy:
        mn = pnoise(T, T, 8, 6, seed + 21)
        mm = inside & ((ny < -.05 + (mn - .5) * .9) | ((mn > .72) & (ny < .35)))
        ML = 1.2 + Lit * 4.0 + (np.random.default_rng(seed + 5).random((T, T)) - .5) * .9
        rgb[mm] = lv(np.clip(ML, 0, 5), MOSS)[mm]
        # 이끼 흘러내림
        for x in range(T):
            col = np.where(mm[:, x])[0]
            if len(col) and rng.random() < .3:
                yb = col.max()
                for k in range(1, rng.integers(2, 5)):
                    if yb + k < T and inside[yb + k, x]: rgb[yb + k, x] = MOSS[1]
    a = np.zeros((T, T, 4), np.uint8); a[..., :3] = rgb; a[..., 3] = inside * 255
    cv = from_array(a)
    outline(cv, f=-0.5)
    return with_shadow(cv, [(26, 40, 21, 6.5)], 80)


# ───────────────────────── 나무 (울타리·다리) ─────────────────────────
WD = pal(['#3e2612', '#4f3219', '#643f20', '#7a4f2a', '#916035', '#a87242', '#bc8450', '#d09a62'])


def wood_grain(w, h, seed, along='x'):
    rng = np.random.default_rng(seed)
    if along == 'x': g = z(pnoise(w, h, 12, 2, seed, w, h))
    else: g = z(pnoise(w, h, 2, 12, seed, w, h))
    return g * .45 + (rng.random((h, w)) - .5) * .4


def fence_tile():
    rng = np.random.default_rng(91)
    rgb = np.zeros((T, T, 3), np.uint8); al = np.zeros((T, T), bool)
    L = np.zeros((T, T))
    gx = wood_grain(T, T, 92, 'x'); gy = wood_grain(T, T, 93, 'y')
    # 가로대 2개 (뒤쪽에서 앞으로: 가로대 → 기둥)
    for (y0, hh) in ((17, 5), (29, 5)):
        for y in range(y0, y0 + hh):
            for x in range(T):
                l = 4.2 + gx[y, x]
                if y == y0: l += 1.6
                elif y == y0 + 1: l += .6
                elif y == y0 + hh - 1: l -= 1.8
                if (x * 7 + y0) % 23 == 0 and y > y0 and y < y0 + hh - 1: l -= 1.2  # 옹이
                L[y, x] = l; al[y, x] = True
    for px_ in (8, 32):
        for y in range(9, 42):
            for x in range(px_ - 3, px_ + 3):
                l = 3.6 + gy[y, x]
                rel = x - (px_ - 3)
                if rel == 0: l += 1.3
                elif rel == 1: l += .5
                elif rel == 5: l -= 1.5
                if y == 9: l += 1.8 if rel < 5 else 0
                if y == 10: l += .8
                if y > 37: l -= .8
                if (y == 9 and rel in (0, 5)): continue  # 둥근 머리
                L[y, x] = l; al[y, x] = True
        # 못 / 묶은 끈
        for yy in (19, 31):
            L[yy, px_ - 1] = 1; L[yy, px_] = 6.8
            for x in range(px_ - 3, px_ + 3): L[yy - 2, x] = 2.2 if (x + yy) % 2 else 5.4
    rgb = lv(np.clip(L, 0, 7), WD)
    a = np.zeros((T, T, 4), np.uint8); a[..., :3] = rgb; a[..., 3] = al * 255
    cv = from_array(a)
    outline(cv, f=-0.55)
    base = Canvas(T, T)
    for y in range(41, 45):
        for x in range(T):
            near = min(abs(x - 9), abs(x - 33)) < 5
            if (near and y <= 44) or (y in (36, 37) and False): base.a[y, x] = (0, 0, 0, 80 if y < 43 else 50)
    for y in (35, 36):
        for x in range(T): base.a[y, x] = (0, 0, 0, 45)
    m = cv.a[..., 3] > 0; base.a[m] = cv.a[m]
    return base


def bridge_tile(vertical):
    """bridge_h: 판자 세로(좌우로 건넘), 위/아래 난간. bridge_v 는 이걸 돌린 것 + 별도 결."""
    L = np.zeros((T, T))
    rng = np.random.default_rng(95 + vertical)
    g = wood_grain(T, T, 96 + vertical, 'y')
    PW = 6
    for x in range(T):
        k = x // PW; rel = x % PW
        tone = 3.6 + ((k * 37 + vertical * 11) % 5) * .25
        for y in range(T):
            l = tone + g[y, x]
            if rel == 0: l = 1.2
            elif rel == 1: l += .9
            elif rel == PW - 1: l -= .9
            L[y, x] = l
        # 못
        for yy in (11, 36):
            if rel in (2, 3) and rel == 2 + (k % 2): L[yy, x] = 1.5; L[yy - 1, x] = 6.2
        # 판자 이음 (일부 판자는 중간에서 끊김)
        if (k * 5 + vertical) % 3 == 0:
            yb = 18 + (k * 7) % 10
            L[yb, x] = 1.4 if rel else 1.2; L[yb + 1, x] += .9
    # 닳은 가운데 길 (밝게)
    ys = np.arange(T)
    L += np.exp(-((ys[:, None] - 24) / 9.0) ** 2) * .35
    # 난간: 위
    for y in range(0, 7):
        for x in range(T):
            l = 4.4 + g[y, x] * .6
            if y == 0: l += 1.4
            elif y == 1: l += .5
            elif y >= 5: l -= 1.4 + (y - 5)
            L[y, x] = l
    L[7, :] = 1.0; L[8, :] -= 1.0  # 난간 그림자
    # 난간: 아래 (앞쪽) + 측면 보
    for y in range(38, T):
        for x in range(T):
            if y < 43:
                l = 4.6 + g[y, x] * .6
                if y == 38: l += 1.5
                elif y == 39: l += .6
                elif y == 42: l -= 1.5
            elif y == 43: l = 1.0
            else:
                l = 2.4 + g[y, x] * .5 - (y - 44) * .4
            L[y, x] = l
    L[37, :] = np.minimum(L[37, :], 2.0)
    # 기둥 (24px 간격, 타일 이어짐)
    for pxp in (10, 34):
        for (y0, y1) in ((0, 9), (36, 46)):
            for y in range(y0, y1):
                for x in range(pxp - 2, pxp + 3):
                    rel = x - (pxp - 2)
                    l = 3.4 + g[y, x] * .5 + (1.4 if rel == 0 else .4 if rel == 1 else -1.4 if rel == 4 else 0)
                    if y == y0: l += 1.2
                    L[y, x] = l
            L[y1, pxp - 2:pxp + 3] = np.minimum(L[y1, pxp - 2:pxp + 3], 1.2)
    rgb = lv(np.clip(L, 0, 7), WD)
    if vertical:
        rgb = np.ascontiguousarray(np.rot90(rgb, -1))  # 시계방향: 위 난간 → 오른쪽
        rgb = rgb[:, ::-1]  # 앞쪽(밝은) 난간을 왼쪽에
        # 빛 방향 보정: 판자 하이라이트가 위쪽에 오도록 다시 칠함은 생략 (결만 회전)
    return rgb


def bridge_v_tile():
    """판자 가로, 좌우 난간 — 빛(왼쪽 위)에 맞게 직접 그림"""
    L = np.zeros((T, T))
    g = wood_grain(T, T, 98, 'x')
    PH = 6
    for y in range(T):
        k = y // PH; rel = y % PH
        tone = 3.6 + ((k * 37 + 3) % 5) * .25
        for x in range(T):
            l = tone + g[y, x]
            if rel == PH - 1: l = 1.2
            elif rel == 0: l += 1.0
            elif rel == PH - 2: l -= .8
            L[y, x] = l
        for xx in (12, 35):
            if rel == 2 + (k % 2): L[y, xx] = 1.5; L[y, xx - 1] = 6.2
        if (k * 5) % 3 == 0:
            xb = 18 + (k * 7) % 10
            if rel < PH - 1: L[y, xb] = 1.4; L[y, xb + 1] += .9
    xs = np.arange(T)
    L += np.exp(-((xs[None, :] - 24) / 9.0) ** 2) * .35
    # 좌우 난간 (위에서 본 굵은 보)
    for (x0, x1) in ((0, 7), (41, T)):
        for x in range(x0, x1):
            rel = x - x0
            for y in range(T):
                l = 4.4 + g[y, x] * .6
                if rel == 0: l += (1.4 if x0 == 0 else .2)
                elif rel == 1: l += .5
                elif rel >= x1 - x0 - 2: l -= 1.4
                L[y, x] = l
    L[:, 7] = 1.0; L[:, 8] -= .9; L[:, 40] = 1.3
    for pyp in (10, 34):
        for (x0, x1) in ((0, 7), (41, T)):
            for y in range(pyp - 3, pyp + 3):
                for x in range(x0, x1):
                    rel = y - (pyp - 3)
                    l = 4.0 + g[y, x] * .4 + (1.6 if rel == 0 else .6 if rel == 1 else -1.6 if rel == 5 else 0)
                    if x == x0 and x0 == 0: l += .6
                    L[y, x] = l
            L[pyp + 3, 0:7] = 1.4; L[pyp + 3, 41:T] = 1.4
    return lv(np.clip(L, 0, 7), WD)


# ───────────────────────── 성벽 ─────────────────────────
WS = pal(['#3e3c37', '#4c4a44', '#5a5852', '#69665f', '#78756c', '#87847a', '#969388', '#a6a397', '#b6b3a7', '#c6c3b8'])
WMOSS = pal(['#3e5426', '#4f6a30', '#5f7a3c', '#6e8a46'])
WW = 96


def course_layout(rng, rows, rh, lo, hi):
    """각 줄마다 이음새 x 목록과 x→블록번호 표"""
    ids = np.zeros((rows * rh, WW), int); starts = np.zeros((rows * rh, WW), bool); bid = 0
    tones = []
    for r in range(rows):
        off = rng.integers(0, WW); ws = widths(WW, lo, hi, rng); x = off
        for w in ws:
            for xx in range(w):
                X = (x + xx) % WW
                ids[r * rh:(r + 1) * rh, X] = bid
            starts[r * rh:(r + 1) * rh, x % WW] = True
            tones.append(rng.random()); bid += 1; x += w
    return ids, starts, np.array(tones)


def wall_front_world():
    rng = np.random.default_rng(201)
    RH = 8
    ids, starts, tones = course_layout(rng, 6, RH, 12, 22)
    ys, xs = np.mgrid[0:T, 0:WW]
    noise = z(pfbm(WW, T, [16, 8, 4], 203, WW, T)); fine = rng.random((T, WW))
    L = 4.6 + (tones[ids] - .5) * 1.6 + noise * .35 + (fine - .5) * .55
    ry = ys % RH
    L += np.where(ry == 0, 1.3, 0) + np.where(ry == 1, .4, 0) + np.where(ry == RH - 2, -1.0, 0)
    left = starts; right = np.roll(starts, -1, 1)
    L += np.where(np.roll(left, 1, 1), .6, 0) - np.where(right, .8, 0)
    # 아래로 갈수록 어둡게 (습기)
    L -= np.clip((ys - 30) / 7.0, 0, 2.6)
    # 물 얼룩 줄
    for _ in range(7):
        x = rng.integers(0, WW); y0 = rng.integers(4, 14); ln = rng.integers(8, 24)
        L[y0:y0 + ln, x] -= .55
    mortar = (ry == RH - 1) | starts
    L = np.where(mortar, 1.6 - np.clip((ys - 30) / 10, 0, 1), L)
    # 모서리 깨짐
    chip = starts & (ry == 0) & (fine < .5)
    L[chip] = 1.6
    # 금
    for _ in range(2):
        x, y = rng.integers(0, WW), rng.integers(6, 26)
        for k in range(rng.integers(3, 6)):
            L[y % T, x % WW] = 1.6
            if k % 2: x += 1
            y += 1
    L[T - 2:, :] = np.minimum(L[T - 2:, :], .6); L[T - 1, :] = 0
    rgb = lv(np.clip(L, 0, 9), WS).copy()
    # 이끼 (아래쪽 + 줄눈)
    mn = pfbm(WW, T, [12, 6], 207, WW, T)
    mm = ((mn + (ys - 34) / 14.0) > 1.05) & (ys < T - 1)
    mm |= mortar & (mn > .63) & (ys > 16)
    ML = np.clip(1.5 + (fine - .5) * 2.2 - (ys > 44) * 1.0, 0, 3)
    rgb[mm] = lv(ML, WMOSS)[mm]
    return rgb, L


def crenel_front(rgb):
    """앞면 위쪽 성가퀴(여장) n=0"""
    rng = np.random.default_rng(211)
    rgb = rgb.copy(); out = np.zeros((12, WW))
    noise = z(pfbm(WW, 12, [4, 2], 213, WW, 12)) * .35 + (rng.random((12, WW)) - .5) * .5
    for y in range(12):
        for x in range(WW):
            m = x % 12
            if y <= 6:
                if m < 8:  # 타(merlon)
                    l = 5.2 + noise[y, x]
                    if y == 0: l += 1.8
                    elif y == 1: l += .7
                    if m == 0: l += 1.0
                    elif m == 7: l -= 1.6
                    if y == 3 and m not in (0, 7): l = 2.4 if (x // 12) % 2 == 0 or m < 4 else l
                    if y == 3 and m == ((x // 12) * 3) % 6 + 1: l = 2.4
                    out[y, x] = l
                else:  # 총안 (뒤쪽 그늘)
                    out[y, x] = 1.2 + (y > 4) * .5 + noise[y, x] * .3
            elif y == 7: out[y, x] = 7.2 + noise[y, x] * .3
            elif y <= 9: out[y, x] = 5.6 + noise[y, x] - (1.8 if x % 16 == 0 else 0)
            elif y == 10: out[y, x] = 3.4
            else: out[y, x] = 1.8
    rgb[:12] = lv(np.clip(out, 0, 9), WS)
    return rgb


def coping_front(rgb):
    """앞면 위쪽 갓돌 n=1 (위에 성벽 윗길이 있음)"""
    rng = np.random.default_rng(221)
    rgb = rgb.copy(); out = np.zeros((5, WW))
    nn = (rng.random((5, WW)) - .5) * .5
    for y in range(5):
        for x in range(WW):
            l = [7.0, 5.8, 5.4, 4.2, 1.8][y] + nn[y, x]
            if x % 16 == 5 and 0 < y < 4: l = 2.6
            out[y, x] = l
    rgb[:5] = lv(np.clip(out, 0, 9), WS)
    return rgb


def wall_top_world():
    rng = np.random.default_rng(231)
    RH = 12
    ids, starts, tones = course_layout(rng, 4, RH, 14, 26)
    ys, xs = np.mgrid[0:T, 0:WW]
    noise = z(pfbm(WW, T, [16, 8, 4], 233, WW, T)); fine = rng.random((T, WW))
    L = 6.0 + (tones[ids] - .5) * 1.4 + noise * .4 + (fine - .5) * .5
    ry = ys % RH
    L += np.where(ry == 1, 1.0, 0) - np.where(ry == RH - 1, .9, 0)
    L += np.where(np.roll(starts, 1, 1), .5, 0) - np.where(np.roll(starts, -1, 1), .6, 0)
    mortar = (ry == 0) | starts
    L = np.where(mortar, 3.2, L)
    for _ in range(5):
        x, y = rng.integers(0, WW), rng.integers(0, T)
        for k in range(rng.integers(3, 8)):
            if not mortar[y % T, x % WW]: L[y % T, x % WW] = 3.6
            x += rng.choice([-1, 1, 1]); y += rng.choice([-1, 0, 1])
    rgb = lv(np.clip(L, 0, 9), WS).copy()
    mn = pfbm(WW, T, [8, 4], 237, WW, T)
    mm = mortar & (mn > .64)
    rgb[mm] = lv(np.clip(1.5 + (fine - .5) * 2, 0, 3), WMOSS)[mm]
    return rgb, L


def parapet_top(rgb, L):
    """윗면 n=0: 바깥쪽 여장을 위에서 본 모습 + 그림자"""
    rng = np.random.default_rng(241)
    rgb = rgb.copy(); out = np.zeros((14, WW))
    nn = (rng.random((14, WW)) - .5) * .5
    for y in range(14):
        for x in range(WW):
            m = x % 12
            if y <= 5:
                if m < 8:
                    l = 5.6 + nn[y, x] + (1.8 if y == 0 else .7 if y == 1 else 0) + (1 if m == 0 else -1.5 if m == 7 else 0)
                else:
                    l = 1.0 + nn[y, x] * .3
            elif y == 6: l = 7.4
            elif y <= 8: l = 6.0 + nn[y, x] - (1.8 if x % 16 == 8 else 0)
            elif y == 9: l = 3.2
            elif y <= 12:
                l = 4.0 + nn[y, x] - (1.8 if (x + (y // 2) * 7) % 14 == 0 else 0) - (y - 10) * .3
            else: l = 2.0
            out[y, x] = l
    rgb[:14] = lv(np.clip(out, 0, 9), WS)
    # 여장 그림자가 길 위로
    sh = lv(np.clip(L[14:17] - np.array([2.0, 1.2, .5])[:, None], 0, 9), WS)
    rgb[14:17] = sh
    return rgb


def wall_edges(tile, w, e, top):
    t = tile.astype(int).copy()
    def dark(col, f): return np.clip(col * f, 0, 255)
    if not w:
        t[:, 0] = dark(t[:, 0], .45); t[:, 1] = dark(t[:, 1], .72); t[:, 2] = dark(t[:, 2], .9)
        if not top: t[:, 1] = np.clip(t[:, 1] * 1.0 + 0, 0, 255)
    if not e:
        t[:, -1] = dark(t[:, -1], .42); t[:, -2] = dark(t[:, -2], .62); t[:, -3] = dark(t[:, -3], .8)
    return t.astype(np.uint8)


def gen_walls():
    front, _ = wall_front_world()
    fr_n0 = crenel_front(front); fr_n1 = coping_front(front)
    topw, topL = wall_top_world()
    tp_n0 = parapet_top(topw, topL); tp_n1 = topw
    out = []
    for top in (0, 1):
        for n in (0, 1):
            for w in (0, 1):
                for e in (0, 1):
                    for p in (0, 1):
                        src = (tp_n1 if n else tp_n0) if top else (fr_n1 if n else fr_n0)
                        tile = src[:, p * 48:(p + 1) * 48]
                        tile = wall_edges(tile, w, e, top)
                        save_rgb(tile, f'tile/wall_{top}{n}{w}{e}{p}.png'); out.append(f'wall_{top}{n}{w}{e}{p}')
    return out


# ───────────────────────── 절벽 ─────────────────────────
CL = pal(['#2b241d', '#3a3128', '#4b4135', '#5b5043', '#6a5e4f', '#796c5b', '#887a67', '#988a75', '#a99b85', '#bbad96'])
CW, CH = 144, 96


def cliff_world():
    rng = np.random.default_rng(301)
    pts = []
    y = -6
    while y < CH + 8:
        x = rng.integers(0, 20)
        while x < CW:
            pts.append((x + rng.normal() * 2, y + rng.normal() * 1.6))
            x += 13 + rng.integers(0, 14)
        y += 9 + rng.integers(0, 6)
    bid = voronoi(CW, CH, pts, 1.0, 1.75, px=CW)
    tones = rng.random(len(pts))
    up, dn, lf, rt = edges(bid, wrapx=True)
    ys, xs = np.mgrid[0:CH, 0:CW]
    noise = z(pfbm(CW, CH, [16, 8, 4], 303, CW, CH)); fine = rng.random((CH, CW))
    L = 4.9 + (tones[bid] - .5) * 1.8 + noise * .4 + (fine - .5) * .6
    up2 = np.roll(up, 1, 0); up2[0] = False
    L += up * 1.7 + up2 * .7 + lf * .5
    L -= np.roll(dn, 0, 0) * 1.0
    crack = rt | dn
    L = np.where(crack, 1.3, L)
    # 큰 세로 금
    for _ in range(6):
        x = rng.integers(0, CW); y = rng.integers(0, 30)
        for k in range(rng.integers(20, 60)):
            if y >= CH: break
            L[y, x % CW] = .9; L[y, (x - 1) % CW] = max(L[y, (x - 1) % CW], 6.0)
            y += 1
            if rng.random() < .3: x += rng.choice([-1, 1])
    # 위는 밝고 아래로 어둡게
    L += (40 - ys) / 55.0
    # f1 바닥 그늘 (아래 6px)
    for k, d in enumerate([.6, 1.2, 2.0, 3.0, 4.2, 5.5]):
        L[CH - 6 + k] -= d
    rgb = lv(np.clip(L, 0, 9), CL).copy()
    # 이끼: 돌 윗면
    mn = pfbm(CW, CH, [16, 8], 307, CW, CH)
    mm = (up | up2) & (mn > .52) & (ys < CH - 6) & ~crack
    mm |= (mn > .7) & (fine < .35) & ~crack & (ys < CH - 6)
    rgb[mm] = lv(np.clip(1.6 + (fine - .5) * 2.4 - (ys > 60) * .6, 0, 3), WMOSS)[mm]
    return rgb, L


def cliff_grass():
    return make_grass(CW, T, 311, 48)


def lip_profile():
    rng = np.random.default_rng(321)
    n = z(pnoise(CW, 1, 12, 1, 323, CW, 1))[0]
    d = np.clip(np.round(8 + n * 1.1), 6, 10).astype(int)
    strands = {}
    for _ in range(26):
        x = rng.integers(0, CW); strands[x] = rng.integers(2, 6)
    return d, strands


def cliff_tile(world, grass, lipd, strands, f1, f2, lip, w, e, v):
    x0 = v * 48
    if not f1 and not f2:
        tile = grass[:, x0:x0 + 48].copy()
        rng = np.random.default_rng(331 + v)
        for _ in range(4):
            x, y = rng.integers(2, 45), rng.integers(2, 45)
            stamp_stone(tile, x + .5, y + .5, 1 + rng.random() * 1.3, 1 + rng.random() * .6, STONE, H('#43702d'), put=cput)
        return tile
    y0 = 48 if f1 else 0
    tile = world[y0:y0 + 48, x0:x0 + 48].copy().astype(int)
    rng = np.random.default_rng(341 + v * 7 + f1)
    # 끝 처리
    en = z(pnoise(1, 48, 1, 6, 343 + v, 1, 48))[:, 0]
    top0 = lipd.max() if lip else 0
    for y in range(48):
        ew = int(np.clip(round(3 + en[y] * 1.0), 2, 5))
        if not w:
            for x in range(ew):
                f = .42 + .5 * x / ew
                tile[y, x] = tile[y, x] * f
            tile[y, 0] = CL[1]
            if ew < 48: tile[y, ew] = np.minimum(tile[y, ew] * 1.18, 255)
        if not e:
            for x in range(ew):
                f = .38 + .45 * x / ew
                tile[y, 47 - x] = tile[y, 47 - x] * f
            tile[y, 47] = CL[0]
    tile = np.clip(tile, 0, 255).astype(np.uint8)
    if lip:
        GD, GE, GH = H('#2f5422'), H('#3c6a28'), H('#6fa646')
        for x in range(48):
            X = x0 + x; d = lipd[X]
            tile[:d, x] = grass[:d, X]
            tile[d - 1, x] = GE; tile[d, x] = GD
            if (X % 5 == 0) or (X % 7 == 3): tile[d - 2, x] = GH
            # 그늘
            for k in (1, 2):
                if d + k < 48: tile[d + k, x] = (tile[d + k, x].astype(int) * (.55 if k == 1 else .78)).astype(np.uint8)
            if X in strands:
                for k in range(strands[X]):
                    if d + k < 48: tile[d + k, x] = GD if k < strands[X] - 1 else GE
        if not w: tile[:lipd[x0:x0 + 48].max(), 0] = (tile[:lipd[x0:x0 + 48].max(), 0] * .7).astype(np.uint8)
        if not e: tile[:lipd[x0:x0 + 48].max(), 47] = (tile[:lipd[x0:x0 + 48].max(), 47] * .65).astype(np.uint8)
    return tile


def cave_tile(world):
    tile = world[48:96, 0:48].copy().astype(float)
    rng = np.random.default_rng(351)
    ys, xs = np.mgrid[0:48, 0:48].astype(float)
    cx = 24
    jit = z(pnoise(48, 48, 4, 4, 353)) * 1.0
    dx = (xs + .5 - cx) / 14.0
    dy = (ys + .5 - 25) / 15.0
    inside = ((dx * dx + dy * dy) <= 1 + jit * .08) | ((ys >= 25) & (np.abs(xs + .5 - cx) <= 14 + jit * 1.0))
    inside &= ys >= 9
    # 가장자리 돌 테
    ring = np.zeros_like(inside)
    for oy, ox in [(-1, 0), (-2, 0), (0, -1), (0, 1), (-1, -1), (-1, 1), (-3, 0), (0, -2), (0, 2)]:
        ring |= np.roll(np.roll(inside, oy, 0), ox, 1)
    ring &= ~inside
    hl = ring & (xs < cx + 2)
    tile[ring] = tile[ring] * .8
    tile[hl & (ys < 30)] = np.minimum(tile[hl & (ys < 30)] * 1.35, 255)
    # 동굴 안 깊이
    dd = np.sqrt(((xs + .5 - cx) / 12) ** 2 + ((ys + .5 - 32) / 13) ** 2)
    dep = pal(['#3a3028', '#2a221b', '#1c1612', '#120e0b', '#0a0706'])
    li = np.clip((1.25 - dd) * 4.2, 0, 4).astype(int)
    inner = dep[li]
    # 왼쪽 안벽은 살짝 밝게
    lw = inside & (xs + .5 < cx - 10) & (ys > 16)
    inner[lw] = dep[np.maximum(li[lw] - 1, 0)]
    tile[inside] = inner[inside]
    # 바닥
    for y in range(42, 48):
        for x in range(48):
            if inside[y, x]: tile[y, x] = H('#1f1913') if (x + y) % 5 else H('#2c241c')
    for x in range(48):
        if not inside[46, x]: tile[46:, x] = tile[46:, x] * .6
    return np.clip(tile, 0, 255).astype(np.uint8)


def gen_cliffs():
    world, _ = cliff_world()
    grass = cliff_grass()
    lipd, strands = lip_profile()
    out = []
    for f1 in (0, 1):
        for f2 in (0, 1):
            for lip in (0, 1):
                for w in (0, 1):
                    for e in (0, 1):
                        for v in (0, 1, 2):
                            t = cliff_tile(world, grass, lipd, strands, f1, f2, lip, w, e, v)
                            save_rgb(t, f'tile/cliff_{f1}{f2}{lip}{w}{e}{v}.png'); out.append(1)
    save_rgb(cave_tile(world), 'tile/cave.png')
    return world, grass


# ───────────────────────── 돌담 ─────────────────────────
DS = pal(['#3f3b35', '#4e4a43', '#5f5a52', '#706b62', '#827c72', '#948e83', '#a69f94', '#b8b2a6', '#cac4b8'])
DMORT = H('#5a5145')


def dwall_maps():
    rng = np.random.default_rng(401)
    ptsT = [(rng.random() * 48, rng.random() * 48) for _ in range(34)]
    ptsF = []
    yy = 0
    while yy < 48:
        x = rng.random() * 10
        while x < 48:
            ptsF.append((x + rng.normal() * 1.2, yy + rng.normal() * 1.2)); x += 8 + rng.random() * 6
        yy += 6 + rng.random() * 2
    bT = voronoi(48, 48, ptsT, 1, 1, 48, 48)
    bF = voronoi(48, 48, ptsF, 1, 1.45, 48, 48)
    return bT, bF, rng.random(len(ptsT)), rng.random(len(ptsF))


def dwall_tile(n, s, w, e, maps):
    bT, bF, tT, tF = maps
    rng = np.random.default_rng(411)
    TOP0, FACE0, BOT = 14, 22, 41  # 윗면 14..21, 앞면 22..40 → 27px
    Tm = np.zeros((48, 48), bool)
    hz = w or e or (not n and not s)
    if hz:
        x0 = 0 if w else (12 if (n or s) else 5)
        x1 = 48 if e else (36 if (n or s) else 43)
        Tm[TOP0:FACE0, x0:x1] = True
    if n or s:
        Tm[0 if n else TOP0:48 if s else FACE0, 12:36] = True
    # 앞면: 윗면 아래쪽이 끝나는 곳
    Fm = np.zeros_like(Tm)
    for x in range(48):
        col = np.where(Tm[:, x])[0]
        if len(col) and col.max() < 47:
            yb = col.max() + 1
            Fm[yb:min(48, yb + (BOT - FACE0)), x] = True
    # 둥근 끝 (이어지지 않는 모서리 깎기)
    def cut(x, y):
        Tm[y, x] = False; Fm[y, x] = False
    if hz and not w and not (n or s):
        for (x, y) in [(5, TOP0), (6, TOP0), (5, TOP0 + 1), (5, BOT - 1)]: cut(x, y)
    if hz and not e and not (n or s):
        for (x, y) in [(42, TOP0), (41, TOP0), (42, TOP0 + 1), (42, BOT - 1)]: cut(x, y)
    if (n or s) and not n and not hz:
        for (x, y) in [(12, TOP0), (13, TOP0), (35, TOP0), (34, TOP0), (12, TOP0 + 1), (35, TOP0 + 1)]: cut(x, y)
    ys, xs = np.mgrid[0:48, 0:48]
    fine = rng.random((48, 48)); noise = z(pfbm(48, 48, [8, 4], 413, 48, 48))
    # 윗면 (둥근 돌 위에서 본 것)
    uT, dT, lT, rT = edges(bT, True, True)
    LT = 5.3 + (tT[bT] - .5) * 1.8 + noise * .3 + (fine - .5) * .5 + (uT | lT) * 1.2 - (dT | rT) * 1.0
    mortT = rT | dT
    # 앞면 (납작한 돌 쌓음)
    uF, dF, lF, rF = edges(bF, True, True)
    LF = 4.2 + (tF[bF] - .5) * 2.0 + noise * .3 + (fine - .5) * .5 + uF * 1.4 + lF * .5 - dF * .6
    mortF = rF | dF
    # 앞면 위·아래 명암
    depth = np.zeros((48, 48))
    for x in range(48):
        col = np.where(Fm[:, x])[0]
        if len(col):
            y0 = col.min()
            for y in col: depth[y, x] = y - y0
    LF -= np.clip((depth - 12) / 4, 0, 1.6)
    LF += np.where(depth == 0, -1.2, 0)  # 윗면 바로 아래 그늘
    rgb = np.zeros((48, 48, 3), np.uint8)
    rgb[Tm] = lv(np.clip(LT, 0, 8), DS)[Tm]
    rgb[Tm & mortT] = DMORT
    rgb[Fm] = lv(np.clip(LF, 0, 8), DS)[Fm]
    rgb[Fm & mortF] = (DMORT.astype(int) * .8).astype(np.uint8)
    # 기둥 옆면 명암 (남북 담의 왼쪽 밝게, 오른쪽 어둡게)
    if n or s:
        for y in range(48):
            if Tm[y, 12] and not (hz and TOP0 <= y < FACE0 and w): rgb[y, 12] = np.minimum(rgb[y, 12].astype(int) + 24, 255)
            if Tm[y, 35] and not (hz and TOP0 <= y < FACE0 and e): rgb[y, 35] = (rgb[y, 35] * .7).astype(np.uint8)
    # 이끼 윗면
    mn = pfbm(48, 48, [12, 6], 417, 48, 48)
    mm = Tm & (mn > .57)
    rgb[mm] = lv(np.clip(1.5 + (fine - .5) * 2.4 + (uT * 1.0), 0, 3), WMOSS)[mm]
    # 윗면 앞 가장자리 이끼 흘러내림
    for x in range(48):
        col = np.where(Fm[:, x])[0]
        if len(col) and mn[(col.min() + 3) % 48, x] > .55:
            for k in range(1 + int(fine[5, x] * 3)):
                yy = col.min() + k
                if Fm[yy, x]: rgb[yy, x] = WMOSS[1 if k else 2]
    # 앞면 아래 풀 한두 포기
    a = np.zeros((48, 48, 4), np.uint8); a[..., :3] = rgb; a[..., 3] = (Tm | Fm) * 255
    cv = from_array(a)
    outline(cv, f=-0.5)
    # 그림자
    base = Canvas(48, 48)
    for x in range(48):
        col = np.where(Fm[:, x])[0]
        if len(col):
            yb = col.max() + 2
            for k, al in enumerate((80, 60, 38)):
                if yb + k < 48: base.a[yb + k, x] = (0, 0, 0, al)
    if n or s:
        for y in range(48):
            if Tm[y, 35] or Fm[y, 35]:
                for k, al in enumerate((70, 45)):
                    xx = 37 + k
                    if xx < 48: base.a[y, xx] = (0, 0, 0, al)
    m = cv.a[..., 3] > 0; base.a[m] = cv.a[m]
    return base


def gen_dwalls():
    maps = dwall_maps()
    for n in (0, 1):
        for s in (0, 1):
            for w in (0, 1):
                for e in (0, 1):
                    dwall_tile(n, s, w, e, maps).save(f'tile/dwall_{n}{s}{w}{e}.png')


# ───────────────────────── 포털 ─────────────────────────
def portal_frames():
    frames = []
    ys, xs = np.mgrid[0:48, 0:48].astype(float)
    cx, cy = 24, 33
    for f in range(4):
        a = np.zeros((48, 48, 4), np.uint8)
        pulse = [0, .6, 1, .6][f]
        rx, ry = 16 + pulse * .6, 7 + pulse * .3
        d = np.sqrt(((xs + .5 - cx) / rx) ** 2 + ((ys + .5 - cy) / ry) ** 2)
        def put(mask, col, al):
            c = hexc(col)
            m = mask & (a[..., 3] < al)
            a[m] = c[:3] + (al,)
        put(d < 1.0, '#ffd870', 40)  # 안쪽 은은한 빛
        # 빛기둥
        for i, bx in enumerate([16, 21, 26, 31]):
            hgt = 14 + ((i * 7 + f * 5) % 12)
            x = bx + (f + i) % 2
            for y in range(cy - hgt, cy + 2):
                t = (cy - y) / hgt
                if 0 <= y < 48: put((xs == x) & (ys == y), '#ffe9a0', int(110 * (1 - t)))
        put((d > 1.32) & (d < 1.55), '#e0a020', 45)
        put((d > 1.12) & (d <= 1.32), '#f0b830', 110)
        put((d > .88) & (d <= 1.12), '#ffd040', 220)
        ring = (d > .93) & (d <= 1.07)
        # 링 위 밝은 조각 (돌아감)
        ang = np.arctan2((ys + .5 - cy) / ry, (xs + .5 - cx) / rx)
        hot = ring & (np.cos(3 * ang - f * np.pi / 6 * 2) > .55)
        put(hot, '#fff6c8', 255)
        put(ring & ~hot, '#ffe070', 235)
        # 반짝이 (궤도)
        for k in range(5):
            th = k * 2 * np.pi / 5 + f * (2 * np.pi / 5) / 4
            sx, sy = int(round(cx + np.cos(th) * rx * .95)), int(round(cy + np.sin(th) * ry * .95 - 4 - ((k + f) % 3) * 3))
            big = (k + f) % 2 == 0
            for (dx, dy) in ([(0, 0), (1, 0), (-1, 0), (0, 1), (0, -1), (2, 0), (-2, 0), (0, -2), (0, 2)] if big else [(0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)]):
                x, y = sx + dx, sy + dy
                if 0 <= x < 48 and 0 <= y < 48:
                    c = '#ffffff' if (dx, dy) == (0, 0) else '#fff0a0'
                    al = 255 if (dx, dy) == (0, 0) else (200 if abs(dx) + abs(dy) == 1 else 130)
                    if a[y, x, 3] < al: a[y, x] = hexc(c)[:3] + (al,)
        # 떠오르는 알갱이
        for k in range(6):
            mx = 14 + (k * 7) % 21
            my = cy - 4 - ((f * 4 + k * 9) % 22)
            if 0 <= my < 48: a[my, mx] = hexc('#fff3b0')[:3] + (230 - ((f * 4 + k * 9) % 22) * 6,)
        frames.append(from_array(a))
    for i, fr in enumerate(frames): fr.save(f'tile/portal_{i}.png')
    return frames


# ───────────────────────── 실행 ─────────────────────────
def main():
    import time
    t0 = time.time()
    G = {}
    for name, fn in [('grass', ground_grass), ('road', ground_road), ('pave', ground_pave), ('yard', ground_yard),
                     ('sand', ground_sand), ('field', ground_field), ('paddy', ground_paddy), ('water', ground_water)]:
        G[name] = fn(); save_rgb(G[name], f'ground/{name}.png')
    print('ground', round(time.time() - t0, 1))
    for i in range(3): flower_tile(500 + i * 13).save(f'tile/flower_{i}.png')
    for i in range(2): tallgrass_tile(600 + i).save(f'tile/tallgrass_{i}.png')
    for i in range(2): rock_tile(700 + i * 5, i == 1).save(f'tile/rock_{i}.png')
    fence_tile().save('tile/fence.png')
    save_rgb(bridge_tile(0), 'tile/bridge_h.png')
    save_rgb(bridge_v_tile(), 'tile/bridge_v.png')
    gen_walls(); print('walls', round(time.time() - t0, 1))
    gen_cliffs(); print('cliffs', round(time.time() - t0, 1))
    gen_dwalls(); portal_frames()
    print('done', round(time.time() - t0, 1))


if __name__ == '__main__':
    main()
