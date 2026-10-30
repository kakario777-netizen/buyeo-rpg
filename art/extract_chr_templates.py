"""사용자가 직접 고친 캐릭터 정면 디자인(art/ref/chr_target_row.png)을 픽셀 격자로 읽어
art/ref/chr_front_templates.png (8명 × 32×58, 투명 배경) 로 저장한다.
gen_chars.py 가 이 정면 그림을 기준으로 시트를 만든다.

실행: python3 art/extract_chr_templates.py
"""
import os
import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(ROOT, 'ref', 'chr_target_row.png')
DST = os.path.join(ROOT, 'ref', 'chr_front_templates.png')
PX, OX, PY, OY = 5.99, 3.5, 6.05, 2.5          # 원본 그림의 도트 격자(측정값)
BG = np.array([143, 133, 122]); SHADOW = np.array([119, 110, 101])
RUNS = [(1, 30), (34, 63), (68, 97), (101, 130), (134, 163), (167, 196), (201, 229), (233, 262)]
TW, TH = 32, 58

def grid(a):
    nx = int((a.shape[1] - OX) / PX); ny = int((a.shape[0] - OY) / PY)
    out = np.zeros((ny, nx, 3))
    for j in range(ny):
        for i in range(nx):
            x0 = OX + i * PX; y0 = OY + j * PY
            cell = a[int(y0 + 1.2):int(y0 + PY - 1.2), int(x0 + 1.2):int(x0 + PX - 1.2)]
            out[j, i] = np.median(cell.reshape(-1, 3), 0)
    return out

if __name__ == '__main__':
    a = np.array(Image.open(SRC).convert('RGB')).astype(float)
    g = grid(a)
    sheet = np.zeros((TH, TW * len(RUNS), 4), np.uint8)
    for k, (x0, x1) in enumerate(RUNS):
        f = g[:, x0 - 1:x0 - 1 + TW]
        if f.shape[1] < TW: f = np.pad(f, ((0, 0), (0, TW - f.shape[1]), (0, 0)), mode='edge')
        d_bg = np.abs(f - BG).sum(2); d_sh = np.abs(f - SHADOW).sum(2)
        alpha = ~((d_bg < 22) | (d_sh < 18))
        rgba = np.zeros((f.shape[0], TW, 4), np.uint8)
        rgba[..., :3] = f.round().clip(0, 255); rgba[..., 3] = alpha * 255
        # 테두리에 걸린 이웃 캐릭터 조각 제거: 가장 큰 연결 덩어리만 남김
        from collections import deque
        H, W = alpha.shape; lab = np.zeros((H, W), int); best = (0, 0); n = 0
        for y in range(H):
            for x in range(W):
                if alpha[y, x] and not lab[y, x]:
                    n += 1; q = deque([(y, x)]); lab[y, x] = n; cnt = 0
                    while q:
                        cy, cx = q.popleft(); cnt += 1
                        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                            yy, xx = cy + dy, cx + dx
                            if 0 <= yy < H and 0 <= xx < W and alpha[yy, xx] and not lab[yy, xx]:
                                lab[yy, xx] = n; q.append((yy, xx))
                    if cnt > best[0]: best = (cnt, n)
        rgba[lab != best[1], 3] = 0
        h = min(TH, rgba.shape[0])
        sheet[:h, k * TW:(k + 1) * TW] = rgba[:h]
    Image.fromarray(sheet, 'RGBA').save(DST)
    print(DST)
