"""대화창 밖의 말(장면 해설·장면 외침·마을 혼잣말·반응·동료·문 두드리기) 목소리 대본.
→ voice/extra.json [{id, voice, node, text}] 과 godot/data/voice_map.json {"누구|글": 이름}
한 사람 것을 [long pause] 로 이어 한 번에 뽑고 낱말 시간으로 자름(tools/voice_cut.py)"""
import json, re, hashlib
C = json.load(open('voice/cast.json')); S = json.load(open('godot/data/story.json')); M = open('godot/scripts/main.gd').read(); SC = open('godot/scripts/scene.gd').read()
C.update(scene='C8g5GHAteN580D3rLdGy', mate_m='HrAPO433QYkPmU4F4CHw', mate_f='XfOUWwmaVeeoarsTYigF', door_m='0xEJYXVou2W5jRgIkZkM', door_f='llmBqpAoDAQwOYgDJuta', door_c=C['i_girl'])
OUT = []; MAP = {}
def add(who, text, tag, node=None, key=None, read=None):
    k = f'{key or who}|{text}'
    if k in MAP: return
    i = 'x_' + who + '_' + hashlib.md5(k.encode()).hexdigest()[:6]; MAP[k] = i
    t = (read or text).replace('…', '...').replace('~', '').replace('—', '').replace('♪', '').replace("'", '').replace('....', '...')
    OUT.append(dict(id=i, who=who, voice=C[who], node=node or who, text=''.join(f'[{x.strip()}] ' for x in tag.split(',')) + t.strip()))
# 1) 장면 해설
MOOD = {'tiger': ['somber, slowly', 'softly, tense', 'warmly, wistful'], 'found': ['suspenseful', 'awed, reverent', 'reflective', 'warmly'],
        'bulga': ['suspenseful, low voice', 'softly, tender', 'awed, softly', 'quietly, warmly', 'warmly, nostalgic, slowly'], 'home': ['calm, storytelling', 'awed, softly', 'wistful', 'moved, slowly'], 'feast': ['warmly, storytelling', 'cheerful, storytelling', 'softly, warmly', 'amused, warmly', 'nostalgic, softly', 'deeply moved, slowly']}
for n, T in MOOD.items():
    L = re.findall(r'await line\("([^"]+)"\)', SC.split(f'func _{n}(')[1].split('\nfunc ')[0]); assert len(L) == len(T), (n, len(L))
    for x, t in zip(L, T): add('scene', x, t, 'scene_' + ('found' if n == 'tiger' else n))
# 2) 장면 속 외침
for w, x, t in [('chief', '오오…!', 'awed, trembling voice'), ('v_guard', '봉황이 돌아왔소!', 'shouting, joyful'), ('v_girl', '예쁘다…', 'awed, childlike voice'), ('smith', '고맙소, 참말 고맙소!', 'moved'), ('v_farmer', '봉황이 돌아왔구먼!', 'overjoyed'),
  ('v_guard', '사비성 만세!', 'shouting, joyful'), ('v_elder', '만세!', 'joyful, elderly voice'), ('v_girl', '만세, 만세!', 'shouting, childlike voice'), ('v_child', '우와아!', 'shouting, childlike voice'), ('jumo', '나그네 만세!', 'shouting, joyful'),
  ('jumo', '자, 꿩알 부침 나갑니다!', 'shouting, cheerful'), ('smith', '우리 쇠돌이가 벼린 칼이오!', 'boasting, loud'), ('u_granny', '웅진 떡이 더 쫄깃하다니까!', 'boasting, loud'), ('u_hunter', '산군도 오늘은 푹 자겠지.', 'warmly, raspy'), ('i_girl', '뿌우우— 약속했잖아요!', 'overjoyed, childlike voice'), ('v_girl', '나비야, 생선은 하나만!', 'laughs, childlike voice'),
  ('chief', '고맙네!', 'moved'), ('u_lord', '고맙소!', 'warm'), ('jumo', '고맙수!', 'cheerful'), ('g_hermit', '고맙네!', 'warmly, elderly voice'), ('i_chief', '고맙소!', 'moved, elderly voice'), ('v_girl', '고마워요!', 'happy, childlike voice'), ('v_child', '고마워요!', 'shouting, childlike voice')]:
    assert x in SC, x; add(w, x, t)
