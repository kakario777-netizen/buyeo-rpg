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

# ───────────────────────── 사람 ─────────────────────────
SKIN = '#f0c8a0'; SHOE = '#4a3426'; WOOD = '#7a5030'; IRON = '#7c7f88'; GOLD = '#e0b840'; RED = '#c0392b'
EYE = '#2a1818'

def mirror(m): return m[:, ::-1]

def person(d, fr, L):
    """d: 0아래 1왼 2오른 3위, fr: 0서기 1왼발 2오른발"""
    if d == 1:
        c = person(2, fr, L); return c.flip()
    f = Fig(48, 72, seed=hash(json.dumps(L, sort_keys=True)) % 1000 + d * 7)
    skin = L.get('skin', SKIN); hair = L.get('hair', '#2a1c14'); cl = L.get('cloth', '#4a7ab0')
    cl2 = L.get('cloth2', '#e8d8a0'); pa = L.get('pants', '#e8e0d0'); sash = L.get('sash', cl2)
    hat = L.get('hat', 'topknot'); fem = L.get('female', hat == 'bun')
    b = -1 if fr else 0
    if d == 0: front(f, fr, b, L, skin, hair, cl, cl2, pa, sash, hat, fem)
    elif d == 2: side(f, fr, b, L, skin, hair, cl, cl2, pa, sash, hat, fem)
    else: back(f, fr, b, L, skin, hair, cl, cl2, pa, sash, hat, fem)
    return finish(f, (24, 68.5, 11.5, 3.2))

def sh(pts, dx=0, dy=0): return [(x + dx, y + dy) for x, y in pts]

# ── 공통 조각: 머리 장식 (정면/뒷면 공통 좌표, 측면은 별도) ──
def feather(f, base, tip, w=3):
    (x0, y0), (x1, y1) = base, tip
    dx, dy = x1 - x0, y1 - y0; ln = math.hypot(dx, dy); nx, ny = -dy / ln * w / 2, dx / ln * w / 2
    mx_, my_ = x0 + dx * .45, y0 + dy * .45
    m = f.P([(x0, y0), (mx_ + nx, my_ + ny), (x1, y1), (mx_ - nx, my_ - ny)])
    f.part(m, '#f4f2ea', line='all')
    f.lines(f.L([(x0, y0), (x1, y1)]) & m, tone('#f4f2ea', -.3))
    f.dot(x1, y1, '#3a3030')

def legs_front(f, fr, pa, back=False):
    """바지 + 대님 + 신발 (정면/뒷면)"""
    lift = {0: (0, 0), 1: (-2, 0), 2: (0, -2)}[fr]
    pas = tone(pa, -.4)
    for side_, lo in ((0, lift[0]), (1, lift[1])):
        leg = f.P([(14, 50), (24, 50), (24, 57), (23, 62 + lo), (16, 62 + lo), (13, 57)])
        shoe = f.E(15, 62 + lo, 22, 70 + lo) & f.R(0, 63 + lo, 47, 69 + lo)
        tie = f.R(16, 59 + lo, 22, 61 + lo) & leg
        if side_: leg, shoe, tie = mirror(leg), mirror(shoe), mirror(tie)
        f.part(shoe, SHOE, line='all')
        if not back:  # 신발 코 하이라이트
            xs = 17 if not side_ else 29
            f.dots([(xs, 64 + lo), (xs + 1, 64 + lo)], tone(SHOE, .35))
        f.part(leg, pa, cyl=.6, tex=.4, line='all')
        f.part(tie, tone(pa, -.3), line='all')
        # 주름(바지가 대님 위로 불룩)
        x0 = 15 if not side_ else 26
        f.dots([(x0 + 2, 57 + lo), (x0 + 3, 58 + lo), (x0 + 5, 56 + lo), (x0 + 5, 57 + lo)], tone(pa, -.18))
    # 가랑이 갈라짐
    f.lines(f.R(23, 56, 24, 62), pas)

