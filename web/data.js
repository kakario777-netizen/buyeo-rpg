// 부여전기 — 게임 데이터 (전체 뼈대)
// 바람의나라 시스템 구조를 고구려·부여 고대풍 이름으로 새로 만든 것

const GAME_TITLE = '부여전기';

// ───────── 직업 (5레벨에 선택 — 다음 빌드) ─────────
const JOBS = {
  peasant: { name: '평민', desc: '모든 이가 평민으로 시작합니다. 5레벨이 되면 국내 성읍의 수련처에서 길을 정합니다.' },
  warrior: { name: '무사', hall: '무사청', color: '#c0392b', desc: '튼튼한 체력과 강한 근접 공격. 앞에서 버티는 길.',
    skills: ['베어가르기', '방패막기', '기합', '돌진', '대지 가르기'] },
  rogue:   { name: '자객', hall: '자객단', color: '#6c5ce7', desc: '빠른 손과 은신. 급소를 노려 큰 피해를 줍니다.',
    skills: ['급소찌르기', '은신', '비수던지기', '그림자 걸음', '독 묻히기'] },
  mage:    { name: '술사', hall: '술사당', color: '#e67e22', desc: '불·물·바람을 부리는 공격 술법.',
    skills: ['불씨', '얼음송곳', '바람칼', '화염 소용돌이', '천둥 부르기'] },
  priest:  { name: '도사', hall: '도사원', color: '#27ae60', desc: '치유와 보호의 술법. 혼령을 되살립니다.',
    skills: ['기운 북돋기', '치유', '보호막', '혼 부르기(부활)', '정화'] },
};

// ───────── 아이템 ─────────
// type: weapon/helm/armor/shield/boots/acc/use/etc
const ITEMS = {
  wood_sword:  { name: '나무칼',     type: 'weapon', icon: '🗡️', atk: [2, 4], desc: '처음 받는 연습용 칼.' },
  bronze_sword:{ name: '청동검',     type: 'weapon', icon: '⚔️', atk: [5, 9], lv: 3, price: 300 },
  iron_sword:  { name: '철검',       type: 'weapon', icon: '⚔️', atk: [9, 15], lv: 7, price: 1200 },
  ring_sword:  { name: '환두대도',   type: 'weapon', icon: '⚔️', atk: [14, 22], lv: 12, price: 4000 },
  hemp_cloth:  { name: '삼베옷',     type: 'armor',  icon: '👘', def: 0, desc: '평민의 옷.' },
  leather:     { name: '가죽갑옷',   type: 'armor',  icon: '🦺', def: 2, lv: 3, price: 250 },
  lamellar:    { name: '찰갑',       type: 'armor',  icon: '🛡️', def: 5, lv: 8, price: 1500 },
  jeolpung:    { name: '절풍',       type: 'helm',   icon: '🎩', def: 1, lv: 2, price: 120, desc: '깃을 꽂은 고깔모자.' },
  wood_shield: { name: '나무방패',   type: 'shield', icon: '🛡️', def: 1, lv: 2, price: 100 },
  straw_shoes: { name: '짚신',       type: 'boots',  icon: '👟', def: 0, desc: '가볍다.' },
  jade_ring:   { name: '곡옥 목걸이', type: 'acc',   icon: '📿', def: 0, lv: 5, price: 800 },
  acorn:       { name: '도토리',     type: 'use', icon: '🌰', heal: 20, sell: 2, desc: '체력을 조금 채운다.' },
  herb:        { name: '약초',       type: 'use', icon: '🌿', heal: 60, price: 15, sell: 5 },
  ginseng:     { name: '산삼',       type: 'use', icon: '🥕', heal: 250, price: 80, sell: 25 },
  rice_cake:   { name: '떡',         type: 'use', icon: '🍡', mana: 40, price: 20, sell: 6, desc: '마력을 채운다.' },
  return_bell: { name: '귀환 방울',  type: 'use', icon: '🔔', price: 30, sell: 10, desc: '부여 성읍으로 돌아간다.' },
  rabbit_meat: { name: '토끼고기',   type: 'etc', icon: '🍖', sell: 5 },
  fox_fur:     { name: '여우가죽',   type: 'etc', icon: '🦊', sell: 20 },
  antler:      { name: '사슴뿔',     type: 'etc', icon: '🦌', sell: 40 },
  boar_tusk:   { name: '멧돼지 어금니', type: 'etc', icon: '🦷', sell: 300 },
};

