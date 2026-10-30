// 부여전기 — 맵 만들기 (바닥 글자 설명은 tiles.js 위쪽)
class MapB {
  constructor(id, w, h, fill = '.') {
    this.id = id; this.name = WORLD[id] ? WORLD[id].name : id; this.w = w; this.h = h;
    this.g = Array.from({ length: h }, () => Array(w).fill(fill));
    this.objSolid = Array.from({ length: h }, () => Array(w).fill(0));
    this.shade = Array.from({ length: h }, () => Array(w).fill(0)); // 아래 칸에 그림자 드리우는 것
    this.objs = []; this.blds = []; this.npcs = []; this.exits = []; this.spawns = []; this.locks = []; this.zones = [];
    this.fx = 'none'; // 분위기 효과: petals / leaves / none
  }
  in(x, y) { return x >= 0 && y >= 0 && x < this.w && y < this.h; }
  set(x, y, c) { if (this.in(x, y)) this.g[y][x] = c; }
  get(x, y) { return this.in(x, y) ? this.g[y][x] : 'W'; }
  rect(x, y, w, h, c) { for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) this.set(x + i, y + j, c); }
  frame(x, y, w, h, c) { for (let i = 0; i < w; i++) { this.set(x + i, y, c); this.set(x + i, y + h - 1, c); } for (let j = 0; j < h; j++) { this.set(x, y + j, c); this.set(x + w - 1, y + j, c); } }
  blob(cx, cy, rx, ry, c, r, only) { for (let y = Math.floor(cy - ry - 1); y <= cy + ry + 1; y++) for (let x = Math.floor(cx - rx - 1); x <= cx + rx + 1; x++) { const d = Math.pow((x - cx) / rx, 2) + Math.pow((y - cy) / ry, 2); if (d <= 1 + (r ? (r() - .5) * .5 : 0) && (!only || only.includes(this.get(x, y)))) this.set(x, y, c); } }
  // 두께 있는 선 (길·개울)
  path(pts, w, c, only) { for (let k = 0; k < pts.length - 1; k++) { const [x0, y0] = pts[k], [x1, y1] = pts[k + 1], n = Math.max(Math.abs(x1 - x0), Math.abs(y1 - y0)) || 1; for (let s = 0; s <= n; s++) { const x = Math.round(x0 + (x1 - x0) * s / n), y = Math.round(y0 + (y1 - y0) * s / n); for (let j = 0; j < w; j++) for (let i = 0; i < w; i++) if (!only || only.includes(this.get(x + i, y + j))) this.set(x + i, y + j, c); } } }
  free(x, y) { return this.in(x, y) && !this.npcs.some(n => n.x === x && n.y === y) && !this.objSolid[y][x] && !SOLID_TILES[this.g[y][x]] && !this.objs.some(o => o.x === x && o.y === y); }
  obj(kind, x, y) {
    const d = OBJ_DEF[kind] || {}, w = d.w || 1, h = d.h || 1;
    this.objs.push({ kind, x, y, w });
    if (d.solid) for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) if (this.in(x + i, y - j)) this.objSolid[y - j][x + i] = 1;
  }
  tree(x, y, r, dark) { if (!'.*g'.includes(this.get(x, y)) || !this.free(x, y)) return; const v = (r || Math.random)(); this.obj(dark ? (v < .75 ? 'pine2' : 'oak') : (v < .55 ? 'pine' : v < .9 ? 'oak' : 'pine2'), x, y); }
  bld(key, x, y, w, h) { this.blds.push({ key, x, y, w, h }); for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) if (this.in(x + i, y + j)) { this.objSolid[y + j][x + i] = 1; this.shade[y + j][x + i] = 1; } }
  npc(id, x, y, dir = 0) { this.npcs.push({ id, x, y, dir }); }
  exit(x, y, to, tx, ty, dir) { this.exits.push({ x, y, to, tx, ty, dir }); this.set(x, y, ','); }
  lock(x, y, msg) { this.locks.push({ x, y, msg }); }
  solid(x, y) { return !this.in(x, y) || !!SOLID_TILES[this.g[y][x]] || !!this.objSolid[y][x]; }
  finish() { for (let y = 0; y < this.h; y++) for (let x = 0; x < this.w; x++) if ('WK'.includes(this.g[y][x])) this.shade[y][x] = 1; return this; }
  // 입구에서 갈 수 없는 빈 땅은 나무로 메움
  fixReach(sx, sy, r, dark) {
    const seen = Array.from({ length: this.h }, () => Array(this.w).fill(0)); const q = [[sx, sy]]; seen[sy][sx] = 1;
    while (q.length) { const [x, y] = q.pop(); [[1, 0], [-1, 0], [0, 1], [0, -1]].forEach(([dx, dy]) => { const nx = x + dx, ny = y + dy; if (this.in(nx, ny) && !seen[ny][nx] && !this.solid(nx, ny)) { seen[ny][nx] = 1; q.push([nx, ny]); } }); }
    for (let y = 0; y < this.h; y++) for (let x = 0; x < this.w; x++) if (!seen[y][x] && !this.solid(x, y) && '.*g'.includes(this.g[y][x])) this.tree(x, y, r, dark);
  }
  // 위쪽에 k줄을 새로 끼워 넣음 (성벽 바깥 공간)
  shiftDown(k, fill = '.') {
    const z = () => Array(this.w).fill(0);
    for (let i = 0; i < k; i++) { this.g.unshift(Array(this.w).fill(fill)); this.objSolid.unshift(z()); this.shade.unshift(z()); }
    this.h += k; [this.objs, this.blds, this.npcs, this.exits, this.locks].forEach(a => a.forEach(o => o.y += k));
    this.spawns.forEach(s => s.y += k); if (this.start) this.start.y += k; this.shifted = k;
  }
  nearKind(x, y, d, chars) { for (let j = -d; j <= d; j++) for (let i = -d; i <= d; i++) if (chars.includes(this.get(x + i, y + j))) return true; return false; }
  sprinkle(r, rect, p, kinds) { const [x0, y0, w, h] = rect; for (let y = y0; y < y0 + h; y++) for (let x = x0; x < x0 + w; x++) if (this.get(x, y) === '.' && this.free(x, y) && r() < p) { const k = kinds[Math.floor(r() * kinds.length)]; if (k === '*' || k === 'g') this.set(x, y, k); else this.obj(k, x, y); } }
}

