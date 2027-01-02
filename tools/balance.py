"""새 몬스터·물건·사람·세계 지도 + 전투 수치. 순서: balance.py → story.py
기준: 같은 레벨 짐승 하나 = 13번쯤 때려야 쓰러지고 내 체력 30%쯤 잃음. 레벨 차이는 게임 안에서 한 번 더 곱해짐(main.gd gap_mul)"""
import json, os
import numpy as np
from PIL import Image
p = 'godot/data/game.json'; g = json.load(open(p)); M, I, N = g['MONSTERS'], g['ITEMS'], g['NPCS']
def etc(i, n, sell): I[i] = dict(name=n, type='etc', sell=sell)
for a in (('boar_hide', '멧돼지 가죽', 260), ('ash_pelt', '잿빛 늑대 갈기', 300), ('leopard_pelt', '표범 가죽', 420), ('robber_mask', '도굴꾼 복면', 340), ('stolen_gold', '훔친 금장식', 900), ('tiger_claw', '산군 발톱', 5000),
          ('king_claw', '왕갯가재 집게', 520), ('gull_plume', '괭이갈매기 깃', 380), ('pirate_scarf', '해적 두건', 600), ('pirate_arrow', '해적 화살촉', 560), ('captain_seal', '해적 두목 인장', 8000)): etc(*a)
def gear(i, n, t, lv, price, desc, **k): I[i] = dict(name=n, type=t, lv=lv, price=price, desc=desc, **k)
gear('sangun_sword', '산군도', 'weapon', 28, 62000, '산군의 발톱을 칼자루에 박은 큰칼.', atk=[45, 66], icon='⚔️', held='w_hwandu_held')
gear('haeryong_sword', '해룡도', 'weapon', 32, 90000, '파도 무늬가 새겨진 해적 두목의 칼.', atk=[57, 82], icon='⚔️', held='w_hwandu_held')
gear('sangun_armor', '산군 갑옷', 'armor', 29, 58000, '호랑이 줄무늬를 넣은 두꺼운 찰갑.', icon='🛡️'); I['sangun_armor']['def'] = 21
gear('ungjin_helm', '웅진 투구', 'helm', 24, 26000, '웅진성 장수가 쓰는 투구.', icon='🎩'); I['ungjin_helm']['def'] = 8
gear('haeryong_shield', '해룡 방패', 'shield', 30, 40000, '바다 용을 새긴 방패.', icon='🛡️'); I['haeryong_shield']['def'] = 8
# 8장 운봉 고원
for a in (('goat_horn', '산양 뿔', 620), ('lynx_claw', '스라소니 발톱', 680), ('dokkae_club', '도깨비 방망이 조각', 740), ('rust_plate', '녹슨 갑옷 비늘', 780), ('bulga_scale', '불가사리 쇠비늘', 9800)): etc(*a)
gear('musoe_sword', '무쇠 큰칼', 'weapon', 37, 165000, '가야 무쇠를 백 번 접어 벼린 큰칼. 묵직하다.', atk=[86, 123], icon='⚔️', held='w_hwandu_held')
gear('gaya_armor', '가야 철갑', 'armor', 36, 84000, '쇠비늘을 촘촘히 엮은 가야 장수의 갑옷.', icon='🛡️'); I['gaya_armor']['def'] = 26
gear('gaya_helm', '가야 투구', 'helm', 35, 42000, '챙이 달린 둥근 쇠투구.', icon='🎩'); I['gaya_helm']['def'] = 11
gear('bulga_shield', '불가사리 방패', 'shield', 39, 72000, '불가사리가 떨군 쇠비늘로 만든 방패. 불에도 달지 않는다.', icon='🛡️'); I['bulga_shield']['def'] = 12
import colorsys
def icon(new, old, dh=0, ds=1, dv=1):   # 있는 아이콘에서 색을 바꿔 새 물건 그림
    a = np.array(Image.open(f'godot/img/item/{old}.png').convert('RGBA')).astype(float); import matplotlib.colors as mc
    h = mc.rgb_to_hsv(a[..., :3] / 255); h[..., 0] = (h[..., 0] + dh) % 1; h[..., 1] = (h[..., 1] * ds).clip(0, 1); h[..., 2] = (h[..., 2] * dv).clip(0, 1); a[..., :3] = mc.hsv_to_rgb(h) * 255; Image.fromarray(a.astype('uint8')).save(f'godot/img/item/{new}.png')
