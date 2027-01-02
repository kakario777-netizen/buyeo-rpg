"""작은 짐승 그림을 실제로 작게(점을 뭉개지 않게 원래 색으로만) 줄임. 원본은 git 의 BASE 에서 읽어 몇 번 돌려도 같음"""
import io, subprocess, json, sys, numpy as np
sys.path.insert(0, 'tools'); import pack_mon
from PIL import Image
BASE = '16f10118'; art = json.load(open('godot/data/mon_art.json'))
for k, s in dict(rat=.8, rabbit=.86, cheongseolmo=.8, dukkeobi=.72, lynx=.74).items():
    art[k] = pack_mon.build(k); im = Image.open(f'godot/img/mon/{k}.png').convert('RGBA').copy()
    l = art[k]; nf = 1 + l['walk'] + l['atk'] + l['dead']; w, h = im.width // nf // 2, im.height // 4 // 2; im = im.resize((im.width // 2, im.height // 2), 0)
    n = round(w * s); m = round(h * s); ft = round(l['foot'] / 2 * s) ; l['foot'] = ft * 2; out = Image.new('RGBA', (n * nf, m * 4)); pal = np.array(sorted({p[:3] for p in im.get_flattened_data() if p[3] > 127})).astype(float)
    for y in range(4):
        for x in range(nf):
            c = np.array(im.crop((x * w, y * h, x * w + w, y * h + h))).astype(float); c[..., :3] *= c[..., 3:] / 255
            r = np.array([np.array(Image.fromarray(c[..., i].astype('float32')).resize((n, m), Image.BOX)) for i in range(4)]).transpose(1, 2, 0)
            a = r[..., 3] > 120; rgb = r[..., :3] / np.maximum(r[..., 3:] / 255, .01)
            q = pal[((rgb[:, :, None] - pal[None, None]) ** 2).sum(-1).argmin(-1)]
            out.paste(Image.fromarray(np.dstack([q, a * 255]).astype('uint8')), (x * n, y * m))
    out.resize((out.width * 2, out.height * 2), 0).save(f'godot/img/mon/{k}.png'); print(k, w, '→', n)
json.dump(art, open('godot/data/mon_art.json', 'w'), ensure_ascii=False, indent=1)
# 크기 = 점 하나가 화면에서 몇 칸인가: 2/3 작게 · 1 보통 · 4/3 크게 · 5/3 아주 크게 (사람 키 = 63)
S, L, X = .7, 1.33, 1.7
Z = dict(rat=S, rabbit=S, squirrel=S, kkwong=S, dukkeobi=S, neoguri=S, snake=S, wild_dog=S, sudal=S, fox=S, ojeori=S, salkwaengi=S, bakjwi=S, galmaegi=S, kkotge=S, gaetgajae=S, watersnake=S, salmosa=S,
         gorani=1, wolf=1, seasnake=1, bulyeou=1, yeoubul=S, dokkaebibul=1, big_squirrel=1.33, bear_m=S, boar=L, bear=L, heukgom=L, old_squirrel=X, baeksa=X, sekkori=L, muneo=L, jinmyosu=L)
p = 'godot/data/game.json'; g = json.load(open(p))
for k, v in Z.items(): g['MONSTERS'][k]['scale'] = v
json.dump(g, open(p, 'w'), ensure_ascii=False, indent=1)
