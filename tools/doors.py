"""들어갈 수 있는 건물의 문 여닫기 그림(수성당은 door_shrine.py).
 godot/img/bld2/<건물>_open.png : 문짝·발·천막을 뗀 건물 / godot/img/door/<건물>.png : 움직이는 것만 15칸
 마지막에 godot/data/doors.json(문 자리·문지방·크기·빠르기)도 씀"""
import sys, json, numpy as np, cv2; sys.path.insert(0, 'tools')
from PIL import Image, ImageDraw
import door_shrine as ds
from door_shrine import shade, stud, ring
Q = 8; N = 15; S4 = 4; D = 430.; TH = 5
RED, WOOD, STO = (166, 62, 48), (172, 106, 62), (188, 116, 64)
def iron(d, x, y, r=2.2):
    x, y, r = x * Q, y * Q, r * Q
    d.ellipse([x - r * 1.2, y - r, x + r * 1.2, y + r * 1.45], fill=(52, 24, 18)); d.ellipse([x - r, y - r, x + r, y + r], fill=(58, 54, 58)); d.ellipse([x - r * .7, y - r * .8, x + r * .3, y + r * .1], fill=(126, 122, 126)); d.ellipse([x - r * .5, y - r * .65, x, y - r * .2], fill=(196, 190, 190))
