"""오픈소스(CC0) Ninja Adventure 에셋을 부여전기용으로 가공
 - 원본: art/src_na (Pixel-boy & AAA, CC0 1.0) — https://pixel-boy.itch.io/ninja-adventure-asset-pack
 - 가공: 16px → Scale3x(가장자리 부드럽게 3배 확대) → 48px, 게임 시트 형식으로 재배열, 그림자 추가, 일부 색 보정
 - 출력: web/img/na/<분류>/<이름>.png  (같은 이름의 자체 그림보다 우선 사용)
"""
import os, json
import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(ROOT, 'src_na')
OUT = os.path.join(ROOT, '..', 'web', 'img', 'na')

def load(rel):
    return np.array(Image.open(os.path.join(SRC, rel)).convert('RGBA'))

def scale3x(a):
    """Scale3x (AdvMAME3x) — 픽셀아트 가장자리를 계단 없이 3배로"""
    h, w = a.shape[:2]
    p = np.pad(a, ((1, 1), (1, 1), (0, 0)), mode='edge')
    k = p.view(np.uint32).reshape(h + 2, w + 2)
    A, B, C = k[:-2, :-2], k[:-2, 1:-1], k[:-2, 2:]
    D, E, F = k[1:-1, :-2], k[1:-1, 1:-1], k[1:-1, 2:]
    G, H, I = k[2:, :-2], k[2:, 1:-1], k[2:, 2:]
    db, bf, dh, hf = (D == B) & (D != H) & (B != F), (B == F) & (B != D) & (F != H), (D == H) & (D != B) & (H != F), (H == F) & (H != D) & (F != B)
    o = [None] * 9
    o[0] = np.where(db, D, E)
    o[1] = np.where((db & (E != C)) | (bf & (E != A)), B, E)
    o[2] = np.where(bf, F, E)
    o[3] = np.where((db & (E != G)) | (dh & (E != A)), D, E)
    o[4] = E
    o[5] = np.where((bf & (E != I)) | (hf & (E != C)), F, E)
    o[6] = np.where(dh, D, E)
    o[7] = np.where((dh & (E != I)) | (hf & (E != G)), H, E)
    o[8] = np.where(hf, F, E)
    out = np.zeros((h * 3, w * 3), np.uint32)
    for i in range(9): out[i // 3::3, i % 3::3] = o[i]
    return out.view(np.uint8).reshape(h * 3, w * 3, 4)

def trim(a):
    ys, xs = np.where(a[:, :, 3] > 0)
    if len(xs) == 0: return a
    return a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]

def shadow(a, cx, cy, rx, ry, alpha=70):
    h, w = a.shape[:2]; ys, xs = np.mgrid[0:h, 0:w]
    m = ((xs + .5 - cx) / rx) ** 2 + ((ys + .5 - cy) / ry) ** 2 <= 1
    sh = np.zeros_like(a); sh[m] = (0, 0, 0, alpha)
    # 그림자 위에 그림 얹기
    fa = a[:, :, 3:4] / 255.0
    out = sh.astype(float); out[:, :, :3] = a[:, :, :3] * fa + sh[:, :, :3] * (1 - fa)
    out[:, :, 3] = np.maximum(a[:, :, 3], sh[:, :, 3])
    return out.round().astype(np.uint8)

def place(a, W, H, bottom_pad=0):
    """W×H 캔버스에 아래 가운데 정렬"""
    c = np.zeros((H, W, 4), np.uint8); h, w = a.shape[:2]
    x, y = (W - w) // 2, H - h - bottom_pad
    sx, sy = max(0, -x), max(0, -y); x, y = max(0, x), max(0, y)
    hh, ww = min(h - sy, H - y), min(w - sx, W - x)
    c[y:y + hh, x:x + ww] = a[sy:sy + hh, sx:sx + ww]
    return c

