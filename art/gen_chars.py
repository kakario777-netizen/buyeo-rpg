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
        if getattr(s, 'flat2', False):   # 옛 PC RPG식: 기본색 + 그림자 1단, 진한 경계선
            bc = hexc(base) if isinstance(base, str) else base
            R = [mix(shade(bc, -.62), '#1a0e0a', .35), tone(bc, -.5), tone(bc, -.28), bc, bc, bc]
            t = np.full(m.shape, 3, np.int8)
            if not flat:
                t[m & (~S(m, 1, 0) | ~S(m, 0, 1))] = 2
                if cyl > 0:
                    ys, xs = np.nonzero(m)
                    for y in np.unique(ys):
                        row = xs[ys == y]; x0, x1 = row.min(), row.max(); wd = max(1, x1 - x0)
                        sel = (np.arange(x0, x1 + 1) - x0) / wd > 1 - cyl * .45
                        seg = t[y, x0:x1 + 1]; seg[sel & m[y, x0:x1 + 1]] = 2
            if rel is not None: t = np.where(m, np.clip(t + rel, 1, 3), t)
            if line:
                prev = s.opaque() & ~m
                dirs = [(1, 0), (-1, 0), (0, 1), (0, -1)] if line == 'all' else [(1, 0), (0, 1)]
                nb = np.zeros_like(m)
                for dx, dy in dirs: nb |= S(prev, dx, dy)
                t[m & nb] = 0
            s.a[m] = np.array(R, np.uint8)[t[m]]
            return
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


def finish(fig, shadow, ocol=None):
    """외곽선 → 그림자 위에 합성. shadow = (cx, cy, rx, ry)"""
    cv = fig.canvas(); outline(cv, col=ocol, f=-0.6)
    base = Canvas(fig.w, fig.h)
    cx, cy, rx, ry = shadow
    base.ellipse(cx, cy, rx, ry, (0, 0, 0, 55)); base.ellipse(cx, cy, rx * .7, ry * .7, (0, 0, 0, 35))
    al = cv.a[:, :, 3] > 0
    base.a[al] = cv.a[al]
    return base

# ───────────────────────── 사람 (약 3.4등신, 바람의나라 비율) ─────────────────────────
# 프레임 48×72, 발바닥 y=69. 머리(머리카락 포함) 약 18×18 (y≈9..26), 목 2~3px, 어깨 22~24px,
# 몸통 약 16px(밑단은 엉덩이), 다리 약 19px + 신발. 아이는 약 50px.
# 좌표 규칙: 위쪽(머리·몸통)은 c.Y(v) = v + 아이 오프셋 + 흔들림(b). 다리는 바닥 기준 고정.
SKIN = '#f0c898'; SHOE = '#3a2a22'; WOOD = '#7a5030'; IRON = '#7c7f88'; GOLD = '#e0b840'; RED = '#c0392b'
EYE = '#2a1818'; WHITE = '#fbf8f0'; DONGJEONG = '#f6f2e6'; LASH = '#1c1012'

def mirror(m): return m[:, ::-1]
def sh(pts, dx=0, dy=0): return [(x + dx, y + dy) for x, y in pts]

class _P: pass

def person(d, fr, L):
    """d: 0아래 1왼 2오른 3위, fr: 0서기 1걸음1 2걸음2"""
    if d == 1:
        return person(2, fr, L).flip()
    f = Fig(48, 72, seed=hash(json.dumps(L, sort_keys=True)) % 1000 + d * 7)
    f.flat2 = True
    c = _P(); c.f = f; c.L = L; c.fr = fr; c.d = d
    c.skin = L.get('skin', SKIN); c.hair = L.get('hair', '#2a1c14')
    c.cl = L.get('cloth', '#4a7ab0'); c.cl2 = L.get('cloth2', '#e8d8a0')
    c.pa = L.get('pants', '#e8e0d0'); c.sash = L.get('sash', c.cl2)
    c.hat = L.get('hat', 'topknot'); c.fem = L.get('female', c.hat == 'bun')
    c.kid = bool(L.get('kid')); c.beard = L.get('beard'); c.hold = L.get('spear')
    # 몸 흔들림: 앞/뒤는 발 드는 프레임에 1px 위로, 옆은 다리 벌린 프레임에 1px 아래로
    c.b = (-1 if fr else 0) if d != 2 else (1 if fr else 0)
    c.oy = 10 if c.kid else 0
    c.Y = lambda v: v + c.oy + c.b
    c.tt = c.Y(28)                                       # 어깨선
    c.hem = c.tt + (13 if c.kid else (10 if c.fem else 16))   # 저고리 밑단(남: 엉덩이)
    if d == 0: front(c)
    elif d == 2: side(c)
    else: back(c)
    return finish(f, (24, 68.5, 10, 2.8), ocol='#24160f')

def feather(f, base, tip, w=3):
    (x0, y0), (x1, y1) = base, tip
    dx, dy = x1 - x0, y1 - y0; ln = math.hypot(dx, dy); nx, ny = -dy / ln * w / 2, dx / ln * w / 2
    mx_, my_ = x0 + dx * .45, y0 + dy * .45
    m = f.P([(x0, y0), (mx_ + nx, my_ + ny), (x1, y1), (mx_ - nx, my_ - ny)])
    f.part(m, '#f4f2ea', line='all')
    f.lines(f.L([(x0, y0), (x1, y1)]) & m, tone('#f4f2ea', -.3))
    f.dot(x1, y1, '#3a3030')

