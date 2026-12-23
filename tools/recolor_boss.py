# 흰 구렁이 백사·늙은 청설모: 졸개 시트를 회백색으로 바꾼 우두머리 시트
import json, numpy as np
from PIL import Image
A = json.load(open("godot/data/mon_art.json"))
for src, dst, lo, hi in (("snake", "baeksa", (70, 66, 74), (250, 248, 238)), ("cheongseolmo", "neulgeun_cheongseolmo", (52, 48, 50), (214, 206, 196))):
    im = Image.open(f"godot/img/mon/{src}.png").convert("RGBA"); a = np.array(im).astype(float); L = a[..., :3] @ [.35, .5, .15]
    red = (a[..., 0] > 120) & (a[..., 0] - a[..., 1] > 70) & (a[..., 0] - a[..., 2] > 60) & (src == "snake")   # 눈·혀 색은 그대로
    on = a[..., 3] > 100; edge = L < 34; m = on & ~edge & ~red
    p, q = np.percentile(L[m], (4, 96)); t = np.clip((L - p) / (q - p), 0, 1)[..., None] ** .8
    c = np.array(lo) * (1 - t) + np.array(hi) * t
    a[..., :3] = np.where(m[..., None], c, a[..., :3]); Image.fromarray(a.astype("uint8")).save(f"godot/img/mon/{dst}.png"); A[dst] = A[src]
json.dump(A, open("godot/data/mon_art.json", "w"), ensure_ascii=False, indent=1)