// ───────── 부여 성읍 ─────────
function makeBuyeo() {
  const m = new MapB('buyeo', 34, 38); const r = rng(101); m.fx = 'petals';
  m.rect(0, 0, 34, 2, 'W'); m.rect(0, 36, 34, 2, 'W'); m.rect(0, 0, 1, 38, 'W'); m.rect(33, 0, 1, 38, 'W');
  // 길과 광장
  m.rect(16, 0, 2, 36, ','); m.rect(1, 18, 33, 2, ','); m.rect(12, 14, 10, 10, 'p');
  m.rect(4, 7, 12, 1, ','); m.rect(18, 7, 12, 1, ','); m.rect(4, 29, 12, 1, ','); m.rect(18, 29, 12, 1, ',');
  m.rect(5, 6, 1, 1, ','); m.rect(27, 6, 1, 1, ','); m.rect(5, 12, 1, 6, ','); m.rect(27, 12, 1, 6, ',');
  // 성문
  m.exit(16, 0, 'solsup', 23, 54, 3); m.exit(17, 0, 'solsup', 24, 54, 3);
  m.exit(33, 18, 'eastroad', 1, 11, 2); m.exit(33, 19, 'eastroad', 1, 12, 2);
  m.obj('gatetower', 14, 1); m.obj('cornertower', 0, 1); m.obj('cornertower', 32, 1);
  m.obj('jangseung', 14, 3); m.obj('jangseung', 19, 3); m.npc('gate', 15, 2);
  m.obj('torch', 32, 16); m.obj('torch', 32, 21); m.npc('gate2', 32, 17, 1); m.obj('banner_r', 31, 16); m.obj('banner_b', 31, 21);
  // 북서: 주막·옷감 가게
  m.bld('tavern', 3, 3, 5, 3); m.npc('jumo', 5, 6); m.obj('jars', 9, 5); m.obj('jars', 10, 4); m.obj('firewood', 2, 6);
  m.bld('tailor', 3, 9, 4, 3); m.npc('tailor', 6, 12); m.obj('laundry', 8, 11);
  m.obj('stall_r', 13, 4); m.obj('stall_b', 13, 9); m.obj('stall_g', 13, 12);
  // 북동: 대장간·창고
  m.bld('smith', 25, 3, 5, 3); m.npc('smith', 27, 6); m.obj('firewood', 31, 5); m.obj('cart', 23, 5);
  m.bld('storage', 25, 9, 4, 3); m.npc('storage', 26, 12); m.obj('haystack', 30, 10); m.obj('haystack', 31, 11);
  m.obj('stall_g', 19, 4); m.obj('stall_r', 19, 9); m.obj('stall_b', 19, 12);
  // 광장
  m.obj('banner_r', 12, 14); m.obj('banner_b', 21, 14); m.obj('banner_b', 12, 23); m.obj('banner_r', 21, 23); m.obj('well', 14, 15); m.obj('pagoda', 20, 15);
  // 남서: 성황당·당나무·밭·민가
  m.bld('shrine', 3, 22, 3, 3); m.npc('shrine', 4, 25); m.obj('bigtree', 7, 24); m.obj('sotdae', 2, 26); m.obj('pagoda', 6, 26); m.obj('stones', 9, 26);
  m.rect(10, 23, 5, 5, 'h'); m.obj('scarecrow', 12, 25);
  m.bld('house', 3, 31, 4, 3); m.bld('house2', 9, 31, 3, 3); m.obj('jars', 7, 33); m.obj('haystack', 13, 33);
  // 남동: 관청·연못·정자
  m.bld('hall', 22, 24, 6, 3); m.npc('chief', 25, 27); m.obj('banner_r', 21, 26); m.obj('banner_r', 28, 26);
  m.bld('house2', 29, 23, 3, 3);
  m.blob(27.5, 32.5, 4, 2.6, '~', r); m.obj('lily', 26, 32); m.obj('lily', 29, 33); m.obj('reeds', 23, 32); m.obj('reeds', 31, 31);
  m.obj('pavilion', 19, 33); m.obj('chicken', 24, 21); m.obj('chicken', 26, 22);
  // 마을 사람
  m.npc('v_child', 15, 20); m.npc('v_farmer', 11, 28); m.npc('v_woman', 9, 13); m.npc('v_elder', 21, 30); m.npc('v_merchant', 15, 11);
  // 나무·꽃
  [[1, 2], [2, 2], [31, 2], [1, 3], [32, 3], [1, 9], [32, 8], [9, 2], [11, 2], [22, 2], [24, 2], [1, 15], [32, 14], [1, 21], [32, 24], [1, 28], [1, 34], [32, 34], [15, 34], [18, 34], [7, 35], [24, 35], [11, 8], [22, 8], [9, 16], [24, 16], [31, 29], [8, 21]]
    .forEach(([x, y]) => m.tree(x, y, r));
  m.sprinkle(r, [1, 2, 32, 34], .07, ['*', '*', 'g', 'bush', 'stones']);
  m.start = { x: 17, y: 24, dir: 0 };
  // 성 밖 북쪽 공간 (누각이 보이도록)
  m.shiftDown(3); m.exits = m.exits.filter(e => e.to !== 'solsup');
  m.rect(16, 0, 2, 3, ','); m.exit(16, 0, 'solsup', 23, 54, 3); m.exit(17, 0, 'solsup', 24, 54, 3);
  for (let x = 0; x < m.w; x++) for (let y = 0; y < 3; y++) if (m.get(x, y) === '.' && (x < 14 || x > 19)) { if (r() < .45) m.tree(x, y, r); else if (r() < .3) m.set(x, y, r() < .5 ? 'g' : '*'); }
  m.obj('sotdae', 14, 2); m.obj('sotdae', 19, 2);
  m.zones = [{ y0: 0, y1: 99, name: '부여 성읍' }];
  return m.finish();
}

