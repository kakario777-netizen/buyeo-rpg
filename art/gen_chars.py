"""부여전기 캐릭터·몬스터 스프라이트 생성 (48×72 캐릭터, 몬스터 2프레임)

실행: python3 art/gen_chars.py   (저장소 루트에서)
출력: web/img/chr/*.png, web/img/mon/*.png
"""
import sys, os, json, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
from PIL import ImageDraw

# ───────────────────────── 공용: 마스크 + 재질 칠하기 ─────────────────────────
def tone(c, f):
    """색 단계: 어두운 쪽은 보랏빛, 밝은 쪽은 따뜻하게 (hue shift)"""
    if isinstance(c, str): c = hexc(c)
    if f < 0: return mix(shade(c, f), '#24183a', min(.3, -f * .4))
    if f > 0: return mix(shade(c, f), '#fff2c8', f * .35)
    return c

def ramp6(c):
    return [tone(c, -.55), tone(c, -.32), tone(c, -.15), tone(c, 0), tone(c, .14), tone(c, .3)]

def S(m, dx, dy):
    """S[y,x] = m[y+dy, x+dx] (범위 밖 False)"""
    H, W = m.shape; o = np.zeros_like(m)
    ys0, ys1 = max(0, -dy), min(H, H - dy); xs0, xs1 = max(0, -dx), min(W, W - dx)
    o[ys0:ys1, xs0:xs1] = m[ys0 + dy:ys1 + dy, xs0 + dx:xs1 + dx]
    return o

class Fig:
    def __init__(s, w, h, seed=0):
        s.w, s.h = w, h; s.a = np.zeros((h, w, 4), np.uint8); s.seed = seed
    # 마스크 만들기
    def _im(s): return Image.new('L', (s.w, s.h), 0)
    def E(s, x0, y0, x1, y1):
        im = s._im(); ImageDraw.Draw(im).ellipse([x0, y0, x1, y1], fill=1); return np.array(im) > 0
    def P(s, pts):
        im = s._im(); ImageDraw.Draw(im).polygon([tuple(p) for p in pts], fill=1); return np.array(im) > 0
    def R(s, x0, y0, x1, y1):
        m = np.zeros((s.h, s.w), bool); m[max(0, y0):max(0, y1 + 1), max(0, x0):max(0, x1 + 1)] = True; return m
    def L(s, pts, w=1):
        im = s._im(); ImageDraw.Draw(im).line([tuple(p) for p in pts], fill=1, width=w); return np.array(im) > 0
    def none(s): return np.zeros((s.h, s.w), bool)
    def opaque(s): return s.a[:, :, 3] > 0

    def part(s, m, base, line='all', cyl=0.0, tex=0.0, rim=True, flat=False, tones=None, rel=None):
        """마스크 m 을 base 색 재질로 칠함. 빛은 왼쪽 위.
        line: 'all'|'br'|None — 이미 그려진 것과 닿는 경계에 진한 선
        cyl: 원통 음영 세기(오른쪽 어둡게), tex: 얼룩 잡음 세기"""
        if not m.any(): return
        R = tones or ramp6(base)
        t = np.full(m.shape, 3, np.int8)
        if not flat:
            br2 = m & (~S(m, 2, 0) | ~S(m, 0, 2) | ~S(m, 1, 1))
            br1 = m & (~S(m, 1, 0) | ~S(m, 0, 1))
            tl1 = m & (~S(m, -1, 0) | ~S(m, 0, -1))
            tl2 = m & (~S(m, -2, 0) | ~S(m, 0, -2))
            t[br2] = 2; t[br1] = 1
            if rim: t[tl1 & ~br2] = 5; t[tl2 & ~tl1 & ~br2] = 4
            if cyl > 0:
                ys, xs = np.nonzero(m)
                for y in np.unique(ys):
                    row = xs[ys == y]; x0, x1 = row.min(), row.max(); wdt = max(1, x1 - x0)
                    rr = (np.arange(x0, x1 + 1) - x0) / wdt
                    seg = t[y, x0:x1 + 1]; mm = m[y, x0:x1 + 1]
                    dark = (rr > 1 - cyl * .45) & mm & (seg >= 2)
                    seg[dark] = np.minimum(seg[dark], 2)
                    lite = (rr < cyl * .25) & mm & (seg == 3)
                    seg[lite] = 4
        if tex > 0:
            n = fbm(s.w, s.h, 6, 3, seed=s.seed + 11)
            t[(t == 3) & (n > 1 - tex * .35) & m] = 2
            t[(t == 3) & (n < tex * .2) & m] = 4
        if rel is not None: t = np.where(m, np.clip(t + rel, 0, 5), t)
        if line:
            prev = s.opaque() & ~m
            dirs = [(1, 0), (-1, 0), (0, 1), (0, -1)] if line == 'all' else [(1, 0), (0, 1)]
            nb = np.zeros_like(m)
            for dx, dy in dirs: nb |= S(prev, dx, dy)
            t[m & nb] = 0
        cols = np.array(R, np.uint8)
        s.a[m] = cols[t[m]]

    def dot(s, x, y, c, a=255):
        x, y = int(x), int(y)
        if 0 <= x < s.w and 0 <= y < s.h:
            if isinstance(c, str): c = hexc(c)
            s.a[y, x] = c[:3] + (a,)
    def dots(s, pts, c):
        for x, y in pts: s.dot(x, y, c)
    def fill(s, m, c):
        if isinstance(c, str): c = hexc(c)
        s.a[m] = c[:3] + (255,)
    def lines(s, m, c, where=None):
        """m 마스크 중 이미 칠해진 곳에만 색 c"""
        k = m & s.opaque() if where is None else m & where
        s.fill(k, c)
    def strands(s, m, R, cx, cy, n=14, sheen=None, seed=0):
        """머리카락 결: (cx,cy)로 모이는 방사형 줄 + 윤기 띠"""
        H, W = m.shape; ys, xs = np.mgrid[0:H, 0:W]
        ang = np.arctan2(ys + .5 - cy, xs + .5 - cx)
        st = ((ang / (2 * math.pi) * n + seed * .37) % 1) < .22
        k = m & st & (s.a[:, :, 3] > 0)
        cur = s.a.copy()
        cols = [tuple(c) for c in R]
        for y, x in zip(*np.nonzero(k)):
            c = tuple(int(v) for v in cur[y, x])
            for i, rc in enumerate(cols):
                if c[:3] == tuple(rc[:3]) and i >= 2: s.a[y, x] = cols[i - 1]; break
        if sheen:
            r0, r1 = sheen
            d = np.hypot(xs + .5 - cx, ys + .5 - cy)
            sh = m & (d >= r0) & (d < r1) & (xs < cx + 2)
            for y, x in zip(*np.nonzero(sh)):
                c = tuple(int(v) for v in s.a[y, x])
                for i, rc in enumerate(cols):
                    if c[:3] == tuple(rc[:3]) and 2 <= i <= 4: s.a[y, x] = cols[min(5, i + 1)]; break
    def canvas(s):
        c = Canvas(s.w, s.h); c.a = s.a.copy(); return c


def finish(fig, shadow):
    """외곽선 → 그림자 위에 합성. shadow = (cx, cy, rx, ry)"""
    cv = fig.canvas(); outline(cv, f=-0.6)
    base = Canvas(fig.w, fig.h)
    cx, cy, rx, ry = shadow
    base.ellipse(cx, cy, rx, ry, (0, 0, 0, 55)); base.ellipse(cx, cy, rx * .7, ry * .7, (0, 0, 0, 35))
    al = cv.a[:, :, 3] > 0
    base.a[al] = cv.a[al]
    return base

# ───────────────────────── 사람 (꼬마 2.3등신, 바람의나라 느낌) ─────────────────────────
# 프레임 48×72, 발바닥 y=69. 머리(머리카락 포함) y≈9..35 (약 25px, 키의 40%+), 몸 y≈33..69.
# 좌표 규칙: 위쪽(머리·몸통)은 c.Y(v) = v + 아이 오프셋 + 흔들림(b). 다리는 바닥 기준 고정.
SKIN = '#f4cda8'; SHOE = '#4a3426'; WOOD = '#7a5030'; IRON = '#7c7f88'; GOLD = '#e0b840'; RED = '#c0392b'
EYE = '#2a1818'; EYE_D = '#160c10'; EYE_L = '#6a4038'; WHITE = '#fbf8f0'; DONGJEONG = '#f6f2e6'

def mirror(m): return m[:, ::-1]
def sh(pts, dx=0, dy=0): return [(x + dx, y + dy) for x, y in pts]

class _P: pass

def person(d, fr, L):
    """d: 0아래 1왼 2오른 3위, fr: 0서기 1걸음1 2걸음2"""
    if d == 1:
        return person(2, fr, L).flip()
    f = Fig(48, 72, seed=hash(json.dumps(L, sort_keys=True)) % 1000 + d * 7)
    c = _P(); c.f = f; c.L = L; c.fr = fr; c.d = d
    c.skin = L.get('skin', SKIN); c.hair = L.get('hair', '#2a1c14')
    c.cl = L.get('cloth', '#4a7ab0'); c.cl2 = L.get('cloth2', '#e8d8a0')
    c.pa = L.get('pants', '#e8e0d0'); c.sash = L.get('sash', c.cl2)
    c.hat = L.get('hat', 'topknot'); c.fem = L.get('female', c.hat == 'bun')
    c.kid = bool(L.get('kid')); c.beard = L.get('beard'); c.hold = L.get('spear')
    # 몸 흔들림: 앞/뒤는 발 드는 프레임에 1px 위로, 옆은 다리 벌린 프레임에 1px 아래로
    c.b = (-1 if fr else 0) if d != 2 else (1 if fr else 0)
    c.oy = 5 if c.kid else 0
    c.Y = lambda v: v + c.oy + c.b + 3
    c.tt = c.Y(32)                                   # 몸통 위(어깨)
    c.hem = c.tt + (11 if c.fem else (13 if c.kid else 17))  # 저고리 밑단
    if d == 0: front(c)
    elif d == 2: side(c)
    else: back(c)
    return finish(f, (24, 68.5, 11, 3.2))

