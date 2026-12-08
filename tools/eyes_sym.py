# 앞모습 눈 좌우 맞추기: 한쪽만 칠해진 눈 점을 반대쪽 같은 자리에도 칠함
import sys
from PIL import Image
K = 3; V = (38, 27, 24, 255)
def skin(p): return p[3] > 0 and p[0] > 170 and p[0] > p[1] > p[2] and p[0] - p[2] > 35
def fix(path):
    im = Image.open(path).convert("RGBA"); W, H = im.size; cw, ch = W // 3, H // 4; px = im.load(); n = 0
    for c in range(3):   # 앞모습 줄(0)만
        x0, y0 = c * cw, 0
        box = im.crop((x0, y0, x0 + cw, y0 + ch)).getbbox()
        if not box: continue
        top, bot = box[1], box[3]
        band = range(top, int(top + (bot - top) * 0.45), K)
        xs = range(x0 + box[0], x0 + box[2], K)
        sk = [x for y in band for x in xs if skin(px[x, y])]
        if not sk: continue
        cx = (min(sk) + max(sk) + K) / 2.0   # 얼굴 가운데
        for y in band:
            for x in xs:
                if px[x, y] != V: continue
                mx = int(round((2 * cx - x - K) / K)) * K + (x0 + box[0]) % K
                if not (x0 <= mx < x0 + cw): continue
                q = px[mx, y]
                if q[3] and q != V and not skin(q) and (0.3*q[0]+0.59*q[1]+0.11*q[2]) > 50:
                    for yy in range(y, y + K):
                        for xx in range(mx, mx + K): px[xx, yy] = V
                    n += 1
    im.save(path); return n
for f in sys.argv[1:]: print(f, fix(f))