def hair_paint(c, m, cx, cy, r0, r1, n=16, ys=None, sc=None):
    """머리카락: 4단 명암 + 결(sc로 모임) + 왼쪽 위 윤기 띠"""
    f = c.f; hr = ramp6(c.hair)
    f.part(m, c.hair, line='all')
    if getattr(f, 'flat2', False):   # 작은 하이라이트 몇 점만
        hl = tone(c.hair, .28)
        ys_, xs_ = np.nonzero(m)
        if len(ys_):
            top = ys_.min()
            for y, x in zip(ys_, xs_):
                if y in (top + 2,) and cx - 5 <= x <= cx - 2 and m[y - 1, x] and f.a[y, x][:3].tolist() == list(hexc(c.hair)[:3]):
                    f.a[y, x] = hl
        return
    f.strands(m, hr, *(sc or (cx, cy)), n=n)
    H, W = m.shape; yy, xx = np.mgrid[0:H, 0:W]
    dd = np.hypot(xx + .5 - cx, (yy + .5 - cy) * 1.1)
    band = m & (dd >= r0) & (dd < r1) & (xx < cx + 3) & (yy < cy)
    if ys is not None: band &= (yy < ys)
    cols = [tuple(int(v) for v in q[:3]) for q in hr]
    for y, x in zip(*np.nonzero(band)):
        cc = tuple(int(v) for v in f.a[y, x][:3])
        if cc in cols:
            i = cols.index(cc)
            if 1 <= i <= 4: f.a[y, x] = hr[min(5, i + (2 if x < cx - 2 else 1))]

def face_kind(c):
    if c.kid: return 'kid'
    if c.beard or c.hair.lower() in ('#ddd', '#eee', '#888', '#555'): return 'elder'
    return 'f' if c.fem else 'm'

def iris_ramp(c):
    base = c.L.get('eye', '#8c4a20')
    return [hexc('#1e0e0a'), tone(base, -.45), hexc(base), tone(base, .3)]

def eye_s(c, x0, y0, outer):
    """옛 PC RPG식 단순한 눈: 2×3 진한 덩어리 (+ 여자는 바깥 속눈썹 1점, 노인은 가는 선)"""
    f = c.f; k = face_kind(c); D = f.dot
    ox = x0 if outer < 0 else x0 + 1
    if k == 'elder':
        D(x0, y0 + 2, LASH); D(x0 + 1, y0 + 2, LASH); D(ox + outer, y0 + 1, LASH)
        return
    h = 4
    for y in range(y0, y0 + h):
        D(x0, y, LASH); D(x0 + 1, y, LASH)
    D(x0 + (0 if outer > 0 else 1), y0, '#5a4038')        # 아주 작은 빛 한 점
    if k == 'f': D(ox + outer, y0, LASH)

def blush(c, x0, y):
    return
    f = c.f
    f.dot(x0, y, mix(c.skin, '#ff7878', .35)); f.dot(x0 + 1, y, mix(c.skin, '#ff7878', .45))

def brow_col(c):
    return tone(c.hair, -.1) if c.hair.lower() not in ('#ddd', '#eee') else tone('#b0aaa0', -.1)

def brows(c, x0, outer):
    """작은 눈썹 2px (남자는 살짝 기울게)"""
    f = c.f; Y = c.Y; k = face_kind(c)
    bc = brow_col(c) if k != 'elder' else '#d8d4cc'
    xi = x0 + 1 if outer < 0 else x0                       # 안쪽
    xo = x0 if outer < 0 else x0 + 1
    if k == 'm': f.dot(xo, Y(15), bc); f.dot(xi, Y(16), bc); f.dot(xi + (1 if outer < 0 else -1), Y(16), bc)
    else: f.dot(xo, Y(15), bc); f.dot(xi, Y(15), bc)

def edge_hair(c, edges):
    """x별 앞머리 아랫선(행, Y기준) 위쪽만 머리카락"""
    m = np.zeros((72, 48), bool)
    for x, r in edges.items():
        m[:max(0, c.Y(r)), x] = True
    return m

# ── 다리/치마 (정면·뒷면) ──
def legs_front(c, fr, back=False):
    f = c.f; pa = c.pa; hem = c.hem
    lift = {0: (0, 0), 1: (-3, 0), 2: (0, -3)}[fr]
    for side_, lo in ((0, lift[0]), (1, lift[1])):
        kn = 1 if lo else 0      # 무릎 굽힘: 든 다리는 무릎이 안쪽으로
        leg = f.P([(15, hem - 3), (24, hem - 3), (24, hem + 2), (22, hem + 5), (21 - kn, 62 + lo), (14 + kn, 62 + lo), (15, hem + 6)])
        shoe = f.E(14 + kn, 64 + lo, 21, 70 + lo) & f.R(0, 63 + lo, 47, 69 + lo)
        tie = f.R(13, 60 + lo, 22, 61 + lo) & leg
        if side_: leg, shoe, tie = mirror(leg), mirror(shoe), mirror(tie)
        f.part(shoe, SHOE, line='all')
        if not back:
            pass
        f.part(leg, pa, cyl=.4, line='all')
        f.part(tie, tone(pa, -.3), line='all')