def feather(f, base, tip, w=3):
    (x0, y0), (x1, y1) = base, tip
    dx, dy = x1 - x0, y1 - y0; ln = math.hypot(dx, dy); nx, ny = -dy / ln * w / 2, dx / ln * w / 2
    mx_, my_ = x0 + dx * .45, y0 + dy * .45
    m = f.P([(x0, y0), (mx_ + nx, my_ + ny), (x1, y1), (mx_ - nx, my_ - ny)])
    f.part(m, '#f4f2ea', line='all')
    f.lines(f.L([(x0, y0), (x1, y1)]) & m, tone('#f4f2ea', -.3))
    f.dot(x1, y1, '#3a3030')

def hair_paint(c, m, cx, cy, r0, r1, n=16, ys=None, sc=None):
    """머리카락: 4단 명암 + 결(sc로 모임) + 왼쪽 위 윤기 띠(2단 밝게)"""
    f = c.f; hr = ramp6(c.hair)
    f.part(m, c.hair, line='all')
    f.strands(m, hr, *(sc or (cx, cy)), n=n)
    H, W = m.shape; yy, xx = np.mgrid[0:H, 0:W]
    dd = np.hypot(xx + .5 - cx, (yy + .5 - cy) * 1.1)
    band = m & (dd >= r0) & (dd < r1) & (xx < cx + 4) & (yy < cy)
    if ys is not None: band &= (yy < ys)
    cols = [tuple(int(v) for v in q[:3]) for q in hr]
    for y, x in zip(*np.nonzero(band)):
        cc = tuple(int(v) for v in f.a[y, x][:3])
        if cc in cols:
            i = cols.index(cc)
            if 1 <= i <= 4: f.a[y, x] = hr[min(5, i + (2 if x < cx - 3 else 1))]

def face_kind(c):
    if c.kid: return 'kid'
    if c.beard or c.hair.lower() in ('#ddd', '#eee', '#888', '#555'): return 'elder'
    return 'f' if c.fem else 'm'

LASH = '#1c1012'
def iris_ramp(c):
    base = c.L.get('eye', '#8c4a20')
    return [hexc('#1e0e0a'), tone(base, -.45), hexc(base), tone(base, .28), tone(base, .55)]

def eye_big(c, x0, y0, outer, w=5):
    """큰 애니 눈. x0=왼쪽 열, outer=-1(바깥이 왼쪽) / +1(바깥이 오른쪽)"""
    f = c.f; k = face_kind(c); ir = iris_ramp(c)
    xs = list(range(x0, x0 + w))
    ox = x0 if outer < 0 else x0 + w - 1           # 바깥쪽 열
    ix = x0 + w - 1 if outer < 0 else x0            # 안쪽 열
    def D(x, y, col): f.dot(x, y, col)
    if k == 'elder':   # 가늘고 둥글게 휜 순한 눈
        for x in xs[1:-1]: D(x, y0 + 2, LASH)
        D(xs[0], y0 + 3, LASH); D(xs[-1], y0 + 3, LASH); D(ox + outer, y0 + 4, LASH)
        for x in xs[1:-1]: D(x, y0 + 3, ir[1]); D(x, y0 + 4, ir[2])
        D(xs[1], y0 + 3, WHITE)
        return
    if k == 'kid':
        lash = [0]; top = 1; h = 7
    elif k == 'f':
        lash = [0]; top = 1; h = 7
    else:
        lash = [0, 1]; top = 2; h = 7
    for r in lash:
        for x in xs: D(x, y0 + r, LASH)
    if k == 'f':       # 바깥 속눈썹: 위로 휙
        D(ox + outer, y0, LASH); D(ox + outer * 2, y0 - 1, LASH); D(ox + outer, y0 + 1, LASH)
        D(ox, y0 + 1, LASH)
    elif k == 'm':     # 남자: 곧고 살짝 아래로 날카롭게
        D(ox + outer, y0 + 1, LASH); D(ox + outer, y0 + 2, LASH)
    else:
        D(ox + outer, y0, LASH)
    rows = h - top
    for r in range(rows):
        y = y0 + top + r; t = r / max(1, rows - 1)
        ci = 0 if t < .35 else 1 if t < .55 else 2 if t < .8 else 3
        for x in xs:
            if (k == 'f' and r == 0 and x == ox): continue
            edge = x in (xs[0], xs[-1])
            D(x, y, ir[max(0, ci - 1)] if edge and ci < 3 else ir[ci - 1] if edge else ir[ci])
    yb = y0 + h - 1
    D(xs[0], yb, c.skin); D(xs[-1], yb, c.skin)        # 둥근 아래
    if k == 'kid':
        D(xs[0], y0 + top, ir[1]); D(xs[-1], y0 + top, ir[1])
        D(xs[1] + 1, yb - 1, ir[4])
    D(xs[-1] if outer > 0 else xs[0], yb - 1, ir[3])
    # 하이라이트: 왼쪽 위 2×2 + 오른쪽 아래 1px
    for dx in (0, 1):
        for dy in (0, 1): D(x0 + 1 + dx - (1 if w == 4 else 0), y0 + top + dy, WHITE)
    D(x0 + w - 2, yb - 1, WHITE)
    if k == 'f': D(ox, yb, tone(c.skin, -.45))          # 아랫속눈썹 한 점

def brows(c, x0, outer, w=5):
    f = c.f; Y = c.Y; k = face_kind(c); bc = brow_col(c)
    xs = list(range(x0, x0 + w))
    o = xs if outer < 0 else xs[::-1]                   # 바깥 → 안쪽 순
    if k == 'm':   # 굵고 기울어진(안쪽이 낮음) 눈썹
        for i, x in enumerate(o):
            yy = Y(19) + (1 if i >= 2 else 0) + (1 if i >= 4 else 0)
            f.dot(x, yy, bc); f.dot(x, yy + 1, bc)
    elif k == 'elder':
        for i, x in enumerate(o[:4]): f.dot(x, Y(21) + (1 if i == 0 else 0), '#d8d4cc')
    else:          # 얇은 아치
        for i, x in enumerate(o[:4]): f.dot(x, Y(20) + (1 if i == 0 else 0), bc)

def edge_hair(c, edges, extra=None):
    """x별 앞머리 아랫선(행, Y기준) 위쪽만 머리카락"""
    f = c.f; m = np.zeros((72, 48), bool)
    for x, r in edges.items():
        m[:max(0, c.Y(r)), x] = True
    return m

def blush(c, x0, y):
    f = c.f
    f.dot(x0, y, mix(c.skin, '#ff7878', .38)); f.dot(x0 + 1, y, mix(c.skin, '#ff7878', .5)); f.dot(x0 + 2, y, mix(c.skin, '#ff7878', .38))

def brow_col(c):
    return tone(c.hair, -.1) if c.hair.lower() not in ('#ddd', '#eee') else tone('#b0aaa0', -.1)

# ── 다리/치마 ──
def legs_front(c, fr, back=False):
    f = c.f; pa = c.pa
    lift = {0: (0, 0), 1: (-2, 0), 2: (0, -2)}[fr]
    top = c.hem - 3
    for side_, lo in ((0, lift[0]), (1, lift[1])):
        leg = f.P([(13, top), (24, top), (24, 59), (23, 63 + lo), (15, 63 + lo), (13, 59)])
        shoe = f.E(14, 64 + lo, 22, 72 + lo) & f.R(0, 64 + lo, 47, 69 + lo)
        tie = f.R(14, 61 + lo, 23, 62 + lo) & leg
        if side_: leg, shoe, tie = mirror(leg), mirror(shoe), mirror(tie)
        f.part(shoe, SHOE, line='all')
        if not back:
            xs = 16 if not side_ else 30
            f.dots([(xs, 66 + lo), (xs + 1, 66 + lo)], tone(SHOE, .4))
        f.part(leg, pa, cyl=.6, tex=.3, line='all')
        f.part(tie, tone(pa, -.3), line='all')
        x0 = 14 if not side_ else 26
        f.dots([(x0 + 2, 59 + lo), (x0 + 3, 60 + lo), (x0 + 5, 58 + lo)], tone(pa, -.18))

def skirt_front(c, fr, back=False):
    f = c.f; pa = c.pa
    up = {0: (0, 0), 1: (1, 0), 2: (0, 1)}[fr]
    for i, x in enumerate((15, 26)):
        m = f.E(x, 64 + up[i], x + 6, 71) & f.R(0, 0, 47, 69)
        f.part(m, SHOE, line='all')
    sw = {0: 0, 1: -1, 2: 1}[fr]
    st = c.tt + 8
    sk = f.P([(15, st), (32, st), (35, 56), (38 + sw, 66), (31, 67), (16, 67), (9 + sw, 66), (12, 56)])
    f.part(sk, pa, cyl=.7, tex=.25, line='all')
    for x in (17, 21, 26, 30):
        xx = x + (x - 23.5) * .35 + sw * .5
        f.lines(f.L([(x, st + 4), (xx, 66)]) & sk & ~S(~sk, 0, 1), tone(pa, -.2))
    f.lines(sk & S(~sk, 0, 2), tone(pa, -.3))

