# 픽셀랩으로 새로 뽑은 몬스터 → 게임 시트 (godot/img/mon/<키>.png) + godot/data/mon_art.json
# 줄 4개: 아래·왼·오른(왼쪽 뒤집기)·위
# 칸 13개: 0 서기 / 1~4 걷기 / 5~10 공격 6칸 / 11~12 쓰러짐(가운데·마지막)
# 쓰러짐은 아래·왼 두 방향만 뽑음 → 위는 아래 것, 오른쪽은 왼쪽 뒤집기
# 2배로 키움(주인공과 같은 점 크기, 게임에서 up=2). 한 방향의 모든 칸은 같은 자리에 붙여 넣음(공격 때 앞으로 튀어나가는 움직임 살리기)
import json, os, sys
from PIL import Image, ImageOps
K = 2; C = 150          # 칸 크기(2배 뒤)
OUT = "pixellab/out"
BASE = {"yeoubul": "mm2_yeoubul", "salkwaengi": "mm2_salkwaengi", "snake": "mm3_snake"}
def ref(k): return BASE.get(k, "mm_" + k)
def anim(n):
    p = f"{OUT}/{n}/info.json"
    if not os.path.exists(p): return {}
    a = json.load(open(p))["animations"][0]; out = {}
    for di, x in enumerate(a["directions"]):
        k = len(x.get("frames") or x.get("frame_urls"))
        fr = []
        for t in range(k):
            f = f"{OUT}/{n}/c_animations_0_directions_{di}_frames_{t}.png"
            if os.path.exists(f): fr.append(Image.open(f).convert("RGBA"))
            elif fr: fr.append(fr[-1].copy())     # 503으로 빠진 칸은 앞 칸으로 메움
        out[x["direction"]] = fr
    return out
def pick(fr, n, lo=0, hi=None):
    hi = len(fr) if hi is None else hi
    if not fr: return []
    return [fr[min(len(fr) - 1, lo + round(i * (hi - lo - 1) / max(1, n - 1)))] for i in range(n)]
def anchor(im):
    px = im.load(); W, H = im.size; xs = []; feet = 0
    for y in range(H):
        row = [x for x in range(W) if px[x, y][3] > 100]
        xs += row
        if len(row) >= 3: feet = y
    xs.sort()
    return (xs[len(xs) // 2] if xs else W // 2), feet
def build(key):
    r = ref(key)
    rot = {d: Image.open(f"{OUT}/{r}/c_rotation_urls_{d}.png").convert("RGBA") for d in ("south", "west", "north")}
    W, A, D = anim(r + "_walk"), anim(r + "_attack"), anim(r + "_death")
    cols = 13
    sheet = Image.new("RGBA", (C * cols, C * 4))
    for row, d in enumerate(["south", "west", "east", "north"]):
        src = "west" if d == "east" else d
        flip = d == "east"
        idle = rot[src]
        walk = pick(W.get(src, []), 4, 1) or [idle] * 4
        atk = A.get(src, [])
        atk = pick(atk, 6, 1, len(atk) - 1) if atk else [idle] * 6
        dsrc = src if src in D else "south"
        dd = D.get(dsrc, [])
        dead = [dd[len(dd) // 2], dd[-1]] if dd else [idle, idle]
        frames = [idle] + walk + atk + dead
        ax, fy = anchor(idle)
        for c, im in enumerate(frames):
            if flip: im = ImageOps.mirror(im)
            a2x = (im.width - 1 - ax) if flip else ax
            big = im.resize((im.width * K, im.height * K), Image.NEAREST)
            cell = Image.new("RGBA", (C, C))
            cell.paste(big, (round(C / 2 - a2x * K - K / 2), C - 4 - (fy + 1) * K), big)
            sheet.alpha_composite(cell, (c * C, row * C))
    sheet.save(f"godot/img/mon/{key}.png")
    return {"walk": 4, "atk": 6, "dead": 2}
if __name__ == "__main__":
    keys = sys.argv[1:]
    art = json.load(open("godot/data/mon_art.json"))
    for k in keys:
        art[k] = build(k); print("ok", k)
    json.dump(art, open("godot/data/mon_art.json", "w"), ensure_ascii=False, indent=1)
