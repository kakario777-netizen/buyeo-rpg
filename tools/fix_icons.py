"""물건 그림 손보기: 옆 그림 조각 지우기, 막걸리(없던 그림)·떡 쟁반"""
import json, os, numpy as np
from scipy import ndimage
from PIL import Image, ImageDraw
D = 'godot/img/item/'
for f in sorted(os.listdir(D)):
    if not f.endswith('.png') or f in ('rice_cake.png', 'makgeolli.png'): continue
    im = Image.open(D + f).convert('RGBA'); a = np.array(im); m = a[..., 3] > 30; L, n = ndimage.label(m, np.ones((3, 3)))
    if n < 2: continue
    bb = np.where(m); x0, x1 = bb[1].min(), bb[1].max(); sz = ndimage.sum(m, L, range(1, n + 1)); big = sz.max(); cut = 0
    for i in range(1, n + 1):
        xs = np.where(L == i)[1]
        if sz[i - 1] < big * .3 and (xs.min() == 0 or xs.max() == a.shape[1] - 1) or sz[i - 1] < big * .1 and (xs.min() <= x0 + 2 or xs.max() >= x1 - 2) and xs.max() - xs.min() < 24: a[L == i] = 0; cut += 1
        elif sz[i - 1] < 12: a[L == i] = 0; cut += 1
    if cut: Image.fromarray(a).save(D + f); print(f, '조각', cut)
im = Image.open(D + 'nokcha.png').convert('RGBA'); a = np.array(im).astype(float); r, g, b = a[..., 0], a[..., 1], a[..., 2]
green = (a[..., 3] > 0) & (g > b * 1.35) & (g >= r * .8); yy = np.arange(a.shape[0])[:, None] < a.shape[0] * .55; L = (r * .3 + g * .6 + b * .1) / 190
for i, v in enumerate((246, 238, 214)): a[..., i] = np.where(green & yy, np.clip(v * (.62 + .42 * L), 0, 255), a[..., i])
blue = (a[..., 3] > 0) & ~(green & yy)      # 그릇은 옹기빛으로 → 녹차와 구별
l = (r * .3 + g * .59 + b * .11) / 255
for i, v in enumerate((198, 138, 92)): a[..., i] = np.where(blue, np.clip(v * (.18 + l * 1.05), 0, 255), a[..., i])
Image.fromarray(a.astype('uint8')).save(D + 'makgeolli.png')
import io, subprocess
c = Image.open(io.BytesIO(subprocess.check_output(['git', 'show', '16f10118:' + D + 'rice_cake.png']))).convert('RGBA'); S = 4
ca = np.array(c); w = ndimage.binary_fill_holes(ndimage.binary_closing((ca[..., :3].min(-1) > 135) & (ca[..., 3] > 60), iterations=4)); L, n = ndimage.label(w); z = ndimage.sum(w, L, range(1, n + 1))
w = ndimage.binary_dilation(np.isin(L, [k + 1 for k in range(n) if z[k] > 250])); ca[~w] = 0; b = c.getbbox(); c = Image.fromarray(ca); t = Image.new('RGBA', (c.width * S, c.height * S)); d = ImageDraw.Draw(t); B = [b[0] * S, b[1] * S, b[2] * S, b[3] * S]
for k, col in ((0, (43, 26, 14)), (6, (150, 98, 52)), (18, (104, 64, 34)), (24, (74, 44, 24))): d.ellipse([B[0] + k, B[1] + k, B[2] - k, B[3] - k], fill=col + (255,))
t = t.resize(c.size, Image.LANCZOS); t.alpha_composite(c); t.save(D + 'rice_cake.png')
