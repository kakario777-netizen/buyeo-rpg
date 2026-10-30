// 부여전기 — 맵 만들기
// 바닥 글자: . 풀  * 꽃  , 길  ~ 물  = 다리  W 성벽  F 울타리  o 바위  C 동굴입구  f 마루
const SOLID_TILES = { '~': 1, 'W': 1, 'F': 1, 'o': 1, 'C': 1 };

class MapB {
  constructor(id, w, h, fill = '.') {
    this.id = id; this.name = WORLD[id] ? WORLD[id].name : id; this.w = w; this.h = h;
    this.g = Array.from({ length: h }, () => Array(w).fill(fill));
    this.objSolid = Array.from({ length: h }, () => Array(w).fill(0));
    this.objs = []; this.blds = []; this.npcs = []; this.exits = []; this.spawns = []; this.locks = []; this.zones = [];
  }
  in(x, y) { return x >= 0 && y >= 0 && x < this.w && y < this.h; }
  set(x, y, c) { if (this.in(x, y)) this.g[y][x] = c; }
  get(x, y) { return this.in(x, y) ? this.g[y][x] : 'W'; }
  rect(x, y, w, h, c) { for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) this.set(x + i, y + j, c); }
  border(c) { for (let x = 0; x < this.w; x++) { this.set(x, 0, c); this.set(x, this.h - 1, c); } for (let y = 0; y < this.h; y++) { this.set(0, y, c); this.set(this.w - 1, y, c); } }
  obj(kind, x, y, solid = true) { if (!this.in(x, y)) return; this.objs.push({ kind, x, y }); if (solid) this.objSolid[y][x] = 1; }
  tree(x, y, r) { if (this.get(x, y) !== '.' && this.get(x, y) !== '*') return; if (this.objSolid[y][x]) return; this.obj((r || Math.random)() < .6 ? 'pine' : 'oak', x, y); }
  bld(key, x, y, w, h) { this.blds.push({ key, x, y, w, h }); for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) if (this.in(x + i, y + j)) this.objSolid[y + j][x + i] = 1; }
  npc(id, x, y, dir = 0) { this.npcs.push({ id, x, y, dir }); }
  exit(x, y, to, tx, ty, dir) { this.exits.push({ x, y, to, tx, ty, dir }); this.set(x, y, ','); }
  lock(x, y, msg) { this.locks.push({ x, y, msg }); }
  solid(x, y) { return !this.in(x, y) || !!SOLID_TILES[this.g[y][x]] || !!this.objSolid[y][x]; }
  // 입구에서 못 가는 빈 땅은 나무로 메워 갇힌 곳을 없앰
  fixReach(sx, sy, r) {
    const seen = Array.from({ length: this.h }, () => Array(this.w).fill(0)); const q = [[sx, sy]]; seen[sy][sx] = 1;
    while (q.length) { const [x, y] = q.pop(); [[1, 0], [-1, 0], [0, 1], [0, -1]].forEach(([dx, dy]) => { const nx = x + dx, ny = y + dy; if (this.in(nx, ny) && !seen[ny][nx] && !this.solid(nx, ny)) { seen[ny][nx] = 1; q.push([nx, ny]); } }); }
    for (let y = 0; y < this.h; y++) for (let x = 0; x < this.w; x++) if (!seen[y][x] && !this.solid(x, y) && (this.g[y][x] === '.' || this.g[y][x] === '*')) this.tree(x, y, r);
  }
  scatter(r, p, kinds, avoid) { for (let y = 1; y < this.h - 1; y++) for (let x = 1; x < this.w - 1; x++) { if (this.g[y][x] !== '.' || this.objSolid[y][x]) continue; if (avoid && avoid(x, y)) continue; const v = r(); if (v < p.tree) this.tree(x, y, r); else if (v < p.tree + p.rock) this.set(x, y, 'o'); else if (v < p.tree + p.rock + p.flower) this.set(x, y, '*'); } }
  nearRoad(x, y, d = 1) { for (let j = -d; j <= d; j++) for (let i = -d; i <= d; i++) { const c = this.get(x + i, y + j); if (c === ',' || c === '=') return true; } return false; }
}

