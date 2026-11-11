# 사비의 바다 2차 그림 가공: 사용자가 GPT로 만든 원본(art/ref/sabi) → 게임용 그림
import os, json
import numpy as np
from PIL import Image, ImageOps
from scipy import ndimage

S = 'art/ref/sabi'; G = 'godot/img'
def L(k): return Image.open(f'{S}/{k}.png').convert('RGBA')
def save(im, p):
    os.makedirs(os.path.dirname(p), exist_ok=True); im.save(p)

def hard(im, thr=128):
    a = np.array(im); a[..., 3] = np.where(a[..., 3] >= thr, 255, 0); return Image.fromarray(a)

def body(c, thr=200, keep_frac=0.04):
    """칸 하나에서 그림 덩어리만 남기고 잘라냄 (작은 부스러기·번짐 제거)"""
    a = np.array(c); al = a[..., 3] >= thr
    if not al.any(): return None
    lab, n = ndimage.label(ndimage.binary_dilation(al, iterations=2))
    sizes = ndimage.sum(al, lab, range(1, n + 1))
    keep = np.isin(lab, [i + 1 for i, s in enumerate(sizes) if s >= sizes.max() * keep_frac]) & al
    a[..., 3] = np.where(keep, 255, 0); o = Image.fromarray(a); bb = o.getbbox()
    return o.crop(bb) if bb else None

def cells(im, cols, rows):
    cw, ch = im.width / cols, im.height / rows
    return [[im.crop((round(c * cw), round(r * ch), round((c + 1) * cw), round((r + 1) * ch))) for c in range(cols)] for r in range(rows)]

def scale(im, k):
    return hard(im.resize((max(1, round(im.width * k)), max(1, round(im.height * k))), Image.LANCZOS))

def fit(im, w, h):
    k = min(w / im.width, h / im.height); return scale(im, k)

def put(sheet, img, cx, by):
    sheet.alpha_composite(img, (int(cx - img.width / 2), int(by - img.height)))

ROWS = [0, 1, 3, 2]   # 원본 시트 남·서·북·동 → 게임 아래·왼·오른·위

# ── 몬스터 (4행 × 4칸, 사람형은 4행 × 6칸) ──
MON = {  # id: (그림 최대 크기 px(2배 해상도), 칸 수)
    'cheongseolmo': (66, 4), 'neoguri': (84, 4), 'sudal': (92, 4), 'gorani': (112, 4), 'salkwaengi': (92, 4),
    'ojeori': (84, 4), 'kkwong': (72, 4), 'dukkeobi': (60, 4), 'kkotge': (80, 4), 'galmaegi': (80, 4),
    'bakjwi': (76, 4), 'heukgom': (150, 4), 'bulyeou': (96, 4), 'yeoubul': (60, 4), 'sekkori_yeou': (170, 4),
    'gaetgajae': (92, 4), 'keun_muneo': (170, 4), 'jinmyosu': (170, 4),
    'haegol_byeongsa': (138, 6), 'haegol_gungsu': (138, 6)}
art = json.load(open('godot/data/mon_art.json'))
for k, (mx, nf) in MON.items():
    cs = cells(L(k), nf, 4); bs = [[body(c) for c in row] for row in cs]
    big = max(max(b.width, b.height) for row in bs for b in row if b)
    kk = mx / big
    bs = [[scale(b, kk) if b else None for b in row] for row in bs]
    cw = max(b.width for row in bs for b in row if b) + 4; ch = max(b.height for row in bs for b in row if b) + 2
    sh = Image.new('RGBA', (cw * nf, ch * 4))
    for r, src in enumerate(ROWS):
        for c in range(nf):
            b = bs[src][c]
            if b: put(sh, b, c * cw + cw / 2, r * ch + ch - 1)
    save(sh, f'{G}/mon/{k}.png'); art[k] = nf
json.dump(art, open('godot/data/mon_art.json', 'w'), indent=1)