def skirt_front(f, fr, pa, back=False):
    toe = {0: (0, 0), 1: (1, -1), 2: (-1, 1)}[fr]
    # 신발 코
    if not back or True:
        for i, x in enumerate((16, 27)):
            m = f.E(x, 64 + (1 - toe[i]) , x + 5, 71) & f.R(0, 0, 47, 69)
            f.part(m, SHOE, line='all')
    sw = {0: 0, 1: -1, 2: 1}[fr]
    sk = f.P([(15, 46), (33, 46), (36, 58), (38 + sw, 67), (24, 68), (10 + sw, 67), (12, 58)])
    f.part(sk, pa, cyl=.7, tex=.3, line='all')
    # 주름(치마 주름 선)
    for x in (16, 20, 24, 28, 32):
        xx = x + (x - 24) * .25
        f.lines(f.L([(x, 50), (xx + sw * .5, 66)]) & sk & ~S(~sk, 0, 1), tone(pa, -.2))
    f.lines(f.R(0, 66, 47, 67) & sk & S(~sk, 0, 1), tone(pa, -.35))
    # 밑단 선(테두리)

def torso_front(f, b, cl, cl2, sash, back=False, fem=False, apron=False):
    hem = 49 if fem else 52
    t = f.P(sh([(16, 31), (31, 31), (34, 35), (35, hem), (12, hem), (13, 35)], 0, b))
    f.part(t, cl, cyl=.5, tex=.5, line='all')
    # 밑단 선(撰) — 고구려 옷의 테두리 장식
    f.part(t & f.R(0, hem - 2 + b, 47, hem + b), cl2, line='br')
    if not back:
        # 깃: 왼쪽 위에서 오른쪽 아래로 여민 깃 (V)
        k2 = f.P(sh([(25, 31), (29, 31), (28, 36), (25, 36)], 0, b)) & t
        f.part(k2, cl2, line='all')
        k1 = f.P(sh([(18, 31), (22, 31), (32, 43), (28, 44)], 0, b)) & t
        f.part(k1, cl2, line='all')
        f.dot(23, 31 + b, tone(cl, -.5)); f.dot(24, 31 + b, tone(cl, -.5))
    else:
        k = f.P(sh([(17, 31), (30, 31), (29, 34), (18, 34)], 0, b)) & t
        f.part(k, cl2, line='all')
        f.lines(f.R(23, 35 + b, 23, hem - 3 + b), tone(cl, -.3))  # 등솔기
    # 옷 주름
    fc = tone(cl, -.25)
    f.dots(sh([(15, 38), (16, 39), (16, 40), (33, 37), (32, 38), (32, 39), (19, 47), (20, 48)], 0, b), fc)
    if apron and not back:
        ap = f.P(sh([(17, 37), (30, 37), (31, 60 - b), (16, 60 - b)], 0, b))
        f.part(ap, '#7a5a3a', tex=.8, line='all')
        f.lines(f.L(sh([(18, 37), (20, 31)], 0, b)), '#5a3a22'); f.lines(f.L(sh([(29, 37), (27, 31)], 0, b)), '#5a3a22')
        f.dots(sh([(20, 50), (21, 52), (26, 49), (27, 51)], 0, b), tone('#7a5a3a', -.3))
    # 허리띠
    belt = t & f.R(0, 43 + b, 47, 45 + b)
    if apron: belt = belt | (f.R(13, 43 + b, 35, 45 + b))
    f.part(belt, sash, line='all')
    if not back:
        knot = f.E(26, 41 + b, 31, 46 + b)
        f.part(knot, sash, line='all')
        e1 = f.P(sh([(27, 46), (29, 46), (28, 54), (26, 54)], 0, b)); e2 = f.P(sh([(29, 46), (31, 46), (32, 53), (30, 53)], 0, b))
        f.part(e1, sash, line='all'); f.part(e2, tone(sash, -.1), line='all')
    else:
        f.lines(f.R(13, 44 + b, 35, 44 + b), tone(sash, -.15))

def arm_front(f, b, cl, cl2, skin, sw, right=False, hold=False):
    """정면 팔 (왼쪽 기준, right=True면 좌우반전). sw: -1 뒤로, 1 앞으로"""
    dy = sw * 2
    sl = f.P(sh([(14, 32), (17, 34), (17, 46 + dy), (10, 47 + dy), (9, 39), (11, 34)], 0, b))
    cuff = sl & f.R(0, 45 + dy + b, 47, 48 + dy + b)
    hand = f.E(10, 46 + dy + b, 15, 51 + dy + b)
    if right: sl, cuff, hand = mirror(sl), mirror(cuff), mirror(hand)
    f.part(sl, cl, cyl=.5, tex=.4, line='all')
    f.part(cuff, cl2, line='all')
    f.part(hand, skin, line='all')
    # 소매 주름
    x = 11 if not right else 36
    f.dots(sh([(x, 40 + dy), (x + (1 if not right else -1), 41 + dy)], 0, b), tone(cl, -.25))