# ── 몸통/팔 (정면·뒷면) ──
def torso_front(c, back=False):
    f = c.f; tt, hem, cl, cl2 = c.tt, c.hem, c.cl, c.cl2
    t = f.P([(16, tt), (31, tt), (34, tt + 4), (35 + (1 if c.fem else 0), hem), (12 - (1 if c.fem else 0), hem), (13, tt + 4)])
    f.part(t, cl, cyl=.5, tex=.4, line='all')
    if not c.fem:
        f.part(t & f.R(0, hem - 1, 47, hem), cl2, line='br')     # 밑단 선(撰)
    if not back:
        k2 = f.P([(26, tt), (30, tt), (29, tt + 5), (26, tt + 5)]) & t
        f.part(k2, cl2, line='all')
        k1 = f.P([(17, tt), (21, tt), (31, tt + 9), (28, tt + 11)]) & t
        f.part(k1, cl2, line='all')
        f.lines(f.L([(19, tt), (29, tt + 9)]) & k1 & ~S(~k1, 0, -1) & S(k1, 0, 1), DONGJEONG)   # 동정
    else:
        k = f.R(17, tt, 30, tt + 2) & t
        f.part(k, cl2, line='all')
        f.lines(f.R(23, tt + 3, 23, hem - 2), tone(cl, -.3))
    f.dots([(15, tt + 6), (15, tt + 7), (32, tt + 6), (32, tt + 7)], tone(cl, -.22))
    if c.L.get('apron') and not back:
        ap = f.P([(17, tt + 7), (30, tt + 7), (31, hem + 6), (16, hem + 6)])
        f.part(ap, '#7a5a3a', tex=.8, line='all')
        f.lines(f.L([(18, tt + 7), (20, tt + 1)]), '#5a3a22'); f.lines(f.L([(29, tt + 7), (27, tt + 1)]), '#5a3a22')
        f.dots([(20, hem), (21, hem + 2), (26, hem - 1), (27, hem + 1)], tone('#7a5a3a', -.3))
    if c.fem:
        if not back:   # 고름
            f.part(f.E(25, tt + 7, 30, tt + 11), c.sash, line='all')
            f.part(f.P([(25, tt + 10), (27, tt + 10), (26, tt + 21), (23, tt + 20)]), c.sash, line='all')
            f.part(f.P([(28, tt + 10), (30, tt + 10), (31, tt + 17), (28, tt + 17)]), tone(c.sash, -.12), line='all')
            f.dot(26, tt + 8, tone(c.sash, .35))
        return
    by = hem - 8
    belt = (t | (f.R(13, by, 34, by + 2) if c.L.get('apron') else f.none())) & f.R(0, by, 47, by + 2)
    f.part(belt, c.sash, line='all')
    if not back:
        f.part(f.E(26, by - 1, 30, by + 3), c.sash, line='all')
        f.part(f.P([(26, by + 3), (28, by + 3), (27, hem + 2), (25, hem + 2)]), c.sash, line='all')
        f.part(f.P([(28, by + 3), (30, by + 3), (31, hem + 1), (29, hem + 1)]), tone(c.sash, -.12), line='all')
        f.dot(27, by, tone(c.sash, .35))
    else:
        f.lines(f.R(12, by + 1, 35, by + 1), tone(c.sash, -.15))

def arm_front(c, sw, right=False):
    f = c.f; tt = c.tt; dy = sw
    sl = f.P([(14, tt), (18, tt + 2), (18, tt + 10 + dy), (10, tt + 11 + dy), (9, tt + 6), (11, tt + 1)])
    cuff = sl & f.R(0, tt + 9 + dy, 47, tt + 11 + dy)
    hand = f.E(10, tt + 10 + dy, 15, tt + 15 + dy)
    if right: sl, cuff, hand = mirror(sl), mirror(cuff), mirror(hand)
    f.part(sl, c.cl, cyl=.5, tex=.3, line='all')
    f.part(cuff, c.cl2, line='all')
    f.part(hand, c.skin, line='all')
    x = 11 if not right else 36
    f.dots([(x, tt + 5 + dy), (x + (1 if not right else -1), tt + 6 + dy)], tone(c.cl, -.25))

# ── 머리 (정면/뒷면) ──
def head_front(c, back=False):
    f = c.f; Y = c.Y; skin = c.skin; fem = c.fem; hat = c.hat
    # 얼굴형: 위는 둥글고 납작, 볼은 통통, 턱은 살짝 뾰족
    hs = f.E(11, Y(11), 36, Y(31)) | f.P([(11, Y(21)), (36, Y(21)), (36, Y(28)), (33, Y(33)), (27, Y(36)), (23.5, Y(37)), (20, Y(36)), (14, Y(33)), (11, Y(28))])
    vol = f.E(10, Y(9), 37, Y(32))
    if back:
        for m in (f.E(8, Y(23), 11, Y(28)), mirror(f.E(8, Y(23), 11, Y(28)))):
            f.part(m, skin, line='all')
    f.part(hs, skin, line='all')
    hr = ramp6(c.hair)
    if back:
        hm = vol | (hs & ~f.R(0, Y(33), 47, 99))
        for x0 in (13, 17, 21, 25, 29):   # 뒷머리 끝 뾰족
            hm |= f.P([(x0, Y(31)), (x0 + 5, Y(31)), (x0 + 2.5, Y(35))]) & f.R(12, 0, 35, 99)
        if fem:
            hair_paint(c, hm, 23.5, Y(23), 11, 13, n=20, ys=Y(19), sc=(23.5, Y(30)))
        else:
            hair_paint(c, hm, 23.5, Y(23), 11, 13, n=20, ys=Y(19), sc=(23.5, Y(2) if not c.kid else Y(8)))
    else:
        k = face_kind(c); sk = ramp6(skin)
        ey = Y(23) if k != 'elder' else Y(22)
        eye_big(c, 17, ey, -1); eye_big(c, 26, ey, 1)
        if k in ('f', 'kid'):
            blush(c, 15, Y(30)); blush(c, 30, Y(30))
        f.dot(24, Y(31), sk[1])                                     # 코 그림자
        mc = mix(skin, '#a83838', .6); ml = mix(skin, '#a83838', .3)
        f.dot(22, Y(33), ml); f.dot(23, Y(34), mc); f.dot(24, Y(34), mc); f.dot(25, Y(33), ml)
        if k == 'f': f.dot(23, Y(33), mix(skin, '#e06060', .25)); f.dot(24, Y(33), mix(skin, '#e06060', .25))
        if fem:   # 가운데 가르마 + 뾰족 앞머리
            E = {9: 31, 10: 33, 11: 33, 12: 32, 13: 30, 14: 25, 15: 21, 16: 20, 17: 19, 18: 19, 19: 19, 20: 20, 21: 22,
                 22: 19, 23: 16, 24: 16, 25: 19, 26: 22, 27: 20, 28: 19, 29: 19, 30: 19, 31: 20, 32: 21, 33: 25,
                 34: 30, 35: 32, 36: 33, 37: 33, 38: 31}
        elif k == 'kid':  # 짧게 자른 앞머리
            E = {9: 27, 10: 28, 11: 28, 12: 27, 13: 25, 14: 22, 15: 20, 16: 19, 17: 20, 18: 21, 19: 19, 20: 19,
                 21: 20, 22: 21, 23: 19, 24: 19, 25: 20, 26: 21, 27: 19, 28: 19, 29: 21, 30: 20, 31: 19, 32: 20,
                 33: 22, 34: 25, 35: 27, 36: 28, 37: 28, 38: 27}
        else:     # 옆으로 넘긴 앞머리 (가르마 오른쪽)
            E = {9: 30, 10: 32, 11: 32, 12: 31, 13: 28, 14: 23, 15: 20, 16: 19, 17: 18, 18: 19, 19: 20, 20: 21,
                 21: 22, 22: 20, 23: 18, 24: 19, 25: 20, 26: 21, 27: 18, 28: 17, 29: 16, 30: 17, 31: 18, 32: 20,
                 33: 24, 34: 29, 35: 32, 36: 32, 37: 31, 38: 29}
        lk = f.P([(11, Y(17)), (15, Y(18)), (15, Y(26)), (13, Y(31)), (11, Y(34)), (9, Y(28)), (9, Y(21))])
        lock = lk | mirror(lk)
        hm = (vol | lock) & edge_hair(c, E)
        hair_paint(c, hm, 23.5, Y(22), 11, 13, n=20, ys=Y(17), sc=(23.5, Y(4)) if not fem else (23.5, Y(2)))
        if fem:
            f.lines(f.R(23, Y(9), 24, Y(15)) & hm & f.R(23, 0, 23, 99), hr[0])
        else:
            f.lines(f.L([(29, Y(10)), (29, Y(15))]) & hm, hr[1])
        brows(c, 17, -1); brows(c, 26, 1)
    head_acc_front(c, hs, vol, back)

def topknot(c, x0, back=False):
    f = c.f; Y = c.Y; hr = ramp6(c.hair)
    if c.kid:
        k = f.E(x0 + 1, Y(5), x0 + 8, Y(12))
        f.part(k, c.hair, line='all'); f.strands(k, hr, x0 + 3, Y(4), n=8)
        f.part(f.R(x0 + 1, Y(10), x0 + 8, Y(11)) & k, RED, line='all')
        f.dot(x0 + 3, Y(7), hr[5])
        return
    k = f.E(x0, Y(2), x0 + 9, Y(12))
    f.part(k, c.hair, line='all'); f.strands(k, hr, x0 + 2, Y(1), n=10)
    f.part(f.R(x0, Y(10), x0 + 9, Y(11)) & k, tone(c.hair, -.35) if c.hat != 'band' else RED, line='all')
    f.dot(x0 + 2, Y(4), hr[5]); f.dot(x0 + 3, Y(3), hr[5]); f.dot(x0 + 2, Y(5), hr[4])
    f.part(f.R(x0 + 6, Y(5), x0 + 11, Y(6)), GOLD, line=None)        # 동곳