// ───────── 몬스터 (지금은 돌아다니기만 — 전투는 다음 빌드) ─────────
const MONSTERS = {
  rabbit:   { name: '토끼',     sprite: 'rabbit',   lv: 1,  hp: 20,  atk: [1, 3],   exp: 6,   aggressive: false, drops: ['rabbit_meat'] },
  squirrel: { name: '다람쥐',   sprite: 'squirrel', lv: 2,  hp: 30,  atk: [2, 4],   exp: 10,  aggressive: false, drops: ['acorn'] },
  fox:      { name: '여우',     sprite: 'fox',      lv: 5,  hp: 70,  atk: [5, 9],   exp: 30,  aggressive: true,  drops: ['fox_fur'] },
  deer:     { name: '사슴',     sprite: 'deer',     lv: 7,  hp: 120, atk: [7, 12],  exp: 55,  aggressive: false, drops: ['antler'] },
  wild_dog: { name: '들개',     sprite: 'dog',      lv: 4,  hp: 55,  atk: [4, 7],   exp: 22,  aggressive: true,  drops: [] },
  rat:      { name: '들쥐',     sprite: 'rat',      lv: 1,  hp: 16,  atk: [1, 2],   exp: 4,   aggressive: false, drops: [] },
  snake:    { name: '독사',     sprite: 'snake',    lv: 4,  hp: 45,  atk: [4, 7],   exp: 18,  aggressive: true,  drops: [] },
  wolf:     { name: '늑대',     sprite: 'wolf',     lv: 8,  hp: 140, atk: [9, 14],  exp: 70,  aggressive: true,  drops: [] },
  bear:     { name: '반달곰',   sprite: 'bear',     lv: 15, hp: 700, atk: [18, 28], exp: 600, aggressive: true,  drops: [], boss: true },
  boar:     { name: '큰 멧돼지', sprite: 'boar',    lv: 12, hp: 400, atk: [14, 22], exp: 300, aggressive: true,  drops: ['boar_tusk'], boss: true },
};