for a in (('boar_hide', 'gorani_hide', -.02, .9, .7), ('ash_pelt', 'wolf_pelt', .5, .5, .8), ('leopard_pelt', 'spotted_pelt', .02, 1.4, 1.1), ('robber_mask', 'bat_wing', .1, .5, .7), ('stolen_gold', 'gold_earring', 0, 1, 1), ('tiger_claw', 'wildcat_claw', .03, 1.6, 1), ('king_claw', 'mantis_claw', .95, 1.4, .95),
          ('gull_plume', 'gull_feather', .55, 1.6, .95), ('pirate_scarf', 'fox_tail', .97, 1.2, .9), ('pirate_arrow', 'broken_arrow', .5, 1.2, 1), ('captain_seal', 'gold_toad', .95, 1.2, .95), ('sangun_sword', 'geumdong_sword', .97, 1.2, 1), ('haeryong_sword', 'geumdong_sword', .45, 1, 1),
          ('sangun_armor', 'royal_armor', .05, 1.3, 1.1), ('ungjin_helm', 'iron_helm', .5, 1.3, 1.1), ('haeryong_shield', 'gold_shield', .45, 1, 1),
          ('goat_horn', 'gorani_fang', .02, .8, .55), ('lynx_claw', 'wildcat_claw', .55, .5, 1.05), ('musoe_sword', 'iron_sword', .55, 1.4, .8), ('gaya_armor', 'iron_lamellar', .03, 1.3, .8), ('gaya_helm', 'iron_helm', .03, 1.2, .75), ('bulga_shield', 'iron_shield', .58, 1.6, .75)): icon(*a)
for k, f in (('dokkae_club', 'ic_club'), ('rust_plate', 'ic_rust'), ('bulga_scale', 'ic_bulga')): Image.open(f'pixellab/out/{f}/job_images_0.png').convert('RGBA').save(f'godot/img/item/{k}.png')   # 픽셀랩으로 뽑은 전리품
def mon(i, n, sprite, lv, drops, scale=1, **k): M[i] = dict(name=n, sprite=sprite, lv=lv, hp=1, atk=[1, 2], exp=1, aggressive=True, drops=drops, scale=scale, **k)
mon('metdwaeji', '멧돼지', 'boar', 21, [['boar_hide', .5], ['boar_mane', .1]])
mon('jaetwolf', '잿빛 늑대', 'wolf', 22, [['ash_pelt', .5], ['wolf_claw', .3]], 1.2, tint='#aab4c8')
mon('pyobeom', '표범', 'leopard', 24, [['leopard_pelt', .5]], 1)
mon('dogul', '도굴꾼', 'robber', 25, [['robber_mask', .5], ['pickaxe_piece', .3], ['stolen_gold', .03]], 1)
mon('bakjwi2', '큰 박쥐', 'bakjwi', 23, [['bat_wing', .6], ['yamyeongsa', .1]], 1)
mon('dogul_boss', '도굴꾼 두목 쇠망치', 'robber_boss', 27, [['stolen_gold', 1], ['gold_earring', .5]], 1.33, boss=True, money=True)
mon('sangun', '산군', 'tiger', 29, [['tiger_claw', 1]], 1.7, boss=True, money=True)
mon('wanggajae', '왕갯가재', 'gaetgajae', 30, [['king_claw', .5], ['crab_meat', .4]], 1.33, ground='hs', tint='#ffb0a0')
mon('goeae', '괭이갈매기', 'galmaegi', 29, [['gull_plume', .6]], 1, tint='#c8d4e8')
mon('haejeok', '해적', 'pirate', 32, [['pirate_scarf', .5], ['treasure_key', .02]], 1)
mon('haejeok_bow', '해적 궁수', 'pirate_bow', 33, [['pirate_arrow', .5]], 1, range=5)
mon('haejeok_boss', '해적 두목 흑상어', 'pirate_boss', 36, [['captain_seal', 1], ['treasure_key', 1]], 1.33, boss=True, money=True)
mon('sanyang', '산양', 'goral', 35, [['goat_horn', .5]], 1)
mon('seurasoni', '스라소니', 'lynx', 37, [['lynx_claw', .5]], .7)
mon('dokkaebi', '도깨비', 'dokkaebi', 37, [['dokkae_club', .5], ['makgeolli', .15]], 1)
mon('bingapot', '빈 갑옷', 'armor', 39, [['rust_plate', .5]], 1)
mon('bulgasari_boss', '불가사리', 'bulgasari', 41, [['bulga_scale', 1]], 1.25, boss=True, money=True)
# ── 전투 수치 ──
X = [1, 3, 5, 7, 10, 14, 18, 22, 26, 30, 36, 42]
HP = [50, 78, 128, 172, 240, 343, 456, 580, 715, 860, 1090, 1330]      # 그 레벨 주인공 체력
AT = [5, 9, 13, 16, 23, 33, 45, 58, 72, 92, 122, 152]                   # 그 레벨 주인공 한 방(제때 장비를 갖췄을 때)
DF = [1, 4, 5, 6, 13, 20, 24, 30, 37, 46, 56, 67]                    # 그 레벨 방어
f = lambda t, lv: float(np.interp(lv, X, t))
KIND = dict(rabbit=(.6, .7), rat=(.55, .6), squirrel=(.8, .85), kkwong=(.85, .85), sudal=(1.05, 1), neoguri=(1.05, 1), fox=(1.1, 1.15), wild_dog=(1.05, 1.1), snake=(.85, .95), dukkeobi=(.95, .85), gorani=(1.15, .95), ojeori=(1.2, 1), salkwaengi=(1.05, 1.2), wolf=(1.15, 1.2),
            bakjwi=(.7, .85), bakjwi2=(.7, .85), galmaegi=(.95, .95), goeae=(.95, .95), haegol_gungsu=(.75, .95), haejeok_bow=(.75, .95), dokkaebibul=(.75, 1), yeoubul=(.75, .95), pyobeom=(1.05, 1.25), metdwaeji=(1.25, 1.05), sanyang=(1.2, 1), seurasoni=(1, 1.2), dokkaebi=(1.05, 1), bingapot=(1.2, .95), big_squirrel=(.9, .9))