def head_acc_front(c, hs, vol, back):
    f = c.f; Y = c.Y; hat = c.hat
    if hat in ('topknot', 'band', 'mask'):
        topknot(c, 19)
    if hat == 'bun':
        if back:
            bun = f.E(18, Y(24), 29, Y(34))
            hair_paint(c, bun, 23.5, Y(29), 3, 4.5, n=10)
            f.part(f.R(12, Y(28), 35, Y(29)), GOLD, line='all')
            f.part(f.E(34, Y(26), 38, Y(31)), GOLD, line='all'); f.dot(35, Y(27), '#fff8d0'); f.dot(36, Y(28), RED)
        else:
            f.part(f.R(7, Y(31), 9, Y(32)), GOLD, line='all')
            f.part(f.R(38, Y(31), 39, Y(32)), GOLD, line='all')
            f.part(f.E(39, Y(29), 43, Y(34)), GOLD, line='all'); f.dot(40, Y(30), '#fff8d0'); f.dot(41, Y(31), RED)
    if hat == 'band':
        bd = f.R(0, Y(16), 47, Y(18)) & (vol | hs)
        f.part(bd, RED, line='all'); f.lines(bd & f.R(0, Y(16), 47, Y(16)), tone(RED, .3))
        if back:
            f.part(f.E(21, Y(15), 26, Y(19)), RED, line='all')
            f.part(f.P([(22, Y(19)), (24, Y(19)), (22, Y(29)), (20, Y(28))]), tone(RED, -.1), line='all')
            f.part(f.P([(24, Y(19)), (26, Y(19)), (28, Y(27)), (26, Y(28))]), tone(RED, -.15), line='all')
    if hat == 'jeolpung':
        if not back: feather(f, (18, Y(12)), (11, Y(0)), 4); feather(f, (29, Y(12)), (36, Y(0)), 4)
        cap = f.P([(14, Y(18)), (33, Y(18)), (30, Y(8)), (24, Y(3)), (17, Y(8))])
        f.part(cap, '#b8903a', cyl=.6, tex=.6, line='all')
        f.part(f.R(13, Y(16), 34, Y(18)), '#8a6420', line='all')
        f.lines(f.L([(24, Y(4)), (24, Y(14))]) & cap, tone('#b8903a', -.25))
        f.dots([(20, Y(9)), (21, Y(7)), (22, Y(6))], tone('#b8903a', .35))
        if back: feather(f, (18, Y(12)), (11, Y(0)), 4); feather(f, (29, Y(12)), (36, Y(0)), 4)
        if not back:
            f.lines(f.L([(12, Y(19)), (13, Y(30))]) | f.L([(35, Y(19)), (34, Y(30))]), '#6a4a1a')
    if hat == 'helmet':
        dome = f.E(10, Y(7), 37, Y(32)) & f.R(0, 0, 47, Y(17))
        g = f.P([(9, Y(17)), (15, Y(17)), (15, Y(29)), (10, Y(30))])
        guards = g | mirror(g)
        if back: guards = f.P([(9, Y(17)), (38, Y(17)), (37, Y(32)), (10, Y(32))])
        f.part(guards, tone(IRON, -.1), line='all')
        for y in (21, 25, 29): f.lines(f.R(0, Y(y), 47, Y(y)) & guards, tone(IRON, -.4))
        for x in range(11, 37, 3): f.lines(f.R(x, Y(17), x, Y(32)) & guards, tone(IRON, -.25))
        f.part(dome, IRON, cyl=.7, line='all')
        for x in (16, 21, 26, 31): f.lines(f.L([(23.5, Y(7)), (x + (x - 23.5) * .3, Y(17))]) & dome, tone(IRON, -.3))
        f.dots([(15, Y(11)), (16, Y(10)), (17, Y(9))], tone(IRON, .45))
        f.part(f.R(9, Y(16), 38, Y(18)), '#a08040', line='all')
        for x in (12, 17, 23, 30, 35): f.dot(x, Y(17), '#f0e0a0')
        f.part(f.R(23, Y(4), 24, Y(7)), GOLD, line='all')
        pl = f.P([(23.5, Y(0)), (28, Y(2)), (27, Y(5)), (20, Y(5)), (19, Y(2))])
        f.part(pl, RED, line='all'); f.dots([(22, Y(1)), (21, Y(3)), (25, Y(2))], tone(RED, .3))
    if hat == 'mask':
        if not back:
            mk_ = hs & f.R(0, Y(30), 47, Y(38))
            f.part(mk_, '#2c2a34', tex=.5, line='all')
            f.lines(f.R(13, Y(30), 34, Y(30)) & mk_, '#4a4858')
            f.dots([(20, Y(33)), (21, Y(34)), (27, Y(33)), (26, Y(34))], '#1c1a24')
        else:
            f.part(f.R(11, Y(27), 36, Y(29)) & (hs | vol), '#2c2a34', line='all')
            f.part(f.E(21, Y(26), 26, Y(31)), '#2c2a34', line='all')
            f.part(f.P([(22, Y(30)), (24, Y(30)), (23, Y(38)), (20, Y(37))]), '#34323e', line='all')
            f.part(f.P([(24, Y(30)), (26, Y(30)), (28, Y(37)), (25, Y(38))]), '#34323e', line='all')
    if c.beard and not back:
        bc = '#ecebe6'
        bm = f.P([(15, Y(31)), (32, Y(31)), (31, Y(35)), (24, Y(44)), (16, Y(35))])
        f.part(bm, bc, line='all')
        f.lines(f.L([(20, Y(34)), (22, Y(40))]) | f.L([(27, Y(34)), (25, Y(40))]) | f.L([(24, Y(35)), (24, Y(42))]), tone(bc, -.2))
        f.fill(f.R(22, Y(33), 25, Y(33)), tone(bc, -.4))
        f.dots([(17, Y(32)), (30, Y(32))], tone(bc, .3))

def spear(f, x, top, bot=68):
    pole = f.R(x, top + 9, x + 1, bot)
    f.part(pole, WOOD, line='all')
    hd = f.P([(x + 1, top), (x + 4, top + 5), (x + 1, top + 10), (x - 2, top + 5)])
    f.part(hd, '#c8ccd4', line='all'); f.lines(f.R(x, top + 2, x, top + 8) & hd, '#f4f6ff')
    tas = f.P([(x - 1, top + 10), (x + 3, top + 10), (x + 4, top + 15), (x - 2, top + 15)])
    f.part(tas, RED, line='all'); f.dot(x, top + 12, tone(RED, .3))

def front(c):
    fr = c.fr
    swl = {0: 0, 1: 2, 2: -2}[fr]; swr = 0 if c.hold else -swl
    if c.fem: skirt_front(c, fr)
    else: legs_front(c, fr)
    torso_front(c)
    arm_front(c, swl)
    if c.hold: spear(c.f, 36, c.Y(2))
    arm_front(c, swr, right=True)
    head_front(c)

def back(c):
    fr = c.fr
    frb = {0: 0, 1: 2, 2: 1}[fr]
    swl = {0: 0, 1: -2, 2: 2}[fr]; swr = -swl
    if c.hold: swl = 0
    if c.fem: skirt_front(c, frb, back=True)
    else: legs_front(c, frb, back=True)
    torso_front(c, back=True)
    if c.L.get('apron'):
        hem = c.hem
        f = c.f
        f.lines(f.L([(13, hem - 7), (24, hem - 5), (34, hem - 7)]), '#5a3a22')
    arm_front(c, swr, right=True)
    head_front(c, back=True)
    if c.hold: spear(c.f, 10, c.Y(2))
    arm_front(c, swl)

# ── 측면 (오른쪽 보기) ──
def side_arm(c, hand, rel=0):
    f = c.f; cl, cl2, skin = c.cl, c.cl2, c.skin
    sx, sy = 24, c.tt + 3
    hx, hy = hand
    dx, dy = hx - sx, hy - sy; ln = math.hypot(dx, dy); nx, ny = -dy / ln, dx / ln
    w0, w1 = 3.5, 3.8
    sl = f.P([(sx + nx * w0, sy + ny * w0), (sx - nx * w0, sy - ny * w0),
              (hx - nx * w1 - dx * .14, hy - ny * w1 - dy * .14), (hx + nx * w1 - dx * .14, hy + ny * w1 - dy * .14)])
    sl |= f.E(sx - 4, sy - 3, sx + 4, sy + 4)
    cuffl = f.L([(hx - nx * 4 - dx * .2, hy - ny * 4 - dy * .2), (hx + nx * 4 - dx * .2, hy + ny * 4 - dy * .2)], 2) & sl
    hm = f.E(hx - 2.5, hy - 2.5, hx + 2.5, hy + 2.5)
    f.part(sl, cl, tex=.3, cyl=.7, line='all', rel=rel)
    f.part(cuffl, cl2, line='all', rel=rel)
    f.part(hm, skin, line='all', rel=rel)

def side_leg(c, ax, lift, rel=0, foot_up=False):
    f = c.f; pa = c.pa; top = c.hem - 3
    leg = f.P([(18, top), (30, top), (31, top + 4), (ax + 4, 63 + lift), (ax - 4, 63 + lift), (17, top + 4)])
    tie = leg & f.R(0, 61 + lift, 47, 62 + lift)
    if foot_up:
        shoe = f.P([(ax - 4, 63 + lift), (ax + 3, 63 + lift), (ax + 6, 67 + lift), (ax + 1, 69 + lift), (ax - 4, 67 + lift)])
    else:
        shoe = f.E(ax - 5, 64 + lift, ax + 7, 72 + lift) & f.R(0, 0, 47, 69 + lift)
    f.part(shoe, SHOE, line='all', rel=rel)
    f.part(leg, pa, cyl=.5, tex=.3, line='all', rel=rel)
    f.part(tie, tone(pa, -.3), line='all', rel=rel)
    if not foot_up: f.dot(ax + 4, 66 + lift, tone(SHOE, .4))

