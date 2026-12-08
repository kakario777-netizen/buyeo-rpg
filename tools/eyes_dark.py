# 회색 눈동자를 어둡게 (3배 도트 시트를 도트 단위로 고침)
import sys
from PIL import Image
K = 3
def lum(p): return 0.3*p[0]+0.59*p[1]+0.11*p[2]
def grey(p): return p[3] > 0 and max(p[:3]) - min(p[:3]) <= 30 and 45 <= lum(p) <= 215
def dark(p): return p[3] > 0 and lum(p) < 50
def skin(p): return p[3] > 0 and p[0] > 170 and p[0] > p[1] > p[2] and p[0] - p[2] > 35
def fix(path, cols):
    im = Image.open(path).convert("RGBA"); W, H = im.size; cw, ch = W // cols, H // 4
    px = im.load(); n = 0
    for r in range(4):
        for c in range(cols):
            x0, y0 = c * cw, r * ch
            box = im.crop((x0, y0, x0 + cw, y0 + ch)).getbbox()
            if not box: continue
            top, bot = y0 + box[1], y0 + box[3]
            face_end = top + (bot - top) * 0.45
            for y in range(top, int(face_end), K):
                for x in range(x0 + box[0], x0 + box[2], K):
                    p = px[x, y]
                    if not grey(p): continue
                    nb = [px[x + dx, y + dy] for dx, dy in ((K,0),(-K,0),(0,K),(0,-K),(K,K),(-K,K),(K,-K),(-K,-K))
                          if x0 <= x + dx < x0 + cw and y0 <= y + dy < y0 + ch]
                    if any(dark(q) for q in nb) and sum(skin(q) for q in nb) >= 2:
                        v = (38, 27, 24, 255)
                        for yy in range(y, y + K):
                            for xx in range(x, x + K): px[xx, yy] = v
                        n += 1
    im.save(path); return n
if __name__ == "__main__":
    for f in sys.argv[1:]: print(f, fix(f, 3))
