"""부여전기 아트 파이프라인 공용 도구 (모든 그림 스크립트가 이걸 씀)

규칙 요약 (자세한 건 STYLE.md):
- 해상도: 타일 1칸 = 48px (예전 16px의 3배). 그림은 게임에서 1:1로 그려짐.
- 픽셀아트: 블러/안티앨리어싱 없음. 색은 2~4단 명암 + 하이라이트. 빛은 왼쪽 위에서.
- 외곽선: 검정 대신 '그 색의 진한 버전'(shade(c,-0.55))을 1px. outline() 사용.
- 질감: noise()로 얼룩/결을 넣어 단색 면이 없게.
"""
import numpy as np
from PIL import Image
import os, math, random

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(ROOT, '..', 'godot', 'img')
T = 48

def hexc(h):
    h = h.lstrip('#');
    if len(h) == 3: h = ''.join(c * 2 for c in h)
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), 255)

def shade(c, f):
    """f<0 어둡게, f>0 밝게 (-1..1)"""
    if isinstance(c, str): c = hexc(c)
    r, g, b = c[:3]
    if f < 0: m = lambda v: max(0, min(255, round(v * (1 + f))))
    else: m = lambda v: max(0, min(255, round(v + (255 - v) * f)))
    return (m(r), m(g), m(b), c[3] if len(c) > 3 else 255)

def mix(a, b, t):
    if isinstance(a, str): a = hexc(a)
    if isinstance(b, str): b = hexc(b)
    return tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(3)) + (255,)

class Canvas:
    """RGBA 캔버스. 좌표는 픽셀."""
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.a = np.zeros((h, w, 4), np.uint8)
    def px(self, x, y, c):
        x, y = int(x), int(y)
        if 0 <= x < self.w and 0 <= y < self.h:
            if isinstance(c, str): c = hexc(c)
            if len(c) == 3: c = tuple(c) + (255,)
            if c[3] == 255: self.a[y, x] = c
            elif c[3] > 0:
                al = c[3] / 255; o = self.a[y, x].astype(float)
                na = al + o[3] / 255 * (1 - al)
                if na <= 0: return
                rgb = (np.array(c[:3]) * al + o[:3] * (o[3] / 255) * (1 - al)) / na
                self.a[y, x] = list(rgb.round().astype(int)) + [round(na * 255)]
    def get(self, x, y):
        x, y = int(x), int(y)
        if 0 <= x < self.w and 0 <= y < self.h: return tuple(int(v) for v in self.a[y, x])
        return (0, 0, 0, 0)
    def rect(self, x, y, w, h, c):
        if isinstance(c, str): c = hexc(c)
        x0, y0, x1, y1 = max(0, int(x)), max(0, int(y)), min(self.w, int(x + w)), min(self.h, int(y + h))
        if x1 <= x0 or y1 <= y0: return
        if len(c) == 4 and c[3] < 255:
            for yy in range(y0, y1):
                for xx in range(x0, x1): self.px(xx, yy, c)
        else: self.a[y0:y1, x0:x1] = c[:3] + (255,) if len(c) == 3 else c
    def ellipse(self, cx, cy, rx, ry, c):
        for y in range(int(cy - ry - 1), int(cy + ry + 2)):
            for x in range(int(cx - rx - 1), int(cx + rx + 2)):
                dx, dy = (x + .5 - cx) / max(rx, .01), (y + .5 - cy) / max(ry, .01)
                if dx * dx + dy * dy <= 1: self.px(x, y, c)
    def poly(self, pts, c):
        """채운 다각형"""
        ys = [p[1] for p in pts]
        for y in range(int(min(ys)), int(max(ys)) + 1):
            xs = []; n = len(pts)
            for i in range(n):
                (x0, y0), (x1, y1) = pts[i], pts[(i + 1) % n]
                if (y0 <= y + .5 < y1) or (y1 <= y + .5 < y0):
                    xs.append(x0 + (y + .5 - y0) * (x1 - x0) / (y1 - y0))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                for x in range(int(round(xs[i])), int(round(xs[i + 1]))): self.px(x, y, c)
    def line(self, x0, y0, x1, y1, c, w=1):
        n = int(max(abs(x1 - x0), abs(y1 - y0))) + 1
        for i in range(n + 1):
            t = i / max(n, 1); x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
            self.rect(round(x - (w - 1) / 2), round(y - (w - 1) / 2), w, w, c)
    def paste(self, other, x, y):
        for yy in range(other.h):
            for xx in range(other.w):
                c = other.a[yy, xx]
                if c[3]: self.px(x + xx, y + yy, tuple(int(v) for v in c))
    def img(self): return Image.fromarray(self.a, 'RGBA')
    def save(self, rel):
        p = os.path.join(OUT, rel); os.makedirs(os.path.dirname(p), exist_ok=True); self.img().save(p, optimize=True)
        return p
    def flip(self):
        c = Canvas(self.w, self.h); c.a = self.a[:, ::-1].copy(); return c

