# 빨간 막대기 찾기: 막대기 색 픽셀 중 가늘고 긴 덩어리 → 손 끝점·막대 끝점
import json
from PIL import Image
STICK = {(93, 30, 17), (165, 62, 41), (195, 88, 56), (38, 6, 1), (219, 116, 74)}
def load(d, name):
    info = json.load(open(f"{d}/info.json"))
    ai = [i for i, a in enumerate(info["animations"]) if a.get("display_name") == name][0]
    out = {}
    for di, x in enumerate(info["animations"][ai]["directions"]):
        n = len(x.get("frames") or x.get("frame_urls") or [])
        out[x["direction"]] = [Image.open(f"{d}/c_animations_{ai}_directions_{di}_frames_{k}.png").convert("RGBA") for k in range(n)]
    return out
def find(f):
    W, H = f.size; px = f.load()
    bb = f.getbbox(); feet = bb[3] - 9
    m = {(x, y) for x in range(W) for y in range(H) if px[x, y][3] and px[x, y][:3] in STICK and y < feet}
    seen = set(); best = None
    for p in m:
        if p in seen: continue
        st = [p]; comp = []; seen.add(p)
        while st:
            q = st.pop(); comp.append(q)
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    r = (q[0] + dx, q[1] + dy)
                    if r in m and r not in seen: seen.add(r); st.append(r)
        # 가장 먼 두 점
        a = max(comp, key=lambda c: (c[0] - comp[0][0])**2 + (c[1] - comp[0][1])**2)
        b = max(comp, key=lambda c: (c[0] - a[0])**2 + (c[1] - a[1])**2)
        L = ((a[0]-b[0])**2 + (a[1]-b[1])**2) ** .5
        if L >= 8 and len(comp) <= L * 4 and (best is None or L > best[0]): best = (L, a, b, comp)
    return best