def skirt_front(c, fr, back=False):
    f = c.f; pa = c.pa
    up = {0: (0, 0), 1: (2, 0), 2: (0, 2)}[fr]
    for i, x in enumerate((16, 25)):
        m = f.E(x, 64 - up[i], x + 6, 71 - up[i]) & f.R(0, 0, 47, 69 - up[i])
        f.part(m, SHOE, line='all')
    sw = {0: 0, 1: -1, 2: 1}[fr]
    st = c.tt + 8
    sk = f.P([(16, st), (31, st), (33, 52), (35 + sw, 66), (30, 67), (17, 67), (12 + sw, 66), (14, 52)])
    f.part(sk, pa, cyl=.7, tex=.25, line='all')
    for x in (18, 21, 26, 29):
        xx = x + (x - 23.5) * .45 + sw * .5
        f.lines(f.L([(x, st + 4), (xx, 66)]) & sk & ~S(~sk, 0, 1), tone(pa, -.2))
    f.lines(sk & S(~sk, 0, 2), tone(pa, -.3))

# ── 몸통/팔 (정면·뒷면) ──
def neck(c):
    f = c.f; tt = c.tt
    f.part(f.R(21, tt - 3, 26, tt + 1), c.skin, line=None, flat=True)
    f.lines(f.R(21, tt - 3, 26, tt - 2), tone(c.skin, -.25))       # 턱 그림자

def torso_front(c, back=False):
    f = c.f; tt, hem, cl, cl2 = c.tt, c.hem, c.cl, c.cl2
    t = f.P([(17, tt), (30, tt), (34, tt + 2), (30.5, tt + 5), (30, hem), (17.5, hem), (17, tt + 5), (13, tt + 2)])
    f.part(t, cl, cyl=.35, line='all')
    if not c.fem:
        f.part(t & f.R(0, hem - 1, 47, hem), cl2, line='br')
    if not back:
        nk = f.P([(21, tt), (26, tt), (23.5, tt + 4)])
        f.part(nk & t, c.skin, line='all', flat=True)          # 깃 사이로 보이는 목
        k2 = f.P([(25, tt), (28, tt), (27, tt + 4), (25, tt + 3)]) & t
        f.part(k2, cl2, line='all')
        k1 = f.P([(18, tt), (21, tt), (29, tt + 8), (27, tt + 10)]) & t
        f.part(k1, cl2, line='all')
        f.lines(f.L([(20, tt), (28, tt + 8)]) & k1 & S(k1, 0, 1), DONGJEONG)
    else:
        f.part(f.R(18, tt, 29, tt + 1) & t, cl2, line='all')
        f.lines(f.R(23, tt + 2, 23, hem - 2), tone(cl, -.3))
    f.dots([(15, tt + 5), (15, tt + 6), (32, tt + 5), (32, tt + 6)], tone(cl, -.22))
    if c.L.get('apron') and not back:
        ap = f.P([(17, tt + 7), (30, tt + 7), (31, hem + 9), (16, hem + 9)])
        f.part(ap, '#7a5a3a', tex=.8, line='all')
        f.lines(f.L([(18, tt + 7), (20, tt + 1)]), '#5a3a22'); f.lines(f.L([(29, tt + 7), (27, tt + 1)]), '#5a3a22')
        f.dots([(20, hem + 2), (21, hem + 4), (26, hem + 1), (27, hem + 3)], tone('#7a5a3a', -.3))
    if c.fem:
        if not back:   # 고름
            f.part(f.E(25, tt + 7, 29, tt + 10), c.sash, line='all')
            f.part(f.P([(25, tt + 9), (27, tt + 9), (26, tt + 19), (24, tt + 18)]), c.sash, line='all')
            f.part(f.P([(27, tt + 9), (29, tt + 9), (30, tt + 15), (28, tt + 15)]), tone(c.sash, -.12), line='all')
            f.dot(26, tt + 8, tone(c.sash, .35))
        return
    by = hem - 6
    belt = (t | (f.R(13, by, 34, by + 1) if c.L.get('apron') else f.none())) & f.R(0, by, 47, by + 1)
    f.part(belt, c.sash, line='all')
    if not back:
        f.part(f.E(26, by - 1, 29, by + 2), c.sash, line='all')
        f.part(f.P([(26, by + 2), (28, by + 2), (27, hem + 3), (25, hem + 3)]), c.sash, line='all')
        f.part(f.P([(28, by + 2), (30, by + 2), (30, hem + 2), (28, hem + 2)]), tone(c.sash, -.12), line='all')
    else:
        f.lines(f.R(13, by, 34, by), tone(c.sash, .15))

