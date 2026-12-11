# 여주 맨손 공격(t_player_f9a_attack)에 끼어든 칼날 지우기 — 칸마다 손으로 정한 상자
# ALL: 상자 안 모든 점 지움(몸 밖), GRAY: 상자 안 회색 점만 지움(장갑·옷은 남김)
import sys, json
sys.path.insert(0, 'tools')
from PIL import Image
FIX = {
 ("south", 4): [("GRAY", 50, 56, 69, 63)],
 ("south", 5): [("GRAY", 50, 56, 67, 63), ("ALL", 67, 55, 74, 63)],
 ("south", 6): [("ALL", 56, 53, 76, 62)],
 ("west", 4): [("ALL", 16, 51, 31, 67), ("GRAY", 31, 52, 39, 61)],
 ("west", 5): [("ALL", 16, 51, 33, 67), ("GRAY", 33, 52, 39, 61)],
 ("north", 0): [("ALL", 55, 16, 61, 36)],
 ("north", 1): [("GRAY", 55, 18, 68, 31), ("ALL", 63, 17, 69, 24)],
 ("north", 2): [("ALL", 57, 14, 63, 24), ("GRAY", 56, 24, 64, 31)],
 ("north", 6): [("GRAY", 59, 40, 67, 53)],
 ("north", 7): [("GRAY", 60, 40, 69, 53)],
}
def gray(p):
    r, g, b = p[:3]
    return abs(r - g) < 28 and abs(g - b) < 30 and 60 <= max(r, g, b) <= 235 and not min(r, g, b) > 212
def load():
    info = json.load(open("pixellab/out/t_player_f9a_attack/info.json"))
    ai = [i for i, a in enumerate(info["animations"]) if a.get("display_name") == "attack"][0]
    A = {}
    for di, x in enumerate(info["animations"][ai]["directions"]):
        A[x["direction"]] = [Image.open(f"pixellab/out/t_player_f9a_attack/c_animations_{ai}_directions_{di}_frames_{t}.png").convert("RGBA") for t in range(8)]
    return A
def fixed():
    A = load()
    for (d, t), boxes in FIX.items():
        im = A[d][t]; px = im.load()
        for mode, x0, y0, x1, y1 in boxes:
            if mode == "ALL":
                for y in range(y0, y1 + 1):
                    for x in range(x0, x1 + 1): px[x, y] = (0, 0, 0, 0)
                continue
            # 회색: 바깥(투명)과 이어진 회색만 지움 → 옷 안쪽 그림자는 구멍 안 남
            cand = {(x, y) for y in range(y0, y1 + 1) for x in range(x0, x1 + 1) if px[x, y][3] and gray(px[x, y])}
            W, H = im.size
            st = [q for q in cand if any(0 <= q[0]+dx < W and 0 <= q[1]+dy < H and px[q[0]+dx, q[1]+dy][3] == 0 for dx in (-1, 0, 1) for dy in (-1, 0, 1))]
            seen = set(st)
            while st:
                q = st.pop()
                for dx in (-1, 0, 1):
                    for dy in (-1, 0, 1):
                        r = (q[0]+dx, q[1]+dy)
                        if r in cand and r not in seen: seen.add(r); st.append(r)
            for q in seen: px[q] = (0, 0, 0, 0)
        # 떨어진 부스러기
        W, H = im.size; op = {(x, y) for x in range(W) for y in range(H) if px[x, y][3]}; seen = set()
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
    return A
if __name__ == "__main__":
    from PIL import ImageDraw
    A = fixed(); S = 5
    o = Image.new("RGBA", (96 * S * 5, 96 * S * 2), (90, 140, 80, 255))
    for i, (d, t) in enumerate(FIX):
        o.alpha_composite(A[d][t].resize((96 * S, 96 * S), Image.NEAREST), ((i % 5) * 96 * S, (i // 5) * 96 * S))
    o.save(sys.argv[1])