// ───────── 솔숲 사냥터 ─────────
function makeSolsup() {
  const W = 48, H = 56, m = new MapB('solsup', W, H); const r = rng(202); m.fx = 'leaves';
  // 굽이치는 개울
  const ry = x => Math.round(28 + 3.2 * Math.sin(x / 7) + Math.sin(x / 3.1));
  for (let x = 0; x < W; x++) { const y = ry(x); for (let j = -1; j <= 1; j++) m.set(x, y + j, '~'); if (Math.sin(x / 3) > .2) m.set(x, y + 2, '~'); if (Math.cos(x / 4) > .5) m.set(x, y - 2, '~'); }
  for (let x = 0; x < W; x++) { const y = ry(x); if (Math.sin(x / 5 + 1) > .1) for (let j = 2; j <= 4; j++) if (m.get(x, y + j) === '.') { m.set(x, y + j, 's'); break; }
    if (Math.sin(x / 4.3 + 3) > .35) for (let j = 2; j <= 4; j++) if (m.get(x, y - j) === '.') { m.set(x, y - j, 's'); break; } }
  // 길
  const P1 = [[23, 55], [23, 46], [14, 40], [12, 35], [12, ry(12) + 3]], P2 = [[23, 46], [33, 40], [35, ry(35) + 3]];
  const N1 = [[12, ry(12) - 3], [13, 22], [19, 16], [23, 12], [23, 6]], N2 = [[35, ry(35) - 3], [35, 20], [28, 15], [23, 12]];
  [P1, P2, N1, N2].forEach(p => m.path(p, 2, ',', ['.', 's', '*', 'g']));
  [12, 35].forEach(bx => { let top = 99, bot = -1; for (let y = ry(bx) - 5; y <= ry(bx) + 5; y++) for (let i = 0; i < 2; i++) if (m.get(bx + i, y) === '~') { top = Math.min(top, y); bot = Math.max(bot, y); } for (let y = top; y <= bot; y++) for (let i = 0; i < 2; i++) m.set(bx + i, y, '='); m.path([[bx, top - 6], [bx, bot + 6]], 2, ',', ['.', 's', '*', 'g']); });
  // 멧돼지 언덕 (절벽 위 평지)
  for (let x = 3; x < W - 3; x++) { const top = 6 + Math.round(Math.sin(x / 2.3)), bot = 8 + (Math.sin(x / 3.7) > .4 ? 1 : 0); for (let y = top; y <= bot; y++) m.set(x, y, 'K'); }
  for (let y = 5; y <= 10; y++) { m.set(23, y, ','); m.set(24, y, ','); } m.set(22, 9, 'o'); m.set(25, 9, 'o');
  m.blob(23.5, 3.5, 10, 2.5, 'g', r, ['.']); m.blob(10, 3, 4, 1.6, '*', r, ['.']); m.blob(38, 4, 4, 1.6, 'g', r, ['.']); [[6, 4], [40, 2], [15, 2], [33, 5], [9, 5]].forEach(([x, y]) => m.obj('bush', x, y)); m.obj('pagoda', 17, 4); m.obj('pagoda', 30, 5); m.obj('boulder', 13, 5); m.obj('boulder', 33, 3);
  // 테두리 숲 (짙게)
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) if ((x < 3 || y < 2 || x > W - 4 || y > H - 4) && !(y > H - 4 && (x === 23 || x === 24))) m.tree(x, y, r, true);
  m.exit(23, 55, 'buyeo', 16, 2, 0); m.exit(24, 55, 'buyeo', 17, 2, 0); m.set(23, 54, ','); m.set(24, 54, ',');
  // 풀밭과 숲
  [[8, 47, 4, 3], [38, 47, 4, 3], [7, 16, 4, 3], [40, 14, 3, 4], [30, 36, 3, 2], [17, 42, 3, 2]].forEach(([cx, cy, rx, ry2]) => m.blob(cx, cy, rx, ry2, 'g', r, ['.']));
  for (let y = 3; y < H - 3; y++) for (let x = 3; x < W - 3; x++) {
    if (y <= 10 || !'.g'.includes(m.g[y][x]) || !m.free(x, y) || m.nearKind(x, y, 1, ',=')) continue;
    const v = r(); if (v < .16) m.tree(x, y, r, y < 26); else if (v < .175) m.obj('bush', x, y); else if (v < .185) m.obj('stump', x, y); else if (v < .2) m.obj('mushroom', x, y); else if (v < .21) m.set(x, y, 'o'); else if (v < .26 && m.g[y][x] === '.') m.set(x, y, '*');
  }
  [[7, 38], [40, 44], [28, 19], [8, 12]].forEach(([x, y]) => { if (m.free(x, y) && m.free(x + 1, y)) m.obj('log', x, y); });
  [[18, 37], [41, 22]].forEach(([x, y]) => { if (m.free(x, y) && m.free(x + 1, y)) m.obj('boulder', x, y); });
  for (let x = 3; x < W - 3; x++) { const y = ry(x); if (r() < .12 && m.get(x, y) === '~') m.obj('lily', x, y); if (r() < .15 && 's.'.includes(m.get(x, y + 3)) && m.free(x, y + 3)) m.obj('reeds', x, y + 3); }
  m.obj('sign', 25, 52); m.obj('sign', 14, 34); m.obj('sotdae', 22, 10); m.obj('sotdae', 25, 10);
  m.fixReach(23, 54, r, true);
  m.spawns = [
    { mon: 'rabbit', n: 14, x: 3, y: 33, w: 42, h: 19 }, { mon: 'squirrel', n: 12, x: 3, y: 33, w: 42, h: 19 },
    { mon: 'fox', n: 9, x: 3, y: 11, w: 42, h: 12 }, { mon: 'deer', n: 7, x: 3, y: 11, w: 42, h: 12 },
    { mon: 'boar', n: 1, x: 14, y: 2, w: 20, h: 4 },
  ];
  m.zones = [{ y0: 31, y1: 99, name: '솔숲 남쪽' }, { y0: 10, y1: 30, name: '개울 건너 북숲' }, { y0: 0, y1: 9, name: '멧돼지 언덕' }];
  return m.finish();
}

