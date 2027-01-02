"""픽셀랩 소품·바닥·울타리 → 게임 그림 (2026-12-23 어색한 곳 고치기)"""
import json, numpy as np
from PIL import Image, ImageOps, ImageEnhance
O = "pixellab/out/"; G = "godot/img/"
def L(n, i=0): return Image.open(f"{O}{n}/job_images_{i}.png").convert("RGBA")
def key(im):
    a = np.array(im).astype(int); r, g, b = a[..., 0], a[..., 1], a[..., 2]
    m = (r - g > 60) & (b - g > 60) & (abs(r - b) < 80); a[m] = 0
    # 테두리에 남은 분홍 기운 빼기
    p = (r - g > 18) & (b - g > 18) & ~m; a[..., 0][p] = (g[p] + r[p]) // 2; a[..., 2][p] = g[p]
    return Image.fromarray(a.astype("uint8"))
def trim(im):
    a = np.array(im)[..., 3] > 60; ys, xs = np.where(a); return im.crop((xs.min(), ys.min(), xs.max() + 1, ys.max() + 1))
def half(im, k=.5): return im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)
for n, (s, i) in {"barn": ("p_barn", 0), "garden": ("p_garden", 0), "mill": ("p_mill", 0), "pyeongsang": ("p_pyeongsang", 0), "coop": ("p_coop", 0), "stall_r": ("p_stall_r", 0), "stall_b": ("p_stall_b", 0),
        "stall_g": ("p_stall_g", 0), "in_jars": ("p_injars", 0), "in_candle": ("p_incandle", 1), "stalag": ("p_stalag", 2), "bones": ("p_bones", 1), "shroom": ("p_shroom", 3), "brazier": ("p_brazier", 2)}.items():
    im = trim(L(s, i))
    if n == "shroom": im = half(ImageEnhance.Brightness(ImageEnhance.Color(im).enhance(.55)).enhance(.85), .8)
    if n == "stalag": im = ImageEnhance.Brightness(im).enhance(.9)
    im.save(f"{G}obj2/{n}.png")
trim(L("o_furnace")).save(G + "obj2/furnace.png"); trim(L("o_iron")).resize((128, 103), Image.NEAREST).save(G + "obj2/ironpile.png")   # 무쇠골
for n in "wy": trim(L("p_stall_" + n)).save(f"{G}obj2/stall_{n}.png")
# 바닥 무늬
import sys; sys.path.insert(0, "art"); from bake_ground import seamless
def sv(a, p): Image.fromarray((np.clip(a, 0, 1) * 255).astype("uint8")).save(p)
a = np.array(L("t_pond").convert("RGB")) / 255.; a = seamless(np.dstack([a, np.ones(a.shape[:2])]))
a[..., :3] = a[..., :3] * [.62, .80, .80]; sv(a, G + "ground/pond.png")
half(L("t_tomb")).save(G + "ground/tombfloor.png")
w = L("t_tombwall").crop((0, 0, 460, 161)).resize((166, 58), Image.LANCZOS); ImageEnhance.Brightness(w).enhance(1.5).save(G + "ground/tombwall.png")
for n, s in (("", "t_salt"), ("2", "t_salt2"), ("3", "t_salt3")): half(L(s)).save(G + f"ground/o_saltpan{n}.png")
b = trim(key(L("s_bridge"))); half(b).save(G + "ground/o_bridge.png"); print("다리", b.size)
b = key(L("s_pier")); b = b.crop((8, 8, b.width, b.height)); bd = b.crop((0, 84, b.width, 136))   # 두 칸 폭: 어질러진 것 없는 가운데 판자를 세로로 늘려 넣음(판자 결이 세로라 이음새 없음)
c = Image.new("RGBA", (b.width, b.height + 52)); c.paste(b.crop((0, 0, b.width, 136)), (0, 0)); c.paste(bd, (0, 136)); c.paste(b.crop((0, 136, b.width, b.height)), (0, 188))
half(c).save(G + "ground/o_pier.png")
half(trim(key(L("p_hole42")))).save(G + "ground/o_hole.png")
# 싸리 울타리 한 벌
f = key(L("s_fence")); al = np.array(f)[..., 3] > 60
h = f.crop((78, 58, 270, 131)); v = f.crop((46, 165, 67, 325)); post = trim(f.crop((44, 405, 68, 485)))
print("울타리", h.size, v.size, post.size)
h.save(G + "wall/fence_h.png"); v.save(G + "wall/fence_v.png"); post.save(G + "wall/fence_post.png")
W = json.load(open("godot/data/walls.json")); W["fence"] = {"h": list(h.size), "v": list(v.size), "post": list(post.size), "roof": 14}
json.dump(W, open("godot/data/walls.json", "w"), indent=1)
