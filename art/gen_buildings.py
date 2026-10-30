#!/usr/bin/env python3
"""부여전기 — 건물(bld/) · 대형 구조물(obj/) 도트 그림 생성기.

예전 16px 코드 그림(web/sprites.js chogaHouse/giwaHouse, web/tiles.js buildObjects)을
48px 타일 기준(3배)으로 다시 그린다. 빛은 왼쪽 위, 그림 아랫변 = 땅선.
실행: python3 art/gen_buildings.py
"""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
from PIL import Image, ImageDraw, ImageFont

# ───────────────────────── 팔레트 ─────────────────────────
TILE = ['#1d2027', '#282c34', '#343944', '#424854', '#515866', '#646c7b', '#7c8595']
THATCH = ['#5a4318', '#74572a', '#8f6f38', '#ab8a46', '#c4a254', '#d8b866', '#e8cc84']
STONE = '#8c897f'
RED = '#a33a2a'
BROWN = '#6b4423'
PLASTER = '#ece4cf'
PAPER = '#efe4c4'
DC = dict(dc=True, bg='#8a3324', g='#3f7a5e', g2='#6aa88a', r='#c0392b', y='#e0c040', w='#f0e6d0',
          b='#2c5a7a', frame='#7a3a26')
PLAIN = dict(dc=False, bg='#e4dcc6', wood='#7a4a2a', frame='#6b4423')
FONT = '/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc'


def P5(c):
    c = hexc(c) if isinstance(c, str) else tuple(c)
    if len(c) == 3: c = c + (255,)
    return [shade(c, -.5), shade(c, -.28), c, shade(c, .18), shade(c, .38)]


def col4(c):
    if isinstance(c, str): c = hexc(c)
    c = tuple(int(v) for v in c)
    return np.array(c + (255,) if len(c) == 3 else c, np.uint8)


# ───────────────────────── 기본 도구 (numpy) ─────────────────────────
def mk(w, h):
    cv = Canvas(w, h)
    cv.YY, cv.XX = np.mgrid[0:h, 0:w]
    cv.cache = {}
    return cv


def cached(cv, key, fn):
    if key not in cv.cache: cv.cache[key] = fn()
    return cv.cache[key]


def fbmc(cv, cell, octv, seed):
    return cached(cv, ('f', cell, octv, seed), lambda: fbm(cv.w, cv.h, cell, octv, seed))