// ───────── NPC ─────────
// look: 캐릭터 그림 색/모자
const NPCS = {
  jumo:    { name: '주모',     look: { cloth: '#b5523b', cloth2: '#f2d39b', pants: '#6b4a3a', hair: '#2a1c14', hat: 'bun' },
    lines: ['어서 오시구려. 약초랑 떡, 귀환 방울 다 있소.', '사냥하고 얻은 고기나 가죽은 내가 사 주리다.'], shop: 'tavern' },
  smith:   { name: '대장장이', look: { cloth: '#5a4a3a', cloth2: '#3a2a1a', pants: '#3b3b3b', skin: '#c98d5e', hair: '#1a1a1a', hat: 'band', apron: true },
    lines: ['칼이든 갑옷이든 쇠로 된 건 다 내 손을 거치지.', '레벨이 모자라면 좋은 물건도 못 쓰는 법이오.'], shop: 'smith' },
  tailor:  { name: '옷감 장수', look: { cloth: '#3f7f9e', cloth2: '#e8e0c8', pants: '#5a5a7a', hair: '#2a1c14', hat: 'bun' },
    lines: ['절풍 하나 쓰면 제법 부여 사람 같아 보일 게요.'], shop: 'tailor' },
  chief:   { name: '촌장',     look: { cloth: '#7a5ea8', cloth2: '#e8d8a0', pants: '#4a3a6a', hair: '#ddd', beard: true, hat: 'jeolpung' },
    lines: ['부여 성읍에 온 것을 환영하네.', '북문 밖 솔숲에서 토끼와 다람쥐부터 잡아 보게.', '다섯 해 수련을 쌓으면(5레벨) 동쪽 국내 성읍에서 네 갈래 길 중 하나를 택하게 될 걸세.'] },
  gate:    { name: '문지기',   look: { cloth: '#8a3a2a', cloth2: '#c9a44a', pants: '#3a2a2a', hair: '#1a1a1a', hat: 'helmet', spear: true },
    lines: ['북문 밖은 솔숲 사냥터요. 개울 건너는 여우가 덤비니 조심하시오.'] },
  gate2:   { name: '문지기',   look: { cloth: '#8a3a2a', cloth2: '#c9a44a', pants: '#3a2a2a', hair: '#1a1a1a', hat: 'helmet', spear: true },
    lines: ['동문 밖 길을 따라가면 국내 성읍이 나오오. 들개 떼를 조심하시오.'] },
  shrine:  { name: '성황당 무녀', look: { cloth: '#f0f0f0', cloth2: '#c0392b', pants: '#e0e0e0', hair: '#111', hat: 'bun' },
    lines: ['쓰러지면 혼령이 되어 이곳으로 돌아온다오.', '도사의 술법이나 내 기도로 다시 몸을 얻을 수 있지.'] },
  storage: { name: '창고지기', look: { cloth: '#6a6a4a', cloth2: '#d0c090', pants: '#4a4a3a', hair: '#555', beard: true, hat: 'topknot' },
    lines: ['맡길 물건이 있으면 말하시오. (창고는 다음 빌드에서 열려요)'] },
  // 국내 성읍 — 직업 수련처
  m_warrior: { name: '무사청 사범', look: { cloth: '#c0392b', cloth2: '#222', pants: '#3a1a1a', hair: '#111', hat: 'helmet', spear: true },
    lines: ['힘으로 지키는 길, 무사의 길이다. 5레벨이 되면 다시 오게.'], job: 'warrior' },
  m_rogue:   { name: '자객단 두목', look: { cloth: '#3a3550', cloth2: '#6c5ce7', pants: '#222', hair: '#111', hat: 'mask' },
    lines: ['…그림자처럼 움직일 각오가 됐나. 5레벨에 다시 찾아와.'], job: 'rogue' },
  m_mage:    { name: '술사당 큰술사', look: { cloth: '#e67e22', cloth2: '#7a2a0a', pants: '#5a2a0a', hair: '#888', beard: true, hat: 'jeolpung' },
    lines: ['불과 바람은 다루는 자를 시험하지. 5레벨이 되거든 오게.'], job: 'mage' },
  m_priest:  { name: '도사원 큰도사', look: { cloth: '#ecf0e0', cloth2: '#27ae60', pants: '#c8d0b8', hair: '#eee', beard: true, hat: 'topknot' },
    lines: ['살리는 술법을 배우려는가. 5레벨에 다시 보세.'], job: 'priest' },
  g_jumo:    { name: '국내 주막 주인', look: { cloth: '#9a6a2a', cloth2: '#f2d39b', pants: '#5a3a2a', hair: '#2a1c14', hat: 'topknot' },
    lines: ['국내 성읍에 잘 왔소. 먼 길 오느라 고생했구려.'], shop: 'tavern' },
  // 마을 사람 (돌아다님)
  v_child:   { name: '아이', wander: 3, look: { cloth: '#e8a040', cloth2: '#c0392b', pants: '#e8e0d0', hair: '#2a1c14', hat: 'topknot' },
    lines: ['북문 밖 토끼는 겁이 많아서 먼저 안 덤벼요!', '여우는 조심해요. 먼저 달려들어요.'] },
  v_farmer:  { name: '농부', wander: 2, look: { cloth: '#9a8a6a', cloth2: '#6a5a3a', pants: '#c8c0a8', skin: '#d8a070', hair: '#2a1c14', hat: 'band' },
    lines: ['올해 밭은 잘 될 것 같구먼.', '허수아비가 있어도 다람쥐 녀석들이 도토리를 다 물어 가.'] },
  v_woman:   { name: '빨래하는 아낙', wander: 2, look: { cloth: '#e8e0d0', cloth2: '#3f7f9e', pants: '#d0c8b8', hair: '#1a1410', hat: 'bun' },
    lines: ['오늘은 볕이 좋아 빨래가 잘 마르겠네.'] },
  v_elder:   { name: '노인', wander: 2, look: { cloth: '#d8d0c0', cloth2: '#8a7a5a', pants: '#c8c0b0', hair: '#ddd', beard: true, hat: 'topknot' },
    lines: ['정자에 앉아 연못 보는 게 낙이지.', '옛 무덤 동굴엔 젊은이들도 함부로 들어가지 않는다네.'] },
  v_merchant:{ name: '장꾼', wander: 3, look: { cloth: '#6a8a4a', cloth2: '#e8d8a0', pants: '#8a7a5a', hair: '#2a1c14', hat: 'band' },
    lines: ['장터 구경하고 가시오! 좌판마다 물건이 다르다오.'] },
  r_jumo:    { name: '길가 주막 주인', look: { cloth: '#8a5a3a', cloth2: '#f2d39b', pants: '#5a3a2a', hair: '#2a1c14', hat: 'bun' },
    lines: ['쉬어 가시오. 국내 성읍까지는 아직 한참이라오.'], shop: 'tavern' },
  hermit:    { name: '산지기', look: { cloth: '#5a6a3a', cloth2: '#c9a44a', pants: '#4a4a3a', hair: '#888', beard: true, hat: 'topknot' },
    lines: ['골짜기 안쪽엔 반달곰이 산다네. 늑대 고개를 넘을 땐 무리 지어 다니게.', '저 흉가엔 밤마다 불이 켜진다는 소문이 있지.'] },
  v_guard:   { name: '순라군', wander: 3, look: { cloth: '#2a4a7a', cloth2: '#c9a44a', pants: '#2a2a3a', hair: '#1a1a1a', hat: 'helmet', spear: true },
    lines: ['왕궁 문은 함부로 열리지 않소.'] },
};

