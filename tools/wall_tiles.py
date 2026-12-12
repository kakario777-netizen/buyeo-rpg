"""담 조각을 이음매 없이 잇기 위한 '끝없이 반복되는 띠' 만들기 → godot/img/obj2/<이름>_u.png + godot/data/wall_units.json
원본 가운데(양끝 마감 c px 뺀 부분)에서 반복 주기 p를 찾고, 주기 끝→처음이 자연스럽게 이어지도록 처음 몇 px를 섞음.
게임은 조각마다 이 띠의 '세상 좌표에 맞는 부분'을 그려서 옆 조각과 무늬가 딱 이어지고, 줄 끝에만 원본 마감을 붙임."""
import json, os
import numpy as np
from PIL import Image
D = 'godot/img/obj2/'
KINDS = {'castle4': 'h', 'stonewall': 'h', 'swall_h': 'h', 'ewall_h': 'h', 'swall_v': 'v', 'ewall_v': 'v'}
out = {}
for n, ax in KINDS.items():
    im = np.array(Image.open(D + n + '.png').convert('RGBA')).astype(np.float32)
    if ax == 'v': im = im.transpose(1, 0, 2)
    H, W = im.shape[:2]
    c = max(4, int(W * .1)); mid = im[:, c:W - c]
    best, p = 1e9, 0
    for q in range(max(8, int(mid.shape[1] * .25)), mid.shape[1] - 8):
        e = np.abs(mid[:, q:] - mid[:, :-q]).mean()
        if e < best: best, p = e, q
    k = min(12, mid.shape[1] - p)
    unit = mid[:, :p].copy()
    r = np.linspace(0, 1, k)[None, :, None]
    unit[:, :k] = mid[:, p:p + k] * (1 - r) + mid[:, :k] * r
    if ax == 'v': unit = unit.transpose(1, 0, 2)
    Image.fromarray(np.clip(unit, 0, 255).astype(np.uint8), 'RGBA').save(D + n + '_u.png')
    out[n] = {'ax': ax, 'c': c}
    print(n, 'W', W, 'cap', c, 'period', p, 'err', round(best, 1))
json.dump(out, open('godot/data/wall_units.json', 'w'), indent=1)