def grade(a, sat=0.9, warm=0.0, mul=1.0):
    """색 보정: 채도·밝기"""
    f = a[:, :, :3].astype(float); g = f.mean(axis=2, keepdims=True)
    f = g + (f - g) * sat; f *= mul; f[:, :, 0] += warm * 12; f[:, :, 2] -= warm * 8
    out = a.copy(); out[:, :, :3] = np.clip(f, 0, 255).round().astype(np.uint8); return out

def save(a, rel):
    p = os.path.join(OUT, rel); os.makedirs(os.path.dirname(p), exist_ok=True)
    Image.fromarray(a, 'RGBA').save(p, optimize=True); return rel

made = []

# ───── 캐릭터: 원본 시트(열=아래·위·왼쪽·오른쪽, 행=걸음 프레임) → 우리 시트(3프레임×아래·왼쪽·오른쪽·위) ─────
CHARS = {
    'player_m_0': 'Boy', 'player_m_1': 'Hunter', 'player_m_2': 'Villager4', 'player_m_3': 'Monk',
    'player_f_0': 'Princess', 'player_f_1': 'Woman', 'player_f_2': 'Cavegirl', 'player_f_3': 'EggGirl',
    'npc_jumo': 'OldWoman', 'npc_smith': 'Villager2', 'npc_tailor': 'Villager5', 'npc_chief': 'Master',
    'npc_gate': 'Samurai', 'npc_gate2': 'Samurai', 'npc_shrine': 'Woman', 'npc_storage': 'OldMan',
    'npc_m_warrior': 'FighterRed', 'npc_m_rogue': 'NinjaDark', 'npc_m_mage': 'SorcererOrange', 'npc_m_priest': 'Monk2',
    'npc_g_jumo': 'Villager', 'npc_v_child': 'Child', 'npc_v_farmer': 'ManGreen', 'npc_v_woman': 'Woman',
    'npc_v_elder': 'OldMan2', 'npc_v_merchant': 'Villager3', 'npc_r_jumo': 'OldWoman', 'npc_hermit': 'OldMan3', 'npc_v_guard': 'SamuraiBlue',
}
DIR_COL = [0, 2, 3, 1]   # 우리 방향(아래,왼,오른,위) → 원본 열
FRAME_ROW = [0, 1, 3]    # 서기, 걸음1, 걸음2
for name, src in CHARS.items():
    sh = load(f'Actor/Characters/{src}/SpriteSheet.png')
    sheet = np.zeros((288, 144, 4), np.uint8); nr = sh.shape[0] // 16
    for d, col in enumerate(DIR_COL):
        for f, row in enumerate(FRAME_ROW if nr >= 4 else [0, 1, 0]):
            fr = scale3x(sh[row * 16:(row + 1) * 16, col * 16:(col + 1) * 16])
            fr = place(fr, 48, 72, 1); fr = shadow(fr, 24, 69, 13, 4)
            sheet[d * 72:(d + 1) * 72, f * 48:(f + 1) * 48] = fr
    made.append(save(sheet, f'chr/{name}.png'))
    for fn in ('Faceset.png', 'Faceset1.png'):
        if os.path.exists(os.path.join(SRC, f'Actor/Characters/{src}/{fn}')): made.append(save(scale3x(load(f'Actor/Characters/{src}/{fn}')), f'face/{name}.png')); break

# ───── 몬스터·동물: 오른쪽 보는 2프레임 ─────
def mon_from_sheet(rel, col=3, rows=(0, 1)):
    sh = load(rel); return [scale3x(sh[r * 16:(r + 1) * 16, col * 16:(col + 1) * 16]) for r in rows]