BOSS = dict(old_squirrel=(6, 1.25), baeksa=(6.5, 1.35), boar=(5, 1.4), bear=(5.5, 1.4), sekkori=(6.5, 1.25), muneo=(7, 1.3), heukgom=(7.5, 1.35), dogul_boss=(8, 1.5), jinmyosu=(10, 1.6), sangun=(10, 1.65), haejeok_boss=(11, 1.55), bulgasari_boss=(12, 1.6))
need = lambda lv: 30 * lv ** 1.8 * (1 + (lv / 7) ** 2)
for k, v in M.items():
    lv = v['lv']; h, a = KIND.get(k, (1, 1)); b = BOSS.get(k)
    cave = k in ('big_squirrel', 'watersnake', 'salmosa', 'bulyeou', 'yeoubul', 'seasnake', 'bear_m', 'bakjwi', 'bakjwi2', 'haegol_byeongsa', 'nalgeun_haegol', 'haegol_gungsu', 'dokkaebibul', 'dogul', 'haejeok', 'haejeok_bow', 'dokkaebi', 'bingapot')
    if b: h, a = b
    elif cave: h *= .6; a *= .56                                  # 굴에서는 여럿이 먼저 덤비므로 하나하나는 조금 가볍게
    v['hp'] = max(8, round(12 * f(AT, lv) * h)); m = (.068 * f(HP, lv)) * a + .5 * f(DF, lv); v['atk'] = [max(1, round(m * .8)), max(2, round(m * 1.2))]
    v['exp'] = max(3, round(need(lv) / (26 + lv * 2.6) * (9 if b else (h + a) / 2)))