def head_front(f, b, skin, hair, hat, fem, beard, back=False):
    hs = f.E(12, 8 + b, 35, 31 + b)
    hr = ramp6(hair)
    if hat == 'bun' and back:
        pass
    # 귀
    if not (fem and back):
        for m in (f.E(9, 19 + b, 14, 25 + b), mirror(f.E(9, 19 + b, 14, 25 + b))):
            f.part(m, skin, line='all')
    f.part(hs, skin, line='all')
    if not back:
        # 얼굴
        sk = ramp6(skin)
        for ex in (17, 29):
            f.fill(f.R(ex, 21 + b, ex + 1, 23 + b), EYE); f.dot(ex, 21 + b, '#f8f0e8')
            f.dot(ex + (1 if ex > 24 else 0), 23 + b, '#5a3a3a')
        if fem:
            f.dot(16, 21 + b, EYE); f.dot(31, 21 + b, EYE)
        for bx in (16, 30):
            f.dot(bx, 25 + b, mix(skin, '#e86a6a', .45)); f.dot(bx + 1, 25 + b, mix(skin, '#e86a6a', .3))
        f.dot(23, 25 + b, sk[2]); f.dot(24, 24 + b, sk[4])
        f.dot(23, 28 + b, mix(skin, '#a03030', .5 if fem else .35)); f.dot(24, 28 + b, mix(skin, '#a03030', .5 if fem else .35))
        # 눈썹
        bc = tone(hair, .1) if hair.lower() in ('#ddd', '#eee') else tone(hair, 0)
        f.fill(f.R(16, 19 + b, 19, 19 + b), bc); f.fill(f.R(28, 19 + b, 31, 19 + b), bc)
        f.dot(16, 20 + b, bc); f.dot(31, 20 + b, bc)
    # 머리카락
    vol = f.E(11, 7 + b, 36, 30 + b)
    if back:
        hm = vol & ~f.R(0, 29 + b, 47, 40)
        hm |= f.E(13, 20 + b, 34, 31 + b) & ~f.R(0, 30 + b, 47, 99)
        f.part(hm, hair, line='all')
        cx, cy = (24, 4 + b) if hat != 'bun' else (24, 23 + b)
        f.strands(hm, hr, cx, cy, n=18, sheen=(10, 12) if hat != 'bun' else (11, 13))
        # 목덜미 잔머리
        f.dots([(18, 29 + b), (21, 30 + b), (26, 30 + b), (29, 29 + b)], hr[2])
    else:
        face = f.E(14, 15 + b, 33, 40 + b) if not fem else (f.E(14, 14 + b, 33, 40 + b))
        hm = vol & ~face
        if fem:
            hm |= f.E(10, 13 + b, 16, 29 + b) | mirror(f.E(10, 13 + b, 16, 29 + b))  # 옆머리 볼륨
            hm &= ~f.R(0, 29 + b, 47, 99)
        else:
            hm &= ~f.R(0, 25 + b, 47, 99)
        f.part(hm, hair, line='all')
        if fem:
            f.strands(hm, hr, 24, 2 + b, n=20, sheen=(10, 12))
            f.lines(f.R(23, 7 + b, 23, 14 + b), hr[0])  # 가르마
        else:
            f.strands(hm, hr, 24, 3 + b, n=18, sheen=(9, 11))
    # ── 모자/머리 장식 ──
    if hat in ('topknot', 'band', 'mask'):
        k = f.E(19, 1 + b, 28, 10 + b)
        f.part(k, hair, line='all'); f.strands(k, hr, 21, 0 + b, n=10)
        f.part(f.R(19, 8 + b, 28, 9 + b) & k, tone(hair, -.35) if hat != 'band' else RED, line='all')
        f.dot(21, 3 + b, hr[5]); f.dot(22, 2 + b, hr[5])
        # 동곳(상투 비녀)
        f.part(f.R(26, 4 + b, 30, 5 + b), GOLD, line=None)
    if hat == 'bun':
        if back:
            bun = f.E(18, 18 + b, 29, 28 + b)
            f.part(bun, hair, line='all'); f.strands(bun, hr, 23.5, 23 + b, n=10, sheen=(3, 4))
            f.part(f.R(12, 22 + b, 35, 23 + b), GOLD, line='all')
            f.part(f.E(34, 20 + b, 38, 25 + b), GOLD, line='all'); f.dot(35, 21 + b, '#fff8d0'); f.dot(36, 22 + b, RED)
        else:
            # 비녀 양 끝
            f.part(f.R(7, 23 + b, 11, 24 + b), GOLD, line='all')
            f.part(f.R(36, 23 + b, 39, 24 + b), GOLD, line='all')
            f.part(f.E(38, 21 + b, 42, 26 + b), GOLD, line='all'); f.dot(39, 22 + b, '#fff8d0'); f.dot(40, 23 + b, RED)
    if hat == 'band':
        bd = f.R(0, 14 + b, 47, 16 + b) & (vol | hs)
        f.part(bd, RED, line='all')
        if back:
            f.part(f.E(21, 13 + b, 26, 17 + b), RED, line='all')
            f.part(f.P(sh([(22, 17), (24, 17), (22, 27), (20, 26)], 0, b)), tone(RED, -.1), line='all')
            f.part(f.P(sh([(24, 17), (26, 17), (28, 25), (26, 26)], 0, b)), tone(RED, -.15), line='all')
    if hat == 'jeolpung':
        cap = f.P(sh([(15, 15), (33, 15), (29, 6), (24, 1), (19, 6)], 0, b))
        if not back: feather(f, (19, 12 + b), (13, 0 + b), 4); feather(f, (28, 12 + b), (34, 0 + b), 4)
        f.part(cap, '#b8903a', cyl=.6, tex=.6, line='all')
        f.part(f.R(14, 13 + b, 33, 15 + b), '#8a6420', line='all')
        f.lines(f.L(sh([(24, 2), (24, 12)], 0, b)) & cap, tone('#b8903a', -.25))
        f.dots(sh([(21, 6), (20, 8), (22, 4)], 0, b), tone('#b8903a', .3))
        if back: feather(f, (19, 12 + b), (13, 0 + b), 4); feather(f, (28, 12 + b), (34, 0 + b), 4)
        if not back:  # 턱끈
            f.lines(f.L(sh([(13, 17), (16, 29)], 0, b)) | f.L(sh([(34, 17), (31, 29)], 0, b)), '#6a4a1a')
    if hat == 'helmet':
        dome = f.E(11, 5 + b, 36, 28 + b) & f.R(0, 0, 47, 15 + b)
        guards = f.P(sh([(11, 14), (16, 14), (16, 27), (12, 27)], 0, b)) | mirror(f.P(sh([(11, 14), (16, 14), (16, 27), (12, 27)], 0, b)))
        if back: guards = f.P(sh([(11, 14), (36, 14), (35, 29), (12, 29)], 0, b))
        f.part(guards, tone(IRON, -.1), line='all')
        for y in (19, 23, 27): f.lines(f.R(0, y + b, 47, y + b) & guards, tone(IRON, -.4))
        for x in range(12, 36, 3): f.lines(f.R(x, 14 + b, x, 29 + b) & guards, tone(IRON, -.25))
        f.part(dome, IRON, cyl=.7, line='all')
        for x in (17, 21, 26, 30): f.lines(f.L(sh([(24, 5), (x + (x - 24) * .3, 15)], 0, b)) & dome, tone(IRON, -.3))
        f.part(f.R(10, 14 + b, 37, 16 + b), '#a08040', line='all')
        for x in (13, 18, 24, 29, 34): f.dot(x, 15 + b, '#f0e0a0')
        f.part(f.R(23, 2 + b, 24, 5 + b), GOLD, line='all')
        pl = f.P(sh([(23.5, 0), (28, 2), (27, 5), (20, 5), (19, 2)], 0, b))
        f.part(pl, RED, line='all'); f.dots(sh([(22, 1), (21, 3), (25, 2)], 0, b), tone(RED, .3))
    if hat == 'mask':
        if not back:
            mk_ = hs & f.R(0, 24 + b, 47, 31 + b)
            f.part(mk_, '#2c2a34', tex=.5, line='all')
            f.lines(f.L(sh([(14, 24), (33, 24)], 0, b)) & mk_, '#4a4858')
            f.dots(sh([(20, 28), (21, 29), (27, 27), (26, 29)], 0, b), '#1c1a24')
        else:
            f.part(f.R(12, 24 + b, 35, 26 + b) & (hs | vol), '#2c2a34', line='all')
            f.part(f.E(21, 23 + b, 26, 28 + b), '#2c2a34', line='all')
            f.part(f.P(sh([(22, 27), (24, 27), (23, 34), (20, 33)], 0, b)), '#34323e', line='all')
            f.part(f.P(sh([(24, 27), (26, 27), (28, 33), (25, 34)], 0, b)), '#34323e', line='all')
    if beard and not back:
        bm = f.P(sh([(16, 26), (31, 26), (30, 31), (24, 41), (17, 31)], 0, b))
        bc = '#ecebe6'
        f.part(bm, bc, line='all')
        f.lines(f.L(sh([(20, 30), (22, 37)], 0, b)) | f.L(sh([(27, 30), (25, 37)], 0, b)) | f.L(sh([(24, 30), (24, 38)], 0, b)), tone(bc, -.2))
        f.fill(f.R(22, 28 + b, 25, 28 + b), tone(bc, -.35))  # 입
        f.dots(sh([(18, 27), (29, 27)], 0, b), tone(bc, .3))