def arm_front(c, sw, right=False):
    """정면 팔: 몸에서 떨어져 비스듬히 내려오고, 소매 끝이 넓게 퍼짐. sw: +앞으로(아래·바깥) / -뒤로"""
    f = c.f; tt = c.tt
    ln = 14 if not c.kid else 11
    dy = sw; dx = -1 if sw > 0 else 0              # 앞으로 흔들면 손이 약간 바깥으로
    by = tt + ln + dy
    sl = f.P([(13, tt + 1), (17, tt + 2), (15, tt + 4), (12.5 + dx, by - 1), (12.5 + dx, by), (7 + dx, by), (8 + dx, by - 4), (10, tt + 3)])
    cuff = sl & f.R(0, by - 1, 47, by)
    hand = f.E(8 + dx, by, 12 + dx, by + 4)
    if right: sl, cuff, hand = mirror(sl), mirror(cuff), mirror(hand)
    f.part(sl, c.cl, cyl=.35, line='all')
    f.part(cuff, c.cl2, line='all')
    f.part(hand, c.skin, line='all')

# ── 머리 (정면/뒷면) ──
def head_front(c, back=False):
    f = c.f; Y = c.Y; skin = c.skin; fem = c.fem; hat = c.hat
    hs = f.E(16, Y(10), 31, Y(23)) | f.P([(16, Y(16)), (31, Y(16)), (31, Y(21)), (28, Y(24)), (25, Y(26)), (22, Y(26)), (19, Y(24)), (16, Y(21))])
    vol = f.E(15, Y(8), 32, Y(23))
    if back:
        for m in (f.E(14, Y(16), 16, Y(20)), mirror(f.E(14, Y(16), 16, Y(20)))):
            f.part(m, skin, line='all')
    f.part(hs, skin, line='all')
    hr = ramp6(c.hair)
    if back:
        hm = vol | (hs & ~f.R(0, Y(24), 47, 99))
        for x0 in (17, 20, 23, 26):   # 뒷머리 끝 뾰족
            hm |= f.P([(x0, Y(23)), (x0 + 4, Y(23)), (x0 + 2, Y(26))]) & f.R(16, 0, 31, 99)
        sc = (23.5, Y(22)) if fem else (23.5, Y(2) if not c.kid else Y(6))
        hair_paint(c, hm, 23.5, Y(17), 7, 8.5, n=16, ys=Y(14), sc=sc)
    else:
        k = face_kind(c); sk = ramp6(skin)
        ey = Y(17)
        eye_s(c, 20, ey, -1); eye_s(c, 26, ey, 1)
        if k in ('f', 'kid'):
            blush(c, 18, Y(22)); blush(c, 28, Y(22))
        f.dot(24, Y(21), tone(skin, -.28))                          # 코
        mc = mix(skin, '#7a2a20', .55)
        f.dot(23, Y(23), mc); f.dot(24, Y(23), mc)
        if fem:
            E = {15: 23, 16: 22, 17: 17, 18: 15, 19: 14, 20: 14, 21: 15, 22: 13, 23: 11, 24: 11,
                 25: 13, 26: 15, 27: 14, 28: 14, 29: 15, 30: 17, 31: 22, 32: 23}
        elif k == 'kid':
            E = {15: 19, 16: 18, 17: 15, 18: 14, 19: 15, 20: 14, 21: 14, 22: 15, 23: 14, 24: 14,
                 25: 15, 26: 14, 27: 14, 28: 15, 29: 14, 30: 15, 31: 18, 32: 19}
        else:
            E = {15: 22, 16: 21, 17: 16, 18: 14, 19: 14, 20: 14, 21: 14, 22: 15, 23: 16, 24: 14,
                 25: 13, 26: 13, 27: 12, 28: 12, 29: 13, 30: 14, 31: 18, 32: 21}
        lk = f.P([(15, Y(12)), (17, Y(13)), (17, Y(20)), (16, Y(23)), (15, Y(21))])
        hm = (vol | lk | mirror(lk)) & edge_hair(c, E)
        hair_paint(c, hm, 23.5, Y(16), 7, 8.5, n=16, ys=Y(13), sc=(23.5, Y(3)))
        if fem: f.lines(f.R(23, Y(8), 23, Y(11)) & hm, hr[0])
        else: f.lines(f.R(28, Y(8), 28, Y(11)) & hm, hr[1])
        brows(c, 20, -1); brows(c, 26, 1)
    head_acc_front(c, hs, vol, back)

def topknot(c, x0):
    f = c.f; Y = c.Y; hr = ramp6(c.hair)
    if c.kid:
        k = f.E(x0 + 1, Y(4), x0 + 6, Y(9))
        f.part(k, c.hair, line='all'); f.dot(x0 + 2, Y(5), hr[5])
        f.part(f.R(x0 + 1, Y(8), x0 + 6, Y(8)) & k, RED, line='all')
        return
    k = f.E(x0, Y(2), x0 + 7, Y(9))
    f.part(k, c.hair, line='all'); f.strands(k, hr, x0 + 2, Y(1), n=8)
    f.part(f.R(x0, Y(8), x0 + 7, Y(8)) & k, tone(c.hair, -.35) if c.hat != 'band' else RED, line='all')
    f.dot(x0 + 2, Y(4), hr[5]); f.dot(x0 + 3, Y(3), hr[5])
    f.part(f.R(x0 + 5, Y(5), x0 + 9, Y(5)), GOLD, line=None)        # 동곳

