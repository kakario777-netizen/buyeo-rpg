# 맨손 공격인데 픽셀랩이 끼워 넣은 얇은 칼날(회색 가는 선) 지우기
# 회색이면서 주변(5x5)에 불투명 점이 적은 '가는 선' 픽셀만 지움 → 몸·옷은 안 건드림
from PIL import Image
def gray(p): r, g, b = p[:3]; return abs(r - g) < 18 and abs(g - b) < 22 and 70 < r < 235
def strip(im, rounds=3):
    im = im.copy(); px = im.load(); W, H = im.size
    for _ in range(rounds):
        rm = []
        for y in range(H):
            for x in range(W):
                p = px[x, y]
                if p[3] < 100 or not gray(p): continue
                n = sum(1 for dx in range(-2, 3) for dy in range(-2, 3)
                        if 0 <= x+dx < W and 0 <= y+dy < H and px[x+dx, y+dy][3] > 100)
                if n <= 11: rm.append((x, y))
        if not rm: break
        for q in rm: px[q] = (0, 0, 0, 0)
    # 떨어져 남은 부스러기(15점 미만 덩어리) 지우기
    op = {(x, y) for x in range(W) for y in range(H) if px[x, y][3] > 0}; seen = set()
    for p0 in list(op):
        if p0 in seen: continue
        st = [p0]; c = []; seen.add(p0)
        while st:
            q = st.pop(); c.append(q)
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    r = (q[0]+dx, q[1]+dy)
                    if r in op and r not in seen: seen.add(r); st.append(r)
        if len(c) < 15:
            for q in c: px[q] = (0, 0, 0, 0)
    return im