def mon_from_side(rel, flip=True):
    sh = load(rel); fr = [sh[:, i * 16:(i + 1) * 16] for i in range(sh.shape[1] // 16)][:2]
    return [scale3x(f[:, ::-1] if flip else f) for f in fr]
MONS = {
    'rat': lambda: mon_from_sheet('Actor/Monsters/Mouse/SpriteSheet.png' if os.path.exists(os.path.join(SRC, 'Actor/Monsters/Mouse/SpriteSheet.png')) else 'Actor/Monsters/Mouse/Mouse.png'),
    'snake': lambda: mon_from_sheet('Actor/Monsters/Snake/Snake.png'),
    'fox': lambda: mon_from_side('Actor/Animals/Cub/SpriteSheet.png'),
}
for name, fn in MONS.items():
    frs = fn(); out = np.zeros((48, 96, 4), np.uint8)
    for i, f in enumerate(frs): out[:, i * 48:(i + 1) * 48] = shadow(place(trim(f), 48, 48, 1), 24, 45, 14, 4)
    made.append(save(out, f'mon/{name}.png'))

# ───── 자연물·소품 (원본 타일셋에서 잘라냄, 좌표는 16px 격자) ─────
NAT = load('Tilesets/TilesetNature.png'); HOUSE = load('Tilesets/TilesetHouse.png'); ELEM = load('Tilesets/TilesetElement.png')
def crop(img, x, y, w, h): return trim(img[y:y + h, x:x + w])
OBJS = {
    # 이름: (원본, x, y, w, h, 출력 가로, 그림자(가로 반지름 비율) 또는 None, 색보정)
    'pine':     (NAT, 32, 0, 32, 32, 96, .36, None),
    'pine2':    (NAT, 32, 0, 32, 32, 96, .36, dict(sat=.85, mul=.78)),
    'oak':      (NAT, 256, 0, 32, 32, 96, .36, None),
    'deadtree': (NAT, 64, 0, 32, 32, 96, .3, None),
    'bush':     (NAT, 16, 160, 16, 16, 48, .4, None),
    'stump':    (NAT, 64, 128, 16, 16, 48, .4, None),
    'boulder':  (NAT, 256, 128, 32, 32, 96, .42, None),
    'stones':   (NAT, 256, 288, 16, 16, 48, None, None),
    'arch':     (NAT, 192, 80, 64, 48, 192, .44, None),
    'banner_r': (HOUSE, 368, 320, 16, 32, 48, .3, None),
    'banner_b': (HOUSE, 432, 320, 16, 32, 48, .3, None),
    'laundry':  (ELEM, 224, 32, 32, 32, 96, .4, None),
    'cart':     (ELEM, 0, 48, 32, 32, 96, .42, None),
}
for name, (img, x, y, w, h, W, sh, gr) in OBJS.items():
    a = scale3x(crop(img, x, y, w, h))
    if gr: a = grade(a, **gr)
    Hh = a.shape[0] + 6; a = place(a, max(W, a.shape[1]), Hh, 3)
    if sh: a = shadow(a, a.shape[1] / 2, Hh - 5, a.shape[1] * sh, 5)
    made.append(save(a, f'obj/{name}.png'))
# 닭
ch = load('Actor/Animals/Chicken/SpriteSheetWhite.png')[:, :16][:, ::-1]
made.append(save(shadow(place(trim(scale3x(ch)), 48, 48, 2), 24, 45, 12, 3), 'obj/chicken.png'))

# ───── 바닥 덮개 타일 (투명, 48×48) ─────
TILES = {'tallgrass_0': (NAT, 64, 160), 'tallgrass_1': (NAT, 80, 160), 'rock_0': (NAT, 240, 144), 'rock_1': (NAT, 288, 144)}
for name, (img, x, y) in TILES.items():
    made.append(save(scale3x(img[y:y + 16, x:x + 16]), f'tile/{name}.png'))

js = os.path.join(ROOT, '..', 'web', 'na_list.js')
open(js, 'w').write('// 자동 생성: 오픈소스(CC0 Ninja Adventure)에서 가공한 그림 목록 — art/gen_na.py\nconst NA_LIST = ' + json.dumps(sorted(m[:-4] for m in made)) + ';\n')
print(len(made), 'files')