# 3) 마을 혼잣말
CH = {'chief': 'calm|annoyed, muttering|kindly', 'v_guard': 'yawns, bored|grumbling|suspicious|excited', 'v_child': 'shouting, playful, childlike voice|proud, childlike voice|excited, childlike voice|determined, childlike voice',
 'v_girl': 'calling out, childlike voice|sweet, childlike voice|dreamy, childlike voice|counting, childlike voice', 'v_woman': 'content|envious, muttering|groaning|humming, cheerful', 'v_elder': 'laughs softly, elderly voice|boasting, elderly voice|wistful, elderly voice|groaning, elderly voice',
 'v_merchant': 'shouting, excited|cheerful, loud|persuasive|shouting|cheerful', 'v_farmer': 'proud|calling out, warmly|content', 'ferry': 'content|singing, hearty|thoughtful', 'diver': 'exhales, triumphant|delighted|thoughtful, softly', 'gate': 'calm|muttering',
 'jumo': 'welcoming, cheerful|delighted', 'smith': 'gruff, loud|proud, gruff', 'tailor': 'persuasive, cheerful|proud', 'herbalist': 'wise, amused|puzzled, muttering', 'storage': 'counting, confused', 'shrine': 'serene, softly|mysterious, softly',
 'm_warrior': 'shouting, stern|shouting, commanding', 'm_mage': 'mysterious, muttering', 'm_rogue': 'whispers|whispers, amused', 'm_priest': 'chanting softly|gentle, amused'}
CH.update(y_smith='calling out, rhythmic @|encouraging', y_kid='excited, playful, childlike voice|scared, childlike voice', y_granny='calling out, loud, elderly voice', y_herder='calling out, fondly', y_chief='thoughtful, elderly voice', y_storage='sighs, muttering',
 u_lord='thoughtful', u_guard='shouting, scared', u_granny='calling out, loud, elderly voice', u_hunter='low voice, raspy', g_hermit='amused, elderly voice', g_ferry='singing, relaxed', i_girl='calling out, childlike voice', i_boat='calling out, loud', diver2='exhales, proud', board1='shouting, loud', board2='shouting, loud')
CH['y_smith'] = CH['y_smith'].replace(' @', '')
assert set(CH) == set(S['chat']), set(S['chat']) ^ set(CH)
for n, T in CH.items():
    T = T.split('|'); assert len(T) == len(S['chat'][n]), n
    for x, t in zip(S['chat'][n], T): add(n, x, t, read={'후우— 숨 참기 삼백!': '후우... 숨 참기 삼백!', '후우— 숨 참기 사백!': '후우... 숨 참기 사백!'}.get(x))
# 4) 반응: 사람마다 어울리는 한마디씩 (story.json mine)
KID, LADY, MAN, OLD, CALM = ['v_child', 'v_girl', 'i_girl', 'y_kid'], ['jumo', 'v_woman', 'diver', 'diver2', 'u_jumo', 'u_granny', 'tailor', 'y_granny', 'y_smith'], ['smith', 'gate', 'gate2', 'storage', 'm_warrior', 'v_merchant', 'v_guard', 'ferry', 'u_guard', 'u_smith', 'u_storage', 'g_ferry', 'i_boat', 'board1', 'board2', 'u_hunter', 'm_rogue', 'y_herder', 'y_storage', 'board3'], ['chief', 'v_elder', 'v_farmer', 'herbalist', 'u_herb', 'g_hermit', 'i_chief', 'm_mage', 'u_lord', 'y_chief'], ['shrine', 'u_shrine', 'm_priest', 'u_priest', 'y_shrine']
RE = {'KID': dict(ghost=('엄마야!', 'screaming, scared'), hurt=('피가 나요! 약초 드세요!', 'worried'), feast=('고마워요!', 'happy'), cheer=('우와, 대단해요!', 'amazed, shouting')),
 'LADY': dict(ghost=('엄마야!', 'gasps, startled'), hurt=('피가 나요! 약초 드세요!', 'worried'), feast=('잔치다, 잔치!', 'joyful, shouting'), cheer=('우와, 대단해요!', 'delighted')),
 'MAN': dict(ghost=('으악, 혼령이다!', 'shouting, scared'), hurt=('어디 다쳤소?', 'concerned'), feast=('오늘은 실컷 먹읍시다!', 'cheerful, hearty'), cheer=('축하하오!', 'cheerful, hearty')),
 'OLD': dict(ghost=('히익! 발이 없어!', 'gasps, terrified'), hurt=('좀 쉬었다 가시오.', 'concerned, kindly'), feast=('우리 마을의 영웅님!', 'proud, warmly'), cheer=('축하하오!', 'warmly, pleased')),
 'CALM': dict(hurt=('좀 쉬었다 가시오.', 'gentle, concerned'), feast=('우리 마을의 영웅님!', 'gentle, warmly'), cheer=('축하하오!', 'gentle, warmly'))}