def spear(f, x, b, top=0):
    pole = f.R(x, 9 + top + b, x + 1, 67 + b)
    f.part(pole, WOOD, line='all')
    hd = f.P(sh([(x + 1, top), (x + 4, top + 5), (x + 1, top + 10), (x - 2, top + 5)], 0, b))
    f.part(hd, '#c8ccd4', line='all'); f.lines(f.R(x, top + 2 + b, x, top + 8 + b) & hd, '#f4f6ff')
    tas = f.P(sh([(x - 1, top + 10), (x + 3, top + 10), (x + 4, top + 15), (x - 2, top + 15)], 0, b))
    f.part(tas, RED, line='all'); f.dot(x, top + 12 + b, tone(RED, .3))

def front(f, fr, b, L, skin, hair, cl, cl2, pa, sash, hat, fem):
    hold = L.get('spear')
    swl = {0: 0, 1: -1, 2: 1}[fr]; swr = 0 if hold else -swl
    if fem: skirt_front(f, fr, pa)
    else: legs_front(f, fr, pa)
    torso_front(f, b, cl, cl2, sash, fem=fem, apron=L.get('apron'))
    arm_front(f, b, cl, cl2, skin, swl)
    if hold: spear(f, 37, b)
    arm_front(f, b, cl, cl2, skin, swr, right=True)
    head_front(f, b, skin, hair, hat, fem, L.get('beard'))

