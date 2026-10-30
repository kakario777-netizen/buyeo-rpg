"""부여전기 소품·자연물 그림 (godot/img/obj/*.png)

실행: python3 art/gen_props.py   (저장소 루트 또는 art 폴더 어디서든)
방식: 작은 '장면(Sc)'에 재질 번호 + 밝기값을 칠한 뒤(구·원기둥·회전체 음영, 빛은 왼쪽 위),
      재질별 색 단계(ramp)로 양자화 → 외곽선(lib.outline) → 바닥 그림자 합성.
"""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
from PIL import ImageDraw

_l = np.array([-0.55, -0.7, 0.45]); LX, LY, LZ = _l / np.linalg.norm(_l)
R = lambda s: np.random.default_rng(s)


def noise2(w, h, cx, cy, seed=0):
    """비등방 값 잡음 (cx×cy 격자)"""
    rng = np.random.default_rng(seed)
    g = rng.random((h // cy + 3, w // cx + 3))
    ys, xs = np.mgrid[0:h, 0:w].astype(float)
    fx, fy = xs / cx, ys / cy
    i, j = fx.astype(int), fy.astype(int); u, v = fx - i, fy - j
    u, v = u * u * (3 - 2 * u), v * v * (3 - 2 * v)
    return g[j, i] * (1 - u) * (1 - v) + g[j, i + 1] * u * (1 - v) + g[j + 1, i] * (1 - u) * v + g[j + 1, i + 1] * u * v


class Sc:
    """재질(m) + 밝기(v) 장면"""
    def __init__(s, w, h):
        s.w, s.h = w, h
        s.m = np.zeros((h, w), int); s.v = np.zeros((h, w)); s.ids = {}
        s.Y, s.X = np.mgrid[0:h, 0:w].astype(float) + .5

    def mid(s, name):
        if name not in s.ids: s.ids[name] = len(s.ids) + 1
        return s.ids[name]

    def put(s, mask, val, mat, under=False):
        k = s.mid(mat)
        if under: mask = mask & (s.m == 0)
        s.m[mask] = k
        s.v[mask] = (val[mask] if isinstance(val, np.ndarray) else val)

    def lam(s, nx, ny, nz):
        n = np.sqrt(nx * nx + ny * ny + nz * nz) + 1e-9
        return np.clip((nx * LX + ny * LY + nz * LZ) / n, 0, 1)

    def blob(s, cx, cy, rx, ry, mat, lobes=0, jag=0., ph=0., amb=.2, lift=0., gain=1., under=False, clip=None):
        dx, dy = (s.X - cx) / rx, (s.Y - cy) / ry
        d = np.sqrt(dx * dx + dy * dy)
        rr = 1.
        if lobes: rr = 1 - jag * np.abs(np.sin(lobes * np.arctan2(dy, dx) / 2 + ph))
        mask = d < rr
        if clip is not None: mask &= clip
        nz = np.sqrt(np.clip(1 - (d / np.maximum(rr, .01)) ** 2, 0, 1))
        val = amb + (1 - amb) * s.lam(dx, dy, nz) * gain + lift
        s.put(mask, val, mat, under)
        return mask

    def tube(s, pts, mat, amb=.2, lift=0., gain=1., under=False, flat=0.):
        """pts: [(x,y,굵기)...] 굵기가 변하는 원기둥 선"""
        for (x0, y0, w0), (x1, y1, w1) in zip(pts[:-1], pts[1:]):
            vx, vy = x1 - x0, y1 - y0; L2 = vx * vx + vy * vy + 1e-9; L = math.sqrt(L2)
            t = np.clip(((s.X - x0) * vx + (s.Y - y0) * vy) / L2, 0, 1)
            px, py = x0 + vx * t, y0 + vy * t
            r = (w0 + (w1 - w0) * t) / 2
            ex, ey = s.X - px, s.Y - py
            d = np.sqrt(ex * ex + ey * ey)
            mask = d <= r
            nx, ny = -vy / L, vx / L  # 수직
            sd = (ex * nx + ey * ny) / np.maximum(r, .01)
            sd = np.clip(sd, -1, 1)
            nz = np.sqrt(1 - sd * sd) + flat
            val = amb + (1 - amb) * s.lam(sd * nx, sd * ny, nz) * gain + lift
            s.put(mask, val, mat, under)

    def lathe(s, cx, ytop, ybot, prof, mat, amb=.2, lift=0., gain=1., under=False, tilt=0.):
        """회전체: prof(t) = 반폭 (t=0 바닥, 1 꼭대기)"""
        H = ybot - ytop
        t = np.clip((ybot - s.Y) / H, 0, 1)
        hw = np.vectorize(prof)(t) if False else prof(t)
        hw2 = prof(np.clip(t + 1 / H, 0, 1))
        dr = (hw - hw2)  # 아래로 갈수록 넓어지면 + → 위를 향함
        nx = (s.X - cx) / np.maximum(hw, .01)
        mask = (np.abs(nx) < 1) & (s.Y >= ytop) & (s.Y <= ybot)
        nx = np.clip(nx, -1, 1); nz0 = np.sqrt(1 - nx * nx)
        val = amb + (1 - amb) * s.lam(nx, -dr * 1.6 * nz0 - tilt * nz0, nz0) * gain + lift
        s.put(mask, val, mat, under)
        return mask

    def poly(s, pts, mat, val, under=False):
        im = Image.new('L', (s.w, s.h), 0); ImageDraw.Draw(im).polygon([tuple(p) for p in pts], fill=1)
        mask = np.array(im) > 0
        s.put(mask, val if not callable(val) else val(s.X, s.Y), mat, under)
        return mask

    def rect(s, x, y, w, h, mat, val, under=False):
        mask = (s.X >= x) & (s.X < x + w) & (s.Y >= y) & (s.Y < y + h)
        s.put(mask, val if not callable(val) else val(s.X, s.Y), mat, under)
        return mask

    def mark(s, x, y, mat, val, need=None):
        x, y = int(x), int(y)
        if 0 <= x < s.w and 0 <= y < s.h and s.m[y, x] == s.ids.get(mat, -1):
            if need is None or s.v[y, x] > need: s.v[y, x] = val

    def sparkle(s, mat, n, seed, hi=1.05, lo=-.1, thr_hi=.62, thr_lo=.35, shape=((0, 0), (1, 0))):
        """잎 질감: 밝은 곳엔 밝은 잎 조각, 어두운 곳엔 어두운 틈"""
        k = s.ids.get(mat); rng = R(seed)
        if not k: return
        ys, xs = np.nonzero(s.m == k)
        if not len(ys): return
        for i in rng.integers(0, len(ys), n):
            y, x = ys[i], xs[i]; v = s.v[y, x]
            if v > thr_hi: nv = hi
            elif v < thr_lo: nv = lo
            else: continue
            for dx, dy in shape:
                xx, yy = x + dx, y + dy
                if 0 <= xx < s.w and 0 <= yy < s.h and s.m[yy, xx] == k: s.v[yy, xx] = nv


def colorize(sc, mats):
    cv = Canvas(sc.w, sc.h); B = bayer(sc.w, sc.h)
    for name, spec in mats.items():
        k = sc.ids.get(name)
        if not k: continue
        mask = sc.m == k
        if not mask.any(): continue
        cols = np.array([hexc(c) if isinstance(c, str) else c for c in spec['c']], np.uint8)
        v = sc.v.copy()
        if spec.get('n'):
            cx, cy = spec.get('cell', (2, 2))
            v = v + (noise2(sc.w, sc.h, cx, cy, spec.get('seed', k * 7)) - .5) * spec['n']
        if spec.get('d'): v = v + (B - .5) * spec['d'] / len(cols)
        idx = np.clip((v * len(cols)).astype(int), 0, len(cols) - 1)
        cv.a[mask] = cols[idx][mask]
    return cv


def shadow_layer(w, h, ells, a_in=88, a_out=52):
    out = np.zeros((h, w, 4), np.uint8)
    Y, X = np.mgrid[0:h, 0:w] + .5
    mo, mi = np.zeros((h, w), bool), np.zeros((h, w), bool)
    for cx, cy, rx, ry in ells:
        d = ((X - cx) / rx) ** 2 + ((Y - cy) / ry) ** 2
        mo |= d <= 1; mi |= d <= .55
    out[mo] = (0, 0, 0, a_out); out[mi] = (0, 0, 0, a_in)
    return out


def finish(name, sc, mats, shadow=(), pre=None, post=None, ol=True, a_in=88, a_out=52):
    cv = colorize(sc, mats)
    if pre: pre(cv)
    if ol: outline(cv)
    if post: post(cv)
    out = Canvas(sc.w, sc.h)
    out.a = shadow_layer(sc.w, sc.h, shadow, a_in, a_out)
    m = cv.a[:, :, 3] > 0
    out.a[m] = cv.a[m]
    out.save('obj/' + name + '.png')
    print('  obj/%s.png %dx%d' % (name, sc.w, sc.h))
    return out


# ───────────── 색 단계 ─────────────
C = dict(
    leaf=['#16301f', '#1f4428', '#2b5a2e', '#3c7234', '#558a3c', '#78a64a', '#a4c464'],
    pineL=['#132b25', '#1a3b2e', '#245035', '#31663c', '#467e44', '#68984e', '#94b862'],
    pineD=['#0e211e', '#143026', '#1b3f2e', '#245236', '#32663e', '#4a7c48', '#6c9656'],
    redbark=['#3a1a12', '#57281a', '#7a3a24', '#9c4e2e', '#bb6a3e', '#d48a56'],
    bark=['#2a1a10', '#3f2817', '#57391f', '#704c2a', '#8b6238', '#a77c4c'],
    oldbark=['#231812', '#35251a', '#4a3424', '#5f4530', '#77593e', '#917252'],
    dead=['#29221d', '#3b322a', '#4f443a', '#655849', '#7e6f5d', '#9a8a74'],
    wood=['#3f2615', '#5a381f', '#77502c', '#94683a', '#b2844e', '#cca068'],
    grain=['#8a6036', '#a67c4a', '#bf955c', '#d4ad72', '#e6c690'],
    stone=['#34322f', '#4b4945', '#64615b', '#7e7b73', '#99968d', '#b6b3a9', '#d0cdc2'],
    moss=['#26391c', '#355024', '#4a682c', '#628236', '#7e9c44', '#9cb456'],
    straw=['#5e4518', '#7e5f22', '#a0802e', '#c19e40', '#dcbc5e', '#efd88a'],
    rope=['#6a5326', '#94783c', '#bda05a', '#dcc685'],
    onggi=['#170d08', '#24150d', '#352014', '#4a2d1b', '#623d24', '#7d5232'],
    water=['#1b406a', '#24548a', '#2f6ba6', '#3f86c0', '#5e9fd6', '#8ec0ea', '#cde7f8'],
    white=['#8f8a80', '#b5b0a4', '#d4d0c4', '#ebe7dc', '#fbf9f2'],
    iron=['#1a1a1e', '#2a2a30', '#3b3c44', '#52545e', '#6e717c'],
)
M = lambda name, n=0., cell=(2, 2), d=0., seed=None, c=None: dict(c=c or C[name], n=n, cell=cell, d=d, **({'seed': seed} if seed is not None else {}))


# ───────────── 나무 ─────────────
def canopy(sc, cx, cy, rx, ry, n, mat, seed, rmin, rmax, lobes=9, jag=.2, lift=0., back=True, ybias=0.):
    rng = R(seed)
    if back:
        sc.blob(cx, cy + ry * .05, rx * .95, ry * .92, mat, lobes=17, jag=.1, ph=rng.random() * 6, amb=.05, lift=-.22 + lift)
    pts = []
    tries = 0
    while len(pts) < n and tries < 5000:
        tries += 1
        a, rr = rng.random() * 2 * math.pi, math.sqrt(rng.random())
        px, py = cx + math.cos(a) * rr * rx * .82, cy + math.sin(a) * rr * ry * .8 + ybias
        edge = rr
        r = rmax - (rmax - rmin) * edge * rng.random()
        if any((px - q[0]) ** 2 + (py - q[1]) ** 2 < (r * .55) ** 2 for q in pts): continue
        pts.append((px, py, r))
    pts.sort(key=lambda p: p[1] + p[2] * .3)
    for px, py, r in pts:
        L = lift + .12 - .26 * (py - cy) / ry - .1 * (px - cx) / rx
        sc.blob(px, py, r, r * .86, mat, lobes=lobes, jag=jag, ph=rng.random() * 6, amb=.12, lift=L)
    return pts


def redpine(name, seed):
    """소나무: 휜 붉은 줄기 + 납작한 솔잎 덩어리(층층 우산)"""
    W, H = 48, 96; sc = Sc(W, H); rng = R(seed)
    lm = 'leaf'
    sc.tube([(25, 94, 9), (23, 86, 7), (21, 76, 6), (22.5, 64, 5.5), (26, 52, 4.5), (25.5, 40, 3.5), (23, 26, 2.5), (23.5, 12, 1.6)], 'bark', amb=.15)
    pads = [(23.5, 8, 7), (15, 16, 10), (32, 18, 10), (24, 26, 12), (11, 34, 10), (36, 33, 11), (21, 41, 13), (36, 48, 11), (11, 51, 10), (26, 57, 14)]
    br = {1: (23.5, 20), 2: (24, 24), 4: (24, 38), 5: (26, 40), 7: (26, 52), 8: (22, 58)}
    for i, (sx, sy) in br.items():
        px, py, hw = pads[i]
        sc.tube([(sx, sy, 2.4), ((sx + px) / 2, (sy + py) / 2 + 2, 2), (px, py + 1, 1.4)], 'bark', amb=.15)
    clumps = []
    for i, (px, py, hw) in enumerate(pads):
        lt = .14 - .26 * py / 60 - .08 * (px - 24) / 20
        n = max(2, int(hw / 3.2))
        for k, x in enumerate(np.linspace(px - hw + 4, px + hw - 4, n)):
            x += rng.uniform(-1, 1)
            r = rng.uniform(5.2, 6.6)
            clumps.append((x, py - 1.2 + abs(x - px) / hw * 2 + rng.uniform(-1, 1), r, r * .66, lt))
        sc.blob(px, py + 1.5, hw, 3.8, lm, amb=0, lift=lt - .32, under=True) if False else None
    for (x, y, rx, ry, lt) in clumps:
        sc.blob(x, y, rx, ry, lm, lobes=9, jag=.28, ph=rng.random() * 6, amb=.12, lift=lt)
    for (px, py, hw) in pads:
        sc.blob(px, py + 2.2, hw - .5, 4.4, lm, amb=0, lift=-.32, under=True)
    for (x, y, rx, ry, lt) in clumps:
        for k in range(3):
            bx, by = x - rx * rng.uniform(.0, .6), y - ry * rng.uniform(.1, .6)
            for i in range(3):
                sc.mark(bx - i, by + i * .7, lm, 1.0, need=.42)
                sc.mark(bx + 2 + i, by + i * .7, lm, .78, need=.42)
    sc.sparkle(lm, 90, seed + 1)
    # 껍질: 아래는 회갈색 거북등, 위는 붉은색
    k = sc.ids['bark']; nz = noise2(W, H, 3, 2, 5)
    low = (sc.m == k) & (sc.Y > 72)
    sc.m[low] = sc.mid('bark2')
    kk = sc.ids['bark2']; sc.v[(sc.m == kk) & (nz < .3)] -= .3
    mats = {lm: M('pineL', n=.18), 'bark': M('redbark', n=.35, cell=(2, 3)),
            'bark2': M('x', c=['#2e1e18', '#46302a', '#5e4236', '#7a5646', '#966a54', '#b08470'], n=.35, cell=(2, 2))}
    finish(name, sc, mats, shadow=[(25, 92, 15, 4.5)])


def pine(name, dark, seed):
    W, H = 48, 96; sc = Sc(W, H); rng = R(seed)
    lm = 'leaf'
    if not dark:
        sc.tube([(24, 94, 9), (23, 86, 7), (24.5, 74, 6), (26, 60, 5), (24.5, 44, 4), (24, 20, 2.5)], 'bark', amb=.15)
        sc.tube([(25.5, 62, 3), (34, 56, 2)], 'bark', amb=.15); sc.tube([(25, 50, 2.6), (15, 44, 1.8)], 'bark', amb=.15)
        sc.tube([(24.5, 38, 2), (31, 32, 1.5)], 'bark', amb=.15)
        tiers = [(9, 6, 1), (19, 10, 2), (30, 14, 3), (42, 18, 3), (54, 21, 4)]
    else:
        sc.tube([(24, 94, 8), (24, 84, 6), (24, 60, 5), (24, 30, 3), (24, 10, 2)], 'bark', amb=.15)
        tiers = [(8, 5, 1), (16, 8, 2), (25, 11, 2), (35, 14, 3), (46, 17, 3), (58, 21, 4)]
    nt = len(tiers)
    # 뒤 채움 (층 사이를 어둡게 메움)
    clumps = []
    for ti, (ty, hw, n) in enumerate(tiers):
        lt = .16 - ti * (.3 / nt)
        clumps.append((24 + rng.uniform(-1, 1), ty - 2, hw * .55 + 2.5, 4.2, lt + .04))
        xs = np.linspace(24 - hw + 4.5, 24 + hw - 4.5, n + 1) if n else []
        for x in xs:
            x += rng.uniform(-1.5, 1.5)
            r = rng.uniform(5, 6.5) + ti * .25
            clumps.append((x, ty + 1.5 + abs(x - 24) / hw * 2.5 + rng.uniform(-1, 1), r, r * .6, lt - .1 * (x - 24) / hw))
    for (x, y, rx, ry, lt) in clumps:
        sc.blob(x, y, rx, ry, lm, lobes=9, jag=.26, ph=rng.random() * 6, amb=.12, lift=lt)
    for ti, (ty, hw, n) in enumerate(tiers):
        sc.blob(24, ty + 2, hw * (.8 if not dark else .9), 5.5, lm, amb=0, lift=-.3, under=True)
    sc.blob(24, 3.5, 2.6, 3.5, lm, lobes=5, jag=.2, amb=.2, lift=.15)
    # 솔잎 다발 결: 밝은 쪽에 짧은 사선
    for (x, y, rx, ry, lt) in clumps:
        for k in range(3):
            bx, by = x - rx * rng.uniform(.1, .6), y - ry * rng.uniform(.0, .5)
            for i in range(3):
                sc.mark(bx - i, by + i * .7, lm, 1.0, need=.42)
                sc.mark(bx + 2 + i, by + i * .7, lm, .78, need=.42)
        for k in range(2):
            bx, by = x + rx * rng.uniform(.0, .6), y + ry * rng.uniform(.3, .7)
            sc.mark(bx, by, lm, .05); sc.mark(bx + 1, by - 1, lm, .05)
    sc.sparkle(lm, 120, seed + 1)
    mats = {lm: M('pineD' if dark else 'pineL', n=.18, cell=(2, 2)), 'bark': M('redbark' if not dark else 'bark', n=.4, cell=(2, 3))}
    finish(name, sc, mats, shadow=[(24, 92, 15, 4.5)])


def oak():
    W, H = 54, 90; sc = Sc(W, H); rng = R(31)
    sc.tube([(27, 88, 11), (27, 78, 8), (26.5, 64, 7), (25, 50, 5)], 'bark', amb=.15)
    sc.tube([(26, 62, 4), (36, 48, 2.5)], 'bark', amb=.15); sc.tube([(26, 58, 3.5), (16, 47, 2.5)], 'bark', amb=.15)
    sc.blob(20.5, 87, 4, 2.2, 'bark', amb=.3); sc.blob(33.5, 87, 4, 2.2, 'bark', amb=.15)
    # 나무 껍질 세로 결
    nzb = noise2(W, H, 1, 5, 2); kb = sc.ids['bark']
    sc.v[(sc.m == kb) & (nzb < .28)] -= .22
    canopy(sc, 27, 31, 25, 28, 17, 'leaf', 7, 6, 10.5, lobes=9, jag=.2)
    # 아래쪽 틈 사이로 가지 보이게
    sc.tube([(27, 62, 4), (31, 54, 3)], 'bark', amb=.1, lift=-.15, under=False) if False else None
    sc.sparkle('leaf', 260, 8, shape=((0, 0), (1, 0), (0, -1)))
    mats = {'leaf': M('leaf', n=.16), 'bark': M('bark', n=.35, cell=(1, 4))}
    finish('oak', sc, mats, shadow=[(27, 86, 18, 4.5)])


def deadtree():
    W, H = 48, 90; sc = Sc(W, H); rng = R(5)
    T = lambda pts, a=.15: sc.tube(pts, 'dead', amb=a)
    T([(24, 89, 10), (23, 78, 7), (24.5, 62, 5.5), (23, 46, 4.5), (24, 30, 3), (22, 16, 2), (23, 8, 1)])
    T([(24, 60, 4), (30, 52, 3), (36, 40, 2.2), (40, 30, 1.6), (42, 24, 1)])
    T([(36, 41, 2), (44, 38, 1.2)])
    T([(23.5, 50, 3.6), (16, 42, 2.6), (10, 30, 1.8), (6, 22, 1)])
    T([(13, 37, 2), (5, 36, 1.2)])
    T([(23, 34, 2.6), (28, 24, 1.8), (31, 14, 1.2), (30, 9, 1)])
    T([(10, 30, 1.6), (13, 22, 1)])
    T([(28, 24, 1.4), (34, 21, 1)])
    T([(22, 22, 1.6), (16, 14, 1.2), (14, 8, 1)])
    # 부러진 가지 그루터기, 뿌리
    sc.blob(18.5, 87.5, 4.5, 2.2, 'dead', amb=.3); sc.blob(30, 87.5, 4.5, 2.2, 'dead', amb=.1)
    T([(19, 70, 2.4), (14, 67, 2)])
    # 갈라진 틈·옹이
    for y in range(52, 87):
        if y % 9 < 6: sc.mark(25 + (y // 9) % 2, y, 'dead', .08)
    sc.blob(22, 72, 1.6, 2, 'knot', amb=0)
    mats = {'dead': M('dead', n=.35, cell=(1, 3)), 'knot': M('dead', c=['#1e1814'])}
    finish('deadtree', sc, mats, shadow=[(24, 87, 14, 4)])


def bigtree():
    W, H = 168, 186; sc = Sc(W, H); rng = R(77)
    BT = 'obark'
    # 줄기·뿌리 (울퉁불퉁)
    sc.tube([(84, 182, 40), (82, 165, 32), (84, 140, 28), (86, 120, 26), (84, 100, 24)], BT, amb=.18)
    sc.tube([(62, 183, 10), (70, 172, 14), (78, 160, 12)], BT, amb=.2)
    sc.tube([(108, 183, 10), (100, 172, 14), (92, 160, 12)], BT, amb=.15)
    sc.tube([(50, 184, 5), (60, 180, 7), (68, 174, 8)], BT, amb=.2)
    sc.tube([(120, 184, 5), (110, 180, 7), (102, 174, 8)], BT, amb=.15)
    sc.blob(78, 150, 9, 12, BT, amb=.25, lift=.04)  # 혹
    sc.blob(95, 128, 7, 9, BT, amb=.15)
    # 큰 가지
    sc.tube([(82, 112, 18), (64, 96, 14), (44, 84, 10), (24, 80, 6), (12, 82, 4)], BT, amb=.18)
    sc.tube([(88, 108, 18), (108, 94, 13), (130, 86, 9), (150, 84, 5), (160, 86, 3)], BT, amb=.18)
    sc.tube([(84, 104, 16), (80, 80, 12), (74, 56, 8)], BT, amb=.18)
    sc.tube([(86, 100, 12), (98, 74, 9), (104, 50, 6)], BT, amb=.18)
    # 수관
    rngp = R(3)
    canopy(sc, 84, 52, 80, 48, 34, 'leaf', 21, 11, 19, lobes=11, jag=.17, ybias=0)
    # 수관 아래로 처진 가지 다시 앞에 (낮은 가지)
    sc.tube([(70, 104, 9), (50, 96, 6), (30, 94, 4), (18, 98, 2.5)], BT, amb=.2, lift=-.05)
    sc.tube([(98, 103, 9), (120, 97, 6), (140, 96, 4), (152, 100, 2.5)], BT, amb=.2, lift=-.05)
    # 아래 가지 끝 잎 덩어리
    for (x, y, r) in [(15, 95, 7.5), (27, 98, 6), (153, 96, 7.5), (141, 99, 6)]:
        sc.blob(x, y, r, r * .8, 'leaf', lobes=9, jag=.2, ph=rngp.random() * 6, amb=.12, lift=-.12)
    # 껍질 결 (세로 골)
    nz = noise2(W, H, 2, 6, 9)
    k = sc.ids[BT]; m = (sc.m == k) & (nz < .3) & (sc.Y > 100)
    sc.v[m] -= .28
    m2 = (sc.m == k) & (nz > .78) & (sc.Y > 100); sc.v[m2] += .15
    # 옹이 구멍
    sc.blob(92, 146, 3.5, 5, 'hole', amb=0); sc.blob(91.5, 145.5, 2.4, 3.8, 'hole2', amb=0)
    # 금줄 (새끼줄) - 줄기를 감싸는 곡선
    def ropeband(y0, x0, x1, sag):
        for x in range(int(x0), int(x1) + 1):
            t = (x - x0) / (x1 - x0)
            yy = y0 + sag * math.sin(t * math.pi)
            for dy in range(3):
                v = .9 if ((x + dy * 2) % 4 < 2) else .45
                if dy == 2: v -= .3
                sc.m[int(yy) + dy, x] = sc.mid('rope'); sc.v[int(yy) + dy, x] = v
    ropeband(138, 67, 101, 5)
    sc.sparkle('leaf', 1100, 22, shape=((0, 0), (1, 0), (0, -1)))
    mats = {'leaf': M('leaf', n=.14), BT: M('oldbark', n=.3, cell=(1, 3)), 'rope': M('rope'),
            'hole': M('x', c=['#1a120c']), 'hole2': M('x', c=['#0e0906'])}

    def pre(cv):
        # 금줄 종이 (흰 지그재그 시데)
        for i, x in enumerate(range(70, 100, 6)):
            t = (x - 67) / 34; yy = int(138 + 5 * math.sin(t * math.pi)) + 3
            pts = [(0, 0), (2, 0), (2, 3), (0, 3), (0, 6), (2, 6), (2, 9)]
            for j in range(10):
                c = '#fbf9f2' if j % 3 else '#dcd6c4'
                xx = x + (1 if (j // 3) % 2 else 0)
                cv.px(xx, yy + j, c); cv.px(xx + 1, yy + j, '#e8e4d8' if j % 3 else '#c8c2b0')
            # 솔가지/숯 대신 짚 끝
            cv.px(x + 3, yy, '#94783c'); cv.px(x + 3, yy + 1, '#bda05a')
        # 색 천 조각 (낮은 가지에 매단)
        cols = ['#c0392b', '#e0b830', '#2f6db0', '#3f8a4e', '#f4f0e6', '#c0392b', '#e0b830', '#2f6db0', '#3f8a4e', '#f4f0e6']
        spots = [(28, 95), (40, 96), (52, 96), (62, 99), (34, 95), (106, 98), (116, 97), (128, 96), (140, 96), (122, 97)]
        rr = R(4)
        for (x, y), c in zip(spots, cols):
            L = 12 + int(rr.integers(0, 9)); wv = rr.random() * 6
            base = hexc(c)
            for j in range(L):
                ox = int(round(math.sin(j * .3 + wv) * (j / L) * 1.6))
                for i in range(3):
                    f = .18 if i == 0 else (-.25 if i == 2 else 0)
                    if j > L - 3 and i == 2 and j % 2: continue
                    cv.px(x + i + ox, y + j, shade(base, f - (0.12 if j % 4 == 3 else 0)))
            cv.px(x, y - 1, '#3a2410'); cv.px(x + 1, y - 1, '#3a2410'); cv.px(x + 2, y - 1, '#3a2410')
        # 뿌리 앞 작은 돌
    finish('bigtree', sc, mats, shadow=[(84, 180, 62, 6.5), (84, 178, 30, 5)], pre=pre)


def bush():
    W, H = 48, 48; sc = Sc(W, H)
    canopy(sc, 24, 30, 21, 14, 9, 'leaf', 41, 6, 8.5, lobes=9, jag=.2)
    sc.sparkle('leaf', 120, 42, shape=((0, 0), (1, 0), (0, -1)))
    mats = {'leaf': M('leaf', n=.16)}

    def pre(cv):
        for x, y in [(14, 26), (30, 22), (35, 33), (21, 36), (26, 29), (10, 34)]:
            for dx, dy, c in [(0, 0, '#b8282a'), (1, 0, '#d8443c'), (0, 1, '#8e1c22'), (1, 1, '#b8282a'), (0, -1, '#d8443c'), (1, -1, '#f08a72')]:
                cv.px(x + dx, y + dy, c)
            cv.px(x, y - 1, '#ffd0b8')
    finish('bush', sc, mats, shadow=[(24, 43, 20, 4.5)], pre=pre)


def stump():
    W, H = 48, 42; sc = Sc(W, H)
    sc.lathe(24, 15, 34, lambda t: 13 + 2.5 * (1 - t) ** 3, 'bark', amb=.15)
    sc.blob(24, 34, 15, 4, 'bark', amb=.15, lift=-.1, under=True)
    for (x, w0) in [(9, 6), (39, 6)]:
        sc.tube([(x + (24 - x) * .3, 30, w0), (x, 36, 4), (x - (1 if x < 24 else -1) * 3, 38, 2.5)], 'bark', amb=.15)
    sc.tube([(20, 34, 5), (18, 39, 3)], 'bark', amb=.2)
    # 윗면 나이테
    top = sc.blob(24, 15, 13, 5, 'grain', amb=.4)
    k = sc.ids['grain']
    d = np.sqrt(((sc.X - 24.5) / 13) ** 2 + ((sc.Y - 15.2) / 5) ** 2)
    ring = (np.floor(d * 6.5 + .2 * np.sin(sc.X * .8)) % 2 == 0)
    sc.v[(sc.m == k) & ring] -= .22
    sc.v[(sc.m == k) & (d < .18)] = .1
    sc.v[(sc.m == k) & (d > .86)] = .05  # 껍질 테두리
    # 갈라짐
    for i in range(6): sc.mark(26 + i, 14 + i * .45, 'grain', .02)
    for y in range(18, 33):
        if y % 5 < 3: sc.mark(17 + (y // 5), y, 'bark', .05); sc.mark(29, y, 'bark', .1)
    mats = {'bark': M('bark', n=.35, cell=(1, 3)), 'grain': M('grain', n=.1)}
    finish('stump', sc, mats, shadow=[(24, 37, 19, 4.5)])


def log():
    W, H = 96, 42; sc = Sc(W, H); rng = R(12)
    # 가로 원기둥
    sc.tube([(9, 25, 19), (84, 24, 21)], 'bark', amb=.15)
    # 부러진 왼쪽 끝 (들쭉날쭉)
    for y in range(14, 36):
        cut = 8 + int(abs(math.sin(y * 1.3)) * 4)
        sc.m[y, :cut] = 0
    sc.poly([(7, 18), (12, 15), (11, 22), (14, 27), (9, 33), (7, 28)], 'grain', .55)
    # 오른쪽 단면
    sc.blob(85, 24, 6, 10.5, 'grain', amb=.45)
    k = sc.ids['grain']
    d = np.sqrt(((sc.X - 85.5) / 6) ** 2 + ((sc.Y - 24) / 10.5) ** 2)
    ring = np.floor(d * 5) % 2 == 0
    mm = (sc.m == k) & (sc.X > 78)
    sc.v[mm & ring] -= .2; sc.v[mm & (d > .85)] = .08
    # 가지 그루터기
    sc.tube([(40, 17, 5), (36, 9, 3.5)], 'bark', amb=.2)
    sc.blob(35.5, 8.5, 2, 1.2, 'grain', amb=.5)
    # 껍질 가로 결
    nz = noise2(W, H, 6, 1, 3); kb = sc.ids['bark']
    sc.v[(sc.m == kb) & (nz < .28)] -= .25
    # 이끼 (위쪽)
    mn = noise2(W, H, 5, 3, 8)
    mm = (sc.m == kb) & (sc.Y < 22 - 3 * (mn - .5)) & (mn > .45)
    sc.m[mm] = sc.mid('moss'); sc.v[mm] = .5 + (24 - sc.Y[mm]) * .05 + (mn[mm] - .5)
    mats = {'bark': M('bark', n=.3, cell=(3, 1)), 'grain': M('grain', n=.1), 'moss': M('moss', n=.3)}

    def pre(cv):
        for x, y in [(52, 13), (60, 12), (24, 14), (70, 13)]:
            cv.px(x, y, '#9cb456'); cv.px(x + 1, y - 1, '#7e9c44')
        # 작은 버섯
        for x in (63, 67):
            cv.px(x, 31, '#e8dcc0'); cv.px(x, 32, '#d8c8a8')
            cv.px(x - 1, 30, '#c8642a'); cv.px(x, 30, '#e08a3a'); cv.px(x + 1, 30, '#a84a22')
    finish('log', sc, mats, shadow=[(48, 36, 44, 5)], pre=pre)


# ───────────── 돌 ─────────────
def rock(sc, blobs, mat='stone', amb=.12):
    for (x, y, rx, ry, lt) in blobs:
        sc.blob(x, y, rx, ry, mat, amb=amb, lift=lt)


def add_moss(sc, mat, seed, thr=.5, up=.0, cell=(4, 3)):
    k = sc.ids[mat]; mn = noise2(sc.w, sc.h, cell[0], cell[1], seed)
    # 위를 향한 면: 밝기 높은 곳 + 잡음
    mm = (sc.m == k) & (mn > thr) & (sc.v > .45 + up)
    sc.m[mm] = sc.mid('moss'); sc.v[mm] = sc.v[mm] * .9 + (mn[mm] - thr) * .6


def crack(sc, pts, mat):
    for (x0, y0), (x1, y1) in zip(pts[:-1], pts[1:]):
        n = int(max(abs(x1 - x0), abs(y1 - y0))) + 1
        for i in range(n + 1):
            t = i / n; x, y = round(x0 + (x1 - x0) * t), round(y0 + (y1 - y0) * t)
            sc.mark(x, y, mat, 0.)
            sc.mark(x, y + 1, mat, min(1.0, sc.v[min(y + 1, sc.h - 1), x] + .25) if 0 <= y + 1 < sc.h else 0)


def boulder():
    W, H = 96, 78; sc = Sc(W, H)
    rock(sc, [(50, 50, 43, 24, .02), (66, 52, 26, 20, .0), (42, 38, 32, 24, .1), (28, 50, 22, 18, .08),
              (58, 32, 18, 14, .08), (36, 30, 16, 12, .16)], amb=.2)
    sc.m[71:] = 0
    k = sc.ids['stone']
    sc.v[(sc.m == k) & (sc.Y > 66)] -= .12
    # 면 나누기: 밝기 계단을 넓게 → 각진 느낌
    crack(sc, [(30, 26), (38, 36), (36, 46), (44, 56)], 'stone')
    crack(sc, [(64, 34), (60, 44), (70, 54), (74, 64)], 'stone')
    crack(sc, [(16, 50), (24, 56), (22, 64)], 'stone')
    crack(sc, [(50, 20), (52, 28)], 'stone')
    add_moss(sc, 'stone', 4, thr=.6, up=.15, cell=(6, 3))
    sc.sparkle('stone', 90, 9, hi=.98, lo=.05, thr_hi=.6, thr_lo=.3, shape=((0, 0), (1, 0)))
    mats = {'stone': M('stone', n=.14, cell=(4, 3)), 'moss': M('moss', n=.25, cell=(2, 2))}

    def pre(cv):
        rr = R(2)
        for i in range(10):
            x = int(rr.integers(8, 88)); y = int(rr.integers(64, 70))
            if cv.a[y, x, 3]: cv.px(x, y, '#5f7a3c'); cv.px(x, y - 1, '#7e9c44')
    finish('boulder', sc, mats, shadow=[(50, 69, 46, 7.5)], pre=pre)


def stones():
    W, H = 48, 48; sc = Sc(W, H)
    st = [(13, 33, 8, 4, 0), (31, 40, 10, 4.5, -.02), (34, 25, 6, 3, .05), (20, 43, 5, 2.5, 0), (8, 41, 3.5, 2, 0)]
    for (x, y, rx, ry, lt) in st:
        sc.blob(x, y, rx, ry, 'stone', amb=.2, lift=lt + .05)
        sc.blob(x - rx * .25, y - ry * .35, rx * .6, ry * .45, 'stone', amb=.4, lift=lt + .12)
    add_moss(sc, 'stone', 6, thr=.62, cell=(3, 2))
    mats = {'stone': M('stone', n=.2, cell=(2, 2)), 'moss': M('moss', n=.3)}
    finish('stones', sc, mats, shadow=[(x + 1, y + ry * .6, rx + 1, ry * .7) for (x, y, rx, ry, _) in st])


# ───────────── 작은 자연물 ─────────────
def mushroom():
    W, H = 48, 48; sc = Sc(W, H)
    ms = [(14, 40, 5, 7, 'capR'), (30, 43, 4, 5, 'capO'), (24, 36, 6.5, 10, 'capR'), (36, 37, 3.5, 6, 'capO'), (19, 44, 3, 3.5, 'capO')]
    ms.sort(key=lambda m: m[1])
    for (x, y, r, h, cap) in ms:
        sc.tube([(x, y, r * .55 + 1), (x + .3, y - h + 1, r * .45 + 1)], 'stem', amb=.35)
        top = y - h
        # 갓 아래 주름
        sc.blob(x, top + 1, r, r * .35, 'gill', amb=.3)
        # 갓 (반구)
        sc.blob(x, top + 1, r + .5, r * .85, cap, amb=.18, clip=(sc.Y < top + 1.6))
    mats = {'stem': M('white', n=.1), 'gill': M('x', c=['#7a6450', '#a08468', '#c4a888']),
            'capR': M('x', c=['#4e1414', '#7a1c1c', '#a4282a', '#c83c34', '#e0644a', '#f49a7a']),
            'capO': M('x', c=['#5a2410', '#8a3a16', '#b4561e', '#d8782a', '#ec9c48', '#f8c27a'])}

    def pre(cv):
        for (x, y, r, h, cap) in ms:
            top = y - h
            for dx, dy in [(-.5, -.5), (.25, -.65), (.45, -.15), (-.2, -.15)]:
                px, py = int(x + dx * r), int(top + 1 + dy * r * .85)
                if cv.a[py, px, 3]: cv.px(px, py, '#fbf6ec')
                if r > 4.5 and cv.a[py, px + 1, 3]: cv.px(px + 1, py, '#e8e0d0')
        for x, y in [(8, 44), (40, 44), (27, 45)]:
            cv.px(x, y, '#558a3c'); cv.px(x, y - 1, '#78a64a'); cv.px(x + 1, y - 2, '#78a64a')
    finish('mushroom', sc, mats, shadow=[(24, 44, 18, 3.5)], pre=pre)


def reeds():
    W, H = 48, 66; sc = Sc(W, H); rng = R(9)
    items = []
    for i in range(16):
        x = 5 + rng.random() * 38; h = 26 + rng.random() * 30; lean = rng.uniform(-6, 6)
        items.append((x, h, lean, rng.random() < .5, rng.random()))
    items.sort(key=lambda t: -t[1])
    for (x, h, lean, cat, r) in items:
        y0 = 62 + rng.uniform(-2, 1.5)
        pts = []
        for s in range(6):
            t = s / 5
            pts.append((x + lean * t * t, y0 - h * t, 2.6 * (1 - t) + .9))
        mat = 'reedA' if r < .5 else 'reedB'
        sc.tube(pts, mat, amb=.25, flat=.4)
        if cat:
            tx, ty = x + lean * .8, y0 - h * .86
            sc.tube([(tx - lean * .03, ty + 4, 3.5), (tx, ty - 4, 3.2)], 'cat', amb=.2)
            sc.tube([(tx, ty - 4, 1), (x + lean, y0 - h - 2, .9)], mat, amb=.4)
    for i in range(7):
        x = 8 + rng.random() * 32; d = rng.choice([-1, 1]); h = 14 + rng.random() * 14
        pts = [(x + d * 9 * (s / 5) ** 1.6, 63 - h * math.sin(s / 5 * 2.2) * .9, 2.8 * (1 - s / 5) + .8) for s in range(6)]
        sc.tube(pts, 'reedA', amb=.25, flat=.4)
    mats = {'reedA': M('x', c=['#2c4a22', '#3e6a2c', '#5a8a38', '#7aa64a', '#a2c46a']),
            'reedB': M('x', c=['#3a4a20', '#566a2a', '#7a8c38', '#9aaa4c', '#c0c870']),
            'cat': M('x', c=['#3a2214', '#5a3420', '#7a4a2c', '#9a6440', '#b8845a'], n=.3, cell=(1, 2))}
    finish('reeds', sc, mats, shadow=[(24, 62, 20, 3.5)])


def lily():
    W, H = 48, 48; sc = Sc(W, H)
    pads = [(13, 15, 10.5, 6.5, 2.3), (30, 32, 15.5, 9, 5.6), (9, 37, 7, 4.2, .6)]
    for (x, y, rx, ry, a) in pads:
        dx, dy = sc.X - x, sc.Y - y
        notch = np.abs(((np.arctan2(dy / ry, dx / rx) - a + math.pi) % (2 * math.pi)) - math.pi) < .28
        d = np.sqrt((dx / rx) ** 2 + (dy / ry) ** 2)
        m = (d < 1) & ~(notch & (d > .08))
        val = .55 - .25 * d * (dx / rx * .7 + dy / ry * .7) + .12 * (d < .82) * 0
        sc.put(m, val + np.where(d > .8, -.18, 0) + .06 * np.cos(np.arctan2(dy, dx) * 9), 'pad')
    mats = {'pad': M('x', c=['#1f4a2a', '#2f6634', '#44843e', '#5e9e4a', '#86ba5e'], n=.15)}

    def pre(cv):
        # 잎맥
        for (x, y, rx, ry, a) in pads:
            for k in range(7):
                an = a + math.pi + (k - 3) * .7
                for t in np.linspace(.15, .78, 8):
                    px, py = int(x + math.cos(an) * rx * t), int(y + math.sin(an) * ry * t)
                    if cv.a[py, px, 3]: cv.a[py, px, :3] = np.array(shade(tuple(int(v) for v in cv.a[py, px]), .16))[:3]
        # 연꽃 (큰 잎 위)
        fx, fy = 29, 28
        P = lambda x, y, c: cv.px(fx + x, fy + y, c)
        petals_back = [(-6, -1), (6, -1), (-3, -4), (3, -4), (0, -6)]
        for (px, py) in petals_back:
            for yy in range(-2, 3):
                for xx in range(-2, 3):
                    if xx * xx + yy * yy * 1.4 <= 4.5:
                        P(px + xx, py + yy, '#d86a92' if yy > 0 else '#ee96b4')
            P(px, py - 2, '#fbe0ea'); P(px - 1, py - 1, '#fad0de')
        for (px, py) in [(-4, 1), (4, 1), (0, 2), (-2, -1), (2, -1)]:
            for yy in range(-3, 3):
                for xx in range(-2, 3):
                    if xx * xx * 1.3 + yy * yy * .8 <= 4.5:
                        c = '#f4b2c8' if (xx < 1 and yy < 0) else ('#e07ca0' if yy < 2 else '#c4587e')
                        P(px + xx, py + yy, c)
            P(px - 1, py - 2, '#fff2f6')
        for xx, yy, c in [(-1, -2, '#f6d04a'), (0, -2, '#f6d04a'), (1, -2, '#d8a82a'), (0, -3, '#fff0a0')]: P(xx, yy, c)
        # 꽃봉오리
        for yy in range(5):
            for xx in range(-1, 2):
                if not (yy == 0 and xx != 0): cv.px(13 + xx, 13 + yy - 3, '#e88aaa' if xx < 1 else '#c4587e')
        cv.px(13, 9, '#fbd8e4')

    def post(cv):
        # 물결 (반투명)
        for (x, y, rx, ry, a) in pads:
            for t in np.linspace(.6, 2.3, 12):
                px, py = int(x + math.cos(t) * (rx + 3)), int(y + math.sin(t) * (ry + 2.5))
                if 0 <= px < W and 0 <= py < H and not cv.a[py, px, 3]: cv.px(px, py, (210, 235, 250, 90))
    finish('lily', sc, mats, pre=pre, post=post)


# ───────────── 마을 소품 ─────────────
def jars():
    W, H = 54, 60; sc = Sc(W, H)
    # 돌 기단 (윗면 + 앞면 돌 쌓기)
    sc.poly([(3, 44), (51, 44), (53, 49), (1, 49)], 'stone', lambda X, Y: .74 - (X - 1) * .004)
    sc.rect(1, 49, 52, 8, 'stone', lambda X, Y: .45 - (X - 1) * .004)
    for x in range(1, 53):
        for y in range(49, 57):
            if (x + (5 if (y - 49) // 4 else 0)) % 10 == 0 or y == 53: sc.mark(x, y, 'stone', .1)
    sc.rect(1, 49, 52, 1, 'stone', .88)
    def onggi(cx, base, hw, h, mouth):
        def prof(t):
            t = np.clip(t, 0, 1)
            body = .64 + .36 * np.sin(np.clip(t / .72, 0, 1) * math.pi / 2) ** .8
            neck = np.where(t > .72, 1 - (t - .72) / .28 * (1 - mouth / hw), 1)
            return hw * body * neck
        sc.lathe(cx, base - h, base, prof, 'jar', amb=.14, gain=1.1)
        sc.blob(cx, base - .5, float(prof(0)), 2.2, 'jar', amb=.1, lift=-.12)
        # 어깨 띠 (가는 홈)
        y = int(base - h * .7)
        for x in range(int(cx - hw), int(cx + hw) + 1): sc.mark(x, y, 'jar', .08)
        # 뚜껑: 위에서 보이는 납작한 돔
        ty = base - h
        sc.blob(cx, ty + 1.5, mouth + 2, 3, 'lid', amb=.15, lift=-.08)
        sc.blob(cx, ty, mouth + 1.5, 3, 'lid', amb=.3, lift=.06)
        sc.blob(cx, ty - 2.5, 2.2, 1.5, 'lid', amb=.35, lift=.12)
    J = [(16, 46, 12.5, 30, 8), (39, 45, 10.5, 24, 7), (27, 54, 8.5, 17, 5.5)]
    for j in J: onggi(*j)
    mats = {'stone': M('stone', n=.25, cell=(3, 2)), 'jar': M('x', c=['#1c100a', '#2c1910', '#3f2416', '#55321e', '#6e4428', '#8a5a36']), 'lid': M('x', c=['#1c100a', '#2c1910', '#3f2416', '#55321e', '#6e4428', '#8a5a36'])}

    def pre(cv):
        # 유약 반사광: 왼쪽 어깨에 굽은 하이라이트
        for (cx, base, hw, h, mouth) in J:
            hx = cx - hw * .55; y0 = base - h * .72
            for i in range(int(h * .38)):
                x = int(round(hx - math.sin(i / (h * .38) * math.pi) * hw * .12)); y = int(y0 + i)
                cv.px(x, y, '#b08a68' if i < h * .12 else '#8a6648')
                if i < h * .25: cv.px(x + 1, y, '#7d5a3e')
            cv.px(int(hx), int(y0) - 1, '#f0dcc0'); cv.px(int(hx) + 1, int(y0) - 1, '#d4b494')
            cv.px(int(cx - mouth * .5), int(base - h - 1), '#a07a5a'); cv.px(int(cx - mouth * .5) + 1, int(base - h - 2), '#c49a74')
    finish('jars', sc, mats, shadow=[(27, 57, 27, 3.2)], pre=pre)

def haystack():
    W, H = 48, 66; sc = Sc(W, H)
    prof = lambda t: 21 * np.clip(1 - t, 0, 1) ** .72 + 1
    sc.lathe(24, 10, 61, prof, 'straw', amb=.2, gain=1.05)
    sc.blob(24, 60.5, 21.5, 3, 'straw', amb=.15, lift=-.15)
    # 꼭지 매듭
    sc.tube([(24, 12, 5), (24.5, 5, 3)], 'straw2', amb=.25)
    sc.blob(25, 4, 2.5, 2, 'straw2', amb=.3)
    # 볏짚 결 (경사 따라)
    k = sc.ids['straw']
    nz = noise2(W, H, 1, 4, 5)
    ang = (sc.X - 24) / np.maximum(prof(np.clip((61 - sc.Y) / 51, 0, 1)), 1)
    st = noise2(W, H, 1, 6, 11)
    m = sc.m == k
    sc.v[m & (st < .32)] -= .22
    sc.v[m & (st > .74)] += .18
    # 새끼줄 두 줄
    for (yb, sag) in [(28, 3), (46, 4)]:
        t = np.clip((61 - yb) / 51, 0, 1); hw = float(prof(t))
        for x in range(int(24 - hw), int(24 + hw) + 1):
            u = (x - 24) / hw
            yy = yb + sag * math.sqrt(max(0, 1 - u * u))
            for dy in range(3):
                yi = int(yy) + dy
                if sc.m[yi, x] == k:
                    sc.m[yi, x] = sc.mid('rope'); sc.v[yi, x] = (.62 if (x + dy) % 3 else .28) - .4 * max(0, u) - (.3 if dy == 2 else 0)
    # 아래 삐져나온 짚
    rng = R(3)
    for i in range(14):
        x = 4 + rng.random() * 40; L = 2 + rng.random() * 4
        sc.tube([(x, 59, 1), (x + rng.uniform(-2, 2), 59 + L * .6, 1)], 'straw2', amb=.3)
    mats = {'straw': M('straw', n=.25, cell=(1, 3)), 'straw2': M('straw', n=.25, cell=(1, 2)), 'rope': M('x', c=['#3e2c14', '#5e4420', '#7e5e2c', '#9a7a3c'])}
    finish('haystack', sc, mats, shadow=[(24, 62, 22, 4)])


def firewood():
    W, H = 48, 42; sc = Sc(W, H)
    rows = [(35, [7, 17, 27, 37]), (26.5, [12, 22, 32]), (18, [17, 27])]
    rng = R(8)
    for ry_, xs in rows:
        for x in xs:
            x += rng.uniform(-.6, .6)
            sc.tube([(x, ry_ - 5, 9), (x, ry_, 9)], 'bark', amb=.2, lift=.1)  # 몸통 (뒤로)
    for ry_, xs in rows:
        for i, x in enumerate(xs):
            sc.blob(x, ry_, 5, 4.6, 'bark', amb=.25)
            split = rng.random() < .5
            m = sc.blob(x, ry_, 3.9, 3.6, 'end', amb=.55, gain=.4, lift=.2)
            if split:  # 쪼갠 장작: 반쪽 단면이 쐐기 모양
                cut = (sc.Y > ry_ + (sc.X - x) * .9 + 1) & m
                sc.m[cut] = 0
                sc.blob(x, ry_, 5, 4.6, 'bark', amb=.25, under=True, clip=cut)
            k = sc.ids['end']
            d = np.sqrt(((sc.X - x - .3) / 3.9) ** 2 + ((sc.Y - ry_) / 3.6) ** 2)
            sc.v[(sc.m == k) & m & (np.abs(d - .55) < .14)] -= .3
            sc.mark(x, ry_, 'end', .1)
    mats = {'bark': M('bark', n=.35, cell=(1, 2)), 'end': M('grain', n=.12)}
    finish('firewood', sc, mats, shadow=[(23, 39, 22, 3.5)])


def cart():
    W, H = 72, 54; sc = Sc(W, H)
    # 손잡이 (뒤)
    sc.tube([(54, 27, 3), (70, 33, 2.4)], 'wood', amb=.3)
    sc.tube([(52, 22, 3), (69, 27, 2.4)], 'wood', amb=.25, lift=-.08)
    # 짐칸 바닥(윗면) + 옆판
    sc.poly([(6, 21), (58, 21), (55, 15), (9, 15)], 'plank', .7)
    sc.rect(5, 21, 54, 12, 'plank', .42)
    for y in (24, 28): sc.rect(5, y, 54, 1, 'plank', .2)
    sc.rect(5, 32, 54, 1, 'plank', .12)
    for x in (5, 31, 57): sc.rect(x, 20, 2, 14, 'wood', .55)
    for x in (12, 22, 40, 50):
        for y in range(15, 21): sc.mark(x + (y - 15) * .1, y, 'plank', .45)
    # 짐: 자루 + 짚단
    sc.blob(22, 13, 10, 7.5, 'sack', amb=.2)
    sc.blob(22, 6.5, 3.4, 2.2, 'sack', amb=.3, lift=.05)
    sc.tube([(32, 14, 7), (50, 13, 7)], 'straw', amb=.25)
    sc.blob(51, 13.5, 2.5, 3.6, 'straw', amb=.4, lift=.05)
    # 바퀴
    def wheel(cx, cy, r):
        sc.blob(cx, cy, r, r, 'wheel', amb=.15)
        k = sc.ids['wheel']
        d = np.sqrt((sc.X - cx) ** 2 + (sc.Y - cy) ** 2)
        a = np.arctan2(sc.Y - cy, sc.X - cx)
        inner = (d < r - 2.2) & (sc.m == k)
        spoke = np.abs(((a * 8 / (2 * math.pi)) % 1) - .5) > .36
        hub = d < 2.6
        sc.m[inner & ~spoke & ~hub] = 0
        sc.v[inner & (spoke | hub)] = .55
        sc.v[(d < 1.3) & (sc.m == k)] = .1
        sc.v[(np.abs(d - (r - 1)) < .6) & (sc.m == k) & (a < -1.2) & (a > -2.8)] += .3
    wheel(18, 39, 11); wheel(46, 39, 11)
    nz = noise2(W, H, 4, 1, 4)
    for nm in ('plank', 'wood'):
        k = sc.ids[nm]; sc.v[(sc.m == k) & (nz < .25)] -= .12
    mats = {'wood': M('wood', n=.2, cell=(4, 1)), 'plank': M('wood', n=.25, cell=(5, 1)), 'wheel': M('wood', n=.15),
            'sack': M('x', c=['#5a4430', '#7a6044', '#9a7e5a', '#b89c74', '#d2ba92'], n=.25, cell=(2, 2)),
            'straw': M('straw', n=.3, cell=(4, 1))}

    def pre(cv):
        for x in range(18, 27): cv.px(x, 8, '#5a4430')  # 자루 묶음 끈
        for x, y in [(6, 22), (32, 22), (58, 22), (6, 30), (32, 30), (58, 30)]: cv.px(x, y, '#2a2a30')
        for x in (38, 44):
            for y in range(8, 20):
                if cv.a[y, x, 3] and abs(int(cv.a[y, x, 0]) - 200) < 60: cv.px(x, y, '#94783c')
    finish('cart', sc, mats, shadow=[(34, 49, 33, 4.5)], pre=pre)


def chicken():
    W, H = 30, 30; sc = Sc(W, H)
    sc.blob(9, 13, 4.5, 6, 'feather', lobes=5, jag=.3, amb=.3, lift=-.05)  # 꼬리
    sc.blob(14, 18, 9, 6.5, 'feather', amb=.3)
    sc.tube([(19, 16, 5), (21, 10, 4)], 'feather', amb=.3, lift=.08)
    sc.blob(21.5, 9, 3.6, 3.4, 'feather', amb=.35, lift=.1)
    sc.blob(12, 18, 5.5, 3.5, 'feather', lobes=4, jag=.25, amb=.25, lift=-.08)  # 날개
    mats = {'feather': M('white', n=.08)}

    def pre(cv):
        for x, y in [(20, 5), (21, 4), (22, 5), (23, 4), (21, 5), (22, 6)]: cv.px(x, y, '#d0302a')
        cv.px(20, 4, '#e85a48')
        cv.px(25, 9, '#e8a030'); cv.px(26, 9, '#c8801a'); cv.px(25, 10, '#c8801a')
        cv.px(23, 12, '#c0282a'); cv.px(23, 13, '#a02020')
        cv.px(23, 8, '#1a1210'); cv.px(22, 8, '#fff')
        for x in (12, 16):
            cv.px(x, 24, '#d89028'); cv.px(x, 25, '#d89028'); cv.px(x - 1, 26, '#c07818'); cv.px(x + 1, 26, '#c07818'); cv.px(x, 26, '#c07818')
        for x, y in [(10, 17), (12, 19), (14, 18)]: cv.px(x, y, '#b5b0a4')
    finish('chicken', sc, mats, shadow=[(15, 26, 9, 2.6)], pre=pre)


def pagoda():
    W, H = 42, 78; sc = Sc(W, H)
    cx = 21
    sh = lambda hw, b=.55: (lambda X, Y: b - .28 * (X - cx) / hw)
    def slab(y, hw):
        """지붕돌: 윗면(경사, 밝음) y-3..y, 앞 모서리 y..y+1, 받침 계단 y+2"""
        sc.poly([(cx - hw + 3, y - 3), (cx + hw - 3, y - 3), (cx + hw, y), (cx - hw, y)], 'stone', sh(hw, .8))
        sc.rect(cx - hw, y, 2 * hw, 2, 'stone', sh(hw, .5))
        sc.rect(cx - hw - 1, y - 1, 1, 2, 'stone', .7); sc.rect(cx + hw, y - 1, 1, 2, 'stone', .25)  # 들린 끝
        sc.rect(cx - hw + 2, y + 2, 2 * hw - 4, 1, 'stone', .12)
        sc.rect(cx - hw + 3, y + 3, 2 * hw - 6, 1, 'stone', .22)
    def body(y0, y1, hw):
        sc.rect(cx - hw, y0, 2 * hw, y1 - y0, 'stone', sh(hw, .56))
        sc.rect(cx - hw, y0, 1, y1 - y0, 'stone', .72)
        sc.rect(cx - hw + 1, y0, 1, y1 - y0, 'stone', .62)
        sc.rect(cx + hw - 2, y0, 1, y1 - y0, 'stone', .18)  # 우주
        if y1 - y0 > 5:
            sc.rect(cx - 1, y0 + 2, 1, y1 - y0 - 3, 'stone', .3)  # 탱주
    # 기단: 아래층
    sc.rect(2, 67, 38, 8, 'stone', sh(19, .5))
    sc.poly([(4, 64), (38, 64), (40, 67), (2, 67)], 'stone', sh(19, .78))
    for x in (11, 21, 31): sc.rect(x, 68, 1, 7, 'stone', .2)
    # 위층 기단
    sc.rect(7, 52, 28, 12, 'stone', sh(14, .52))
    for x in (13, 21, 29): sc.rect(x, 53, 1, 11, 'stone', .22)
    sc.rect(7, 52, 1, 12, 'stone', .74); sc.rect(34, 52, 1, 12, 'stone', .18)
    sc.poly([(7, 49), (35, 49), (37, 52), (5, 52)], 'stone', sh(16, .8))
    sc.rect(5, 52, 32, 1, 'stone', .35)
    tiers = [(37, 49, 8, 15), (29, 34, 6.5, 13), (22, 26, 5.5, 11), (16, 19, 4.5, 9), (10, 13, 3.5, 7)]
    for (rt, b1, bh, rh) in tiers:
        body(rt + 2, b1, bh)
        slab(rt, rh)
    # 상륜
    sc.rect(19, 4, 4, 4, 'stone', .5); sc.rect(19, 4, 1, 4, 'stone', .75)
    sc.blob(21, 5, 2.6, 1.6, 'stone', amb=.35)
    sc.rect(20, 0, 2, 5, 'stone', .62); sc.rect(21, 0, 1, 5, 'stone', .35)
    k = sc.ids['stone']
    nz = noise2(W, H, 2, 2, 31)
    sc.v[(sc.m == k) & (nz < .2)] -= .12  # 풍화 얼룩
    sc.v[(sc.m == k) & (nz > .82)] += .08
    # 이끼: 지붕돌 윗면과 기단 위 일부만
    mn = noise2(W, H, 3, 2, 12)
    mm = (sc.m == k) & (sc.v > .66) & (mn > .58)
    sc.m[mm] = sc.mid('moss'); sc.v[mm] = .4 + (mn[mm] - .58) * 1.5
    mm2 = (sc.m == k) & (sc.Y > 70) & (mn > .62)
    sc.m[mm2] = sc.mid('moss'); sc.v[mm2] = .3
    for (x, y) in [(14, 56), (15, 57), (15, 58), (27, 42), (26, 43), (9, 71), (10, 72)]: sc.mark(x, y, 'stone', .05)
    mats = {'stone': M('stone', n=.16, cell=(2, 2)), 'moss': M('moss', n=.3)}
    finish('pagoda', sc, mats, shadow=[(21, 74, 20, 4)])

def jangseung():
    W, H = 36, 96; sc = Sc(W, H)
    # 기둥 (통나무, 아래가 약간 굵음)
    sc.lathe(18, 18, 93, lambda t: 8.5 + 1.2 * (1 - t), 'wood', amb=.18)
    sc.blob(18, 93, 9.5, 2, 'wood', amb=.18, lift=-.1)
    nz = noise2(W, H, 1, 7, 3); k = sc.ids['wood']
    sc.v[(sc.m == k) & (nz < .3)] -= .18
    # 관모(검은 모자)
    # 사모(紗帽): 뒤가 높은 둥근 모자 + 양옆 날개(뿔)
    sc.blob(18, 8, 6, 6.5, 'hat', amb=.25, lift=.05)
    sc.lathe(18, 10, 20, lambda t: 9 + 0 * t, 'hat', amb=.2)
    sc.blob(18, 20, 9, 2, 'hat', amb=.2, lift=-.05)
    sc.rect(9, 17, 18, 1, 'hatband', .5)
    for d in (-1, 1):
        sc.tube([(18 + d * 8, 13, 3), (18 + d * 14, 11.5, 3.4), (18 + d * 15.5, 11.5, 3.2)], 'hat', amb=.3, lift=.05)
    # 얼굴 칠 (붉은 얼굴)
    face = (sc.m == k) & (sc.Y > 21) & (sc.Y < 59)
    sc.m[face] = sc.mid('red')
    mats = {'wood': M('wood', n=.25, cell=(1, 3)), 'hat': M('iron', n=.1), 'hatband': M('x', c=['#4a3a2a', '#6a5440']), 'red': M('x', c=['#4a140e', '#6e1e16', '#94281c', '#b43424', '#cc4a34', '#e06a4c'], n=.12, cell=(1, 3))}

    def pre(cv):
        P = lambda x, y, c: cv.px(x, y + 3, c)
        # 눈썹 (검은 굵은 획, 치켜뜸)
        for i in range(6):
            P(10 + i, 23 - i // 2, '#1e1614'); P(10 + i, 24 - i // 2, '#2e2420')
            P(26 - i, 23 - i // 2, '#1e1614'); P(26 - i, 24 - i // 2, '#2e2420')
        # 왕방울 눈
        for ex in (13, 23):
            for yy in range(-3, 4):
                for xx in range(-3, 4):
                    if xx * xx + yy * yy <= 10: P(ex + xx, 29 + yy, '#f4efe2' if (xx + yy) < 2 else '#d8d0c0')
            for yy in range(-1, 2):
                for xx in range(-1, 2): P(ex + xx, 29 + yy, '#16100e')
            P(ex - 1, 28, '#fff')
            for xx in range(-3, 4): P(ex + xx, 25, '#1e1614') if abs(xx) < 3 else None
        # 코 (주먹코)
        for yy in range(32, 40):
            P(17, yy, '#cc4a34'); P(18, yy, '#b43424'); P(19, yy, '#94281c')
        for xx in range(-3, 4): P(18 + xx, 39, '#6e1e16' if abs(xx) > 1 else '#94281c')
        P(15, 38, '#e06a4c'); P(16, 38, '#e06a4c'); P(20, 38, '#6e1e16'); P(21, 38, '#6e1e16')
        P(16, 39, '#2a1410'); P(20, 39, '#2a1410')
        # 이 드러낸 웃음
        for xx in range(-7, 8):
            y0 = 43 + int(round(abs(xx) * -.25))
            P(18 + xx, y0, '#2a1410')
            for yy in range(1, 5): P(18 + xx, y0 + yy, ('#f4efe2' if yy < 3 else '#d8d0c0') if (xx + 7) % 3 else '#a89c88')
            P(18 + xx, y0 + 5, '#2a1410')
        P(10, 42, '#2a1410'); P(26, 42, '#2a1410')
        # 수염(검은 획)
        for yy in range(50, 55):
            for xx in (-5, -2, 2, 5): P(18 + xx, yy, '#1e1614' if yy % 2 else '#3a2a24')
        # 몸통 글씨 (天下大將軍 느낌의 획)
        glyphs = [[(0, 0, 5, 1), (2, 1, 1, 4), (0, 3, 5, 1)], [(0, 0, 5, 1), (2, 1, 1, 4), (3, 2, 2, 1)],
                  [(0, 1, 5, 1), (2, 0, 1, 3), (1, 3, 1, 2), (3, 3, 1, 2)], [(0, 0, 2, 5), (3, 0, 2, 1), (3, 2, 2, 1), (3, 4, 2, 1)],
                  [(0, 0, 5, 1), (0, 2, 5, 1), (2, 0, 1, 5), (0, 4, 5, 1)]]
        for i, g in enumerate(glyphs):
            for (x, y, w, h) in g:
                for yy in range(h):
                    for xx in range(w): P(16 + x + xx, 58 + i * 6 + y + yy, '#2a1a10')
    finish('jangseung', sc, mats, shadow=[(18, 93, 12, 3)], pre=pre)


def sotdae():
    W, H = 30, 108; sc = Sc(W, H)
    sc.tube([(15, 106, 5), (15, 60, 4), (15.5, 22, 3)], 'wood', amb=.2)
    nz = noise2(W, H, 1, 6, 4); k = sc.ids['wood']; sc.v[(sc.m == k) & (nz < .3)] -= .2
    # 받침 가로대
    sc.tube([(9, 21, 2.5), (21, 21, 2.5)], 'wood', amb=.3)
    # 새 (오리): 몸, 꼬리, 목, 머리, 부리
    sc.blob(13, 15, 8, 4.2, 'bird', amb=.3)
    sc.poly([(5, 14), (1, 10), (4, 16)], 'bird', .55)
    sc.tube([(19, 14, 3.4), (22, 7, 3)], 'bird', amb=.35, lift=.05)
    sc.blob(22.5, 6, 3, 2.6, 'bird', amb=.4, lift=.08)
    sc.poly([(25, 5), (29, 6), (25, 7.5)], 'beak', .6)
    # 날개 결
    for i in range(5): sc.mark(9 + i * 2, 14 + (i % 2), 'bird', .15)
    for i in range(6): sc.mark(8 + i * 1.6, 16.5, 'bird', .2)
    mats = {'wood': M('wood', n=.25, cell=(1, 3)), 'bird': M('grain', n=.15, cell=(3, 1)), 'beak': M('x', c=['#a06020', '#d08a30', '#e8b050'])}

    def pre(cv):
        cv.px(23, 5, '#1a1210')
    finish('sotdae', sc, mats, shadow=[(15, 105, 7, 2.2)], pre=pre)


def banner(name, base):
    W, H = 30, 108; sc = Sc(W, H)
    sc.tube([(5.5, 106, 3.4), (5.5, 4, 3)], 'pole', amb=.2)
    sc.tube([(5, 9, 2.4), (28, 9, 2.4)], 'pole', amb=.3)
    # 천 (세로 주름, 아래 제비꼬리)
    X, Y = sc.X, sc.Y
    ph = X * .62 + Y * .07
    right = 27.5 + 1.2 * np.sin(Y * .16)
    bot = 76 + 1.8 * np.sin(X * .55) + np.where(np.abs(X - 17.5) < 4, -(4 - np.abs(X - 17.5)) * 1.6, 0)
    m = (X >= 7) & (X <= right) & (Y >= 10) & (Y <= bot)
    sc.put(m, .55 + .33 * np.sin(ph) - .1 * (X - 7) / 20, 'cloth')
    # 금색 테두리
    trim = m & ((X < 9) | (X > right - 2) | (Y < 12) | (Y > bot - 2.2))
    sc.m[trim] = sc.mid('gold'); sc.v[trim] = .55 + .35 * np.sin(ph[trim])
    # 문양: 금 고리 + 세발 까마귀 느낌의 무늬
    d = np.sqrt((X - 17.5) ** 2 + (Y - 34) ** 2)
    ring = m & (np.abs(d - 6) < 1.1)
    sc.m[ring] = sc.mid('gold'); sc.v[ring] = .7 - .3 * (X[ring] - 17.5) / 6
    inner = m & (d < 3.3)
    sc.m[inner] = sc.mid('gold'); sc.v[inner] = .85
    # 깃봉
    sc.blob(5.5, 3, 2.4, 2.6, 'gold', amb=.35)
    mats = {'pole': M('wood', n=.2, cell=(1, 3)), 'cloth': M('x', c=base, n=.08), 'gold': M('x', c=['#7a5414', '#a87a1c', '#d0a42c', '#e8c84a', '#fbe58a'])}

    def pre(cv):
        P = cv.px
        # 문양 안 점, 아래 술
        P(17, 33, base[1]); P(18, 33, base[1]); P(17, 34, base[1]); P(18, 35, base[0])
        for x in (8, 26):
            for yy in range(4): P(x, 78 + yy, '#d0a42c' if yy % 2 else '#e8c84a')
        P(16, 46, '#e8c84a'); P(18, 46, '#e8c84a'); P(17, 48, '#e8c84a'); P(17, 50, '#d0a42c')
    finish(name, sc, mats, shadow=[(6, 105, 6, 2.2)], pre=pre)


def torch():
    W, H = 24, 72; sc = Sc(W, H)
    sc.tube([(12, 70, 4.5), (12, 24, 3.5)], 'wood', amb=.2)
    sc.tube([(12, 70, 6), (12, 66, 5)], 'wood', amb=.2)
    nz = noise2(W, H, 1, 5, 4); k = sc.ids['wood']; sc.v[(sc.m == k) & (nz < .3)] -= .2
    # 쇠 바구니
    sc.lathe(12, 14, 25, lambda t: 2.5 + 5 * np.clip(t, 0, 1) ** .7, 'iron', amb=.25)
    k2 = sc.ids['iron']
    gap = (sc.m == k2) & ((np.floor(sc.X) % 3) == 1) & (sc.Y > 15.5) & (sc.Y < 22.5)
    sc.m[gap] = sc.mid('coal'); sc.v[gap] = .2 + .6 * (sc.Y[gap] < 19)
    sc.rect(4, 14, 16, 2, 'iron', .7); sc.rect(4, 15, 16, 1, 'iron', .35)
    sc.rect(9, 24, 6, 2, 'iron', .4)
    mats = {'wood': M('wood', n=.25, cell=(1, 3)), 'iron': M('iron', n=.1), 'coal': M('x', c=['#3a1408', '#c8401a', '#ff8a2a'])}

    def post(cv):
        # 불꽃 (외곽선 없이 밝게)
        fl = [(14, 15), (13, 14), (12, 12), (10, 11), (11, 9), (12, 7), (13, 5), (12, 3), (13, 1)]
        Y, X = np.mgrid[0:H, 0:W] + .5
        # 물방울 모양 층
        for (c, s) in [('#a8281a', 1.0), ('#e85a1a', .8), ('#ff9a2a', .6), ('#ffd04a', .42), ('#fff6c0', .22)]:
            cx, cy = 12, 10.5
            hw = 7.5 * s
            t = (Y - (cy - 10 * s - 3)) / (10 * s + 5)
            w = hw * np.sqrt(np.clip(t, 0, 1)) * np.clip((1.15 - t) * 3, 0, 1)
            sway = 1.2 * np.sin(Y * .7) * (1 - np.clip(t, 0, 1))
            m = (np.abs(X - cx - sway) < w) & (Y < 16) & (Y > 0)
            cv.a[m] = hexc(c)
        for (x, y) in [(6, 3), (17, 5), (8, 0), (16, 1)]: cv.px(x, y, '#ffd04a')
        cv.px(18, 2, '#ff9a2a')
    finish('torch', sc, mats, shadow=[(12, 69, 8, 2.4)], post=post)


def sign():
    W, H = 48, 66; sc = Sc(W, H)
    sc.tube([(24, 64, 5), (24, 30, 4.5)], 'wood', amb=.2)
    sc.tube([(24, 64, 6.5), (24, 61, 6)], 'wood', amb=.2)
    # 판자 (세 장 가로)
    for i, y in enumerate((10, 17, 24)):
        sc.rect(4, y, 40, 7, 'plank', lambda X, Y, y=y: .62 - (Y - y) * .05 - (X - 4) * .006)
        sc.rect(4, y, 40, 1, 'plank', .82)
        sc.rect(4, y + 6, 40, 1, 'plank', .2)
    sc.rect(3, 9, 1, 22, 'plank', .9); sc.rect(44, 9, 1, 22, 'plank', .2)
    nz = noise2(W, H, 6, 1, 7); k = sc.ids['plank']; sc.v[(sc.m == k) & (nz < .25)] -= .14
    # 지붕 (작은 판자 지붕)
    sc.poly([(1, 9), (24, 3), (47, 9), (47, 11), (1, 11)], 'roof', lambda X, Y: .7 - .3 * (X > 24) - (Y - 3) * .02)
    sc.rect(1, 10, 46, 1, 'roof', .12)
    mats = {'wood': M('wood', n=.25, cell=(1, 3)), 'plank': M('wood', n=.18, cell=(5, 1)),
            'roof': M('x', c=['#2a2c32', '#3b3e46', '#4f535e', '#6a6f7c'], n=.1)}

    def pre(cv):
        P = cv.px
        # 새긴 글씨 (어두운 홈 + 아래 밝은 턱)
        strokes = [(9, 14, 8, 1), (12, 13, 1, 6), (9, 18, 8, 1), (21, 13, 1, 7), (19, 15, 6, 1), (21, 21, 4, 1), (29, 13, 7, 1), (32, 13, 1, 8), (29, 17, 7, 1), (29, 22, 2, 1), (34, 22, 2, 1), (8, 24, 9, 1), (12, 22, 1, 6)]
        for (x, y, w, h) in strokes:
            for yy in range(h):
                for xx in range(w):
                    P(x + xx, y + yy, '#3a2414'); P(x + xx, y + yy + 1, '#a87444') if yy == h - 1 else None
        for x, y in [(6, 13), (41, 13), (6, 27), (41, 27)]: P(x, y, '#2a2a30'); P(x, y - 1, '#6e717c')
        for x, y in [(19, 63), (29, 63), (21, 62)]: P(x, y, '#558a3c'); P(x, y - 1, '#78a64a')
    finish('sign', sc, mats, shadow=[(24, 63, 11, 3)], pre=pre)


def scarecrow():
    W, H = 48, 84; sc = Sc(W, H)
    sc.tube([(24, 82, 4.5), (24, 22, 3.5)], 'wood', amb=.2)
    sc.tube([(3, 33, 3), (45, 33, 3)], 'wood', amb=.3)
    # 옷 (저고리): 몸통 + 소매
    sc.poly([(15, 30), (33, 30), (36, 58), (32, 56), (29, 59), (25, 56), (21, 60), (17, 56), (12, 58)], 'cloth', lambda X, Y: .62 - (X - 15) * .018 - (Y - 30) * .006)
    sc.poly([(15, 29), (4, 31), (3, 38), (6, 36), (8, 39), (11, 36), (16, 37)], 'cloth', lambda X, Y: .7 - (Y - 29) * .03)
    sc.poly([(33, 29), (44, 31), (45, 38), (42, 36), (40, 39), (37, 36), (32, 37)], 'cloth', lambda X, Y: .45 - (Y - 29) * .03)
    # 깃 (흰 동정)
    sc.poly([(20, 30), (24, 38), (28, 30), (26, 30), (24, 34), (22, 30)], 'collar', .7)
    # 고름/허리끈
    sc.rect(15, 46, 19, 2, 'band', .5)
    # 기운 천 조각
    sc.rect(27, 49, 5, 5, 'patch', .55); sc.rect(9, 32, 4, 3, 'patch', .6)
    # 머리 (짚 자루)
    sc.blob(24, 22, 6.5, 6.5, 'sackh', amb=.3)
    # 삿갓 (넓은 원뿔)
    sc.poly([(6, 17), (24, 6), (42, 17), (38, 19), (10, 19)], 'hat', lambda X, Y: .78 - (X - 6) * .012 + (Y - 6) * -.01)
    sc.rect(8, 17, 32, 2, 'hat', .25)
    sc.blob(24, 6.5, 2, 1.5, 'hat', amb=.5)
    k = sc.ids['hat']
    sc.v[(sc.m == k) & ((np.floor(sc.X + sc.Y * .2) % 3) == 0) & (sc.Y < 17)] -= .14
    nz = noise2(W, H, 2, 2, 5)
    kc = sc.ids['cloth']; sc.v[(sc.m == kc) & (nz < .3)] -= .15
    mats = {'wood': M('wood', n=.25, cell=(1, 3)), 'cloth': M('x', c=['#3a3044', '#52445e', '#6a5a78', '#857492', '#a090ac'], n=.1),
            'collar': M('white'), 'band': M('x', c=['#5a2a20', '#8a3a28']), 'patch': M('x', c=['#6a5030', '#9a7a4a', '#b8986a']),
            'sackh': M('x', c=['#7a6040', '#a08460', '#c4a880', '#dcc6a0'], n=.2), 'hat': M('straw', n=.12)}

    def pre(cv):
        P = cv.px
        P(21, 22, '#2a1a10'); P(22, 22, '#2a1a10'); P(26, 22, '#2a1a10'); P(27, 22, '#2a1a10')
        for x in range(21, 28): P(x, 25 + (1 if 22 < x < 26 else 0), '#5a3a20')
        P(20, 24, '#d87a6a'); P(28, 24, '#d87a6a')
        # 삐져나온 짚 (소매 끝, 옷 아래, 목)
        rng = R(5)
        for (x0, y0, dx, dy, n) in [(3, 35, -1, .5, 4), (45, 35, 1, .5, 4), (14, 58, 0, 1, 5), (30, 58, 0, 1, 5)]:
            for i in range(n):
                xx = x0 + rng.integers(-1, 3); yy = y0 + rng.integers(-1, 3)
                for j in range(3): P(xx + dx * j, yy + dy * j, '#dcbc5e' if j < 2 else '#a0802e')
        for x in range(19, 30, 2): P(x, 28, '#c19e40'); P(x, 29, '#dcbc5e')
        # 바느질 자국
        for y in range(49, 54, 2): P(27, y, '#3a2414')
    finish('scarecrow', sc, mats, shadow=[(24, 81, 10, 3)], pre=pre)


def laundry():
    W, H = 96, 72; sc = Sc(W, H)
    for x in (6, 90):
        sc.tube([(x, 70, 4.5), (x, 12, 3.6)], 'wood', amb=.2)
        sc.tube([(x, 13, 2.5), (x - 3, 6, 1.8)], 'wood', amb=.25); sc.tube([(x, 13, 2.5), (x + 3, 6, 1.8)], 'wood', amb=.25)
    nz = noise2(W, H, 1, 5, 4); k = sc.ids['wood']; sc.v[(sc.m == k) & (nz < .3)] -= .2
    line_y = lambda x: 11 + 7 * math.sin((x - 6) / 84 * math.pi)
    # 옷가지
    def garment(x0, w, h, mat, kind):
        y0 = line_y(x0 + w / 2) + 1
        if kind == 'shirt':  # 저고리: 소매가 옆으로
            sc.poly([(x0, y0), (x0 + w, y0), (x0 + w + 3, y0 + 7), (x0 + w, y0 + 8), (x0 + w - 2, y0 + h), (x0 + 2, y0 + h), (x0, y0 + 8), (x0 - 3, y0 + 7)], mat,
                    lambda X, Y: .62 + .22 * np.sin((X - x0) * .8) * 0 - (X - x0) / w * .3 + .1 * np.sin(X * .9))
            sc.poly([(x0 + w / 2 - 3, y0), (x0 + w / 2, y0 + 6), (x0 + w / 2 + 3, y0)], mat, .2)
        elif kind == 'skirt':  # 치마: 아래로 넓게 주름
            sc.poly([(x0 + 2, y0), (x0 + w - 2, y0), (x0 + w + 2, y0 + h), (x0 - 2, y0 + h)], mat,
                    lambda X, Y: .55 + .3 * np.sin((X - x0) * .9) - (X - x0) / w * .2)
            sc.rect(x0 + 2, y0, w - 4, 2, mat, .8)
        else:  # 수건/천
            sc.poly([(x0, y0), (x0 + w, y0 + .5), (x0 + w, y0 + h + 1), (x0, y0 + h)], mat,
                    lambda X, Y: .6 + .25 * np.sin((X - x0) * .7 + 1) - (X - x0) / w * .2)
            sc.rect(x0, y0 + h - 3, w, 1, mat, .25)
    garment(13, 14, 22, 'white', 'shirt')
    garment(33, 13, 30, 'blue', 'cloth')
    garment(51, 16, 34, 'pink', 'skirt')
    garment(73, 10, 18, 'white', 'cloth')
    mats = {'wood': M('wood', n=.25, cell=(1, 3)), 'white': M('white', n=.06), 'blue': M('x', c=['#2a4a6e', '#3e6690', '#5a86b0', '#80a8cc', '#a8c8e4'], n=.06),
            'pink': M('x', c=['#8a4058', '#b0607a', '#d0849a', '#e8a8ba', '#f6cad6'], n=.06)}

    def post(cv):
        # 빨랫줄 (외곽선 위에 그려서 가늘게)
        for x in range(6, 91):
            y = int(round(line_y(x)))
            if not cv.a[y, x, 3] or x in range(4, 9) or x in range(88, 93): cv.px(x, y, '#c8c0b0')
            if cv.a[y, x, 3]: cv.px(x, y, '#c8c0b0')
        # 빨래집게
        for x in (15, 25, 35, 45, 53, 65, 75, 81):
            y = int(round(line_y(x))); cv.px(x, y - 1, '#94683a'); cv.px(x, y, '#77502c'); cv.px(x, y + 1, '#77502c')
        # 물방울
        for x, y in [(40, 66), (60, 70), (20, 48)]: cv.px(x, y, (190, 220, 245, 160))
    finish('laundry', sc, mats, shadow=[(6, 69, 6, 2.2), (90, 69, 6, 2.2), (48, 66, 30, 2.6)], post=post, a_out=40, a_in=60)


def waterfall(f):
    W, H = 96, 144; sc = Sc(W, H)
    X, Y = sc.X, sc.Y
    n1 = noise2(W, H, 6, 6, 41); n2 = noise2(W, H, 7, 14, 42)
    # 절벽 (층층 바위)
    left = 3 + 4 * noise2(1, H, 1, 9, 43)[:, 0][:, None]
    right = 93 - 4 * noise2(1, H, 1, 9, 44)[:, 0][:, None]
    top = 4 + 4 * noise2(W, 1, 9, 1, 45)[0][None, :]
    cliff = (X > left) & (X < right) & (Y > top) & (Y < 120)
    lb = (Y + 5 * (n1 - .5) * 2) / 15.5
    t = lb % 1
    val = np.where(t < .16, .82, .56 - .3 * t) - .22 * (X - 48) / 48 + (np.floor(n2 * 4) / 4 - .4) * .25
    sc.put(cliff, val, 'stone')
    k = sc.ids['stone']
    sc.v[cliff & (np.abs(t - .16) < .05)] = .05  # 층 틈
    mm = cliff & (t < .2) & (n1 > .5)
    sc.m[mm] = sc.mid('moss'); sc.v[mm] = .45 + (n1[mm] - .5) * 2
    # 물기둥
    eL = 26 + 1.5 * np.sin(Y * .07); eR = 70 - 1.5 * np.sin(Y * .07 + 1)
    m = (X > eL) & (X < eR) & (Y > 6) & (Y < 124)
    u = (X - eL) / (eR - eL)
    strand = np.floor(X / 2)
    rs = np.random.default_rng(7); per = rs.choice([24, 32, 48], 64); ph = rs.random(64) * 48; ln = rs.uniform(.18, .4, 64)
    P = per[strand.astype(int)]; Ph = ph[strand.astype(int)]; Ln = ln[strand.astype(int)]
    st = ((Y - f * P / 2 + Ph) % P) / P
    val = .62 - .35 * (u - .45) ** 2 * 4 - .15 * (u > .7) + np.where(st < Ln, .3, 0) - np.where((st > .6) & (st < .68), .18, 0)
    sc.put(m, val, 'water')
    lip = m & (Y < 12)
    sc.v[lip] = .97 - (Y[lip] - 6) * .08
    # 웅덩이
    sc.blob(48, 128, 46, 14, 'pool', amb=.4)
    kp = sc.ids['pool']; pm = sc.m == kp
    d = np.sqrt(((X - 48) / 46) ** 2 + ((Y - 127) / 13) ** 2)
    sc.v[pm] = .5 - .28 * d[pm]
    ring = pm & (np.abs(((d * 5 - f * .5) % 1) - .5) < .07) & (d > .45) & (np.sin(X * .45 + Y * .3) > -.2)
    sc.v[ring] += .35
    # 거품 (떨어지는 곳)
    fr = R(60 + f)
    for i in range(20):
        x = 48 + fr.uniform(-23, 23); y = 121 + fr.uniform(-4, 5)
        sc.blob(x, y, fr.uniform(3, 6), fr.uniform(2, 3.4), 'foam', amb=.4, lift=.05)
    sc.blob(48, 120, 25, 4.5, 'foam', lobes=15, jag=.4, ph=f * 1.3, amb=.5, lift=.1)
    # 앞쪽 돌
    for (x, y, rx, ry) in [(5, 124, 7, 7), (91, 123, 7, 7), (13, 137, 9, 5.5), (82, 138, 10, 5.5), (32, 141, 6, 3), (63, 142, 7, 3)]:
        sc.blob(x, y, rx, ry, 'rock', amb=.2)
    mats = {'stone': M('stone', n=.12, cell=(3, 3), seed=5), 'rock': M('stone', n=.15, cell=(2, 2), seed=9), 'moss': M('moss', n=.3, seed=6),
            'water': M('water', n=.05, cell=(1, 6)), 'pool': M('water', n=.05),
            'foam': M('x', c=['#8ec0ea', '#cde7f8', '#eef8fe', '#ffffff'])}

    def pre(cv):
        rr = R(3)
        for i in range(16):  # 절벽 위 풀
            x = int(rr.integers(4, 92))
            if 24 < x < 72: continue
            y = int(top[0, x]) + 1
            cv.px(x, y, '#7e9c44'); cv.px(x, y - 1, '#9cb456'); cv.px(x + 1, y - 1, '#628236')

    def post(cv):
        fr = R(80 + f)
        for i in range(26):
            x = int(fr.integers(22, 74)); y = int(fr.integers(106, 118))
            if cv.a[y, x, 3]: cv.px(x, y, '#ffffff')
        for i in range(12):
            x = int(fr.integers(18, 78)); y = int(fr.integers(96, 112))
            cv.px(x, y, (235, 248, 255, 140))
    finish('waterfall_%d' % f, sc, mats, shadow=[], pre=pre, post=post)


if __name__ == '__main__':
    import time
    t0 = time.time()
    only = set(sys.argv[1:])
    jobs = [('pine', lambda: redpine('pine', 11)), ('pine2', lambda: pine('pine2', True, 23)), ('oak', oak), ('bigtree', bigtree),
            ('deadtree', deadtree), ('bush', bush), ('stump', stump), ('log', log), ('boulder', boulder), ('stones', stones),
            ('mushroom', mushroom), ('reeds', reeds), ('lily', lily), ('jars', jars), ('haystack', haystack), ('firewood', firewood),
            ('cart', cart), ('chicken', chicken), ('pagoda', pagoda), ('jangseung', jangseung), ('sotdae', sotdae),
            ('banner_r', lambda: banner('banner_r', ['#4a1210', '#6e1a16', '#922420', '#b03028', '#c84438', '#de6450'])),
            ('banner_b', lambda: banner('banner_b', ['#10203e', '#18305a', '#22427a', '#2c5698', '#3e6eb4', '#5a8ccc'])),
            ('torch', torch), ('sign', sign), ('scarecrow', scarecrow), ('laundry', laundry),
            ('waterfall', lambda: (waterfall(0), waterfall(1)))]
    for n, fn in jobs:
        if not only or n in only: fn()
    print('done %.1fs' % (time.time() - t0))
