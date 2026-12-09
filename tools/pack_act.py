# 주인공 동작 시트: godot/img/chr/player_<g>_<n>_act.png
# 4줄(아래·왼·오른·위) × 16칸(공격 8 + 기술 8), 칸 = 픽셀랩 96칸 ×2, 오른쪽은 왼쪽을 뒤집음
# 옷 색 바꾼 시트(_1~_3)는 기본 시트(_0)와 같은 색 바꿈표로 칠함
# 사용: python3 tools/pack_act.py <픽셀랩 이름(t_player_m2)> <m|f>
import json, sys, colorsys
from PIL import Image, ImageOps
ORDER = ["south", "west", "east", "north"]
K = 2
def anim(d, name):
    info = json.load(open(f"{d}/info.json"))
    for ai, a in enumerate(info["animations"]):
        if a.get("display_name") == name:
            out = {}
            for di, x in enumerate(a["directions"]):
                n = len(x.get("frames") or x.get("frame_urls") or [])
                out[x["direction"]] = [Image.open(f"{d}/c_animations_{ai}_directions_{di}_frames_{k}.png").convert("RGBA") for k in range(n)]
            out["east"] = [ImageOps.mirror(f) for f in out["west"]]
            return out
    raise SystemExit("동작 없음: " + d + " " + name)
name, g = sys.argv[1], sys.argv[2]
base = "pixellab/out/" + name
A = anim(base + "_attack2", "attack2"); C = anim(base + "_cast2", "cast2")
cols = [(A, i) for i in range(8)] + [(C, i) for i in range(8)]
W = 96
# 발 위치(그림 아래 끝)와 맨 위
bot = max(f.getbbox()[3] for X in (A, C) for dn in ORDER for f in X[dn])
top = min(f.getbbox()[1] for X in (A, C) for dn in ORDER for f in X[dn])
cw, ch = W * K, (bot - top + 1) * K
sheet = Image.new("RGBA", (cw * 16, ch * 4), (0, 0, 0, 0))
for y, dn in enumerate(ORDER):
    for x, (X, i) in enumerate(cols):
        f = X[dn][i].crop((0, top, W, bot + 1)).resize((cw, ch - K), Image.NEAREST)
        sheet.alpha_composite(f, (x * cw, y * ch))
out = f"godot/img/chr/player_{g}_0_act.png"
sheet.save(out); print(out, sheet.size)
# 색 바꿈표: 기본 걷기 시트 → 색 시트
s0 = Image.open(f"godot/img/chr/player_{g}_0.png").convert("RGBA")
for n in (1, 2, 3):
    sn = Image.open(f"godot/img/chr/player_{g}_{n}.png").convert("RGBA")
    mp = {}
    for a, b in zip(s0.getdata(), sn.getdata()):
        if a[3] and a != b: mp.setdefault(a, b)
    # 표에 없는 남색 계열은 가장 가까운 색의 바뀐 값으로
    keys = list(mp)
    im = sheet.copy(); px = im.load()
    cache = {}
    for yy in range(im.height):
        for xx in range(im.width):
            p = px[xx, yy]
            if not p[3]: continue
            if p in mp: px[xx, yy] = mp[p]; continue
            r, gg, b = p[:3]; l = (0.3*r + 0.59*gg + 0.11*b) / 255
            if not (b > r + 6 and 0.08 < l < 0.6): continue
            if p not in cache:
                q = min(keys, key=lambda k: (k[0]-r)**2 + (k[1]-gg)**2 + (k[2]-b)**2)
                cache[p] = mp[q] if (q[0]-r)**2 + (q[1]-gg)**2 + (q[2]-b)**2 < 900 else p
            px[xx, yy] = cache[p]
    im.save(f"godot/img/chr/player_{g}_{n}_act.png"); print(n, len(mp))