mine = {}
for g, W in dict(KID=KID, LADY=LADY, MAN=MAN, OLD=OLD, CALM=CALM).items():
    for w in W:
        for k, (x, t) in RE[g].items(): mine.setdefault(w, {})[k] = x; add(w, x, t + (', childlike voice' if g == 'KID' else ''))
assert set(mine) == {k for k in C if k not in ('scene', 'mate_m', 'mate_f', 'door_m', 'door_f', 'door_c')}, set(C) ^ set(mine)
S['mine'] = mine; json.dump(S, open('godot/data/story.json', 'w'), ensure_ascii=False, indent=1)
for b in ('board1', 'board2', 'board3'): add(b, json.load(open('godot/data/game.json'))['NPCS'][b]['lines'][0], 'matter of fact, gruff')
# 5) 같이 사냥하는 사람(남·여)
MT = {'chat': 'calling out, cheerful|calling out|friendly|frustrated|asking|tired|hopeful|determined, excited|calling out|sighs, tired', 'kill': 'triumphant|exhales, relieved|effort|delighted|disappointed',
 'drop': 'excited|envious|amazed|excited, curious', 'gold': 'shouting, excited|amazed', 'tip': 'friendly, excited|friendly|cautioning, friendly|friendly, casual|cautioning|cautioning|friendly, amused', 'bless': 'kindly, encouraging|concerned, gentle'}
for k, T in MT.items():
    T = T.split('|'); assert len(T) == len(S['mates'][k]), (k, len(S['mates'][k]))
    for x, t in zip(S['mates'][k], T):
        for w in ('mate_m', 'mate_f'): add(w, x, t, w + ('_tip' if k in ('tip', 'bless') else ''), read=x.replace('렙업', '레벨 업'))
# 6) 문 두드리기
D = {'house': 'm:surprised, friendly|f:busy, cheerful|m:amused|f:whispers|c:calling out, childlike voice|m:friendly|m:shouting, embarrassed|m:regretful', 'fisher': 'f:friendly|f:cheerful|m:busy, gruff|m:laughs|m:cautioning, warmly', 'gift': 'f:warmly|f:cheerful|m:generous, proud|m:warmly'}
blk = M.split('const KNOCK := ')[1].split('var scene')[0]
K = {'house': re.findall(r'"([^"]+)"', blk.split('"house": [')[1].split(']')[0]), 'fisher': re.findall(r'"([^"]+)"', blk.split('"fisher": [')[1].split(']')[0]), 'gift': re.findall(r', \d+, "([^"]+)"', blk)}
for k, T in D.items():
    T = T.split('|'); assert len(T) == len(K[k]), k
    for x, t in zip(K[k], T): w, t = t.split(':'); add('door_' + w, x, t, key='knock')
json.dump(OUT, open('voice/extra.json', 'w'), ensure_ascii=False, indent=0); json.dump(MAP, open('godot/data/voice_map.json', 'w'), ensure_ascii=False)
N = {}
for o in OUT: N.setdefault(o['node'], []).append(o)
P = [dict(node=n, voice=L[0]['voice'], prompt=' [long pause] '.join(o['text'] for o in L)) for n, L in N.items()]
json.dump(P, open('/tmp/prompts.json', 'w'), ensure_ascii=False)
print(len(OUT), '줄', len(P), '묶음', sum(len(p['prompt']) for p in P), '자', max(len(p['prompt']) for p in P))
