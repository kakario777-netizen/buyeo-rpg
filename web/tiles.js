// 부여전기 — 바닥(경계가 자연스럽게 이어지는 타일)과 물체 그림
// 바닥 글자
//  .  풀        *  꽃       g  긴풀      ,  흙길      p  박석(돌바닥)  h  밭     r  논
//  s  모래      ~  물       =  나무다리   W  성벽      K  절벽          C  동굴입구
//  o  바위      F  울타리   f  마루

const SOLID_TILES = { '~': 1, 'W': 1, 'K': 1, 'C': 1, 'o': 1, 'F': 1, 'r': 1, 'D': 1 };

// ───────── 풀 ─────────
const GRASS = '#5e9c3b', GRASS_D = '#4d8531';
function grassTile(seed) { return mk(T, T, g => { const r = rng(seed); R(g, 0, 0, T, T, GRASS); speck(g, r, 24, ['#538d33', '#69a945', '#4f8a30', '#62a23e']); for (let i = 0; i < 4; i++) { const x = 1 + Math.floor(r() * 13), y = 3 + Math.floor(r() * 11); P(g, x, y, '#79bc50'); P(g, x + 1, y - 1, '#79bc50'); P(g, x + 2, y, '#79bc50'); P(g, x + 1, y, '#4a8030'); } }); }

// ───────── 이어지는 타일 ─────────
const KIND = { 'y': 'yard', ',': 'road', '=': 'bridge', '~': 'water', 'p': 'pave', 'h': 'field', 'r': 'paddy', 's': 'sand' };
const JOIN = { yard: ['yard'], road: ['road', 'bridge', 'pave'], pave: ['pave', 'road'], water: ['water', 'bridge'], field: ['field'], paddy: ['paddy'], sand: ['sand', 'water', 'bridge'] };
const MARGIN = { yard: 0, road: 3, pave: 1, water: 2, field: 2, paddy: 2, sand: 3 };
const EDGE_CACHE = new Map();

function kindAt(map, x, y) { if (!map.in(x, y)) return map.edgeKind || 'grass'; const c = map.g[y][x]; return KIND[c] || 'grass'; }

// m: 8방향 이어짐 비트 (N, E, S, W, NE, SE, SW, NW)
function edgeTile(kind, m, v, f) {
  const key = kind + m + '_' + v + '_' + f; let c = EDGE_CACHE.get(key); if (c) return c;
  const [N, E2, S2, Wd, NE, SE, SW, NW] = [1, 2, 4, 8, 16, 32, 64, 128].map(b => !!(m & b));
  const M = MARGIN[kind], r = rng(key.length * 97 + m * 13 + v * 7 + (kind.charCodeAt(0) * 31));
  const jit = []; for (let s = 0; s < 4; s++) { jit[s] = []; let cur = 0; for (let i = -4; i < 21; i++) { if (r() < .3) cur = Math.max(-1, Math.min(1, cur + (r() < .5 ? -1 : 1))); jit[s][i + 4] = cur; } }
  const J = (s, i) => jit[s][Math.max(0, Math.min(24, i + 4))];
  const ins = (px, py) => {
    // 바깥 칸 처리
    if (py < 0 && !N) return false; if (py > 15 && !S2) return false; if (px < 0 && !Wd) return false; if (px > 15 && !E2) return false;
    if (px < 0 && py < 0) return NW; if (px > 15 && py < 0) return NE; if (px < 0 && py > 15) return SW; if (px > 15 && py > 15) return SE;
    if (!N && py < M + J(0, px)) return false; if (!S2 && py > 15 - M - J(2, px)) return false;
    if (!Wd && px < M + J(3, py)) return false; if (!E2 && px > 15 - M - J(1, py)) return false;
    const rr = 4;
    const outer = (cx, cy) => Math.hypot(px - cx, py - cy) > rr + .3;
    if (!N && !Wd && px < M + rr && py < M + rr && outer(M + rr, M + rr)) return false;
    if (!N && !E2 && px > 15 - M - rr && py < M + rr && outer(15 - M - rr, M + rr)) return false;
    if (!S2 && !Wd && px < M + rr && py > 15 - M - rr && outer(M + rr, 15 - M - rr)) return false;
    if (!S2 && !E2 && px > 15 - M - rr && py > 15 - M - rr && outer(15 - M - rr, 15 - M - rr)) return false;
    const ic = M + 1.5;
    if (N && Wd && !NW && Math.hypot(px + .5, py + .5) < ic) return false;
    if (N && E2 && !NE && Math.hypot(16 - px - .5, py + .5) < ic) return false;
    if (S2 && Wd && !SW && Math.hypot(px + .5, 16 - py - .5) < ic) return false;
    if (S2 && E2 && !SE && Math.hypot(16 - px - .5, 16 - py - .5) < ic) return false;
    return true;
  };
  const dist = (px, py, want) => { for (let d = 1; d <= 3; d++) for (let j = -d; j <= d; j++) for (let i = -d; i <= d; i++) { if (Math.max(Math.abs(i), Math.abs(j)) !== d) continue; if (ins(px + i, py + j) === want) return d; } return 4; };
  c = mk(T, T, g => {
    g.drawImage(SPR.tiles.grass[v % 4], 0, 0);
    const pr = rng(v * 11 + 5 + f * 3);
    for (let py = 0; py < 16; py++) for (let px = 0; px < 16; px++) {
      const inside = ins(px, py); const d = inside ? dist(px, py, false) : dist(px, py, true);
      const col = PAINT[kind](px, py, inside, d, pr, f, v); if (col) P(g, px, py, col);
    }
  });
  EDGE_CACHE.set(key, c); return c;
}

