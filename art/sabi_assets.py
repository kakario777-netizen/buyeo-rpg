# 사비의 바다: 사용자가 GPT로 만든 그림(art/ref/sabi) → 게임용으로 가공
import os, json
import numpy as np
from PIL import Image, ImageFilter, ImageOps
from scipy import ndimage
S = 'art/ref/sabi'; G = 'godot/img'

def L(k): return Image.open(f'{S}/{k}.png').convert('RGBA')

def clean(im, thr=200, erode=1):
    a = np.array(im); al = a[..., 3] >= thr
    al = ndimage.binary_fill_holes(al) if False else al
    if erode: al = ndimage.binary_erosion(al, iterations=erode) | (ndimage.binary_erosion(al, iterations=erode + 2) & al)
    # 가장 큰 덩어리 주변 작은 부스러기 제거
    lab, n = ndimage.label(ndimage.binary_dilation(al, iterations=6))
    if n > 1:
        sizes = ndimage.sum(al, lab, range(1, n + 1)); keep = np.isin(lab, [i + 1 for i, s in enumerate(sizes) if s > sizes.max() * 0.02])
        al &= keep
    a[..., 3] = np.where(al, 255, 0); out = Image.fromarray(a)
    return out.crop(out.getbbox())

def fit_w(im, w):
    s = w / im.width; im = im.resize((w, max(1, round(im.height * s))), Image.LANCZOS)
    a = np.array(im); a[..., 3] = np.where(a[..., 3] >= 128, 255, 0); return Image.fromarray(a)

def fit_h(im, h):
    s = h / im.height; return fit_w(im, max(1, round(im.width * s)))

def save(im, p):
    os.makedirs(os.path.dirname(p), exist_ok=True); im.save(p)

# ── 건물: 가로 칸수 × 96px (2배 해상도) ──
BLD = {'palace': 11, 'hall': 9, 'temple': 9, 'observatory': 5, 'house': 5, 'house2': 5, 'fisher': 5, 'tavern': 7,
       'shop': 5, 'storage': 5, 'smith': 5, 'shrine': 5, 'hideout': 5, 'beacon': 3, 'gate': 7}
for k, w in BLD.items():
    save(fit_w(clean(L(k)), w * 96), f'{G}/bld2/{k}.png')

# ── 나무·물체 (obj2, 2배 해상도) : 높이 기준 ──
OBJ = {'pine': 230, 'pine2': 250, 'oak': 210, 'willow': 210, 'cherry': 200, 'bigtree': 300, 'bush': 80, 'pagoda': 260}
for k, h in OBJ.items():
    save(fit_h(clean(L(k)), h), f'{G}/obj2/{k}.png')
save(fit_h(clean(L('grass')), 44), f'{G}/obj2/grass.png')