def head_acc_front(c, hs, vol, back):
    f = c.f; Y = c.Y; hat = c.hat
    if hat in ('topknot', 'band', 'mask'):
        topknot(c, 20)
    if hat == 'bun':
        if back:
            bun = f.E(19, Y(17), 28, Y(25))
            hair_paint(c, bun, 23.5, Y(21), 2.5, 3.8, n=10)
            f.part(f.R(15, Y(20), 32, Y(20)), GOLD, line='all')
            f.part(f.E(31, Y(18), 34, Y(22)), GOLD, line='all'); f.dot(32, Y(19), '#fff8d0'); f.dot(33, Y(20), RED)
        else:
            f.part(f.R(12, Y(22), 14, Y(22)), GOLD, line='all')
            f.part(f.R(33, Y(22), 34, Y(22)), GOLD, line='all')
            f.part(f.E(34, Y(20), 37, Y(24)), GOLD, line='all'); f.dot(35, Y(21), '#fff8d0'); f.dot(35, Y(22), RED)
    if hat == 'band':
        bd = f.R(0, Y(11), 47, Y(12)) & (vol | hs)
        f.part(bd, RED, line='all'); f.lines(bd & f.R(0, Y(11), 47, Y(11)), tone(RED, .3))
        if back:
            f.part(f.E(21, Y(10), 26, Y(13)), RED, line='all')
            f.part(f.P([(22, Y(13)), (24, Y(13)), (22, Y(21)), (20, Y(20))]), tone(RED, -.1), line='all')
            f.part(f.P([(24, Y(13)), (26, Y(13)), (28, Y(19)), (26, Y(20))]), tone(RED, -.15), line='all')
    if hat == 'jeolpung':
        if not back: feather(f, (19, Y(8)), (14, Y(-1)), 3); feather(f, (28, Y(8)), (33, Y(-1)), 3)
        cap = f.P([(17, Y(13)), (30, Y(13)), (28, Y(6)), (23.5, Y(2)), (19, Y(6))])
        f.part(cap, '#b8903a', cyl=.6, tex=.6, line='all')
        f.part(f.R(16, Y(11), 31, Y(13)), '#8a6420', line='all')
        f.lines(f.L([(24, Y(3)), (24, Y(10))]) & cap, tone('#b8903a', -.25))
        f.dots([(21, Y(7)), (22, Y(5))], tone('#b8903a', .35))
        if back: feather(f, (19, Y(8)), (14, Y(-1)), 3); feather(f, (28, Y(8)), (33, Y(-1)), 3)
        if not back:
            f.lines(f.L([(16, Y(14)), (17, Y(22))]) | f.L([(31, Y(14)), (30, Y(22))]), '#6a4a1a')
    if hat == 'helmet':
        dome = f.E(14, Y(5), 33, Y(24)) & f.R(0, 0, 47, Y(12))
        g = f.P([(14, Y(12)), (17, Y(12)), (17, Y(22)), (15, Y(22))])
        guards = g | mirror(g)
        if back: guards = f.P([(14, Y(12)), (33, Y(12)), (32, Y(21)), (15, Y(21))])
        f.part(guards, tone(IRON, -.1), line='all')
        for y in (15, 18, 21): f.lines(f.R(0, Y(y), 47, Y(y)) & guards, tone(IRON, -.4))
        for x in range(15, 33, 3): f.lines(f.R(x, Y(12), x, Y(24)) & guards, tone(IRON, -.25))
        f.part(dome, IRON, cyl=.7, line='all')
        for x in (19, 23, 28): f.lines(f.L([(23.5, Y(5)), (x + (x - 23.5) * .3, Y(12))]) & dome, tone(IRON, -.3))
        f.dots([(18, Y(8)), (19, Y(7))], tone(IRON, .45))
        f.part(f.R(14, Y(11), 33, Y(12)), '#a08040', line='all')
        for x in (16, 20, 27, 31): f.dot(x, Y(12), '#f0e0a0')
        f.part(f.R(23, Y(3), 24, Y(5)), GOLD, line='all')
        pl = f.P([(23.5, Y(-1)), (27, Y(1)), (26, Y(3)), (21, Y(3)), (20, Y(1))])
        f.part(pl, RED, line='all'); f.dots([(22, Y(0)), (22, Y(2))], tone(RED, .3))
    if hat == 'mask':
        if not back:
            mk_ = hs & f.R(0, Y(21), 47, Y(27))
            f.part(mk_, '#2c2a34', tex=.5, line='all')
            f.lines(f.R(16, Y(21), 31, Y(21)) & mk_, '#4a4858')
        else:
            f.part(f.R(15, Y(19), 32, Y(20)) & (hs | vol), '#2c2a34', line='all')
            f.part(f.E(22, Y(18), 25, Y(21)), '#2c2a34', line='all')
            f.part(f.P([(22, Y(21)), (24, Y(21)), (23, Y(27)), (21, Y(26))]), '#34323e', line='all')
            f.part(f.P([(24, Y(21)), (25, Y(21)), (27, Y(26)), (25, Y(27))]), '#34323e', line='all')
    if c.beard and not back:
        bc = '#ecebe6'
        bm = f.P([(19, Y(22)), (28, Y(22)), (28, Y(25)), (23.5, Y(32)), (19, Y(25))])
        f.part(bm, bc, line='all')
        f.lines(f.L([(22, Y(25)), (23, Y(29))]) | f.L([(25, Y(25)), (24, Y(29))]), tone(bc, -.2))
        f.fill(f.R(22, Y(23), 25, Y(23)), tone(bc, -.4))

