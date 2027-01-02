# 새로 뽑은 NPC(픽셀랩 글 설명 생성) → 게임 시트
# 3칸(서기·걷기1·걷기2) × 4줄(아래·왼·오른·위), 2배 키움(주인공과 같은 점 크기, 게임에서 up=2)
# 맞춤 기준: 몸 가운데(불투명 점의 x 중앙값) + 발바닥(가로로 4점 이상 찬 가장 아래 줄) → 창·지팡이가 있어도 안 흔들림
# 오른쪽은 왼쪽을 뒤집어 씀
import json
from PIL import Image, ImageOps
K = 2; CW, CH = 120, 144
ORDER = ["south", "west", "east", "north"]
MAP = {"npc_chief": "n6_chief", "npc_guard": "n6_guard", "npc_jumo": "n7_jumo", "npc_smith": "n5_smith",
       "npc_tailor": "n5_tailor", "npc_shrine": "n5_shrine", "npc_storage": "n5_storage", "npc_warrior": "n5_warrior",
       "npc_rogue": "n5_rogue", "npc_mage": "n5_mage", "npc_priest": "n5_priest", "npc_child": "n5_child",
       "npc_farmer": "n5_farmer", "npc_woman": "n5_woman", "npc_elder": "n6_elder", "npc_merchant": "n6_merchant", "npc_lord": "v_lord", "npc_y_chief": "c_y_chief", "npc_y_smith": "c_y_smith"}
def walk(n):
    a = json.load(open(f"pixellab/out/{n}_walk/info.json"))["animations"][0]
    out = {}
    for di, x in enumerate(a["directions"]):
        k = len(x.get("frames") or x.get("frame_urls"))
        out[x["direction"]] = [Image.open(f"pixellab/out/{n}_walk/c_animations_0_directions_{di}_frames_{t}.png").convert("RGBA") for t in range(k)]
    out["east"] = [ImageOps.mirror(f) for f in out["west"]]
    return out
def anchor(im):
    px = im.load(); W, H = im.size; xs = []; feet = 0
    for y in range(H):
        row = [x for x in range(W) if px[x, y][3] > 100]
        xs += row
        if len(row) >= 4: feet = y
    xs.sort()
    return xs[len(xs) // 2], feet
def place(sheet, im, cx, cy):
    ax, fy = anchor(im); big = im.resize((im.width * K, im.height * K), Image.NEAREST)
    tmp = Image.new("RGBA", (CW, CH))
    tmp.paste(big, (round(CW / 2 - ax * K - K / 2), CH - 2 - (fy + 1) * K), big)
    sheet.alpha_composite(tmp, (cx * CW, cy * CH))
for sp, n in MAP.items():
    R = {d: Image.open(f"pixellab/out/{n}/c_rotation_urls_{d}.png").convert("RGBA") for d in ("south", "west", "north")}
    R["east"] = ImageOps.mirror(R["west"])
    Wk = walk(n)
    sheet = Image.new("RGBA", (CW * 3, CH * 4))
    for y, d in enumerate(ORDER):
        for x, im in enumerate([R[d], Wk[d][2], Wk[d][6]]): place(sheet, im, x, y)
    sheet.save(f"godot/img/chr/{sp}.png")
print("ok", len(MAP))
# 걷기 8칸(npc_*_walk.png): 동작 전체를 한 번에 맞춰서 걸을 때 몸이 좌우로 안 출렁임
for sp, n in MAP.items():
    Wk = walk(n); sheet = Image.new("RGBA", (CW * 8, CH * 4))
    for y, d in enumerate(ORDER):
        A = [anchor(f) for f in Wk[d][:8]]; ax = sum(a[0] for a in A) / 8; fy = max(a[1] for a in A)
        for x, im in enumerate(Wk[d][:8]):
            big = im.resize((im.width * K, im.height * K), Image.NEAREST); tmp = Image.new("RGBA", (CW, CH))
            tmp.paste(big, (round(CW / 2 - ax * K - K / 2), CH - 2 - (fy + 1) * K), big); sheet.alpha_composite(tmp, (x * CW, y * CH))
    sheet.save(f"godot/img/chr/{sp}_walk.png")