# ── 마을 사람: 한 장 그림 → 3칸×4방향 시트(모두 같은 그림) ──
for f in os.listdir(S):
    if not f.startswith('npc_'): continue
    b = body(L(f[:-4])); b = fit(b, 92, 136)
    if f.startswith('npc_child'): b = scale(b, .75)   # 아이는 어른의 3/4 키
    sh = Image.new('RGBA', (288, 576))
    for r in range(4):
        for c in range(3): put(sh, b if r != 2 else ImageOps.mirror(b), c * 96 + 48, r * 144 + 142)
    save(sh, f'{G}/chr/{f[:-4]}.png')

# ── 무사(직업 무사 캐릭터): 이동 4방향 따로 + 전투 8칸(아래·왼·위, 오른쪽은 뒤집기) ──
def strip(k, n):
    return [body(c) for c in cells(L(k), n, 1)[0]]
mv = {d: strip(f'musa_move_{d}', 4) for d in ['down', 'left', 'right', 'up']}
H = np.median([b.height for d in mv for b in mv[d]]); km = 132 / H
sh = Image.new('RGBA', (288, 576))
for r, d in enumerate(['down', 'left', 'right', 'up']):
    for c, f in enumerate([0, 1, 3]): put(sh, scale(mv[d][f], km), c * 96 + 48, r * 144 + 142)
save(sh, f'{G}/chr/musa.png')
fs = {d: strip(f'musa_fight_{d}', 8) for d in ['down', 'left', 'up']}
fs['right'] = [ImageOps.mirror(b) for b in fs['left']]
H = np.median([b.height for d in fs for b in fs[d]]); kf = 132 / H
sh = Image.new('RGBA', (8 * 144, 4 * 144))
for r, d in enumerate(['down', 'left', 'right', 'up']):
    for c in range(8): put(sh, scale(fs[d][c], kf), c * 144 + 72, r * 144 + 142)
save(sh, f'{G}/chr/musa_fight.png')

# ── 손에 드는 무기 (세운 상태, 손잡이 끝이 아래) ──
save(fit(body(L('w_hwandu')), 40, 96), f'{G}/item/w_hwandu_held.png')
save(fit(body(L('w_woodsword')), 34, 80), f'{G}/item/w_woodsword_held.png')

# ── 아이템 아이콘 (5칸 × 2줄, 128px) ──
ICONS = {
 'icons_1': 'pine_nut barley_pouch pheasant_egg crab_meat badger_oil toad_ooze fox_bead rabbit_fur rabbit_foot squirrel_tail',
 'icons_2': 'rat_whisker pheasant_feather gold_toad raccoon_fur coin_pouch snake_fang snake_gall otter_pelt river_pearl fox_tail',
 'icons_3': 'dog_fang bell_collar gorani_fang gorani_hide wildcat_claw spotted_pelt mud_bead wolf_claw wolf_pelt gull_feather',
 'icons_4': 'silver_pin crab_shell bat_wing yamyeongsa boar_mane boar_tusk bear_chest bear_gall bear_pelt bear_paw',
 'cons_1': 'jumeokbap boritteok insam dongdongju baekhwaju kkuldanji cheongsimhwan haedokcho nokcha hwanhondan',
 'cons_2': 'bu_sabi bu_ungjin bu_escape bu_tiger bu_turtle bu_wind bu_crow yeomju dolpalmae bisu',
 'cons_3': 'hwaetbul mikki mulgam bottari gold_pinecone watersnake_scale venom_sac white_shed white_bead blue_scale',
 'drops_a': 'firefox_tail foxfire silver_tail mantis_claw octopus_ink gomnaru_jade rusty_scale broken_arrow pickaxe_piece gold_earring',
 'drops_b': 'jinmyo_horn gold_crown dokkaebi_horn ssari dokkaebi_hat club_piece torn_bandana arrow_bundle helm_piece iron_chain'}
