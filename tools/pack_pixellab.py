# 픽셀랩 결과 → 게임 시트로 묶기
# 몬스터: godot/img/mon/<key>.png  (4줄: 아래·왼·오른·위 × 4칸 걷기)
# 사용: python3 tools/pack_pixellab.py <픽셀랩 결과 이름> mon <몬스터 그림 key>
import json, sys, glob, os
from PIL import Image
ORDER = ["south", "west", "east", "north"]   # 게임 줄 순서

def frames(walk_dir):
    info = json.load(open(f"{walk_dir}/info.json"))
    dirs = [d.get("direction") if isinstance(d, dict) else d for d in info["animations"][0]["directions"]]
    out = {}
    for i, dn in enumerate(dirs):
        fs = sorted(glob.glob(f"{walk_dir}/c_animations_0_directions_{i}_frames_*.png"), key=lambda f: int(f.rsplit("_", 1)[1][:-4]))
        out[dn] = [Image.open(f).convert("RGBA") for f in fs]
    return out

def pack(fr, pick, pad=4):
    rows = []
    for dn in ORDER:
        ims = [fr[dn][i % len(fr[dn])] for i in pick]
        box = None   # 줄 전체 그림 범위 (흔들림 없게 같은 위치로)
        for im in ims:
            b = im.getbbox()
            box = b if box is None else (min(box[0], b[0]), min(box[1], b[1]), max(box[2], b[2]), max(box[3], b[3]))
        rows.append([im.crop(box) for im in ims])
    cw = max(c.width for r in rows for c in r) + pad * 2
    ch = max(c.height for r in rows for c in r) + pad
    sheet = Image.new("RGBA", (cw * len(pick), ch * 4), (0, 0, 0, 0))
    for y, r in enumerate(rows):
        for x, c in enumerate(r):
            sheet.alpha_composite(c, (x * cw + (cw - c.width) // 2, y * ch + ch - c.height))   # 발이 칸 바닥에
    return sheet

if __name__ == "__main__":
    name, kind, key = sys.argv[1], sys.argv[2], sys.argv[3]
    root = os.path.dirname(os.path.abspath(__file__)) + "/.."
    fr = frames(f"{root}/pixellab/out/{name}_walk")
    if kind == "mon":
        pick = [0, 2, 4, 6]
        s = pack(fr, pick)
        s.save(f"{root}/godot/img/mon/{key}.png")
        p = f"{root}/godot/data/mon_art.json"; art = json.load(open(p)); art[key] = len(pick)
        json.dump(art, open(p, "w"), ensure_ascii=False, indent=1)
        print(key, s.size)

def pack_player(name, out_path, cw=96, ch=144):
    # 주인공: 3칸(서기·걷기1·걷기2) × 4줄(아래·왼·오른·위), 칸 96×144
    root = os.path.dirname(os.path.abspath(__file__)) + "/.."
    fr = frames(f"{root}/pixellab/out/{name}_walk")
    rot = {d: Image.open(f"{root}/pixellab/out/{name}/c_rotation_urls_{d}.png").convert("RGBA") for d in ORDER}
    sheet = Image.new("RGBA", (cw * 3, ch * 4), (0, 0, 0, 0))
    for y, dn in enumerate(ORDER):
        ims = [rot[dn], fr[dn][2], fr[dn][6]]
        h0 = rot[dn].crop(rot[dn].getbbox()).height
        for x, im in enumerate(ims):
            c = im.crop(im.getbbox())
            if x > 0:   # 걷기 그림 키를 서 있는 그림 키에 맞춤
                hw = max(f.crop(f.getbbox()).height for f in fr[dn]); k = h0 / hw
                c = c.resize((max(1, round(c.width * k)), max(1, round(c.height * k))), Image.LANCZOS)
            if c.height > ch - 2 or c.width > cw:
                k = min((ch - 2) / c.height, cw / c.width); c = c.resize((int(c.width * k), int(c.height * k)), Image.LANCZOS)
            sheet.alpha_composite(c, (x * cw + (cw - c.width) // 2, y * ch + ch - 2 - c.height))
    sheet.save(out_path); print(out_path, sheet.size)