g['JOB_GROW']['mage']['hp'] = 13; g['JOB_GROW']['priest']['hp'] = 14   # 술법 쓰는 직업도 한두 대는 버티게
# ── 가게: 사비성은 16레벨 장비까지, 그 위는 웅진 대장간 ──
g['SHOPS']['smith']['sells'] = ['bronze_sword', 'iron_sword', 'ring_sword', 'chil_sword', 'leather', 'lamellar', 'iron_lamellar', 'wood_shield', 'iron_shield', 'bisu']
g['SHOPS']['usmith'] = dict(title='웅진 대장간', sells=['chil_sword', 'yongbong_sword', 'geumdong_sword', 'sangun_sword', 'iron_lamellar', 'gold_lamellar', 'royal_armor', 'sangun_armor', 'iron_helm', 'ungjin_helm', 'iron_shield', 'gold_shield', 'bisu'])
g['SHOPS']['ysmith'] = dict(title='무쇠골 대장간', sells=['sangun_sword', 'haeryong_sword', 'musoe_sword', 'sangun_armor', 'gaya_armor', 'ungjin_helm', 'gaya_helm', 'haeryong_shield', 'bisu']); g['SHOPS']['ygranny'] = dict(title='무쇠골 부엌', sells=['jumeokbap', 'boritteok', 'insam', 'ginseng', 'haedokcho', 'hwanhondan', 'baekhwaju', 'return_bell', 'bu_escape', 'bu_tiger', 'bu_turtle'])
g['SHOPS']['utavern'] = dict(title='곰나루 주막', sells=['jumeokbap', 'boritteok', 'insam', 'makgeolli', 'dongdongju', 'baekhwaju']); g['SHOPS']['ushrine'] = dict(title='곰사당 부적', sells=['return_bell', 'bu_sabi', 'bu_ungjin', 'bu_escape', 'bu_tiger', 'bu_turtle', 'bu_wind', 'bu_crow', 'hwanhondan'])
if 'bu_ungjin' not in g['SHOPS']['shrine']['sells']: g['SHOPS']['shrine']['sells'].insert(2, 'bu_ungjin')
I['bu_ungjin']['desc'] = '웅진성으로 바로 간다.'; I['return_bell']['desc'] = '마지막에 들른 마을로 돌아간다.'; I['treasure_key'].update(desc='해적의 보물 상자를 연다. 엽전이 쏟아진다.', money=[4000, 9000])
def npc(i, name, sprite, **k): N[i] = dict(name=name, sprite='npc_' + sprite, up=2.0, look=N['v_guard']['look'], lines=['…'], **k)
npc('u_lord', '웅진 성주', 'lord'); npc('u_guard', '웅진 군사', 'guard'); npc('u_jumo', '곰나루 주모', 'jumo', shop='utavern'); npc('u_smith', '웅진 대장장이', 'smith', shop='usmith'); npc('u_herb', '웅진 의원', 'elder', shop='yakbang'); npc('u_storage', '웅진 창고지기', 'storage', storage=True)
npc('u_priest', '대통사 스님', 'priest', shop='temple'); npc('u_shrine', '곰사당 무녀', 'shrine', shop='ushrine'); npc('u_granny', '떡집 할멈', 'woman'); npc('u_hunter', '늙은 사냥꾼', 'farmer'); npc('board1', '방 붙이는 나졸', 'guard', board=True); npc('board2', '방 붙이는 나졸', 'guard', board=True)
npc('g_hermit', '약초 캐는 노인', 'elder'); npc('g_ferry', '금강 뱃사공', 'farmer', wander=1); npc('i_chief', '섬 촌장', 'elder'); npc('i_boat', '섬 뱃사공', 'farmer'); npc('i_girl', '섬 소녀 파랑이', 'child', wander=2); npc('diver2', '섬 해녀', 'woman', wander=2)
npc('y_chief', '무쇠골 촌장', 'y_chief'); npc('y_smith', '대장장이 마루', 'y_smith', shop='ysmith'); npc('y_storage', '쇠 곳간지기', 'storage', storage=True); npc('y_kid', '꼬마 부들이', 'child', wander=2); npc('y_granny', '부엌 할멈', 'woman', shop='ygranny'); npc('y_herder', '산양 치는 아재', 'farmer', wander=1); npc('y_shrine', '솟대 무녀', 'shrine', shop='ushrine'); npc('board3', '방 붙이는 나졸', 'guard', board=True)
W = g['WORLD']
W['unbong'] = dict(name='운봉 고원', kind='field', lv='35~40', gx=4, gy=2, desc='가야 쇠마을 무쇠골. 산양·스라소니·도깨비. 35레벨 넘는 장비는 무쇠골 대장간에서')
W['mine_cave'] = dict(name='무쇠 굴', kind='dungeon', lv='37~41', gx=4, gy=3, desc='도깨비와 빈 갑옷이 떠도는 옛 쇠 굴. 3층에 불가사리')
W['ungjin'] = dict(name='웅진성', kind='town', lv='', gx=3, gy=1, desc='백제의 옛 도읍. 웅진 관아, 대통사, 곰사당. 16레벨 넘는 장비는 여기 대장간에서')
W['geumgang'] = dict(name='금강 상류', kind='field', lv='20~29', gx=3, gy=2, desc='멧돼지·잿빛 늑대·표범·도굴꾼. 남쪽 골짜기에 산군')
W['dogul_cave'] = dict(name='도굴꾼 굴', kind='dungeon', lv='24~28', gx=3, gy=3, desc='도굴꾼이 훔친 물건을 숨기는 굴. 2층에 두목 쇠망치')
W['gogunsan'] = dict(name='고군산 섬', kind='field', lv='29~37', gx=0, gy=1, desc='왕갯가재·괭이갈매기·해적. 남쪽 해적 소굴 2층에 두목 흑상어')
for l in (['baekma', 'geumgang'], ['ungjin', 'geumgang'], ['geumgang', 'dogul_cave'], ['geumgang', 'unbong'], ['unbong', 'mine_cave']):
    if l not in g['WORLD_LINKS']: g['WORLD_LINKS'].append(l)
