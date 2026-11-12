# 사비의 바다 기획 데이터: 아이템·몬스터·가게·사람
import json
p = 'godot/data/game.json'; g = json.load(open(p))
I = g['ITEMS']
I.pop('acorn', None)
def etc(i, n, sell, **k): I[i] = dict(name=n, type='etc', sell=sell, **k)
def use(i, n, price, desc, **k): I[i] = dict(name=n, type='use', price=price, sell=max(1, price // 4), desc=desc, **k)
# ── 소모품 ──
I['herb'].update(desc='체력을 60 채운다.')
use('jumeokbap', '주먹밥', 35, '체력을 120 채운다.', heal=120)
use('boritteok', '보리떡', 80, '체력을 250 채운다.', heal=250)
use('insam', '인삼', 200, '체력을 500 채운다.', heal=500)
I['ginseng'].update(name='산삼', heal=99999, price=1200, sell=300, desc='체력을 모두 채운다.')
I['rice_cake'].update(desc='마력을 40 채운다.')
I['makgeolli'].update(mana=80, price=45, sell=11, desc='마력을 80 채운다.', icon='🍶')
use('dongdongju', '동동주', 120, '마력을 200 채운다.', mana=200)
use('baekhwaju', '백화주', 900, '마력을 모두 채운다.', mana=99999)
use('kkuldanji', '꿀단지', 180, '체력·마력을 150씩 채운다.', heal=150, mana=150)
use('cheongsimhwan', '청심환', 700, '체력·마력을 절반씩 채운다.', pct=0.5)
use('haedokcho', '해독초', 25, '몸에 퍼진 독을 푼다.', cure=1)
use('nokcha', '녹차', 40, '독을 풀고 마음을 가라앉힌다(마력 30).', cure=1, mana=30)
use('hwanhondan', '환혼단', 500, '혼령일 때 써서 그 자리에서 되살아난다.', revive=1)
I['return_bell'].update(desc='마지막에 들른 마을로 돌아간다.')
use('bu_sabi', '사비 부적', 60, '사비성으로 바로 간다.', warp='sabi')
use('bu_ungjin', '웅진 부적', 80, '웅진성으로 간다. (웅진이 열리면)', warp='ungjin')
use('bu_escape', '굴 탈출 부적', 40, '굴 안에서 쓰면 입구로 나간다.', warp='escape')
use('bu_tiger', '호랑이 부적', 150, '5분 동안 공격력 +15%.', buff='atk', amt=0.15, dur=300)
use('bu_turtle', '거북 부적', 150, '5분 동안 방어력 +15%.', buff='def', amt=0.15, dur=300)
use('bu_wind', '바람 부적', 120, '3분 동안 걸음이 빨라진다.', buff='spd', amt=0.25, dur=180)
use('bu_crow', '삼족오 부적', 400, '10분 동안 경험치 +20%.', buff='exp', amt=0.2, dur=600)
use('yeomju', '염주', 200, '5분 동안 마력이 두 배로 빨리 찬다.', buff='mpr', amt=1.0, dur=300)
use('dolpalmae', '돌팔매', 2, '4칸 앞 짐승에게 돌을 던진다.', throw=[4, 8], range=4)
use('bisu', '비수 묶음', 15, '5칸 앞 적에게 비수를 던진다.', throw=[14, 24], range=5)
use('hwaetbul', '횃불', 20, '3분 동안 굴 안을 밝게 비춘다.', buff='light', amt=1, dur=180)
use('mikki', '미끼 고기', 10, '던지면 주변 짐승이 몰려온다.', bait=1)
use('mulgam', '물감 단지', 300, '옷 색을 바꾼다.', dye=1)
use('bottari', '가방 보따리', 2000, '가방 칸이 6칸 늘어난다. (최대 48칸)', bag=6)
use('coin_pouch', '엽전 꾸러미', 0, '열면 엽전이 나온다.', money=[100, 300]); I['coin_pouch']['sell'] = 60
use('mud_bead', '흙구슬', 0, '깨뜨리면 엽전이나 약초가 나온다.', money=[30, 120]); I['mud_bead']['sell'] = 20
use('treasure_key', '보물 상자 열쇠', 0, '해적 소굴 보물 상자를 연다. (다음 빌드)'); I['treasure_key']['sell'] = 500
# 먹을 수 있는 전리품
use('pine_nut', '잣송이', 0, '체력을 30 채운다.', heal=30); I['pine_nut']['sell'] = 3
use('barley_pouch', '보리 낟알 주머니', 0, '체력을 40 채운다.', heal=40); I['barley_pouch']['sell'] = 3
use('pheasant_egg', '꿩알', 0, '체력을 80 채운다.', heal=80); I['pheasant_egg']['sell'] = 8
use('crab_meat', '게살', 0, '체력을 150 채운다.', heal=150); I['crab_meat']['sell'] = 15
use('badger_oil', '오소리 기름', 0, '체력을 120 채운다.', heal=120); I['badger_oil']['sell'] = 14
use('toad_ooze', '두꺼비 진액', 0, '마력을 50 채운다.', mana=50); I['toad_ooze']['sell'] = 10
use('fox_bead', '여우 구슬', 0, '마력을 300 채운다.', mana=300); I['fox_bead']['sell'] = 120
use('gold_pinecone', '황금 잣송이', 0, '체력을 모두 채운다.', heal=99999); I['gold_pinecone']['sell'] = 400
use('white_bead', '백사 구슬', 0, '먹으면 마력 최대치가 영원히 10 오른다.', perm='maxMp', amt=10); I['white_bead']['sell'] = 800
use('gomnaru_jade', '곰나루 옥', 0, '지니면 기운이 돈다. 먹으면 체력 최대치가 영원히 30 오른다.', perm='maxHp', amt=30); I['gomnaru_jade']['sell'] = 1500
# ── 판매용 전리품 ──
for i, n, s in [('rabbit_fur', '토끼털', 4), ('rabbit_foot', '토끼 앞발 부적', 40), ('squirrel_tail', '청설모 꼬리털', 30), ('rat_whisker', '쥐수염', 6),
                ('pheasant_feather', '장끼 꼬리깃', 45), ('gold_toad', '금두꺼비 장식', 120), ('raccoon_fur', '너구리 털', 14), ('snake_fang', '독니', 12),
                ('snake_gall', '뱀 쓸개', 60), ('otter_pelt', '수달 가죽', 25), ('river_pearl', '민물 진주', 200), ('fox_tail', '붉은 여우 꼬리', 22),
                ('dog_fang', '들개 송곳니', 10), ('bell_collar', '방울 목걸이', 70), ('gorani_fang', '고라니 송곳니', 30), ('gorani_hide', '고라니 가죽', 90),
                ('wildcat_claw', '삵 발톱', 35), ('spotted_pelt', '점박이 털가죽', 150), ('wolf_claw', '늑대 발톱', 40), ('wolf_pelt', '잿빛 늑대 털가죽', 160),
                ('gull_feather', '갈매기 깃털', 25), ('silver_pin', '은비녀', 300), ('crab_shell', '단단한 게딱지', 60), ('bat_wing', '박쥐 날개막', 30),
                ('yamyeongsa', '야명사', 180), ('boar_mane', '멧돼지 갈기', 120), ('boar_tusk', '큰 어금니', 500), ('bear_chest', '반달 가슴털', 150),
                ('bear_gall', '웅담', 900), ('bear_pelt', '곰 털가죽', 400), ('bear_paw', '흑곰 앞발', 1200),
                ('watersnake_scale', '물뱀 비늘', 35), ('venom_sac', '살모사 독주머니', 120), ('white_shed', '백사 허물', 500), ('blue_scale', '바다뱀 푸른 비늘', 70),
                ('firefox_tail', '불여우 꼬리', 90), ('foxfire', '여우불씨', 60), ('silver_tail', '은빛 꼬리', 900), ('mantis_claw', '갯가재 집게', 80),
                ('octopus_ink', '문어 먹물', 700), ('rusty_scale', '녹슨 찰갑 조각', 90), ('broken_arrow', '부러진 화살', 70), ('pickaxe_piece', '곡괭이 조각', 80),
                ('gold_earring', '금귀걸이', 1500), ('jinmyo_horn', '진묘수 뿔', 2500)]:
    etc(i, n, s)
for k in ['rat_tail', 'snake_skin', 'wolf_pelt_old']: I.pop(k, None)
I['gold_crown'] = dict(name='금제 관 장식', type='helm', def_=0, lv=20, sell=3000, desc='무령왕 관을 닮은 불꽃 모양 금관 장식.')
I['gold_crown']['def'] = 6; del I['gold_crown']['def_']
I['wood_sword'].update(name='목검', held='w_woodsword_held')
I['ring_sword'].update(held='w_hwandu_held')
I['bronze_sword']['held'] = 'w_woodsword_held'; I['iron_sword']['held'] = 'w_hwandu_held'
for k in I.values(): k.pop('icon', None) if False else None

# ── 몬스터 ──
M = {}
def mon(i, n, sprite, lv, hp, atk, exp, aggr, drops, **k):
    M[i] = dict(name=n, sprite=sprite, lv=lv, hp=hp, atk=atk, exp=exp, aggressive=aggr, drops=drops, **k)
mon('rabbit', '토끼', 'rabbit', 1, 20, [1, 3], 6, False, [['rabbit_fur', .7], ['rabbit_foot', .04]])
mon('rat', '들쥐', 'rat', 1, 16, [1, 2], 4, False, [['barley_pouch', .6], ['rat_whisker', .1]])
mon('squirrel', '청설모', 'cheongseolmo', 2, 30, [2, 4], 10, False, [['pine_nut', .7], ['squirrel_tail', .05]])
mon('kkwong', '장끼', 'kkwong', 3, 40, [2, 5], 14, False, [['pheasant_egg', .6], ['pheasant_feather', .06]])
mon('dukkeobi', '두꺼비', 'dukkeobi', 4, 50, [3, 6], 18, False, [['toad_ooze', .6], ['gold_toad', .04]])
mon('neoguri', '너구리', 'neoguri', 4, 60, [4, 7], 22, False, [['raccoon_fur', .7], ['coin_pouch', .06]])
mon('snake', '독사', 'snake', 5, 55, [4, 7], 24, True, [['snake_fang', .6], ['snake_gall', .06]], poison=1)
mon('wild_dog', '들개', 'dog', 5, 65, [5, 8], 26, True, [['dog_fang', .6], ['bell_collar', .05]])
mon('sudal', '수달', 'sudal', 5, 70, [5, 8], 28, False, [['otter_pelt', .6], ['river_pearl', .03]])
mon('fox', '여우', 'fox', 6, 80, [6, 9], 34, True, [['fox_tail', .6], ['fox_bead', .04]])
mon('gorani', '고라니', 'gorani', 7, 110, [7, 11], 50, False, [['gorani_fang', .6], ['gorani_hide', .08]])
mon('ojeori', '오소리', 'ojeori', 7, 120, [7, 11], 52, False, [['badger_oil', .6], ['mud_bead', .1]])
mon('salkwaengi', '삵', 'salkwaengi', 9, 140, [9, 14], 70, True, [['wildcat_claw', .6], ['spotted_pelt', .06]])
mon('wolf', '늑대', 'wolf', 10, 170, [10, 15], 85, True, [['wolf_claw', .6], ['wolf_pelt', .06]])
mon('bakjwi', '박쥐', 'bakjwi', 9, 110, [8, 12], 60, True, [['bat_wing', .6], ['yamyeongsa', .05]])
mon('galmaegi', '갈매기', 'galmaegi', 10, 140, [9, 13], 75, False, [['gull_feather', .7], ['silver_pin', .03]])
mon('kkotge', '꽃게', 'kkotge', 12, 200, [11, 17], 100, False, [['crab_meat', .6], ['crab_shell', .1]])
mon('gaetgajae', '갯가재', 'gaetgajae', 14, 240, [13, 19], 130, True, [['mantis_claw', .5], ['crab_meat', .3]])
mon('boar', '큰 멧돼지', 'boar', 14, 600, [16, 24], 400, True, [['boar_mane', 1], ['boar_tusk', .2]], boss=True, money=True)
mon('bear', '반달곰', 'bear', 16, 800, [18, 28], 600, True, [['bear_chest', 1], ['bear_gall', .15]], boss=True, money=True)
mon('bear_m', '새끼곰', 'bear', 13, 260, [12, 18], 150, True, [['bear_chest', .3]], scale=.7)
mon('heukgom', '흑곰', 'heukgom', 19, 1400, [24, 34], 1200, True, [['bear_pelt', 1], ['bear_paw', .15], ['gomnaru_jade', .05]], boss=True, money=True)
mon('big_squirrel', '큰 청설모', 'cheongseolmo', 4, 60, [3, 6], 20, True, [['pine_nut', .7], ['squirrel_tail', .08]], scale=1.3)
mon('old_squirrel', '늙은 청설모', 'cheongseolmo', 7, 400, [7, 11], 220, True, [['gold_pinecone', 1], ['squirrel_tail', .5]], boss=True, money=True, scale=1.8, tint='#e8e4dc')
mon('watersnake', '물뱀', 'snake', 7, 100, [7, 10], 45, True, [['watersnake_scale', .6], ['snake_gall', .06]], tint='#7aa6c8')
mon('salmosa', '살모사', 'snake', 9, 130, [9, 13], 62, True, [['snake_fang', .5], ['venom_sac', .08]], poison=1, tint='#8a7050')
mon('baeksa', '백사', 'snake', 12, 700, [13, 20], 500, True, [['white_shed', 1], ['white_bead', .15]], boss=True, money=True, poison=1, scale=1.9, tint='#f4f2ea')
mon('bulyeou', '불여우', 'bulyeou', 12, 210, [12, 18], 110, True, [['firefox_tail', .5], ['fox_bead', .06]])
mon('yeoubul', '여우불', 'yeoubul', 11, 150, [11, 15], 90, True, [['foxfire', .5]])
mon('sekkori', '꼬리 셋 여우', 'sekkori_yeou', 16, 1100, [18, 26], 900, True, [['silver_tail', 1], ['fox_bead', 1]], boss=True, money=True)
mon('seasnake', '바다뱀', 'snake', 13, 220, [12, 18], 120, True, [['blue_scale', .5], ['snake_fang', .3]], poison=1, tint='#4a8ab0')
mon('muneo', '큰 문어', 'keun_muneo', 18, 1500, [22, 30], 1300, True, [['octopus_ink', 1], ['river_pearl', .3]], boss=True, money=True)
mon('haegol_byeongsa', '해골 병사', 'haegol_byeongsa', 22, 420, [24, 32], 300, True, [['rusty_scale', .5]])
mon('haegol_gungsu', '해골 궁수', 'haegol_gungsu', 24, 360, [22, 30], 330, True, [['broken_arrow', .5]], range=5)
mon('dokkaebibul', '도깨비불', 'yeoubul', 21, 300, [20, 28], 260, True, [['foxfire', .4], ['pickaxe_piece', .1], ['gold_earring', .02]], tint='#7ab4ff')
mon('jinmyosu', '진묘수', 'jinmyosu', 28, 3000, [32, 44], 3000, True, [['jinmyo_horn', 1], ['gold_crown', .1]], boss=True, money=True)
g['MONSTERS'] = M

# ── 가게 ──
g['SHOPS'] = {
 'tavern': {'title': '주막', 'sells': ['herb', 'jumeokbap', 'boritteok', 'rice_cake', 'makgeolli', 'dongdongju']},
 'yakbang': {'title': '약방', 'sells': ['insam', 'ginseng', 'kkuldanji', 'cheongsimhwan', 'baekhwaju', 'haedokcho']},
 'shrine': {'title': '수성당 부적', 'sells': ['return_bell', 'bu_sabi', 'bu_escape', 'bu_tiger', 'bu_turtle', 'bu_wind', 'bu_crow', 'hwanhondan']},
 'temple': {'title': '정림사', 'sells': ['nokcha', 'yeomju', 'haedokcho']},
 'tailor': {'title': '저잣가게', 'sells': ['dolpalmae', 'hwaetbul', 'mikki', 'mulgam', 'bottari', 'jeolpung', 'jade_ring']},
 'smith': {'title': '대장간', 'sells': ['bronze_sword', 'iron_sword', 'ring_sword', 'leather', 'lamellar', 'wood_shield', 'bisu']}}
N = g['NPCS']
SPR = {'jumo': 'npc_jumo', 'smith': 'npc_smith', 'tailor': 'npc_tailor', 'chief': 'npc_chief', 'gate': 'npc_guard', 'gate2': 'npc_guard',
       'shrine': 'npc_shrine', 'storage': 'npc_storage', 'm_warrior': 'npc_warrior', 'm_rogue': 'npc_rogue', 'm_mage': 'npc_mage',
       'm_priest': 'npc_priest', 'v_child': 'npc_child', 'v_farmer': 'npc_farmer', 'v_woman': 'npc_woman', 'v_elder': 'npc_elder',
       'v_merchant': 'npc_merchant', 'v_guard': 'npc_guard', 'herbalist': 'npc_elder', 'ferry': 'npc_farmer', 'diver': 'npc_woman'}
for k in ['g_jumo', 'r_jumo', 'hermit']: N.pop(k, None)
N['herbalist'] = dict(name='약방 의원', lines=['산에서 캔 약초며 바다 건너온 약재며 다 있다네.', '살모사에 물리면 해독초부터 씹게.'], shop='yakbang')
N['shrine']['shop'] = 'shrine'
N['m_priest']['shop'] = 'temple'
N['ferry'] = dict(name='나루 사공', wander=2, lines=['남쪽 갯벌엔 꽃게가 바글바글하다오.', '갯바위 동굴엔 큰 문어가 산다는 얘기가 있지.'])
N['diver'] = dict(name='해녀', wander=2, lines=['갈매기가 은비녀를 물고 가더라니까!', '물때 맞춰 들어가야 갯바위 동굴이 열린다오.'])
N['gate'].update(lines=['다리 건너는 백마강 들판이오. 갈대 늪엔 뱀굴, 동쪽 숲엔 잣나무 굴이 있소.'])
N['v_guard'].update(lines=['북쪽 부소산 뒷산엔 불여우가 나온다오. 왕릉 골짜기는 해골이 지킨다지.'])
for k, s in SPR.items():
    if k in N: N[k]['sprite'] = s
# 퀘스트: 사슴뿔 → 고라니 가죽
for q in g['QUESTS']:
    if q['id'] == 'fox': q['target'] = 'fox_tail'; q['title'] = '여우 꼬리'; q['start'] = '들판 솔밭 언덕 여우가 나루 사람을 문다네. 붉은 여우 꼬리 세 개를 가져오게.\n여우는 먼저 덤벼드니 체력을 잘 살피게.'
    if q['id'] == 'antler':
        q.update(id='gorani', title='고라니 송곳니', target='gorani_fang', n=3, start='이제 어엿한 수련자로군. 약재로 쓸 고라니 송곳니 세 개를 구해 오게.\n고라니는 부소산 뒷산에 있다네.', wait='고라니는 사비성 북쪽 부소산 뒷산에 있다네.')
g['WORLD'] = {
 'sabi': {'name': '사비성', 'kind': 'town', 'lv': '', 'gx': 1, 'gy': 1, 'desc': '백제의 도읍. 사비궁, 장터, 약방, 정림사, 궁남지, 바닷가 수성당'},
 'busosan': {'name': '부소산 뒷산', 'kind': 'field', 'lv': '7~15', 'gx': 1, 'gy': 0, 'desc': '고라니·오소리·삵·늑대. 불여우 바위굴, 곰나루 굴, 옛 왕릉 석실 입구'},
 'baekma': {'name': '백마강 들판', 'kind': 'field', 'lv': '1~8', 'gx': 1, 'gy': 2, 'desc': '토끼·청설모·장끼 → 갈대 늪 두꺼비·독사 → 솔밭 너구리·여우·들개. 잣나무 굴, 뱀굴'},
 'getbeol': {'name': '서해 갯벌', 'kind': 'field', 'lv': '9~18', 'gx': 0, 'gy': 2, 'desc': '갈매기·꽃게·갯가재, 염전과 어촌. 갯바위 동굴'},
 'jat_cave': {'name': '잣나무 굴', 'kind': 'dungeon', 'lv': '3~7', 'gx': 2, 'gy': 2, 'desc': '청설모 굴. 2층에 늙은 청설모'},
 'snake_cave': {'name': '갈대 늪 뱀굴', 'kind': 'dungeon', 'lv': '6~12', 'gx': 2, 'gy': 3, 'desc': '물뱀·살모사. 3층에 흰 구렁이 백사'},
 'fox_cave': {'name': '불여우 바위굴', 'kind': 'dungeon', 'lv': '10~16', 'gx': 2, 'gy': 0, 'desc': '불여우·여우불. 3층에 꼬리 셋 여우'},
 'sea_cave': {'name': '갯바위 동굴', 'kind': 'dungeon', 'lv': '12~18', 'gx': 0, 'gy': 3, 'desc': '갯가재·꽃게·바다뱀·박쥐. 3층에 큰 문어'},
 'bear_cave': {'name': '곰나루 굴', 'kind': 'dungeon', 'lv': '13~20', 'gx': 0, 'gy': 0, 'desc': '새끼곰·늑대·반달곰. 3층에 흑곰'},
 'tomb': {'name': '옛 왕릉 석실', 'kind': 'dungeon', 'lv': '20~30', 'gx': 3, 'gy': 0, 'desc': '해골 병사·해골 궁수·도깨비불. 3층에 진묘수'},
 'ungjin': {'name': '웅진성', 'kind': 'town', 'lv': '', 'gx': 3, 'gy': 1, 'desc': '두 번째 성 — 나중 빌드', 'locked': True},
 'gogunsan': {'name': '고군산 섬', 'kind': 'field', 'lv': '35~45', 'gx': 0, 'gy': 1, 'desc': '해적 소굴 — 나중 빌드', 'locked': True}}
g['WORLD_LINKS'] = [['sabi', 'baekma'], ['sabi', 'busosan'], ['baekma', 'getbeol'], ['baekma', 'jat_cave'], ['baekma', 'snake_cave'],
                    ['busosan', 'fox_cave'], ['busosan', 'bear_cave'], ['busosan', 'tomb'], ['getbeol', 'sea_cave'], ['sabi', 'ungjin'], ['getbeol', 'gogunsan']]
OD = g['OBJ_DEF']
for k, v in {'rock': {'solid': 1}, 'searock': {'solid': 1}, 'boat': {'w': 2}, 'sailboat': {'w': 2}, 'wreck': {'w': 3, 'solid': 1},
             'dock': {'w': 2, 'flat': 1}, 'net': {'w': 2, 'solid': 1}, 'fishrack': {'w': 2, 'solid': 1}, 'saltpile': {'solid': 1},
             'stall': {'w': 2, 'solid': 1}, 'cart': {'w': 2, 'solid': 1}, 'lantern': {'solid': 1}, 'sotdae': {'solid': 1}, 'sign': {'solid': 1},
             'fence': {'w': 2, 'solid': 1}, 'stonewall': {'w': 2, 'solid': 1}, 'castlewall': {'w': 3, 'solid': 1}, 'cave': {'w': 3},
             'lotus': {'flat': 1}, 'pagoda2': {'solid': 1}, 'banner': {'solid': 1}, 'torch': {'solid': 1},
             'fence_h': {'solid': 1}, 'fence_h2': {'solid': 1}, 'fence_v': {'solid': 1}, 'swall_h': {'solid': 1}, 'swall_v': {'solid': 1}, 'ewall_h': {'solid': 1}, 'ewall_v': {'solid': 1}, 'chicken': {'solid': 0}, 'pyeongsang': {'w': 2, 'solid': 1}, 'haystack': {'solid': 1}, 'garden': {'w': 3, 'solid': 0}, 'barn': {'w': 3, 'solid': 1}, 'coop': {'solid': 1}, 'mill': {'w': 2, 'solid': 1}, 'laundry': {'solid': 1}, 'log': {'solid': 1}, 'stump': {'solid': 1}, 'mushroom': {'solid': 0}, 'grass': {'solid': 0},
             'castle4': {'w': 4, 'solid': 1}, 'ytree_c': {'solid': 1}, 'ytree_o': {'solid': 1}, 'pagoda': {'solid': 1},
             'in_counter': {'w': 3, 'solid': 1}, 'in_shelf': {'w': 2, 'solid': 1}, 'in_altar': {'w': 2, 'solid': 1}, 'in_forge': {'w': 2, 'solid': 1}, 'in_mat': {'w': 2}}.items():
    OD[k] = v
json.dump(g, open(p, 'w'), ensure_ascii=False, separators=(',', ':'))
print('data ok', len(I), len(M))