def panel(PW, PH, red, outer, style='plank', knob=iron, n=5):
    W, H = int(PW * Q), int(PH * Q); im = Image.new('RGB', (W, H), (43, 19, 17)); d = ImageDraw.Draw(im); R = np.random.RandomState(5); red = red if outer else shade(red, .87); w = (PW - 2) / n
    d.rectangle([Q, Q, W - Q, H - Q], fill=red)
    for i in range(n):
        x0 = (1 + i * w) * Q; x1 = (1 + (i + 1) * w) * Q; c = shade(red, (1.0, 1.06, .96, 1.03, .98, 1.04, .97)[i % 7]); d.rectangle([x0, Q, x1, H - Q], fill=c)
        d.rectangle([x0, Q, x0 + Q * .9, H - Q], fill=shade(c, 1.18)); d.rectangle([x1 - Q * .8, Q, x1, H - Q], fill=shade(c, .62))
        for _ in range(5): gx = R.uniform(x0 + Q * 1.5, x1 - Q * 1.5); y0 = R.uniform(0, PH * .8) * Q; d.line([gx, y0, gx + R.uniform(-3, 3), y0 + R.uniform(12, 34) * Q], fill=shade(c, .87), width=int(Q * .6))
    F = 3.2 * Q
    for box, k in (([Q, Q, W - Q, Q + F], 1.2), ([Q, H - Q - F, W - Q, H - Q], .84), ([Q, Q, Q + F, H - Q], 1.1), ([W - Q - F, Q, W - Q, H - Q], .92)): d.rectangle(box, fill=shade(red, k))
    d.rectangle([Q + F, Q + F, W - Q - F, H - Q - F], outline=shade(red, .55), width=int(Q * .8))
    if style == 'lattice':                                   # 정림사: 위는 창살, 아래는 연꽃 판
        x0, x1, y0, y1 = 10, PW - 10, 14, PH * .60; d.rectangle([0 + Q, Q, W - Q, H - Q], fill=red)
        for box, k in (([Q, Q, W - Q, Q * 2.2], 1.3), ([Q, Q, Q * 2.2, H - Q], 1.18), ([W - Q * 2.4, Q, W - Q, H - Q], .7), ([Q, H - Q * 2.4, W - Q, H - Q], .62)): d.rectangle(box, fill=shade(red, k))
        d.rectangle([(x0 - 2) * Q, (y0 - 2) * Q, (x1 + 2) * Q, (y1 + 2) * Q], fill=shade(red, .5)); d.rectangle([x0 * Q, y0 * Q, x1 * Q, y1 * Q], fill=(244, 226, 200) if outer else (214, 188, 156))
        nx = 6; ny = 9
        for i in range(1, nx): x = x0 + (x1 - x0) * i / nx; d.rectangle([(x - .7) * Q, y0 * Q, (x + .7) * Q, y1 * Q], fill=shade(red, .72))
        for i in range(1, ny): y = y0 + (y1 - y0) * i / ny; d.rectangle([x0 * Q, (y - .7) * Q, x1 * Q, (y + .7) * Q], fill=shade(red, .72))
        a, b = PH * .69, PH * .90; d.rectangle([(x0 - 2) * Q, (a - 2) * Q, (x1 + 2) * Q, (b + 2) * Q], fill=shade(red, .5)); d.rectangle([x0 * Q, a * Q, x1 * Q, b * Q], fill=(70, 100, 82)); d.rectangle([(x0 + 1.5) * Q, (a + 1.5) * Q, (x1 - 1.5) * Q, (b - 1.5) * Q], outline=(106, 134, 104), width=Q)
        cx, cy = (x0 + x1) / 2, (a + b) / 2 + 4
        for ang, L, c in ((-74, 11, (208, 112, 104)), (74, 11, (208, 112, 104)), (-46, 11.5, (226, 138, 122)), (46, 11.5, (226, 138, 122)), (-20, 12, (240, 164, 140)), (20, 12, (240, 164, 140)), (0, 12.5, (250, 194, 160))):
            t = np.radians(ang); u = np.array([np.sin(t), -np.cos(t)]); v = np.array([u[1], -u[0]]); P = [np.array([cx, cy]) + u * L * s + v * 3.1 * np.sin(np.pi * s ** .8) * g for g, S in ((1, np.linspace(0, 1, 12)), (-1, np.linspace(1, 0, 12))) for s in S]
            d.polygon([tuple(p * Q) for p in P], fill=c, outline=(130, 56, 56))
        d.ellipse([(cx - 2) * Q, (cy - 3) * Q, (cx + 2) * Q, cy * Q], fill=(236, 190, 96))
    else:
        rows = (PH * .15, PH * .5, PH * .85); xs = [7.5 + (PW - 15) * i / 3 for i in range(4)]
        if not outer:
            for y in rows: d.rectangle([Q, (y - 4.5) * Q, W - Q, (y + 4.5) * Q], fill=shade(red, 1.12)); d.rectangle([Q, (y - 4.5) * Q, W - Q, (y - 3.6) * Q], fill=shade(red, 1.4)); d.rectangle([Q, (y + 3.6) * Q, W - Q, (y + 5) * Q], fill=shade(red, .5))
        for y in (rows[0], rows[2]): [knob(d, x, y) for x in xs]
        [knob(d, x, rows[1]) for x in xs[:2]]
    if outer:
        for top in (1, 0):
            for o, c in ((0, (70, 34, 18)), (.9, (214, 164, 88)), (2.2, (184, 130, 62))):
                a = 1 + o * .4; e = 11 - o; P = [(a, a), (e + 2, a), (e + 2, 5.2 - o * .5), (8 - o * .5, 5.6 - o * .3), (5.6 - o * .3, 8.4 - o * .4), (5.6 - o * .5, e + 4), (a, e + 4)]
                d.polygon([(x * Q, (y if top else PH - y) * Q) for x, y in P], fill=c)
            stud(d, 3.6, 3.8 if top else PH - 3.8, 1.2)
    ring(d, PW - 8.6, PH * .47)
    a = np.array(im).astype(float); h, w_ = a.shape[:2]; no = np.kron(R.normal(1, .022, (h // Q + 1, w_ // Q + 1)), np.ones((Q, Q)))[:h, :w_]; a *= no[..., None]; a *= np.linspace(1.06, .9, h)[:, None, None]
    return np.dstack([a.clip(0, 255), np.full((h, w_), 255.)]).astype('uint8')
def leaf(a, OF, IF, hx, y0, y1, PW, eye, rect):
    CX, CY, CW, CH = rect; EF = np.zeros((int((y1 - y0) * Q), TH * Q, 4), 'uint8'); EF[:] = tuple(int(v * .62) for v in OF[OF.shape[0] // 2, OF.shape[1] // 2, :3]) + (255,); EF[:, :Q] = EF[:, -Q:] = (50, 22, 18, 255); EF[:Q] = EF[-Q:] = (43, 19, 17, 255)
    def proj(x, y, z): s = D / (D - z); return ((eye[0] + (x - eye[0]) * s - CX) * S4, (eye[1] + (y - eye[1]) * s - CY) * S4)
    r = np.radians(a); u = np.array([np.cos(r), np.sin(r)]); nv = np.array([-np.sin(r), np.cos(r)]); H = np.array([float(hx), 0.]); can = np.zeros((CH * S4, CW * S4, 4), 'float32')
    def quad(tex, p, q, k):
        P = np.float32([proj(p[0], y0, p[1]), proj(q[0], y0, q[1]), proj(q[0], y1, q[1]), proj(p[0], y1, p[1])]); area = (P[1] - P[0])[0]
        if area <= .5: return
        h, w = tex.shape[:2]; t = tex.astype('float32').copy(); t[..., :3] *= k; sx = max(1, w / max(1, area)); t = cv2.blur(t, (int(sx) | 1, 1)) if sx > 1.5 else t
        o = cv2.warpPerspective(t, cv2.getPerspectiveTransform(np.float32([[0, 0], [w, 0], [w, h], [0, h]]), P), (CW * S4, CH * S4), flags=cv2.INTER_LINEAR); al = o[..., 3:] / 255; can[:] = o + can * (1 - al)
    A0, A1 = H, H + u * PW; B0, B1 = H - nv * TH, H + u * PW - nv * TH
    if a < 90: quad(OF, A0, A1, 1 - (.26 if a >= 0 else .5) * abs(np.sin(r))); quad(EF, A1, B1, .8); quad(EF, B1, A1, .8)
    else: quad(IF[:, ::-1], B1, B0, .80 + .2 * (a - 90) / 60); quad(EF, A1, B1, .95); quad(EF, B1, A1, .95)
    o = cv2.resize(can, (CW, CH), interpolation=cv2.INTER_AREA); al = o[..., 3:4] / 255; rgb = np.where(al > 0, o[..., :3] / np.maximum(al, .01), 0)
    return np.dstack([rgb, np.where(o[..., 3] > 110, 255, 0)]).clip(0, 255).astype('uint8')
def load(k): return np.array(Image.open(f'godot/img/bld2/{k}.png').convert('RGBA'))
def save(k, base, frames, rect):
    Image.fromarray(base.clip(0, 255).astype('uint8')).save(f'godot/img/bld2/{k}_open.png'); CX, CY, CW, CH = rect; sh = Image.new('RGBA', (CW * len(frames), CH))
    for i, f in enumerate(frames): sh.paste(Image.fromarray(f), (i * CW, 0))
    sh.save(f'godot/img/door/{k}.png')
def mirror(L, su, CX):                                       # 축 su/2 로 좌우 대칭
    M = np.zeros_like(L)
    for i in range(L.shape[1]):
        j = su - (CX + i) - CX
        if 0 <= j < L.shape[1]: M[:, j] = L[:, i]
    return M
def over(a, b): al = b[..., 3:] > 0; return np.where(al, b, a)
META = {'shrine': dict(rect=[140, 236, 200, 156], open=[195, 250, 90, 126], sill=377, n=15, k=.74, spd=1.0)}
def swing(k, top, bot, op, su, col, wall, style='plank', knob=iron, floor=True, front=None, kk=.7, spd=1.0):
    A = load(k).astype(float); B = A.copy(); x0, y0, x1, y1 = op; xs0 = int(top[0][0]); jamb = 13; R = np.random.RandomState(3)
    for x in range(xs0 - 1, x0 + 1):                         # 문짝 뒤에 가려졌던 벽
        a = np.interp(x, *zip(*top)) - 1; b = np.interp(x, *zip(*bot)) + 1.5
        for y in range(int(a), int(b) + 1):
            m = min(2 * x0 + 1 - x, x1 - 2)
            if front is not None and front[y, x]: pass
            if y < y0 or (floor and y > y1): c = A[y, m, :3].copy()
            elif x >= x0 - jamb: t = (x - x0 + jamb) / jamb; c = np.array(shade(wall, 1.1 - .5 * t)); c = np.array(shade(wall, .36)) if x - x0 + jamb in (0, 1, jamb) else (np.array(shade(wall, 1.35)) if x - x0 + jamb == 3 else c)
            else: p = (x - xs0) % 9; c = np.array(shade(wall, .82 + .1 * ((x - xs0) // 9 % 2))) * (.6 if p == 0 else (1.15 if p == 1 else 1)); c = c * (1 + .05 * np.sin(x * 2.4) + .02 * np.sin(y * .13 + x * 1.7))
            if y0 <= y: c = c * (1 - .42 * max(0, 1 - (y - y0) / 20))
            B[y, x, :3] = c; B[y, x, 3] = 255
            X = su - x
            if 0 <= X < B.shape[1]: B[y, X, :3] = c; B[y, X, 3] = 255
    PW = (x1 - x0) / 2; PH = y1 - y0 + 1; CX = xs0 - 14; CW = su - 2 * CX; CY = y0 - 16; CH = min(A.shape[0], y1 + 20) - CY; rect = (CX, CY, CW, CH); OF, IF = panel(PW, PH, col, True, style, knob), panel(PW, PH, col, False, style, knob); fr = []
    for n in range(N):
        L = leaf(150 * n / (N - 1), OF, IF, x0, y0, y1 + 1, PW, (su / 2, (y0 + y1) / 2), rect); f = over(L, mirror(L, su, CX))
        if front is not None:                                # 주막 앞 천: 문·사람보다 앞, 문이 움직일 때 살랑
            F = np.zeros_like(f); sw = 2.2 * np.sin(n / (N - 1) * np.pi * 2)
            for y in range(CY, CY + CH):
                s = int(round(sw * max(0, (y - y0) / 26))); row = np.where(front[y, CX:CX + CW, None], A[y, CX:CX + CW], 0); F[y - CY] = np.roll(row, s, 0)
            f = over(f, F.astype('uint8'))
        fr.append(f)
    if front is not None:
        ff = cv2.dilate(front.astype('uint8'), np.ones((3, 3))).astype(bool) & (np.arange(A.shape[0])[:, None] > 177); B[ff, :3] = np.array([34, 24, 22]); side = ff & ((np.arange(A.shape[1])[None] < x0 - 1) | (np.arange(A.shape[1])[None] > x1 + 1)); B[side, :3] = np.array(shade(wall, .5))
    if False: bg = A[206:212, :, :3].mean(0) * .8; f0 = front & (np.arange(A.shape[1])[None] >= x0) & (np.arange(A.shape[1])[None] <= x1) & (np.arange(A.shape[0])[:, None] >= y0); B[f0, :3] = np.array([34, 24, 22])
    save(k, B, fr, rect); META[k] = dict(rect=list(rect), open=[x0, y0, x1 - x0, y1 - y0], sill=y1, n=N, k=kk, spd=spd)
swing('hall', [(349, 273), (358, 274), (396, 283)], [(349, 392), (358, 392), (396, 382)], (396, 280, 469, 381), 865, RED, (112, 42, 35), kk=.62)
T = load('tavern'); fm = np.zeros(T.shape[:2], bool)
for a, b in ((291, 319), (320, 340), (341, 361), (362, 391)):
    for x in range(a, b + 1): fm[176:int(round(197 + 8.6 * np.sin(np.pi * (x - a + .5) / (b - a + 1)) ** .6)), x] = True
swing('tavern', [(270, 191), (285, 192), (305, 202)], [(270, 307), (280, 306), (305, 299)], (305, 189, 377, 299), 682, WOOD, (112, 66, 42), front=fm, kk=.68, spd=.66)
swing('storage', [(159, 152), (170, 152), (201, 160)], [(159, 257), (170, 257), (201, 249)], (201, 151, 279, 250), 480, STO, (120, 72, 44), floor=False, kk=.62, spd=.66)
swing('temple', [(328, 241), (337, 242), (379, 250)], [(328, 378), (337, 378), (379, 372)], (379, 249, 486, 371), 865, RED, (124, 46, 38), style='lattice', kk=.74)
# ── 일관대: 돌 아치 안쪽으로 열리는 문 ──
A = load('observatory').astype(float); Y, X = np.mgrid[0:A.shape[0], 0:A.shape[1]]; lum = A[..., :3].mean(-1); sat = A[..., 0] - A[..., 2]
geo = (Y < 660) & (X > 181) & (X < 302) & ((Y >= 580) | (((X - 241.5) / 60) ** 2 + ((Y - 580) / 56) ** 2 < 1)); arch = geo & ~((lum > 92) & (sat < 45) & ((Y < 655)))
arch = cv2.morphologyEx(cv2.morphologyEx(arch.astype('uint8'), cv2.MORPH_CLOSE, np.ones((5, 5))), cv2.MORPH_OPEN, np.ones((5, 5))).astype(bool) & (Y < 656); arch |= (Y > 600) & (Y < 656) & (X >= 184) & (X <= 299); ys, xs = np.where(arch); x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max(); print('일관대 문', x0, x1, y0, y1)
B = A.copy(); mid = (x0 + x1) // 2; leafpx = arch & (abs(X - mid) > (x1 - x0) / 2 - 18)
for y, x in zip(*np.where(leafpx)): sx = x + 22 if x < mid else x - 22; B[y, x, :3] = A[y, sx, :3] * .8
PW = (x1 - x0) / 2; rect = (int(x0) - 6, int(y0) - 6, int(x1 - x0) + 12, int(y1 - y0) + 12); OF, IF = panel(PW, y1 - y0 + 1, (134, 72, 48), True, knob=iron, n=6), None; fr = []
for n in range(N):
    L = leaf(-78 * n / (N - 1), OF, OF, x0, y0, y1 + 1, PW, (mid, (y0 + y1) / 2 + 10), rect); f = over(L, mirror(L, int(x0 + x1), rect[0])); f[~arch[rect[1]:rect[1] + rect[3], rect[0]:rect[0] + rect[2]]] = 0; fr.append(f)
save('observatory', B, fr, rect); META['observatory'] = dict(rect=list(rect), open=[int(x0), int(y0), int(x1 - x0), int(y1 - y0)], sill=int(y1), n=N, k=.72, spd=1.0)
# ── 가게: 대나무 발이 말려 올라감 ──
A = load('shop'); B = A.copy().astype(float); x0, x1 = 180, 306; r0, r1 = 180, 195
for y in range(r0 - 1, r1 + 1):
    for x in range(x0, x1): B[y, x, :3] = A[196 + (r1 - y) % 14, min(max(x, 189), 297), :3] if 187 <= x <= 298 else A[198, x, :3]
rect = (176, 150, 134, 112); fr = []; roll = A[r0:r1, x0:x1].copy(); bam = (roll[..., 0].astype(int) - roll[..., 2] > 45) | (roll[..., :3].mean(-1) > 105); bam = cv2.dilate(cv2.morphologyEx(bam.astype('uint8'), cv2.MORPH_CLOSE, np.ones((5, 5))), np.ones((3, 3))).astype(bool); roll[~bam] = 0; slat = A[160:178, 183:304]
for n in range(N):
    f = np.zeros((112, 134, 4), 'uint8'); sh = int(round(58 * (1 - n / (N - 1)))); h = int(round(15 - 5 * sh / 58))
    for y in range(sh + 3): t = 178 + y - 150; f[t, 183 - 176:304 - 176] = slat[y % 18]
    rr = cv2.resize(roll, (x1 - x0, h), interpolation=cv2.INTER_NEAREST); t = r0 + sh - 150; f[t:t + h, x0 - 176:x1 - 176] = over(f[t:t + h, x0 - 176:x1 - 176], rr); fr.append(f)
save('shop', B, fr, rect); META['shop'] = dict(rect=list(rect), open=[190, 180, 107, 106], sill=284, n=N, k=.64, spd=.66)
# ── 은신처: 천막이 양옆으로 걷힘 ──
A = load('hideout'); a = A.astype(int); Y, X = np.mgrid[0:A.shape[0], 0:A.shape[1]]; lum = a[..., :3].mean(-1)
def poly(P): m = np.zeros(A.shape[:2], 'uint8'); cv2.fillPoly(m, [np.int32(P)], 1); return m.astype(bool)
cl = poly([(173, 175), (255, 175), (253, 186), (250, 197), (240, 218), (226, 235), (209, 248), (196, 259), (184, 267), (175, 274), (172, 262)])
rt = poly([(256, 175), (299, 175), (299, 268), (292, 266), (283, 250), (274, 236), (264, 236), (256, 228)]) & (lum > 37) & ((a[..., 0] - a[..., 2]) < 26)
rt = cv2.morphologyEx(rt.astype('uint8'), cv2.MORPH_OPEN, np.ones((2, 2))).astype(bool); cl |= rt
B = A.copy().astype(float); src = lambda x: x
# 바탕: 천이 닿던 곳을 통째로 다시 채움(왼쪽 판자·어두운 안쪽·오른쪽 판자)
for y in range(176, 292):
    for x in range(173, 300):
        sh = 1 - .4 * max(0, 1 - (y - 176) / 18)
        if x < 219 and y < 277: B[y, x, :3] = A[277 + abs((277 - y) % 24 - 12), x, :3] * sh
        elif 219 <= x <= 270 and y < 262: t = min(1, max(0, (y - 226) / 36)); B[y, x, :3] = np.array([26, 21, 21.]) * (1 - t) + A[262, 222:268, :3].mean(0) * t
        elif x > 270 and y < 280: B[y, x, :3] = A[280 + abs((280 - y) % 24 - 12), x, :3] * sh
        else: continue
        B[y, x, 3] = 255
# 천: 주름이 겹치며 걷힘. 천을 따라 훑으며 앞뒤로 물결치게 놓고 앞에 나온 쪽을 위에 그림
rect = (166, 170, 140, 112); fr = []; cf = cv2.dilate(cl.astype('uint8'), np.ones((2, 2))).astype(bool) & cl
for n in range(N):
    t = n / (N - 1); f = np.zeros((112, 140, 4), 'uint8')
    for lo, hi, hinge, w, fold in ((173, 256, 173, 1 - .64 * t, 4.5), (256, 299, 298, 1 - .58 * t, 3)):
        L = hi - lo; amp = L / fold / 2 * .46 * t ** .8
        for y in range(175, 276):
            q = min(1, (y - 175) / 46); s_ = 1 - (1 - w) * (.8 + .2 * q); sway = 2.4 * np.sin(np.pi * t) * q * (1 if lo == 173 else -1); zb = np.full(140, -9.)
            for u in np.arange(lo, hi - .01, .2):
                ui = int(u)
                if not cf[y, ui]: continue
                ph = 2 * np.pi * fold * (u - lo) / L + .25 * np.sin(y * .05); x = hinge + (u - hinge) * s_ + amp * np.sin(ph) * (.55 + .45 * q) - sway * abs(u - hinge) / L; xi = int(round(x)) - 166; z = np.cos(ph)
                if 0 <= xi < 140 and z > zb[xi]:
                    zb[xi] = z; v = A[y, ui].astype(float); v[:3] *= 1 - .42 * t * (1 - z) / 2 + .10 * t * max(0, z); f[y - 170, xi] = v.clip(0, 255)
    m = cv2.morphologyEx((f[..., 3] > 0).astype('uint8'), cv2.MORPH_CLOSE, np.ones((3, 2)))   # 떨어진 조각은 지우고 한 줄짜리 틈은 메움
    for y, x in zip(*np.where((m > 0) & (f[..., 3] == 0))): f[y, x] = f[y - 1, x] if y and f[y - 1, x, 3] else f[y, x]
    _, lb, st, _ = cv2.connectedComponentsWithStats((f[..., 3] > 0).astype('uint8'), connectivity=4); f[(st[:, 4] < 260)[lb]] = 0
    fr.append(f)
save('hideout', B, fr, rect); META['hideout'] = dict(rect=list(rect), open=[219, 178, 52, 118], sill=295, n=N, k=.7, spd=.9)
# ── 대장간: 문이 없어 그냥 걸어 들어감 ──
save('smith', load('smith').astype(float), [np.zeros((4, 4, 4), 'uint8')], (178, 200, 4, 4)); META['smith'] = dict(rect=[178, 200, 4, 4], open=[178, 197, 127, 118], sill=312, n=1, k=.68, spd=.66)
# ── 성문: 부딪히면 안쪽으로 열리고 지나가면 닫힘 ──
A = load('gate').astype(float); H_, W_ = A.shape[:2]; Y, X = np.mgrid[0:H_, 0:W_]; lum = A[..., :3].mean(-1); red = A[..., 0] - A[..., 2] > 35; x0, x1, y0, y1 = 245, 427, 196, 361; mid = 336
geo = (X >= x0 - 1) & (X < x1 + 1) & (Y > 190) & (Y < 362); arch = geo & ((A[..., 3] < 10) | (lum < 90) | red)
_, lab, st, _ = cv2.connectedComponentsWithStats(cv2.morphologyEx(arch.astype('uint8'), cv2.MORPH_OPEN, np.ones((5, 5)))); arch = lab == 1 + st[1:, 4].argmax(); arch = cv2.morphologyEx(arch.astype('uint8'), cv2.MORPH_CLOSE, np.ones((7, 7))).astype(bool) & geo
ys, xs = np.where(arch); print('성문 문', xs.min(), xs.max(), ys.min(), ys.max()); x0, x1, y0 = int(xs.min()), int(xs.max()) + 1, int(ys.min()); mid = (x0 + x1) / 2
B = A.copy()
for y in range(214, 362):                                    # 문짝을 떼고 그 자리는 아치 안쪽 돌벽
    for x in range(x0, x1):
        dx = min(x - x0, x1 - 1 - x)
        if dx > 27 or not arch[y, x] or (A[y, x, 3] < 10): continue
        if y > 361 - dx * .42: B[y, x] = 0; continue
        j = (y - 214) % 22; B[y, x] = (*(np.array([66, 66, 69.]) * (.72 if j < 1 else 1.12 if j < 3 else 1) * (.78 + .22 * dx / 27)), 255)
PW = (x1 - x0) / 2; rect = (x0 - 4, y0 - 4, x1 - x0 + 8, y1 - y0 + 5); OF = panel(PW, y1 - y0, (150, 42, 42), True, knob=iron, n=6); fr = []
for n in range(N):
    L = leaf(-80 * n / (N - 1), OF, OF, x0, y0, y1, PW, (mid, (y0 + y1) / 2 + 14), rect); f = over(L, mirror(L, x0 + x1, rect[0])); f[~arch[rect[1]:rect[1] + rect[3], rect[0]:rect[0] + rect[2]]] = 0; fr.append(f)
save('gate', B, fr, rect); META['gate'] = dict(rect=list(rect), open=[x0, y0, x1 - x0, y1 - y0], sill=y1, n=N, k=1.0, spd=1.0)
json.dump(META, open('godot/data/doors.json', 'w'), indent=1)
S = Image.new('RGB', (2000, 9 * 285), (120, 150, 80))
for r, k in enumerate(('hall', 'tavern', 'storage', 'temple', 'observatory', 'shop', 'hideout', 'gate')):
    CX, CY, CW, CH = META[k]['rect']; b = Image.open(f'godot/img/bld2/{k}_open.png'); s = Image.open(f'godot/img/door/{k}.png'); box = (CX - 12, CY - 14, CX + CW + 12, min(b.height, CY + CH + 14))
    for i, n in enumerate((-1, 0, 4, 7, 10, 14)):
        c = b.copy()
        if n >= 0: c.alpha_composite(s.crop((n * CW, 0, n * CW + CW, CH)), (CX, CY))
        c = c.crop(box); z = min(328 / c.width, 280 / c.height); c = c.resize((int(c.width * z), int(c.height * z)), 1); S.paste(c, (i * 333, r * 285), c)
S.save('/home/claude/k4.png')
