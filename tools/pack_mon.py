# 픽셀랩으로 새로 뽑은 몬스터 → 게임 시트 (godot/img/mon/<키>.png) + godot/data/mon_art.json
# 줄 4개: 아래·왼·오른(왼쪽 뒤집기)·위
# 칸 13개: 0 서기 / 1~4 걷기 / 5~10 공격 6칸 / 11~12 쓰러짐(가운데·마지막)
# 쓰러짐은 아래·왼 두 방향만 뽑음 → 위는 아래 것, 오른쪽은 왼쪽 뒤집기
# 2배로 키움(주인공과 같은 점 크기, 게임에서 up=2). 한 방향의 모든 칸은 같은 자리에 붙여 넣음(공격 때 앞으로 튀어나가는 움직임 살리기)
import json, os, sys
from PIL import Image, ImageOps
K = 2
OUT = "pixellab/out"
SIDE_AS_FRONT = set()
ATK_IDX = {("lynx", "north"): [1, 2, 3, 3, 2, 1], ("cheongseolmo", "south"): [1, 2, 6, 7, 8, 1], ("cheongseolmo", "west"): [1, 2, 3, 4, 5, 5]}   # 얼굴이 꼬리에 가리는 칸 빼기
NO_RED = {"cheongseolmo"}   # 입가에 붉은 피 같은 점 지우기
def strip_red(im):
    import numpy as np
    a = np.array(im); r, g, b = a[..., 0].astype(int), a[..., 1].astype(int), a[..., 2].astype(int)
    m = (r > 140) & (r - g > 80) & (r - b > 70); a[m, 3] = 0
    from scipy import ndimage   # 몸에서 떨어진 작은 점(먼지 자국) 지우기
    lab, n = ndimage.label(a[..., 3] > 0, structure=np.ones((3, 3)))
    if n > 1:
        sz = ndimage.sum(np.ones(lab.shape), lab, range(1, n + 1))
        for i, v in enumerate(sz, 1):
            if v < 0.05 * sz.max(): a[lab == i, 3] = 0
    return Image.fromarray(a)
SHRINK = {"rat": .74}   # 토끼·두꺼비보다 작게
def specks(im):   # 몸에서 떨어진 점 3개 이하 부스러기 지우기
    import numpy as np; from scipy import ndimage
    a = np.array(im); lab, n = ndimage.label(a[..., 3] > 0, structure=np.ones((3, 3)))
    if n < 2: return im
    sz = np.bincount(lab.ravel()); a[(sz[lab] <= 3) & (lab > 0)] = 0
    return Image.fromarray(a)
