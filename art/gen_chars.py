"""부여전기 캐릭터·몬스터 스프라이트 생성 (48×72 캐릭터, 몬스터 2프레임)

실행: python3 art/gen_chars.py   (저장소 루트에서)
출력: godot/img/chr/*.png, godot/img/mon/*.png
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
    if hat in ('topknot', 'mask'):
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
    if hat == 'band':   # 갓 (검은 챙 넓은 모자 + 붉은 띠)
        crown = f.P([(18, Y(11)), (29, Y(11)), (28.5, Y(3)), (18.5, Y(3))])
        f.part(crown, GAT, line='all')
        f.part(f.R(18, Y(8), 29, Y(9)), RED, line='all')
        brim = f.E(6, Y(9), 41, Y(15))
        f.part(brim, GAT, line='all')
        f.lines(f.R(8, Y(11), 39, Y(11)) & brim, tone(GAT, .35))
        if not back: f.lines(f.L([(16, Y(14)), (18, Y(23))]) | f.L([(31, Y(14)), (29, Y(23))]), '#3a3034')   # 갓끈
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
    if hat in ('topknot', 'mask'):
        topknot(c, 18)
    if hat == 'bun':
        f.part(f.R(8, Y(20), 19, Y(20)) & ~hs, GOLD, line='all')
        f.part(f.E(6, Y(18), 9, Y(22)), GOLD, line='all'); f.dot(7, Y(19), '#fff8d0'); f.dot(7, Y(20), RED)
    if hat == 'band':
        crown = f.P([(18, Y(11)), (29, Y(11)), (28.5, Y(3)), (18.5, Y(3))])
        f.part(crown, GAT, line='all')
        f.part(f.R(18, Y(8), 29, Y(9)), RED, line='all')
        brim = f.E(10, Y(10), 37, Y(14))
        f.part(brim, GAT, line='all')
        f.lines(f.R(12, Y(12), 35, Y(12)) & brim, tone(GAT, .35))
        f.lines(f.L([(27, Y(14)), (27, Y(23))]), '#3a3034')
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

GAT = '#1e1a1e'
SWORD_D = '#2a2228'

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
    c.robe = (not c.fem) and (not c.kid) and bool(c.beard or c.hat in ('band', 'jeolpung'))   # 무릎까지 오는 포
    c.knife = c.hat == 'mask'                     # 복면: 짧은 칼을 손에
    c.hipsword = bool(L.get('hipsword'))          # 허리에 찬 칼집
    # 몸 흔들림: 앞/뒤는 발 드는 프레임에 1px 위로, 옆은 다리 벌린 프레임에 1px 아래로
    c.b = (-1 if fr else 0) if d != 2 else (1 if fr else 0)
    c.oy = 8 if c.kid else 0
    c.Y = lambda v: v + c.oy + c.b + 3            # 머리 좌표 (머리카락 위 ≈ y11)
    c.tt = 31 + c.oy + c.b                        # 어깨선
    if c.kid: c.hem = c.tt + 15
    elif c.fem: c.hem = c.tt + 11
    elif c.robe: c.hem = c.tt + 30                # 무릎
    else: c.hem = c.tt + 18                       # 허벅지 중간
    if d == 0: front(c)
    elif d == 2: side(c)
    else: back(c)
    return finish(f, (24, 68.5, 11, 2.8), ocol='#24160f')

# ── 다리/치마 (정면·뒷면) ──
def legs_front(c, fr, back=False):
    f = c.f; pa = c.pa; top = min(c.hem, c.tt + 18) - 3
    lift = {0: (0, 0), 1: (-3, 0), 2: (0, -3)}[fr]
    for side_, lo in ((0, lift[0]), (1, lift[1])):
        kn = 1 if lo else 0
        leg = f.P([(14, top), (24, top), (24, top + 4), (22.5, top + 6), (22 - kn, 61 + lo), (15 + kn, 61 + lo), (14, top + 6)])
        shoe = f.E(13 + kn, 62 + lo, 22, 72 + lo) & f.R(0, 62 + lo, 47, 69 + lo)
        tie = f.R(14, 59 + lo, 23, 60 + lo) & leg
        if side_: leg, shoe, tie = mirror(leg), mirror(shoe), mirror(tie)
        f.part(shoe, SHOE, line='all')
        f.part(leg, pa, cyl=.4, line='all')
        f.part(tie, tone(pa, -.3), line='all')
        x0 = 17 if not side_ else 28
        f.dots([(x0, top + 7), (x0 + 1, top + 8), (x0 + 1, 56 + lo)], tone(pa, -.2))   # 주름

def skirt_front(c, fr, back=False):
    f = c.f; pa = c.pa
    up = {0: (0, 0), 1: (2, 0), 2: (0, 2)}[fr]
    for i, x in enumerate((15, 25)):
        m = f.E(x, 63 - up[i], x + 8, 72 - up[i]) & f.R(0, 0, 47, 69 - up[i])
        f.part(m, SHOE, line='all')
    sw = {0: 0, 1: -1, 2: 1}[fr]
    st = c.tt + 9
    sk = f.P([(15, st), (32, st), (34, 52), (36 + sw, 66), (31, 67), (16, 67), (11 + sw, 66), (13, 52)])
    f.part(sk, pa, cyl=.5, line='all')
    for x in (18, 22, 26, 30):
        xx = x + (x - 23.5) * .45 + sw * .5
        f.lines(f.L([(x, st + 5), (xx, 65)]) & sk & ~S(~sk, 0, 1), tone(pa, -.2))

# ── 몸통/팔 (정면·뒷면) ──
def torso_front(c, back=False):
    f = c.f; tt, hem, cl, cl2 = c.tt, c.hem, c.cl, c.cl2
    fl = 1 if c.robe else 0
    t = f.P([(16, tt), (31, tt), (33, tt + 2), (33 + fl, hem), (14 - fl, hem), (14, tt + 2)])
    f.part(t, cl, cyl=.35, line='all')
    if not c.fem:
        f.part(t & f.R(0, hem - 1, 47, hem), cl2, line='br')         # 밑단 선
    if not back:
        nk = f.P([(20, tt), (27, tt), (23.5, tt + 5)])
        f.part(nk & t, c.skin, line='all', flat=True)
        k2 = f.P([(26, tt), (29, tt), (28, tt + 4), (26, tt + 4)]) & t
        f.part(k2, cl2, line='all')
        k1 = f.P([(18, tt), (21, tt), (30, tt + 9), (28, tt + 11)]) & t
        f.part(k1, cl2, line='all')
        f.lines(f.L([(20, tt), (29, tt + 9)]) & k1 & S(k1, 0, 1), DONGJEONG)
        if c.robe:   # 포 앞자락
            f.lines(f.L([(28, tt + 13), (27, hem - 1)]) & t, tone(cl, -.45))
            f.part(f.L([(29, tt + 13), (28, hem - 1)], 1) & t, cl2, line=None, flat=True)
    else:
        f.part(f.R(18, tt, 29, tt + 1) & t, cl2, line='all')
        f.lines(f.R(23, tt + 2, 23, hem - 2), tone(cl, -.3))
    fc = tone(cl, -.28)   # 옷 주름
    f.dots([(17, tt + 6), (17, tt + 7), (18, tt + 8), (30, tt + 6), (30, tt + 7), (20, hem - 4), (21, hem - 3), (26, hem - 4)], fc)
    if c.L.get('apron') and not back:
        ap = f.P([(17, tt + 7), (30, tt + 7), (31, hem + 1), (16, hem + 1)])
        f.part(ap, '#7a5a3a', line='all')
        f.lines(f.L([(18, tt + 7), (20, tt + 1)]), '#5a3a22'); f.lines(f.L([(29, tt + 7), (27, tt + 1)]), '#5a3a22')
        f.dots([(20, tt + 14), (21, tt + 16), (26, tt + 13), (27, tt + 15)], tone('#7a5a3a', -.3))
    if c.fem:
        if not back:   # 고름
            f.part(f.E(25, tt + 7, 29, tt + 10), c.sash, line='all')
            f.part(f.P([(25, tt + 9), (27, tt + 9), (26, tt + 20), (24, tt + 19)]), c.sash, line='all')
            f.part(f.P([(27, tt + 9), (29, tt + 9), (30, tt + 16), (28, tt + 16)]), tone(c.sash, -.12), line='all')
        return
    by = tt + 11
    beltc = tone(cl, -.55) if not c.robe else c.sash
    belt = (t | (f.R(14, by, 33, by + 1) if c.L.get('apron') else f.none())) & f.R(0, by, 47, by + 1)
    f.part(belt, beltc, line='all', flat=True)
    if not back:
        f.part(f.R(22, by - 1, 25, by + 2), c.sash, line='all')
        f.part(f.P([(22, by + 2), (24, by + 2), (23, by + 8), (21, by + 8)]), c.sash, line='all')
        f.part(f.P([(24, by + 2), (26, by + 2), (26, by + 7), (24, by + 7)]), tone(c.sash, -.15), line='all')

def arm_front(c, sw, right=False):
    """정면 팔: 어깨에서 곧게 내려와 엉덩이 높이에 둥근 손. sw: +앞(아래) / -뒤(위)"""
    f = c.f; tt = c.tt
    ln = 13 if not c.kid else 10
    by = tt + ln + sw
    sl = f.P([(12, tt), (16.5, tt + 1), (16.5, by), (8.5, by), (8.5, tt + 4), (10, tt + 1)])
    cuff = sl & f.R(0, by - 1, 47, by)
    hand = f.E(9, by, 14, by + 5)
    if right: sl, cuff, hand = mirror(sl), mirror(cuff), mirror(hand)
    f.part(sl, c.cl, cyl=.4, line='all')
    x = 11 if not right else 36
    f.dots([(x, tt + 6 + sw), (x, tt + 7 + sw)], tone(c.cl, -.28))
    f.part(cuff, c.cl2, line='all')
    f.part(hand, c.skin, line='all')
    return by

def neck_top(c):
    f = c.f; tt = c.tt
    m = f.R(21, tt - 3, 26, tt - 1)
    f.part(m, c.skin, line=None, flat=True)
    f.lines(f.R(21, tt - 3, 26, tt - 3) | f.R(26, tt - 3, 26, tt - 1), tone(c.skin, -.22))

def spear(f, x, top, bot=68):
    pole = f.R(x, top + 9, x + 1, bot)
    f.part(pole, WOOD, line='all')
    hd = f.P([(x + 1, top), (x + 4, top + 5), (x + 1, top + 10), (x - 2, top + 5)])
    f.part(hd, '#c8ccd4', line='all'); f.lines(f.R(x, top + 2, x, top + 8) & hd, '#f4f6ff')
    tas = f.P([(x - 1, top + 10), (x + 3, top + 10), (x + 4, top + 14), (x - 2, top + 14)])
    f.part(tas, RED, line='all'); f.dot(x, top + 12, tone(RED, .3))

def knife(f, x, hy):
    """손(hy)에 쥔 짧은 칼: 손잡이 위, 칼날 아래로"""
    f.part(f.R(x, hy - 4, x + 1, hy), WOOD, line='all')
    f.part(f.R(x - 1, hy + 1, x + 2, hy + 1), GOLD, line='all')
    bl = f.P([(x, hy + 2), (x + 1.9, hy + 2), (x + 1.9, hy + 15), (x + 1, hy + 17), (x, hy + 15)])
    f.part(bl, '#b8bcc8', line='all'); f.lines(f.R(x, hy + 3, x, hy + 14) & bl, '#e8ecf4')

def hip_sword(f, tt, back=False):
    """왼쪽 허리(화면 오른쪽)에 찬 칼집"""
    sc = f.L([(32, tt + 14), (37, tt + 30)], 2)
    f.part(sc, SWORD_D, line='all')
    f.part(f.L([(30, tt + 9), (32, tt + 13)], 2), WOOD, line='all')
    f.part(f.R(30, tt + 13, 34, tt + 13), GOLD, line='all')

def front(c):
    fr = c.fr
    swl = {0: 0, 1: 1, 2: -1}[fr]; swr = 0 if (c.hold or c.knife) else -swl
    if c.fem: skirt_front(c, fr)
    else: legs_front(c, fr)
    torso_front(c)
    if c.hipsword: hip_sword(c.f, c.tt)
    arm_front(c, swl)
    if c.hold: spear(c.f, 37, c.tt - 28)
    hy = arm_front(c, swr, right=True)
    if c.knife: knife(c.f, 36, hy + 1)
    neck_top(c)
    head_front(c)

def back(c):
    fr = c.fr
    frb = {0: 0, 1: 2, 2: 1}[fr]
    swl = {0: 0, 1: -1, 2: 1}[fr]; swr = -swl
    if c.hold or c.knife: swl = 0
    if c.fem: skirt_front(c, frb, back=True)
    else: legs_front(c, frb, back=True)
    torso_front(c, back=True)
    if c.L.get('apron'):
        f = c.f; by = c.tt + 11
        f.lines(f.L([(14, by), (24, by + 2), (33, by)]), '#5a3a22')
    if c.hipsword: c.f.part(c.f.L([(15, c.tt + 14), (10, c.tt + 30)], 2), SWORD_D, line='all')
    arm_front(c, swr, right=True)
    neck_top(c)
    head_front(c, back=True)
    if c.hold: spear(c.f, 10, c.tt - 28)
    hy = arm_front(c, swl)
    if c.knife: knife(c.f, 10, hy + 1)

# ── 측면 (오른쪽 보기) ──
def side_arm(c, hand, rel=0):
    f = c.f; cl, cl2, skin = c.cl, c.cl2, c.skin
    sx, sy = 23.5, c.tt + 3
    hx, hy = hand
    dx, dy = hx - sx, hy - sy; ln = math.hypot(dx, dy); nx, ny = -dy / ln, dx / ln
    w0, w1 = 3.6, 3.8
    sl = f.P([(sx + nx * w0, sy + ny * w0), (sx - nx * w0, sy - ny * w0),
              (hx - nx * w1 - dx * .16, hy - ny * w1 - dy * .16), (hx + nx * w1 - dx * .16, hy + ny * w1 - dy * .16)])
    sl |= f.E(sx - 4, sy - 3, sx + 4, sy + 4)
    cuffl = f.L([(hx - nx * 3.6 - dx * .2, hy - ny * 3.6 - dy * .2), (hx + nx * 3.6 - dx * .2, hy + ny * 3.6 - dy * .2)], 2) & sl
    hm = f.E(hx - 2.5, hy - 2, hx + 2.5, hy + 3)
    f.part(sl, cl, cyl=.5, line='all', rel=rel)
    f.part(cuffl, cl2, line='all', rel=rel)
    f.part(hm, skin, line='all', rel=rel)

def side_leg(c, ax, knee, lift, rel=0, foot_up=False):
    f = c.f; pa = c.pa; hy = min(c.hem, c.tt + 18) - 3; ky = (hy + 61) // 2 + 1
    leg = f.L([(23.5, hy + 2), (knee, ky), (ax, 59 + lift)], 8) | f.E(18, hy - 1, 29, hy + 6) | f.E(knee - 4, ky - 3, knee + 4, ky + 3)
    tie = leg & f.R(0, 58 + lift, 47, 59 + lift) & f.R(ax - 5, 0, ax + 5, 99)
    leg &= f.R(0, 0, 47, 60 + lift)
    if foot_up:
        shoe = f.P([(ax - 4, 60 + lift), (ax + 3, 60 + lift), (ax + 6, 66 + lift), (ax + 1, 68 + lift), (ax - 4, 65 + lift)])
    else:
        shoe = f.E(ax - 4, 63 + lift, ax + 6, 71 + lift) & f.R(0, 0, 47, 69 + lift)
    f.part(shoe, SHOE, line='all', rel=rel)
    f.part(leg, pa, cyl=.5, line='all', rel=rel)
    f.part(tie, tone(pa, -.3), line='all', rel=rel)

def side(c):
    f = c.f; fr = c.fr; tt, hem, cl, cl2, pa = c.tt, c.hem, c.cl, c.cl2, c.pa
    al = 14 if not c.kid else 11
    near = {0: (24, tt + al + 1), 1: (20, tt + al), 2: (28, tt + al)}[fr]
    far = {0: None, 1: (28, tt + al), 2: (19, tt + al)}[fr]
    if c.hold or c.knife: near = (27, tt + al - 1); far = None
    if far: side_arm(c, far, rel=-1)
    if c.fem:
        toes = {0: [(24, 0)], 1: [(18, -1), (29, 0)], 2: [(29, 0), (18, -1)]}[fr]
        for i, (tx, tl) in enumerate(toes):
            m = f.E(tx - 4, 63 + tl, tx + 6, 72 + tl) & f.R(0, 0, 47, 69 + tl)
            f.part(m, SHOE, line='all', rel=-1 if (fr and i == 0) else 0)
        sw = {0: 0, 1: 2, 2: 2}[fr]
        st = tt + 9
        sk = f.P([(17, st), (30, st), (32, 52), (34 + sw, 66), (24, 67), (13 - sw // 2, 66), (15, 52)])
        f.part(sk, pa, cyl=.5, line='all')
        for x in (19, 23, 27): f.lines(f.L([(x, st + 5), (x + (x - 23) * .45 + sw * .5, 65)]) & sk & ~S(~sk, 0, 1), tone(pa, -.2))
    else:
        if fr == 0:
            side_leg(c, 22, 23, 0, rel=-1); side_leg(c, 25, 25, 0)
        elif fr == 1:
            side_leg(c, 17, 21, -2, rel=-1, foot_up=True); side_leg(c, 30, 27, 0)
        else:
            side_leg(c, 30, 27, 0, rel=-1); side_leg(c, 17, 21, -2, foot_up=True)
    fl = 2 if c.robe else 0
    t = f.P([(17, tt), (30, tt), (32, tt + 3), (32 + fl, hem), (15 - fl, hem), (15, tt + 3)])
    if c.robe and fr:   # 걸을 때 포 자락이 살짝 벌어짐
        t = f.P([(17, tt), (30, tt), (32, tt + 3), (34 + fl, hem - 1), (14 - fl, hem), (15, tt + 3)])
    f.part(t, cl, cyl=.45, line='all')
    if not c.fem: f.part(t & f.R(0, hem - 1, 47, hem), cl2, line='br')
    k = f.P([(25, tt), (28, tt), (31, tt + 7), (29, tt + 8)]) & t
    f.part(k, cl2, line='all')
    f.lines(f.L([(27, tt), (30, tt + 6)]) & k & S(k, 1, 0), DONGJEONG)
    f.dots([(19, tt + 6), (19, tt + 7), (20, hem - 4), (26, hem - 3)], tone(cl, -.28))
    if c.L.get('apron'):
        ap = f.P([(27, tt + 7), (31, tt + 7), (33, tt + 19), (28, tt + 19)])
        f.part(ap, '#7a5a3a', line='all')
        f.lines(f.L([(28, tt + 7), (26, tt + 1)]), '#5a3a22')
    if c.fem:
        f.part(f.E(28, tt + 7, 31, tt + 10), c.sash, line='all')
        f.part(f.P([(29, tt + 9), (31, tt + 9), (32, tt + 18), (30, tt + 18)]), c.sash, line='all')
    else:
        by = tt + 11
        belt = (t | (f.R(16, by, 33, by + 1) if c.L.get('apron') else f.none())) & f.R(0, by, 47, by + 1)
        f.part(belt, tone(cl, -.55) if not c.robe else c.sash, line='all', flat=True)
        f.part(f.R(29, by - 1, 31, by + 2), c.sash, line='all')
        f.part(f.P([(29, by + 2), (31, by + 2), (32, by + 8), (30, by + 8)]), c.sash, line='all')
    if c.hipsword:
        f.part(f.L([(22, tt + 13), (13, tt + 22)], 2), SWORD_D, line='all')
        f.part(f.L([(23, tt + 12), (27, tt + 9)], 2), WOOD, line='all')
    if c.hold: spear(f, 29, tt - 28)
    nm = f.R(22, tt - 3, 26, tt)
    f.part(nm, c.skin, line=None, flat=True); f.lines(f.R(22, tt - 3, 26, tt - 3), tone(c.skin, -.22))
    head_side(c)
    side_arm(c, near, rel=1)
    if c.knife: knife(f, 27, near[1] + 2)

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


# ───────────────────────── 정면: 사용자가 고친 디자인(템플릿) 기반 ─────────────────────────
# art/ref/chr_front_templates.png (extract_chr_templates.py 로 만듦) 의 8명 정면 그림을
# 7/6배로 키워 프레임에 놓고, NPC마다 옷·머리·피부색만 바꿔 쓴다. 걷기 프레임은 이 그림을 잘라 옮겨 만든다.
TPL_PATH = os.path.join(ROOT, 'ref', 'chr_front_templates.png')
TPL_W = 32
OUTLINE = (36, 22, 15)
# 템플릿별 색 역할 기준(원본 그림에서 잰 색). light_split: 이 행(원본 격자)부터 아래의 밝은 색은 바지/치마로 본다
TPL_ROLES = {
    0: dict(cl=['#4776ae', '#525e6f'], light=['#ecdbb8', '#c9b599', '#efe8d3', '#e8e0d0'], light_split=38, skin=['#f2cc9c']),
    1: dict(cl=['#cb4835', '#963e2c'], light=['#ebd9b9', '#d4c1a1', '#f1ead6', '#f0e7d2', '#c0b8aa'], light_split=33, skin=['#eccca1']),
    2: dict(cl=['#a9382d', '#772b23', '#8e3227', '#c04a3a', '#5e2a22'], cl2=['#c8a96e', '#826953'], skin=['#f1d1a5']),
    3: dict(cl=['#755c8d', '#6a5185', '#58425a', '#48384c'], cl2=['#9f8151', '#bfa477'], skin=['#e6c69b']),
    4: dict(cl=['#8f6941', '#685441', '#9d744d', '#7e563f', '#846443', '#574433'], skin=['#cf9161']),
    5: dict(cl=['#3f3a59', '#32313f', '#2b2533'], cl2=['#514883', '#89727e'], skin=['#e8c294']),
    6: dict(skin=['#f3ca99']),
    7: dict(skin=['#e8ccab']),
}
TPL_SRC = {   # 템플릿을 그릴 때 쓰인 원래 룩 색
    0: dict(cloth='#4a7ab0', cloth2='#e8d8a0', pants='#e8e0d0', hair='#2a1c14'),
    1: dict(cloth='#b5523b', cloth2='#e8d8a0', pants='#e8e0d0', hair='#2a1c14'),
    2: dict(cloth='#8a3a2a', cloth2='#c9a44a'),
    3: dict(cloth='#7a5ea8', cloth2='#e8d8a0'),
    4: dict(cloth='#5a4a3a', skin='#c98d5e'),
    5: dict(cloth='#3a3550', cloth2='#6c5ce7'),
    6: dict(), 7: dict(),
}
_TPL = None

def _lum(c): return c[0] * .3 + c[1] * .59 + c[2] * .11

def load_tpl(k):
    global _TPL
    if _TPL is None: _TPL = np.array(Image.open(TPL_PATH).convert('RGBA'))
    a = _TPL[:, k * TPL_W:(k + 1) * TPL_W].copy()
    # 안쪽 구멍(배경색으로 잘못 빠진 픽셀) 메우기: 바깥과 이어지지 않은 투명 픽셀
    al = a[..., 3] > 0; H, W = al.shape
    lab, sizes = _components(np.pad(~al, 1))
    outer = lab[0, 0]
    sz = np.array(sizes)
    holes = (lab[1:-1, 1:-1] != outer) & ~al & (sz[lab[1:-1, 1:-1]] <= 2)
    for y, x in zip(*np.nonzero(holes)):
        nb = [a[yy, xx, :3].astype(int) for yy, xx in ((y - 1, x), (y + 1, x), (y, x - 1), (y, x + 1)) if 0 <= yy < H and 0 <= xx < W and al[yy, xx]]
        if nb: a[y, x, :3] = np.mean(nb, 0).astype(np.uint8); a[y, x, 3] = 255
    al = a[..., 3] > 0
    # 배경색이 그대로 남은 안쪽 픽셀 → 이웃 평균
    bgc = np.array([143, 133, 122])
    for y in range(1, H - 1):
        for x in range(1, W - 1):
            if al[y, x] and np.abs(a[y, x, :3].astype(int) - bgc).sum() < 30 and al[y - 1:y + 2, x - 1:x + 2].all():
                nb = [a[yy, xx, :3].astype(int) for yy, xx in ((y - 1, x), (y + 1, x), (y, x - 1), (y, x + 1)) if np.abs(a[yy, xx, :3].astype(int) - bgc).sum() >= 30]
                if nb: a[y, x, :3] = np.mean(nb, 0).astype(np.uint8)
    # 가장자리 번짐(배경과 섞인 회색) → 외곽선 색
    for y in range(H):
        for x in range(W):
            if not al[y, x]: continue
            edge = any(not (0 <= y + dy < H and 0 <= x + dx < W and al[y + dy, x + dx]) for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)))
            if not edge: continue
            r, g, b = (int(v) for v in a[y, x, :3])
            if max(r, g, b) - min(r, g, b) < 30 and 70 < _lum((r, g, b)) < 175:
                a[y, x, :3] = OUTLINE
    return fix_eyes(a, k)

def fix_eyes(a, k):
    """두 눈을 똑같이: 더 또렷한(진한 점이 많은) 눈을 얼굴 가운데 기준으로 좌우 반전해 다른 눈에 덮어씀"""
    e0, e1 = SIDE_SPEC[k]['eye']
    skin = lambda p: p[3] and p[0] > 200 and p[1] > 150
    rows = range(e0 - 1, e1 + 2)
    def face(y, x):   # 피부 또는 피부 사이의 눈 픽셀 (머리카락 제외)
        if not a[y, x, 3]: return False
        if skin(a[y, x]): return True
        return any(skin(a[y, x - d]) for d in (1, 2, 3) if x - d >= 0) and any(skin(a[y, x + d]) for d in (1, 2, 3) if x + d < a.shape[1])
    # 얼굴 가운데: 모든 템플릿에서 두 눈이 12·13칸 / 17·18칸 → 축 15 (x ↔ 30 - x)
    s = 30; mid = 15; lo, hi = 0, a.shape[1] - 1
    dark = lambda y, x: face(y, x) and not skin(a[y, x]) and _lum(a[y, x, :3].astype(int)) < 70
    nl = sum(dark(y, x) for y in rows for x in range(lo, hi + 1) if x < mid)
    nr = sum(dark(y, x) for y in rows for x in range(lo, hi + 1) if x > mid)
    if nl == nr: return a
    src = (lambda x: x > mid) if nr > nl else (lambda x: x < mid)
    b = a.copy()
    for y in rows:
        for x in range(lo + 1, hi):
            if not src(x): continue
            d = s - x
            if face(y, x) and face(y, d): b[y, d] = a[y, x]
    return b

def tpl_for(look):
    hat = look.get('hat', 'topknot')
    if look.get('kid'): return 6
    if hat == 'helmet': return 2
    if hat == 'jeolpung': return 3
    if hat == 'band': return 4
    if hat == 'mask': return 5
    if hat == 'bun': return 7 if look.get('cloth', '').lower() in ('#f0f0f0',) else 1
    return 0

def _recolor_px(p, ref, new):
    """p 를 ref 대비 밝기 비율을 유지한 채 new 색으로"""
    f = _lum(p) / max(1, _lum(ref)); n = hexc(new) if isinstance(new, str) else new
    if f <= 1: return tuple(int(min(255, v * f)) for v in n[:3])
    t = min(1, (f - 1) * .9)
    return tuple(int(v + (255 - v) * t) for v in n[:3])

def recolor_tpl(a, k, look):
    R = TPL_ROLES[k]; src = TPL_SRC[k]
    want = dict(cl=look.get('cloth'), cl2=look.get('cloth2'), pa=look.get('pants'), skin=look.get('skin', SKIN))
    def changed(role, srckey):
        w = want[role]; s = src.get(srckey)
        return w is not None and (s is None or w.lower() != s.lower())
    refs = []
    for role in ('cl', 'cl2', 'skin'):
        for h in R.get(role, []): refs.append((role, hexc(h)))
    for h in R.get('light', []): refs.append(('light', hexc(h)))
    out = a.copy(); H, W = a.shape[:2]
    for y in range(H):
        for x in range(W):
            if a[y, x, 3] == 0: continue
            p = tuple(int(v) for v in a[y, x, :3])
            if _lum(p) < 62: continue
            if y <= CHIN[k]:
                sk0 = hexc(R['skin'][0])
                if sum((p[i] - sk0[i]) ** 2 for i in range(3)) < 48 ** 2 and max(p) - min(p) > 40 and want['skin'] and not (src.get('skin') and want['skin'].lower() == src['skin'].lower()):
                    out[y, x, :3] = _recolor_px(p, sk0, want['skin'])
                continue
            best = min(refs, key=lambda r: sum((p[i] - r[1][i]) ** 2 for i in range(3))) if refs else None
            if best is None or sum((p[i] - best[1][i]) ** 2 for i in range(3)) > 55 ** 2: continue
            role, ref = best
            if role == 'light': role = 'pa' if y >= R.get('light_split', 99) else 'cl2'
            key = {'cl': 'cloth', 'cl2': 'cloth2', 'pa': 'pants', 'skin': 'skin'}[role]
            if role == 'skin':
                if sum((p[i] - ref[i]) ** 2 for i in range(3)) > 35 ** 2: continue
                if not want['skin'] or (src.get('skin') and want['skin'].lower() == src['skin'].lower()): continue
            elif not changed(role, key): continue
            base = hexc(R[role][0]) if role in R else hexc(src.get(key, '#888888'))
            if role in ('cl2', 'pa'): base = ref if role not in R else base
            out[y, x, :3] = _recolor_px(p, ref if role != 'skin' else hexc(R['skin'][0]), want[role])
    # 머리카락 색 (템플릿 0/1: 짙은 갈색 → 룩 머리색)
    hair = look.get('hair')
    if k in (0, 1, 5) and hair and hair.lower() not in ('#2a1c14', '#1a1a1a', '#111', '#1a1410'):
        neck = {0: 21, 1: 21, 5: 22}[k]
        hm = np.zeros((H, W), bool)
        for y in range(neck):
            for x in range(W):
                if a[y, x, 3] and _lum(a[y, x, :3]) < 95:
                    edge = any(not (0 <= y + dy < H and 0 <= x + dx < W and a[y + dy, x + dx, 3]) for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)))
                    if not edge: hm[y, x] = True
        # 얼굴 안의 눈은 제외: 피부로 둘러싸인 작은 덩어리 제거 → 가장 큰 덩어리만
        from collections import deque
        lab = np.zeros((H, W), int); best = (0, 0); n = 0
        for y in range(H):
            for x in range(W):
                if hm[y, x] and not lab[y, x]:
                    n += 1; q = deque([(y, x)]); lab[y, x] = n; cnt = 0
                    while q:
                        cy, cx = q.popleft(); cnt += 1
                        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                            yy, xx = cy + dy, cx + dx
                            if 0 <= yy < H and 0 <= xx < W and hm[yy, xx] and not lab[yy, xx]:
                                lab[yy, xx] = n; q.append((yy, xx))
                    if cnt > best[0]: best = (cnt, n)
        href = (43, 31, 25)
        for y, x in zip(*np.nonzero(lab == best[1])):
            p = tuple(int(v) for v in a[y, x, :3])
            f = _lum(p) / _lum(href)
            nh = hexc(hair)
            out[y, x, :3] = tuple(int(min(255, v * (0.55 + 0.45 * f))) for v in nh[:3])
    return out

def tpl_overlays(a, k, look):
    """수염·앞치마 같은 추가 장식을 원본 격자 위에 그림"""
    im = Image.fromarray(a, 'RGBA'); dr = ImageDraw.Draw(im)
    if look.get('beard') and k == 0:
        bc = (236, 235, 230, 255); bs = (196, 194, 186, 255)
        dr.polygon([(12, 18), (19, 18), (19, 20), (15.5, 25), (12, 20)], fill=bc, outline=OUTLINE + (255,))
        dr.line([(15, 20), (15, 23)], fill=bs); dr.line([(14, 18), (17, 18)], fill=bs)
    if look.get('apron') and k == 4:
        ap = (122, 90, 58, 255)
        dr.polygon([(11, 29), (19, 29), (20, 41), (10, 41)], fill=ap, outline=OUTLINE + (255,))
        dr.line([(13, 33), (13, 39)], fill=(98, 70, 44, 255)); dr.line([(17, 32), (17, 38)], fill=(98, 70, 44, 255))
    return np.array(im)

def tpl_upscale(a):
    """7/6배 최근접 확대 (원본 55px → 약 64px)"""
    H, W = a.shape[:2]; nh, nw = round(H * 7 / 6), round(W * 7 / 6)
    ys = (np.arange(nh) * 6 // 7).clip(0, H - 1); xs = (np.arange(nw) * 6 // 7).clip(0, W - 1)
    return a[ys][:, xs]

def tpl_place(a):
    """발바닥이 y=69, 머리 가운데가 x≈24 가 되도록 48×72 에 놓음"""
    al = a[..., 3] > 0
    rows = np.nonzero(al.any(1))[0]; bottom = rows.max()
    hy = rows.min() + 14
    xs = np.nonzero(al[hy])[0]; cx = (xs.min() + xs.max()) / 2
    out = np.zeros((72, 48, 4), np.uint8)
    dy = 69 - bottom; dx = int(round(23.5 - cx))
    H, W = a.shape[:2]
    for y in range(H):
        yy = y + dy
        if not 0 <= yy < 72: continue
        for x in range(W):
            xx = x + dx
            if 0 <= xx < 48 and a[y, x, 3]: out[yy, xx] = a[y, x]
    return out

def _shift(a, mask, dy):
    """mask 영역(출력 좌표)을 원본에서 dy 만큼 떨어진 행에서 가져옴: out[y]=a[y+dy]"""
    out = a.copy()
    src = np.zeros_like(a)
    if dy >= 0: src[:72 - dy] = a[dy:]
    else: src[-dy:] = a[:72 + dy]
    out[mask] = src[mask]
    return out

def tpl_frames(base, k, look):
    """서기 + 걸음 2프레임 (정면). 몸 1px 위로, 한쪽 발 들고 무릎 굽힘, 팔 반대로 흔듦"""
    al = base[..., 3] > 0
    rows = np.nonzero(al.any(1))[0]; bottom = rows.max()
    knee = bottom - 9 if k not in (1, 7) else bottom - 4
    yy, xx = np.mgrid[0:72, 0:48]
    hold = k in (2, 5)
    frames = [base]
    for fr in (1, 2):
        lift_left = (fr == 1)
        a = _shift(base, yy < knee, 1)                     # 몸 1px 위
        side = (xx < 24) if lift_left else (xx >= 24)
        lg = (yy >= knee - 3) & side
        a2 = _shift(base, lg, 3 if k not in (1, 7) else 2)  # 든 발
        a[lg] = a2[lg]
        a[(yy > 69 - 3) & side & ~(a2[..., 3] > 0)] = 0
        # 팔 흔들기: 바깥 열(손 있는 곳)만 위/아래로 1px
        armL = (xx < 15) & (yy < knee); armR = (xx > 32) & (yy < knee)
        fwd, bwd = (armR, armL) if lift_left else (armL, armR)
        if not (hold and fwd is armR): a = _shift_keep(a, base, fwd, 0)       # 몸은 올라갔지만 팔은 그대로 → 1px 아래로 내려온 효과
        if not (hold and bwd is armR): a = _shift_keep(a, base, bwd, 2)
        frames.append(a)
    return frames

def _shift_keep(a, base, mask, dy):
    """mask 영역을 base 에서 dy 만큼 올린 것으로 교체"""
    src = np.zeros_like(base)
    if dy > 0: src[:72 - dy] = base[dy:]
    else: src = base.copy()
    out = a.copy(); m2 = mask
    out[m2] = src[m2]
    return out


def _components(mask):
    from collections import deque
    H, W = mask.shape; lab = np.zeros((H, W), int); sizes = [0]; n = 0
    for y in range(H):
        for x in range(W):
            if mask[y, x] and not lab[y, x]:
                n += 1; q = deque([(y, x)]); lab[y, x] = n; cnt = 0
                while q:
                    cy, cx = q.popleft(); cnt += 1
                    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                        yy, xx = cy + dy, cx + dx
                        if 0 <= yy < H and 0 <= xx < W and mask[yy, xx] and not lab[yy, xx]:
                            lab[yy, xx] = n; q.append((yy, xx))
                sizes.append(cnt)
    return lab, sizes

CHIN = {0: 21, 1: 21, 2: 22, 3: 21, 4: 22, 5: 22, 6: 28, 7: 21}

def tpl_back(raw, a, k, look):
    """정면 템플릿 → 뒷모습(원본 격자): 얼굴 자리를 뒷머리로, 앞섶·고름·목 V를 옷감으로, 좌우 반전"""
    H, W = raw.shape[:2]; out = a.copy()
    op = raw[..., 3] > 0
    pad = np.pad(op, 1)
    bord = op & ~(pad[2:, 1:-1] & pad[:-2, 1:-1] & pad[1:-1, 2:] & pad[1:-1, :-2])
    sk = hexc(TPL_ROLES[k]['skin'][0])
    d = ((raw[..., :3].astype(int) - np.array(sk[:3])) ** 2).sum(2)
    skin = op & (d < 60 ** 2)
    chin = CHIN[k]
    yy = np.mgrid[0:H, 0:W][0]
    lab, sizes = _components(skin & (yy <= chin))
    if len(sizes) < 2: return out[:, ::-1].copy()
    face = lab == int(np.argmax(sizes))
    ys, xs = np.nonzero(face); top = ys.min()
    cx = int(round(xs.mean()))
    hair = hexc(look.get('hair', '#2a1c14'))
    hc = [tuple(int(v * f) for v in hair[:3]) for f in (1.0, .8, .62)]
    hl = tuple(int(v + (255 - v) * .25) for v in hair[:3])
    # 머리: 얼굴·머리카락 영역을 깔끔한 뒷머리 명암으로 새로 칠함 (모자 픽셀은 둠)
    y0 = 0 if k in (0, 1, 5, 6, 7) else max(0, top - 1)
    hm = np.zeros((H, W), bool)
    for y in range(y0, chin + 1):
        r = np.nonzero(face[y])[0]
        for x in range(W):
            if not op[y, x] or bord[y, x]: continue
            p = raw[y, x, :3].astype(int)
            inface = len(r) and r.min() <= x <= r.max()
            if (_lum(p) < 85 and k != 2) or inface: hm[y, x] = True
    if k in (1, 7): hm[:3] = False
    hy = np.nonzero(hm.any(1))[0]
    htop = hy.min() if len(hy) else top
    for y, x in zip(*np.nonzero(hm)):
        r = np.nonzero(hm[y])[0]; x0, x1 = r.min(), r.max(); w = max(1, x1 - x0)
        t = (x - x0) / w
        c = hc[0]
        if t > .68 or y >= chin - 1: c = hc[1]
        if (x - cx) % 4 == 0 and y > htop + 7 and c == hc[0]: c = hc[1]     # 결
        if y in (htop + 2, htop + 3) and .2 < t < .55: c = hl                        # 윤기
        out[y, x, :3] = c
    # 목 아래: 앞섶(밝은 깃)·목 V·고름·수염 → 옷감 / 목덜미 2줄은 피부
    cl = hexc(look.get('cloth', '#4a7ab0'))
    ref_cl = hexc(TPL_ROLES[k]['cl'][0]) if TPL_ROLES[k].get('cl') else cl
    for y in range(chin + 1, min(H, chin + 17)):
        for x in range(max(0, cx - 7), min(W, cx + 8)):
            if not op[y, x] or bord[y, x]: continue
            p = tuple(int(v) for v in raw[y, x, :3])
            if y <= chin + 2 and d[y, x] < 60 ** 2: continue
            light = _lum(p) > 115 and k != 7
            if light or d[y, x] < 60 ** 2:
                out[y, x, :3] = _recolor_px(ref_cl, ref_cl, look.get('cloth', '#4a7ab0'))
    if look.get('hat') == 'bun':      # 쪽머리 + 비녀
        im = Image.fromarray(out, 'RGBA'); dr = ImageDraw.Draw(im)
        dr.ellipse([cx - 2, chin - 4, cx + 2, chin], fill=hc[1] + (255,), outline=OUTLINE + (255,))
        dr.point([(cx - 1, chin - 3)], fill=hl + (255,))
        dr.point([(cx - 3, chin - 2), (cx + 3, chin - 2), (cx + 4, chin - 2)], fill=(224, 184, 64, 255))
        out = np.array(im)
    return out[:, ::-1].copy()


# 원본 격자 기준 정면 템플릿의 구역 (뒷모습 만들기용)
BACK_SPEC = {   # hair_top: 머리 칠 시작 행(모자 아래), chin, torso_end: 등판 칠 끝 행, belt: 허리띠 행들, robe: 띠 아래 앞자락 정리 행 범위
    0: dict(hair_top=0, chin=21, torso_end=31, belt=[32], lower=(33, 37), cols=(9, 22)),
    1: dict(hair_top=5, chin=21, torso_end=31, belt=[], skirt=(32, 51), cols=(9, 21)),
    2: dict(hair_top=11, chin=21, torso_end=31, belt=[32, 33], lower=(34, 35), cols=(9, 22), guard=True),
    3: dict(hair_top=12, chin=21, torso_end=32, belt=[33], skirt=(34, 49), cols=(9, 22)),
    4: dict(hair_top=13, chin=21, torso_end=29, belt=[30, 33], skirt=(31, 47), cols=(9, 22)),
    5: dict(hair_top=0, chin=21, torso_end=31, belt=[32, 33], lower=(34, 39), cols=(10, 22)),
    6: dict(hair_top=10, chin=28, torso_end=37, belt=[38, 39], lower=(40, 42), cols=(8, 21)),
    7: dict(hair_top=5, chin=21, torso_end=31, belt=[], skirt=(32, 51), cols=(9, 23)),
}

def tpl_back2(a, k, look):
    """정면 템플릿(원본 격자, 색 바꾼 뒤) → 뒷모습. 실루엣·팔·다리·신발·명암은 그대로,
    얼굴 자리는 뒷머리로, 앞섶·고름·매듭은 등판으로 다시 칠하고 좌우를 뒤집는다."""
    sp = BACK_SPEC[k]; H, W = a.shape[:2]; out = a.copy()
    op = a[..., 3] > 0
    OL = np.array(OUTLINE)
    hair = hexc(look.get('hair', '#2a1c14'))
    hc = [tuple(int(v * f) for v in hair[:3]) for f in (1.0, .78, .6)]
    if _lum(hair) > 150: hc = [tuple(int(v * f) for v in hair[:3]) for f in (1.0, .86, .74)]
    hl = tuple(int(v + (255 - v) * .25) for v in hair[:3])
    # 1) 머리
    x0c, x1c = (7, 24) if k != 6 else (7, 22)
    hm = np.zeros((H, W), bool)
    hm[sp['hair_top']:sp['chin'] + 1, x0c:x1c + 1] = True
    hm &= op
    pad = np.pad(op, 1)
    edge = hm & ~(pad[2:, 1:-1] & pad[:-2, 1:-1] & pad[1:-1, 2:] & pad[1:-1, :-2])
    edge[sp['chin']] |= hm[sp['chin']]
    # 측면 장식(비녀 끝 등)이 머리 마스크 밖으로 연결된 곳은 테두리로 보지 않음
    ys = np.nonzero(hm.any(1))[0]; htop = ys.min(); cx = (x0c + x1c) / 2
    for y, x in zip(*np.nonzero(hm)):
        if edge[y, x]:
            out[y, x, :3] = OL; continue
        r = np.nonzero(hm[y])[0]; t = (x - r.min()) / max(1, r.max() - r.min())
        if sp.get('guard'):     # 투구 뒷드림
            c = (98, 98, 106) if t < .7 else (74, 74, 82)
            if (y - htop) % 3 == 2: c = (58, 58, 66)
            if x % 3 == 0: c = tuple(max(0, v - 14) for v in c)
            out[y, x, :3] = c; continue
        c = hc[0]
        if t > .7 or y >= sp['chin'] - 1: c = hc[1]
        if (x % 4 == 1) and y > htop + 5 and c == hc[0]: c = hc[1]
        if y in (htop + 2, htop + 3) and .2 < t < .55 and sp['hair_top'] in (0, 5, 10): c = hl
        out[y, x, :3] = c
    # 목덜미
    ny = sp['chin'] + 1; sk = hexc(look.get('skin', SKIN))
    for x in range(int(cx) - 2, int(cx) + 4):
        if op[ny, x]: out[ny, x, :3] = tone(sk, -.18)[:3]
    # 2) 등판 (깃 뒤판 + 등솔기)
    c0, c1 = sp['cols']
    cl = hexc(look.get('cloth', '#4a7ab0')); cl2 = hexc(look.get('cloth2', '#e8d8a0'))
    cls = tone(cl, -.25); cld = tone(cl, -.5)
    for y in range(ny + 1, sp['torso_end'] + 1):
        for x in range(c0 + 1, c1):
            if not op[y, x]: continue
            t = (x - c0) / (c1 - c0)
            c = cl if t < .72 else cls
            if y <= ny + 2: c = cl2 if y == ny + 1 else tone(cl2, -.2)
            if x == int(cx) + 1 and y > ny + 2: c = cld
            out[y, x, :3] = c[:3]
    for y in sp['belt']:
        row = [tuple(int(v) for v in a[y, x, :3]) for x in range(c0 + 1, c1) if op[y, x]]
        if not row: continue
        from collections import Counter
        mc = Counter(row).most_common(1)[0][0]
        for x in range(c0 + 1, c1):
            if op[y, x]: out[y, x, :3] = mc
    if 'lower' in sp:   # 띠 아래 저고리 자락: 매듭·고름 끈 지우고 등판색
        for y in range(sp['lower'][0], sp['lower'][1] + 1):
            for x in range(c0 + 1, c1):
                if not op[y, x]: continue
                p = a[y, x, :3].astype(int)
                if _lum(p) < 50 and (x <= c0 + 1 or x >= c1 - 1): continue
                t = (x - c0) / (c1 - c0)
                out[y, x, :3] = (cl if t < .72 else cls)[:3]
            if y == sp['lower'][1]:
                for x in range(c0 + 1, c1):
                    if op[y, x]: out[y, x, :3] = cl2[:3]
    # 3) 띠 아래 앞자락/고름/매듭 → 그 행의 대표색
    if 'skirt' in sp:
        from collections import Counter
        for y in range(sp['skirt'][0], sp['skirt'][1] + 1):
            xs = [x for x in range(c0 + 1, c1) if op[y, x] and _lum(a[y, x, :3]) > 50]
            if not xs: continue
            mc = Counter(tuple(int(v) for v in a[y, x, :3]) for x in xs).most_common(1)[0][0]
            for x in range(c0 + 1, c1):
                if op[y, x]:
                    p = a[y, x, :3].astype(int)
                    if np.abs(p - np.array(mc)).sum() > 70: out[y, x, :3] = mc
    if look.get('hat') == 'bun':
        im = Image.fromarray(out, 'RGBA'); dr = ImageDraw.Draw(im); ch = sp['chin']; c = int(cx)
        dr.ellipse([c - 3, ch - 6, c + 3, ch - 1], fill=hc[1] + (255,), outline=OUTLINE + (255,))
        dr.point([(c - 1, ch - 5)], fill=hl + (255,))
        dr.line([(c - 6, ch - 4), (c - 4, ch - 4)], fill=(224, 184, 64, 255)); dr.line([(c + 4, ch - 4), (c + 7, ch - 4)], fill=(224, 184, 64, 255))
        out = np.array(im)
    if look.get('apron'):
        im = Image.fromarray(out, 'RGBA'); dr = ImageDraw.Draw(im)
        dr.line([(c0 + 1, 30), (int(cx), 32), (c1 - 1, 30)], fill=(90, 58, 34, 255))
        out = np.array(im)
    return out[:, ::-1].copy()

def front_frames(look, back=False):
    k = tpl_for(look)
    raw = load_tpl(k)
    a = recolor_tpl(raw, k, look)
    a = tpl_overlays(a, k, look)
    if back:
        a = recolor_tpl(raw, k, look)
        if look.get('beard') and k == 0: a = tpl_overlays(a, k, dict(beard=False))
        a = tpl_back2(a, k, look)
    base = tpl_place(tpl_upscale(a))
    return tpl_frames(base, k, look)

def with_shadow(a):
    cv = Canvas(48, 72)
    cv.ellipse(24, 68.5, 11, 2.8, (0, 0, 0, 55)); cv.ellipse(24, 68.5, 7.7, 1.96, (0, 0, 0, 35))
    al = a[..., 3] > 0
    cv.a[al] = a[al]
    return cv



# ───────── 옆모습: 정면 템플릿 픽셀(머리)과 색(옷)을 그대로 써서 원본 격자에서 그림 ─────────
SIDE_SPEC = {   # eye: 정면 오른눈 행 범위, hand: 손 위 행, hem: 저고리/포 밑단 행, shoe: 신발 윗행, skirt: 치마
    0: dict(eye=(14, 16), hand=36, hem=37, shoe=49),
    1: dict(eye=(15, 17), hand=36, hem=32, shoe=53, skirt=(33, 52)),
    2: dict(eye=(15, 17), hand=36, hem=35, shoe=48),
    3: dict(eye=(15, 17), hand=36, hem=49, shoe=50, robe=True),
    4: dict(eye=(14, 17), hand=36, hem=48, shoe=49, robe=True),
    5: dict(eye=(14, 16), hand=36, hem=39, shoe=49),
    6: dict(eye=(22, 24), hand=40, hem=42, shoe=50),
    7: dict(eye=(15, 17), hand=36, hem=32, shoe=53, skirt=(33, 52)),
}

def _mode(a, ys, xs, minl=40, maxl=256):
    from collections import Counter
    cnt = Counter()
    for y in ys:
        for x in xs:
            if 0 <= y < a.shape[0] and 0 <= x < a.shape[1] and a[y, x, 3]:
                p = tuple(int(v) for v in a[y, x, :3])
                if minl <= _lum(p) < maxl: cnt[p] += 1
    return cnt.most_common(1)[0][0] if cnt else None

def _hexs(c): return '#%02x%02x%02x' % tuple(c[:3])

def side_native(a, k, look, fr):
    """정면 템플릿 a(원본 격자, 색 바꾼 것) → 오른쪽을 보는 옆모습 (원본 격자 32×58)"""
    sp = BACK_SPEC[k]; ss = SIDE_SPEC[k]
    chin = sp['chin']; c0, c1 = sp['cols']; H, W = a.shape[:2]
    op = a[..., 3] > 0
    cx = 15
    belt = sp['belt']
    # 색 뽑기 (정면 그림에서)
    from collections import Counter
    cc = Counter(tuple(int(v) for v in a[y, x, :3]) for y in range(chin + 5, ss['hand'] - 3) for x in range(2, 9) if a[y, x, 3] and _lum(a[y, x, :3]) > 35)
    top3 = [c for c, _ in cc.most_common(4)]
    cl = max(top3, key=_lum) if top3 else hexc(look.get('cloth', '#4a7ab0'))[:3]   # 소매에서 (밝은 쪽 기본색)
    cl2 = hexc(look.get('cloth2', '#e8d8a0'))[:3]
    skin = None
    from collections import Counter
    cnt = Counter(tuple(int(v) for v in a[y, x, :3]) for y in range(chin - 9, chin) for x in range(11, 21)
                  if a[y, x, 3] and _lum(a[y, x, :3]) > 110 and int(a[y, x, 0]) - int(a[y, x, 2]) > 30)
    skin = cnt.most_common(1)[0][0] if cnt else hexc(look.get('skin', SKIN))[:3]
    beltc = _mode(a, belt[:1], range(c0 + 1, c1), 0) if belt else None
    pa = _mode(a, range(ss['hem'] + 2, ss['shoe'] - 2), range(c0 + 1, c1), 30) if not ss.get('robe') and 'skirt' not in ss else None
    sk_c = _mode(a, range(ss['skirt'][0] + 4, ss['skirt'][1] - 2), range(c0 + 1, c1), 60) if 'skirt' in ss else None
    shoe = _mode(a, range(ss['shoe'] + 1, 55), range(6, 26), 25, 120) or (58, 42, 34)
    sash = hexc(look.get('sash', look.get('cloth2', '#e8d8a0')))[:3]
    f = Fig(W, H, seed=k); f.flat2 = True
    yy_bob = 0
    hem = ss['hem']; sh_top = ss['shoe']
    # ── 다리/치마 ──
    if 'skirt' in ss:
        s0, s1 = ss['skirt']
        toes = {0: [(cx + 1, 0)], 1: [(cx - 4, -1), (cx + 4, 0)], 2: [(cx + 4, 0), (cx - 4, -1)]}[fr]
        for i, (tx, tl) in enumerate(toes):
            m = f.E(tx - 3, s1 - 1 + tl, tx + 5, 56 + tl) & f.R(0, 0, W - 1, 55 + tl)
            f.part(m, _hexs(shoe), line='all', rel=-1 if (fr and i == 0) else None)
        sw = 1 if fr else 0
        sk = f.P([(cx - 5, s0), (cx + 5, s0), (cx + 7, s0 + 10), (cx + 8 + sw, s1), (cx - 7 - sw, s1), (cx - 6, s0 + 10)])
        f.part(sk, _hexs(sk_c), cyl=.4, line='all')
        for x in (cx - 3, cx + 1, cx + 4):
            f.lines(f.L([(x, s0 + 4), (x + (x - cx) * .3, s1 - 1)]) & sk & ~S(~sk, 0, 1), tone(_hexs(sk_c), -.2))
    else:
        top = (hem - 2) if not ss.get('robe') else 40
        pac = _hexs(pa) if pa else _hexs(tone(_hexs(cl), -.35))
        def leg(ax, knee, lift, rel=None, up=False):
            ky = (top + sh_top) // 2
            m = f.L([(cx, top + 1), (knee, ky), (ax, sh_top + lift)], 6) | f.E(cx - 4, top - 1, cx + 4, top + 4)
            m &= f.R(0, 0, W - 1, sh_top + lift)
            if up:
                sh = f.P([(ax - 3, sh_top + lift), (ax + 2, sh_top + lift), (ax + 4, sh_top + 5 + lift), (ax, sh_top + 6 + lift), (ax - 3, sh_top + 4 + lift)])
            else:
                sh = f.E(ax - 4, sh_top + 1 + lift, ax + 6, 57 + lift) & f.R(0, 0, W - 1, 55 + lift)
            f.part(sh, _hexs(shoe), line='all', rel=rel)
            f.part(m, pac, cyl=.4, line='all', rel=rel)
            f.part(m & f.R(0, sh_top - 2 + lift, W - 1, sh_top - 1 + lift), tone(pac, -.25), line='all', rel=rel)
            if not up: f.dot(ax + 3, sh_top + 3 + lift, tone(_hexs(shoe), .35))
        if fr == 0:
            leg(cx - 1, cx - 1, 0, rel=-1); leg(cx + 1, cx + 1, 0)
        elif fr == 1:
            leg(cx - 5, cx - 3, -2, rel=-1, up=True); leg(cx + 5, cx + 3, 0)
        else:
            leg(cx + 5, cx + 3, 0, rel=-1); leg(cx - 5, cx - 3, -2, up=True)
    # ── 몸통 ──
    tt = chin + 2
    fl = 2 if ss.get('robe') else (1 if 'skirt' not in ss else 0)
    if fr and ss.get('robe'): fl += 1
    bot = hem
    t = f.P([(cx - 4, tt), (cx + 3, tt), (cx + 6, tt + 3), (cx + 6, bot - 3), (cx + 5 + fl, bot), (cx - 5 - fl, bot), (cx - 5, tt + 3)])
    f.part(t, _hexs(cl), cyl=.3, line='all')
    if not ('skirt' in ss):
        f.part(t & f.R(0, bot - 1, W - 1, bot), _hexs(cl2), line='br')
    # 주름(정면처럼 진한 점)
    f.dots([(cx - 3, tt + 5), (cx - 3, tt + 6), (cx + 2, bot - 4), (cx + 3, bot - 3)], tone(_hexs(cl), -.3))
    # 깃: 앞쪽 가장자리를 따라 비스듬히
    k1 = f.L([(cx + 1, tt), (cx + 5, tt + 6)], 2) & t
    f.part(k1, _hexs(cl2), line='all')
    f.lines(f.L([(cx + 1, tt), (cx + 5, tt + 6)]) & k1, DONGJEONG)
    if ss.get('robe'):
        f.lines(f.L([(cx + 5, tt + 7), (cx + 6 + fl, bot - 1)]) & t, _hexs(cl2))
    if look.get('apron'):
        ap = f.P([(cx + 3, tt + 6), (cx + 7, tt + 6), (cx + 8, bot - 4), (cx + 4, bot - 4)])
        f.part(ap, '#7a5a3a', line='all')
    if 'skirt' in ss:     # 고름: 앞가슴에서 늘어짐
        f.part(f.E(cx + 3, tt + 6, cx + 6, tt + 9), _hexs(sash), line='all')
        f.part(f.P([(cx + 4, tt + 8), (cx + 6, tt + 8), (cx + 7, tt + 17), (cx + 5, tt + 17)]), _hexs(sash), line='all')
    else:
        for i, by in enumerate(belt):
            bm = (t | f.R(cx - 5, by, cx + 6, by)) & f.R(0, by, W - 1, by)
            f.part(bm, _hexs(beltc or tone(_hexs(cl), -.5)), line='all', flat=True)
        if belt:
            by = belt[0]
            f.part(f.R(cx + 4, by - 1, cx + 6, by + 1), _hexs(sash), line='all')
            f.part(f.P([(cx + 5, by + 1), (cx + 6.5, by + 1), (cx + 7, by + 6), (cx + 5.5, by + 6)]), _hexs(sash), line='all')
    if look.get('hipsword'):
        f.part(f.L([(cx - 2, (belt[0] if belt else tt + 9) + 1), (cx - 9, hem + 7)], 2), _hexs((42, 34, 40)), line='all')
        f.part(f.L([(cx - 1, (belt[0] if belt else tt + 9)), (cx + 2, (belt[0] if belt else tt + 9) - 3)], 2), _hexs((122, 80, 48)), line='all')
    if k == 2:   # 창: 몸 앞에
        f.part(f.R(cx + 7, 4, cx + 7, 55), _hexs((122, 80, 48)), line='all')
    # ── 가까운 팔 (몸 옆, 손은 엉덩이 높이) ──
    hy = ss['hand']
    swing = {0: 0, 1: -2, 2: 2}[fr] if k not in (2, 5) else 1
    hx = cx - 1 + swing
    arm = f.P([(cx - 3, tt), (cx + 2, tt), (cx + 2, tt + 3), (hx + 3, hy - 1), (hx - 3, hy - 1), (cx - 4, tt + 4)])
    f.part(arm, _hexs(cl), cyl=.4, line='all')
    f.lines(f.L([(cx, tt + 4), (hx + 1, hy - 4)]) & arm, tone(_hexs(cl), -.28))
    f.part(arm & f.R(0, hy - 2, W - 1, hy - 1), _hexs(cl2), line='all')
    hand = f.E(hx - 2, hy, hx + 2, hy + 3)
    f.part(hand, _hexs(skin), line='all')
    if k == 5:   # 짧은 칼
        f.part(f.R(hx, hy - 3, hx, hy - 1), '#7a5030', line='all')
        f.part(f.R(hx, hy + 3, hx + 1, hy + 12), '#b8bcc8', line='all')
    if k == 2:
        f.part(f.E(cx + 5, tt + 9, cx + 9, tt + 13), _hexs(skin), line='all')
    body = f.canvas(); outline(body, col=OUTLINE)
    out = body.a
    # ── 머리: 정면 머리 픽셀을 옮겨와 옆얼굴로 다시 칠함 ──
    head = np.zeros_like(a)
    head[:chin + 1] = a[:chin + 1]
    head[:chin + 1, :6] = 0; head[:chin + 1, 26:] = 0          # 양옆 비녀·장식 제거
    if k == 2: head[:chin + 1, 24:] = 0                        # 창은 몸쪽에서 다시 그림
    hop = head[..., 3] > 0
    # 얼굴 영역 (정면 피부 덩어리) → 앞쪽은 피부, 뒤쪽은 머리
    d = ((a[..., :3].astype(int) - np.array(skin[:3])) ** 2).sum(2)
    yy = np.mgrid[0:H, 0:W][0]
    lab, sizes = _components(op & (d < 60 ** 2) & (yy <= chin))
    face = lab == int(np.argmax(sizes)); fy = np.nonzero(face)[0]; ftop = fy.min()
    hair = hexc(look.get('hair', '#2a1c14'))
    hc = [tuple(int(v * f_) for v in hair[:3]) for f_ in (1.0, .78)]
    if _lum(hair) > 150: hc = [tuple(int(v * f_) for v in hair[:3]) for f_ in (1.0, .86)]
    B = cx - 1
    e0, e1 = ss['eye']
    for y in range(max(0, ftop - 1), chin + 1):
        xs = np.nonzero(hop[y, 6:26])[0] + 6
        if not len(xs): continue
        L_, R_ = xs.min(), xs.max()
        for x in range(L_ + 1, R_):
            fringe = y <= ftop and x <= R_ - 3
            if sp.get('guard') and x <= B:
                c = (98, 98, 106) if (y % 3) else (64, 64, 72)
            elif x <= B or fringe:
                c = hc[1] if (x >= B - 1 or y >= chin - 1) else hc[0]
                if k == 5 or k == 3 or sp.get('hair_top', 0) > 5 and y < sp['hair_top']: pass
            else:
                c = skin if x < R_ - 1 else tuple(int(v * .86) for v in skin)
            head[y, x, :3] = c; head[y, x, 3] = 255
        head[y, L_, :3] = OUTLINE; head[y, R_, :3] = OUTLINE
    # 턱: 앞쪽 아래를 살짝 깎음
    head[chin, B + 1:, 3] = 0
    for x in range(B + 1, 26):
        if head[chin - 1, x, 3]: head[chin, x, :3] = OUTLINE; head[chin, x, 3] = 255 if x < 23 else 0
    # 귀
    for y in range(e0 + 1, e0 + 4):
        head[y, B, :3] = skin; head[y, B + 1, :3] = skin
    head[e0 + 1, B - 1, :3] = OUTLINE; head[e0 + 2, B - 1, :3] = OUTLINE
    head[e0 + 2, B, :3] = tuple(int(v * .78) for v in skin)
    # 눈 (정면 오른눈 그대로 앞쪽으로)
    xs = np.nonzero(hop[e0, 6:26])[0] + 6; R_ = xs.max()
    ex = R_ - 5
    for y in range(e0, e1 + 1):
        for i, sx in enumerate((17, 18)):
            p = a[y, sx]
            if _lum(p[:3]) < 110: head[y, ex + i, :3] = p[:3]
    head[e0 - 2, ex, :3] = hc[0]; head[e0 - 2, ex + 1, :3] = hc[0]          # 눈썹
    # 코·입
    ny_ = e1 + 2
    xs2 = np.nonzero(hop[ny_, 6:26])[0] + 6; Rn = xs2.max()
    head[ny_, Rn, :3] = skin; head[ny_, Rn + 1, :3] = OUTLINE; head[ny_, Rn + 1, 3] = 255
    head[ny_ - 1, Rn + 1, :3] = OUTLINE; head[ny_ - 1, Rn + 1, 3] = 255
    head[ny_ + 2, Rn - 2, :3] = mix(_hexs(skin), '#7a2a20', .55)[:3]
    if k == 5:     # 복면: 코 아래 얼굴 앞쪽
        mc = a[19, 15, :3]
        for y in range(e1 + 1, chin + 1):
            for x in range(B + 1, 26):
                if head[y, x, 3] and tuple(head[y, x, :3]) != OUTLINE: head[y, x, :3] = mc
    if look.get('hat') == 'bun':
        im = Image.fromarray(head, 'RGBA'); dr = ImageDraw.Draw(im)
        dr.ellipse([5, chin - 7, 10, chin - 2], fill=hc[1] + (255,), outline=OUTLINE + (255,))
        dr.point([(7, chin - 6)], fill=tuple(min(255, v + 50) for v in hc[0]) + (255,))
        dr.line([(3, chin - 4), (6, chin - 4)], fill=(224, 184, 64, 255))
        dr.point([(2, chin - 5), (2, chin - 4)], fill=(224, 184, 64, 255))
        head = np.array(im)
    hm = head[..., 3] > 0
    out[hm] = head[hm]
    if look.get('beard'):
        im = Image.fromarray(out, 'RGBA'); dr = ImageDraw.Draw(im)
        dr.polygon([(B + 2, e1 + 2), (R_ - 1, e1 + 2), (R_ - 1, chin + 1), (R_ - 3, chin + 6), (B + 2, chin + 1)], fill=(236, 235, 230, 255), outline=OUTLINE + (255,))
        dr.line([(B + 4, e1 + 4), (B + 4, chin + 2)], fill=(196, 194, 186, 255))
        out = np.array(im)
    if k == 2:     # 창날·술 (정면 창 머리 픽셀)
        for y in range(0, 16):
            for x in range(24, 30):
                if a[y, x, 3]: out[y, x - 24 + cx + 5] = a[y, x]
    return out

def side_frames(look):
    k = tpl_for(look)
    a = recolor_tpl(load_tpl(k), k, look)
    frs = []
    for fr in range(3):
        n = side_native(a, k, look, fr)
        frs.append(tpl_place(tpl_upscale(n)))
    return frs


def char_sheet(look, name):
    sheet = Canvas(144, 288)
    ff = front_frames(look); bf = front_frames(look, back=True); sf = side_frames(look)
    for d in range(4):
        for fr in range(3):
            if d == 0: c = with_shadow(ff[fr])
            elif d == 3: c = with_shadow(bf[fr])
            elif d == 2: c = with_shadow(sf[fr])
            else: c = with_shadow(sf[fr][:, ::-1].copy())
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
            out.append(char_sheet(dict(base, hat='topknot', hipsword=True), 'player_m_%d' % i))
            out.append(char_sheet(dict(base, hat='bun', female=True), 'player_f_%d' % i))
        looks = json.load(open(os.path.join(ROOT, 'npc_looks.json')))
        for k, v in looks.items():
            if 'child' in k: v = dict(v, kid=True)   # 아이: 더 작고 짧은 머리
            out.append(char_sheet(v, 'npc_' + k))
    if which in ('all', 'mon'):
        for k, fn in MONS.items(): out.append(save_sheet([fn(0), fn(1)], 'mon/%s.png' % k))
    print('\n'.join(os.path.relpath(p) for p in out))