g['OBJ_DEF'].update(burner=dict(solid=1), board=dict(solid=1), flag_black=dict(solid=1), furnace=dict(w=2, solid=1), ironpile=dict(w=2, solid=1))      # 이야기 뒤 사비궁 앞마당에 놓이는 금동향로 'burner'
g['MAPS'] = sorted(f[4:-5] for f in os.listdir('godot/data') if f.startswith('map_'))
# ── 기술: 직업마다 5개 (5·10·15·21·28레벨) ──
def _sk(name, short, job, lv, mp, cd, kind, desc, **k): return dict(name=name, short=short, job=job, lv=lv, mp=mp, cd=cd, kind=kind, **k, desc=desc)
g["SKILLS"].update(
 whirl=_sk("회오리베기", "회오리", "warrior", 15, 9, 5000, "around", "제자리에서 크게 돌며 둘레의 적을 모두 벤다. 공격력 1.7배.", rad=1, mul=1.7, fx="slash"),
 wall=_sk("철벽", "철벽", "warrior", 21, 12, 35000, "ward", "12초 동안 받는 피해가 40% 줄어든다.", amt=.4, dur=12000, col="#c8d4e8"),
 cleave=_sk("태산베기", "태산", "warrior", 28, 14, 9000, "melee", "산을 가르듯 내려친다. 공격력 4배, 맞은 적은 2초 동안 비틀거린다.", mul=4.0, stun=2000),
 shadow=_sk("그림자밟기", "그림자", "rogue", 15, 8, 6000, "leap", "5칸 안의 적 등 뒤로 숨어들어 찌른다. 공격력 2배, 잘 급소에 맞는다.", range=5, mul=2.0, crit=.4),
 poison=_sk("독칼", "독칼", "rogue", 21, 9, 7000, "melee", "독 바른 칼로 찌른다. 공격력 1.4배에 6초 동안 독이 더 퍼진다.", mul=1.4, dot=.45, ticks=6),
 fan=_sk("비도난무", "비도", "rogue", 28, 14, 8000, "area", "4칸 안의 적 다섯까지 비수를 흩뿌린다. 공격력 1.9배.", range=4, max=5, mul=1.9, col="#d8d8e0"),
 frost=_sk("서리진", "서리", "mage", 15, 20, 7000, "around", "둘레 2칸에 서리를 깔아 적을 얼린다. 맞은 적은 2초 동안 꼼짝 못 한다.", rad=2, base=12, int=1.6, stun=2000, fx="water"),
 thunder=_sk("벼락", "벼락", "mage", 21, 28, 4500, "strike", "6칸 안의 적에게 벼락을 떨어뜨린다. 곁에 있던 적도 휩쓸린다.", range=6, base=26, int=3.0, splash=.5, col="#ffe98a"),
 dragon=_sk("화룡", "화룡", "mage", 28, 42, 9000, "area", "불의 용을 풀어 5칸 안의 적 여섯까지 태운다.", range=5, max=6, base=34, int=3.0, col="#ff7a2a"),
 ward=_sk("호신부", "호신", "priest", 15, 16, 30000, "ward", "15초 동안 부적이 몸을 지켜 받는 피해가 30% 줄어든다.", amt=.3, dur=15000, col="#ffe28a"),
 heaven=_sk("천벌", "천벌", "priest", 21, 20, 4000, "strike", "5칸 안의 적에게 하늘빛을 내리꽂는다. 곁에 있던 적도 휩쓸린다.", range=5, base=26, int=3.4, splash=.5, col="#fff2c0"),
 lotus=_sk("연화", "연화", "priest", 28, 30, 15000, "heal", "연꽃 기운으로 체력을 크게 채우고 독을 씻어 낸다. 8초 동안 조금씩 더 낫는다.", base=70, int=5.0, regen=8, col="#ffb8d8"))
g['SKILLS']['spirit'].update(cd=1500, mp=10, base=9, int=2.3)   # 승려: 튼튼하지만 너무 느려서 공격을 올림
json.dump(g, open(p, 'w'), ensure_ascii=False, indent=1)
print({k: (v['lv'], v['hp'], v['atk'], v['exp']) for k, v in M.items()})