def streak(cv, seed, vertical=True, stretch=8, cell=2):
    """한 방향으로 늘린 잡음 = 나뭇결/볏짚 결"""
    def f():
        if vertical:
            sm = value_noise(cv.w, cv.h // stretch + 3, cell, seed)
        else:
            sm = value_noise(cv.w // stretch + 3, cv.h, cell, seed)
        return np.array(Image.fromarray(sm.astype(np.float32), 'F').resize((cv.w, cv.h), Image.BILINEAR))
    return cached(cv, ('s', seed, vertical, stretch, cell), f)


def box(cv, x, y, w, h):
    return max(0, int(x)), max(0, int(y)), min(cv.w, int(x + w)), min(cv.h, int(y + h))


def rampm(t, cols):
    return ramp(np.clip(t, 0, .999), cols)


def fill(cv, m, c):
    if isinstance(c, np.ndarray) and c.ndim == 3: cv.a[m] = c[m]
    else: cv.a[m] = col4(c)


def rm(cv, x, y, w, h):
    m = np.zeros((cv.h, cv.w), bool)
    x0, y0, x1, y1 = box(cv, x, y, w, h)
    m[y0:y1, x0:x1] = True
    return m


def em(cv, cx, cy, rx, ry):
    return ((cv.XX + .5 - cx) / rx) ** 2 + ((cv.YY + .5 - cy) / ry) ** 2 <= 1


def pm(cv, pts):
    im = Image.new('L', (cv.w, cv.h), 0)
    ImageDraw.Draw(im).polygon([(float(a), float(b)) for a, b in pts], fill=1)
    return np.array(im) > 0


def sh(m, dx, dy):
    r = np.zeros_like(m); H, W = m.shape
    r[max(0, dy):H + min(0, dy), max(0, dx):W + min(0, dx)] = m[max(0, -dy):H + min(0, -dy), max(0, -dx):W + min(0, -dx)]
    return r


def edges(m):
    return m & ~sh(m, 0, 1), m & ~sh(m, 1, 0), m & ~sh(m, 0, -1), m & ~sh(m, -1, 0)  # 위, 왼, 아래, 오른


def shd(cv, m, f):
    a = cv.a[m, :3].astype(float)
    a = a * (1 + f) if f < 0 else a + (255 - a) * f
    cv.a[m, :3] = np.clip(a.round(), 0, 255)


def tint(cv, m, c, t):
    c = col4(c)[:3].astype(float)
    cv.a[m, :3] = np.clip((cv.a[m, :3] * (1 - t) + c * t).round(), 0, 255)


def bevel(cv, m, hi=.2, lo=-.25):
    t, l, b, r = edges(m)
    shd(cv, (b | r) & ~(t | l), lo); shd(cv, t | l, hi)


def opaque(cv):
    return cv.a[:, :, 3] > 0


def finish(cv, shadow=None):
    """외곽선 + 바닥 그림자(외곽선 뒤 투명 부분에만)"""
    outline(cv)
    if shadow:
        cx, cy, rx, ry = shadow
        m = em(cv, cx, cy, rx, ry) & ~opaque(cv)
        cv.a[m] = (0, 0, 0, 80)
        m2 = em(cv, cx + 2, cy, rx * .82, ry * .7) & (cv.a[:, :, 3] == 80)
        cv.a[m2] = (0, 0, 0, 96)
    return cv


def tmask(txt, size, vertical=False):
    try: f = ImageFont.truetype(FONT, size, index=1)
    except Exception: return None
    if vertical:
        ms = [tmask(ch, size) for ch in txt]
        if any(m is None for m in ms): return None
        w = max(m.shape[1] for m in ms); h = sum(m.shape[0] for m in ms) + 2 * (len(ms) - 1)
        out = np.zeros((h, w), bool); y = 0
        for m in ms:
            x = (w - m.shape[1]) // 2; out[y:y + m.shape[0], x:x + m.shape[1]] = m; y += m.shape[0] + 2
        return out
    im = Image.new('L', (size * len(txt) + 12, size + 12), 0)
    d = ImageDraw.Draw(im); d.fontmode = '1'; d.text((4, 2), txt, font=f, fill=255)
    a = np.array(im) > 127; ys, xs = np.nonzero(a)
    if not len(ys): return None
    return a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]


def stamp(cv, mask, x, y, c):
    if mask is None: return
    h, w = mask.shape; x, y = int(x), int(y)
    x0, y0, x1, y1 = box(cv, x, y, w, h)
    if x1 <= x0 or y1 <= y0: return
    v = cv.a[y0:y1, x0:x1]; v[mask[y0 - y:y1 - y, x0 - x:x1 - x]] = col4(c)


def tufts(cv, x0, x1, y, seed, n=None, cols=('#3f6a2a', '#5a8a36', '#7aa844')):
    """땅선의 풀 몇 포기"""
    rng = np.random.default_rng(seed)
    for _ in range(n or max(2, (x1 - x0) // 30)):
        x = int(rng.integers(x0, x1))
        for k in range(int(rng.integers(3, 6))):
            hh = int(rng.integers(2, 6)); xx = x + k - 2 + int(rng.integers(-1, 2))
            for j in range(hh): cv.px(xx + (j // 3) * (1 if k > 2 else -1) * 0, y - j, cols[min(2, j * 3 // hh)])


# ───────────────────────── 재질 ─────────────────────────
def wood(cv, x, y, w, h, c, seed=0, vertical=True, prof=True):
    """나뭇결 + 단면 명암(왼/위 밝게)"""
    x0, y0, x1, y1 = box(cv, x, y, w, h)
    if x1 <= x0 or y1 <= y0: return
    g = streak(cv, seed % 7, vertical, 9, 2)[y0:y1, x0:x1] * .65 + streak(cv, seed % 5 + 10, vertical, 4, 1)[y0:y1, x0:x1] * .35
    if vertical:
        f = (cv.XX[y0:y1, x0:x1] - x) / max(w - 1, 1)
        p = np.interp(f, [0, .18, .45, .78, 1], [.9, .7, .55, .38, .14]) if prof else .55
    else:
        f = (cv.YY[y0:y1, x0:x1] - y) / max(h - 1, 1)
        p = np.interp(f, [0, .3, .7, 1], [.86, .6, .45, .14]) if prof else .55
    cv.a[y0:y1, x0:x1] = rampm(p + (g - .5) * .5, P5(c))


def stone_face(cv, x, y, w, h, base=STONE, rowh=8, minw=12, maxw=26, seed=0, moss=.0):
    """줄눈이 있는 돌 쌓기 면"""
    rng = np.random.default_rng(seed)
    pal = P5(base)
    cv.rect(x, y, w, h, shade(base, -.5))
    n = fbmc(cv, 6, 3, seed % 4 + 40)
    mn = fbmc(cv, 10, 3, seed % 4 + 60)
    yy, row = y, 0
    while yy < y + h:
        rh = min(rowh, y + h - yy)
        xx = x - (int(rng.integers(minw // 2, maxw // 2 + 1)) if row % 2 else 0)
        while xx < x + w:
            bw = int(rng.integers(minw, maxw + 1))
            bx0, bx1 = max(x, xx), min(x + w, xx + bw - 1)
            by0, by1 = yy, yy + rh - 1
            if bx1 - bx0 >= 2 and by1 - by0 >= 2:
                tone = rng.normal(0, 1) * .09 + (.06 if row == 0 else 0)
                sub = n[by0:by1, bx0:bx1]
                cv.a[by0:by1, bx0:bx1] = rampm(.5 + (sub - .5) * 1.1 + tone, pal[:4])
                cv.a[by0, bx0:bx1] = pal[4] if tone > -.05 else pal[3]
                cv.a[by0:by1, bx0] = pal[3]
                cv.a[by1 - 1, bx0 + 1:bx1] = pal[1]
                cv.a[by0 + 1:by1, bx1 - 1] = pal[1]
                if rng.random() < .35:  # 깨진 모서리/점
                    cx_, cy_ = int(rng.integers(bx0 + 1, bx1)), int(rng.integers(by0 + 1, by1))
                    cv.a[cy_, cx_] = pal[0]
            xx += bw
        yy += rh; row += 1
    if moss > 0:  # 아래쪽 이끼
        x0, y0, x1, y1 = box(cv, x, y, w, h)
        f = (cv.YY[y0:y1, x0:x1] - y) / max(h, 1)
        mm = (mn[y0:y1, x0:x1] + f * moss) > 1.0
        v = cv.a[y0:y1, x0:x1]
        mc = np.where(mn[y0:y1, x0:x1, None] > .62, col4('#6f8a44'), col4('#556e36'))
        v[mm] = mc[mm]


def base_platform(cv, x, y, w, h, top=5, base=STONE, seed=1, rowh=9, minw=14, maxw=32, moss=.4):
    """기단: 윗면(밝은 띠) + 앞면(돌 쌓기)"""
    pal = P5(base)
    x0, y0, x1, y1 = box(cv, x, y, w, top)
    n = fbmc(cv, 8, 3, seed % 3 + 80)[y0:y1, x0:x1]
    cv.a[y0:y1, x0:x1] = rampm(.5 + (n - .5) * .9, [pal[2], pal[3], pal[3], shade(base, .3)])
    cv.a[y1 - 1, x0:x1] = shade(base, .5)
    stone_face(cv, x, y + top, w, h - top, base, rowh, minw, maxw, seed, moss)


def plaster(cv, x, y, w, h, seed=0, base=PLASTER):
    x0, y0, x1, y1 = box(cv, x, y, w, h)
    n = fbmc(cv, 9, 3, seed % 3 + 90)[y0:y1, x0:x1]
    cv.a[y0:y1, x0:x1] = rampm(.55 + (n - .5) * 1.0, [shade(base, -.12), shade(base, -.05), base, shade(base, .25)])


def mud(cv, x, y, w, h, base, seed=0):
    x0, y0, x1, y1 = box(cv, x, y, w, h)
    n = fbmc(cv, 10, 3, seed % 3 + 20)[y0:y1, x0:x1] * .7 + fbmc(cv, 3, 2, seed % 3 + 30)[y0:y1, x0:x1] * .3
    cv.a[y0:y1, x0:x1] = rampm(.5 + (n - .5) * 1.6, [shade(base, -.17), shade(base, -.08), base, shade(base, .1)])
    rng = np.random.default_rng(seed)
    for _ in range((x1 - x0) * (y1 - y0) // 36):  # 짚 부스러기
        xx, yy = int(rng.integers(x0, x1)), int(rng.integers(y0, y1))
        c = shade(base, -.24) if rng.random() < .6 else shade(base, .2)
        cv.px(xx, yy, c)
        if rng.random() < .55 and xx + 1 < x1: cv.px(xx + 1, yy + (1 if rng.random() < .3 else 0), c)


def lattice(cv, x, y, w, h, frame, paper=PAPER, style='tti', panel=0, seed=0, handle=True):
    """창호지 바른 살창문"""
    fp = P5(frame)
    wood(cv, x, y, w, h, frame, seed + 3, True)
    cv.a[y, x:x + w] = fp[3]; cv.a[y:y + h, x] = fp[3]
    ix, iy, iw = x + 2, y + 2, w - 4
    ih = h - 4 - (panel + 2 if panel else 0)
    x0, y0, x1, y1 = box(cv, ix, iy, iw, ih)
    if x1 - x0 < 2 or y1 - y0 < 2: return
    n = fbmc(cv, 5, 2, 7)[y0:y1, x0:x1]
    gx = (cv.XX[y0:y1, x0:x1] - ix) / max(iw, 1)
    pp = [shade(paper, -.2), shade(paper, -.09), hexc(paper), shade(paper, .14)]
    cv.a[y0:y1, x0:x1] = rampm(.68 - gx * .3 + (n - .5) * .5, pp)
    cv.a[y0, x0:x1] = shade(paper, -.28); cv.a[y0:y1, x0] = shade(paper, -.18)
    bar = fp[1]; sp = shade(paper, -.13)
    if style == 'tti':
        for xx in range(ix + 3, ix + iw - 2, 4):
            cv.a[y0:y1, xx] = bar
            if xx + 1 < x1: cv.a[y0 + 1:y1, xx + 1] = np.where(cv.a[y0 + 1:y1, xx + 1, :1] == bar[0], cv.a[y0 + 1:y1, xx + 1], sp)
        for gy in (iy + 2, iy + ih // 2 - 2, iy + ih - 6):
            for k in (0, 2, 4):
                if y0 <= gy + k < y1: cv.a[gy + k, x0:x1] = bar
    elif style == 'grid':
        for xx in range(ix + 3, ix + iw - 1, 4): cv.a[y0:y1, xx] = bar
        for yy in range(iy + 3, iy + ih - 1, 4): cv.a[yy, x0:x1] = bar
    elif style == 'yong':  # 용자살
        cx = ix + iw // 2; cv.a[y0:y1, cx] = bar
        for yy in (iy + ih // 3, iy + 2 * ih // 3): cv.a[yy, x0:x1] = bar
    elif style == 'bars':  # 감옥 창살
        cv.a[y0:y1, x0:x1] = rampm(np.full((y1 - y0, x1 - x0), .3) + (cv.YY[y0:y1, x0:x1] - iy) / ih * .4, ['#120c08', '#1e1610', '#2a2018'])
        for xx in range(ix + 1, ix + iw - 1, 5):
            wood(cv, xx, iy, 3, ih, '#5a3a20', seed + xx)
    if panel:
        py = y + h - 2 - panel
        wood(cv, x + 2, py, w - 4, panel, frame, seed + 5, False, prof=False)
        cv.a[py, x + 2:x + w - 2] = fp[1]
        if w > 10 and panel > 4:
            cv.rect(x + 4, py + 2, w - 8, panel - 4, fp[1]); cv.rect(x + 5, py + 3, w - 10, panel - 6, fp[2])
            cv.rect(x + 5, py + 3, w - 10, 1, fp[3])
    if handle and h > 24:
        cv.px(x + w - 4, y + h // 2, '#d8b040'); cv.px(x + w - 4, y + h // 2 + 1, '#8a6a20')


def plank_door(cv, x, y, w, h, c, seed=0, double=True, bands=True, studs=None):
    fp = P5(c)
    wood(cv, x, y, w, h, c, seed, True, prof=False)
    for xx in range(x + 4, x + w - 2, 5):
        cv.a[y:y + h, xx] = fp[1]; cv.a[y:y + h, xx + 1] = fp[3]
    cv.rect(x, y, w, 2, fp[1]); cv.rect(x, y, 2, h, fp[1]); cv.rect(x + w - 2, y, 2, h, fp[0])
    if double:
        m = x + w // 2; cv.rect(m - 1, y, 1, h, fp[0]); cv.rect(m, y, 1, h, fp[3])
    if bands:
        for by in (y + 5, y + h - 8):
            cv.rect(x + 2, by, w - 4, 2, '#3c3a3e'); cv.rect(x + 2, by, w - 4, 1, '#6a686e')
            for xx in range(x + 4, x + w - 3, 6): cv.px(xx, by, '#a09ea4')
    if studs:
        for yy in range(y + 5, y + h - 3, 7):
            for xx in range(x + 4, x + w - 3, 6):
                cv.rect(xx, yy, 2, 2, '#b08a20'); cv.px(xx, yy, '#f8e070')
    if double:
        m = x + w // 2
        for dx in (-4, 3):
            cv.rect(m + dx, y + h // 2, 2, 3, '#d8b040'); cv.px(m + dx, y + h // 2 + 2, '#7a5a10')


def pillar(cv, x, y, w, h, c, seed=0, plinth=True):
    wood(cv, x, y, w, h, c, seed, True)
    if plinth:
        pb = y + h
        pal = P5(STONE)
        cv.rect(x - 2, pb - 4, w + 4, 4, pal[2]); cv.rect(x - 2, pb - 4, w + 4, 1, pal[4])
        cv.rect(x - 2, pb - 4, 1, 4, pal[3]); cv.rect(x + w + 1, pb - 4, 1, 4, pal[1]); cv.rect(x - 2, pb - 1, w + 4, 1, pal[1])


def nbays(width, minw=40, maxw=999):
    n = max(1, width // minw)
    if n % 2 == 0: n -= 1
    return max(1, n)


# ───────────────────────── 초가 지붕 ─────────────────────────
def thatch_roof(cv, x0, x1, rt, rb, seed=0, pal=THATCH, ropes=True, ridge=True, flat=.42, crown=.55):
    W = x1 - x0; cx = (x0 + x1) / 2; hwB = W / 2
    YY, XX = cv.YY, cv.XX
    u = (XX + .5 - cx) / hwB; au = np.abs(u)
    s = np.clip((au - flat) / (1 - flat), 0, 1)
    Hc = (rb - rt) * crown
    ytop = rt + Hc * (1 - np.sqrt(np.clip(1 - s ** 2, 0, 1)))
    rng = np.random.default_rng(seed)
    jx = np.repeat(rng.integers(0, 4, W // 2 + 2), 2)[:cv.w] if True else 0
    jit = np.zeros(cv.w); jit[:len(jx)] = jx[:cv.w]
    ybot = rb + jit[None, :] * (au < .985)
    m = (au <= 1) & (YY >= ytop) & (YY <= ybot)
    st = streak(cv, seed % 5 + 100, True, 6, 1) * .55 + streak(cv, seed % 5 + 110, True, 10, 2) * .45
    d = YY - ytop
    v = np.clip((YY - rt) / (rb - rt), 0, 1)
    L = .7 - .22 * v - .14 * u - .18 * s * (u > 0) + .06 * s * (u < 0)
    L = L + (st - .5) * .55
    lay = (d.astype(int) + (st * 4).astype(int)) % 13
    L = L - .2 * (lay >= 11) + .08 * (lay <= 1)
    L = L - .28 * (YY > rb - 5) - .12 * ((YY > rb - 9) & (YY <= rb - 5))
    L = L + .12 * (d < 2)
    colr = rampm(L, pal)
    fill(cv, m, colr)
    # 처마 끝 볏짚 끝(아래로 삐친 가닥)
    tips = m & (YY >= ybot - 1) & (st > .55)
    fill(cv, tips, pal[3])
    if ropes:
        v_c = np.clip((YY - rt) / max(Hc, 1), 0, 1)
        sr = np.sqrt(np.clip(1 - (1 - v_c) ** 2, 0, 1))
        rowhw = np.where(YY >= rt + Hc, 1.0, flat + sr * (1 - flat))
        q = u / np.maximum(rowhw, .05)
        sp = 21 / hwB
        k = np.round(q / sp)
        dist = np.abs(q - k * sp) * rowhw * hwB
        rope = m & (dist < 1.0) & (np.abs(k * sp) < .97) & (YY < rb - 3) & (d > 3)
        hl = [0, 0]
        hrope = m & False
        for frac in (.42, .74):
            yl = rt + (rb - rt) * frac
            hrope |= m & (np.abs(YY - yl - (ytop - rt) * .4) < 1.0) & (au < .97)
        allr = rope | hrope
        shad = sh(allr, 1, 1) & m & ~allr
        shd(cv, shad, -.2)
        fill(cv, allr, '#6a4e1e')
        tw = allr & (((XX + YY) % 3) == 0)
        fill(cv, tw, '#9a7a3c')
    if ridge:  # 용마름 (엮은 짚 마루)
        rw = hwB * (flat + .1)
        rmk = (np.abs(XX + .5 - cx) <= rw) & (YY >= rt - 5) & (YY <= rt + 5)
        endc = (np.abs(XX + .5 - cx) > rw - 5) & ((((np.abs(XX + .5 - cx) - (rw - 5)) / 5) ** 2 + ((YY + .5 - rt) / 5.5) ** 2) > 1)
        rmk &= ~endc
        p = ((XX + np.abs(YY - rt) * 1).astype(int) // 2) % 2
        Lr = .55 - .25 * ((YY - rt + 5) / 10) - .1 * (XX - cx) / rw + .18 * p - .05
        fill(cv, rmk, rampm(Lr, ['#6a5426', '#87703a', '#a08a4c', '#b8a262', '#ccb878']))
        tt, ll, bb, rr = edges(rmk)
        fill(cv, bb, '#4e3c18')
        fill(cv, tt & (XX < cx), '#dcc888')
    return m


# ───────────────────────── 기와 지붕 ─────────────────────────
def tile_roof(cv, cx, hwT, hwB, r0, rb, lift, seed=0, pal=TILE, colw=6, dc=True, ridge_h=8,
              mortar='#d6d2c4', moss=.0, palace=False, rafh=6):
    """팔작지붕 앞면: 기와 골(수키와/암키와), 처마 곡선(양끝 들림), 내림마루, 용마루"""
    YY, XX = cv.YY, cv.XX
    yc = rb - lift
    t = np.clip((YY - r0) / max(yc - r0, 1), 0, 1)
    hw = hwT + (hwB - hwT) * t ** 1.9
    dx = XX + .5 - cx; adx = np.abs(dx); au = adx / hwB
    ybot = rb - lift * au ** 3.2
    m = (adx <= hw) & (YY >= r0) & (YY <= ybot)
    # ── 처마 밑(서까래) ──
    und = (adx <= hwB - 1) & (YY > ybot) & (YY <= rb + rafh)
    if dc:
        fill(cv, und, '#2e3a30')
        rf = und & ((XX % 4) == 0); fill(cv, rf, '#3f6a52')
        ends = und & (YY >= rb + rafh - 3) & (adx < hwB - 6)
        ph = XX % 4
        fill(cv, ends & (ph != 3), DC['g2'])
        fill(cv, ends & (ph == 1) & (YY == rb + rafh - 2), DC['y'])
        fill(cv, ends & (ph == 3), '#22281f')
    else:
        fill(cv, und, '#3a2a1e')
        rf = und & ((XX % 4) == 0); fill(cv, rf, '#5a4028')
        ends = und & (YY >= rb + rafh - 3) & (adx < hwB - 6) & ((XX % 4) != 3)
        fill(cv, ends, '#9a7448')
        fill(cv, ends & ((XX % 4) == 0) & (YY == rb + rafh - 3), '#b88e5a')
    # ── 기와 면 ──
    ucol = dx * (hwB / np.maximum(hw, 1)) / colw
    ph = ucol - np.floor(ucol + .5) + .5  # 0..1
    lv = np.select([ph < .14, ph < .32, ph < .5, ph < .64], [.86, .7, .56, .16], .36)
    cour = ((YY - r0).astype(int)) % 5
    convex = ph < .5
    lv = lv + np.where(convex & (cour == 0), .12, 0) + np.where(convex & (cour == 4), -.1, 0) + np.where(~convex & (cour == 0), -.06, 0)
    g = .1 - .18 * (YY - r0) / max(rb - r0, 1) - .06 * dx / hwB
    n = fbmc(cv, 7, 3, seed % 3 + 120)
    L = lv + g + (n - .5) * .3
    colr = rampm(L, pal)
    fill(cv, m, colr)
    if moss > 0:
        mn = fbmc(cv, 11, 3, seed % 3 + 130)
        mm = m & (mn > 1 - moss * .4) & ~convex
        tint(cv, mm, '#6a7a40', .5)
    # 막새(처마 끝 기와)
    band = m & (ybot - YY < 4)
    eb = band & convex
    fill(cv, band & ~convex, pal[1])
    fill(cv, eb, pal[4]); fill(cv, eb & (ph < .14), pal[5]); fill(cv, eb & (ph > .38), pal[3])
    fill(cv, band & (ybot - YY < 1), pal[0])
    fill(cv, eb & (ybot - YY >= 1.5) & (ybot - YY < 2.5) & (ph > .2) & (ph < .32), pal[2])
    # 내림마루(지붕 옆선)
    e = hw - adx
    hip = m & (e < 4.5) & (YY < ybot - 2)
    left = dx < 0
    fill(cv, hip & (e < 2), np.where(left[..., None], col4(pal[3]), col4(pal[2])))
    fill(cv, hip & (e < 1), np.where(left[..., None], col4(pal[5]), col4(pal[3])))
    if mortar: fill(cv, hip & (e >= 2) & (e < 3), mortar)
    fill(cv, hip & (e >= 3), pal[0])
    if palace:  # 잡상
        for sgn in (-1, 1):
            for i in range(4):
                tt = .52 + i * .1
                yy = r0 + (yc - r0) * tt
                ww = hwT + (hwB - hwT) * tt ** 1.9
                xx = cx + sgn * (ww - 2)
                cv.rect(int(xx) - 1, int(yy) - 3, 3, 3, pal[2]); cv.px(int(xx) - 1, int(yy) - 3, pal[4]); cv.px(int(xx), int(yy) - 4, pal[3])
    # 추녀 끝 들림 장식
    for sgn in (-1, 1):
        xx = cx + sgn * (hwB - 1)
        tip = pm(cv, [(xx - sgn * 5, yc + 1), (xx + sgn * 1.5, yc - 5), (xx + sgn * 2, yc - 3), (xx, yc + 3)])
        fill(cv, tip, pal[2]); fill(cv, tip & sh(tip, 0, -1) & ~sh(tip, 0, 1), pal[4])
    # 용마루
    rx0, rx1 = int(cx - hwT - 3), int(cx + hwT + 3)
    ry0 = r0 - ridge_h + 1
    rows = [pal[4], pal[3], pal[2], pal[1], pal[3], pal[2], mortar or pal[2], pal[0]]
    for i in range(ridge_h):
        rr = rows[int(i * 8 / ridge_h)]
        cv.rect(rx0, ry0 + i, rx1 - rx0, 1, rr)
    for xx in range(rx0 + 6, rx1 - 4, 9): cv.rect(xx, ry0 + 1, 1, ridge_h - 3, pal[1])
    # 망와 / 취두 (양끝 솟음)
    big = 4 if palace else 0
    for sgn in (-1, 1):
        ex = rx0 if sgn < 0 else rx1
        pts = [(ex - sgn * 1, ry0 + ridge_h - 1), (ex - sgn * 1, ry0 - 2 - big), (ex + sgn * (3 + big // 2), ry0 - 6 - big),
               (ex + sgn * (2 + big // 2), ry0 - 1), (ex + sgn * 1, ry0 + ridge_h - 1)]
        if sgn > 0: pts = [(ex - 1, ry0 + ridge_h - 1), (ex - 1, ry0 - 2 - big), (ex + 3 + big // 2, ry0 - 6 - big), (ex + 2 + big // 2, ry0 - 1), (ex + 1, ry0 + ridge_h - 1)]
        else: pts = [(ex + 1, ry0 + ridge_h - 1), (ex + 1, ry0 - 2 - big), (ex - 3 - big // 2, ry0 - 6 - big), (ex - 2 - big // 2, ry0 - 1), (ex - 1, ry0 + ridge_h - 1)]
        tm = pm(cv, pts)
        fill(cv, tm, pal[2]); bevel(cv, tm, .3, -.3)
        if palace:
            cv.px(ex + sgn * 1, ry0 - 3, '#e0c040')
    return m


# ───────────────────────── 단청 띠 ─────────────────────────
def dc_band(cv, xl, xr, y0, y1, pcs, sch, seed=0, beam_h=6):
    """공포대(y0..y1-beam_h) + 창방(y1-beam_h..y1). pcs = 기둥 중심 x들"""
    yb = y1 - beam_h
    if sch.get('dc'):
        plaster(cv, xl, y0, xr - xl, yb - y0, seed, sch['bg'])
        cv.rect(xl, y0, xr - xl, 2, sch['g']); cv.rect(xl, y0 + 2, xr - xl, 1, '#22403a')
        for xx in range(xl + 2, xr - 1, 4): cv.px(xx, y0, sch['y'])
        mids = [(pcs[i] + pcs[i + 1]) / 2 for i in range(len(pcs) - 1)]
        for k, px_ in enumerate(list(pcs) + mids):
            big = k < len(pcs)
            px_ = int(px_)
            aw = 10 if big else 7
            # 첨차 팔
            cv.rect(px_ - aw, yb - 6, aw * 2, 3, sch['g']); cv.rect(px_ - aw, yb - 6, aw * 2, 1, sch['g2'])
            cv.rect(px_ - aw + 1, yb - 3, aw * 2 - 2, 1, sch['r'])
            cv.px(px_ - aw, yb - 4, sch['w']); cv.px(px_ + aw - 1, yb - 4, sch['w'])
            # 소로
            for ox in ((-aw + 1, -2, aw - 4) if big else (-2,)):
                cv.rect(px_ + ox, yb - 9, 4, 3, sch['y']); cv.rect(px_ + ox, yb - 9, 4, 1, '#f8e890'); cv.px(px_ + ox + 3, yb - 7, '#9a7a20')
            # 주두
            cv.rect(px_ - 4, yb - 3, 8, 3, sch['g']); cv.rect(px_ - 4, yb - 3, 8, 1, sch['y']); cv.rect(px_ - 3, yb - 1, 6, 1, '#22403a')
        # 창방
        cv.rect(xl, yb, xr - xl, beam_h, sch['g'])
        cv.rect(xl, yb, xr - xl, 1, sch['g2']); cv.rect(xl, y1 - 1, xr - xl, 1, '#22403a')
        stripes = [sch['r'], sch['w'], sch['y'], sch['w'], sch['b'], sch['b'], sch['w']]
        for p in pcs:
            p = int(p)
            for i, c in enumerate(stripes):
                for sgn in (-1, 1):
                    xx = p + sgn * (5 + i)
                    if xl <= xx < xr: cv.rect(xx, yb + 1, 1, beam_h - 2, c)
        for p in mids:
            p = int(p)
            cv.rect(p - 2, yb + 1, 4, beam_h - 2, sch['y']); cv.rect(p - 1, yb + 2, 2, beam_h - 4, sch['r'])
            cv.px(p - 4, yb + beam_h // 2, sch['w']); cv.px(p + 3, yb + beam_h // 2, sch['w'])
    else:
        plaster(cv, xl, y0, xr - xl, yb - y0, seed, sch['bg'])
        wood(cv, xl, y0, xr - xl, 3, sch['wood'], seed + 1, False)
        for px_ in pcs:
            px_ = int(px_)
            wood(cv, px_ - 8, yb - 5, 16, 3, sch['wood'], seed + 2, False)
            wood(cv, px_ - 4, yb - 2, 8, 2, sch['wood'], seed + 3, False)
            wood(cv, px_ - 2, y0 + 3, 4, yb - 5 - y0 - 3, sch['wood'], seed + 4, True)
        wood(cv, xl, yb, xr - xl, beam_h, sch['wood'], seed + 5, False)


def plaque(cv, cx, y, w, h, txt=None, dc=True, field='#e0c040', ink='#3a1e10'):
    x = int(cx - w / 2)
    cv.rect(x - 1, y - 3, 2, 3, '#4a3a2a'); cv.rect(x + w - 1, y - 3, 2, 3, '#4a3a2a')
    cv.rect(x, y, w, h, '#3a2416')
    if dc:
        cv.rect(x + 1, y + 1, w - 2, h - 2, DC['g']); cv.rect(x + 1, y + 1, w - 2, 1, DC['g2'])
        for (ax, ay) in ((x + 1, y + 1), (x + w - 3, y + 1), (x + 1, y + h - 3), (x + w - 3, y + h - 3)):
            cv.rect(ax, ay, 2, 2, DC['r'])
    else:
        cv.rect(x + 1, y + 1, w - 2, h - 2, '#6b4423')
    fx, fy, fw, fh = x + 3, y + 3, w - 6, h - 6
    x0, y0, x1, y1 = box(cv, fx, fy, fw, fh)
    gx = (cv.XX[y0:y1, x0:x1] - fx) / max(fw, 1); gy = (cv.YY[y0:y1, x0:x1] - fy) / max(fh, 1)
    cv.a[y0:y1, x0:x1] = rampm(.8 - gx * .35 - gy * .3, ['#a8841c', '#c8a028', field, '#f2da78'])
    cv.rect(fx, fy, fw, 1, '#f8e8a0')
    if txt:
        tm = tmask(txt, max(9, fh + 1))
        if tm is not None and tm.shape[1] > fw - 2:
            tm = tmask(txt, max(8, fh - 1))
        if tm is not None:
            th, tw = tm.shape
            stamp(cv, tm, fx + (fw - tw) // 2 + 1, fy + (fh - th) // 2 + 1, '#c8a028')
            stamp(cv, tm, fx + (fw - tw) // 2, fy + (fh - th) // 2, ink)
    else:
        for i in range(2):
            xx = fx + fw // 3 * (i + 1) - 2
            cv.rect(xx, fy + 2, 3, fh - 4, ink)


def flag(cv, px_, top, length, col, w=22, fh=16, side=-1, txt=None, seed=0):
    """깃대 + 펄럭이는 천"""
    wood(cv, px_, top, 2, length, '#4a2e17', seed, True)
    cv.rect(px_ - 1, top - 2, 4, 2, '#e0c040'); cv.px(px_, top - 3, '#f8e070')
    cp = P5(col)
    for i in range(w):
        yo = round(math.sin(i / 3.5 + seed) * 1.6)
        xx = px_ - 1 - i if side < 0 else px_ + 2 + i
        slope = math.cos(i / 3.5 + seed)
        c0 = cp[3] if slope > .3 else (cp[1] if slope < -.4 else cp[2])
        hh = fh - (i * 2 // w)
        cv.rect(xx, top + 2 + yo, 1, hh, c0)
        cv.px(xx, top + 2 + yo, cp[4] if slope > .3 else cp[3])
        cv.px(xx, top + 1 + yo + hh, cp[0])
        if i == w - 1:
            for k in range(0, hh, 3): cv.px(xx + side, top + 3 + yo + k, cp[1])
    if txt:
        tm = tmask(txt, fh - 4)
        if tm is not None:
            x = px_ - 1 - w // 2 - tm.shape[1] // 2 if side < 0 else px_ + 2 + w // 2 - tm.shape[1] // 2
            stamp(cv, tm, x, top + 4, '#f4ecd8')


def lantern(cv, cx, y, col='#c0392b', length=4):
    cv.rect(cx, y, 1, length, '#3a2a1a')
    yy = y + length
    cp = P5(col)
    cv.rect(cx - 2, yy, 5, 2, '#3a2a1a')
    lm = em(cv, cx + .5, yy + 6.5, 4, 5)
    fill(cv, lm, cp[2]); bevel(cv, lm, .25, -.35)
    fill(cv, em(cv, cx - .5, yy + 5.5, 1.6, 2.6) & lm, '#f8d070')
    for k in (yy + 4, yy + 7, yy + 9): cv.rect(cx - 3, k, 7, 1, cp[1])
    cv.rect(cx - 2, yy + 11, 5, 2, '#3a2a1a'); cv.rect(cx, yy + 13, 1, 3, '#e0c040')


def jar(cv, cx, by, s=1.0, col='#5a3a22'):
    rx, ry = 7 * s, 8 * s
    m = em(cv, cx, by - ry, rx, ry) & (cv.YY < by)
    cp = P5(col)
    yy = (cv.YY - (by - 2 * ry)) / (2 * ry); xx = (cv.XX - cx) / rx
    fill(cv, m, rampm(.6 - xx * .35 - yy * .2, cp[:4]))
    fill(cv, em(cv, cx - rx * .4, by - ry * 1.3, max(1, rx * .2), max(1, ry * .25)) & m, cp[4])
    cv.rect(int(cx - rx * .55), int(by - 2 * ry - 1), int(rx * 1.1) + 1, 3, cp[1])
    cv.rect(int(cx - rx * .55), int(by - 2 * ry - 1), int(rx * 1.1) + 1, 1, cp[3])


def pepper_string(cv, x, y, n=8, kind='pepper'):
    cv.rect(x, y, 1, n * 4 + 2, '#b8a070')
    for i in range(n):
        yy = y + 2 + i * 4
        if kind == 'pepper':
            o = 1 if i % 2 else -1
            for dx, c in ((-3 + o, '#a02414'), (1 + o, '#d03a20')):
                cv.rect(x + dx, yy, 2, 5, c); cv.px(x + dx, yy, '#f07050')
            cv.px(x - 1, yy, '#3a6a2a')
            cv.px(x, yy + 1, '#f07050')
        else:  # 마늘
            for dx in (-2, 1):
                cv.rect(x + dx, yy, 3, 3, '#ece4d4'); cv.px(x + dx, yy, '#ffffff'); cv.px(x + dx + 2, yy + 2, '#b8ac98')


def gourd(cv, cx, cy, r=5):
    for (ox, oy, rr) in ((-9, 2, 5), (8, 3, 4)):
        lf = em(cv, cx + ox, cy + oy, rr + 1, rr * .6)
        fill(cv, lf, '#4a7a30'); fill(cv, lf & sh(lf, 0, 1) & ~sh(lf, 0, 2) , '#6a9a40')
    g = em(cv, cx, cy, r, r * .85)
    fill(cv, g, rampm(.65 - (cv.XX - cx) / r * .3 - (cv.YY - cy) / r * .3, ['#a8b088', '#d0d4b0', '#e8ead0', '#fafaf0']))
    cv.px(cx, cy - r, '#4a6a2a')


def shoes(cv, cx, y):
    for dx in (-5, 1):
        cv.rect(cx + dx, y, 4, 2, '#f4f0e6'); cv.px(cx + dx, y + 1, '#c8c0b0'); cv.px(cx + dx + 3, y, '#ffffff')


def dolstep(cv, cx, y, w=20):
    """댓돌"""
    pal = P5('#9a968c')
    cv.rect(int(cx - w / 2), y, w, 4, pal[2]); cv.rect(int(cx - w / 2), y, w, 1, pal[4]); cv.rect(int(cx - w / 2), y + 3, w, 1, pal[1])


def eave_shadow(cv, x, y, w, h=9):
    shd(cv, rm(cv, x, y, w, 4) & opaque(cv), -.36)
    shd(cv, rm(cv, x, y + 4, w, h - 4) & opaque(cv), -.18)


def steps(cv, cx, top, bottom, w0, n=3, base=STONE, seed=0):
    pal = P5(shade(base, .06))
    hh = (bottom - top) / n
    n_ = fbmc(cv, 5, 2, 150)
    for i in range(n):
        y = int(top + i * hh); y2 = int(top + (i + 1) * hh)
        ww = w0 + i * 8; x = int(cx - ww / 2)
        x0, y0, x1, y1 = box(cv, x, y, ww, y2 - y)
        cv.a[y0:y1, x0:x1] = rampm(.45 + (n_[y0:y1, x0:x1] - .5) * .8, pal[1:4])
        cv.rect(x, y, ww, 2, pal[4]); cv.rect(x, y + 2, ww, 1, pal[3])
        cv.rect(x, y2 - 1, ww, 1, pal[0])
    # 소맷돌
    wb = w0 + (n - 1) * 8
    for sgn in (-1, 1):
        xe = cx + sgn * (wb / 2 + 2)
        pts = [(xe - 3, top - 2), (xe + 3, top - 2), (xe + 3 + sgn * 0, bottom), (xe - 3, bottom)]
        mm = pm(cv, pts)
        fill(cv, mm, pal[2]); bevel(cv, mm, .3, -.3)


# ───────────────────────── 초가집 ─────────────────────────
def choga(W, H=168, wall='#e4d6b4', seed=0, kinds=None, door='lattice', pc=BROWN, roof_pal=THATCH,
          wallstyle='mud', extras=(), flag_=None, door_w=None, gourds=False, shape=(.42, .55)):
    cv = mk(W, H)
    baseTop = H - 22
    wl, wr = 10, W - 10
    wallTop = baseTop - 46
    rt, rb = 12, wallTop + 6
    pw = 6
    bays = nbays(wr - wl, 38 if W <= 150 else 44)
    xs = [round(wl + (wr - wl - pw) * i / bays) for i in range(bays + 1)]
    mid = bays // 2
    if kinds and len(kinds) != bays: kinds = (kinds * bays)[:bays]
    kinds = kinds or (['window'] * bays)
    if wallstyle == 'mud': mud(cv, wl, wallTop, wr - wl, baseTop - wallTop, wall, seed)
    elif wallstyle == 'stone':
        stone_face(cv, wl, wallTop, wr - wl, baseTop - wallTop, wall, 7, 10, 20, seed + 3)
    elif wallstyle == 'open':
        x0, y0, x1, y1 = box(cv, wl, wallTop, wr - wl, baseTop - wallTop)
        cv.a[y0:y1, x0:x1] = rampm(.15 + (cv.YY[y0:y1, x0:x1] - wallTop) / 46 * .7 + (fbmc(cv, 6, 2, 3)[y0:y1, x0:x1] - .5) * .3,
                                   ['#21180f', '#2e2216', '#3e2e1c', '#4e3a22'])
    # 문 위치
    dw = door_w or (28 if door == 'lattice' else 34)
    dx0 = W // 2 - dw // 2
    # 칸 내용
    for i in range(bays):
        bx0, bx1 = xs[i] + pw, xs[i + 1]
        bw = bx1 - bx0; bc = (bx0 + bx1) // 2
        k = kinds[i] if i != mid else 'door'
        if k == 'window':
            ww = min(22, bw - 10); lattice(cv, bc - ww // 2, wallTop + 12, ww, 18, BROWN, PAPER, 'grid', 0, seed + i, False)
        elif k == 'window_l':
            ww = min(18, bw - 12); lattice(cv, bx0 + 5, wallTop + 11, ww, 16, BROWN, PAPER, 'yong', 0, seed + i, False)
        elif k == 'window_r':
            ww = min(18, bw - 12); lattice(cv, bx1 - 5 - ww, wallTop + 11, ww, 16, BROWN, PAPER, 'yong', 0, seed + i, False)
        elif k == 'high':
            ww = min(16, bw - 12); lattice(cv, bc - ww // 2, wallTop + 9, ww, 10, BROWN, PAPER, 'grid', 0, seed + i, False)
        elif k == 'bars':
            ww = min(24, bw - 10); lattice(cv, bc - ww // 2, wallTop + 12, ww, 18, '#4a3420', PAPER, 'bars', 0, seed + i, False)
        elif k == 'brace' and wallstyle == 'mud':
            for j in range(bw - 4):
                yy = wallTop + 6 + int(j * (baseTop - wallTop - 14) / (bw - 4))
                cv.rect(bx0 + 2 + j, yy, 2, 3, shade(pc, -.1)); cv.px(bx0 + 2 + j, yy, shade(pc, .2))
        elif k == 'stall_open' and wallstyle == 'open':
            # 구유 + 건초
            cv.rect(bx0 + 3, baseTop - 12, bw - 6, 8, '#5a3a20'); cv.rect(bx0 + 3, baseTop - 12, bw - 6, 2, '#8a5a30')
            hay = em(cv, bc, baseTop - 13, bw / 2 - 6, 5) & (cv.YY < baseTop - 11)
            fill(cv, hay, rampm(.5 + (streak(cv, 9, True, 3, 1) - .5), THATCH[2:6]))
    # 중방(가로 나무)
    wood(cv, wl, wallTop, wr - wl, 5, pc, seed + 1, False)
    wood(cv, wl, baseTop - 4, wr - wl, 4, pc, seed + 2, False)
    if wallstyle == 'open':  # 마구간 울타리
        for ry in (baseTop - 22, baseTop - 12):
            for i in range(bays):
                if i == mid: continue
                wood(cv, xs[i] + pw, ry, xs[i + 1] - xs[i] - pw, 3, '#7a5030', seed + 3, False)
    for i, x in enumerate(xs):
        pillar(cv, x, wallTop, pw, baseTop - wallTop, pc, seed + i * 3, plinth=False)
    # 문
    dy0 = wallTop + 9; dh = baseTop - 4 - dy0
    wood(cv, dx0 - 2, dy0 - 2, dw + 4, dh + 2, pc, seed + 7, True)
    if door == 'lattice': lattice(cv, dx0, dy0, dw, dh, '#7a5030', PAPER, 'tti', 7, seed + 8)
    elif door == 'plank': plank_door(cv, dx0, dy0, dw, dh, '#7a5030', seed + 9, True, True)
    elif door == 'heavy': plank_door(cv, dx0, dy0, dw, dh, '#5a3a22', seed + 9, True, True)
    elif door == 'open':
        x0, y0, x1, y1 = box(cv, dx0, dy0, dw, dh)
        cv.a[y0:y1, x0:x1] = rampm(.2 + (cv.YY[y0:y1, x0:x1] - dy0) / dh * .6, ['#1a120c', '#2a1e14', '#3a2a1c'])
    eave_shadow(cv, wl, rb - 1, wr - wl, 10)
    # 기단
    base_platform(cv, 4, baseTop, W - 8, H - baseTop, 5, '#8d877c', seed + 11, 8, 12, 26, .5)
    dolstep(cv, W // 2, baseTop + 1, dw + 4)
    # 지붕
    thatch_roof(cv, 1, W - 1, rt, rb, seed, roof_pal, flat=shape[0], crown=shape[1])
    if gourds:
        gourd(cv, W * .3, rt + 22, 5); gourd(cv, W * .68, rt + 30, 4)
    for ex in extras: ex(cv)
    if flag_: flag_(cv)
    tufts(cv, 2, W - 2, H - 1, seed)
    return cv


# ───────────────────────── 기와집 몸체 ─────────────────────────
def hall_body(cv, xl, xr, yb, yw, ybase, pc, sch, kinds, seed=0, pw=8):
    n = len(kinds)
    xs = [round(xl + (xr - xl - pw) * i / n) for i in range(n + 1)]
    plaster(cv, xl, yw, xr - xl, ybase - yw, seed)
    fr = sch.get('frame', '#6b4423')
    for i, k in enumerate(kinds):
        bx0 = xs[i] + pw; bw = xs[i + 1] - bx0; bh = ybase - yw
        bay(cv, k, bx0, yw, bw, bh, fr, sch, seed + i)
    for i, x in enumerate(xs):
        pillar(cv, x, yw, pw, ybase - yw, pc, seed + 30 + i)
    dc_band(cv, xl - 4, xr + 4, yb, yw, [x + pw / 2 for x in xs], sch, seed)
    return xs


def bay(cv, k, x, y, w, h, fr, sch, seed=0):
    fp = P5(fr)
    if k in ('doors4', 'doors2', 'door1'):
        nl = {'doors4': 4, 'doors2': 2, 'door1': 2}[k]
        tw = w - 2 if k == 'doors4' else min(w - 6, 30)
        tx = x + (w - tw) // 2
        wood(cv, tx - 1, y + 2, tw + 2, h - 2, fr, seed, True)
        lw = (tw) // nl
        for j in range(nl):
            lattice(cv, tx + j * lw, y + 3, lw, h - 6, fr, PAPER, 'tti', 8, seed + j, handle=(j in (nl // 2 - 1, nl // 2)))
        wood(cv, x, y + h - 4, w, 4, fr, seed + 9, False)
    elif k == 'window':
        wood(cv, x, y + int(h * .64), w, 4, fr, seed + 2, False)
        ww = max(10, int(w * .6)); lattice(cv, x + (w - ww) // 2, y + 5, ww, 17, fr, PAPER, 'grid', 0, seed, False)
        wood(cv, x, y + h - 4, w, 4, fr, seed + 9, False)
    elif k == 'wall':
        wood(cv, x, y + int(h * .45), w, 4, fr, seed + 2, False)
        wood(cv, x, y + h - 4, w, 4, fr, seed + 9, False)
    elif k == 'reddoor':
        plank_door(cv, x + 1, y + 2, w - 2, h - 2, '#9a3a24', seed, True, False, studs=True)
    elif k == 'clere':
        lattice(cv, x + 2, y + 1, w - 4, h - 2, fr, PAPER, 'grid', 0, seed, False)
    elif k == 'dark':
        x0, y0, x1, y1 = box(cv, x, y, w, h)
        cv.a[y0:y1, x0:x1] = rampm(.2 + (cv.YY[y0:y1, x0:x1] - y) / h * .6, ['#1a120c', '#2a1e14', '#3a2a1c'])


def giwa(W, H=168, pc=RED, sch=DC, kinds=None, seed=0, plaque_txt=None, plaque_w=48, moss=0.0, base_h=22,
         steps_w=None, extras=(), pre=(), roof_pal=TILE, mortar='#d6d2c4'):
    cv = mk(W, H)
    baseTop = H - base_h
    yw = baseTop - 40
    yb = yw - 16
    rb = yb - 4
    r0 = 13 if H >= 160 else 10
    lift = 12 if W >= 180 else 9
    xl, xr = 14, W - 14
    n = nbays(xr - xl, 40)
    if kinds is None:
        kinds = ['window'] * n
        kinds[n // 2] = 'doors2'
    elif callable(kinds): kinds = kinds(n)
    for p in pre: p(cv, locals())
    xs = hall_body(cv, xl, xr, yb, yw, baseTop, pc, sch, kinds, seed)
    base_platform(cv, 4, baseTop, W - 8, H - baseTop, 5, STONE, seed + 3, 9, 16, 34, .4)
    steps(cv, W // 2, baseTop + 3, H, steps_w or 30, 3, STONE, seed)
    tile_roof(cv, W / 2, W / 2 * .56, W / 2 - 2, r0, rb, lift, seed, roof_pal, 6, sch.get('dc', False), 8, mortar, moss)
    if plaque_txt is not None or plaque_w == 0:
        pass
    if plaque_txt is not None:
        plaque(cv, W / 2, yb - 3, plaque_w, 18, plaque_txt or None, sch.get('dc', False))
    for ex in extras: ex(cv, locals())
    tufts(cv, 2, W - 2, H - 1, seed + 5)
    return cv


# ───────────────────────── 초가집 조립 ─────────────────────────
WALLS = ['#e4d6b4', '#dccca6', '#e8dcc4', '#d4c49c']


def ch_variant(w, i):
    W = w * 48
    bays = nbays(W - 20, 38 if W <= 150 else 44); mid = bays // 2
    seed = w * 10 + i
    ex = []
    if i == 0: kinds = ['window'] * bays
    elif i == 1: kinds = ['window_l' if j < mid else 'wall' for j in range(bays)]
    elif i == 2: kinds = ['high' if j % 2 == 0 else 'window' for j in range(bays)]
    else: kinds = ['wall' if j < mid else 'window_r' for j in range(bays)]
    if bays >= 5 and i == 3: kinds[0] = 'brace'
    dw = 28
    dl, dr = W // 2 - dw // 2 - 4, W // 2 + dw // 2 + 4
    if i == 1: ex.append(lambda cv: pepper_string(cv, dr + 3, 104, 7, 'garlic'))
    if i == 3: ex.append(lambda cv: pepper_string(cv, dl - 4, 104, 8, 'pepper'))
    if i == 2: ex.append(lambda cv: jar(cv, dr + 10, 160, .9))
    if i == 0 and w >= 4: ex.append(lambda cv: (jar(cv, 22, 163, .8, '#6a4228'), jar(cv, 36, 164, .6, '#5a3a22')))
    if i in (0, 2): ex.append(lambda cv: shoes(cv, W // 2, 147))
    roof = THATCH if i != 3 else [mix(c, '#8a8070', .18) for c in THATCH]
    return choga(W, 168, WALLS[i], seed, kinds, extras=ex, roof_pal=roof, gourds=(i == 2 and w >= 4),
                 shape=[(.42, .55), (.3, .62), (.5, .48), (.36, .58)][i])


def tavern():
    W = 240
    def sign(cv):
        x, y = W // 2 + 26, 104
        cv.rect(x + 4, y - 2, 1, 4, '#3a2a1a'); cv.rect(x + 11, y - 2, 1, 4, '#3a2a1a')
        wood(cv, x, y + 2, 16, 30, '#b9854e', 5, True, prof=False)
        cv.rect(x, y + 2, 16, 1, '#e0b070'); cv.rect(x + 15, y + 2, 1, 30, '#6b4423'); cv.rect(x, y + 31, 16, 1, '#6b4423')
        tm = tmask('주막', 11, vertical=True)
        stamp(cv, tm, x + 8 - (tm.shape[1] // 2 if tm is not None else 0), y + 5, '#2a160a')
    ex = [sign, lambda cv: jar(cv, 26, 164, .9), lambda cv: jar(cv, 40, 165, .7, '#6a4228'), lambda cv: jar(cv, 206, 164, .8),
          lambda cv: lantern(cv, W // 2 - 26, 104)]
    fl = lambda cv: flag(cv, W - 24, 6, 60, '#c0392b', 24, 18, -1, '酒')
    return choga(W, 168, '#e4d6b4', 51, ['window', 'window', 'door', 'window', 'window'], extras=ex, flag_=fl)


def smith():
    W = 240
    def chimney(cv):
        x, y = W - 62, 4
        stone_face(cv, x, y, 16, 34, '#7a746a', 5, 6, 10, 7)
        cv.rect(x - 1, y, 18, 3, '#55524c')
        sm = fbmc(cv, 6, 2, 9)
        soot = rm(cv, x - 14, y + 20, 44, 34) & (sm > .45) & opaque(cv) & ((cv.XX - x - 8) ** 2 / 400 + (cv.YY - y - 30) ** 2 / 300 < 1)
        tint(cv, soot, '#2a2622', .45)
    def anvil(cv):
        x, y = 22, 150
        wood(cv, x + 3, y - 2, 14, 14, '#6b4423', 3, True)
        cv.rect(x + 2, y - 3, 16, 2, '#9a7448')
        am = pm(cv, [(x - 3, y - 10), (x + 22, y - 10), (x + 18, y - 6), (x + 14, y - 6), (x + 15, y - 3), (x + 5, y - 3), (x + 6, y - 6), (x + 2, y - 6)])
        fill(cv, am, '#4a4a52'); bevel(cv, am, .35, -.3); cv.rect(x - 1, y - 10, 20, 1, '#9a9aa6')
        cv.line(x + 26, y + 10, x + 30, y - 12, '#4a4a52'); cv.line(x + 27, y + 10, x + 31, y - 12, '#7a7a84')
        cv.rect(x + 28, y - 14, 6, 3, '#3a3a40')
        # 쇠막대들(벽에 기댄)
        for k in range(3): cv.line(W - 40 + k * 4, 146, W - 36 + k * 4, 112, '#55555c')
    def smoke(cv): cv.post = getattr(cv, 'post', []) + ['smoke']
    fl = lambda cv: flag(cv, 24, 6, 58, '#6a6a6a', 22, 16, 1)
    cv = choga(W, 168, '#b09c78', 52, ['window', 'wall', 'door', 'brace', 'wall'], door='plank', pc='#4e3420',
               roof_pal=[mix(c, '#5a5048', .28) for c in THATCH], extras=[chimney, anvil, smoke], flag_=fl, door_w=34)
    # 벽 그을음
    sm = fbmc(cv, 12, 3, 77)
    wallm = rm(cv, 10, 100, W - 20, 46) & (sm > .5) & opaque(cv)
    tint(cv, wallm, '#3a3028', .32)
    return cv


def tailor():
    W = 192
    def bolts(cv):
        x = W - 34
        wood(cv, x - 2, 128, 30, 3, '#6b4423', 4, False)
        for k, c in enumerate(['#3f7fae', '#c0392b', '#e8d8a0', '#5a9a5a', '#a060a0']):
            yy = 132 + (k % 2) * 0 + (k // 3) * 0
            xx = x + (k % 3) * 9 if k < 3 else x + 4 + (k - 3) * 9
            yy = 140 if k < 3 else 131
            cp = P5(c)
            cv.rect(xx, yy - 6, 8, 12, cp[2]); cv.rect(xx, yy - 6, 2, 12, cp[3]); cv.rect(xx + 6, yy - 6, 2, 12, cp[1])
            for q in range(yy - 5, yy + 6, 3): cv.px(xx + 3, q, cp[1])
            cv.rect(xx + 1, yy - 7, 6, 1, cp[4])
        wood(cv, x, 146, 2, 0, '#6b4423')
        # 걸린 천
        for k, c in enumerate(['#3f7fae', '#e8a0a0']):
            cp = P5(c); xx = 18 + k * 9
            cv.rect(xx, 106, 7, 24, cp[2]); cv.rect(xx, 106, 1, 24, cp[3]); cv.rect(xx + 6, 106, 1, 24, cp[1])
            for q in range(108, 130, 4): cv.rect(xx + 1, q, 5, 1, cp[1])
            cv.rect(xx, 129, 7, 1, cp[0])
        cv.rect(16, 105, 22, 2, '#5a3a20')
    fl = lambda cv: flag(cv, W - 22, 6, 56, '#3f7f9e', 22, 16, -1)
    return choga(W, 168, '#e6dabe', 53, ['window', 'door', 'wall'], extras=[bolts], flag_=fl)


def storage():
    W = 192
    def sacks(cv):
        for k, (x, y) in enumerate(((20, 164), (32, 165), (26, 156))):
            m = em(cv, x, y - 6, 7, 6.5)
            fill(cv, m, rampm(.65 - (cv.XX - x) / 7 * .3 - (cv.YY - y + 6) / 7 * .3, ['#8a7448', '#a89060', '#c4ac78', '#dcc896']))
            cv.rect(x - 2, y - 13, 4, 2, '#7a643a')
    return choga(W, 168, '#d8c8a0', 54, ['wall', 'door', 'brace'], door='plank', pc='#5a3a20', door_w=56, extras=[sacks])


def inn():
    W = 288
    ex = [lambda cv: lantern(cv, x, 104) for x in ()]
    def lanterns(cv):
        for x in (52, 106, 182, 236): lantern(cv, x, 104)
    def porch(cv):  # 툇마루
        for x0 in (30, 186):
            wood(cv, x0, 136, 72, 5, '#9a6a3a', 7, False)
            cv.rect(x0, 136, 72, 1, '#c8945a')
            for x in range(x0 + 2, x0 + 72, 16): wood(cv, x, 141, 3, 5, '#6b4423', 2, True)
    fl = lambda cv: flag(cv, W - 26, 6, 60, '#c0392b', 24, 18, -1, '客')
    return choga(W, 168, '#e4d6b4', 55, ['window', 'window', 'door', 'window', 'window'], extras=[porch, lanterns], flag_=fl)


def jail():
    W = 288
    def chains(cv):
        for x in (60, 228):
            for k in range(6):
                cv.rect(x, 108 + k * 3, 2, 2, '#5a5a62'); cv.px(x, 108 + k * 3, '#9a9aa4')
        wood(cv, 18, 144, 26, 6, '#6b4423', 4, False)  # 칼(형틀) 받침
    return choga(W, 168, '#9a948a', 56, ['bars', 'wall', 'door', 'wall', 'bars'], door='heavy', pc='#4a3a2a',
                 wallstyle='stone', roof_pal=[mix(c, '#6a6458', .3) for c in THATCH], extras=[chains], door_w=34)


def armory():
    W = 240
    def shield(cv):
        for cx in (52, 188):
            cy = 124
            s = pm(cv, [(cx - 10, cy - 14), (cx + 10, cy - 14), (cx + 9, cy + 8), (cx, cy + 15), (cx - 9, cy + 8)])
            fill(cv, s, '#c8a028')
            inn = s & sh(s, 2, 0) & sh(s, -2, 0) & sh(s, 0, 2) & sh(s, 0, -2)
            fill(cv, inn, rampm(.7 - (cv.XX - cx) / 10 * .3 - (cv.YY - cy) / 16 * .2, ['#5a1a10', '#7a2a1a', '#9a3424', '#b04a30']))
            fill(cv, inn & (np.abs(cv.XX + .5 - cx) < 1.5) , '#3a1a10')
            cv.rect(cx - 6, cy - 7, 3, 2, '#f0e0a0'); cv.rect(cx + 3, cy - 7, 3, 2, '#f0e0a0')
            cv.px(cx - 5, cy - 7, '#111'); cv.px(cx + 4, cy - 7, '#111')
            for k in range(-4, 5, 2): cv.rect(cx + k, cy + 2, 1, 3, '#f0e6d0')
            cv.rect(cx - 5, cy + 1, 11, 1, '#3a1a10')
            fill(cv, em(cv, cx, cy - 2, 2, 2), '#e0c040'); cv.px(cx - 1, cy - 3, '#fff8c0')
            bevel(cv, s, .3, -.35)
        for k, x in enumerate((90, 96)):  # 세워둔 창
            cv.line(x, 146, x + 2, 106, '#6b4423'); cv.rect(x + 1, 100, 3, 7, '#b8b8c4'); cv.px(x + 2, 99, '#e0e0ea')
            cv.rect(x, 107, 5, 1, '#c0392b')
    fl = lambda cv: flag(cv, W - 24, 6, 58, '#7a2a1a', 22, 16, -1)
    return choga(W, 168, '#cbb894', 57, ['wall', 'wall', 'door', 'wall', 'wall'], door='plank', pc='#4e3420', extras=[shield], flag_=fl, door_w=32)


def stable():
    W = 288
    def horse(cv):
        x, y = 196, 126
        hc = '#9a6438'
        b = em(cv, x, y, 16, 8)
        n = pm(cv, [(x + 8, y - 4), (x + 15, y - 18), (x + 22, y - 16), (x + 18, y + 2)])
        h = pm(cv, [(x + 15, y - 20), (x + 21, y - 21), (x + 31, y - 13), (x + 30, y - 10), (x + 25, y - 10), (x + 18, y - 13)])
        legs = rm(cv, x - 12, y + 4, 3, 12) | rm(cv, x - 6, y + 5, 3, 11) | rm(cv, x + 6, y + 5, 3, 11) | rm(cv, x + 11, y + 4, 3, 12)
        allm = b | n | h | legs
        fill(cv, allm, rampm(.7 - (cv.YY - y + 20) / 36 * .5 + 0 * cv.XX, P5(hc)[1:5])); bevel(cv, allm, .25, -.3)
        mane = pm(cv, [(x + 9, y - 6), (x + 15, y - 20), (x + 18, y - 20), (x + 12, y - 5)]); fill(cv, mane, '#2a1a10')
        tl = pm(cv, [(x - 15, y - 4), (x - 19, y + 10), (x - 16, y + 12), (x - 14, y)]); fill(cv, tl, '#2a1a10')
        cv.px(x + 22, y - 18, '#111'); cv.px(x + 18, y - 22, '#2a1a10'); cv.rect(x + 29, y - 12, 2, 1, '#3a2010')
        for ry in (146 - 22, 146 - 12): wood(cv, 186, ry, 44, 3, '#7a5030', 3, False)
    fl = lambda cv: flag(cv, W - 26, 6, 60, '#2a5a9a', 24, 18, -1)
    return choga(W, 168, '#d8c8a0', 58, ['stall_open', 'stall_open', 'door', 'stall_open', 'stall_open'], door='open',
                 wallstyle='open', extras=[horse], flag_=fl, door_w=36)


# ───────────────────────── 기와집 조립 ─────────────────────────
def guild(accent, seed, txt, prop):
    sch = dict(DC); sch['g'] = mix(DC['g'], accent, .4); sch['g2'] = mix(DC['g2'], accent, .4)
    if accent == '#c0392b': sch['bg'] = '#6a2a24'
    def banners(cv, L):
        for x in (6, 240 - 14):
            ap = P5(accent)
            wood(cv, x + 3, 96, 2, 50, '#4a2e17', 1, True)
            cv.rect(x + 2, 94, 4, 2, '#e0c040')
            cv.rect(x, 100, 8, 30, ap[2]); cv.rect(x, 100, 1, 30, ap[3]); cv.rect(x + 7, 100, 1, 30, ap[1])
            cv.rect(x, 100, 8, 1, '#e0c040'); cv.rect(x, 129, 8, 1, '#e0c040')
            for k in range(4): cv.px(x + 1 + k * 2, 130 + (k % 2), ap[2])
            cv.rect(x + 3, 110, 2, 2, '#e0c040'); cv.rect(x + 3, 116, 2, 4, '#f0e6d0')
    return giwa(240, 168, accent, sch, None, seed, txt, 30, extras=[banners, prop])


def p_warrior(cv, L):
    for k in range(3):
        x = 40 + k * 6
        wood(cv, x - 1, 104, 2, 42, '#7a5030', x, True); cv.rect(x - 2, 98, 4, 7, '#c8c8d4'); cv.rect(x - 2, 98, 1, 7, '#ffffff'); cv.px(x - 1, 97, '#e8e8f0')
        cv.rect(x - 1, 106, 3, 1, '#c0392b')
    wood(cv, 36, 112, 22, 3, '#5a3a20', 2, False); wood(cv, 36, 136, 22, 3, '#5a3a20', 3, False)


def p_rogue(cv, L):
    cx = 120
    for k in range(5):
        x = cx - 15 + k * 6
        cv.rect(x, 106, 6, 12 + (k % 2) * 2, '#3a3050' if k % 2 else '#4a4060'); cv.rect(x, 106, 1, 12, '#5a5078')
    cv.rect(cx - 16, 105, 32, 2, '#2a2438')
    for x in (60, 180): lantern(cv, x, 104, '#5a4a7a')


def p_mage(cv, L):
    for x in (66, 174): lantern(cv, x, 104, '#e67e22')
    for x in (89, 147):
        cv.rect(x, 112, 4, 14, '#e8d060'); cv.rect(x + 1, 114, 2, 1, '#c0392b'); cv.rect(x + 1, 117, 2, 4, '#c0392b'); cv.rect(x + 1, 122, 1, 2, '#c0392b')


def p_priest(cv, L):
    x, y = 120, 167
    cv.rect(x - 9, y - 18, 18, 4, '#7a6a3a')
    b = em(cv, x, y - 11, 9, 6); fill(cv, b, '#8a7a40'); bevel(cv, b, .3, -.3)
    cv.rect(x - 6, y - 6, 2, 5, '#5a4a28'); cv.rect(x + 4, y - 6, 2, 5, '#5a4a28')
    cv.rect(x - 7, y - 19, 14, 2, '#a89a58')
    cv.post = getattr(cv, 'post', []) + [('incense', x, y - 20)]


def haunted():
    sch = dict(PLAIN); sch['bg'] = '#b8b0a4'; sch['wood'] = '#4a3a34'; sch['frame'] = '#4a3a34'
    pal = [mix(c, '#4a3a58', .15) for c in TILE]
    def kinds(n): k = ['window'] * n; k[n // 2] = 'doors2'; return k
    cv = giwa(240, 168, '#3a2a2a', sch, kinds, 61, None, roof_pal=pal, moss=.9, mortar='#a8a4a0')
    rng = np.random.default_rng(66)
    n = fbmc(cv, 9, 3, 5)
    # 빠진 기와 구멍
    for (hx, hy, rx, ry) in ((70, 40, 12, 7), (160, 30, 9, 6), (190, 62, 10, 5), (100, 70, 7, 4), (138, 52, 6, 4)):
        hn = fbmc(cv, 4, 2, 17)
        hole = (((cv.XX + .5 - hx) / rx) ** 2 + ((cv.YY + .5 - hy) / ry) ** 2 + (hn - .5) * 1.6 < 1) & opaque(cv) & (cv.YY < 80)
        cv.a[hole] = col4('#1a1310')
        lath = hole & (((cv.YY % 4) == 0) | ((cv.XX % 9) == 0))
        fill(cv, lath, '#5a4030'); fill(cv, lath & ((cv.XX % 9) == 0), '#3a2a20')
        fill(cv, hole & ~sh(hole, 0, 1), '#6a6878')
        for k in range(4):
            fx, fy = int(hx + rng.integers(-rx, rx)), int(hy + ry + rng.integers(2, 10))
            cv.rect(fx, fy, 4, 2, '#5a5a68'); cv.px(fx, fy, '#7a7a88')
    # 부서진 문
    cx = 120
    door = rm(cv, cx - 15, 112, 14, 30)
    cv.a[door & opaque(cv)] = col4('#120c0a')
    for (x0, y0, x1, y1) in ((cx - 15, 112, cx - 3, 140), (cx - 12, 114, cx - 2, 124)):
        cv.line(x0, y0, x1, y1, '#4a3a34', 2)
    holes = rm(cv, cx + 3, 118, 10, 22) & (fbmc(cv, 3, 2, 8) > .55)
    fill(cv, holes & opaque(cv), '#1a1210')
    # 얼룩
    st = fbmc(cv, 14, 4, 12)
    stain = (st > .6) & opaque(cv) & (cv.YY > 80)
    tint(cv, stain, '#2a2028', .35)
    drip = opaque(cv) & (cv.YY > 104) & (cv.YY < 146) & (streak(cv, 3, True, 12, 2) > .66)
    tint(cv, drip, '#3a3038', .3)
    # 전체 보라·회색 톤
    tint(cv, opaque(cv), '#5a5068', .22)
    # 거미줄
    for (wx, wy, sgn) in ((22, 104, 1), (218, 104, -1), (88, 104, 1)):
        for k in range(5):
            ang = k * math.pi / 10
            cv.line(wx, wy, wx + sgn * math.cos(ang) * 14, wy + math.sin(ang) * 14, (220, 220, 230, 170))
        for r in (5, 9, 13):
            for k in range(5):
                a1, a2 = k * math.pi / 10, (k + 1) * math.pi / 10
                if k < 4: cv.line(wx + sgn * math.cos(a1) * r, wy + math.sin(a1) * r, wx + sgn * math.cos(a2) * r, wy + math.sin(a2) * r, (200, 200, 215, 150))
    return cv


def theater():
    def festive(cv, L):
        cols = ['#c0392b', '#e0c040', '#2c6aa0', '#27ae60', '#f0e6d0', '#e67e22']
        for (x0, x1) in ((16, 140), (148, 272)):
            for i in range(x1 - x0):
                x = x0 + i; t = i / (x1 - x0)
                y = 98 + int(math.sin(t * math.pi) * 8)
                cv.px(x, y, '#3a2a1a')
                if i % 8 == 2:
                    c = P5(cols[(i // 8 + x0) % len(cols)])
                    for k in range(6):
                        cv.rect(x, y + 1 + k, 6 - k, 1, c[2] if k else c[3])
        for x, c in ((4, '#c0392b'), (276, '#2c6aa0')):
            ap = P5(c)
            wood(cv, x + 3, 70, 2, 76, '#4a2e17', 1, True); cv.rect(x + 2, 67, 4, 3, '#e0c040')
            cv.rect(x, 74, 8, 40, ap[2]); cv.rect(x, 74, 1, 40, ap[3]); cv.rect(x + 7, 74, 1, 40, ap[1])
            for q in range(78, 112, 8): cv.rect(x + 2, q, 4, 3, '#e0c040')
        # 북
        x, y = 40, 142
        wood(cv, x - 10, y - 4, 2, 24, '#5a3a20', 1); wood(cv, x + 9, y - 4, 2, 24, '#5a3a20', 2)
        d = em(cv, x, y - 6, 12, 8) & (np.abs(cv.XX + .5 - x) < 10)
        fill(cv, d, rampm(.75 - (cv.YY - y + 14) / 16 * .6 + 0 * cv.XX, ['#6a2418', '#8a3020', '#a33a2a', '#c8503a']))
        for sx in (-10, 9):
            hd = em(cv, x + sx + .5, y - 6, 2, 6.5); fill(cv, hd, '#e8dcc0'); fill(cv, hd & (cv.XX == x + sx + (1 if sx > 0 else 0)), '#c8b898')
        for yy in (y - 12, y + 0):
            for xx in range(x - 8, x + 9, 3): cv.px(xx, yy, '#e0c040')
        fill(cv, em(cv, x - 2, y - 7, 2, 2), '#c0392b'); fill(cv, em(cv, x + 2, y - 5, 2, 2), '#2c5a9a')
    def kinds(n): return ['doors4' if abs(i - n // 2) <= 0 else 'window' for i in range(n)]
    return giwa(288, 168, '#c0392b', DC, kinds, 71, '樂', 30, extras=[festive])


# ───────────────────────── 궁궐 ─────────────────────────
def palace_like(W, H, upper_w, kinds_lo, txt, seed, plat_h=34, balustrade=True, ups=True):
    cv = mk(W, H)
    baseTop = H - plat_h
    yw = baseTop - 42
    yb = yw - 16
    rb2 = yb - 4
    cx = W / 2
    hwB2 = W / 2 - 2
    r02 = rb2 - int(H * .21)
    hwT2 = upper_w / 2 - 22 if ups else hwB2 * .74
    # 아래층 몸체
    xl, xr = 16, W - 16
    n = len(kinds_lo)
    hall_body(cv, xl, xr, yb, yw, baseTop, RED, DC, kinds_lo, seed)
    # 월대
    base_platform(cv, 2, baseTop, W - 4, plat_h, 7, '#949086', seed + 2, 9, 18, 40, .3)
    sw = 60 if W > 600 else 36
    steps(cv, W // 2, baseTop + 4, H, sw, 4, '#949086', seed)
    if W > 600:  # 답도
        dm = rm(cv, W // 2 - 12, baseTop + 6, 24, plat_h - 6)
        fill(cv, dm, '#b0aca0'); bevel(cv, dm, .3, -.3)
        for k in range(3):
            cv.rect(W // 2 - 7 + k * 2, baseTop + 10 + k * 7, 10, 2, '#8a867a')
            cv.px(W // 2 - 5 + k * 2, baseTop + 10 + k * 7, '#d0ccc0')
    if balustrade:
        ry = baseTop + 1
        for x in range(8, W - 8):
            if abs(x - W / 2) < sw / 2 + 8: continue
            cv.px(x, ry - 4, '#b8b4a8'); cv.px(x, ry - 3, '#8a867c')
        for x in range(8, W - 8, 16):
            if abs(x - W / 2) < sw / 2 + 8: continue
            cv.rect(x, ry - 8, 3, 9, '#a8a498'); cv.rect(x, ry - 8, 1, 9, '#c8c4b8'); cv.rect(x, ry - 9, 3, 1, '#d0ccc0')
            cv.rect(x + 7, ry - 4, 2, 4, '#8a867c')
    # 아래 지붕
    tile_roof(cv, cx, hwT2, hwB2, r02, rb2, 16, seed, TILE, 6, True, 8, '#d6d2c4', 0, palace=True, rafh=7)
    # 위층
    if ups:
        uw = upper_w
        ux0 = int(cx - uw / 2)
        ub_y = r02 + 10  # 위층 벽 아래
        ubody_top = ub_y - 30
        nk = nbays(uw - 40, 46)
        ukinds = ['clere'] * nk
        xl2, xr2 = ux0 + 20, ux0 + uw - 20
        hall_body(cv, xl2, xr2, ubody_top, ubody_top + 14, ub_y, RED, DC, ukinds, seed + 5)
        rb1 = ubody_top - 4
        tile_roof(cv, cx, uw / 2 * .6, uw / 2 - 2, 14, rb1, 14, seed + 1, TILE, 6, True, 9, '#d6d2c4', 0, palace=True, rafh=7)
        plaque(cv, cx, ubody_top + 1, 56 if W > 600 else 44, 22 if W > 600 else 18, txt, True)
    return cv


def palacebig():
    W = 960
    n = 17
    kinds = ['doors4' if abs(i - n // 2) <= 2 else ('window' if i in (0, n - 1) else 'doors4') for i in range(n)]
    return palace_like(960, 264, 672, kinds, '大殿', 91, plat_h=40)


def palace():
    n = 11
    kinds = ['doors4' if abs(i - n // 2) <= 1 else 'window' for i in range(n)]
    return palace_like(576, 216, 456, kinds, '正殿', 92, plat_h=30)


def palwing(W, seed):
    n = 11
    def k(nn): return ['doors2' if i % 3 == 1 else 'window' for i in range(nn)]
    return giwa(W, 168, RED, DC, k, seed)


# ───────────────────────── 대형 구조물 (obj/) ─────────────────────────
def pavilion_top(cv, x0, x1, y_floor, h_body, roof_top, seed, txt=None, plaque_w=40, bays=None, railing=True, body='open'):
    """성문/누각 위의 정자형 다락: 마루선 y_floor 위로 기둥, 공포, 기와지붕"""
    W = x1 - x0; cx = (x0 + x1) / 2
    yw = y_floor - h_body
    yb = yw - 14
    rb = yb - 3
    xl, xr = x0 + 12, x1 - 12
    n = bays or nbays(xr - xl, 40)
    kinds = ['dark'] * n
    xs = hall_body(cv, xl, xr, yb, yw, y_floor, RED, DC, kinds, seed)
    if body == 'open':
        # 안쪽: 천장 그늘 + 뒤쪽 기둥
        for i in range(n):
            bx = (xs[i] + xs[i + 1]) // 2 + 4
            wood(cv, bx - 2, yw + 4, 4, h_body - 4, '#5a2418', seed + i, True)
    if railing:
        ry = y_floor - 10
        for i in range(n):
            a, b = xs[i] + 8, xs[i + 1]
            wood(cv, a, ry, b - a, 2, '#8a3a26', seed + 3, False)
            wood(cv, a, y_floor - 3, b - a, 3, '#7a3020', seed + 4, False)
            for x in range(a + 2, b - 1, 4): cv.rect(x, ry + 2, 1, 5, '#6a2a1c')
    lift = 12 if W > 150 else 7
    tile_roof(cv, cx, W / 2 * .56, W / 2 - 2, roof_top, rb, lift, seed, TILE, 6, True, 8 if W > 150 else 6)
    if txt: plaque(cv, cx, yb - 2, plaque_w, 18, txt, True)
    return xs


def city_wall(cv, x, y, w, h, seed, parapet=True):
    stone_face(cv, x, y, w, h, '#8c897f', 11, 16, 30, seed, .3)
    cv.rect(x, y, w, 3, '#b0ada2'); cv.rect(x, y + 3, w, 1, '#6a675f')


def arch_open(cv, x, y_top, w, bottom, seed, doors=True):
    """홍예문 통로(열림). x..x+w, 꼭대기 y_top"""
    cx = x + w / 2
    rx = w / 2; ry = min(34, w * .3)
    spring = y_top + ry
    YY, XX = cv.YY, cv.XX
    inner = ((XX + .5 >= x) & (XX + .5 <= x + w) & (YY >= spring) & (YY < bottom)) | (((XX + .5 - cx) / rx) ** 2 + ((YY + .5 - spring) / ry) ** 2 <= 1)
    # 홍예석 테
    ring_out = (((XX + .5 - cx) / (rx + 8)) ** 2 + ((YY + .5 - spring) / (ry + 8)) ** 2 <= 1) & (YY < spring + 1)
    ring = ring_out & ~inner
    ang = np.arctan2((YY + .5 - spring) / (ry + 4), (XX + .5 - cx) / (rx + 4))
    seg = ((ang / math.pi * (11 if w > 110 else 9)) % 1)
    n = fbmc(cv, 5, 2, 170)
    rc = rampm(.55 + (n - .5) * .7, P5('#a29e94')[1:5])
    fill(cv, ring, rc)
    fill(cv, ring & (seg < .1), '#5e5b54')
    rt, rl, rbm, rr = edges(ring_out)
    fill(cv, ring & rt, '#d0ccc0')
    # 문설주 돌
    for sx in (x - 8, x + w):
        jm = rm(cv, sx, spring, 8, bottom - spring)
        fill(cv, jm, rc); fill(cv, jm & ((YY - spring) % 14 == 0), '#5e5b54')
        fill(cv, jm & (XX == sx), '#c4c0b4'); fill(cv, jm & (XX == sx + 7), '#6a675f')
    # 통로 안 (어둠)
    d = (YY - y_top) / max(bottom - y_top, 1)
    side = np.abs(XX + .5 - cx) / rx
    dk = rampm(.12 + d * .55 - side * .1, ['#0c0907', '#16110d', '#211912', '#2e241a', '#3c3022'])
    fill(cv, inner, dk)
    # 저 끝 출구 빛
    ex = (((XX + .5 - cx) / (rx * .42)) ** 2 + ((YY + .5 - (spring + 10)) / (ry * .5)) ** 2 <= 1) | ((np.abs(XX + .5 - cx) <= rx * .42) & (YY >= spring + 10))
    exm = ex & inner & (YY < bottom - 8)
    fill(cv, exm, rampm(.3 + (YY - spring) / (bottom - spring) * .6, ['#2e3424', '#3a4630', '#4a5a3a']))
    fill(cv, inner & (YY >= bottom - 8), rampm(.3 + (YY - bottom + 8) / 8 * .5 + (n - .5) * .4, ['#2a2118', '#3a2e20', '#4a3a28']))
    fill(cv, inner & (YY >= bottom - 8) & (np.abs(XX + .5 - cx) <= rx * .42), '#4e4636')
    # 열린 문짝 (안쪽 벽에 붙음)
    if doors:
        for sgn in (-1, 1):
            dx0 = int(cx + sgn * (rx - 2) - (8 if sgn > 0 else 0))
            pts = [(cx + sgn * (rx - 1), spring + 4), (cx + sgn * (rx - 11), spring + 12), (cx + sgn * (rx - 11), bottom - 6), (cx + sgn * (rx - 1), bottom - 1)]
            dm = pm(cv, pts) & inner
            fill(cv, dm, rampm(.4 + (XX - cx) * 0 + (n - .5) * .4, ['#4a1a10', '#6a2418', '#7a2a1a']))
            for yy in range(int(spring + 14), bottom - 6, 9): fill(cv, dm & (YY == yy), '#b08a20')
    # 통로 위쪽 그늘
    shd(cv, inner & ~sh(inner, 0, 2), -.3)
    return inner


def gatetower(W, H, passage, seed, txt=None):
    cv = mk(W, H)
    wall_h = 102
    wt = H - wall_h
    side = (W - passage) // 2
    city_wall(cv, 1, wt, W - 2, wall_h, seed)
    # 여장(성가퀴)
    for x0 in (1, W - 24):
        for k in range(0, 23, 8):
            cv.rect(x0 + k, wt - 7, 6, 7, '#9a978d'); cv.rect(x0 + k, wt - 7, 6, 1, '#c0bdb2'); cv.rect(x0 + k + 5, wt - 6, 1, 6, '#6a675f')
    arch_open(cv, side, wt + 14, passage, H, seed)
    # 다락
    pavilion_top(cv, 14, W - 14, wt + 1, 34, 12, seed, txt, 40)
    # 받침 마루
    wood(cv, 18, wt - 2, W - 36, 4, '#6e6b63', seed, False)
    return finish(cv, (W / 2 + 4, H - 3, W / 2 - 2, 5))


def palacegate():
    W, H = 384, 252
    cv = mk(W, H)
    wall_h = 118; wt = H - wall_h
    city_wall(cv, 1, wt, W - 2, wall_h, 31)
    ow = 120; ox = W // 2 - ow // 2
    inner = arch_open(cv, ox, wt + 16, ow, H, 31, doors=False)
    # 닫힌 붉은 대문
    YY, XX = cv.YY, cv.XX
    fill(cv, inner, '#4a1a10')
    n = streak(cv, 4, True, 10, 2)
    dm = inner & ~sh(inner, 0, -2)
    dcol = rampm(.5 + (n - .5) * .6 + np.where(XX < W // 2, .1, -.05), ['#6a2416', '#8a3020', '#9a3a24', '#b04a30'])
    inner2 = inner & sh(inner, 2, 0) & sh(inner, -2, 0) & sh(inner, 0, 2)
    fill(cv, inner2, dcol)
    for xx in range(ox + 6, ox + ow, 8): fill(cv, inner2 & (XX == xx), '#7a2a1a')
    fill(cv, inner2 & (np.abs(XX - W // 2) < 1), '#3a1008')
    fill(cv, inner2 & (XX == W // 2 + 1), '#c05a40')
    for yy in range(wt + 40, H - 4, 9):
        for xx in range(ox + 6, ox + ow - 4, 9):
            if inner2[yy, xx] and inner2[yy + 1, xx + 1] and abs(xx - W // 2) > 3:
                cv.rect(xx, yy, 2, 2, '#a8821c'); cv.px(xx, yy, '#f8e070')
    for by in (wt + 46, H - 22):
        fill(cv, inner2 & (YY >= by) & (YY < by + 3), '#c8a028'); fill(cv, inner2 & (YY == by), '#f0d870')
    for dx in (-8, 6):
        r = em(cv, W // 2 + dx + 1, H - 50, 3.5, 3.5) & ~em(cv, W // 2 + dx + 1, H - 50, 2, 2)
        fill(cv, r, '#d8b040')
        cv.rect(W // 2 + dx, H - 56, 3, 3, '#a8821c')
    pavilion_top(cv, 12, W - 12, wt + 1, 40, 12, 33, '正門', 52)
    wood(cv, 16, wt - 2, W - 32, 4, '#6e6b63', 33, False)
    for x0 in (1, W - 24):
        for k in range(0, 23, 8):
            cv.rect(x0 + k, wt - 7, 6, 7, '#9a978d'); cv.rect(x0 + k, wt - 7, 6, 1, '#c0bdb2')
    return finish(cv, (W / 2 + 4, H - 3, W / 2 - 2, 5))


def tower(W, H, base_h, seed):
    cv = mk(W, H)
    bt = H - base_h
    # 경사진 돌 받침
    pts = [(5, bt), (W - 5, bt), (W - 2, H), (2, H)]
    stone_face(cv, 2, bt, W - 4, base_h, '#8c897f', 10, 12, 22, seed, .25)
    tri = ~pm(cv, pts) & rm(cv, 0, bt, W, base_h)
    cv.a[tri] = 0
    cv.rect(4, bt, W - 8, 3, '#b0ada2')
    # 망루 몸체
    bh = 22 if W < 90 else 24
    yw = bt - bh
    xl, xr = 9, W - 9
    plaster(cv, xl, yw, xr - xl, bh, seed)
    for x in (xl, xr - 6):
        pillar(cv, x, yw, 6, bh, RED, seed + x, plinth=False)
    # 총안/창
    cx = W // 2
    cv.rect(cx - 7, yw + 5, 14, 12, '#4a2a1a'); cv.rect(cx - 6, yw + 6, 12, 10, '#140e0a')
    for x in range(cx - 4, cx + 5, 3): cv.rect(x, yw + 6, 1, 10, '#6b4423')
    wood(cv, xl, bt - 3, xr - xl, 3, '#7a2a1a', seed, False)
    dc_band(cv, xl - 2, xr + 2, yw - 9, yw, [xl + 3, xr - 3], DC, seed, 4)
    tile_roof(cv, W / 2, W / 2 * .42, W / 2 - 2, 9, yw - 11, 7, seed, TILE, 5, True, 6, rafh=4)
    return finish(cv, (W / 2 + 2, H - 3, W / 2 - 1, 4))


def pavilion():
    W, H = 144, 150
    cv = mk(W, H)
    base_platform(cv, 6, 116, W - 12, 34, 5, STONE, 5, 9, 14, 28, .4)
    steps(cv, W // 2, 119, H, 24, 3)
    # 마루
    wood(cv, 10, 104, W - 20, 6, '#9a6a3a', 3, False)
    cv.rect(10, 104, W - 20, 1, '#c8945a')
    wood(cv, 10, 110, W - 20, 6, '#6b4423', 4, False)
    for x in range(14, W - 14, 12): cv.rect(x, 110, 1, 6, '#4a2e17')
    # 기둥 4 + 안쪽 그늘
    yw, yb = 56, 42
    x0s = [18, 52, 85, 119]
    x0, y0, x1, y1 = box(cv, 18, yw, W - 36, 104 - yw)
    cv.a[y0:y1, x0:x1] = rampm(.2 + (cv.YY[y0:y1, x0:x1] - yw) / 48 * .65, ['#2a1c14', '#3a2a1e', '#5a4430', '#7a5e40'])
    for x in (36, 70, 104):
        wood(cv, x, yw + 4, 3, 44, '#6a2a1c', x, True)
    for x in range(26, W - 26, 3): cv.px(x, 100, '#8a6440')
    xs = []
    for x in x0s:
        pillar(cv, x, yw, 7, 104 - yw, RED, x, plinth=False)
    # 난간
    for i in range(3):
        a, b = x0s[i] + 7, x0s[i + 1]
        wood(cv, a, 90, b - a, 2, '#8a3a26', 3, False)
        for x in range(a + 2, b - 1, 4): cv.rect(x, 92, 1, 11, '#7a3020')
        cv.rect(a, 96, b - a, 1, '#8a3a26')
    dc_band(cv, 12, W - 12, yb, yw, [x + 3.5 for x in x0s], DC, 3)
    tile_roof(cv, W / 2, W / 2 * .44, W / 2 - 2, 14, yb - 3, 10, 7, TILE, 6, True, 7)
    # 절병통(꼭대기)
    cv.rect(W // 2 - 3, 2, 6, 4, '#e0c040'); cv.rect(W // 2 - 2, 0, 4, 2, '#f8e070'); cv.rect(W // 2 - 3, 5, 6, 1, '#a8821c')
    tufts(cv, 2, W - 2, H - 1, 2)
    return finish(cv, (W / 2 + 3, H - 3, W / 2 - 2, 5))


def stall(c1, seed, goods):
    W, H = 96, 90
    cv = mk(W, H)
    c2 = '#f0e6d0'
    # 기둥
    for x in (8, 84):
        wood(cv, x, 24, 4, H - 26, '#6b4423', x, True)
    # 매대
    wood(cv, 3, 56, W - 6, 26, '#8a5a2e', seed, False, prof=False)
    for y in (62, 69, 76): cv.rect(3, y, W - 6, 1, '#5a3a1c')
    cv.rect(3, 56, 2, 26, '#a87444'); cv.rect(W - 5, 56, 2, 26, '#5a3a1c')
    wood(cv, 1, 50, W - 2, 7, '#a87444', seed + 1, False)
    cv.rect(1, 50, W - 2, 1, '#d0a070')
    for x in (6, W - 10): wood(cv, x, 82, 4, 6, '#5a3a1c', x, True)
    # 물건
    goods(cv)
    # 차양 (줄무늬 + 물결 끝)
    YY, XX = cv.YY, cv.XX
    top, bot = 6, 30
    aw = pm(cv, [(8, top), (W - 8, top), (W - 1, bot), (1, bot)])
    sc = ((XX + 0) // 8) % 2 == 0
    scal = (((XX % 8) - 3.5) / 4.2) ** 2 + ((YY - bot) / 4.0) ** 2 <= 1
    aw = aw | (scal & (YY >= bot) & (YY < bot + 4) & (XX >= 1) & (XX < W - 1))
    p1, p2 = P5(c1), P5(c2)
    v = (YY - top) / (bot - top)
    fold = (XX % 8) / 8
    L = .75 - v * .3 - fold * .2
    col = np.where(sc[..., None], rampm(L, p1[1:5]), rampm(L, p2[1:5]))
    fill(cv, aw, col)
    fill(cv, aw & (YY == top), p2[4])
    t, l, b, r = edges(aw)
    fill(cv, b & (YY > bot), np.where(sc[..., None], col4(p1[0]), col4(p2[1])))
    # 차양 그늘
    shd(cv, rm(cv, 1, bot + 4, W - 2, 3) & opaque(cv) & ~aw, -.3)
    cv.rect(10, top - 2, W - 20, 2, '#6b4423')
    return finish(cv, (W / 2 + 3, H - 4, W / 2 - 2, 5))


def goods_r(cv):  # 과일·채소
    for k, (x, c) in enumerate(((14, '#e05a2a'), (28, '#d8402a'), (42, '#f0a030'))):
        bk = em(cv, x + 4, 48, 8, 4); fill(cv, bk, '#b08a50'); fill(cv, bk & ((cv.XX + cv.YY) % 3 == 0), '#8a6838')
        for j in range(5):
            fx, fy = x + (j % 3) * 4, 42 - (j // 3) * 3
            f = em(cv, fx + 1, fy + 1, 2.4, 2.4); fill(cv, f, c); cv.px(fx, fy, shade(c, .4)); cv.px(fx + 1, fy - 1, '#3a6a2a')
    for k in range(3):  # 배추
        x = 62 + k * 9
        b = em(cv, x, 44, 4.5, 6); fill(cv, b, '#7aa848'); fill(cv, em(cv, x, 47, 3.5, 3.5), '#e8f0c8'); cv.px(x - 2, 40, '#a8d070')
        bevel(cv, b, .2, -.25)


def goods_b(cv):  # 도자기
    for k, (x, s, c) in enumerate(((16, .7, '#5a3a22'), (30, .55, '#7a8a9a'), (44, .8, '#4a3a2a'), (60, .6, '#b8c4c8'), (75, .7, '#6a4a2a'))):
        jar(cv, x, 50, s, c)


def goods_g(cv):  # 채소·나물
    for k in range(4):  # 무
        x = 12 + k * 7
        cv.rect(x, 40, 4, 9, '#f0ece0'); cv.rect(x, 40, 1, 9, '#ffffff'); cv.rect(x + 3, 41, 1, 7, '#c8c0b0')
        cv.rect(x - 1, 35, 2, 5, '#4a8a30'); cv.rect(x + 2, 34, 2, 6, '#5a9a3a')
    bk = em(cv, 58, 48, 12, 4); fill(cv, bk, '#b08a50'); fill(cv, bk & ((cv.XX + cv.YY) % 3 == 0), '#8a6838')
    for j in range(9):
        x, y = 49 + (j % 5) * 4, 44 - (j // 5) * 3
        f = em(cv, x + 1, y, 2.5, 2.5); fill(cv, f, '#e8a040'); cv.px(x, y - 1, '#f8d080')
    for k in range(2):
        b = em(cv, 78 + k * 8, 45, 4, 4.5); fill(cv, b, '#4a7a30'); cv.px(77 + k * 8, 43, '#7ab050')


def well():
    W, H = 48, 72
    cv = mk(W, H)
    YY, XX = cv.YY, cv.XX
    for x in (5, 39):
        wood(cv, x, 12, 4, 38, '#6b4423', x, True)
    wood(cv, 7, 20, 34, 3, '#7a5030', 3, False)
    cv.rect(23, 23, 1, 10, '#c8b890')
    # 두레박
    b = rm(cv, 19, 33, 10, 8); fill(cv, b, '#8a5a2e'); bevel(cv, b, .25, -.3)
    cv.rect(19, 35, 10, 1, '#3a3a40'); cv.rect(19, 39, 10, 1, '#3a3a40'); cv.rect(20, 31, 8, 1, '#5a3a20')
    # 돌 우물 몸통
    body = rm(cv, 4, 48, 40, 18) | em(cv, 24, 66, 20, 5)
    stone_face(cv, 4, 46, 40, 24, '#8d8a83', 6, 6, 12, 9)
    cv.a[~body & rm(cv, 0, 46, W, 26)] = 0
    shd(cv, body & (XX > 32), -.15); shd(cv, body & (XX < 10), .12)
    top = em(cv, 24, 47, 20, 7)
    fill(cv, top, '#a7a49b'); fill(cv, em(cv, 24, 47, 20, 7) & ~em(cv, 24, 46, 19, 6), '#c4c1b8')
    fill(cv, em(cv, 24, 48, 15, 4.5), '#5a5850')
    water = em(cv, 24, 48.5, 13, 3.5); fill(cv, water, '#1d3a5e'); cv.rect(17, 48, 4, 1, '#5d9be0'); cv.rect(27, 49, 2, 1, '#3d6a9a')
    tile_roof(cv, W / 2, 10, W / 2 - 2, 6, 15, 3, 5, TILE, 4, False, 5, rafh=3)
    return finish(cv, (W / 2 + 2, H - 4, W / 2 - 3, 4))


def ruin():
    W, H = 96, 78
    cv = mk(W, H)
    rng = np.random.default_rng(81)
    YY, XX = cv.YY, cv.XX
    n = fbmc(cv, 6, 3, 2)
    # 무너진 흙벽 조각 (기둥 사이)
    wm = pm(cv, [(26, 58), (26, 34), (32, 30), (37, 36), (44, 28), (50, 38), (56, 40), (56, 58)])
    mud(cv, 0, 0, W, H, '#c8b894', 4); keep = cv.a.copy(); cv.a[:] = 0; cv.a[wm] = keep[wm]
    t, l, b, r = edges(wm); fill(cv, t, '#e0d4b4')
    fill(cv, wm & (YY > 52), '#8a7a5a')
    wood(cv, 26, 44, 30, 3, '#5a3a20', 3, False)
    # 부러진 기둥
    pillar(cv, 18, 12, 8, 48, '#8a3424', 3, plinth=False)
    for x in range(18, 26):
        cut = 12 + int(rng.integers(0, 7)) + (x - 18)
        cv.a[0:cut, x] = 0; cv.px(x, cut, '#d8b090'); cv.px(x, cut + 1, '#a87050')
    pillar(cv, 68, 34, 8, 26, '#8a3424', 4, plinth=False)
    for x in range(68, 76):
        cut = 34 + int(rng.integers(0, 5)); cv.a[0:cut, x] = 0; cv.px(x, cut, '#d8b090')
    # 잔해 더미
    heap = (((XX + .5 - 48) / 46) ** 2 + ((YY + .5 - 74) / 22) ** 2 + (n - .5) * .5 < 1) & (YY < H - 2)
    stone_face(cv, 0, 50, W, 28, '#8d877c', 6, 7, 14, 81, .0)
    cv.a[rm(cv, 0, 50, W, 28) & ~heap & ~(wm | rm(cv, 18, 0, 8, 60) | rm(cv, 68, 0, 8, 60))] = 0
    hm = heap
    shd(cv, hm & (YY > 66), -.12)
    # 쓰러진 들보
    for k in range(5): cv.line(30, 62 + k, 80, 48 + k, '#6b4423' if 0 < k < 4 else '#4a2e17')
    cv.line(30, 62, 80, 48, '#9a6a3a')
    cv.rect(79, 47, 3, 6, '#c8a080')
    # 기와 조각
    for i in range(14):
        x, y = int(rng.integers(10, 86)), int(rng.integers(56, 72))
        bm = em(cv, x, y, 4, 2.2) & ~em(cv, x, y + 1.6, 3, 1.5)
        fill(cv, bm, '#4a505c'); fill(cv, bm & ~sh(bm, 0, 1), '#7a8292')
    # 풀
    gm = (fbmc(cv, 5, 2, 9) > .64) & opaque(cv) & (YY > 54)
    fill(cv, gm, '#5a7a36'); fill(cv, gm & ~sh(gm, 0, 1), '#7a9a46')
    tufts(cv, 4, 92, H - 2, 3, 6)
    return finish(cv, (W / 2 + 3, H - 5, W / 2 - 2, 6))


def tomb():
    W, H = 96, 66
    cv = mk(W, H)
    YY, XX = cv.YY, cv.XX
    mound = em(cv, 48, 40, 44, 24) & (YY < 58)
    n = fbmc(cv, 5, 3, 11); st = streak(cv, 12, True, 3, 1)
    L = .78 - (XX - 48) / 44 * .25 - (YY - 16) / 42 * .45 + (n - .5) * .35 + (st - .5) * .2
    fill(cv, mound, rampm(L, ['#2e4a22', '#3c5e2a', '#4c7232', '#5e863a', '#729a46', '#88ae58']))
    # 풀잎 결
    gb = mound & (st > .7) & (((XX + YY) % 4) == 0); fill(cv, gb, '#9aba68')
    gd = mound & (st < .3) & (((XX + 2 * YY) % 5) == 0); fill(cv, gd, '#2e4a22')
    # 둘레석
    for i in range(13):
        a = math.pi * (.08 + .84 * i / 12)
        x = 48 - math.cos(a) * 42; y = 54 + math.sin(a) * 2 - 4 * math.sin(a) ** 4
        s = rm(cv, x - 3, y - 2, 6, 5); fill(cv, s, '#9a968c'); bevel(cv, s, .3, -.3)
    # 상석 + 비석
    sl = rm(cv, 34, 54, 28, 6); fill(cv, sl, '#a29e94'); bevel(cv, sl, .35, -.3)
    bs = rm(cv, 40, 28, 16, 26) & ~(em(cv, 40, 28, 2.5, 2.5) & (XX < 42) & (YY < 30)) & ~((XX >= 54) & (YY < 30) & ~em(cv, 56, 30, 2.5, 2.5))
    fill(cv, bs, rampm(.7 - (XX - 40) / 16 * .35 + (n - .5) * .25, ['#7a776f', '#8d8a83', '#a7a49b', '#c0bdb4']))
    bevel(cv, bs, .25, -.3)
    for k in range(4): cv.rect(46, 32 + k * 5, 5, 2, '#6a675f')
    pb = rm(cv, 37, 52, 22, 3); fill(cv, pb, '#8d8a83'); cv.rect(37, 52, 22, 1, '#b4b1a8')
    tufts(cv, 6, 90, 62, 4, 4)
    return finish(cv, (W / 2 + 3, H - 6, W / 2 - 2, 6))


def cave_arch():
    W, H = 144, 90
    cv = mk(W, H)
    YY, XX = cv.YY, cv.XX
    rng = np.random.default_rng(5)
    blobs = [(72, 52, 66, 36), (42, 60, 38, 26), (104, 58, 36, 28), (72, 30, 40, 26), (50, 36, 22, 16), (96, 38, 24, 18), (20, 76, 18, 12), (126, 76, 16, 12)]
    rock = np.zeros((H, W), bool)
    ids = np.full((H, W), -1)
    for i, (x, y, rx, ry) in enumerate(blobs):
        b = em(cv, x, y, rx, ry) & (YY < H - 1)
        ids[b & ~rock] = i; rock |= b
    n = fbmc(cv, 6, 3, 21); n2 = fbmc(cv, 14, 3, 22)
    L = .7 - (XX - 72) / 72 * .2 - (YY - 10) / 80 * .4 + (n - .5) * .5
    # 면(facet) 느낌: 덩어리마다 위왼쪽 밝게
    for i, (x, y, rx, ry) in enumerate(blobs):
        bm = ids == i
        L = np.where(bm, L + (.12 - ((XX - x) / rx * .15 + (YY - y) / ry * .2)), L)
    fill(cv, rock, rampm(L, ['#4a4740', '#5e5a52', '#757168', '#8c897f', '#a6a398', '#bcb9ae']))
    # 덩어리 경계(금)
    for i in range(len(blobs)):
        bm = ids == i
        t, l, b, r = edges(bm)
        fill(cv, (b | r) & rock & ~edges(rock)[2], '#3e3b35')
    
    # 이끼/풀 위쪽
    gm = rock & (n2 + (40 - YY) / 80 > .78)
    fill(cv, gm, rampm(.5 + (n - .5), ['#3f6a2a', '#4f8a30', '#62a03a', '#7ab84a']))
    gm2 = gm & ~sh(gm, 0, -1); fill(cv, gm2 & ((XX % 2) == 0), '#2e5020')
    # 동굴 입구
    cx, w = 72, 42
    rx, ry = w / 2, 16
    sp = H - 22
    inner = ((np.abs(XX + .5 - cx) <= rx) & (YY >= sp)) | (((XX + .5 - cx) / rx) ** 2 + ((YY + .5 - sp) / ry) ** 2 <= 1)
    rim = (((np.abs(XX + .5 - cx) <= rx + 5) & (YY >= sp)) | (((XX + .5 - cx) / (rx + 5)) ** 2 + ((YY + .5 - sp) / (ry + 5)) ** 2 <= 1)) & ~inner
    fill(cv, rim & rock, rampm(.5 + (n - .5) * .8, ['#3e3b35', '#4a4740', '#5e5a52']))
    fill(cv, rim & ~sh(rim, 0, 1), '#8c897f')
    d = (YY - (sp - ry)) / (H - sp + ry)
    fill(cv, inner, rampm(.1 + d * .5 + (n - .5) * .15, ['#06050a', '#0e0b0c', '#18130f', '#241c14']))
    # 바닥 흙
    fill(cv, inner & (YY >= H - 5), rampm(.4 + (n - .5), ['#2a2118', '#3a2e20', '#4a3a28']))
    # 입구 돌들
    for (x, y) in ((46, 84), (100, 85), (52, 87), (92, 87)):
        s = em(cv, x, y, 5, 3); fill(cv, s, '#8c897f'); bevel(cv, s, .3, -.3)
    tufts(cv, 10, 134, H - 1, 6, 5)
    return finish(cv, (W / 2 + 3, H - 5, W / 2 - 2, 6))


# ───────────────────────── 목록 ─────────────────────────
def B(cv, name, kind='bld'):
    return cv, f'{kind}/{name}.png'


def finish_bld(cv, post=None):
    W, H = cv.w, cv.h
    finish(cv, (W / 2 + 4, H - 3, W / 2 - 1, 5))
    for p in getattr(cv, 'post', []):
        if p == 'smoke':
            rng = np.random.default_rng(3)
            for k, (x, y, r) in enumerate(((W - 56, 2, 4), (W - 46, 3, 5), (W - 36, 1, 4), (W - 28, 4, 3))):
                m = em(cv, x, y, r + 1, r)
                m &= (cv.a[:, :, 3] == 0) | (cv.YY < 4)
                cv.a[m] = (150, 146, 140, 170)
                m2 = em(cv, x - 1, y - 1, r * .6, r * .5) & m
                cv.a[m2] = (200, 198, 192, 190)
        elif isinstance(p, tuple) and p[0] == 'incense':
            _, x, y = p
            for k in range(14):
                xx = x + int(round(math.sin(k / 2.2) * 2)); yy = y - k
                if 0 <= yy < H and cv.a[yy, xx, 3] < 200: cv.a[yy, xx] = (220, 220, 225, 150 - k * 6)
    return cv


JOBS = {}


def job(name, kind='bld'):
    def deco(fn):
        JOBS[(kind, name)] = fn
        return fn
    return deco


def register():
    for w in (3, 4, 5):
        for i in range(4):
            JOBS[('bld', f'ch{w}_{i}')] = (lambda w=w, i=i: ch_variant(w, i))
    JOBS[('bld', 'house')] = lambda: choga(192, 168, '#e4d6b4', 41, ['window', 'door', 'window'])
    JOBS[('bld', 'house2')] = lambda: choga(144, 168, '#e4d6b4', 42, ['window', 'door', 'window'])
    JOBS[('bld', 'tavern')] = tavern
    JOBS[('bld', 'smith')] = smith
    JOBS[('bld', 'tailor')] = tailor
    JOBS[('bld', 'storage')] = storage
    JOBS[('bld', 'inn')] = inn
    JOBS[('bld', 'jail')] = jail
    JOBS[('bld', 'armory')] = armory
    JOBS[('bld', 'stable')] = stable
    JOBS[('bld', 'gw4')] = lambda: giwa(192, 168, '#7a4a2a', PLAIN, None, 11, moss=.5)
    JOBS[('bld', 'gw5')] = lambda: giwa(240, 168, '#7a4a2a', PLAIN, None, 12, moss=.5)
    JOBS[('bld', 'hall')] = lambda: giwa(288, 168, RED, DC, lambda n: ['doors4' if i == n // 2 else 'window' for i in range(n)], 13, '東軒', 40)
    JOBS[('bld', 'hallside')] = lambda: giwa(192, 168, RED, DC, None, 14)
    JOBS[('bld', 'hallbig')] = lambda: giwa(384, 168, RED, DC, lambda n: ['doors4' if abs(i - n // 2) <= 1 else 'window' for i in range(n)], 15, '官衙', 44)
    JOBS[('bld', 'shrine')] = lambda: giwa(144, 168, '#c0392b', DC, lambda n: ['doors4' if i == n // 2 else 'wall' for i in range(n)], 16, steps_w=24)
    JOBS[('bld', 'guild_warrior')] = lambda: guild('#c0392b', 21, '武', p_warrior)
    JOBS[('bld', 'guild_rogue')] = lambda: guild('#4a4060', 22, '影', p_rogue)
    JOBS[('bld', 'guild_mage')] = lambda: guild('#e67e22', 23, '術', p_mage)
    JOBS[('bld', 'guild_priest')] = lambda: guild('#27ae60', 24, '道', p_priest)
    JOBS[('bld', 'haunted')] = haunted
    JOBS[('bld', 'theater')] = theater
    JOBS[('bld', 'gatehouse')] = lambda: giwa(192, 120, RED, DC, lambda n: ['reddoor' if i == n // 2 else 'wall' for i in range(n)], 17, base_h=16, steps_w=28)
    JOBS[('bld', 'palace')] = palace
    JOBS[('bld', 'palwing')] = lambda: palwing(528, 18)
    JOBS[('bld', 'palwing2')] = lambda: palwing(576, 19)
    JOBS[('bld', 'palacebig')] = palacebig
    JOBS[('obj', 'gatetower3')] = lambda: gatetower(336, 228, 144, 101, None)
    JOBS[('obj', 'gatetower')] = lambda: gatetower(288, 222, 96, 102, None)
    JOBS[('obj', 'palacegate')] = palacegate
    JOBS[('obj', 'cornertower')] = lambda: tower(96, 156, 102, 103)
    JOBS[('obj', 'sidetower')] = lambda: tower(72, 150, 84, 104)
    JOBS[('obj', 'pavilion')] = pavilion
    JOBS[('obj', 'stall_r')] = lambda: stall('#c0392b', 1, goods_r)
    JOBS[('obj', 'stall_b')] = lambda: stall('#2c6aa0', 2, goods_b)
    JOBS[('obj', 'stall_g')] = lambda: stall('#2f8a4a', 3, goods_g)
    JOBS[('obj', 'well')] = well
    JOBS[('obj', 'ruin')] = ruin
    JOBS[('obj', 'tomb')] = tomb
    JOBS[('obj', 'arch')] = cave_arch


SIZES = {
    'bld': dict(**{f'ch{w}_{i}': (w * 48, 168) for w in (3, 4, 5) for i in range(4)},
                house=(192, 168), house2=(144, 168), tavern=(240, 168), smith=(240, 168), tailor=(192, 168),
                storage=(192, 168), inn=(288, 168), jail=(288, 168), armory=(240, 168), stable=(288, 168),
                gw4=(192, 168), gw5=(240, 168), hall=(288, 168), hallside=(192, 168), hallbig=(384, 168),
                shrine=(144, 168), guild_warrior=(240, 168), guild_rogue=(240, 168), guild_mage=(240, 168),
                guild_priest=(240, 168), haunted=(240, 168), theater=(288, 168), gatehouse=(192, 120),
                palace=(576, 216), palwing=(528, 168), palwing2=(576, 168), palacebig=(960, 264)),
    'obj': dict(gatetower3=(336, 228), gatetower=(288, 222), palacegate=(384, 252), cornertower=(96, 156),
                sidetower=(72, 150), pavilion=(144, 150), stall_r=(96, 90), stall_b=(96, 90), stall_g=(96, 90),
                well=(48, 72), ruin=(96, 78), tomb=(96, 66), arch=(144, 90)),
}


def run_one(key):
    kind, name = key
    cv = JOBS[key]()
    if kind == 'bld': finish_bld(cv)
    assert (cv.w, cv.h) == SIZES[kind][name], (name, cv.w, cv.h)
    return cv.save(f'{kind}/{name}.png')


def main(only=None):
    register()
    keys = [k for k in JOBS if not only or k[1] in only]
    try:
        from multiprocessing import Pool
        with Pool(min(4, os.cpu_count() or 1)) as p:
            for path in p.imap_unordered(run_one, keys): print('saved', os.path.relpath(path))
    except Exception as e:
        print('pool failed, sequential:', e)
        for k in keys: print('saved', run_one(k))


if __name__ == '__main__':
    main(set(sys.argv[1:]) or None)