for sheet, ids in ICONS.items():
    cs = cells(L(sheet), 5, 2); ids = ids.split()
    for i, iid in enumerate(ids):
        b = body(cs[i // 5][i % 5], keep_frac=0.02)
        t = fit(b, 116, 116); o = Image.new('RGBA', (128, 128)); o.alpha_composite(t, ((128 - t.width) // 2, (128 - t.height) // 2))
        save(o, f'{G}/item/{iid}.png')
t = fit(body(L('treasure_key')), 116, 116); o = Image.new('RGBA', (128, 128)); o.alpha_composite(t, ((128 - t.width) // 2, (128 - t.height) // 2)); save(o, f'{G}/item/treasure_key.png')
# 기존 아이템 중 새 그림으로 바꿀 것
for old, new in [('herb', 'haedokcho'), ('ginseng', 'insam')]:
    pass

# ── 소품 (높이 px, 2배 해상도) ──
PROPS = {'well': 120, 'jars': 90, 'rock': 70, 'searock': 96, 'stump': 60, 'reeds': 90, 'lotus': 40, 'boat': 80, 'sailboat': 220,
         'wreck': 150, 'jangseung': 150, 'fence': 70, 'stonewall': 80, 'castlewall': 170, 'cave': 200, 'dock': 90, 'net': 110,
         'fishrack': 120, 'saltpile': 80, 'stall': 130, 'cart': 90, 'firewood': 90, 'banner': 210, 'lantern': 120, 'torch': 150,
         'sotdae': 230, 'sign': 110, 'pagoda2': 260,
         'in_counter': 70, 'in_shelf': 110, 'in_altar': 80, 'in_forge': 110, 'in_mat': 60}
for k, h in PROPS.items():
    b = body(L(k), keep_frac=0.01)
    save(fit(b, h * 4, h), f'{G}/obj2/{k}.png')

# ── UI ──
def ui(src, w, name, thr=160):
    save(fit(body(L(src), thr, 0.01), w, 4000), f'{G}/ui/{name}.png')
ui('ui_btn', 300, 'f_btn'); ui('ui_btn_red', 300, 'f_btn_red'); ui('ui_tab2', 300, 'f_tab'); ui('ui_panel', 240, 'f_panel')
ui('ui_slot2', 160, 'f_slot'); ui('ui_bar2', 480, 'f_bar'); ui('btn_attack', 240, 'f_attack'); ui('btn_run', 160, 'f_run')
_im = L('btn_run_slot'); save(fit(body(_im.crop((_im.width // 2, 0, _im.width, _im.height)), 160, 0.5), 160, 4000), f'{G}/ui/f_round.png'); ui('dpad_base', 300, 'dpad_base')
# 방향키 화살표: 네모 그림을 둥글게 잘라 금테 → 받침 구멍(원)에 꼭 맞게
from PIL import ImageDraw
_a = fit(body(L('dpad_arrow'), 160, 0.01), 240, 240); _c = Image.new('RGBA', (240, 240)); _c.alpha_composite(_a, ((240 - _a.width) // 2, (240 - _a.height) // 2))
_m = Image.new('L', (960, 960)); ImageDraw.Draw(_m).ellipse((40, 40, 920, 920), fill=255); _m = _m.resize((240, 240), Image.LANCZOS)
_o = Image.new('RGBA', (240, 240)); _o.paste(_c, (0, 0), _m)
_r = Image.new('RGBA', (960, 960)); _d = ImageDraw.Draw(_r)
_d.ellipse((40, 40, 920, 920), outline=(60, 36, 10, 255), width=44); _d.ellipse((52, 52, 908, 908), outline=(214, 172, 84, 255), width=24); _d.ellipse((58, 58, 902, 902), outline=(250, 224, 150, 255), width=6)
_o.alpha_composite(_r.resize((240, 240), Image.LANCZOS)); save(_o, f'{G}/ui/dpad_arrow.png')

# ── 효과: 가로 4칸 → 칸마다 192px 띠 ──
for k in ['fx_slash', 'fx_hit', 'fx_punch', 'fx_arrow', 'fx_fire', 'fx_water', 'fx_heal', 'fx_level']:
    cs = cells(L(k), 4, 1)[0]
    fr = [body(c, 150, 0.02) for c in cs]
    big = max(max(b.width, b.height) for b in fr if b); kk = 180 / big
    sh = Image.new('RGBA', (192 * 4, 192))
    for i, b in enumerate(fr):
        if b: b = scale(b, kk); sh.alpha_composite(b, (i * 192 + (192 - b.width) // 2, (192 - b.height) // 2))
    save(sh, f'{G}/fx/{k}.png')
save(fit(body(L('fx_brush_big'), 120, 0.01), 900, 500), f'{G}/fx/fx_brush_big.png')
print('assets ok')