def side(c):
    f = c.f; fr = c.fr; tt, hem, cl, cl2, pa = c.tt, c.hem, c.cl, c.cl2, c.pa
    near = {0: (25, tt + 13), 1: (18, tt + 12), 2: (31, tt + 12)}[fr]
    far = {0: None, 1: (31, tt + 12), 2: (17, tt + 12)}[fr]
    if c.hold: near = (31, tt + 10); far = None
    if far: side_arm(c, far, rel=-1)
    if c.fem:
        toes = {0: [(26, 0)], 1: [(19, -1), (30, 0)], 2: [(30, 0), (19, -1)]}[fr]
        for i, (tx, tl) in enumerate(toes):
            m = f.E(tx - 4, 64 + tl, tx + 6, 71 + tl) & f.R(0, 0, 47, 69 + tl)
            f.part(m, SHOE, line='all', rel=-1 if (fr and i == 0) else 0)
        sw = {0: 0, 1: 2, 2: 2}[fr]
        st = tt + 8
        sk = f.P([(17, st), (30, st), (33, 56), (35 + sw, 66), (24, 67), (13 - sw // 2, 66), (15, 56)])
        f.part(sk, pa, cyl=.6, tex=.25, line='all')
        for x in (18, 22, 26, 30): f.lines(f.L([(x, st + 4), (x + (x - 23) * .35 + sw * .5, 66)]) & sk & ~S(~sk, 0, 1), tone(pa, -.2))
        f.lines(sk & S(~sk, 0, 2), tone(pa, -.3))
    else:
        if fr == 0:
            side_leg(c, 22, 0, rel=-1); side_leg(c, 25, 0)
        elif fr == 1:
            side_leg(c, 17, -1, rel=-1, foot_up=True); side_leg(c, 30, 0)
        else:
            side_leg(c, 30, 0, rel=-1); side_leg(c, 17, -1, foot_up=True)
    t = f.P([(18, tt), (29, tt), (32, tt + 4), (33 + (1 if c.fem else 0), hem), (15 - (1 if c.fem else 0), hem), (16, tt + 4)])
    f.part(t, cl, cyl=.6, tex=.4, line='all')
    if not c.fem: f.part(t & f.R(0, hem - 1, 47, hem), cl2, line='br')
    k = f.P([(26, tt), (30, tt), (33, tt + 9), (30, tt + 10)]) & t
    f.part(k, cl2, line='all')
    f.lines(f.L([(28, tt), (32, tt + 8)]) & k & S(k, 1, 0), DONGJEONG)
    f.dots([(18, tt + 6), (18, tt + 7)], tone(cl, -.25))
    if c.L.get('apron'):
        ap = f.P([(28, tt + 7), (33, tt + 7), (35, hem + 6), (29, hem + 6)])
        f.part(ap, '#7a5a3a', tex=.8, line='all')
        f.lines(f.L([(29, tt + 7), (27, tt + 1)]), '#5a3a22')
    if c.fem:
        f.part(f.E(29, tt + 7, 34, tt + 11), c.sash, line='all')
        f.part(f.P([(30, tt + 10), (32, tt + 10), (33, tt + 20), (31, tt + 20)]), c.sash, line='all')
        f.dot(30, tt + 8, tone(c.sash, .35))
    else:
        by = hem - 8
        belt = (t | (f.R(15, by, 35, by + 2) if c.L.get('apron') else f.none())) & f.R(0, by, 47, by + 2)
        f.part(belt, c.sash, line='all')
        f.part(f.E(29, by - 1, 33, by + 3), c.sash, line='all')
        f.part(f.P([(30, by + 3), (32, by + 3), (33, hem + 2), (31, hem + 2)]), c.sash, line='all')
    if c.hold: spear(f, 32, c.Y(2))
    head_side(c)
    side_arm(c, near, rel=1)

def head_side(c):
    f = c.f; Y = c.Y; skin = c.skin; hat = c.hat; fem = c.fem
    hs = f.E(12, Y(11), 37, Y(31)) | f.P([(13, Y(22)), (37, Y(22)), (37, Y(29)), (35, Y(33)), (31, Y(36)), (27, Y(37)), (22, Y(34)), (16, Y(30))])
    vol = f.E(10, Y(9), 36, Y(32))
    sk = ramp6(skin); k = face_kind(c)
    if hat == 'bun':
        bun = f.E(5, Y(23), 15, Y(33))
        hair_paint(c, bun, 10, Y(28), 3, 4.5, n=10)
    f.part(hs, skin, line='all')
    f.part(f.R(37, Y(28), 38, Y(30)) & ~f.R(38, Y(30), 38, Y(30)), skin, line=None)   # 코끝
    f.dot(38, Y(30), sk[1]); f.dot(37, Y(31), sk[2])
    ey = Y(23) if k != 'elder' else Y(22)
    eye_big(c, 30, ey, -1, w=4)
    if k in ('f', 'kid'): blush(c, 29, Y(30))
    mc = mix(skin, '#a83838', .6)
    f.dot(34, Y(34), mc); f.dot(35, Y(33), mix(skin, '#a83838', .3))
    # 머리: 뒤·위를 덮고, 이마엔 뾰족 앞머리, 귀 앞 옆머리
    if fem:
        E = {x: 33 for x in range(5, 26)}; E.update({26: 30, 27: 22, 28: 19, 29: 20, 30: 21, 31: 19, 32: 18, 33: 19, 34: 20, 35: 18, 36: 17, 37: 16})
    elif k == 'kid':
        E = {x: 33 for x in range(5, 24)}; E.update({24: 27, 25: 23, 26: 20, 27: 19, 28: 20, 29: 21, 30: 19, 31: 19, 32: 21, 33: 19, 34: 19, 35: 20, 36: 18, 37: 17})
    else:
        E = {x: 33 for x in range(5, 25)}; E.update({25: 31, 26: 25, 27: 21, 28: 19, 29: 19, 30: 20, 31: 21, 32: 19, 33: 18, 34: 19, 35: 20, 36: 18, 37: 16})
    hm = (vol | f.R(14, Y(20), 26, Y(33))) & edge_hair(c, E) & ~f.R(0, Y(33), 13, 99)
    sc = (10, Y(28)) if hat == 'bun' else ((21, Y(4)) if not c.kid else (22, Y(8)))
    hair_paint(c, hm, 23, Y(23), 11, 13, n=16, ys=Y(18), sc=sc)
    if not fem:   # 귀: 머리 위에 살짝
        ear = f.E(19, Y(25), 22, Y(30))
        f.part(ear, skin, line='br', rim=False)
        f.dot(20, Y(27), sk[1]); f.dot(20, Y(28), sk[2])
    # 눈썹
    bc = brow_col(c)
    if k == 'm':
        for i, x in enumerate((29, 30, 31, 32)): yy = Y(19) + (1 if i >= 2 else 0); f.dot(x, yy, bc); f.dot(x, yy + 1, bc)
    elif k == 'elder':
        for x in (30, 31, 32): f.dot(x, Y(21), '#d8d4cc')
    else:
        f.dot(29, Y(21), bc); f.dot(30, Y(20), bc); f.dot(31, Y(20), bc); f.dot(32, Y(20), bc)
    if hat in ('topknot', 'band', 'mask'):
        topknot(c, 17)
    if hat == 'bun':
        f.part(f.R(3, Y(28), 17, Y(29)) & ~hs, GOLD, line='all')
        f.part(f.E(1, Y(26), 5, Y(31)), GOLD, line='all'); f.dot(2, Y(27), '#fff8d0'); f.dot(3, Y(28), RED)
    if hat == 'band':
        f.part(f.R(0, Y(16), 47, Y(18)) & (vol | hs), RED, line='all')
        f.part(f.E(7, Y(14), 12, Y(20)), RED, line='all')
        f.part(f.P([(8, Y(19)), (10, Y(19)), (5, Y(29)), (3, Y(28))]), tone(RED, -.1), line='all')
        f.part(f.P([(10, Y(19)), (12, Y(19)), (9, Y(28)), (7, Y(28))]), tone(RED, -.2), line='all')
    if hat == 'jeolpung':
        feather(f, (18, Y(12)), (11, Y(0)), 4); feather(f, (22, Y(12)), (18, Y(0)), 4)
        cap = f.P([(15, Y(18)), (34, Y(18)), (31, Y(8)), (26, Y(3)), (20, Y(6))])
        f.part(cap, '#b8903a', cyl=.6, tex=.6, line='all')
        f.part(f.R(14, Y(16), 35, Y(18)), '#8a6420', line='all')
        f.dots([(22, Y(7)), (21, Y(9)), (23, Y(5))], tone('#b8903a', .35))
        f.lines(f.L([(26, Y(19)), (25, Y(33))]), '#6a4a1a')
    if hat == 'helmet':
        ng = f.P([(9, Y(16)), (20, Y(16)), (20, Y(24)), (18, Y(31)), (10, Y(32))])
        f.part(ng, tone(IRON, .05), line='all')
        for y in (21, 26): f.lines(f.R(0, Y(y), 47, Y(y)) & ng, tone(IRON, -.4))
        for x in range(11, 20, 3): f.lines(f.R(x, Y(16), x, Y(32)) & ng, tone(IRON, -.25))
        dome = f.E(10, Y(7), 37, Y(32)) & f.R(0, 0, 47, Y(17))
        f.part(dome, IRON, cyl=.7, line='all')
        for x in (16, 21, 27, 32): f.lines(f.L([(23.5, Y(7)), (x, Y(17))]) & dome, tone(IRON, -.3))
        f.dots([(15, Y(11)), (16, Y(10)), (17, Y(9))], tone(IRON, .45))
        f.part(f.R(9, Y(16), 38, Y(18)), '#a08040', line='all')
        for x in (12, 18, 24, 30, 35): f.dot(x, Y(17), '#f0e0a0')
        f.part(f.R(23, Y(4), 24, Y(7)), GOLD, line='all')
        pl = f.P([(22, Y(0)), (26, Y(1)), (25, Y(5)), (17, Y(6)), (15, Y(3))])
        f.part(pl, RED, line='all'); f.dots([(20, Y(2)), (18, Y(4))], tone(RED, .3))
    if hat == 'mask':
        mk_ = (hs | f.R(37, Y(28), 38, Y(30))) & f.R(27, Y(30), 47, Y(38))
        f.part(mk_, '#2c2a34', tex=.5, line='all')
        f.part(f.R(11, Y(27), 26, Y(29)) & (vol | hs), '#2c2a34', line='all')
        f.part(f.E(9, Y(26), 13, Y(30)), '#2c2a34', line='all')
        f.part(f.P([(9, Y(29)), (11, Y(29)), (10, Y(37)), (8, Y(36))]), '#34323e', line='all')
        f.part(f.P([(11, Y(29)), (13, Y(29)), (13, Y(35)), (11, Y(35))]), tone('#34323e', -.15), line='all')
    if c.beard:
        bc = '#ecebe6'
        bm = f.P([(28, Y(31)), (38, Y(31)), (37, Y(35)), (32, Y(44)), (27, Y(36))])
        f.part(bm, bc, line='all')
        f.lines(f.L([(31, Y(34)), (32, Y(40))]) | f.L([(34, Y(34)), (33, Y(38))]), tone(bc, -.2))
        f.dot(35, Y(33), tone(bc, -.4)); f.dot(36, Y(33), tone(bc, -.4))

# ───────────────────────── 몬스터 (오른쪽 보기, 2프레임) ─────────────────────────
def fur(f, m, base, dens=.08, seed=0, dx=-1, dy=1, hi=True):
    """털결: 짧은 획(뒤·아래 방향)을 명암 단계로 찍음"""
    R = [tuple(c[:3]) for c in ramp6(base)]
    rng = np.random.default_rng(seed)
    inner = m & S(m, 1, 0) & S(m, -1, 0) & S(m, 0, 1) & S(m, 0, -1)
    ys, xs = np.nonzero(inner)
    cur = f.a.copy()
    for y, x in zip(ys, xs):
        if rng.random() > dens: continue
        c = tuple(int(v) for v in cur[y, x, :3])
        if c not in R: continue
        i = R.index(c)
        if i < 1: continue
        up = hi and rng.random() < .35 and i >= 3
        j = min(5, i + 1) if up else max(1, i - 1)
        for k in range(2):
            yy, xx = y + dy * k, x + dx * k
            if 0 <= yy < f.h and 0 <= xx < f.w and inner[yy, xx]: f.a[yy, xx] = R[j] + (255,)

def leg(f, top, paw, wt, wp, base, ground, rel=0, lift=0, hoof=None, line='all', fur_=True):
    """다리: top=(x,y) 몸 쪽, paw=x 발 위치. lift>0 면 들어 올려 굽힘"""
    xt, yt = top; gy = ground - lift
    kx = (xt + paw) / 2 + (2 if lift else 0); ky = (yt + gy) / 2
    pts = [(xt - wt / 2, yt), (xt + wt / 2, yt), (kx + wp / 2 + .5, ky), (paw + wp / 2, gy - 1), (paw + wp / 2 + 1, gy),
           (paw - wp / 2, gy), (paw - wp / 2, gy - 2), (kx - wp / 2 - .5, ky)]
    m = f.P(pts)
    f.part(m, base, line=line, rel=rel, cyl=.5)
    if hoof:
        hm = m & f.R(0, gy - 2, f.w, gy)
        f.part(hm, hoof, line='all', rel=rel)
    return m

def eye(f, x, y, col=EYE, big=False, hl='#f8f4f0'):
    f.fill(f.R(x, y, x + 1, y + (2 if big else 1)), col)
    f.dot(x, y, hl)

def mon_finish(fig, gy, rx):
    return finish(fig, (fig.w * .5 - 1, gy - .5, rx, 3))

def rabbit(fr):
    f = Fig(48, 48, 21); W = '#f1ede4'; gy = 45; b = -3 if fr else 0
    if fr:  # 깡충: 뒷발 뒤로 쭉, 앞발 앞으로
        f.part(f.E(4, 36, 18, 41), W, line='all', rel=-1)
        f.part(f.E(31, 37, 39, 42), W, line='all', rel=-1)
    body = f.E(9, 22 + b, 33, 43 + b) | f.E(22, 24 + b, 36, 42 + b)
    ear_far = f.P([(31, 20 + b), (34, 19 + b), (31, 3 + b), (27, 2 + b), (27, 6 + b)])
    f.part(ear_far, W, line='all', rel=-1)
    f.part(f.E(4, 26 + b, 13, 35 + b), '#ffffff', line='all')  # 꼬리
    f.part(body, W, line='all', tex=.5)
    fur(f, body, W, .12, 3)
    f.part(f.E(23, 33 + b, 35, 43 + b) & body, tone(W, -.05), line=None, rim=False)
    if not fr:
        f.part(f.E(11, 37, 26, 45), W, line='all')          # 뒷발
        f.part(f.E(28, 40, 35, 45), W, line='all')           # 앞발
        f.dots([(31, 44), (33, 44), (22, 44)], tone(W, -.3))
    head = f.E(26, 14 + b, 42, 30 + b)
    f.part(head, W, line='all')
    fur(f, head, W, .1, 5)
    ear = f.P([(28, 18 + b), (33, 17 + b), (29, 1 + b), (24, 0 + b), (24, 5 + b)])
    f.part(ear, W, line='all')
    f.part(f.P([(28, 15 + b), (31, 15 + b), (28, 4 + b), (26, 3 + b), (26, 6 + b)]), '#f0a8b0', line=None, rim=False)
    eye(f, 36, 19 + b, '#3a1a20', big=True)
    f.dot(41, 23 + b, '#e07a8a'); f.dot(42, 24 + b, '#c05a6a')
    f.dots([(39, 26 + b), (40, 26 + b)], tone(W, -.3))
    f.dots([(38, 25 + b), (37, 26 + b), (36, 27 + b)], tone(W, -.25))  # 수염결
    f.dot(35, 24 + b, mix(W, '#f0a0a8', .4))
    return mon_finish(f, gy, 15)

def squirrel(fr):
    f = Fig(48, 48, 31); C = '#b8682e'; Cr = '#f0dcb4'; gy = 45; b = -1 if fr else 0
    tf = 2 if fr else 0
    tail = f.P([(17, 40), (10, 38), (4, 30), (3, 20), (6, 10 + tf), (12, 4 + tf), (19, 5 + tf), (22, 10 + tf), (17, 12 + tf),
                (12, 14 + tf), (11, 22), (14, 30), (20, 34)])
    f.part(tail, tone(C, .08), line='all', tex=.6)
    fur(f, tail, tone(C, .08), .3, 7, dx=1, dy=1)
    f.lines(f.L([(7, 28), (6, 18), (9, 11 + tf), (14, 8 + tf)], 1) & tail, tone(C, .35))
    f.part(f.E(17, 38, 25, 45), C, line='all', rel=-1)
    body = f.E(14, 23 + b, 33, 43 + b)
    f.part(body, C, line='all', cyl=.4)
    fur(f, body, C, .12, 9)
    f.part(f.E(23, 29 + b, 33, 42 + b) & body, Cr, line=None, rim=False)
    f.part(f.E(15, 35, 26, 45), C, line='all')           # 뒷다리(넓적다리)
    f.part(f.E(19, 41, 28, 45), tone(C, -.15), line='all')
    lx = 31 if not fr else 33
    f.part(f.P([(28, 33 + b), (32, 33 + b), (lx + 2, 44), (lx - 2, 44)]), C, line='all')
    f.part(f.E(lx - 2, 41, lx + 3, 45), tone(C, -.15), line='all')
    head = f.E(26, 15 + b, 41, 30 + b)
    f.part(head, C, line='all')
    fur(f, head, C, .1, 4)
    f.part(f.E(34, 22 + b, 43, 30 + b), Cr, line='all')
    for ex, c_ in ((27, -1), (30, 0)):
        e = f.P([(ex, 18 + b), (ex + 5, 17 + b), (ex + 2, 9 + b), (ex + 1, 7 + b)])
        f.part(e, C, line='all', rel=c_)
        f.dot(ex + 1, 7 + b, tone(C, -.4)); f.dot(ex + 1, 8 + b, tone(C, -.3))
    f.dot(32, 15 + b, tone(C, .2))
    eye(f, 36, 19 + b, '#1a1010', big=True)
    f.dots([(36, 22 + b), (37, 22 + b)], Cr)
    f.dot(42, 25 + b, '#3a2a2a'); f.dot(41, 28 + b, tone(Cr, -.3))
    # 앞발로 도토리
    f.part(f.E(36, 30 + b, 41, 35 + b), '#9a6a2a', line='all'); f.part(f.E(36, 29 + b, 41, 31 + b), '#5a3a1a', line='all')
    f.part(f.E(34, 31 + b, 38, 35 + b), C, line='all')
    return mon_finish(f, gy, 14)

def canid(fr, kind):
    if kind == 'fox':
        f = Fig(60, 48, 41); C = '#d8742a'; Wt = '#f4ecdc'; Lg = '#3a2a22'; gy = 45; X = 0
    elif kind == 'dog':
        f = Fig(54, 48, 51); C = '#8c7454'; Wt = '#d8c8a8'; Lg = tone('#8c7454', -.15); gy = 45; X = -4
    else:
        f = Fig(60, 51, 61); C = '#80808a'; Wt = '#d8d8dc'; Lg = tone('#80808a', -.1); gy = 48; X = 0
    Y = gy - 45
    b = -1 if fr else 0; w = f.w
    big = kind == 'wolf'
    # 꼬리
    if kind == 'fox':
        tl = f.P([(14, 26 + b), (6, 26 + b), (1, 32 + b), (2, 38 + b), (7, 37 + b), (12, 34 + b), (17, 30 + b)])
        f.part(tl, C, line='all', tex=.5); fur(f, tl, C, .25, 2, dx=1, dy=0)
        f.part(f.E(0, 31 + b, 7, 39 + b) & tl, Wt, line='br')
    elif kind == 'wolf':
        tl = f.P([(14, 27 + Y + b), (8, 30 + Y + b), (4, 37 + Y + b), (4, 42 + Y + b), (9, 40 + Y + b), (13, 35 + Y + b), (17, 31 + Y + b)])
        f.part(tl, C, line='all', tex=.5); fur(f, tl, C, .25, 2, dx=0, dy=1)
        f.part(f.E(3, 38 + Y + b, 9, 43 + Y + b) & tl, tone(C, -.45), line=None)
    else:
        tl = f.P([(11, 26 + b), (6, 24 + b), (4, 26 + b), (6, 30 + b), (12, 31 + b)])
        f.part(tl, C, line='all'); fur(f, tl, C, .2, 2)
    # 다리 (먼 쪽 먼저)
    hx0, fx0 = 18 + X // 2, 37 + X
    lf = 3 if fr else 0
    L1 = lambda top, paw, rel, lift: leg(f, top, paw, 6 if not big else 7, 3, Lg if kind == 'fox' else C, gy, rel, lift)
    L1((hx0 + 2, 31 + Y + b), hx0 + (4 if fr else 1), -1, lf)
    L1((fx0, 31 + Y + b), fx0 - (2 if fr else 0), -1, 0)
    # 몸통
    body = f.E(11, 20 + Y + b, 41 + X, 37 + Y + b) | f.E(29 + X, 18 + Y + b, 44 + X, 37 + Y + b)
    f.part(body, C, line='all', tex=.5)
    fur(f, body, C, .14, 3)
    belly = body & f.E(16, 30 + Y + b, 42 + X, 42 + Y + b)
    f.part(belly, Wt, line=None, rim=False)
    if kind != 'fox':
        saddle = body & f.E(10, 17 + Y + b, 38 + X, 27 + Y + b)
        f.part(saddle, tone(C, -.25), line=None, rim=False); fur(f, saddle, tone(C, -.25), .2, 4)
    # 가까운 다리
    L1((hx0, 32 + Y + b), hx0 - (2 if fr else 0), 0, 0)
    L1((fx0 + 2, 33 + Y + b), fx0 + (5 if fr else 2), 0, lf)
    f.part(f.E(hx0 - 6, 24 + Y + b, hx0 + 6, 38 + Y + b) & body, tone(C, -.08), line=None, rim=True)  # 넓적다리
    # 머리
    hx = 40 + X; hy = 13 + Y + b
    neck = f.P([(32 + X, 21 + Y + b), (hx + 2, hy + 2), (hx + 9, hy + 6), (hx + 6, hy + 15), (36 + X, 32 + Y + b)])
    f.part(neck, C, line='br'); fur(f, neck, C, .15, 6)
    f.part(f.P([(36 + X, 32 + Y + b), (hx + 6, hy + 14), (hx + 3, hy + 18), (38 + X, 36 + Y + b)]), Wt, line='all')
    head = f.E(hx, hy, hx + 13, hy + 12)
    snout = f.P([(hx + 8, hy + 4), (hx + 18 - (1 if kind == 'dog' else 0), hy + 7), (hx + 18, hy + 9), (hx + 15, hy + 11), (hx + 8, hy + 12)])
    # 귀 (먼 귀)
    ear_c = Lg if kind == 'fox' else tone(C, -.15)
    e1 = f.P([(hx + 1, hy + 3), (hx + 3, hy - 5), (hx + 7, hy + 2)])
    f.part(e1, ear_c, line='all', rel=-1)
    f.part(head, C, line='all'); fur(f, head, C, .12, 8)
    f.part(snout, C, line='all')
    f.part(f.P([(hx + 8, hy + 9), (hx + 17, hy + 9), (hx + 15, hy + 11), (hx + 7, hy + 13)]), Wt, line=None, rim=False)
    if kind == 'fox':
        f.part(f.E(hx + 4, hy + 7, hx + 12, hy + 13), Wt, line=None, rim=False)
    e2 = f.P([(hx + 3, hy + 3), (hx + 6, hy - 6), (hx + 10, hy + 3)])
    f.part(e2, C, line='all')
    f.part(f.P([(hx + 5, hy + 2), (hx + 6, hy - 3), (hx + 8, hy + 2)]), '#f0c8b0' if kind == 'fox' else tone(C, -.4), line=None, rim=False)
    f.part(f.P([(hx + 4, hy - 1), (hx + 6, hy - 6), (hx + 8, hy - 1)]) & e2, ear_c if kind == 'fox' else tone(C, -.3), line=None, rim=False)
    f.part(f.R(hx + 16, hy + 6, hx + 18, hy + 8) & snout, '#2a2020', line=None, rim=False)
    f.dot(hx + 16, hy + 6, '#6a5a5a')
    f.dots([(hx + 12, hy + 11), (hx + 13, hy + 11), (hx + 14, hy + 10)], tone(C, -.5))
    ec = {'fox': '#3a2210', 'dog': '#c03030', 'wolf': '#e8c020'}[kind]
    f.fill(f.R(hx + 9, hy + 4, hx + 10, hy + 5), ec); f.dot(hx + 10, hy + 4, '#111'); f.dot(hx + 9, hy + 4, '#fff8e0')
    f.dots([(hx + 8, hy + 3), (hx + 9, hy + 3), (hx + 10, hy + 3)], tone(C, -.45))
    if kind == 'wolf':  # 목털
        f.dots([(hx - 1, hy + 10), (hx, hy + 12), (hx + 1, hy + 14), (hx - 2, hy + 13)], tone(C, .25))
    return mon_finish(f, gy, f.w * .3)

def deer(fr):
    f = Fig(66, 72, 71); C = '#a8703c'; Wt = '#f2e6cc'; gy = 69; b = -1 if fr else 0
    A = '#d8c49a'; H = '#3a2a20'
    lf = 4 if fr else 0
    LL = lambda top, paw, rel, lift: leg(f, top, paw, 7, 3, C, gy, rel, lift, hoof=H)
    LL((19, 46 + b), 19 + (5 if fr else 2), -1, lf)
    LL((43, 46 + b), 43 - (3 if fr else 0), -1, 0)
    body = f.E(10, 32 + b, 50, 52 + b)
    f.part(f.P([(9, 37 + b), (5, 34 + b), (6, 40 + b), (11, 41 + b)]), C, line='all')  # 꼬리
    f.part(f.E(5, 34 + b, 9, 40 + b), Wt, line='br')
    f.part(body, C, line='all', tex=.5); fur(f, body, C, .12, 2)
    f.part(f.E(14, 44 + b, 46, 56 + b) & body, Wt, line=None, rim=False)
    f.part(f.E(8, 34 + b, 18, 48 + b) & body, Wt, line=None, rim=False)  # 엉덩이 흰털
    rng = np.random.default_rng(7)
    for (sx, sy) in [(20, 36), (25, 35), (30, 36), (35, 35), (40, 37), (22, 40), (28, 40), (33, 40), (38, 41), (26, 44), (31, 44)]:
        f.dot(sx, sy + b, '#f8f0dc'); f.dot(sx + 1, sy + b, tone('#f8f0dc', -.1))
    f.lines(f.L([(16, 34 + b), (44, 34 + b)]) & body, tone(C, -.3))  # 등줄
    LL((17, 47 + b), 17 - (3 if fr else 0), 0, 0)
    LL((44, 48 + b), 44 + (6 if fr else 1), 0, lf)
    f.part(f.E(10, 36 + b, 26, 54 + b) & body, tone(C, -.05), line=None)
    # 목·머리
    neck = f.P([(39, 38 + b), (47, 18 + b), (54, 19 + b), (52, 34 + b), (49, 45 + b)])
    f.part(neck, C, line='all', tex=.4); fur(f, neck, C, .14, 5, dx=0)
    f.part(f.P([(48, 30 + b), (53, 22 + b), (52, 34 + b), (49, 44 + b), (46, 40 + b)]), tone(C, .1), line=None, rim=False)
    hx, hy = 46, 10 + b
    # 뿔 (먼 쪽)
    def antler(x0, rel):
        m = f.L([(x0, hy + 3), (x0 - 2, hy - 2), (x0 - 4, hy - 8)], 2) | f.L([(x0 - 2, hy - 2), (x0 + 4, hy - 6)], 2) \
            | f.L([(x0 - 4, hy - 7), (x0 - 9, hy - 8)], 1) | f.L([(x0 - 3, hy - 6), (x0, hy - 9)], 1) | f.L([(x0 - 1, hy), (x0 - 6, hy - 3)], 1)
        f.part(m, A, line=None, rel=rel)
    antler(50, -1)
    f.part(f.P([(hx, hy + 4), (hx - 6, hy - 1), (hx - 1, hy + 6)]), C, line='all', rel=-1)  # 먼 귀
    head = f.E(hx, hy, hx + 12, hy + 11)
    f.part(head, C, line='all'); fur(f, head, C, .1, 8)
    sn = f.P([(hx + 8, hy + 3), (hx + 17, hy + 7), (hx + 17, hy + 10), (hx + 9, hy + 12)])
    f.part(sn, C, line='all')
    f.part(f.R(hx + 15, hy + 6, hx + 17, hy + 8) & sn, '#2a2020', line=None)
    f.part(f.P([(hx + 9, hy + 10), (hx + 16, hy + 10), (hx + 9, hy + 13)]), Wt, line=None, rim=False)
    antler(48, 0)
    ear = f.P([(hx + 2, hy + 4), (hx - 5, hy + 1), (hx - 4, hy - 1), (hx + 3, hy + 1)])
    f.part(ear, C, line='all'); f.dot(hx - 2, hy + 1, '#f0b0a0')
    f.fill(f.R(hx + 8, hy + 4, hx + 9, hy + 6), '#1a1010'); f.dot(hx + 8, hy + 4, '#fff8e8')
    f.dot(hx + 10, hy + 4, tone(C, -.4))
    return mon_finish(f, gy, 20)

def boar(fr):
    f = Fig(72, 60, 81); C = '#4e3828'; D = '#2e2018'; gy = 57; b = -1 if fr else 0
    lf = 3 if fr else 0
    LL = lambda top, paw, rel, lift: leg(f, top, paw, 9, 6, C, gy, rel, lift, hoof='#1e1612')
    LL((18, 44 + b), 18 + (4 if fr else 1), -1, lf)
    LL((47, 44 + b), 47 - (3 if fr else 0), -1, 0)
    f.lines(f.L([(8, 30 + b), (4, 34 + b), (5, 38 + b)], 2), D)  # 꼬리
    body = f.E(6, 18 + b, 56, 50 + b) | f.E(30, 16 + b, 60, 48 + b)
    f.part(body, C, line='all', tex=.6)
    fur(f, body, C, .3, 2, dx=-1, dy=1)
    f.part(f.E(14, 38 + b, 52, 54 + b) & body, tone(C, -.2), line=None, rim=False)
    # 갈기(등털)
    for i, x in enumerate(range(14, 50, 3)):
        top = int(17 - 4 * math.sin((x - 10) / 45 * math.pi)) + b
        f.lines(f.L([(x, top + 6), (x - 1 + (i % 2), top)], 1) | f.L([(x + 1, top + 6), (x + (i % 2), top + 1)], 1), D if i % 3 else tone(C, .25), where=None)
    LL((16, 46 + b), 16 - (3 if fr else 0), 0, 0)
    LL((49, 46 + b), 49 + (5 if fr else 1), 0, lf)
    fur(f, body, C, .12, 5)
    # 머리
    head = f.P([(50, 22 + b), (60, 24 + b), (69, 34 + b), (70, 41 + b), (64, 45 + b), (52, 44 + b), (47, 34 + b)])
    f.part(head, C, line='all', tex=.5); fur(f, head, C, .25, 6)
    f.part(f.P([(53, 22 + b), (56, 15 + b), (60, 23 + b)]), D, line='all')   # 귀
    f.dot(56, 18 + b, '#6a4a3a')
    sn = f.E(64, 34 + b, 71, 43 + b)
    f.part(sn, '#8a6858', line='all')
    f.dots([(68, 37 + b), (68, 39 + b)], '#2a1a14')
    # 엄니
    f.part(f.P([(62, 41 + b), (64, 41 + b), (63, 33 + b), (60, 35 + b), (61, 37 + b)]), '#f4eedc', line='all')
    f.dot(63, 34 + b, '#ffffff')
    # 붉은 눈
    f.fill(f.R(57, 28 + b, 58, 29 + b), '#ff3020'); f.dot(57, 28 + b, '#ffd0a0'); f.dots([(56, 27 + b), (57, 27 + b), (58, 27 + b), (59, 27 + b)], D)
    f.lines(f.L([(52, 36 + b), (60, 44 + b)]) & head, tone(C, -.35))
    return mon_finish(f, gy, 28)

def rat(fr):
    f = Fig(42, 36, 91); C = '#7c7068'; Pk = '#d8a0a0'; gy = 33; b = -1 if fr else 0
    tl = f.L([(10, 26 + b), (5, 28), (2, 31), (1, 28 - (2 if fr else 0))], 1)
    f.part(tl, Pk, line=None)
    f.part(f.E(12, 28, 18, 33), C, line='all', rel=-1)
    body = f.E(7, 15 + b, 30, 32 + b)
    f.part(body, C, line='all', tex=.5); fur(f, body, C, .2, 2)
    f.part(f.E(14, 25 + b, 30, 33 + b) & body, tone(C, .35), line=None, rim=False)
    px = 25 if not fr else 27
    f.part(f.E(px, 29, px + 5, 33), Pk, line='all')
    f.part(f.E(10, 27 + (0 if not fr else -1), 17, 33 + (0 if not fr else -1)), Pk, line='all')
    head = f.P([(24, 16 + b), (31, 16 + b), (39, 24 + b), (38, 27 + b), (28, 29 + b), (23, 25 + b)])
    f.part(head, C, line='all'); fur(f, head, C, .15, 4)
    f.part(f.E(23, 11 + b, 31, 19 + b), C, line='all')
    f.part(f.E(25, 13 + b, 29, 18 + b), Pk, line=None, rim=False)
    f.fill(f.R(31, 19 + b, 32, 20 + b), '#100808'); f.dot(31, 19 + b, '#fff')
    f.dot(39, 25 + b, '#c06060'); f.dot(38, 25 + b, '#a05050')
    f.dots([(35, 27 + b), (36, 28 + b), (34, 23 + b)], tone(C, -.4))
    return mon_finish(f, gy, 13)

def snake(fr):
    f = Fig(54, 36, 101); G = '#4f8a3a'; Y = '#d0b840'; gy = 33
    rng = np.random.default_rng(3)
    def coil(cx, cy, rx, ry, rel=0):
        ring = f.E(cx - rx, cy - ry, cx + rx, cy + ry) & ~f.E(cx - rx + 6, cy - ry + 4, cx + rx - 6, cy + ry - 4)
        f.part(ring, G, line='all', rel=rel)
        ys, xs = np.nonzero(ring)
        ang = np.arctan2(ys - cy, (xs - cx) * ry / rx)
        band = ((ang / (2 * math.pi) * 9) % 1) < .28
        f.lines(f.none() | (np.zeros_like(ring)), Y)
        k = np.zeros_like(ring); k[ys[band], xs[band]] = True
        k &= S(ring, 1, 0) & S(ring, -1, 0) & S(ring, 0, 1) & S(ring, 0, -1)
        f.part(k, Y, line=None, rel=rel)
        return ring
    coil(22, 26, 17, 6.5, -1)
    coil(22, 21, 13, 5.5, 0)
    f.part(f.E(15, 15, 30, 21) & ~f.E(19, 17, 26, 20), G, line='all', rel=1)
    # 몸 일어남(목)
    sw = 1 if fr else 0
    neck = f.P([(26, 17), (31, 9 + sw), (36, 6 + sw), (39, 8 + sw), (35, 12 + sw), (31, 19)])
    f.part(neck, G, line='all')
    f.part(f.P([(30, 17), (34, 11 + sw), (35, 13 + sw), (32, 19)]), '#e8e0a0', line=None, rim=False)
    head = f.P([(35, 4 + sw), (41, 3 + sw), (47, 6 + sw), (46, 9 + sw), (40, 11 + sw), (35, 10 + sw)])
    f.part(head, G, line='all')
    f.lines(f.L([(37, 5 + sw), (45, 6 + sw)]) & head, tone(G, -.35))
    f.dots([(37, 7 + sw), (39, 7 + sw)], Y)
    f.fill(f.R(42, 6 + sw, 43, 6 + sw), '#e0c020'); f.dot(43, 6 + sw, '#101010')
    if fr: f.lines(f.L([(47, 8 + sw), (51, 9 + sw)]) | f.L([(51, 9 + sw), (53, 8 + sw)]) | f.L([(51, 9 + sw), (53, 11 + sw)]), '#d02020', where=np.ones((36, 54), bool))
    else: f.lines(f.L([(47, 8), (49, 8)]), '#d02020', where=np.ones((36, 54), bool))
    # 꼬리 끝
    f.part(f.P([(5, 27), (1, 30), (2, 31), (7, 29)]), G, line='all')
    return mon_finish(f, gy, 19)

def bear(fr):
    f = Fig(78, 66, 111); C = '#2c2628'; Wt = '#ece4d0'; M = '#7a5e48'; gy = 63; b = -1 if fr else 0
    lf = 3 if fr else 0
    LL = lambda top, paw, rel, lift: leg(f, top, paw, 13, 9, C, gy, rel, lift)
    LL((20, 46 + b), 20 + (4 if fr else 1), -1, lf)
    LL((52, 46 + b), 52 - (3 if fr else 0), -1, 0)
    body = f.E(6, 14 + b, 62, 56 + b) | f.E(34, 12 + b, 66, 54 + b)
    f.part(body, C, line='all', tex=.7)
    fur(f, body, C, .35, 2)
    fur(f, body, C, .15, 9)
    LL((18, 48 + b), 18 - (3 if fr else 0), 0, 0)
    LL((54, 48 + b), 54 + (5 if fr else 1), 0, lf)
    for x0 in ((18 - (3 if fr else 0)) - 4, (54 + (5 if fr else 1)) - 4):  # 발톱
        gl = gy - (lf if x0 > 40 else 0)
        f.dots([(x0 + 4, gl), (x0 + 6, gl), (x0 + 8, gl)], '#d8d0c0')
    # V자 가슴 무늬
    chest = f.P([(53, 33 + b), (57, 33 + b), (62, 40 + b), (66, 33 + b), (70, 33 + b), (63, 45 + b), (61, 45 + b)])
    f.part(chest, Wt, line='all')
    # 머리
    hx, hy = 54, 14 + b
    f.part(f.E(hx + 1, hy - 4, hx + 9, hy + 4), C, line='all', rel=-1)
    head = f.E(hx, hy, hx + 20, hy + 18)
    f.part(head, C, line='all', tex=.6); fur(f, head, C, .2, 4)
    f.part(f.E(hx + 7, hy - 5, hx + 15, hy + 3), C, line='all')
    f.part(f.E(hx + 9, hy - 3, hx + 13, hy + 1), tone(C, .25), line=None, rim=False)
    mz = f.E(hx + 13, hy + 7, hx + 23, hy + 16)
    f.part(mz, M, line='all')
    f.part(f.E(hx + 19, hy + 7, hx + 23, hy + 10), '#151012', line=None)
    f.dot(hx + 20, hy + 7, '#6a6060')
    f.dots([(hx + 17, hy + 14), (hx + 18, hy + 14), (hx + 19, hy + 13)], tone(M, -.5))
    f.fill(f.R(hx + 13, hy + 6, hx + 14, hy + 7), '#d02818'); f.dot(hx + 13, hy + 6, '#ffb090')
    f.dots([(hx + 12, hy + 5), (hx + 13, hy + 5), (hx + 14, hy + 5)], '#121012')
    return mon_finish(f, gy, 31)

MONS = {'rabbit': rabbit, 'squirrel': squirrel, 'fox': lambda fr: canid(fr, 'fox'), 'dog': lambda fr: canid(fr, 'dog'),
        'deer': deer, 'boar': boar, 'rat': rat, 'snake': snake, 'wolf': lambda fr: canid(fr, 'wolf'), 'bear': bear}


def char_sheet(look, name):
    sheet = Canvas(144, 288)
    for d in range(4):
        for fr in range(3):
            c = person(d, fr, look)
            sheet.a[d * 72:(d + 1) * 72, fr * 48:(fr + 1) * 48] = c.a
    return sheet.save('chr/%s.png' % name)


if __name__ == '__main__':
    os.chdir(os.path.join(ROOT, '..'))
    which = sys.argv[1] if len(sys.argv) > 1 else 'all'
    out = []
    if which in ('all', 'chr'):
        CL = ['#4a7ab0', '#b5523b', '#3f8a5a', '#8a5aa8']
        for i, c in enumerate(CL):
            base = dict(cloth=c, cloth2='#e8d8a0', sash='#e8d8a0', pants='#e8e0d0', hair='#2a1c14')
            out.append(char_sheet(dict(base, hat='topknot'), 'player_m_%d' % i))
            out.append(char_sheet(dict(base, hat='bun', female=True), 'player_f_%d' % i))
        looks = json.load(open(os.path.join(ROOT, 'npc_looks.json')))
        for k, v in looks.items():
            if 'child' in k: v = dict(v, kid=True)   # 아이: 더 작고 짧은 머리
            out.append(char_sheet(v, 'npc_' + k))
    if which in ('all', 'mon'):
        for k, fn in MONS.items(): out.append(save_sheet([fn(0), fn(1)], 'mon/%s.png' % k))
    print('\n'.join(os.path.relpath(p) for p in out))
