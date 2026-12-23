# 픽셀랩에서 '이어진 담 한 채'로 뽑은 그림을 조각으로 나눔 → godot/img/wall/*.png + godot/data/walls.json
import json, os
import numpy as np
from PIL import Image
O = 'pixellab/out/'; D = 'godot/img/wall/'; os.makedirs(D, exist_ok=True)
def load(p):
    a = np.array(Image.open(O + p).convert('RGBA')).astype(int)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    a[(r - g > 45) & (b - g > 45) & (abs(r - b) < 90)] = 0      # 분홍 바탕·번진 테두리
    return a.astype(np.uint8)
def save(a, n): Image.fromarray(a).save(D + n + '.png'); return [a.shape[1], a.shape[0]]
def trim(a):
    ys, xs = np.where(a[..., 3] > 0); return a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
def seam(a, ax, lo, hi, per):    # 끝과 처음이 가장 잘 맞는 자리를 찾아 한 토막
    b = a if ax == 1 else a.transpose(1, 0, 2); best = None
    for p in per:
        for s in range(lo, hi - p):
            d = np.abs(b[:, s:s + 3].astype(int) - b[:, s + p:s + p + 3].astype(int)).mean()
            if best is None or d < best[0]: best = (d, s, p)
    print('이음', best); c = b[:, best[1]:best[1] + best[2]]
    return c if ax == 1 else c.transpose(1, 0, 2)
W = {}
for n, bx in (('giwa', 88), ('earth', 87)):
    a = load(f'w1_{n}/job_images_0.png'); top = 66; gnd = 150; e = {}
    e['h'] = save(seam(a[top:gnd], 1, bx + 4, 420, (96, 192, 288)), n + '_h')
    e['v'] = save(seam(a[:, 38:90], 0, 160, 366, (96, 120, 144, 72)), n + '_v')
    l = a[top - 4:160, 34:90].copy(); r = a[top - 4:160, 422:478].copy(); l[34:, 52:] = 0; r[34:, :4] = 0
    e['tl'] = save(l, n + '_tl'); e['tr'] = save(r, n + '_tr')
    p = a[376:480, 155:212].copy(); p[32:, :4] = 0; p[32:, 52:] = 0; p = trim(p); e['post'] = save(p, n + '_post')
    e['roof'] = 28; W[n] = e
a = load('w1_castle/job_images_0.png'); e = {}
e['h'] = save(seam(a[340:480], 1, 108, 404, (192, 144, 240)), 'castle_h')
e['v'] = save(seam(a[:, 32:98], 0, 154, 296, (96,)), 'castle_v')
rf = a[8:60, 18:110]; bd = a[304 + 52:480, 18:110].copy()
bd[:, :6] = 0; bd[:, 86:] = 0
rf = rf.copy(); rf[44:, 86:] = 0; rf[44:, :6] = 0; rf[24:, 89:] = 0
p = trim(np.concatenate([rf, bd])); e['post'] = save(p, 'castle_post'); e['roof'] = 44; W['castle'] = e
json.dump(W, open('godot/data/walls.json', 'w'), indent=1); print(W)
g = load('w2_gate/job_images_0.png'); g[236:, :74] = 0; g[236:, 614:] = 0
g[238:384, 74] = [48, 44, 42, 255]; g[238:384, 613] = [48, 44, 42, 255]
g = g[:, 8:680]; ys = np.where(g[..., 3].any(1))[0]; g = g[ys.min():ys.max() + 1]
Image.fromarray(g).save('godot/img/bld2/gate.png'); print('성문', g.shape)