// ───────── 국내 가는 길 ─────────
function makeEastroad() {
  const W = 54, H = 24, m = new MapB('eastroad', W, H); const r = rng(303); m.fx = 'leaves';
  const yc = x => (x < 6 || x > W - 7 || (x > 27 && x < 40)) ? 11 : Math.round(11 + 2 * Math.sin((x - 6) / 7.3) * Math.min(1, Math.abs(x - 33.5) / 8));
  for (let x = 0; x < W; x++) { m.set(x, yc(x), ','); m.set(x, yc(x) + 1, ','); if (x > 0 && yc(x) !== yc(x - 1)) { m.set(x, yc(x - 1), ','); m.set(x, yc(x - 1) + 1, ','); } }
  // 개울 + 다리
  for (let y = 0; y < H; y++) { const x = Math.round(33 + 1.6 * Math.sin(y / 3.2) * Math.min(1, Math.abs(y - 11.5) / 4)); m.set(x, y, '~'); m.set(x + 1, y, '~'); if (Math.sin(y / 2) > .3) m.set(x + 2, y, '~'); if (Math.cos(y / 2.5) > .6) m.set(x - 1, y, '~'); }
  for (let x = 28; x < 40; x++) [11, 12].forEach(y => { if (m.get(x, y) === '~') m.set(x, y, '='); });
  // 논밭 (마을 가까이)
  m.rect(4, 2, 8, 5, 'r'); m.rect(13, 2, 6, 5, 'r'); m.rect(4, 16, 7, 5, 'h'); m.rect(12, 16, 6, 3, 'r');
  m.obj('scarecrow', 8, 8); m.obj('haystack', 19, 8); m.obj('haystack', 20, 8); m.obj('haystack', 3, 15);
  // 절벽과 옛 무덤 동굴
  for (let x = 17; x < 31; x++) { const top = 14 + (Math.sin(x / 1.7) > .3 ? 1 : 0) + (x < 19 || x > 28 ? 1 : 0), bot = 17 - (x === 17 || x === 30 ? 1 : 0); for (let y = top; y <= bot; y++) m.set(x, y, 'K'); }
  m.set(25, 17, 'C'); m.lock(25, 17, '옛 무덤 동굴 — 아직 봉인되어 있어요 (나중 빌드)');
  m.obj('torch', 24, 18); m.obj('torch', 26, 18); m.rect(25, 18, 1, 4, 's'); m.obj('pagoda', 22, 19); m.obj('pagoda', 28, 20); m.obj('stones', 27, 18); m.obj('stones', 23, 20);
  // 테두리
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) if ((y < 1 || y > H - 2) && m.get(x, y) === '.') m.tree(x, y, r);
  m.exit(0, 11, 'buyeo', 32, 18, 1); m.exit(0, 12, 'buyeo', 32, 19, 1); m.exit(W - 1, 11, 'gungnae', 1, 16, 2); m.exit(W - 1, 12, 'gungnae', 1, 17, 2);
  m.obj('jangseung', 2, 10); m.obj('jangseung', 2, 13); m.obj('jangseung', W - 3, 10); m.obj('jangseung', W - 3, 13);
  m.obj('sign', 6, 10); m.obj('sign', 46, 10);
  for (let y = 1; y < H - 1; y++) for (let x = 1; x < W - 1; x++) {
    if (m.g[y][x] !== '.' || !m.free(x, y) || m.nearKind(x, y, 1, ',=r') || (x > 15 && x < 32 && y > 12)) continue;
    const v = r(); if (v < .09) m.tree(x, y, r); else if (v < .11) m.obj('bush', x, y); else if (v < .13) m.set(x, y, 'g'); else if (v < .2) m.set(x, y, '*'); else if (v < .21) m.set(x, y, 'o');
  }
  [[41, 4], [44, 18]].forEach(([x, y]) => m.obj('boulder', x, y));
  m.fixReach(1, 11, r);
  m.spawns = [{ mon: 'wild_dog', n: 9, x: 36, y: 1, w: 16, h: 22 }, { mon: 'rabbit', n: 5, x: 20, y: 1, w: 12, h: 12 }];
  m.zones = [{ y0: 0, y1: 99, name: '국내 가는 길' }];
  return m.finish();
}

