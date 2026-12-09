# 주인공(2배 시트, 점이 고움)을 NPC와 같은 굵은 점(3배 시트)으로 바꾸기
# 원본은 git 의 지정 커밋에서 읽어서 몇 번을 돌려도 같은 결과
# 키 63점 → 45점(NPC 키와 같게), 점마다 가장 많은 색으로 줄임(뭉개짐 없음)
import subprocess, io, sys
from collections import Counter
from PIL import Image
SRC = "0db1f47"
def git_img(path):
    return Image.open(io.BytesIO(subprocess.check_output(["git", "show", f"{SRC}:{path}"]))).convert("RGBA")
def shrink(im, s):
    W, H = im.size; w2, h2 = max(1, round(W * s)), max(1, round(H * s))
    px = im.load(); out = Image.new("RGBA", (w2, h2)); po = out.load()
    for y in range(h2):
        for x in range(w2):
            x0, x1 = int(x / s), max(int(x / s) + 1, int((x + 1) / s))
            y0, y1 = int(y / s), max(int(y / s) + 1, int((y + 1) / s))
            c = Counter(); tot = 0
            for yy in range(y0, min(y1, H)):
                for xx in range(x0, min(x1, W)):
                    tot += 1; p = px[xx, yy]
                    if p[3] > 100: c[p[:3]] += 1
            if c and sum(c.values()) * 2 >= tot:
                po[x, y] = c.most_common(1)[0][0] + (255,)
    return out
def redo(path, cols, s, out=None):
    src = git_img(path); cw, ch = src.width // cols, src.height // 4
    art_w, art_h = cw // 2, ch // 2                      # 2배 시트 → 원래 점
    nw, nh = round(art_w * s), round(art_h * s)
    sheet = Image.new("RGBA", (nw * 3 * cols, nh * 3 * 4))
    for r in range(4):
        for c in range(cols):
            cell = src.crop((c * cw, r * ch, c * cw + cw, r * ch + ch)).resize((art_w, art_h), Image.NEAREST)
            sm = shrink(cell, s)
            sheet.alpha_composite(sm.resize((sm.width * 3, sm.height * 3), Image.NEAREST), (c * nw * 3, r * nh * 3))
    sheet.save(out or "godot/" + path.split("godot/")[1] if False else path); return sheet.size
if __name__ == "__main__":
    S = 45 / 63
    for g in ("m", "f"):
        for n in range(4):
            print(redo(f"godot/img/chr/player_{g}_{n}.png", 3, S))
    for n in range(4):
        print(redo(f"godot/img/chr/player_m_{n}_act.png", 16, S))
        print(redo(f"godot/img/chr/player_m_{n}_iron.png", 3, S))
        print(redo(f"godot/img/chr/player_m_{n}_iron_act.png", 16, S))
    print(redo("godot/img/chr/npc_girl.png", 3, S * 0.85))