const PAINT = {
  yard(px, py, i, d, r) { if (!i) return null; const n = r(); if (n < .05) return '#a8875c'; if (n < .1) return '#d4b88a'; if ((px * 7 + py * 3) % 37 === 0) return '#9b9488'; return '#c4a575'; },
  road(px, py, i, d, r) { if (!i) return d === 1 ? GRASS_D : null; if (d === 1) return '#a8834f'; const n = r(); if (n < .06) return '#9b9488'; if (n < .14) return '#b48e57'; if (n < .2) return '#d8b882'; return d === 2 ? '#bd9861' : '#c8a36a'; },
  pave(px, py, i, d, r) {
    if (!i) return d === 1 ? GRASS_D : null; if (d === 1) return '#77716a';
    const row = py >> 2, off = (row % 2) * 4, col = (px + off) >> 3;
    if (py % 4 === 3 || (px + off) % 8 === 0) return '#8d8371';
    const tone = ['#b3a996', '#bdb3a0', '#a99f8c', '#c2b8a4'][(row * 3 + col * 5) % 4]; return py % 4 === 0 ? shade(tone, .12) : tone;
  },
  field(px, py, i, d, r) { if (!i) return d === 1 ? GRASS_D : null; if (d === 1) return '#5e4228'; const fur = py % 4; if (fur === 1 && px % 3 === 1) return '#6db84a'; if (fur === 0 && px % 3 === 1) return '#89cc5c'; return fur < 2 ? '#8a6440' : '#74522f'; },
  paddy(px, py, i, d, r, f) { if (!i) return d === 1 ? GRASS_D : null; if (d === 1) return '#6e5a3c'; if (d === 2) return '#9a8458'; const rx = px % 4, ry2 = py % 4; if (rx === 1 && ry2 === 1) return '#b4d86a'; if (rx === 1 && ry2 === 2) return '#7fb048'; if (rx === 1 && ry2 === 3) return '#3f6a50'; if ((px * 3 + py * 5 + f * 7) % 23 === 0) return '#c8e0e8'; return ry2 === 0 ? '#5f8a86' : '#4f7a7c'; },
  sand(px, py, i, d, r) { if (!i) return d === 1 ? GRASS_D : null; if (d === 1) return '#c7ae76'; const n = r(); return n < .1 ? '#cbb47e' : n < .16 ? '#efdcaa' : '#dfc994'; },
  water(px, py, i, d, r, f) {
    if (!i) return d === 1 ? '#d9c58c' : d === 2 ? '#c4ad74' : d === 3 ? GRASS_D : null;
    if (d === 1) return (px + py + f) % 3 === 0 ? '#e6f3fc' : '#b8dcf6';
    if (d === 2) return '#5d9be0';
    const wv = (py * 5 + Math.floor((px + f * 2) / 4) * 3) % 11; if (wv === 0) return '#6aa8ec'; if (wv === 5 && (px + f) % 2) return '#4a88d0';
    if (r() < .006) return '#ffffff';
    return d === 3 ? '#3a7cc4' : '#2f6db0';
  },
  bridge() { return null; },
};

// 맵 위치의 바닥 그림
function groundTile(map, x, y, f) {
  const c = map.g[y][x], v = (x * 7 + y * 13) % 4; const k = KIND[c];
  if (k && k !== 'bridge') {
    const J = JOIN[k], at = (i, j) => J.includes(kindAt(map, x + i, y + j)) ? 1 : 0;
    const m = at(0, -1) | at(1, 0) << 1 | at(0, 1) << 2 | at(-1, 0) << 3 | at(1, -1) << 4 | at(1, 1) << 5 | at(-1, 1) << 6 | at(-1, -1) << 7;
    return edgeTile(k, m, v, k === 'water' || k === 'paddy' ? f : 0);
  }
  const t = SPR.tiles;
  switch (c) {
    case '=': return kindAt(map, x - 1, y) === 'water' || kindAt(map, x + 1, y) === 'water' ? t.bridgeV : t.bridgeH;
    case '*': return t.flower[v % 3]; case 'g': return t.tall[v % 2];
    case 'W': return wallTile(map, x, y); case 'K': return cliffTile(map, x, y); case 'C': return t.cave;
    case 'o': return t.rock[v % 2]; case 'F': return t.fence; case 'f': return t.floor; case 'D': return stoneWallTile(map, x, y);
    default: return t.grass[v];
  }
}

// 성벽: 아래도 성벽이면 윗면(걷는 길), 아니면 앞면
const WALL_CACHE = new Map();
function wallTile(map, x, y) {
  const isW = (i, j) => !map.in(x + i, y + j) ? (j > 0 ? false : true) : map.g[y + j][x + i] === 'W';
  const top = isW(0, 1), n = isW(0, -1), w = isW(-1, 0), e = isW(1, 0); const key = '' + +top + +n + +w + +e + ((x + y) % 2);
  let c = WALL_CACHE.get(key); if (c) return c;
  c = mk(T, T, g => {
    if (top) {
      R(g, 0, 0, T, T, '#9a968c'); for (let yy = 0; yy < T; yy += 5) { R(g, 0, yy + 4, T, 1, '#827e74'); for (let xx = ((yy / 5) % 2) * 4; xx < T; xx += 8) R(g, xx, yy, 1, 4, '#827e74'); }
      speck(g, rng(x * 3 + y), 6, ['#aaa69c', '#8a867c']);
      if (!w) R(g, 0, 0, 2, T, '#6e6b63'); if (!e) R(g, T - 2, 0, 2, T, '#6e6b63');
    } else {
      R(g, 0, 0, T, T, '#8c897f');
      for (let yy = 0; yy < T; yy += 4) { R(g, 0, yy + 3, T, 1, '#64625b'); const o = (yy / 4) % 2 ? 4 : 0; for (let xx = o; xx < T; xx += 8) R(g, xx, yy, 1, 3, '#64625b'); R(g, 0, yy, T, 1, '#a19e94'); }
      R(g, 0, T - 2, T, 2, '#55534c'); speck(g, rng(x * 5 + y * 3), 4, ['#5f7a3c', '#6e8a46'], 0, 10, T, 6);
      if (!w) R(g, 0, 0, 1, T, '#55534c'); if (!e) R(g, T - 1, 0, 1, T, '#55534c');
    }
    if (!n) { R(g, 0, 0, T, 3, '#77746c'); for (let xx = 1; xx < T; xx += 5) { R(g, xx, 0, 3, 2, '#b0ada3'); R(g, xx, 2, 3, 1, '#5a5850'); } }
  });
  WALL_CACHE.set(key, c); return c;
}
// 절벽
const CLIFF_CACHE = new Map();
function cliffTile(map, x, y) {
  const isK = (i, j) => map.in(x + i, y + j) && (map.g[y + j][x + i] === 'K' || map.g[y + j][x + i] === 'C');
  const f1 = !isK(0, 1), f2 = isK(0, 1) && !isK(0, 2), face = f1 || f2;
  const lip = face && !(f1 && isK(0, -1)), w = isK(-1, 0), e = isK(1, 0);
  const key = '' + +f1 + +f2 + +lip + +w + +e + (x % 3) + (y % 2);
  let c = CLIFF_CACHE.get(key); if (c) return c;
  c = mk(T, T, g => {
    if (!face) { g.drawImage(SPR.tiles.grass[x % 4], 0, 0); speck(g, rng(x + y), 6, ['#7d7060', '#6a5e4e', '#4f8a30']); return; }
    const r = rng(x * 7 + y * 3 + 3); R(g, 0, 0, T, T, f2 ? '#7f7262' : '#73665a');
    for (let k = 0; k < 7; k++) { const bw = 3 + Math.floor(r() * 5), bh = 3 + Math.floor(r() * 3), bx = Math.floor(r() * (T - 2)) - 1, by = Math.floor(r() * 13);
      R(g, bx, by, bw, bh, r() < .5 ? '#8a7d6b' : '#807362'); R(g, bx, by, bw, 1, '#a59884'); R(g, bx, by + bh - 1, bw, 1, '#564a3d'); P(g, bx + bw - 1, by + 1, '#564a3d'); }
    for (let k = 0; k < 2; k++) { const cx2 = 2 + Math.floor(r() * 12); for (let yy = 0; yy < 16; yy++) if (r() < .6) P(g, cx2 + (yy % 3 === 0 ? 1 : 0), yy, '#463c31'); }
    if (r() < .6) { const mx = Math.floor(r() * 13), my = Math.floor(r() * 12); R(g, mx, my, 3, 1, '#5f7a3c'); P(g, mx + 1, my + 1, '#4f6a30'); }
    if (f1) { R(g, 0, T - 3, T, 1, '#5a4e40'); R(g, 0, T - 2, T, 2, '#3e352b'); }
    if (lip) { R(g, 0, 0, T, 3, GRASS); R(g, 0, 3, T, 1, '#3f6e28'); for (let xx = 1; xx < T; xx += 3) { P(g, xx, 4, '#3f6e28'); if (r() < .4) P(g, xx, 5, '#4f8a30'); } }
    if (!w) { R(g, 0, lip ? 3 : 0, 2, T, '#4e4436'); } if (!e) { R(g, T - 2, lip ? 3 : 0, 2, T, '#4e4436'); }
  });
  CLIFF_CACHE.set(key, c); return c;
}