// ───────── 국내 성읍 ─────────
function makeGungnae() {
  const W = 40, H = 34, m = new MapB('gungnae', W, H); const r = rng(404); m.fx = 'petals';
  m.rect(0, 0, W, 2, 'W'); m.rect(0, H - 2, W, 2, 'W'); m.rect(0, 0, 1, H, 'W'); m.rect(W - 1, 0, 1, H, 'W');
  m.rect(1, 16, W - 2, 2, ','); m.rect(19, 2, 2, H - 4, ','); m.rect(14, 12, 12, 10, 'p');
  m.exit(0, 16, 'eastroad', W + 12, 11, 1); m.exit(0, 17, 'eastroad', W + 12, 12, 1);
  m.obj('palacegate', 16, 1); m.lock(19, 1, '왕궁 문 — 아직 닫혀 있어요 (나중 빌드)'); m.lock(20, 1, '왕궁 문 — 아직 닫혀 있어요 (나중 빌드)');
  m.obj('banner_r', 17, 3); m.obj('banner_r', 22, 3); m.obj('cornertower', 0, 1); m.obj('cornertower', W - 2, 1);
  m.obj('torch', 1, 15); m.obj('torch', 1, 18);
  // 직업 수련처 4곳 (울타리 + 마당)
  const guild = (key, npc, fx, fy, flag) => {
    m.rect(fx + 1, fy + 1, 10, 8, 'p'); m.frame(fx, fy, 12, 10, 'F');
    const gx = fx + 5, gy = fy + 9; m.set(gx, gy, 'p'); m.set(gx + 1, gy, 'p');
    m.bld(key, fx + 3, fy + 1, 5, 3); m.npc(npc, fx + 5, fy + 5);
    m.obj(flag, fx + 1, fy + 2); m.obj(flag, fx + 10, fy + 2);
    return gx;
  };
  let g;
  g = guild('guild_warrior', 'm_warrior', 2, 3, 'banner_r'); m.rect(g, 13, 2, 3, ','); m.obj('scarecrow', 3, 8); m.obj('scarecrow', 10, 8);
  g = guild('guild_rogue', 'm_rogue', 26, 3, 'banner_b'); m.rect(g, 13, 2, 3, ','); m.obj('jars', 27, 8); m.obj('jars', 36, 8);
  g = guild('guild_mage', 'm_mage', 2, 20, 'banner_r'); m.rect(g, 30, 12, 1, ','); m.obj('torch', 3, 26); m.obj('torch', 10, 26);
  g = guild('guild_priest', 'm_priest', 26, 20, 'banner_b'); m.rect(21, 30, 12, 1, ','); m.obj('pagoda', 27, 27); m.obj('pagoda', 36, 27);
  // 장터·주막
  m.obj('stall_r', 16, 5); m.obj('stall_g', 16, 9); m.obj('stall_b', 22, 5); m.obj('stall_r', 22, 9);
  m.bld('tavern', 14, 24, 5, 3); m.npc('g_jumo', 16, 27); m.obj('jars', 18, 27);
  m.bld('house', 22, 24, 4, 3); m.obj('laundry', 22, 28);
  m.obj('well', 15, 13); m.obj('pagoda', 24, 13); m.obj('banner_b', 14, 21); m.obj('banner_b', 25, 21);
  m.npc('v_guard', 18, 3); m.npc('v_child', 22, 18); m.npc('v_merchant', 18, 7);
  [[1, 2], [W - 2, 2], [14, 2], [25, 2], [1, 13], [W - 2, 13], [1, 19], [W - 2, 19], [13, 29], [26, 29], [13, 19], [26, 19]].forEach(([x, y]) => m.tree(x, y, r));
  m.sprinkle(r, [1, 2, W - 2, H - 4], .07, ['*', '*', 'g', 'bush']);
  // 왕궁 앞 (성 밖 북쪽)
  m.shiftDown(4); m.rect(14, 0, 12, 4, 'p');
  for (let x = 0; x < W; x++) for (let y = 0; y < 4; y++) if (m.get(x, y) === '.') { if (r() < .4) m.tree(x, y, r); else if (r() < .3) m.set(x, y, '*'); }
  m.zones = [{ y0: 0, y1: 99, name: '국내 성읍' }];
  return m.finish();
}

function buildMaps() {
  const M = { buyeo: makeBuyeo(), solsup: makeSolsup(), eastroad: makeEastroad(), gungnae: makeGungnae() };
  // 국내 성읍 → 국내 가는 길 도착 위치 보정
  M.gungnae.exits.forEach(e => { e.tx = M.eastroad.w - 2; });
  // 위쪽에 줄을 끼운 맵으로 들어가는 출구 좌표 보정
  Object.values(M).forEach(src => src.exits.forEach(e => { const dst = M[e.to]; if (dst.shifted && !(e.to === 'buyeo' && src.id === 'solsup')) e.ty += dst.shifted; }));
  M.solsup.exits.forEach(e => { e.ty = 1; });
  return M;
}
