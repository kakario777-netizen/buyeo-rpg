# 주인공 시트 만들기 (픽셀랩 → 게임), 2배 키움, 몸 가운데·발바닥 기준으로 맞춤(칼이 튀어나와도 몸이 안 흔들림)
#  걷기 시트: player_<g>_<n>[_<무기>].png   3칸(서기·걷기1·걷기2) × 4줄(아래·왼·오른·위)
#  동작 시트: player_<g>_<n>[_<무기>]_act.png 16칸(공격 8 + 기술 8) × 4줄
#  오른쪽은 왼쪽을 뒤집어 씀. 옷 색(_1~_3)은 기본 시트 색 바꿈표로 칠함
import json, sys
sys.path.insert(0, 'tools')
from PIL import Image, ImageOps
ORDER = ["south", "west", "east", "north"]; K = 2
def anim(d, name=None):
    info = json.load(open(f"pixellab/out/{d}/info.json"))
    ai = 0 if name is None else [i for i, a in enumerate(info["animations"]) if a.get("display_name") == name][0]
    out = {}
    for di, x in enumerate(info["animations"][ai]["directions"]):
        n = len(x.get("frames") or x.get("frame_urls") or [])
        out[x["direction"]] = [Image.open(f"pixellab/out/{d}/c_animations_{ai}_directions_{di}_frames_{k}.png").convert("RGBA") for k in range(n)]
    out["east"] = [ImageOps.mirror(f) for f in out["west"]]
    return out
def rot(d):
    r = {x: Image.open(f"pixellab/out/{d}/c_rotation_urls_{x}.png").convert("RGBA") for x in ("south", "west", "north")}
    r["east"] = ImageOps.mirror(r["west"]); return r
def gray(p): r, g, b = p[:3]; return abs(r-g) < 14 and abs(g-b) < 14 and 60 < r < 205
def anchor(im):
    px = im.load(); W, H = im.size; xs = []; fy = 0
    for y in range(H):
        for x in range(W):
            p = px[x, y]
            if p[3] > 100 and not gray(p):
                xs.append(x)
                if p[0] > p[2] + 40: fy = max(fy, y)   # 발(짚신) 가장 아래
    return (min(xs) + max(xs)) / 2, fy
def place(sheet, im, cx, cy, cw, ch):
    ax, fy = anchor(im)
    big = im.resize((im.width * K, im.height * K), Image.NEAREST)
    sheet.alpha_composite(big, (round(cx * cw + cw / 2 - ax * K - K / 2), cy * ch + ch - 2 - (fy + 1) * K)) if True else None
def safe_place(sheet, im, cx, cy, cw, ch):
    layer = Image.new("RGBA", sheet.size)
    ax, fy = anchor(im); big = im.resize((im.width * K, im.height * K), Image.NEAREST)
    x0 = round(cx * cw + cw / 2 - ax * K - K / 2); y0 = cy * ch + ch - 2 - (fy + 1) * K
    tmp = Image.new("RGBA", (cw, ch)); tmp.paste(big, (x0 - cx * cw, y0 - cy * ch), big)
    sheet.alpha_composite(tmp, (cx * cw, cy * ch))
def recolor(sheet, base0, basen):
    mp = {}
    for a, b in zip(base0.getdata(), basen.getdata()):
        if a[3] and a != b: mp.setdefault(a, b)
    keys = list(mp); im = sheet.copy(); px = im.load(); cache = {}
    for y in range(im.height):
        for x in range(im.width):
            p = px[x, y]
            if not p[3]: continue
            if p in mp: px[x, y] = mp[p]; continue
            r, g, b = p[:3]; l = (0.3*r + 0.59*g + 0.11*b) / 255
            if not (b > r + 6 and 0.08 < l < 0.6): continue
            if p not in cache:
                q = min(keys, key=lambda k: (k[0]-r)**2 + (k[1]-g)**2 + (k[2]-b)**2)
                cache[p] = mp[q] if (q[0]-r)**2 + (q[1]-g)**2 + (q[2]-b)**2 < 900 else p
            px[x, y] = cache[p]
    return im
def build(g, suffix, base, walk, atk, cast, wcw=96, acw=192, ach=180):
    R = rot(base); Wk = walk
    ws = Image.new("RGBA", (wcw * 3, 144 * 4))
    for y, d in enumerate(ORDER):
        for x, im in enumerate([R[d], Wk[d][2], Wk[d][6]]): safe_place(ws, im, x, y, wcw, 144)
    acts = Image.new("RGBA", (acw * 16, ach * 4))
    for y, d in enumerate(ORDER):
        for x, im in enumerate(atk[d][:8] + cast[d][:8]): safe_place(acts, im, x, y, acw, ach)
    out = {}
    for n in range(4):
        if n == 0: w2, a2 = ws, acts
        else:
            b0 = Image.open(f"godot/img/chr/player_{g}_0.png").convert("RGBA"); bn = Image.open(f"godot/img/chr/player_{g}_{n}.png").convert("RGBA")
            w2, a2 = recolor(ws, b0, bn), recolor(acts, b0, bn)
        out[n] = (w2, a2)
    for n, (w2, a2) in out.items():
        if suffix: w2.save(f"godot/img/chr/player_{g}_{n}{suffix}.png")
        a2.save(f"godot/img/chr/player_{g}_{n}{suffix}_act.png")
    print(g, suffix, ws.size, acts.size)
if __name__ == "__main__":
    from bare_fix import fix
    from stick import load
    cast = anim("t_player_m2_cast2", "cast2")
    # 맨손: 걷기 시트는 지금 것 그대로, 동작만 맨손 공격으로
    bare = fix(load("pixellab/out/t_player_m2_attack4", "attack4")); bare["east"] = [ImageOps.mirror(f) for f in bare["west"]]
    build("m", "", "t_player_m2", anim("t_player_m2_walk"), bare, cast)
    # 쇠칼: 옆 7번째 칸(두 갈래 칼날) → 8번째 칸으로
    A = anim("t_player_m2_iron_attack", "attack")
    for d in ("west", "east"): A[d][6] = A[d][7]
    build("m", "_iron", "t_player_m2_iron", anim("t_player_m2_iron_walk"), A, cast, wcw=160)