// 돌담 (낮은 돌 울타리)
const DWALL_CACHE = new Map();
function stoneWallTile(map, x, y) {
  const isD = (i, j) => map.in(x + i, y + j) && map.g[y + j][x + i] === 'D';
  const n = isD(0, -1), s = isD(0, 1), w = isD(-1, 0), e = isD(1, 0), base = kindAt(map, x, y + 1) === 'pave' || kindAt(map, x, y - 1) === 'pave' ? 1 : 0;
  const key = '' + +n + +s + +w + +e + base + ((x + y) % 3);
  let c = DWALL_CACHE.get(key); if (c) return c;
  c = mk(T, T, g => {
    g.drawImage(SPR.tiles.grass[(x + y) % 4], 0, 0); const r = rng(x * 13 + y * 7);
    const stones = (x0, y0, w0, h0) => { R(g, x0, y0, w0, h0, '#6e6a60'); for (let yy = y0; yy < y0 + h0; yy += 3) for (let xx = x0 + ((yy / 3) % 2) * 2; xx < x0 + w0; xx += 4) { const c2 = ['#a8a296', '#9a9488', '#b4ae a0'.replace(' ', ''), '#8e887c'][Math.floor(r() * 4)]; R(g, xx, yy, Math.min(3, x0 + w0 - xx), 2, c2); P(g, xx, yy, '#c4beb0'); } };
    const hz = w || e || (!n && !s);
    if (hz) { stones(w ? 0 : 3, 5, 16 - (w ? 0 : 3) - (e ? 0 : 3), 9); R(g, w ? 0 : 3, 4, 16 - (w ? 0 : 3) - (e ? 0 : 3), 2, '#5f7a3c'); R(g, w ? 0 : 3, 14, 16 - (w ? 0 : 3) - (e ? 0 : 3), 1, 'rgba(0,0,0,.35)'); }
    if (n || s) { stones(4, n ? 0 : 5, 8, (s ? 16 : 14) - (n ? 0 : 5)); R(g, 4, n ? 0 : 4, 8, 1, '#5f7a3c'); if (!s) R(g, 4, 14, 8, 1, 'rgba(0,0,0,.35)'); }
  });
  DWALL_CACHE.set(key, c); return c;
}

function buildTiles() {
  const t = SPR.tiles;
  t.grass = [grassTile(1), grassTile(2), grassTile(3), grassTile(4)];
  t.flower = [0, 1, 2].map(i => mk(T, T, g => { g.drawImage(grassTile(10 + i), 0, 0); const r = rng(20 + i); const cs = ['#f25c5c', '#ffd34d', '#ffffff', '#e48af0', '#7ab8ff']; for (let k = 0; k < 3; k++) { const x = 2 + Math.floor(r() * 11), y = 2 + Math.floor(r() * 11), c = cs[Math.floor(r() * 5)]; P(g, x, y + 2, '#3f7a28'); P(g, x, y - 1, c); P(g, x - 1, y, c); P(g, x + 1, y, c); P(g, x, y + 1, c); P(g, x, y, '#ffe9a0'); } }));
  t.tall = [0, 1].map(i => mk(T, T, g => { g.drawImage(grassTile(30 + i), 0, 0); const r = rng(40 + i); for (let k = 0; k < 14; k++) { const x = Math.floor(r() * 16), y = 4 + Math.floor(r() * 12), h = 3 + Math.floor(r() * 3); R(g, x, y - h, 1, h, r() < .5 ? '#3f7a28' : '#74b84c'); P(g, x, y - h, '#9ad46a'); } }));
  t.bridgeH = mk(T, T, g => { for (let x = 0; x < T; x += 4) { R(g, x, 1, 3, 14, '#9a6b3a'); R(g, x + 3, 1, 1, 14, '#5e3d1d'); P(g, x + 1, 4, '#b9854e'); P(g, x + 1, 11, '#b9854e'); } R(g, 0, 0, T, 2, '#6b4523'); R(g, 0, 14, T, 2, '#6b4523'); R(g, 0, 15, T, 1, 'rgba(0,0,0,.3)'); for (let x = 2; x < T; x += 7) { R(g, x, 0, 2, 2, '#4a2e17'); R(g, x, 14, 2, 2, '#4a2e17'); } });
  t.bridgeV = mk(T, T, g => { for (let y = 0; y < T; y += 4) { R(g, 1, y, 14, 3, '#9a6b3a'); R(g, 1, y + 3, 14, 1, '#5e3d1d'); P(g, 4, y + 1, '#b9854e'); P(g, 11, y + 1, '#b9854e'); } R(g, 0, 0, 2, T, '#6b4523'); R(g, 14, 0, 2, T, '#6b4523'); for (let y = 2; y < T; y += 7) { R(g, 0, y, 2, 2, '#4a2e17'); R(g, 14, y, 2, 2, '#4a2e17'); } });
  t.fence = mk(T, T, g => { g.drawImage(grassTile(5), 0, 0); R(g, 0, 6, T, 2, '#8a5a2e'); R(g, 0, 11, T, 2, '#8a5a2e'); R(g, 0, 8, T, 1, '#5e3d1d'); R(g, 0, 13, T, 1, '#5e3d1d'); R(g, 2, 3, 2, 12, '#6b4423'); R(g, 12, 3, 2, 12, '#6b4423'); P(g, 2, 3, '#a87444'); P(g, 12, 3, '#a87444'); R(g, 2, 15, 2, 1, 'rgba(0,0,0,.3)'); R(g, 12, 15, 2, 1, 'rgba(0,0,0,.3)'); });
  t.rock = [0, 1].map(i => mk(T, T, g => { g.drawImage(grassTile(6 + i), 0, 0); E(g, 8, 12, 7, 3, 'rgba(0,0,0,.25)'); E(g, 8, 9, 7, 6, '#7f7c75'); E(g, 7, 8, 5, 4, '#9a978e'); E(g, 6, 6, 3, 2, '#b4b1a8'); R(g, 9 - i * 3, 11, 4, 1, '#625f58'); P(g, 11, 7, '#625f58'); if (i) { P(g, 3, 9, '#5f7a3c'); P(g, 4, 10, '#5f7a3c'); } }));
  t.cave = mk(T, T, g => { R(g, 0, 0, T, T, '#73665a'); E(g, 8, 10, 7.5, 9, '#4e4436'); E(g, 8, 11, 6, 8.5, '#100c09'); E(g, 8, 13, 4, 4, '#050302'); R(g, 0, T - 2, T, 2, '#3e352b'); R(g, 2, 15, 12, 1, '#100c09'); });
  t.floor = mk(T, T, g => { R(g, 0, 0, T, T, '#b88a52'); for (let y = 0; y < T; y += 4) R(g, 0, y + 3, T, 1, '#9a7040'); speck(g, rng(50), 8, ['#c89a62']); });
  t.shadowTop = mk(T, T, g => { for (let y = 0; y < 6; y++) R(g, 0, y, T, 1, `rgba(0,0,0,${.28 - y * .045})`); });
}