// ───────── 부여 성읍 (시작 마을) ─────────
function makeBuyeo() {
  const m = new MapB('buyeo', 24, 30); const r = rng(101);
  m.border('W');
  m.rect(11, 1, 2, 28, ','); m.rect(1, 13, 23, 2, ',');
  m.exit(11, 0, 'solsup', 21, 46, 3); m.exit(12, 0, 'solsup', 22, 46, 3);
  m.exit(23, 13, 'eastroad', 1, 8, 2); m.exit(23, 14, 'eastroad', 1, 9, 2);
  m.obj('torch', 10, 0); m.obj('torch', 13, 0); m.obj('torch', 23, 12); m.obj('torch', 23, 15);
  m.bld('tavern', 3, 4, 5, 3); m.npc('jumo', 5, 7);
  m.bld('smith', 16, 4, 5, 3); m.npc('smith', 18, 7);
  m.bld('tailor', 3, 9, 4, 3); m.npc('tailor', 5, 12);
  m.bld('storage', 16, 9, 4, 3); m.npc('storage', 18, 12);
  m.bld('shrine', 3, 17, 3, 3); m.npc('shrine', 4, 20);
  m.bld('hall', 15, 17, 6, 3); m.npc('chief', 18, 20);
  m.bld('house', 3, 23, 4, 3); m.bld('house2', 7, 24, 3, 3);
  m.rect(16, 24, 6, 4, '~'); m.rect(15, 23, 8, 1, '.');
  m.obj('well', 8, 16); m.obj('sign', 13, 2); m.obj('totem', 10, 16);
  m.npc('gate', 10, 1); m.npc('gate2', 22, 12, 1);
  [[1, 1], [2, 1], [21, 1], [22, 1], [1, 2], [22, 2], [1, 8], [22, 8], [9, 4], [14, 4], [9, 9], [14, 9], [1, 16], [22, 16], [1, 27], [22, 28], [13, 27], [14, 25], [9, 21], [1, 22]].forEach(([x, y]) => m.tree(x, y, r));
  for (let y = 1; y < 29; y++) for (let x = 1; x < 23; x++) if (m.g[y][x] === '.' && !m.objSolid[y][x] && r() < .1) m.set(x, y, '*');
  m.start = { x: 11, y: 22, dir: 0 };
  m.zones = [{ y0: 0, y1: 99, name: '부여 성읍' }];
  return m;
}

// ───────── 솔숲 사냥터 (북쪽) ─────────
function makeSolsup() {
  const m = new MapB('solsup', 44, 48); const r = rng(202);
  // 개울
  for (let x = 1; x < 43; x++) { m.set(x, 24, '~'); m.set(x, 25, '~'); if (r() < .3) m.set(x, 23, '~'); if (r() < .3) m.set(x, 26, '~'); }
  // 길
  m.rect(21, 27, 2, 20, ','); m.rect(10, 27, 24, 1, ','); m.rect(10, 22, 2, 5, ','); m.rect(32, 22, 2, 5, ',');
  m.rect(10, 21, 24, 1, ','); m.rect(21, 6, 2, 15, ',');
  m.rect(10, 23, 2, 4, '='); m.rect(32, 23, 2, 4, '='); m.rect(10, 22, 2, 1, ','); m.rect(10, 27, 2, 1, ','); m.rect(32, 22, 2, 1, ','); m.rect(32, 27, 2, 1, ',');
  // 테두리 숲
  for (let y = 0; y < m.h; y++) for (let x = 0; x < m.w; x++) if ((x < 2 || y < 2 || x > m.w - 3 || y > m.h - 3) && m.g[y][x] === '.') m.tree(x, y, r);
  m.exit(21, 47, 'buyeo', 11, 1, 0); m.exit(22, 47, 'buyeo', 12, 1, 0);
  for (let y = 45; y < 47; y++) for (let x = 21; x < 23; x++) { m.objSolid[y][x] = 0; m.objs = m.objs.filter(o => !(o.x === x && o.y === y)); m.set(x, y, ','); }
  // 멧돼지 언덕 (북쪽 끝, 바위로 둘러침)
  for (let x = 14; x < 30; x++) if (x < 20 || x > 23) m.set(x, 8, 'o');
  m.scatter(r, { tree: .12, rock: .02, flower: .06 }, null, (x, y) => m.nearRoad(x, y) || (y >= 2 && y <= 7 && x >= 14 && x <= 29));
  for (let y = 3; y < 8; y++) for (let x = 14; x < 30; x++) if (m.g[y][x] === '.' && r() < .1) m.set(x, y, '*');
  m.obj('sign', 23, 44); m.obj('sign', 20, 28); m.obj('totem', 20, 9);
  m.fixReach(21, 46, r);
  m.spawns = [
    { mon: 'rabbit', n: 12, x: 2, y: 28, w: 40, h: 17 }, { mon: 'squirrel', n: 10, x: 2, y: 28, w: 40, h: 17 },
    { mon: 'fox', n: 8, x: 2, y: 9, w: 40, h: 13 }, { mon: 'deer', n: 6, x: 2, y: 9, w: 40, h: 13 },
    { mon: 'boar', n: 1, x: 15, y: 3, w: 14, h: 4 },
  ];
  m.zones = [{ y0: 26, y1: 99, name: '솔숲 남쪽' }, { y0: 9, y1: 25, name: '개울 건너 북숲' }, { y0: 0, y1: 8, name: '멧돼지 언덕' }];
  return m;
}