def back(f, fr, b, L, skin, hair, cl, cl2, pa, sash, hat, fem):
    hold = L.get('spear')
    # 뒤에서 보면 왼발=화면 오른쪽
    frb = {0: 0, 1: 2, 2: 1}[fr]
    swl = {0: 0, 1: 1, 2: -1}[fr]; swr = -swl
    if hold: swl = 0
    if fem: skirt_front(f, frb, pa, back=True)
    else: legs_front(f, frb, pa, back=True)
    torso_front(f, b, cl, cl2, sash, back=True, fem=fem)
    if L.get('apron'):
        f.lines(f.L(sh([(14, 44), (24, 47), (34, 44)], 0, b)), '#5a3a22')
        f.part(f.E(22, 44 + b, 26, 48 + b), '#7a5a3a', line='all')
    arm_front(f, b, cl, cl2, skin, swr, right=True)
    head_front(f, b, skin, hair, hat, fem, False, back=True)
    if hold: spear(f, 9, b)
    arm_front(f, b, cl, cl2, skin, swl)

# ── 측면 (오른쪽 보기) ──
def side_arm(f, b, cl, cl2, skin, hand, rel=0):
    sx, sy = 24, 33 + b
    hx, hy = hand[0], hand[1] + b
    dx, dy = hx - sx, hy - sy; ln = math.hypot(dx, dy); nx, ny = -dy / ln, dx / ln
    w0, w1 = 3.5, 3.6
    sl = f.P([(sx + nx * w0 - dx * .08, sy + ny * w0 - 2), (sx - nx * w0, sy - ny * w0 - 2),
              (hx - nx * w1 - dx * .12, hy - ny * w1 - dy * .12), (hx + nx * w1 - dx * .12, hy + ny * w1 - dy * .12)])
    sl |= f.E(sx - 4, sy - 3, sx + 4, sy + 4)
    cuffl = f.L([(hx - nx * 4 - dx * .16, hy - ny * 4 - dy * .16), (hx + nx * 4 - dx * .16, hy + ny * 4 - dy * .16)], 3) & sl
    hm = f.E(hx - 2.5, hy - 2, hx + 2.5, hy + 3)
    f.part(sl, cl, tex=.4, cyl=.7, line='all', rel=rel)
    f.part(cuffl, cl2, line='all', rel=rel)
    f.part(hm, skin, line='all', rel=rel)
    f.dots([(int(sx + dx * .5) - 1, int(sy + dy * .5))], tone(cl, -.3))