def outline(cv, col=None, f=-0.55, diag=False):
    """불투명 픽셀 바깥쪽 1px 외곽선. col 없으면 인접 픽셀 색의 진한 버전."""
    a = cv.a; al = a[:, :, 3] > 0; out = a.copy()
    H, W = al.shape
    nb = [(1, 0), (-1, 0), (0, 1), (0, -1)] + ([(1, 1), (-1, -1), (1, -1), (-1, 1)] if diag else [])
    for y in range(H):
        for x in range(W):
            if al[y, x]: continue
            for dx, dy in nb:
                xx, yy = x + dx, y + dy
                if 0 <= xx < W and 0 <= yy < H and al[yy, xx]:
                    c = col if col else shade(tuple(int(v) for v in a[yy, xx]), f)
                    if isinstance(c, str): c = hexc(c)
                    out[y, x] = c[:3] + (255,); break
    cv.a = out

def inner_light(cv, hi=0.18, lo=-0.22):
    """불투명 영역 안쪽 가장자리: 왼쪽/위는 밝게, 오른쪽/아래는 어둡게 (입체감)"""
    a = cv.a; al = a[:, :, 3] > 0; H, W = al.shape; out = a.copy()
    for y in range(H):
        for x in range(W):
            if not al[y, x]: continue
            c = tuple(int(v) for v in a[y, x])
            if (x == 0 or not al[y, x - 1]) or (y == 0 or not al[y - 1, x]): out[y, x] = shade(c, hi)
            elif (x == W - 1 or not al[y, x + 1]) or (y == H - 1 or not al[y + 1, x]): out[y, x] = shade(c, lo)
    cv.a = out

# ───── 잡음 (이음매 없는 타일용 period 지원) ─────
def value_noise(w, h, cell, seed=0, period=None):
    rng = np.random.default_rng(seed)
    gw, gh = (period or w) // cell + 2, (period or h) // cell + 2
    g = rng.random((gh, gw))
    if period:  # 이음매 없게
        pw, ph = period // cell, period // cell
        g = g[:ph, :pw]; g = np.pad(g, ((0, 2), (0, 2)), mode='wrap')
    ys, xs = np.mgrid[0:h, 0:w].astype(float)
    fx, fy = xs / cell, ys / cell
    if period: fx %= period / cell; fy %= period / cell
    i, j = fx.astype(int), fy.astype(int); u, v = fx - i, fy - j
    u, v = u * u * (3 - 2 * u), v * v * (3 - 2 * v)
    a = g[j, i] * (1 - u) * (1 - v) + g[j, i + 1] * u * (1 - v) + g[j + 1, i] * (1 - u) * v + g[j + 1, i + 1] * u * v
    return a

def fbm(w, h, cell=32, octaves=4, seed=0, period=None):
    tot, amp, s = 0, 1, 0
    for o in range(octaves):
        c = max(1, cell >> o)
        if period and period % c: c = max(1, c)
        tot = tot + value_noise(w, h, c, seed + o * 17, period) * amp; s += amp; amp *= .5
    return tot / s

def ramp(t, cols):
    """t(0..1 배열) → 색 단계(cols 리스트) 로 양자화. 픽셀아트 느낌."""
    cols = [hexc(c) if isinstance(c, str) else c for c in cols]
    idx = np.clip((t * len(cols)).astype(int), 0, len(cols) - 1)
    arr = np.array(cols, np.uint8)
    return arr[idx]

def bayer(w, h):
    m = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16
    return np.tile(m, (h // 4 + 1, w // 4 + 1))[:h, :w]

def from_array(arr):
    c = Canvas(arr.shape[1], arr.shape[0]); c.a = arr.astype(np.uint8); return c

def save_sheet(frames, rel, cols=None):
    """같은 크기 프레임들을 가로(또는 cols열 격자)로 붙여 저장"""
    cols = cols or len(frames); rows = math.ceil(len(frames) / cols)
    fw, fh = frames[0].w, frames[0].h; sh = Canvas(fw * cols, fh * rows)
    for i, f in enumerate(frames): sh.a[(i // cols) * fh:(i // cols + 1) * fh, (i % cols) * fw:(i % cols + 1) * fw] = f.a
    return sh.save(rel)