# 바닥 풀숲·들꽃 칸(48px)
def tile(im, name, sz, flip=False):
    im = ImageOps.mirror(im) if flip else im
    t = fit_w(im, sz) if im.width >= im.height else fit_h(im, sz)
    out = Image.new('RGBA', (48, 48)); out.paste(t, ((48 - t.width) // 2, 47 - t.height), t); save(out, f'{G}/tile/{name}.png')
gr = clean(L('grass')); tile(gr, 'tallgrass_0', 40); tile(gr, 'tallgrass_1', 34, True)
fl = clean(L('flowers'), erode=0); tile(fl, 'flower_0', 34); tile(fl, 'flower_1', 28, True); tile(fl, 'flower_2', 24)

# ── 바닥 질감 384px ──
for src, dst in [('tx_grass', 'grass'), ('tx_road', 'road'), ('tx_yard', 'yard'), ('tx_pave', 'pave'), ('tx_sand', 'sand'), ('tx_sea', 'water'), ('tx_mud', 'field')]:
    save(Image.open(f'{S}/{src}.png').convert('RGB').resize((384, 384), Image.LANCZOS), f'{G}/ground/{dst}.png')
for k in ['tx_floor', 'tx_inwall']:
    im = Image.open(f'{S}/{k}.png').convert('RGB'); s = 384 / im.height if k == 'tx_inwall' else 384 / im.width
    save(im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS), f'{G}/ui/{k}.png')

# ── UI ──
def ui(k, w, name, thr=120):
    save(fit_w(clean(L(k), thr, 0), w), f'{G}/ui/{name}.png')
ui('ui_slot', 200, 'f_panel'); ui('ui_tab', 300, 'f_tab'); ui('ui_button', 300, 'f_btn'); ui('ui_chat', 600, 'f_chat')
ui('ui_profile', 160, 'f_profile'); ui('ui_round', 160, 'f_round'); ui('ui_attack', 200, 'f_attack')
# 미니맵 틀: 빈 칸 그림 가운데를 비움
m = np.array(fit_w(clean(L('ui_slot'), 120, 0), 200)); h, w = m.shape[:2]   # 작은 지도 틀: 금테만 남기고 안쪽 어두운 판은 둥근 모양 그대로 뚫음
dark = m[..., :3].max(-1) < 78; lab, _ = ndimage.label(dark); hole = ndimage.binary_fill_holes(lab == lab[h // 2, w // 2])
hole = ndimage.binary_erosion(ndimage.binary_opening(hole, iterations=2), iterations=1); m[hole, 3] = 0; save(Image.fromarray(m), f'{G}/ui/f_mini.png')
save(Image.open(f'{S}/title_bg.png').convert('RGB'), f'{G}/ui/title.png')
save(fit_w(clean(L('title_logo'), 160, 0), 900), f'{G}/ui/logo.png')
save(Image.open(f'{S}/worldmap.png').convert('RGB').resize((836, 470), Image.LANCZOS), f'{G}/ui/worldmap.png')

# ── 플레이어(평민): 이동 3칸×4방향(96×144), 전투 8칸×4방향(144×144) ──
def cells(im, cols, rows):
    cw, ch = im.width / cols, im.height / rows
    return [[im.crop((round(c * cw), round(r * ch), round((c + 1) * cw), round((r + 1) * ch))) for c in range(cols)] for r in range(rows)]
def body(c):
    a = np.array(c); al = a[..., 3] >= 160
    lab, n = ndimage.label(al)
    if n == 0: return None
    sizes = ndimage.sum(al, lab, range(1, n + 1)); big = np.argmax(sizes) + 1
    keep = lab == big
    for i, s in enumerate(sizes):
        if s > sizes.max() * 0.05: keep |= lab == i + 1
    a[..., 3] = np.where(keep, 255, 0); o = Image.fromarray(a); return o.crop(o.getbbox())
def put(sheet, img, cx, by, k):
    img = img.resize((max(1, round(img.width * k)), max(1, round(img.height * k))), Image.LANCZOS)
    a = np.array(img); a[..., 3] = np.where(a[..., 3] >= 128, 255, 0); img = Image.fromarray(a)
    sheet.alpha_composite(img, (int(cx - img.width / 2), int(by - img.height)))
mv = {d: [body(c) for c in cells(Image.open(f'art/ref/gpt/char/commoner_move_{d}.png').convert('RGBA'), 4, 1)[0]] for d in ['down', 'left', 'right', 'up']}
H0 = np.median([b.height for d in mv for b in mv[d]]); k = 132 / H0
sh = Image.new('RGBA', (288, 576))
for r, d in enumerate(['down', 'left', 'right', 'up']):
    for c, f in enumerate([0, 1, 3]):
        put(sh, mv[d][f], c * 96 + 48, r * 144 + 142, k)
for g in ['m', 'f']:
    for i in range(4): save(sh, f'{G}/chr/player_{g}_{i}.png')
fc = cells(L('commoner_fight'), 8, 4); fb = [[body(c) for c in row] for row in fc]
H1 = np.median([b.height for row in fb for b in row if b]); k1 = 132 / H1
fs = Image.new('RGBA', (8 * 144, 4 * 144))
for r, src in enumerate([0, 1, 2, 3]):           # 전투 시트는 남·서·동·북 순서로 그려져 있음 → 게임: 아래·왼·오른·위
    for c in range(8):
        if fb[src][c]: put(fs, fb[src][c], c * 144 + 72, r * 144 + 142, k1)
save(fs, f'{G}/chr/player_fight.png')
gc = cells(L('ghost'), 2, 4); gs = Image.new('RGBA', (2 * 96, 4 * 144))
gb = [[body(c) for c in row] for row in gc]; kg = 100 / np.median([b.height for row in gb for b in row])
for r, src in enumerate([0, 1, 3, 2]):
    for c in range(2): put(gs, gb[src][c], c * 96 + 48, r * 144 + 130, kg)
save(gs, f'{G}/chr/ghost.png')
save(fit_h(clean(L('w_woodsword')), 70), f'{G}/item/w_woodsword_held.png')
print('ok', k, k1)
