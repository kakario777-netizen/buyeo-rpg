# 기본색(베이지 옷) 주인공 시트에서 옷 색만 바꿔 다른 색 시트 만들기
import sys, colorsys
from PIL import Image
K = 2
def skin(p): return p[3] > 0 and p[0] - p[2] > 60 and p[0] > 150 and p[1] < 0.76 * p[0]
def cloth(p):
    if p[3] == 0: return False
    r, g, b = p[:3]; l = 0.3*r + 0.59*g + 0.11*b
    return l > 90 and r >= g >= b and 8 <= r - b <= 80 and g >= 0.76 * r
def run(src, out, hexcol):
    im = Image.open(src).convert("RGBA"); px = im.load(); W, H = im.size
    tr, tg, tb = (int(hexcol[i:i+2], 16) / 255 for i in (1, 3, 5))
    th, tl, ts = colorsys.rgb_to_hls(tr, tg, tb)
    todo = []
    for y in range(0, H, K):
        for x in range(0, W, K):
            p = px[x, y]
            if not cloth(p): continue
            nb = [px[x+dx, y+dy] for dx in (-K, 0, K) for dy in (-K, 0, K) if 0 <= x+dx < W and 0 <= y+dy < H]
            if sum(skin(q) for q in nb) >= 3: continue   # 얼굴·눈 근처는 그대로
            todo.append((x, y, p))
    for x, y, p in todo:
        l = (0.3*p[0] + 0.59*p[1] + 0.11*p[2]) / 255
        # 밝기 유지, 색만 바꿈 (밝은 부분 → 목표색 밝게)
        nl = max(0.2, min(0.8, tl + 0.12 + (l - 0.8) * 0.7))
        r, g, b = colorsys.hls_to_rgb(th, nl, min(1.0, ts * 0.85))
        v = (int(r*255), int(g*255), int(b*255), 255)
        for yy in range(y, y+K):
            for xx in range(x, x+K): px[xx, yy] = v
    im.save(out); return len(todo)
cols = ["#4a7ab0", "#b5523b", "#3f8a5a", "#8a5aa8"]
for g in "mf":
    for i in (1, 2, 3):
        print(g, i, run(f"godot/img/chr/player_{g}_0.png", f"godot/img/chr/player_{g}_{i}.png", cols[i]))