// ───────── 국내 가는 길 (동쪽 들판) ─────────
function makeEastroad() {
  const m = new MapB('eastroad', 46, 18); const r = rng(303);
  m.rect(0, 8, 46, 2, ',');
  for (let y = 1; y < 17; y++) { m.set(22, y, '~'); m.set(23, y, '~'); } m.rect(22, 8, 2, 2, '=');
  for (let y = 0; y < m.h; y++) for (let x = 0; x < m.w; x++) if ((y < 2 || y > m.h - 3) && m.g[y][x] === '.') m.tree(x, y, r);
  m.exit(0, 8, 'buyeo', 22, 13, 1); m.exit(0, 9, 'buyeo', 22, 14, 1);
  m.exit(45, 8, 'gungnae', 1, 11, 2); m.exit(45, 9, 'gungnae', 1, 12, 2);
  // 옛 무덤 동굴 입구 (닫힘)
  m.rect(12, 10, 1, 4, ','); m.set(12, 14, 'C'); m.lock(12, 14, '옛 무덤 동굴 — 아직 봉인되어 있어요 (나중 빌드)');
  m.set(11, 14, 'o'); m.set(13, 14, 'o'); m.set(11, 15, 'o'); m.set(13, 15, 'o'); m.set(12, 15, 'o'); m.obj('torch', 11, 13); m.obj('torch', 13, 13);
  m.scatter(r, { tree: .1, rock: .03, flower: .07 }, null, (x, y) => m.nearRoad(x, y) || (x >= 10 && x <= 14 && y >= 12));
  m.obj('sign', 3, 7); m.obj('sign', 42, 7);
  m.fixReach(1, 8, r);
  m.spawns = [{ mon: 'wild_dog', n: 8, x: 25, y: 2, w: 19, h: 14 }, { mon: 'rabbit', n: 5, x: 2, y: 2, w: 19, h: 14 }];
  m.zones = [{ y0: 0, y1: 99, name: '국내 가는 길' }];
  return m;
}

// ───────── 국내 성읍 (두 번째 마을, 직업 수련처) ─────────
function makeGungnae() {
  const m = new MapB('gungnae', 30, 26); const r = rng(404);
  m.border('W');
  m.rect(1, 11, 28, 2, ','); m.rect(14, 1, 2, 24, ',');
  m.exit(0, 11, 'eastroad', 44, 8, 1); m.exit(0, 12, 'eastroad', 44, 9, 1);
  m.set(14, 0, ','); m.set(15, 0, ','); m.lock(14, 0, '왕궁 가는 문 — 아직 닫혀 있어요 (나중 빌드)'); m.lock(15, 0, '왕궁 가는 문 — 아직 닫혀 있어요 (나중 빌드)');
  m.obj('torch', 13, 0); m.obj('torch', 16, 0); m.obj('torch', 0, 10); m.obj('torch', 0, 13);
  m.bld('guild_warrior', 2, 2, 5, 3); m.npc('m_warrior', 4, 5);
  m.bld('guild_rogue', 23, 2, 5, 3); m.npc('m_rogue', 25, 5);
  m.bld('guild_mage', 2, 16, 5, 3); m.npc('m_mage', 4, 19);
  m.bld('guild_priest', 23, 16, 5, 3); m.npc('m_priest', 25, 19);
  m.bld('tavern', 8, 2, 5, 3); m.npc('g_jumo', 10, 5);
  m.bld('house', 18, 2, 4, 3); m.bld('house', 8, 18, 4, 3); m.bld('house2', 18, 19, 3, 3);
  m.obj('well', 12, 14); m.obj('totem', 17, 14); m.obj('sign', 2, 10);
  [[1, 1], [28, 1], [1, 24], [28, 24], [8, 8], [21, 8], [8, 15], [21, 15], [12, 23], [17, 23]].forEach(([x, y]) => m.tree(x, y, r));
  for (let y = 1; y < 25; y++) for (let x = 1; x < 29; x++) if (m.g[y][x] === '.' && !m.objSolid[y][x] && r() < .08) m.set(x, y, '*');
  m.zones = [{ y0: 0, y1: 99, name: '국내 성읍' }];
  return m;
}

function buildMaps() { return { buyeo: makeBuyeo(), solsup: makeSolsup(), eastroad: makeEastroad(), gungnae: makeGungnae() }; }