def shrink(im, k):
    import numpy as np
    w, h = round(im.width * k), round(im.height * k); pal = [c[1] for c in sorted(im.getcolors(9999), reverse=True) if c[1][3] > 200][:20]
    a = np.array(im).astype(float); a[..., :3] *= a[..., 3:] / 255
    b = np.array(Image.merge("RGBA", [Image.fromarray(a[..., i].astype("uint8")).resize((w, h), Image.BOX) for i in range(4)])).astype(float)
    al = b[..., 3]; rgb = b[..., :3] / np.maximum(al[..., None], 1) * 255
    P = np.array(pal, float)[:, :3]; d = ((rgb[:, :, None] - P[None, None]) ** 2).sum(-1).argmin(-1)   # 원래 쓰던 색으로만
    o = np.zeros((h, w, 4), "uint8"); o[..., :3] = P[d]; o[..., 3] = (al > 110) * 255
    c = Image.new("RGBA", im.size); c.paste(Image.fromarray(o), ((im.width - w) // 2, im.height - h - 4)); return c
def shade_gorani(im):
    """단색 주황 몸통 → 고라니 갈색 4단 명암(위·왼쪽 밝게, 배·다리 쪽 어둡게, 털 결 조금)"""
    import numpy as np
    from scipy import ndimage
    a = np.array(im); r, g, b = (a[..., i].astype(int) for i in range(3)); on = a[..., 3] > 100
    m = on & (r > 150) & (r - b > 70)          # 밝은 주황
    dk = on & ~m & (r - b > 50) & (r > 90)     # 어두운 주황(먼 다리)
    if not m.any(): return im
    H, W = on.shape; yy, xx = np.mgrid[0:H, 0:W]
    top = np.zeros((H, W)); bot = np.zeros((H, W)); run = np.zeros(W)
    for y in range(H): run = np.where(on[y], run + 1, 0); top[y] = run
    run = np.zeros(W)
    for y in range(H - 1, -1, -1): run = np.where(on[y], run + 1, 0); bot[y] = run
    lef = np.zeros((H, W)); rig = np.zeros((H, W)); run = np.zeros(H)
    for x in range(W): run = np.where(on[:, x], run + 1, 0); lef[:, x] = run
    run = np.zeros(H)
    for x in range(W - 1, -1, -1): run = np.where(on[:, x], run + 1, 0); rig[:, x] = run
    v = top / (top + bot) * .75 + lef / (lef + rig) * .25 + (((xx * 7 + yy * 13) % 5) - 2) * .02 + ((xx * 3 + yy * 5) % 11 == 0) * .12
    tones = np.array([[196, 146, 88], [168, 118, 68], [140, 95, 54], [112, 74, 42]])
    t = np.digitize(v, [.2, .56, .82])
    for i in range(3): a[..., i] = np.where(m, tones[t][..., i], np.where(dk, (92, 60, 34)[i], a[..., i]))
    return Image.fromarray(a)
# 뒷모습(위로 갈 때): 등이 세로로 길어 두 발로 선 것처럼 보여서, 머리와 엉덩이 사이 등만 가로줄을 솎아 짧게(위에서 내려다본 듯)
FORE = {"tiger": .6, "leopard": .6, "rat": .45, "gorani": .42, "bear": .38, "heukgom": .38, "wolf": .5, "rabbit": .6, "cheongseolmo": .7, "neoguri": .6, "fox": .6, "dog": .4, "ojeori": .6, "salkwaengi": .6, "boar": .7, "sudal": .6, "bulyeou": .6}
LUNGE = {"tiger", "leopard", "rat", "gorani", "bear", "heukgom", "wolf", "dog", "ojeori"}
def fore(im, k, force=False):
    b = im.getbbox()
    if not b: return im
    h = b[3] - b[1]; w = b[2] - b[0]
    if h < w * 1.05 and not force: return im      # 이미 납작한 자세(달려들기·쓰러짐)는 그대로
    y0, y1 = b[1] + round(h * .30), b[1] + round(h * .72); keep = max(1, round((y1 - y0) * k))
    rows = list(range(b[1], y0)) + [y0 + round(i * (y1 - y0 - 1) / max(1, keep - 1)) for i in range(keep)] + list(range(y1, b[3]))
    out = Image.new("RGBA", im.size); top = b[3] - len(rows)
    for i, y in enumerate(rows): out.paste(im.crop((0, y, im.width, y + 1)), (0, top + i))
    return out
CROP_LEFT = {"kkwong": ["south"]}   # 앞·뒤 그림에 새가 두 마리 나온 것: 왼쪽 한 마리만 잘라 가운데로
def crop_left(im):
    import numpy as np
    a = list(np.array(im)[:, :, 3].sum(0) > 0); runs = []; st = None
    for i, x in enumerate(a + [False]):
        if x and st is None: st = i
        if not x and st is not None: runs.append((st, i)); st = None
    if len(runs) < 2: return None
    a0, b0 = runs[0]; c = im.crop((a0, 0, b0, im.height))
    out = Image.new("RGBA", im.size); out.paste(c, ((im.width - c.width) // 2, 0)); return out
ATK_SRC = {"galmaegi": "r4_galmaegi_attack"}   # 이 방향 공격만 따로 다시 뽑은 것
R3 = {"rat": "r3_rat", "cheongseolmo": "r4_cheongseolmo", "kkotge": "r4b_kkotge", "kkwong": "r7b_kkwong", "galmaegi": "r3_galmaegi", "gaetgajae": "r3b_gaetgajae"}
BASE = {}   # 그림체 통일판(2026-12-14): 아래 ref()에서 정함
NEW2 = {"rat", "rabbit", "cheongseolmo", "yeoubul", "gaetgajae"}
NEW3 = {"robber": "v_robber", "robber_boss": "v_robber_boss", "pirate": "v_pirate", "pirate_bow": "v_pirate_bow", "pirate_boss": "v_pirate_boss", "tiger": "s_tiger", "leopard": "v2_leopard",
        "goral": "c_goral", "bulgasari": "c_bulga", "dokkaebi": "c_dokkae", "armor": "c_armor", "lynx": "c5_lynx", "bapul": "c3_bapul",
        "haegol_byeongsa": "mm5_haegol_byeongsa", "haegol_gungsu": "mm_haegol_gungsu"}   # 새 지역(2026-12-28)
def ref(k):
    if k in NEW3: return NEW3[k]
    if k == "wolf": return "q2_wolf"
    if k in R3: return R3[k]
    return ("r2_" if k in NEW2 else "r_") + k
def anim(n):
    p = f"{OUT}/{n}/info.json"
    if not os.path.exists(p): return {}
    L = json.load(open(p))["animations"]; w = n.split("_")[-1]   # 한 캐릭터의 동작이 다 들어 있으므로 이름으로 고름(예전엔 첫 번째만 봐서 쓰러짐에 공격 그림이 들어갔음)
    ai = next((i for i, x in enumerate(L) if (w == "walk" and "walking" in x["animation_type"]) or (w in ("attack", "death") and x.get("display_name") == w)), 0); a = L[ai]; out = {}
    for di, x in enumerate(a["directions"]):
        k = len(x.get("frames") or x.get("frame_urls"))
        fr = []
        for t in range(k):
            f = f"{OUT}/{n}/c_animations_{ai}_directions_{di}_frames_{t}.png"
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
    if key in ATK_SRC: A.update(anim(ATK_SRC[key]))
    if key in CROP_LEFT:
        for d in CROP_LEFT[key]:
            rot[d] = crop_left(rot[d]) or rot[d]
            W[d] = [x for x in (crop_left(f) for f in W.get(d, [])) if x]
            ok = [x for x in (crop_left(f) for f in A.get(d, [])) if x]
            A[d] = ok if len(ok) >= 6 else W[d][:4] + W[d][:2]
            D.pop(d, None)
    cells = []
    for row, d in enumerate(["south", "west", "east", "north"]):
        src = "west" if d == "east" else d
        flip = d == "east"
        if key in SIDE_AS_FRONT and src == "west":   # 꽃게는 옆으로 걸으니 좌우도 앞모습으로(옆모습이 세로로 길쭉하게 나와서)
            src = "south"; flip = False
        # 서기는 걷기 첫 칸으로(기본 그림과 걷기 그림 크기가 조금 다를 때가 있어서 걷기에 맞춤)
        idle = W[src][0] if W.get(src) else rot[src]
        walk = pick(W.get(src, []), 4, 1) or [idle] * 4
        atk = A.get(src, [])
        if (key, src) in ATK_IDX: atk = [atk[i] for i in ATK_IDX[(key, src)]]
        else: atk = pick(atk, 6, 1, len(atk) - 1) if atk else [idle] * 6
        dsrc = src if src in D else ("south" if "south" in D else "west")
        dd = D.get(dsrc, [])
        # 쓰러짐: 가장 납작한(키가 가장 작은) 칸을 마지막으로, 그 바로 앞 단계를 가운데로 (끝 칸이 다시 서 있는 경우가 있어서)
        if dd:
            hs = [(im.getbbox() or (0, 0, 0, 0)) for im in dd]
            lo = min(range(len(dd)), key=lambda i: (hs[i][3] - hs[i][1], -i))
            dead = [dd[max(0, lo // 2)], dd[lo]]
        else: dead = [idle, idle]
        frames = [idle] + walk + atk + dead
        if key == "gorani": frames = [shade_gorani(f) for f in frames]
        if d == "north" and key == "wolf":   # 뒷모습을 네발 자세로 다시 그린 것
            nf = []
            for i, f in enumerate(frames):
                e = Image.open(f"{OUT}/b_wolf/job_images_{i}.png").convert("RGBA"); fb = f.getbbox(); eb = e.getbbox(); c = Image.new("RGBA", f.size)
                if i >= 11: nf.append(f); continue
                c.paste(e.crop(eb), ((fb[0] + fb[2] - eb[2] + eb[0]) // 2, fb[3] - eb[3] + eb[1])); nf.append(c)
            frames = nf
        if d == "north" and key in FORE: frames = [fore(f, FORE[key]) for f in frames]
        if d == "north" and key in LUNGE:   # 뒤에서 본 공격: 두 발로 서지 않고 웅크렸다 앞으로(위로) 덮침
            def mv(im, dy):
                o = Image.new("RGBA", im.size); o.paste(im, (0, -dy)); return o
            crouch = fore(frames[0], .55, True); w1, w3 = frames[1], frames[3]
            frames[5:11] = [crouch, crouch, mv(w1, 7), mv(w3, 11), mv(w1, 6), frames[0]]
        if key in SHRINK: frames = [shrink(f, SHRINK[key]) for f in frames]
        if key in NO_RED: frames = [strip_red(f) for f in frames]
        ax, fy = anchor(frames[0])
        if dd and dsrc != src: dd = dd
        frames = [specks(f) for f in frames]
        for c, im in enumerate(frames):
            if flip: im = ImageOps.mirror(im)
            cells.append((c, row, im, (im.width - 1 - ax) if flip else ax, fy))
    # 칸 크기: 모든 칸이 안 잘리게 (예전엔 원본 크기 그대로라 든 무기·쓰러진 몸·앞발이 칸 끝에서 잘렸음). foot = 발바닥 아래로 더 내려오는 만큼(게임이 그만큼 내려 그림)
    hw = up = dn = 0
    for c, row, im, ax, fy in cells:
        b = im.getbbox()
        if b: hw = max(hw, ax - b[0] + 1, b[2] - ax); up = max(up, fy + 1 - b[1]); dn = max(dn, b[3] - fy - 1)
    CW = hw * 2 * K; foot = max(0, dn - 1) * K; CH = (up + 3) * K + foot
    sheet = Image.new("RGBA", (CW * 13, CH * 4))
    for c, row, im, ax, fy in cells:
        big = im.resize((im.width * K, im.height * K), Image.NEAREST); cell = Image.new("RGBA", (CW, CH))
        cell.paste(big, (round(CW / 2 - ax * K - K / 2), CH - foot - 4 - (fy + 1) * K), big)
        sheet.alpha_composite(cell, (c * CW, row * CH))
    sheet.save(f"godot/img/mon/{key}.png")
    return {"walk": 4, "atk": 6, "dead": 2, "foot": foot}
def spots():   # 표범: 희미한 점을 짙은 점으로
    import numpy as np
    f = "godot/img/mon/leopard.png"; a = np.array(Image.open(f).convert("RGBA"))
    for c in ((165, 117, 45), (176, 127, 44), (136, 91, 41)): a[(a[..., :3] == c).all(-1) & (a[..., 3] > 200), :3] = (74, 42, 20)
    Image.fromarray(a).save(f)
if __name__ == "__main__":
    keys = sys.argv[1:]
    art = json.load(open("godot/data/mon_art.json"))
    for k in keys:
        art[k] = build(k); print("ok", k)
        if k == "leopard": spots()
    json.dump(art, open("godot/data/mon_art.json", "w"), ensure_ascii=False, indent=1)