def spear(f, x, top, bot=68):
    pole = f.R(x, top + 9, x + 1, bot)
    f.part(pole, WOOD, line='all')
    hd = f.P([(x + 1, top), (x + 4, top + 5), (x + 1, top + 10), (x - 2, top + 5)])
    f.part(hd, '#c8ccd4', line='all'); f.lines(f.R(x, top + 2, x, top + 8) & hd, '#f4f6ff')
    tas = f.P([(x - 1, top + 10), (x + 3, top + 10), (x + 4, top + 14), (x - 2, top + 14)])
    f.part(tas, RED, line='all'); f.dot(x, top + 12, tone(RED, .3))

def front(c):
    fr = c.fr
    swl = {0: 0, 1: 2, 2: -2}[fr]; swr = 0 if c.hold else -swl
    if c.fem: skirt_front(c, fr)
    else: legs_front(c, fr)
    torso_front(c)
    arm_front(c, swl)
    if c.hold: spear(c.f, 36, c.Y(1))
    arm_front(c, swr, right=True)
    neck_top(c)
    head_front(c)

def neck_top(c):
    f = c.f; tt = c.tt
    m = f.R(21, tt - 3, 26, tt - 1)
    f.part(m, c.skin, line=None, flat=True)
    f.lines(f.R(21, tt - 3, 26, tt - 3) | f.R(26, tt - 3, 26, tt - 1), tone(c.skin, -.22))

def back(c):
    fr = c.fr
    frb = {0: 0, 1: 2, 2: 1}[fr]
    swl = {0: 0, 1: -2, 2: 2}[fr]; swr = -swl
    if c.hold: swl = 0
    if c.fem: skirt_front(c, frb, back=True)
    else: legs_front(c, frb, back=True)
    torso_front(c, back=True)
    if c.L.get('apron'):
        f = c.f; hem = c.hem
        f.lines(f.L([(13, hem - 6), (24, hem - 4), (34, hem - 6)]), '#5a3a22')
    arm_front(c, swr, right=True)
    neck_top(c)
    head_front(c, back=True)
    if c.hold: spear(c.f, 10, c.Y(1))
    arm_front(c, swl)

# ── 측면 (오른쪽 보기) ──
def side_arm(c, hand, rel=0):
    f = c.f; cl, cl2, skin = c.cl, c.cl2, c.skin
    sx, sy = 23.5, c.tt + 3
    hx, hy = hand
    dx, dy = hx - sx, hy - sy; ln = math.hypot(dx, dy); nx, ny = -dy / ln, dx / ln
    w0, w1 = 2.6, 3.0
    sl = f.P([(sx + nx * w0, sy + ny * w0), (sx - nx * w0, sy - ny * w0),
              (hx - nx * w1 - dx * .16, hy - ny * w1 - dy * .16), (hx + nx * w1 - dx * .16, hy + ny * w1 - dy * .16)])
    sl |= f.E(sx - 3, sy - 3, sx + 3, sy + 3)
    cuffl = f.L([(hx - nx * 3 - dx * .2, hy - ny * 3 - dy * .2), (hx + nx * 3 - dx * .2, hy + ny * 3 - dy * .2)], 2) & sl
    hm = f.E(hx - 2, hy - 2, hx + 2, hy + 2)
    f.part(sl, cl, tex=.3, cyl=.7, line='all', rel=rel)
    f.part(cuffl, cl2, line='all', rel=rel)
    f.part(hm, skin, line='all', rel=rel)

def side_leg(c, ax, knee, lift, rel=0, foot_up=False):
    """엉덩이 → 무릎(knee x) → 발목(ax). 무릎 굽힘으로 걸음 표현"""
    f = c.f; pa = c.pa; hy = c.hem - 3; ky = (c.hem + 61) // 2 + 1
    leg = f.L([(23.5, hy + 2), (knee, ky), (ax, 60 + lift)], 7) | f.E(19, hy - 1, 28, hy + 6) | f.E(knee - 3, ky - 3, knee + 3, ky + 3)
    tie = leg & f.R(0, 58 + lift, 47, 59 + lift) & f.R(ax - 5, 0, ax + 5, 99)
    leg &= f.R(0, 0, 47, 60 + lift)
    if foot_up:
        shoe = f.P([(ax - 3, 60 + lift), (ax + 2, 60 + lift), (ax + 4, 65 + lift), (ax + 1, 67 + lift), (ax - 3, 64 + lift)])
    else:
        shoe = f.E(ax - 3, 63 + lift, ax + 5, 70 + lift) & f.R(0, 0, 47, 69 + lift)
    f.part(shoe, SHOE, line='all', rel=rel)
    f.part(leg, pa, cyl=.5, tex=.3, line='all', rel=rel)
    f.part(tie, tone(pa, -.3), line='all', rel=rel)
    if not foot_up: f.dot(ax + 3, 64 + lift, tone(SHOE, .4))

