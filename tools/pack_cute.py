"""방 물건·들꽃·화분·돌탑·마을 동물 그림 넣기 (픽셀랩 결과 → godot/img)"""
import os, numpy as np
from PIL import Image
O = 'pixellab/out/%s/job_images_%d.png'
def load(n, i):
    im = Image.open(O % (n, i)).convert('RGBA'); a = np.array(im); a[..., 3] = np.where(a[..., 3] > 127, 255, 0); a[a[..., 3] == 0] = 0
    return Image.fromarray(a)
def trim(im): return im.crop(im.getbbox())
def touch(im):
    a = np.array(im)[..., 3]; return [k for k, v in dict(t=a[0], b=a[-1], l=a[:, 0], r=a[:, -1]).items() if v.sum() > 255 * 3]
D = 'godot/img/obj2/'
for n, i, out in (('i_weapons', 0, 'in_weapons'), ('i_herbs', 0, 'in_herbs'), ('i_silk', 0, 'in_silk'), ('i_forge', 0, 'in_forge2'), ('i_star', 2, 'in_star'), ('i_table', 1, 'in_table'), ('i_crates', 0, 'in_crates'), ('i_screen', 0, 'in_screen')):
    first = 0 if os.path.exists(O % (n, 0)) else 1
    im = load(n, i + first); print(out, im.size, im.getbbox(), touch(im)); trim(im).save(D + out + '.png')
for n, k, c in (('d_flower', 'flw', 16), ('d_bush', 'fern', 16), ('d_pot', 'pot', 9), ('d_cairn', 'cairn', 9)):
    first = 0 if os.path.exists(O % (n, 0)) else 1
    for i in range(c):
        im = load(n, i + first); trim(im).save(D + f'{k}{i}.png')
        if touch(im): print(k, i, touch(im))
os.makedirs('godot/img/pet', exist_ok=True)
def recol(im, f):
    a = np.array(im).astype(float); L = a[..., :3] @ [.35, .5, .15]; a[..., :3] = f(L[..., None]).clip(0, 255); return Image.fromarray(a.astype('uint8'))
gray = lambda L: L * np.array([.92, .95, 1.0]) * 1.05
black = lambda L: (L - 20) * np.array([.42, .42, .5]) + np.array([24, 22, 30])
f = lambda n: 0 if os.path.exists(O % (n, 0)) else 1
for out, n, i, fn in (('cat0', 'c_cat', 14, None), ('cat1', 'c_cat', 2, gray), ('cat2', 'c_cat', 19, black), ('catsit0', 'c_catsit', 9, None), ('catsit1', 'c_catsit', 4, gray), ('pup0', 'c_pup', 2, None), ('pup1', 'c_pup', 16, None), ('hen0', 'c_hen', 1, None), ('hen1', 'c_hen', 9, None)):
    im = trim(load(n, i + f(n))); (recol(im, fn) if fn else im).save(f'godot/img/pet/{out}.png')
k = 0
for i in range(64):
    im = load('c_chick', i + f('c_chick')); b = im.getbbox()
    if not b or touch(im) or np.array(im)[..., 3].any(1).sum() < 14 or b[0] == 0 or b[1] == 0 or b[2] == 32 or b[3] == 32: continue
    trim(im).save(f'godot/img/pet/chick{k}.png'); print('chick', k, i, b); k += 1
    if k == 3: break
