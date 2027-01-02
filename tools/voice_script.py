"""주민 대사 → 일레븐랩스 v4 대본(voice/lines.json). 말을 고치면 다시 돌릴 것.
감정표: 문단마다 '|' 로 나눔. 'tag' = 문단 첫머리, '@말=tag' = 그 말 바로 앞에 넣음"""
import json, re, hashlib
g = json.load(open('godot/data/game.json'))
VO = {}   # 주민 → 목소리
page = json.loads(re.search(r'\{.*\}', open('voice/cast.json').read(), re.S).group(0))
VO = page
N = {  # 인사말
'jumo': ['cheerful, welcoming', 'friendly'], 'smith': ['proud, gruff'], 'tailor': ['cheerful, persuasive'],
'chief': ['warmly, dignified', 'kindly', 'serious, encouraging'], 'gate': ['matter of fact, firm', 'calm', 'quietly, somber @꼭=warmly'], 'gate2': ['calm, proud'],
'shrine': ['mysterious, softly', 'whispers, reverent'], 'storage': ['friendly, plain', 'casual'],
'm_warrior': ['stern, proud', 'commanding'], 'm_rogue': ['whispers, menacing', 'quietly, amused'], 'm_mage': ['mysterious, slowly', 'wise, calm'], 'm_priest': ['softly, serene', 'gentle'],
'v_child': ['excited, childlike voice', 'scared, childlike voice @우리=dramatically', 'proud, childlike voice @목검도=giggles', 'curious, childlike voice @한=whispers, mischievously'],
'v_farmer': ['content, slowly', 'grumbling @그래도=chuckles', 'wise, joking'],
'v_woman': ['content', 'gossiping, excited @쉿=whispers', 'teasing @고기한테=laughs'],
'v_elder': ['content, elderly voice', 'whispers, ominous', 'boasting, elderly voice @…새끼곰=embarrassed, quietly', 'nostalgic, elderly voice'],
'v_merchant': ['shouting, excited', 'dramatically @그냥=flatly', 'exasperated, playful'],
'v_guard': ['serious, low voice', 'strict @뛰지만=dryly', 'sighs, confiding'], 'herbalist': ['kindly, unhurried', 'warning, serious'],
'ferry': ['hearty, cheerful', 'mysterious, low voice', 'thoughtful, calm'], 'diver': ['indignant, loud', 'matter of fact', 'thoughtful, softly'],
'v_girl': ['serious, childlike voice', 'dreamy, childlike voice @아,=giggles', 'curious, childlike voice'],
'u_lord': ['dignified, warm', 'proud, thoughtful'], 'u_guard': ['strict @말이=dryly', 'relieved, friendly'], 'u_jumo': ['excited, welcoming', 'proud, playful'],
'u_smith': ['boasting @솜씨는=short pause, smug', 'gruff, firm'], 'u_herb': ['scholarly, calm', 'caring'], 'u_storage': ['friendly @비결은=whispers, mischievously'],
'u_priest': ['serene, slowly', 'softly, reverent'], 'u_shrine': ['softly, storytelling', 'gentle, soothing'], 'u_granny': ['scolding, affectionate, loud', 'proud @아직=snorts'],
'u_hunter': ['raspy, low voice', 'whispers, serious @인사를=deadpan'], 'g_hermit': ['calm, elderly voice', 'grave, slowly'], 'g_ferry': ['relaxed, chuckles', 'calm, wise'],
'y_chief': ['proud, warmly, elderly voice', 'calm, kindly, elderly voice'], 'y_smith': ['cheerful, confident', 'bright, proud'], 'y_storage': ['bewildered, sighs', 'friendly'],
'y_kid': ['proud, childlike voice @부들부들=giggles', 'excited, childlike voice'], 'y_granny': ['warm, loud, elderly voice', 'chuckles, elderly voice'], 'y_herder': ['counting, fondly @아이고=alarmed', 'proud, relaxed'], 'y_shrine': ['softly, mysterious', 'gentle, soothing'],
'i_chief': ['weary, wistful, elderly voice'], 'i_boat': ['friendly, plain'], 'i_girl': ['curious, childlike voice', 'cheerful, childlike voice'], 'diver2': ['playful, challenging', 'warmly']}
Q = {  # 의뢰: 부탁 / 하는 중 / 마침
'rabbit': ('encouraging, warmly|instructive', 'calm', 'delighted, proud @다치면=kindly'),
'nabi': ('worried, childlike voice|sad, childlike voice @찾아=pleading', 'hopeful, childlike voice', 'overjoyed, childlike voice @또=giggles|grateful, childlike voice'),
'squirrel': ('concerned', 'calm', 'pleased|warning, serious'),
'lunch': ('flustered, out of breath|kindly', 'friendly', 'delighted, elderly voice|laughs softly @자,=trembling voice, warmly'),
'pancake': ('flustered|coaxing, cheerful', 'friendly', 'delighted @자,=proudly|chuckles'),
'chicks': ('panicked|worried, pleading', 'hushed', 'counting, relieved @다=overjoyed|warmly'),
'muwu': ('angry, frustrated|determined', 'plain', 'laughs, delighted|warmly, nostalgic'),
'fang': ('mysterious, intrigued|warning', 'calm', 'impressed @아니=alarmed|relieved, warm'),
'fox': ('serious|grave, warning @약초는=concerned', 'calm', 'impressed, proud|encouraging'),
'dogs': ('anxious|pleading @방울=cautiously', 'worried', 'relieved, happy|laughs, delighted'),
'gorani': ('businesslike|amused, warning', 'calm', 'grateful @이제=proud, warmly'),
'pinecone': ('whispers, excited, childlike voice|excited, childlike voice', 'whispers, childlike voice', 'shouting, amazed, childlike voice|softly, sincere, childlike voice'),
'track': ('low voice, uneasy|serious', 'cautiously', 'puzzled, tense|grave'),
'claw': ('proud, gruff|sheepish', 'gruff', 'happy @…쇠돌아=calling out, proud @날이=laughs|proud, warmly'),
'pin': ('furious, loud|determined', 'annoyed', 'gasps, excited @…찾았다=shouting, overjoyed|tearful, grateful'),
'stew': ('excited, hungry|cheerful', 'friendly', 'delighted @저기=laughs|warmly'),
'baeksa': ('mysterious, sorrowful|softly, pleading', 'softly', 'relieved, dreamy|gentle'),
'boarq': ('alarmed, loud|warning, serious', 'serious', 'relieved, excited|embarrassed, quietly'),
'sekkori': ('nostalgic, elderly voice|sad, pleading, elderly voice', 'somber, elderly voice', 'surprised, elderly voice|laughs softly @그날=tearful, trembling voice'),
'wolfq': ('uneasy, low voice|hopeful', 'cautioning', 'relieved @우리=amused|sincere, solemn'),
'cargo': ('wailing, desperate|pleading', 'anxious', 'overjoyed|suspicious, whispers'),
'snakesea': ('exasperated, loud|firm', 'matter of fact', 'thrilled|curious, low voice'),
'muneo': ('furious, booming|vengeful', 'gruff', 'laughs harder, booming|cheerful'),
'lights': ('mysterious, slowly|solemn', 'calm', 'relieved, wistful|awed, softly'),
'heukgom': ('outraged|certain', 'gruff', 'astonished|embarrassed, hopeful'),
'soul': ('sorrowful, softly|pleading, gentle', 'calm', 'peaceful, slowly|serene, warmly'),
'haegol': ('solemn, low voice|commanding, respectful', 'stern', 'moved, quietly|proud, firm'),
'burner': ('shocked, urgent|grave, pleading', 'serious', 'tense, realizing @도굴꾼=angry|worried'),
'letter': ('serious, trusting|warmly', 'calm', 'welcoming, warm|troubled, grave'),
'leopard': ('mocking, raspy|challenging', 'raspy, low voice', 'impressed, laughs|proud, warmly'),
'ricecake': ('furious, shouting|determined', 'annoyed', 'delighted @옜다=affectionate|boasting'),
'robbers': ('grave|commanding', 'warning', 'excited, pleased|serious, low voice'),
'hammer': ('determined|solemn, concerned', 'serious', 'amazed @그런데=confused|shocked @이런=sighs'),
'jinmyo': ('worried|earnest', 'calm', 'relieved|determined'),
'sangun': ('awed, elderly voice|sorrowful, elderly voice', 'cautioning, elderly voice', 'moved, elderly voice|softly, reverent'),
'oldsea': ('proud, grateful @이제=determined|amused', 'calm', 'laughs harder, booming|concerned'),
'crabs': ('exasperated, loud|coaxing', 'matter of fact', 'overjoyed, laughs|cheerful'),
'kite': ('crying, childlike voice|hopeful, pleading, childlike voice', 'hopeful, childlike voice', 'overjoyed, childlike voice|determined, sweet, childlike voice'),
'pirates': ('weary, sorrowful, elderly voice|pleading, trembling voice', 'weary, elderly voice', 'moved, warmly, elderly voice|whispers, tearful @석=trembling voice'),
'arrows': ('outraged, loud|mischievously', 'cautioning', 'laughs, delighted|refreshed, happy'),
'loot': ('tearful|pleading', 'anxious', 'gasps, overjoyed|laughs, tearful'),
'seal': ('frustrated|scheming, mischievously', 'plain', 'laughs harder|determined, solemn'),
'shark': ('grave, elderly voice|solemn, pleading, elderly voice', 'anxious, elderly voice', 'overjoyed, trembling voice|awed @어서=warmly'),
'home': ('grateful, warmly, elderly voice|peaceful, elderly voice', None, 'awed, trembling voice|deeply moved, slowly'),
'rust': ('shocked, loud|urgent, puzzled', 'serious', 'startled, loud|low voice, grave'),
'gaya': ('thoughtful, slowly|serious, trusting', 'calm', 'welcoming, surprised, elderly voice @…그래=sighs|troubled, low voice, elderly voice'),
'bellows': ('cheerful, bright|pleading, playful @진짜=laughs', 'friendly', 'delighted|low voice, serious'),
'lynx': ('indignant, worried|pleading', 'cautioning', 'relieved, grateful|proud, warmly'),
'club': ('whispers, excited, childlike voice|excited, childlike voice', 'confident, childlike voice', 'shouting, excited, childlike voice @…은=less sure @…떡이라도=embarrassed, quietly|sighs, cheerful, childlike voice'),
'diary': ('storytelling, slowly, elderly voice|pleading, gentle, elderly voice', 'calm, elderly voice', 'reading aloud, slowly, elderly voice @아이가 웃었다=warmly|sorrowful, softly, elderly voice'),
'armor': ('sad, sympathetic|determined', 'serious', 'moved, happy|proud, warmly @꼭=worried'),
'bulga': ('excited, triumphant|pleading, softly', 'worried, urgent', 'gasps, amazed @이리=tenderly|happy, warmly'),
'name': ('amused, warmly, elderly voice|gentle, elderly voice', 'chuckles, elderly voice', 'amazed, childlike voice|joyful, childlike voice @나비랑=playfully strict, childlike voice'),
'feast': ('excited, childlike voice|impatient, childlike voice', 'excited, childlike voice', 'shouting, joyful @꿩알=proudly|warmly, moved')}
def tag(text, t):
    P = text.split('\n'); T = t.split('|'); assert len(P) == len(T) or len(T) == 1, (text, t); out = []
    for i, p in enumerate(P):
        x = T[min(i, len(T) - 1)] if i < len(T) else ''; a = x.split(' @')
        for m in a[1:]:
            w, z = m.split('=', 1); assert w in p, (w, p); k = p.rindex(w) if w in ('한', '다', '우리') else p.index(w)
            p = p[:k] + ''.join(f'[{q.strip()}] ' for q in z.split(',')) + p[k:]
        out.append(''.join(f'[{q.strip()}] ' for q in a[0].split(',') if q.strip()) + p)
    return ' '.join(out).replace('(5레벨)', '').replace('…', '...').replace("'", '')
L = []
def add(k, who, text, t):
    s = tag(text, t); v = VO[who]; L.append(dict(id=k, who=who, voice=v, text=s, h=hashlib.md5((v + s).encode()).hexdigest()[:8]))
for n, T in N.items():
    X = g['NPCS'][n]['lines']; assert len(X) == len(T), n
    for i, (x, t) in enumerate(zip(X, T)): add(f'n_{n}_{i}', n, x, t)
for q in g['QUESTS']:
    s, w, d = Q[q['id']]; a = q['giver']; b = q.get('to') or a
    add(f"q_{q['id']}_s", a, q['start'], s)
    if w: add(f"q_{q['id']}_w", a, q['wait'], w)
    add(f"q_{q['id']}_d", b, q['done'], d)
json.dump(L, open('voice/lines.json', 'w'), ensure_ascii=False, indent=0)
print(len(L), '줄', sum(len(x['text']) for x in L), '자', '주민', len({x['who'] for x in L}))
