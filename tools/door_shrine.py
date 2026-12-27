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
        if y > 372: c = c * .55
        base[y, x, :3] = c * k; base[y, x, 3] = 255
# 오른쪽은 좌우 대칭
AX = 480 - 1                                                 # 문 두 짝의 대칭 축: 152+328=480
for x in range(X0 - 1, X1): 
    y0, y1 = int(round(ty(x))) - 1, int(round(by(x))) + 2; base[y0:y1, 480 - x] = base[y0:y1, x]
os.makedirs('godot/img/door', exist_ok=True)
Image.fromarray(base.astype('uint8')).save('godot/img/bld2/shrine_open.png')
# 닫힌 문짝 한 장(45×127): 사다리꼴을 반듯하게 폄. 고리는 가운데 쪽, 쇠 장식은 경첩 쪽
PW, PH = 45, 128; face = np.zeros((PH, PW, 4))
for i in range(PW):
    sx = 152 + i / (PW - 1) * 40.5; a, b = ty(sx), by(sx); xi = int(round(sx))
    for j in range(PH): face[j, i] = A[int(round(a + (j + .5) / PH * (b - a) - .5)), xi]
face[:, -1, :3] *= .35; face[:, 0, :3] *= .4; face[0, :, :3] *= .4; face[-1, :, :3] *= .4; face[..., 3] = 255
CX, CY, CW, CH = 140, 236, 200, 156                          # 문 칸이 건물 그림에서 놓이는 자리
def warp(im, xa, xb, t0, b0, t1, b1, shade):                 # xa(경첩)~xb(끝)로 눌러 그림. t/b 는 그 끝의 위·아래
    out = np.zeros((A.shape[0], W, 4)); lo, hi = sorted((xa, xb)); H, WW = im.shape[:2]
    for x in range(int(round(lo)), int(round(hi)) + 1):
        f = 0 if xa == xb else np.clip((x - xa) / (xb - xa), 0, 1); a = t0 + (t1 - t0) * f; b = b0 + (b1 - b0) * f; u = min(WW - 1, int(f * (WW - 1) + .5))
        for y in range(int(round(a)), int(round(b)) + 1):
            v = min(H - 1, max(0, int((y - a) / max(1, b - a) * (H - 1) + .5))); p = im[v, u].copy()
            if p[3] > 0: p[:3] *= shade; out[y, x] = p
    return out
ds = door[250:387, X0:X1]; inner = np.zeros((PH, X1 - X0, 4))
for i in range(X1 - X0):                                    # 열린 쪽 면(안쪽 면): 경첩이 오른쪽
    a, b = ty(152 + i), by(152 + i)
    for j in range(PH): inner[j, i] = A[int(round(a + (j + .5) / PH * (b - a) - .5)), 152 + i]
inner = inner[:, ::-1]                                       # 0 = 경첩
sheet = Image.new('RGBA', (CW * 9, CH))
for n, a in enumerate((0, 22, 42, 60, 76, 96, 116, 138, 180)):
    r = np.radians(a); s = np.sin(r) if a < 90 else 1
    if n == 8: L = door
    elif a < 90: L = warp(face, 195, 195 + 45 * np.cos(r) - .5, 250, 377, 250 - 9 * s, 377 + 8 * s, 1 - .28 * s)
    else:
        xb = 195 - 43 * min(1, -np.cos(r) * 1.12); L = warp(inner, 194, xb, 263 - 6 * (1 - 0), 375, 252 - 5 * (1 - (a - 90) / 90), 385 + 3 * (1 - (a - 90) / 90), .74 + .26 * (a - 90) / 90)
    if 60 < a < 120:                                         # 거의 옆으로 섰을 때 보이는 문 두께
        ex = 195 + (45 * np.cos(r) if a < 90 else -43 * min(1, -np.cos(r) * 1.12)); ex = int(round(ex)); L[249:383, ex - 1:ex + 2] = (92, 34, 28, 255); L[249:383, ex + 2] = (40, 16, 16, 255)
    M = np.zeros_like(L); M[:, 1:481] = L[:, ::-1][:, W - 480:W + 1][:, :480] if False else 0
    for x in range(140, 241): M[:, 480 - x] = L[:, x]
    o = np.where(L[..., 3:] > 0, L, M); sheet.paste(Image.fromarray(o.clip(0, 255).astype('uint8')).crop((CX, CY, CX + CW, CY + CH)), (n * CW, 0))
sheet.save('godot/img/door/shrine.png')
S = Image.new('RGB', (200 * 5 * 2, 170 * 2 * 2), (120, 150, 80)); b = Image.open('godot/img/bld2/shrine_open.png').crop((CX, CY, CX + CW, CY + CH))
for n in range(-1, 9):
    c = b.copy(); 
    if n >= 0: c.alpha_composite(sheet.crop((n * CW, 0, n * CW + CW, CH)))
    k = n + 1; c = c.resize((400, 312), 0); S.paste(c, (k % 5 * 400, k // 5 * 330), c)
S.save('/home/claude/ds.png')