const SHOPS = {
  tavern: { title: '주막', sells: ['herb', 'ginseng', 'rice_cake', 'return_bell'] },
  smith:  { title: '대장간', sells: ['bronze_sword', 'iron_sword', 'ring_sword', 'leather', 'lamellar', 'wood_shield'] },
  tailor: { title: '옷감 가게', sells: ['jeolpung', 'jade_ring'] },
};

// ───────── 세계 구조 (지도 화면에 쓰임) ─────────
// 맵 자체는 game.js의 만들기 함수가 생성
const WORLD = {
  buyeo:    { name: '부여성',   kind: 'town',  lv: '',      gx: 1, gy: 1, desc: '처음 시작하는 성. 사방 성문과 성벽, 가운데 왕궁, 남서 장거리, 남동 주택가, 좌·우 성황당' },
  solsup:   { name: '북쪽 솔숲',   kind: 'field', lv: '1~10',  gx: 1, gy: 0, desc: '토끼·다람쥐 → 개울 건너 여우·사슴 → 절벽 위 큰 멧돼지' },
  namfield: { name: '남쪽 들판',   kind: 'field', lv: '1~6',   gx: 1, gy: 2, desc: '들쥐·토끼가 사는 들판과 독사가 나오는 늪, 작은 마을' },
  westhill: { name: '서쪽 산길',   kind: 'field', lv: '5~15',  gx: 0, gy: 1, desc: '다람쥐 숲 → 늑대 고개 → 반달곰 골짜기, 폭포와 흉가' },
  eastroad: { name: '국내 가는 길', kind: 'field', lv: '4~8',  gx: 2, gy: 1, desc: '들개가 나오는 긴 길. 길가 주막, 옛 무덤 동굴 입구' },
  gungnae:  { name: '국내 성읍',   kind: 'town',  lv: '',      gx: 3, gy: 1, desc: '두 번째 성읍. 무사청·자객단·술사당·도사원 (5레벨 직업 선택)' },
  palace:   { name: '왕궁',        kind: 'town',  lv: '',      gx: 3, gy: 0, desc: '닫혀 있음 — 나중 빌드', locked: true },
  tokki:    { name: '토끼굴',      kind: 'dungeon', lv: '2~5', gx: 0, gy: 0, desc: '북쪽 솔숲의 동굴 — 나중 빌드', locked: true },
  yeou:     { name: '여우굴',      kind: 'dungeon', lv: '6~9', gx: 0, gy: 2, desc: '남쪽 들판의 동굴 — 나중 빌드', locked: true },
  daram:    { name: '다람쥐굴',    kind: 'dungeon', lv: '4~7', gx: 0, gy: 3, desc: '서쪽 산길의 동굴 — 나중 빌드', locked: true },
  hyungga:  { name: '흉가',        kind: 'dungeon', lv: '12~', gx: 1, gy: 3, desc: '서쪽 산길 깊은 곳 — 나중 빌드', locked: true },
  tomb:     { name: '옛 무덤 동굴', kind: 'dungeon', lv: '10~', gx: 2, gy: 2, desc: '국내 가는 길의 동굴 — 나중 빌드', locked: true },
};
const WORLD_LINKS = [['buyeo', 'solsup'], ['buyeo', 'namfield'], ['buyeo', 'westhill'], ['buyeo', 'eastroad'], ['eastroad', 'gungnae'], ['gungnae', 'palace'],
  ['solsup', 'tokki'], ['namfield', 'yeou'], ['westhill', 'daram'], ['westhill', 'hyungga'], ['eastroad', 'tomb']];

// 경험치 표 (레벨업에 필요한 경험치)
const EXP_NEED = lv => Math.floor(30 * Math.pow(lv, 1.8));