def side_leg(f, ax, lift, pa, rel=0, foot_up=False):
    leg = f.P([(18, 49), (30, 49), (31, 55), (ax + 4, 62 + lift), (ax - 3, 62 + lift), (17, 55)])
    tie = leg & f.R(0, 59 + lift, 47, 61 + lift)
    if foot_up:
        shoe = f.P([(ax - 4, 62 + lift), (ax + 3, 62 + lift), (ax + 5, 67 + lift), (ax - 2, 68 + lift), (ax - 4, 66 + lift)])
    else:
        shoe = f.E(ax - 4, 62 + lift, ax + 7, 70 + lift) & f.R(0, 0, 47, 69 + lift)
    f.part(shoe, SHOE, line='all', rel=rel)
    f.part(leg, pa, cyl=.5, tex=.4, line='all', rel=rel)
    f.part(tie, tone(pa, -.3), line='all', rel=rel)
    f.dot(ax + 5, 64 + lift, tone(SHOE, .35))

def side(f, fr, b, L, skin, hair, cl, cl2, pa, sash, hat, fem):
    hold = L.get('spear'); hem = 49 if fem else 52
    near = {0: (25, 0), 1: (31, -2), 2: (17, -2)}[fr]   # 가까운 손 위치
    far = {0: None, 1: (17, 46), 2: (31, 46)}[fr]
    if hold: near = (33, 45)
    if hold: spear_x = 33
    # 뒤쪽 팔 (먼 팔)
    if far: side_arm(f, b, cl, cl2, skin, far, rel=-1)
    # 다리
    if fem:
        toes = {0: [(27, 0)], 1: [(30, 0), (18, -1)], 2: [(19, -1), (29, 0)]}[fr]
        for i, (tx, tl) in enumerate(toes):
            m = f.E(tx - 4, 63 + tl, tx + 6, 71 + tl) & f.R(0, 0, 47, 69 + tl)
            f.part(m, SHOE, line='all', rel=-1 if i else 0)
        sw = {0: 0, 1: 2, 2: -1}[fr]
        sk = f.P([(17, 46), (31, 46), (34, 57), (35 + sw, 67), (24, 68), (13 + sw // 2, 67), (15, 57)])
        f.part(sk, pa, cyl=.6, tex=.3, line='all')
        for x in (17, 21, 25, 29): f.lines(f.L([(x, 50), (x + (x - 23) * .3 + sw * .5, 66)]) & sk & ~S(~sk, 0, 1), tone(pa, -.2))
    else:
        if fr == 0: side_leg(f, 23, 0, pa)
        elif fr == 1:
            side_leg(f, 17, -1, pa, rel=-1, foot_up=True); side_leg(f, 28, 0, pa)
        else:
            side_leg(f, 28, 0, pa, rel=-1); side_leg(f, 17, -1, pa, foot_up=True)
    # 몸통
    t = f.P(sh([(19, 31), (29, 31), (32, 35), (33, hem), (15, hem), (16, 35)], 0, b))
    f.part(t, cl, cyl=.6, tex=.5, line='all')
    f.part(t & f.R(0, hem - 2 + b, 47, hem + b), cl2, line='br')
    k = f.P(sh([(26, 31), (30, 31), (33, 42), (30, 43)], 0, b)) & t
    f.part(k, cl2, line='all')
    f.dots(sh([(18, 38), (18, 39), (19, 47), (20, 48), (30, 46)], 0, b), tone(cl, -.25))
    if L.get('apron'):
        ap = f.P(sh([(28, 37), (33, 37), (35, 60 - b), (29, 60 - b)], 0, b))
        f.part(ap, '#7a5a3a', tex=.8, line='all')
        f.lines(f.L(sh([(29, 37), (27, 31)], 0, b)), '#5a3a22')
    belt = (t | f.R(15, 43 + b, 34, 45 + b) & f.R(0, 0, 33 if not L.get('apron') else 35, 99)) & f.R(0, 43 + b, 47, 45 + b)
    f.part(belt, sash, line='all')
    f.part(f.E(30, 41 + b, 34, 46 + b), sash, line='all')
    f.part(f.P(sh([(31, 46), (33, 46), (34, 54), (32, 54)], 0, b)), sash, line='all')
    if hold: spear(f, spear_x, b)
    # 머리
    head_side(f, b, skin, hair, hat, fem, L.get('beard'))
    # 가까운 팔
    side_arm(f, b, cl, cl2, skin, (near[0], 48 + near[1]) if not hold else near, rel=1)

def head_side(f, b, skin, hair, hat, fem, beard):
    hs = f.E(12, 8 + b, 35, 31 + b)
    hr = ramp6(hair); sk = ramp6(skin)
    if hat == 'bun':
        bun = f.E(6, 18 + b, 17, 29 + b)
        f.part(bun, hair, line='all'); f.strands(bun, hr, 11.5, 23.5 + b, n=10, sheen=(3, 4.5))
    f.part(hs, skin, line='all')
    f.dot(36, 24 + b, sk[3]); f.dot(36, 25 + b, sk[2])  # 코
    # 눈
    f.fill(f.R(30, 21 + b, 31, 23 + b), EYE); f.dot(30, 21 + b, '#f8f0e8'); f.dot(31, 23 + b, '#5a3a3a')
    if fem: f.dot(29, 21 + b, EYE)
    f.dot(31, 25 + b, mix(skin, '#e86a6a', .45)); f.dot(32, 25 + b, mix(skin, '#e86a6a', .3))
    f.dot(33, 28 + b, mix(skin, '#a03030', .45)); f.dot(34, 28 + b, mix(skin, '#a03030', .3))
    f.fill(f.R(29, 19 + b, 32, 19 + b), tone(hair, 0))
    vol = f.E(11, 7 + b, 36, 30 + b)
    face = f.E(21, 14 + b, 42, 40 + b)
    hm = vol & ~face
    if fem: hm |= f.E(18, 12 + b, 25, 27 + b) & ~f.R(0, 27 + b, 47, 99)
    hm &= ~f.R(0, 30 + b, 47, 99)
    f.part(hm, hair, line='all')
    f.strands(hm, hr, 22 if hat != 'bun' else 12, 3 + b if hat != 'bun' else 23 + b, n=16, sheen=(9, 11) if hat != 'bun' else (10, 12))
    if not fem:
        ear = f.E(20, 19 + b, 24, 24 + b)
        f.part(ear, skin, line='all'); f.dot(22, 21 + b, sk[1])
    if hat in ('topknot', 'band', 'mask'):
        k = f.E(17, 1 + b, 26, 10 + b)
        f.part(k, hair, line='all'); f.strands(k, hr, 19, 0 + b, n=10)
        f.part(f.R(17, 8 + b, 26, 9 + b) & k, tone(hair, -.35) if hat != 'band' else RED, line='all')
        f.dot(19, 3 + b, hr[5]); f.dot(20, 2 + b, hr[5])
        f.part(f.R(24, 4 + b, 28, 5 + b), GOLD, line=None)
    if hat == 'bun':
        f.part(f.E(9, 21 + b, 13, 25 + b), GOLD, line='all'); f.dot(10, 22 + b, '#fff8d0'); f.dot(11, 23 + b, RED)
    if hat == 'band':
        f.part(f.R(0, 14 + b, 47, 16 + b) & (vol | hs), RED, line='all')
        f.part(f.E(8, 12 + b, 13, 18 + b), RED, line='all')
        f.part(f.P(sh([(9, 17), (11, 17), (6, 27), (4, 26)], 0, b)), tone(RED, -.1), line='all')
        f.part(f.P(sh([(11, 17), (13, 17), (10, 26), (8, 26)], 0, b)), tone(RED, -.2), line='all')
    if hat == 'jeolpung':
        feather(f, (19, 12 + b), (12, 0 + b), 4); feather(f, (23, 12 + b), (19, 0 + b), 4)
        cap = f.P(sh([(15, 15), (34, 15), (31, 6), (26, 1), (20, 5)], 0, b))
        f.part(cap, '#b8903a', cyl=.6, tex=.6, line='all')
        f.part(f.R(14, 13 + b, 34, 15 + b), '#8a6420', line='all')
        f.dots(sh([(22, 5), (21, 7), (23, 4)], 0, b), tone('#b8903a', .3))
        f.lines(f.L(sh([(29, 17), (31, 29)], 0, b)), '#6a4a1a')
    if hat == 'helmet':
        ng = f.P(sh([(10, 14), (24, 14), (24, 22), (21, 29), (11, 30)], 0, b))
        f.part(ng, tone(IRON, .05), line='all')
        for y in (19, 24): f.lines(f.R(0, y + b, 47, y + b) & ng, tone(IRON, -.4))
        for x in range(12, 24, 3): f.lines(f.R(x, 14 + b, x, 30 + b) & ng, tone(IRON, -.25))
        dome = f.E(11, 5 + b, 36, 28 + b) & f.R(0, 0, 47, 15 + b)
        f.part(dome, IRON, cyl=.7, line='all')
        for x in (16, 21, 27, 32): f.lines(f.L(sh([(24, 5), (x, 15)], 0, b)) & dome, tone(IRON, -.3))
        f.part(f.R(10, 14 + b, 37, 16 + b) & ~f.R(37, 16 + b, 37, 16 + b), '#a08040', line='all')
        for x in (13, 19, 25, 31): f.dot(x, 15 + b, '#f0e0a0')
        f.part(f.R(23, 2 + b, 24, 5 + b), GOLD, line='all')
        pl = f.P(sh([(22, 0), (26, 1), (25, 5), (17, 6), (15, 3)], 0, b))
        f.part(pl, RED, line='all'); f.dots(sh([(20, 2), (18, 4)], 0, b), tone(RED, .3))
    if hat == 'mask':
        mk_ = (hs | f.R(36, 24 + b, 37, 29 + b)) & f.R(25, 24 + b, 47, 31 + b) & (hs | f.R(36, 24 + b, 37, 29 + b))
        f.part(mk_, '#2c2a34', tex=.5, line='all')
        f.part(f.R(12, 24 + b, 25, 26 + b) & (vol | hs), '#2c2a34', line='all')
        f.part(f.E(9, 22 + b, 14, 27 + b), '#2c2a34', line='all')
        f.part(f.P(sh([(9, 26), (12, 26), (8, 33), (6, 32)], 0, b)), '#34323e', line='all')
    if beard:
        bc = '#ecebe6'
        bm = f.P(sh([(27, 26), (36, 26), (35, 31), (31, 41), (26, 32)], 0, b))
        f.part(bm, bc, line='all')
        f.lines(f.L(sh([(30, 30), (31, 38)], 0, b)) | f.L(sh([(33, 30), (32, 36)], 0, b)), tone(bc, -.2))
        f.dot(35, 28 + b, tone(bc, -.35))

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
        for k, v in looks.items(): out.append(char_sheet(v, 'npc_' + k))
    if which in ('all', 'mon'):
        for k, fn in MONS.items(): out.append(save_sheet([fn(0), fn(1)], 'mon/%s.png' % k))
    print('\n'.join(os.path.relpath(p) for p in out))
