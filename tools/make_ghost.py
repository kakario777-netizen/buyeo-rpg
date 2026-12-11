# 죽었을 때 혼령 그림: 지금 주인공 시트(서기·걷기, 3칸×4줄)를 회백색으로 바꾸고 아래로 갈수록 흐리게
from PIL import Image
for g in ("m", "f"):
    s = Image.open(f"godot/img/chr/player_{g}_0.png").convert("RGBA")
    cw, ch = s.width // 3, s.height // 4
    out = Image.new("RGBA", s.size); po = out.load(); ps = s.load()
    for r in range(4):
        cell = s.crop((0, r * ch, s.width, r * ch + ch)); bb = cell.getbbox()
        top, bot = r * ch + bb[1], r * ch + bb[3]
        for y in range(r * ch, r * ch + ch):
            fade = 1.0 if y < top + (bot - top) * 0.55 else max(0.0, 1 - (y - top - (bot - top) * 0.55) / ((bot - top) * 0.45))
            for x in range(s.width):
                p = ps[x, y]
                if p[3] < 20: continue
                l = (0.3 * p[0] + 0.59 * p[1] + 0.11 * p[2]) / 255
                v = 0.55 + 0.45 * l
                po[x, y] = (int(200 * v + 30), int(210 * v + 30), int(225 * v + 30), int(p[3] * 0.9 * fade))
    out.save(f"godot/img/chr/ghost_{g}.png"); print(g, out.size)