// ───────── 물체 ─────────
// w,h: 차지하는 칸(아래쪽 기준), solid: 막힘 여부, flat: 바닥처럼 맨 아래에 그림, dy: 정렬 보정
const OBJ_DEF = {
  pine: { solid: 1 }, oak: { solid: 1 }, pine2: { solid: 1 }, bush: { solid: 1 }, stump: { solid: 1 }, log: { w: 2, solid: 1 },
  bigtree: { w: 2, solid: 1 }, mushroom: { flat: 1 }, reeds: {}, lily: { flat: 1 }, stones: { flat: 1 },
  jars: { solid: 1 }, haystack: { solid: 1 }, cart: { solid: 1 }, firewood: { solid: 1 }, chicken: {},
  stall_r: { w: 2, solid: 1 }, stall_b: { w: 2, solid: 1 }, stall_g: { w: 2, solid: 1 },
  pagoda: { solid: 1 }, jangseung: { solid: 1 }, sotdae: { solid: 1 }, banner_r: { solid: 1 }, banner_b: { solid: 1 },
  torch: { solid: 1 }, sign: { solid: 1 }, well: { solid: 1 }, totem: { solid: 1 }, scarecrow: { solid: 1 }, laundry: { w: 2, solid: 1 },
  gatetower: { w: 6, dy: 8 }, cornertower: { w: 2, dy: 8 }, pavilion: { w: 3, h: 2, solid: 1 }, boulder: { w: 2, solid: 1 },
  palacegate: { w: 8, dy: 8 }, gatetower3: { w: 7, dy: 8 }, arch: { w: 3, solid: 1 }, sidetower: { dy: 8 }, ruin: { w: 2, solid: 1 }, tomb: { w: 2, solid: 1 }, deadtree: { solid: 1 }, waterfall: { w: 2, flat: 1 },
};

function treePine(dark) { return mk(16, 32, g => { E(g, 8, 30, 7, 2, 'rgba(0,0,0,.3)'); R(g, 7, 23, 3, 8, '#6b4423'); P(g, 7, 24, '#8a5a2e'); R(g, 9, 25, 1, 5, '#4a2e17');
  const base = dark ? ['#1f4f22', '#265c28', '#2c682d', '#327432'] : ['#245a26', '#2c6b2e', '#337a33', '#3b8a38'];
  [[2, 6], [7, 7], [12, 8], [17, 9]].forEach(([y, w], i) => { const c = base[i]; for (let k = 0; k < 6; k++) { const ww = Math.round(w * k / 6); R(g, 8 - ww, y + k, ww * 2 + 1, 1, c); R(g, 8 + ww - 1, y + k, 2, 1, shade(c, -.25)); } R(g, 8 - w, y + 6, w * 2 + 1, 1, shade(c, -.4)); P(g, 7, y + 2, shade(c, .35)); P(g, 6, y + 4, shade(c, .3)); P(g, 5, y + 5, shade(c, .25)); });
  R(g, 8, 0, 1, 3, base[0]); }); }
