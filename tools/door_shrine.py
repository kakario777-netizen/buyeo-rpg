"""수성당 문 여닫기: 원래 그림(문 활짝)에서 문짝을 떼어
 - godot/img/bld2/shrine_open.png : 문짝 없는 건물(방 안이 보임, 문짝 뒤 기둥은 옆 기둥 그림으로 메움)
 - godot/img/door/shrine.png     : 문짝만 9칸(닫힘 → 활짝), 앞 칸 뒤에 그려짐"""
import os, numpy as np
from PIL import Image
src = Image.open('godot/img/bld2/shrine.png').convert('RGBA'); A = np.array(src).astype(float); W = A.shape[1]
X0, X1 = 152, 195           # 왼 문짝: 바깥 끝 ~ 경첩
ty = lambda x: np.interp(x, [152, 160, 168, 194], [252, 252, 255, 263.5])      # 문짝 윗선·아랫선
by = lambda x: np.interp(x, [152, 160, 170, 194], [385, 385, 382, 374.5])
door = np.zeros_like(A)
for x in range(X0, X1): 
    y0, y1 = int(round(ty(x))), int(round(by(x))); door[y0:y1 + 1, x] = A[y0:y1 + 1, x]
base = A.copy()
prof = A[318:350, 90:118]                                    # 옆 기둥의 줄 없는 부분
for x in range(X0 - 1, X1):
    for y in range(int(round(ty(x))) - 1, int(round(by(x))) + 2):
        if x < 180:      # 기둥
            u = 90 + int((x - 151) / 29 * 27); v = 318 + (y * 7 + (y // 32) * 5) % 32 if False else 318 + abs((y % 62) - 31); c = A[min(349, v), u, :3].copy()
        else:            # 문틀
            t = (x - 180) / 15; c = np.array([118, 44, 36]) * (1.12 - .55 * t)
            if x in (180, 181, 194): c = np.array([44, 20, 20.])
            elif x == 183: c = np.array([158, 66, 50.])
        k = 1 - .45 * max(0, 1 - (y - 250) / 22)
        c = c * (1 - .38 * min(1, max(0, (y - 362) / 18)))
        base[y, x, :3] = c * k; base[y, x, 3] = 255
# 오른쪽은 좌우 대칭
AX = 480 - 1                                                 # 문 두 짝의 대칭 축: 152+328=480
for x in range(X0 - 1, X1): 
    y0, y1 = int(round(ty(x))) - 1, int(round(by(x))) + 2; base[y0:y1, 480 - x] = base[y0:y1, x]
os.makedirs('godot/img/door', exist_ok=True)
Image.fromarray(base.astype('uint8')).save('godot/img/bld2/shrine_open.png')
# ── 문짝은 새로 그림(정면으로 반듯하게) → 두께 있는 판을 원근에 맞춰 돌림 ──
import cv2
from PIL import ImageDraw, ImageFilter
PW, PH, TH, Q = 45, 127, 5, 8                                # 너비·높이·두께, Q배로 크게 그려서 줄임
OUT = (43, 19, 17)
def shade(c, k): return tuple(int(max(0, min(255, v * k))) for v in c)
def stud(d, x, y, r=2.3):
    x, y, r = x * Q, y * Q, r * Q
    d.ellipse([x - r * 1.25, y - r * 1.1, x + r * 1.25, y + r * 1.45], fill=(70, 24, 18)); d.ellipse([x - r, y - r, x + r, y + r], fill=(122, 82, 34))
    d.ellipse([x - r * .86, y - r * .92, x + r * .7, y + r * .62], fill=(201, 150, 72)); d.ellipse([x - r * .6, y - r * .7, x + r * .1, y - r * .05], fill=(252, 226, 158))
def ring(d, x, y):
    X, Y = x * Q, y * Q; B = lambda a, b, c, e, f: d.ellipse([X + a * Q, Y + b * Q, X + c * Q, Y + e * Q], fill=f)
    B(-4.6, -5.4, 4.6, 3.8, (62, 24, 16)); B(-4, -5, 4, 3, (128, 86, 36)); B(-3.4, -4.6, 3, 1.8, (206, 156, 78)); B(-2.2, -3.8, .4, -1.2, (252, 228, 164))
    for o, w, c in ((7.4, 3.4, (62, 24, 16)), (6.9, 2.4, (134, 90, 38)), (6.7, 1.3, (222, 174, 92))): d.ellipse([X - o * Q, Y - o * Q + 6 * Q, X + o * Q, Y + o * Q + 6 * Q], outline=c, width=int(w * Q))
def panel(outer):
    """왼쪽 문짝(왼쪽 = 경첩). outer=바깥 면(고리·금 장식), 아니면 안쪽 면(띠장)"""
    im = Image.new('RGB', (PW * Q, PH * Q), OUT); d = ImageDraw.Draw(im); R = np.random.RandomState(7); red = (184, 68, 50) if outer else (158, 58, 45)
    d.rectangle([Q, Q, PW * Q - Q - 1, PH * Q - Q - 1], fill=red)
    n = 5; w = (PW - 2) / n
    for i in range(n):                                       # 널빤지
        x0 = (1 + i * w) * Q; x1 = (1 + (i + 1) * w) * Q; c = shade(red, (1.0, 1.05, .97, 1.03, .98)[i]); d.rectangle([x0, Q, x1, PH * Q - Q], fill=c)
        d.rectangle([x0, Q, x0 + Q * .9, PH * Q - Q], fill=shade(c, 1.2)); d.rectangle([x1 - Q * .8, Q, x1, PH * Q - Q], fill=shade(c, .62))
        for _ in range(5): gx = R.uniform(x0 + Q * 1.5, x1 - Q * 1.5); y0 = R.uniform(0, PH - 30) * Q; d.line([gx, y0, gx + R.uniform(-3, 3), y0 + R.uniform(14, 40) * Q], fill=shade(c, .87), width=int(Q * .6))
    F = 3.2 * Q                                              # 테두리 나무
    for box, k in (([Q, Q, PW * Q - Q, Q + F], 1.22), ([Q, PH * Q - Q - F, PW * Q - Q, PH * Q - Q], .84), ([Q, Q, Q + F, PH * Q - Q], 1.12), ([PW * Q - Q - F, Q, PW * Q - Q, PH * Q - Q], .92)): d.rectangle(box, fill=shade(red, k))
    d.rectangle([Q + F, Q + F, PW * Q - Q - F, PH * Q - Q - F], outline=shade(red, .55), width=int(Q * .8))
    rows = (20, 64, 107)
    if not outer:
        for y in rows: d.rectangle([Q, (y - 5) * Q, PW * Q - Q, (y + 5) * Q], fill=shade(red, 1.12)); d.rectangle([Q, (y - 5) * Q, PW * Q - Q, (y - 4) * Q], fill=shade(red, 1.4)); d.rectangle([Q, (y + 4) * Q, PW * Q - Q, (y + 5.6) * Q], fill=shade(red, .5))
    for y in (20, 107): [stud(d, x, y) for x in (9.5, 18.2, 26.8, 35.5)]
    if outer:
        [stud(d, x, 60) for x in (9.5, 18.2)]
        for top in (1, 0):                                   # 금 모서리 장식(경첩 쪽 위아래)
            for o, c in ((0, (70, 34, 18)), (.9, (214, 164, 88)), (2.2, (184, 130, 62))):
                a = 1 + o * .4; e = 12 - o; P = [(a, a), (e + 2, a), (e + 2, 5.5 - o * .5), (8.5 - o * .5, 6 - o * .3), (6 - o * .3, 9 - o * .4), (6 - o * .5, e + 5), (a, e + 5)]
                d.polygon([(x * Q, (y if top else PH - y) * Q) for x, y in P], fill=c)
            stud(d, 3.8, 4 if top else PH - 4, 1.2)
        ring(d, 35.5, 57)
    else: [stud(d, x, 64) for x in (9.5, 18.2, 26.8)]; ring(d, 36.5, 60)
    a = np.array(im).astype(float); a *= R.normal(1, .022, (PH, PW)).repeat(Q, 0).repeat(Q, 1)[..., None]      # 건물 그림의 결과 맞춤
    a *= np.linspace(.9, 1.06, PH * Q)[::-1, None, None]; return np.dstack([a.clip(0, 255), np.full(a.shape[:2], 255.)]).astype('uint8')
OF, IF = panel(True), panel(False); EF = np.zeros((PH * Q, TH * Q, 4), 'uint8'); EF[:] = (112, 40, 32, 255); EF[:, :Q] = (60, 24, 20, 255); EF[:, -Q:] = (74, 28, 24, 255); EF[:Q] = EF[-Q:] = (43, 19, 17, 255)
CX, CY, CW, CH = 140, 236, 200, 156; S4 = 4; D = 430.; EX, EY = 240., 312.                                   # 보는 거리와 눈높이
def proj(x, y, z): s = D / (D - z); return ((EX + (x - EX) * s - CX) * S4, (EY + (y - EY) * s - CY) * S4)
def leaf(a):
    r = np.radians(a); u = np.array([np.cos(r), np.sin(r)]); nv = np.array([-np.sin(r), np.cos(r)])          # u=문짝 방향, nv=바깥 면 쪽
    H = np.array([195., 0.]); y0, y1 = 250., 377.; can = np.zeros((CH * S4, CW * S4, 4), 'float32')
    def quad(tex, p, q, k):
        P = np.float32([proj(p[0], y0, p[1]), proj(q[0], y0, q[1]), proj(q[0], y1, q[1]), proj(p[0], y1, p[1])]); area = (P[1] - P[0])[0]
        if area <= .5: return
        h, w = tex.shape[:2]; t = tex.astype('float32').copy(); t[..., :3] *= k; t[..., :3] *= t[..., 3:] / 255
        M = cv2.getPerspectiveTransform(np.float32([[0, 0], [w, 0], [w, h], [0, h]]), P)
        sx = max(1, w / max(1, area)); t = cv2.blur(t, (int(sx) | 1, 1)) if sx > 1.5 else t
        o = cv2.warpPerspective(t, M, (CW * S4, CH * S4), flags=cv2.INTER_LINEAR); al = o[..., 3:] / 255; can[:] = o + can * (1 - al)
    A0, A1 = H, H + u * PW; B0, B1 = H - nv * TH, H + u * PW - nv * TH                                       # 바깥 면 / 안쪽 면
    if a < 90: quad(OF, A0, A1, 1 - .26 * np.sin(r)); quad(EF, A1, B1, .8); quad(EF, B1, A1, .8)
    else: quad(IF[:, ::-1], B1, B0, .80 + .2 * (a - 90) / 60); quad(EF, A1, B1, .95); quad(EF, B1, A1, .95)
    o = cv2.resize(can, (CW, CH), interpolation=cv2.INTER_AREA); al = o[..., 3:4] / 255; rgb = np.where(al > 0, o[..., :3] / np.maximum(al, .01), 0)
    return np.dstack([rgb, np.where(o[..., 3] > 110, 255, 0)]).clip(0, 255).astype('uint8')
N = 15; sheet = Image.new('RGBA', (CW * N, CH))
for n in range(N):
    L = leaf(150 * n / (N - 1)); M = np.zeros_like(L); M[:, 1:] = L[:, 1:][:, ::-1]                          # 축 x=240 → 칸 안에서 100
    c = Image.fromarray(L); c.alpha_composite(Image.fromarray(M)); sheet.paste(c, (n * CW, 0))
sheet.save('godot/img/door/shrine.png')
S = Image.new('RGB', (2000, 990), (120, 150, 80)); b = Image.open('godot/img/bld2/shrine_open.png').crop((CX, CY, CX + CW, CY + CH))
for k, n in enumerate(range(N)):
    c = b.copy(); c.alpha_composite(sheet.crop((n * CW, 0, n * CW + CW, CH))); S.paste(c.resize((400, 312), 0), (k % 5 * 400, k // 5 * 330))
S.save('/home/claude/ds.png')