def side(c):
    f = c.f; fr = c.fr; tt, hem, cl, cl2, pa = c.tt, c.hem, c.cl, c.cl2, c.pa
    al = 14 if not c.kid else 11
    near = {0: (24, tt + al + 1), 1: (19, tt + al), 2: (29, tt + al)}[fr]
    far = {0: None, 1: (29, tt + al), 2: (18, tt + al)}[fr]
    if c.hold: near = (29, tt + 9); far = None
    if far: side_arm(c, far, rel=-1)
    if c.fem:
        toes = {0: [(24, 0)], 1: [(18, -1), (29, 0)], 2: [(29, 0), (18, -1)]}[fr]
        for i, (tx, tl) in enumerate(toes):
            m = f.E(tx - 3, 64 + tl, tx + 6, 71 + tl) & f.R(0, 0, 47, 69 + tl)
            f.part(m, SHOE, line='all', rel=-1 if (fr and i == 0) else 0)
        sw = {0: 0, 1: 2, 2: 2}[fr]
        st = tt + 8
        sk = f.P([(18, st), (29, st), (31, 52), (33 + sw, 66), (24, 67), (14 - sw // 2, 66), (16, 52)])
        f.part(sk, pa, cyl=.6, tex=.25, line='all')
        for x in (19, 23, 27): f.lines(f.L([(x, st + 4), (x + (x - 23) * .45 + sw * .5, 66)]) & sk & ~S(~sk, 0, 1), tone(pa, -.2))
        f.lines(sk & S(~sk, 0, 2), tone(pa, -.3))
    else:
        if fr == 0:
            side_leg(c, 22, 23, 0, rel=-1); side_leg(c, 25, 25, 0)
        elif fr == 1:
            side_leg(c, 16, 21, -2, rel=-1, foot_up=True); side_leg(c, 30, 27, 0)
        else:
            side_leg(c, 30, 27, 0, rel=-1); side_leg(c, 16, 21, -2, foot_up=True)
    t = f.P([(19, tt), (28, tt), (30, tt + 3), (31 + (1 if c.fem else 0), hem), (16 - (1 if c.fem else 0), hem), (17, tt + 3)])
    f.part(t, cl, cyl=.6, tex=.4, line='all')
    if not c.fem: f.part(t & f.R(0, hem - 1, 47, hem), cl2, line='br')
    k = f.P([(25, tt), (28, tt), (31, tt + 7), (29, tt + 8)]) & t
    f.part(k, cl2, line='all')
    f.lines(f.L([(27, tt), (30, tt + 6)]) & k & S(k, 1, 0), DONGJEONG)
    if c.L.get('apron'):
        ap = f.P([(27, tt + 7), (31, tt + 7), (33, hem + 9), (28, hem + 9)])
        f.part(ap, '#7a5a3a', tex=.8, line='all')
        f.lines(f.L([(28, tt + 7), (26, tt + 1)]), '#5a3a22')
    if c.fem:
        f.part(f.E(28, tt + 7, 31, tt + 10), c.sash, line='all')
        f.part(f.P([(29, tt + 9), (31, tt + 9), (32, tt + 18), (30, tt + 18)]), c.sash, line='all')
    else:
        by = hem - 6
        belt = (t | (f.R(16, by, 33, by + 1) if c.L.get('apron') else f.none())) & f.R(0, by, 47, by + 1)
        f.part(belt, c.sash, line='all')
        f.part(f.E(28, by - 1, 31, by + 2), c.sash, line='all')
        f.part(f.P([(29, by + 2), (31, by + 2), (32, hem + 3), (30, hem + 3)]), c.sash, line='all')
    if c.hold: spear(f, 30, c.Y(1))
    # 목
    nm = f.R(22, tt - 3, 26, tt)
    f.part(nm, c.skin, line=None, flat=True); f.lines(f.R(22, tt - 3, 26, tt - 3), tone(c.skin, -.22))
    head_side(c)
    side_arm(c, near, rel=1)

def head_side(c):
    f = c.f; Y = c.Y; skin = c.skin; hat = c.hat; fem = c.fem
    hs = f.E(16, Y(10), 31, Y(23)) | f.P([(17, Y(16)), (31, Y(16)), (32, Y(21)), (30, Y(24)), (27, Y(26)), (23, Y(25)), (19, Y(22))])
    vol = f.E(14, Y(8), 31, Y(23))
    sk = ramp6(skin); k = face_kind(c)
    if hat == 'bun':
        bun = f.E(10, Y(16), 17, Y(23))
        hair_paint(c, bun, 13.5, Y(19.5), 2, 3, n=8)
    f.part(hs, skin, line='all')
    f.part(f.R(32, Y(19), 32, Y(21)), skin, line=None)          # 코끝
    f.dot(32, Y(21), sk[1])
    ey = Y(17)
    eye_s(c, 28, ey, -1)
    f.dot(30, Y(23), mix(skin, '#7a2a20', .55))
    if fem:
        E = {x: 24 for x in range(8, 21)}; E.update({21: 22, 22: 17, 23: 14, 24: 15, 25: 14, 26: 13, 27: 14, 28: 13, 29: 12, 30: 11, 31: 10})
    elif k == 'kid':
        E = {x: 24 for x in range(8, 20)}; E.update({20: 21, 21: 17, 22: 15, 23: 14, 24: 15, 25: 14, 26: 14, 27: 15, 28: 14, 29: 14, 30: 13, 31: 12})
    else:
        E = {x: 24 for x in range(8, 20)}; E.update({20: 23, 21: 19, 22: 15, 23: 14, 24: 14, 25: 15, 26: 14, 27: 13, 28: 14, 29: 13, 30: 12, 31: 11})
    hm = (vol | f.R(16, Y(14), 21, Y(23))) & edge_hair(c, E)
    sc = (13.5, Y(19)) if hat == 'bun' else ((21, Y(3)) if not c.kid else (22, Y(6)))
    hair_paint(c, hm, 22.5, Y(17), 7, 8.5, n=14, ys=Y(13), sc=sc)
    if not fem:   # 귀
        f.part(f.E(19, Y(17), 22, Y(21)), skin, line='br', rim=False)
        f.dot(20, Y(19), sk[1])
    bc = brow_col(c) if k != 'elder' else '#d8d4cc'
    if k == 'm':
        f.dot(28, Y(15), bc); f.dot(29, Y(16), bc)
    else:
        f.dot(28, Y(15), bc); f.dot(29, Y(15), bc)
    if hat in ('topknot', 'band', 'mask'):
        topknot(c, 18)
    if hat == 'bun':
        f.part(f.R(8, Y(20), 19, Y(20)) & ~hs, GOLD, line='all')
        f.part(f.E(6, Y(18), 9, Y(22)), GOLD, line='all'); f.dot(7, Y(19), '#fff8d0'); f.dot(7, Y(20), RED)
    if hat == 'band':
        f.part(f.R(0, Y(11), 47, Y(12)) & (vol | hs), RED, line='all')
        f.part(f.E(11, Y(9), 15, Y(13)), RED, line='all')
        f.part(f.P([(12, Y(12)), (14, Y(12)), (10, Y(20)), (8, Y(19))]), tone(RED, -.1), line='all')
        f.part(f.P([(14, Y(12)), (15, Y(12)), (13, Y(19)), (11, Y(19))]), tone(RED, -.2), line='all')
    if hat == 'jeolpung':
        feather(f, (20, Y(8)), (15, Y(-1)), 3); feather(f, (23, Y(8)), (20, Y(-1)), 3)
        cap = f.P([(17, Y(13)), (31, Y(13)), (29, Y(6)), (25, Y(2)), (20, Y(5))])
        f.part(cap, '#b8903a', cyl=.6, tex=.6, line='all')
        f.part(f.R(16, Y(11), 32, Y(13)), '#8a6420', line='all')
        f.dots([(22, Y(6)), (23, Y(4))], tone('#b8903a', .35))
        f.lines(f.L([(23, Y(14)), (23, Y(24))]), '#6a4a1a')
    if hat == 'helmet':
        ng = f.P([(13, Y(12)), (21, Y(12)), (21, Y(18)), (19, Y(24)), (14, Y(24))])
        f.part(ng, tone(IRON, .05), line='all')
        for y in (16, 20): f.lines(f.R(0, Y(y), 47, Y(y)) & ng, tone(IRON, -.4))
        for x in range(15, 21, 3): f.lines(f.R(x, Y(12), x, Y(24)) & ng, tone(IRON, -.25))
        dome = f.E(14, Y(5), 33, Y(24)) & f.R(0, 0, 47, Y(12))
        f.part(dome, IRON, cyl=.7, line='all')
        for x in (18, 23, 28): f.lines(f.L([(23.5, Y(5)), (x, Y(12))]) & dome, tone(IRON, -.3))
        f.dots([(18, Y(8)), (19, Y(7))], tone(IRON, .45))
        f.part(f.R(13, Y(11), 33, Y(12)), '#a08040', line='all')
        for x in (16, 21, 26, 31): f.dot(x, Y(12), '#f0e0a0')
        f.part(f.R(23, Y(3), 24, Y(5)), GOLD, line='all')
        pl = f.P([(22, Y(-1)), (25, Y(0)), (25, Y(3)), (19, Y(4)), (17, Y(1))])
        f.part(pl, RED, line='all'); f.dots([(21, Y(1)), (20, Y(2))], tone(RED, .3))
    if hat == 'mask':
        mk_ = (hs | f.R(32, Y(19), 32, Y(21))) & f.R(24, Y(21), 47, Y(27))
        f.part(mk_, '#2c2a34', tex=.5, line='all')
        f.part(f.R(15, Y(20), 24, Y(21)) & (vol | hs), '#2c2a34', line='all')
        f.part(f.E(12, Y(18), 15, Y(22)), '#2c2a34', line='all')
        f.part(f.P([(12, Y(21)), (14, Y(21)), (12, Y(28)), (10, Y(27))]), '#34323e', line='all')
    if c.beard:
        bc = '#ecebe6'
        bm = f.P([(25, Y(22)), (32, Y(22)), (31, Y(25)), (27, Y(32)), (24, Y(26))])
        f.part(bm, bc, line='all')
        f.lines(f.L([(27, Y(25)), (27, Y(30))]), tone(bc, -.2))
        f.dot(30, Y(23), tone(bc, -.4)); f.dot(31, Y(23), tone(bc, -.4))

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
