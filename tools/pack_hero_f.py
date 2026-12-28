# 여주인공(t_player_f9a) 시트: 맨손(걷기 시트+동작 시트), 쇠칼(걷기+동작), 옷 색 4가지
import sys, colorsys
sys.path.insert(0, "tools")
from PIL import Image, ImageOps
from pack_hero import anim, rot, safe_place, ORDER
from bare_fix_f import fixed
HUES = [0.60, None, 0.38, 0.78]   # 옷 색 고르기 동그라미 순서와 같게: 0 파랑, 1 빨강(원래), 2 초록, 3 보라
def recolor(im, hue, cw, ch):
    if hue is None: return im
    im = im.copy(); px = im.load()
    # 칸마다 몸통 높이(위 35%~아래 85%)만 → 머리끈·입술·짚신은 그대로
    ok = set()
    for cy in range(0, im.height, ch):
        for cx in range(0, im.width, cw):
            bb = im.crop((cx, cy, cx + cw, cy + ch)).getbbox()
            if not bb: continue
            h = bb[3] - bb[1]
            for y in range(cy + bb[1] + int(h * 0.35), cy + bb[1] + int(h * 0.85)): ok.add((cx, y))
    for y in range(im.height):
        for x in range(im.width):
            if (x - x % cw, y) not in ok: continue
            p = px[x, y]
            if not p[3]: continue
            r, g, b = [v / 255 for v in p[:3]]
            h, s, v = colorsys.rgb_to_hsv(r, g, b)
            # 붉은 옷감(어둡고 채도 있는 빨강)만. 피부(밝은 주황)는 제외
            if (h < 0.04 or h > 0.93) and s > 0.35 and v < 0.62:
                r2, g2, b2 = colorsys.hsv_to_rgb(hue, s * 0.9, v)
                px[x, y] = (int(r2 * 255), int(g2 * 255), int(b2 * 255), p[3])
    return im
def sheets(base, walk, atk, cast, wcw, acw=192, ach=180):
    R = rot(base)
    ws = Image.new("RGBA", (wcw * 3, 144 * 4))
    for y, d in enumerate(ORDER):
        for x, im in enumerate([R[d], walk[d][2], walk[d][6]]): safe_place(ws, im, x, y, wcw, 144)
    acts = Image.new("RGBA", (acw * 16, ach * 4))
    for y, d in enumerate(ORDER):
        for x, im in enumerate(atk[d][:8] + cast[d][:8]): safe_place(acts, im, x, y, acw, ach)
    return ws, acts
def main():
    cast = anim("t_player_f9a_cast", "cast")
    bare = fixed(); bare["east"] = [ImageOps.mirror(f) for f in bare["west"]]
    for suf, base, walk, atk, wcw in [("", "t_player_f9a", anim("t_player_f9a_walk"), bare, 96),
                                      ("_iron", "t_player_f9a_iron", anim("t_player_f9a_iron_walk"), anim("t_player_f9a_iron_attack", "attack"), 160)]:
        ws, acts = sheets(base, walk, atk, cast, wcw)
        for n, hue in enumerate(HUES):
            recolor(ws, hue, wcw, 144).save(f"godot/img/chr/player_f_{n}{suf}.png")
            recolor(acts, hue, 192, 180).save(f"godot/img/chr/player_f_{n}{suf}_act.png")
        print(suf, ws.size, acts.size)
if __name__ == "__main__": main()