function buildObjects() {
  const o = SPR.obj;
  o.pine = treePine(false); o.pine2 = treePine(true);
  o.oak = mk(18, 30, g => { E(g, 9, 28, 8, 2.2, 'rgba(0,0,0,.3)'); R(g, 7, 18, 4, 10, '#6b4423'); R(g, 10, 19, 1, 8, '#4a2e17'); P(g, 6, 27, '#6b4423'); P(g, 11, 27, '#6b4423');
    E(g, 9, 11, 9, 9, '#2a6629'); E(g, 7, 9, 6.5, 6, '#347a33'); E(g, 11, 13, 5, 4.5, '#245a24'); E(g, 6, 7, 3.5, 3, '#43913f'); [[5, 5], [7, 4], [4, 8], [9, 6], [12, 8]].forEach(([x, y]) => P(g, x, y, '#62ad52')); [[13, 14], [10, 17], [5, 15]].forEach(([x, y]) => P(g, x, y, '#1c4a1c')); });
  o.bush = mk(16, 16, g => { E(g, 8, 14, 7, 2, 'rgba(0,0,0,.25)'); E(g, 8, 10, 7, 5, '#2f7030'); E(g, 6, 9, 4, 3, '#3f8a3a'); E(g, 11, 11, 3, 2.5, '#286128'); P(g, 5, 7, '#62ad52'); P(g, 8, 6, '#62ad52'); P(g, 10, 9, '#e04a4a'); P(g, 5, 11, '#e04a4a'); });
  o.stump = mk(16, 14, g => { E(g, 8, 12, 6, 2, 'rgba(0,0,0,.25)'); R(g, 4, 5, 8, 7, '#6b4423'); R(g, 4, 5, 2, 7, '#8a5a2e'); E(g, 8, 5, 4, 2, '#c49a64'); E(g, 8, 5, 2, 1, '#a07a48'); P(g, 3, 11, '#6b4423'); P(g, 12, 11, '#6b4423'); });
  o.log = mk(32, 14, g => { E(g, 16, 12, 14, 2, 'rgba(0,0,0,.25)'); R(g, 3, 4, 26, 7, '#7a5030'); R(g, 3, 4, 26, 2, '#8f6038'); R(g, 3, 9, 26, 2, '#5e3d1d'); E(g, 28, 7.5, 2.5, 3.5, '#c49a64'); P(g, 28, 7, '#a07a48'); R(g, 10, 6, 6, 1, '#5e3d1d'); P(g, 20, 5, '#5f9a40'); P(g, 21, 4, '#5f9a40'); });
  o.bigtree = mk(56, 62, g => { // 당나무 (서낭당 큰 나무)
    E(g, 28, 59, 22, 3, 'rgba(0,0,0,.3)'); R(g, 23, 34, 10, 26, '#5e3d1d'); R(g, 23, 34, 3, 26, '#7a5030'); R(g, 20, 56, 16, 4, '#5e3d1d'); R(g, 31, 38, 2, 18, '#3a2410');
    R(g, 14, 30, 10, 2, '#5e3d1d'); R(g, 32, 28, 12, 2, '#5e3d1d');
    E(g, 28, 20, 27, 18, '#2a6629'); E(g, 18, 18, 14, 11, '#347a33'); E(g, 38, 22, 13, 10, '#2f702f'); E(g, 26, 10, 14, 8, '#3d8a3a'); E(g, 40, 28, 10, 6, '#245a24'); E(g, 14, 28, 9, 5, '#245a24');
    const r = rng(77); for (let i = 0; i < 30; i++) P(g, 4 + Math.floor(r() * 48), 4 + Math.floor(r() * 26), r() < .5 ? '#5aa84a' : '#1c4a1c');
    R(g, 22, 44, 12, 2, '#e8dcb0'); for (let x = 23; x < 34; x += 3) { R(g, x, 46, 1, 4, '#fff'); } // 금줄
    [['#c0392b', 14], ['#f1c40f', 19], ['#2980b9', 36], ['#27ae60', 41], ['#ffffff', 31]].forEach(([c, x], i) => { R(g, x, 30 + (i % 2) * 2, 2, 9 + (i % 3) * 2, c); P(g, x, 30 + (i % 2) * 2, '#3a2410'); });
  });
  o.mushroom = mk(16, 16, g => { [[4, 11, '#c0392b'], [10, 13, '#d35400'], [12, 9, '#c0392b']].forEach(([x, y, c]) => { R(g, x, y, 1, 2, '#f0e6d0'); R(g, x - 1, y - 1, 3, 1, c); P(g, x, y - 1, '#fff'); }); });
  o.reeds = mk(16, 22, g => { const r = rng(9); for (let i = 0; i < 9; i++) { const x = 1 + Math.floor(r() * 14), h = 8 + Math.floor(r() * 10); R(g, x, 22 - h, 1, h, r() < .5 ? '#5f8a3a' : '#7aa04a'); if (r() < .5) R(g, x, 22 - h - 3, 1, 3, '#8a5a2e'); } });
  o.lily = mk(16, 16, g => { E(g, 5, 6, 3, 2, '#3f8a3a'); P(g, 5, 6, '#2f6db0'); E(g, 11, 11, 3.5, 2.2, '#4a9a42'); P(g, 12, 11, '#2f6db0'); P(g, 11, 10, '#f4a0c0'); P(g, 10, 10, '#fff'); P(g, 12, 10, '#f4a0c0'); P(g, 11, 9, '#f4a0c0'); });
  o.stones = mk(16, 16, g => { E(g, 4, 11, 2, 1.5, '#9a978e'); E(g, 11, 6, 1.5, 1, '#9a978e'); E(g, 12, 12, 2.5, 1.5, '#8a877e'); P(g, 3, 10, '#b4b1a8'); });
  o.jars = mk(18, 20, g => { // 장독대
    R(g, 0, 15, 18, 4, '#8d877c'); R(g, 0, 15, 18, 1, '#aaa497'); R(g, 0, 19, 18, 1, 'rgba(0,0,0,.3)');
    [[5, 9, 4.5, 6], [13, 10, 4, 5], [9, 13, 3, 3.5]].forEach(([x, y, rx, ry]) => { E(g, x, y, rx, ry, '#5a3a22'); E(g, x - 1, y - 1, rx * .5, ry * .6, '#7a5434'); R(g, x - rx * .6, y - ry, rx * 1.2, 1.5, '#3a2414'); P(g, x - 2, y - 1, '#a07a58'); });
  });
  o.haystack = mk(16, 22, g => { E(g, 8, 20, 7, 2, 'rgba(0,0,0,.25)'); for (let y = 2; y < 20; y++) { const w = Math.round(Math.min(7, 2 + y * .55)); R(g, 8 - w, y, w * 2, 1, y % 3 ? '#d8b45e' : '#b8923e'); } R(g, 6, 0, 4, 3, '#a07e34'); R(g, 7, 0, 2, 1, '#8a6a2a'); R(g, 2, 12, 12, 1, '#8a6a2a'); });
  o.cart = mk(24, 18, g => { E(g, 12, 16, 11, 2, 'rgba(0,0,0,.25)'); R(g, 2, 5, 18, 6, '#8a5a2e'); R(g, 2, 5, 18, 1, '#a87444'); R(g, 20, 8, 4, 1, '#6b4423'); E(g, 7, 12, 4, 4, '#4a2e17'); E(g, 7, 12, 2.5, 2.5, '#7a5030'); P(g, 7, 12, '#3a2414'); E(g, 15, 12, 4, 4, '#4a2e17'); E(g, 15, 12, 2.5, 2.5, '#7a5030'); P(g, 15, 12, '#3a2414'); R(g, 4, 2, 6, 3, '#d8b45e'); R(g, 11, 3, 5, 2, '#b9854e'); });
  o.firewood = mk(16, 14, g => { E(g, 8, 12, 7, 2, 'rgba(0,0,0,.25)'); for (let r2 = 0; r2 < 3; r2++) for (let c2 = 0; c2 < 4 - r2; c2++) { const x = 2 + c2 * 3 + r2 * 1.5, y = 9 - r2 * 3; E(g, x + 1, y, 1.6, 1.6, '#c49a64'); P(g, x + 1, y, '#8a5a2e'); } });
  o.chicken = mk(10, 10, g => { E(g, 5, 9, 3, 1, 'rgba(0,0,0,.25)'); E(g, 4, 6, 3, 2.5, '#f4f0e6'); E(g, 7, 4, 1.5, 1.5, '#f4f0e6'); P(g, 7, 2, '#d0302a'); P(g, 9, 4, '#e8a030'); P(g, 7, 4, '#111'); R(g, 4, 8, 1, 1, '#e8a030'); P(g, 1, 4, '#ddd'); });
  const stall = (c1, c2) => mk(32, 30, g => { E(g, 16, 28, 15, 2, 'rgba(0,0,0,.25)'); R(g, 3, 12, 2, 16, '#6b4423'); R(g, 27, 12, 2, 16, '#6b4423'); R(g, 2, 18, 28, 7, '#8a5a2e'); R(g, 2, 18, 28, 2, '#a87444');
    [['#e04a4a', 5], ['#f1c40f', 9], ['#27ae60', 13], ['#e67e22', 17], ['#ffffff', 21], ['#a0602a', 25]].forEach(([c, x]) => { E(g, x + 1, 16.5, 1.8, 1.4, c); });
    for (let x = 0; x < 32; x++) { const c = ((x >> 2) % 2) ? c1 : c2; R(g, x, 6 + (x % 4 === 0 ? 0 : 0), 1, 6, c); P(g, x, 12, (x >> 2) % 2 ? shade(c1, -.3) : shade(c2, -.3)); } R(g, 0, 5, 32, 1, shade(c1, -.4)); });
  o.stall_r = stall('#c0392b', '#f0e6d0'); o.stall_b = stall('#2c6aa0', '#f0e6d0'); o.stall_g = stall('#2f8a4a', '#f0e6d0');
  o.pagoda = mk(14, 26, g => { E(g, 7, 24, 6, 2, 'rgba(0,0,0,.25)'); [[20, 6, 4], [15, 5, 4], [11, 4, 3], [7, 3.2, 3], [4, 2.2, 2], [1, 1.4, 2]].forEach(([y, rx, h]) => { E(g, 7, y + h / 2, rx, h / 2 + .4, '#8d8a83'); R(g, 7 - rx * .6, y, rx * .6, 1, '#a7a49b'); P(g, 7 + rx - 1, y + 1, '#6c6962'); }); });
  o.jangseung = mk(12, 32, g => { E(g, 6, 30, 5, 2, 'rgba(0,0,0,.25)'); R(g, 3, 6, 6, 25, '#9a6b3a'); R(g, 3, 6, 2, 25, '#b9854e'); R(g, 2, 2, 8, 5, '#2a2a2a'); R(g, 3, 1, 6, 1, '#2a2a2a'); R(g, 3, 9, 2, 2, '#fff'); R(g, 7, 9, 2, 2, '#fff'); P(g, 4, 10, '#111'); P(g, 7, 10, '#111'); R(g, 5, 12, 2, 3, '#7a5030'); R(g, 4, 16, 4, 2, '#c0392b'); R(g, 5, 20, 2, 9, '#5e3d1d'); });
  o.sotdae = mk(10, 36, g => { E(g, 5, 34, 4, 1.5, 'rgba(0,0,0,.25)'); R(g, 4, 6, 2, 29, '#7a5030'); R(g, 1, 5, 8, 1, '#5e3d1d'); E(g, 5, 3, 3, 1.6, '#c49a64'); R(g, 7, 2, 2, 1, '#e8a030'); P(g, 6, 2, '#111'); R(g, 2, 3, 2, 1, '#a07a48'); });
  const banner = c => mk(10, 36, g => { E(g, 3, 34, 3, 1.2, 'rgba(0,0,0,.25)'); R(g, 2, 0, 2, 35, '#4a2e17'); P(g, 2, 0, '#e0c040'); P(g, 3, 0, '#e0c040'); R(g, 4, 3, 6, 16, c); R(g, 4, 3, 6, 1, '#e0c040'); R(g, 4, 18, 6, 1, '#e0c040'); E(g, 7, 10, 1.6, 1.6, '#e0c040'); for (let y = 19; y < 22; y++) P(g, 5 + (y % 2) * 3, y, c); });
  o.banner_r = banner('#b03028'); o.banner_b = banner('#2a5a9a');
  o.torch = mk(8, 24, g => { E(g, 4, 23, 3, 1, 'rgba(0,0,0,.25)'); R(g, 3, 8, 2, 15, '#4a2e17'); R(g, 1, 6, 6, 3, '#6b4423'); E(g, 4, 4, 3, 4, '#ff9a2a'); E(g, 4, 5, 1.7, 2.2, '#fff2a0'); });
  o.sign = mk(16, 22, g => { E(g, 8, 21, 5, 1.2, 'rgba(0,0,0,.25)'); R(g, 7, 10, 2, 11, '#6b4423'); R(g, 1, 3, 14, 8, '#a87444'); R(g, 1, 3, 14, 1, '#c49a64'); R(g, 1, 10, 14, 1, '#6b4423'); R(g, 3, 5, 10, 1, '#4a2e17'); R(g, 3, 7, 7, 1, '#4a2e17'); });
  o.well = mk(16, 24, g => { E(g, 8, 22, 8, 2, 'rgba(0,0,0,.25)'); R(g, 2, 3, 2, 16, '#6b4423'); R(g, 12, 3, 2, 16, '#6b4423'); R(g, 0, 1, 16, 3, '#4a505c'); R(g, 0, 1, 16, 1, '#2e323a'); R(g, 4, 5, 8, 1, '#8a5a2e'); R(g, 7, 6, 1, 5, '#ccc'); R(g, 6, 11, 3, 3, '#7a5030'); E(g, 8, 18, 7, 4, '#8d8a83'); E(g, 8, 17, 5, 2, '#1d3a5e'); P(g, 6, 17, '#5d9be0'); R(g, 1, 18, 14, 3, '#77746c'); for (let x = 2; x < 15; x += 3) R(g, x, 19, 1, 2, '#5a5850'); });
  o.totem = o.sotdae;
  o.scarecrow = mk(16, 28, g => { E(g, 8, 27, 4, 1, 'rgba(0,0,0,.25)'); R(g, 7, 8, 2, 19, '#7a5030'); R(g, 1, 11, 14, 2, '#7a5030'); R(g, 4, 10, 8, 9, '#8a6a9a'); R(g, 4, 16, 8, 1, '#5a3a6a'); E(g, 8, 6, 3.5, 3.5, '#e0cfa0'); P(g, 7, 6, '#222'); P(g, 9, 6, '#222'); R(g, 3, 2, 10, 2, '#c9a24e'); R(g, 5, 0, 6, 2, '#c9a24e'); P(g, 1, 13, '#d8b45e'); P(g, 14, 13, '#d8b45e'); });
  o.laundry = mk(32, 24, g => { R(g, 1, 4, 2, 19, '#6b4423'); R(g, 29, 4, 2, 19, '#6b4423'); R(g, 2, 5, 28, 1, '#ccc'); [['#f0f0e8', 5, 8], ['#9fc0e0', 12, 10], ['#f0f0e8', 19, 7], ['#e8c0c0', 24, 9]].forEach(([c, x, h]) => { R(g, x, 6, 5, h, c); R(g, x, 6 + h - 1, 5, 1, shade(c, -.2)); }); E(g, 16, 22, 15, 1.5, 'rgba(0,0,0,.2)'); });
  o.boulder = mk(32, 26, g => { E(g, 16, 23, 15, 3, 'rgba(0,0,0,.3)'); E(g, 16, 15, 15, 10, '#7f7c75'); E(g, 13, 12, 10, 7, '#9a978e'); E(g, 10, 9, 5, 3, '#b4b1a8'); R(g, 18, 18, 8, 1, '#625f58'); R(g, 22, 12, 1, 5, '#625f58'); P(g, 6, 18, '#5f7a3c'); P(g, 7, 19, '#5f7a3c'); P(g, 25, 8, '#5f7a3c'); });
  // 성문 누각 (가운데 두 칸이 통로)
  o.gatetower = mk(96, 74, g => {
    const B = 74; // 아래
    R(g, 0, B - 34, 32, 34, '#8c897f'); R(g, 64, B - 34, 32, 34, '#8c897f');
    for (let y = B - 34; y < B; y += 4) { R(g, 0, y, 32, 1, '#a19e94'); R(g, 64, y, 32, 1, '#a19e94'); R(g, 0, y + 3, 32, 1, '#64625b'); R(g, 64, y + 3, 32, 1, '#64625b'); }
    R(g, 32, B - 34, 32, 12, '#8c897f'); for (let x = 32; x < 64; x++) { const a = Math.sqrt(Math.max(0, 1 - Math.pow((x - 47.5) / 16, 2))) * 8; R(g, x, B - 22 - a, 1, a + 1, '#8c897f'); }
    for (let x = 33; x < 63; x++) { const a = Math.sqrt(Math.max(0, 1 - Math.pow((x - 47.5) / 15, 2))) * 7; P(g, x, Math.round(B - 22 - a), '#55534c'); }
    R(g, 31, B - 22, 2, 22, '#55534c'); R(g, 63, B - 22, 2, 22, '#55534c');
    // 누각
    R(g, 6, B - 38, 84, 4, '#6e6b63'); R(g, 6, B - 38, 84, 1, '#a19e94');
    R(g, 12, B - 56, 72, 18, '#efe6cf'); for (let x = 12; x < 84; x += 12) R(g, x, B - 56, 3, 18, '#a33a2a'); R(g, 81, B - 56, 3, 18, '#a33a2a');
    R(g, 12, B - 44, 72, 2, '#7a2a1a'); for (let x = 16; x < 82; x += 4) R(g, x, B - 43, 1, 4, '#7a2a1a');
    R(g, 12, B - 58, 72, 3, '#3f7a5e'); for (let x = 13; x < 84; x += 3) P(g, x, B - 57, (x % 2) ? '#e0c040' : '#c0392b');
    for (let y = 0; y < 16; y++) { const inset = Math.round((1 - y / 16) * 18) + 2; R(g, inset, y, 96 - inset * 2, 1, y < 2 ? '#2e323a' : '#4a505c'); for (let x = inset + 1; x < 96 - inset - 1; x += 3) P(g, x, y, '#3a3f4a'); if (y % 5 === 4) R(g, inset, y, 96 - inset * 2, 1, '#5c6370'); }
    R(g, 0, 15, 96, 2, '#2e323a'); R(g, 0, 12, 3, 3, '#2e323a'); R(g, 93, 12, 3, 3, '#2e323a'); P(g, 0, 11, '#2e323a'); P(g, 95, 11, '#2e323a'); for (let x = 2; x < 94; x += 3) P(g, x, 16, '#7a8090');
    R(g, 40, B - 54, 16, 7, '#3a2a1a'); R(g, 41, B - 53, 14, 5, '#e0c040');
  });
  o.palacegate = mk(128, 84, g => { // 왕궁 문 (닫힘)
    const B = 84; R(g, 0, B - 40, 128, 40, '#8c897f'); for (let y = B - 40; y < B; y += 4) { R(g, 0, y, 128, 1, '#a19e94'); R(g, 0, y + 3, 128, 1, '#64625b'); }
    R(g, 44, B - 30, 40, 30, '#7a2a1a'); R(g, 46, B - 28, 17, 28, '#9a3a24'); R(g, 65, B - 28, 17, 28, '#9a3a24'); for (let y = B - 24; y < B; y += 6) for (let x = 49; x < 82; x += 5) P(g, x, y, '#e0c040'); R(g, 63, B - 28, 2, 28, '#4a1a10');
    R(g, 10, B - 44, 108, 4, '#6e6b63'); R(g, 16, B - 64, 96, 20, '#efe6cf'); for (let x = 16; x < 112; x += 12) R(g, x, B - 64, 3, 20, '#a33a2a');
    R(g, 16, B - 66, 96, 3, '#3f7a5e'); for (let x = 17; x < 112; x += 3) P(g, x, B - 65, (x % 2) ? '#e0c040' : '#c0392b');
    for (let y = 0; y < 20; y++) { const inset = Math.round((1 - y / 20) * 22) + 2; R(g, inset, y, 128 - inset * 2, 1, y < 2 ? '#2e323a' : '#4a505c'); for (let x = inset + 1; x < 128 - inset - 1; x += 3) P(g, x, y, '#3a3f4a'); if (y % 5 === 4) R(g, inset, y, 128 - inset * 2, 1, '#5c6370'); }
    R(g, 0, 19, 128, 2, '#2e323a'); R(g, 0, 15, 3, 4, '#2e323a'); R(g, 125, 15, 3, 4, '#2e323a');
    R(g, 52, B - 62, 24, 8, '#3a2a1a'); R(g, 53, B - 61, 22, 6, '#e0c040');
  });
  o.cornertower = mk(32, 52, g => { const B = 52; R(g, 2, B - 34, 28, 34, '#8c897f'); for (let y = B - 34; y < B; y += 4) { R(g, 2, y, 28, 1, '#a19e94'); R(g, 2, y + 3, 28, 1, '#64625b'); } R(g, 4, B - 46, 24, 12, '#efe6cf'); R(g, 4, B - 46, 3, 12, '#a33a2a'); R(g, 25, B - 46, 3, 12, '#a33a2a'); R(g, 13, B - 42, 6, 6, '#3a2a1a');
    for (let y = 0; y < 10; y++) { const inset = Math.round((1 - y / 10) * 9) + 1; R(g, inset, y, 32 - inset * 2, 1, y < 2 ? '#2e323a' : '#4a505c'); } R(g, 0, 9, 32, 2, '#2e323a'); P(g, 0, 8, '#2e323a'); P(g, 31, 8, '#2e323a'); });
  o.pavilion = mk(48, 50, g => { // 정자
    E(g, 24, 47, 23, 3, 'rgba(0,0,0,.3)'); R(g, 2, 38, 44, 8, '#8d877c'); R(g, 2, 38, 44, 2, '#aaa497'); R(g, 4, 34, 40, 5, '#9a6b3a'); R(g, 4, 34, 40, 1, '#b9854e');
    [6, 18, 28, 39].forEach(x => R(g, x, 17, 3, 18, '#a33a2a')); R(g, 4, 30, 40, 2, '#7a2a1a'); for (let x = 6; x < 42; x += 3) R(g, x, 32, 1, 2, '#7a2a1a');
    R(g, 4, 15, 40, 3, '#3f7a5e'); for (let x = 5; x < 44; x += 3) P(g, x, 16, (x % 2) ? '#e0c040' : '#c0392b');
    for (let y = 0; y < 15; y++) { const inset = Math.round((1 - y / 15) * 15); R(g, inset, y, 48 - inset * 2, 1, y < 2 ? '#2e323a' : '#4a505c'); for (let x = inset + 1; x < 48 - inset - 1; x += 3) P(g, x, y, '#3a3f4a'); }
    R(g, 0, 14, 48, 2, '#2e323a'); R(g, 0, 11, 2, 3, '#2e323a'); R(g, 46, 11, 2, 3, '#2e323a'); R(g, 22, 0, 4, 2, '#e0c040');
  });
  o.portal = [0, 1, 2, 3].map(f => mk(16, 16, g => { const a = f * Math.PI / 2; for (let i = 0; i < 8; i++) { const r2 = 5 + Math.sin(a + i) * 1.2, an = a / 2 + i * Math.PI / 4; P(g, Math.round(8 + Math.cos(an) * r2), Math.round(9 + Math.sin(an) * r2 * .6), i % 2 ? '#fff6b0' : '#ffd34d'); } E(g, 8, 9, 3, 1.5, 'rgba(255,230,120,.45)'); }));

  o.arch = mk(48, 30, g => { E(g, 24, 27, 22, 3, 'rgba(0,0,0,.3)'); E(g, 24, 17, 21, 12, '#7f7c75'); E(g, 22, 14, 16, 9, '#9a978e'); E(g, 18, 10, 7, 4, '#b4b1a8');
    E(g, 24, 22, 7.5, 8, '#3a332b'); E(g, 24, 23, 6, 7, '#120d09'); R(g, 18, 23, 12, 7, '#120d09'); R(g, 16, 28, 16, 2, '#3a332b');
    [[8, 16], [38, 14], [12, 22], [36, 22], [28, 8]].forEach(([x, y]) => { R(g, x, y, 4, 1, '#625f58'); P(g, x, y - 1, '#c4c1b8'); }); P(g, 6, 24, '#5f7a3c'); P(g, 41, 25, '#5f7a3c'); P(g, 30, 6, '#5f7a3c'); });
  // 3칸짜리 성문 누각
  o.gatetower3 = mk(112, 76, g => {
    const B = 76, gw = 48, L = 32; R(g, 0, B - 34, L, 34, '#8c897f'); R(g, L + gw, B - 34, L, 34, '#8c897f');
    for (let y = B - 34; y < B; y += 4) { R(g, 0, y, L, 1, '#a19e94'); R(g, L + gw, y, L, 1, '#a19e94'); R(g, 0, y + 3, L, 1, '#64625b'); R(g, L + gw, y + 3, L, 1, '#64625b'); }
    R(g, L, B - 34, gw, 10, '#8c897f'); for (let x = L; x < L + gw; x++) { const a = Math.sqrt(Math.max(0, 1 - Math.pow((x - L - gw / 2 + .5) / (gw / 2), 2))) * 9; R(g, x, B - 24 - a, 1, a + 1, '#8c897f'); P(g, x, Math.round(B - 24 - a), '#55534c'); }
    R(g, L - 1, B - 24, 2, 24, '#55534c'); R(g, L + gw - 1, B - 24, 2, 24, '#55534c');
    R(g, 6, B - 38, 100, 4, '#6e6b63'); R(g, 6, B - 38, 100, 1, '#a19e94');
    R(g, 12, B - 57, 88, 19, '#efe6cf'); for (let x = 12; x < 100; x += 11) R(g, x, B - 57, 3, 19, '#a33a2a'); R(g, 97, B - 57, 3, 19, '#a33a2a');
    R(g, 12, B - 44, 88, 2, '#7a2a1a'); for (let x = 16; x < 98; x += 4) R(g, x, B - 43, 1, 4, '#7a2a1a');
    R(g, 12, B - 59, 88, 3, '#3f7a5e'); for (let x = 13; x < 100; x += 3) P(g, x, B - 58, (x % 2) ? '#e0c040' : '#c0392b');
    for (let y = 0; y < 17; y++) { const inset = Math.round((1 - y / 17) * 22) + 2; R(g, inset, y, 112 - inset * 2, 1, y < 2 ? '#2e323a' : '#4a505c'); for (let x = inset + 1; x < 112 - inset - 1; x += 3) P(g, x, y, '#3a3f4a'); if (y % 5 === 4) R(g, inset, y, 112 - inset * 2, 1, '#5c6370'); }
    R(g, 0, 16, 112, 2, '#2e323a'); R(g, 0, 13, 3, 3, '#2e323a'); R(g, 109, 13, 3, 3, '#2e323a'); P(g, 0, 12, '#2e323a'); P(g, 111, 12, '#2e323a'); for (let x = 2; x < 110; x += 3) P(g, x, 17, '#7a8090');
    R(g, 46, B - 55, 20, 8, '#3a2a1a'); R(g, 47, B - 54, 18, 6, '#e0c040');
  });
  // 옆 성문 망루 (세로 성벽용)
  o.sidetower = mk(24, 50, g => { const B = 50; R(g, 2, B - 28, 20, 28, '#8c897f'); for (let y = B - 28; y < B; y += 4) { R(g, 2, y, 20, 1, '#a19e94'); R(g, 2, y + 3, 20, 1, '#64625b'); } R(g, 3, B - 40, 18, 12, '#efe6cf'); R(g, 3, B - 40, 2, 12, '#a33a2a'); R(g, 19, B - 40, 2, 12, '#a33a2a'); R(g, 9, B - 37, 6, 6, '#3a2a1a');
    for (let y = 0; y < 11; y++) { const inset = Math.round((1 - y / 11) * 7) + 1; R(g, inset, y, 24 - inset * 2, 1, y < 2 ? '#2e323a' : '#4a505c'); } R(g, 0, 10, 24, 2, '#2e323a'); P(g, 0, 9, '#2e323a'); P(g, 23, 9, '#2e323a'); });
  o.ruin = mk(32, 26, g => { E(g, 16, 24, 15, 2, 'rgba(0,0,0,.3)'); R(g, 2, 14, 28, 10, '#8d877c'); R(g, 4, 6, 3, 10, '#5a2a1a'); R(g, 24, 9, 3, 7, '#5a2a1a'); R(g, 8, 10, 14, 6, '#c8bfa8'); R(g, 12, 12, 5, 4, '#2a2018'); for (let i = 0; i < 6; i++) R(g, 3 + i * 5, 11 + (i % 2) * 2, 4, 2, '#4a505c'); P(g, 20, 8, '#3f7a28'); R(g, 6, 20, 4, 1, '#5f7a3c'); });
  o.tomb = mk(32, 22, g => { E(g, 16, 20, 15, 2, 'rgba(0,0,0,.25)'); E(g, 16, 13, 14, 8, '#4f8a30'); E(g, 14, 11, 9, 5, '#5e9c3b'); R(g, 13, 17, 6, 4, '#8d8a83'); R(g, 13, 17, 6, 1, '#a7a49b'); });
  o.deadtree = mk(16, 30, g => { E(g, 8, 28, 6, 2, 'rgba(0,0,0,.3)'); R(g, 7, 10, 3, 19, '#4a3a2a'); R(g, 3, 8, 5, 2, '#4a3a2a'); R(g, 2, 4, 2, 5, '#4a3a2a'); R(g, 10, 12, 4, 2, '#4a3a2a'); R(g, 13, 7, 2, 6, '#4a3a2a'); R(g, 8, 3, 2, 8, '#4a3a2a'); P(g, 1, 3, '#4a3a2a'); P(g, 15, 6, '#4a3a2a'); });
  o.waterfall = [0, 1].map(f => mk(32, 48, g => { R(g, 4, 0, 24, 40, '#5d9be0'); for (let y = 0; y < 40; y++) for (let x = 4; x < 28; x += 3) if ((y + x + f * 3) % 7 < 2) P(g, x + (y % 2), y, '#e6f3fc'); E(g, 16, 42, 14, 5, '#e6f3fc'); E(g, 16, 42, 10, 3, '#b8dcf6'); }));
}
