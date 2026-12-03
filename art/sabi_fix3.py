# 사비의 바다 3차 손질: 풀빛 밝게, 나무 크게, 새 오층석탑, 담장 조각(가로·세로) 만들기
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage
exec(open('art/sabi_assets2.py').read().split('ROWS = [0')[0])   # L, body, fit, scale, save, hard

# ── 풀밭: 채도·대비 낮추고 밝게 (동물이 잘 보이게) ──
a = np.array(Image.open(f'{S}/tx_grass.png').convert('RGB').resize((384, 384), Image.LANCZOS)).astype(float)
g = a.mean(axis=2, keepdims=True); b = g + (a - g) * .74; mm = b.mean(axis=(0, 1)); b = mm + (b - mm) * .64 + (np.array([140, 160, 92]) - mm)
save(Image.fromarray(np.clip(b, 0, 255).astype(np.uint8)), f'{G}/ground/grass.png')
# 마당 흙: 모래빛 → 다져진 흙빛
a = np.array(Image.open(f'{S}/tx_yard.png').convert('RGB').resize((384, 384), Image.LANCZOS)).astype(float)
g = a.mean(axis=2, keepdims=True); b = g + (a - g) * .6; mm = b.mean(axis=(0, 1)); b = mm + (b - mm) * .8 + (np.array([196, 172, 136]) - mm)
save(Image.fromarray(np.clip(b, 0, 255).astype(np.uint8)), f'{G}/ground/yard.png')

# 큰길 흙: 주황빛을 누르고 차분한 황토빛으로 (마당 흙과 어울리게)
a = np.array(Image.open(f'{S}/tx_road.png').convert('RGB').resize((384, 384), Image.LANCZOS)).astype(float)
g = a.mean(axis=2, keepdims=True); b = g + (a - g) * .5; mm = b.mean(axis=(0, 1)); b = mm + (b - mm) * .7 + (np.array([190, 160, 118]) - mm)
save(Image.fromarray(np.clip(b, 0, 255).astype(np.uint8)), f'{G}/ground/road.png')

# ── 나무 1.5배 · 오층석탑(새 그림) ──
for k, h in {'pine': 340, 'pine2': 370, 'oak': 320, 'willow': 320, 'cherry': 300, 'bigtree': 420, 'pagoda': 300}.items():
    t = body(L(k), 200, 0.02); save(fit(t, h * 3, h), f'{G}/obj2/{k}.png')
# 마당용 작은 나무
save(fit(body(L('cherry'), 200, 0.02), 400, 150), f'{G}/obj2/ytree_c.png')
save(fit(body(L('oak'), 200, 0.02), 400, 150), f'{G}/obj2/ytree_o.png')

# ── 담장 조각 (칸 하나 = 96px, 2배 해상도) ──
def seg(im, w=96):   # 가운데를 잘라 한 칸짜리 가로 조각
    x0 = (im.width - w) // 2; return im.crop((x0, 0, x0 + w, im.height))
def vert(cap, h_body, edge):
    # 세로 담: 위에서 본 지붕(머리) 띠가 담 높이만큼 떠서 세로로 이어짐
    c = cap.rotate(90, expand=True).resize((cap.height, 96))
    o = Image.new('RGBA', (c.width + 4, 96 + h_body)); o.alpha_composite(c, (2, 0))
    d = ImageDraw.Draw(o); d.rectangle((0, 0, 1, 95), fill=edge); d.rectangle((c.width + 2, 0, c.width + 3, 95), fill=edge)
    return o
fw = fit(body(L('fence'), 160, 0.01), 4000, 70)          # 나무 울타리
fw = fw.resize((round(fw.width * 96 * 2 / fw.width), fw.height), Image.LANCZOS)   # 두 칸 너비로 맞춤
save(hard(fw.crop((0, 0, 96, fw.height))), f'{G}/obj2/fence_h.png'); save(hard(fw.crop((96, 0, 192, fw.height))), f'{G}/obj2/fence_h2.png')
# 세로 울타리: 기둥 하나 + 북쪽으로 이어지는 가로대
fa = np.array(fw); col = fa[..., 3].sum(axis=0); px = int(np.argmax(col[:30]))
post = fw.crop((max(0, px - 9), 0, px + 9, fw.height))
rail = tuple(int(v) for v in np.median(fa[fa.shape[0] // 3:fa.shape[0] // 3 + 3, 40:150].reshape(-1, 4), axis=0))
fv = Image.new('RGBA', (40, 96 + fw.height)); _y0 = int(fw.height * .2)
band = fw.crop((20, _y0, 116, _y0 + 36)).rotate(90, expand=True)   # 엮은 나뭇가지 띠를 세로로
fv.alpha_composite(band, (2, _y0))
fv.alpha_composite(post, (20 - post.width // 2, 96)); save(fv, f'{G}/obj2/fence_v.png')
sw = fit(body(L('stonewall'), 160, 0.01), 4000, 84)    # 기와 얹은 돌담
save(seg(sw), f'{G}/obj2/swall_h.png')
cap = seg(sw).crop((0, 0, 96, 30)); save(vert(cap, 84 - 30, (40, 34, 30, 255)), f'{G}/obj2/swall_v.png')
# 흙담: 기와 얹은 돌담의 몸통(돌)을 황토빛 흙으로 — 돌은 드문드문 남김
e = np.array(seg(sw)).astype(float); body_ = np.zeros(e.shape[:2], bool); body_[30:] = True
lum = e[..., :3].mean(axis=2, keepdims=True)
clay = np.array([178, 138, 92]) * (0.55 + 0.6 * (lum / 255))
mix_ = np.where((lum > 70) & body_[..., None], clay * .85 + e[..., :3] * .15, e[..., :3] * np.where(body_[..., None], .8, 1))
e[..., :3] = np.clip(mix_, 0, 255); save(Image.fromarray(e.astype(np.uint8)), f'{G}/obj2/ewall_h.png')
save(vert(cap, 84 - 30, (60, 44, 30, 255)), f'{G}/obj2/ewall_v.png')
cw = body(L('castlewall'), 160, 0.01); cw = cw.resize((384, round(cw.height * 384 / cw.width)), Image.LANCZOS)
save(hard(cw), f'{G}/obj2/castle4.png')
print('fix3 ok')
