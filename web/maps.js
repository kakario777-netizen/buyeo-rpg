// 부여전기 — 큰 맵 만들기 (바닥 글자 설명은 tiles.js 위쪽)
class MapB {
  constructor(id, w, h, fill = '.') {
    this.id = id; this.name = WORLD[id] ? WORLD[id].name : id; this.w = w; this.h = h;
    this.g = Array.from({ length: h }, () => Array(w).fill(fill));
    this.objSolid = Array.from({ length: h }, () => Array(w).fill(0));
    this.shade = Array.from({ length: h }, () => Array(w).fill(0));
    this.objs = []; this.blds = []; this.npcs = []; this.exits = []; this.spawns = []; this.locks = []; this.zones = []; this.gates = {};
    this.fx = 'none';
  }
  in(x, y) { return x >= 0 && y >= 0 && x < this.w && y < this.h; }
  set(x, y, c) { if (this.in(x, y)) this.g[y][x] = c; }
  get(x, y) { return this.in(x, y) ? this.g[y][x] : 'W'; }
  rect(x, y, w, h, c, only) { for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) if (!only || only.includes(this.get(x + i, y + j))) this.set(x + i, y + j, c); }
  frame(x, y, w, h, c) { for (let i = 0; i < w; i++) { this.set(x + i, y, c); this.set(x + i, y + h - 1, c); } for (let j = 0; j < h; j++) { this.set(x, y + j, c); this.set(x + w - 1, y + j, c); } }
  blob(cx, cy, rx, ry, c, r, only) { for (let y = Math.floor(cy - ry - 1); y <= cy + ry + 1; y++) for (let x = Math.floor(cx - rx - 1); x <= cx + rx + 1; x++) { const d = Math.pow((x - cx) / rx, 2) + Math.pow((y - cy) / ry, 2); if (d <= 1 + (r ? (r() - .5) * .35 : 0) && (!only || only.includes(this.get(x, y)))) this.set(x, y, c); } }
  // 길: 물 위면 다리, 절벽·바위는 뚫음
  road(pts, w = 2) { this.path(pts, w, (x, y) => { const c = this.get(x, y); if (c === '~' || c === '=') return '='; if ('Kos.*g,hr'.includes(c)) return ','; return null; }); }
  path(pts, w, c, only) {
    for (let k = 0; k < pts.length - 1; k++) {
      const [x0, y0] = pts[k], [x1, y1] = pts[k + 1], n = Math.max(Math.abs(x1 - x0), Math.abs(y1 - y0)) || 1;
      for (let s = 0; s <= n; s++) { const x = Math.round(x0 + (x1 - x0) * s / n), y = Math.round(y0 + (y1 - y0) * s / n);
        for (let j = 0; j < w; j++) for (let i = 0; i < w; i++) { const xx = x + i, yy = y + j; if (!this.in(xx, yy)) continue;
          if (typeof c === 'function') { const v = c(xx, yy); if (v) { this.set(xx, yy, v); this.clearObj(xx, yy); } } else if (!only || only.includes(this.get(xx, yy))) this.set(xx, yy, c); } }
    }
  }
  clearObj(x, y) { if (this.objs.some(o => o.x === x && o.y === y && o.w === 1)) { this.objs = this.objs.filter(o => !(o.x === x && o.y === y && o.w === 1)); this.objSolid[y][x] = 0; } }
  free(x, y) { return this.in(x, y) && !this.objSolid[y][x] && !SOLID_TILES[this.g[y][x]] && !this.npcs.some(n => n.x === x && n.y === y) && !this.objs.some(o => o.y === y && x >= o.x && x < o.x + o.w); }
  obj(kind, x, y) {
    const d = OBJ_DEF[kind] || {}, w = d.w || 1, h = d.h || 1;
    this.objs.push({ kind, x, y, w });
    if (d.solid) for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) if (this.in(x + i, y - j)) this.objSolid[y - j][x + i] = 1;
  }
  tree(x, y, r, kind) { if (!'.*g'.includes(this.get(x, y)) || !this.free(x, y)) return; const v = r(); this.obj(kind === 'dark' ? (v < .75 ? 'pine2' : 'oak') : kind === 'oak' ? (v < .7 ? 'oak' : 'pine') : (v < .55 ? 'pine' : v < .9 ? 'oak' : 'pine2'), x, y); }
  bld(key, x, y, w, h, label) { this.blds.push({ key, x, y, w, h, label }); for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) if (this.in(x + i, y + j)) { this.objSolid[y + j][x + i] = 1; this.shade[y + j][x + i] = 1; } }
  areaFree(x, y, w, h) { for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) { const c = this.get(x + i, y + j); if (!'.*g'.includes(c) || !this.free(x + i, y + j)) return false; } return true; }
  npc(id, x, y, dir = 0) { this.npcs.push({ id, x, y, dir }); }
  exit(x, y, to, tx, ty, dir) { this.exits.push({ x, y, to, tx, ty, dir }); }
  lock(x, y, msg) { this.locks.push({ x, y, msg }); }
  solid(x, y) { return !this.in(x, y) || !!SOLID_TILES[this.g[y][x]] || !!this.objSolid[y][x]; }
  nearKind(x, y, d, chars) { for (let j = -d; j <= d; j++) for (let i = -d; i <= d; i++) if (chars.includes(this.get(x + i, y + j))) return true; return false; }
  fixReach(sx, sy, r) {
    const seen = Array.from({ length: this.h }, () => Array(this.w).fill(0)); const q = [[sx, sy]]; seen[sy][sx] = 1;
    while (q.length) { const [x, y] = q.pop(); for (const [dx, dy] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) { const nx = x + dx, ny = y + dy; if (this.in(nx, ny) && !seen[ny][nx] && !this.solid(nx, ny)) { seen[ny][nx] = 1; q.push([nx, ny]); } } }
    for (let y = 0; y < this.h; y++) for (let x = 0; x < this.w; x++) if (!seen[y][x] && !this.solid(x, y) && '.*g'.includes(this.g[y][x])) this.tree(x, y, r, 'dark');
    this.npcs = this.npcs.filter(n => seen[n.y] && seen[n.y][n.x]);
    return seen;
  }
  // 출입구 (3칸): side N/S/E/W, pos = 가장자리 따라 가운데 좌표
  gate(side, pos) {
    const t = [], a = [];
    for (let i = -1; i <= 1; i++) {
      if (side === 'N') { t.push([pos + i, 0]); a.push([pos + i, 1]); } if (side === 'S') { t.push([pos + i, this.h - 1]); a.push([pos + i, this.h - 2]); }
      if (side === 'W') { t.push([0, pos + i]); a.push([1, pos + i]); } if (side === 'E') { t.push([this.w - 1, pos + i]); a.push([this.w - 2, pos + i]); }
    }
    [...t, ...a].forEach(([x, y]) => { this.set(x, y, ','); this.clearObj(x, y); });
    this.gates[side] = { tiles: t, arrive: a, dir: { N: 0, S: 3, W: 2, E: 1 }[side], pos };
  }
  finish() { for (let y = 0; y < this.h; y++) for (let x = 0; x < this.w; x++) if ('WK'.includes(this.g[y][x])) this.shade[y][x] = 1; this.objRows = Array.from({ length: this.h }, () => []); this.objs.forEach(o => { if (this.in(o.x, o.y)) this.objRows[o.y].push(o); }); return this; }
}

// 부드러운 잡음 (숲 밀도 등)
function noise2(seed, scale) {
  const G = new Map(); const at = (i, j) => { const k = i * 7919 + j * 31 + 100000; if (!G.has(k)) G.set(k, rng(seed * 131 + k)()); return G.get(k); };
  const sm = t => t * t * (3 - 2 * t);
  return (x, y) => { const fx = x / scale, fy = y / scale, i = Math.floor(fx), j = Math.floor(fy), u = sm(fx - i), v = sm(fy - j); return at(i, j) * (1 - u) * (1 - v) + at(i + 1, j) * u * (1 - v) + at(i, j + 1) * (1 - u) * v + at(i + 1, j + 1) * u * v; };
}
// 구불구불한 선
function wiggle(pts, r, amp, step = 6) {
  const out = []; for (let k = 0; k < pts.length - 1; k++) { const [x0, y0] = pts[k], [x1, y1] = pts[k + 1], n = Math.max(1, Math.round(Math.hypot(x1 - x0, y1 - y0) / step)); for (let s = 0; s < n; s++) { const t = s / n, e = s === 0 ? 0 : amp; out.push([Math.round(x0 + (x1 - x0) * t + (r() - .5) * 2 * e), Math.round(y0 + (y1 - y0) * t + (r() - .5) * 2 * e)]); } }
  out.push(pts[pts.length - 1]); return out;
}

// ═════════════ 성읍 ═════════════
const CH_KEYS = [3, 4, 5].flatMap(w => [0, 1, 2, 3].map(i => ['ch' + w + '_' + i, w]));
function makeTown(id, W, H, seed, cfg) {
  const m = new MapB(id, W, H), r = rng(seed), M = 4; m.fx = 'petals';
  const cx = W >> 1, cy = H >> 1, L = M, Rt = W - M - 1, Tp = M, Bt = H - M - 2;
  const nz = noise2(seed + 1, 5);
  // 성벽
  m.rect(L, Tp, Rt - L + 1, 2, 'W'); m.rect(L, Bt, Rt - L + 1, 2, 'W'); m.rect(L, Tp, 1, Bt - Tp + 2, 'W'); m.rect(Rt, Tp, 1, Bt - Tp + 2, 'W');
  // 큰길 + 순환로
  m.rect(cx - 1, 0, 3, H, ','); m.rect(0, cy - 1, W, 3, ',');
  m.rect(L + 1, Tp + 2, Rt - L - 1, 1, ','); m.rect(L + 1, Bt - 1, Rt - L - 1, 1, ','); m.rect(L + 1, Tp + 2, 1, Bt - Tp - 2, ','); m.rect(Rt - 1, Tp + 2, 1, Bt - Tp - 2, ',');
  ['N', 'S', 'W', 'E'].forEach(s => m.gate(s, s === 'N' || s === 'S' ? cx : cy));
  m.obj('gatetower3', cx - 3, Tp + 1); m.obj('gatetower3', cx - 3, Bt + 1);
  m.obj('sidetower', L, cy - 2); m.obj('sidetower', L, cy + 3); m.obj('sidetower', Rt, cy - 2); m.obj('sidetower', Rt, cy + 3);
  m.obj('cornertower', L, Tp + 1); m.obj('cornertower', Rt - 1, Tp + 1); m.obj('cornertower', L, Bt + 1); m.obj('cornertower', Rt - 1, Bt + 1);
  // 성 밖 숲
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) { const out = x < L || x > Rt || y < Tp || y > Bt + 1; if (!out || m.g[y][x] !== '.') continue; if (m.nearKind(x, y, 1, ',')) continue; const v = r(); if (v < .45 + nz(x, y) * .35) m.tree(x, y, r); else if (v < .75) m.set(x, y, r() < .5 ? 'g' : '*'); }
  // 광장
  const px0 = cx - 9, py0 = cy - 7; m.rect(px0, py0, 19, 15, 'p');
  m.obj('well', cx - 5, cy - 4); m.obj('pagoda', cx + 5, cy - 4); m.obj('pagoda', cx - 5, cy + 5); m.obj('well', cx + 5, cy + 5);
  [[px0, py0], [px0 + 18, py0], [px0, py0 + 14], [px0 + 18, py0 + 14]].forEach(([x, y], i) => m.obj(i % 2 ? 'banner_b' : 'banner_r', x, y));
  // 골목으로 구역 나누기
  const xs = [L + 2], ys = [Tp + 2];
  for (let x = L + 2 + 14; x < cx - 3; x += 14) xs.push(x); xs.push(cx - 2, cx + 2); for (let x = cx + 2 + 14; x < Rt - 3; x += 14) xs.push(x); xs.push(Rt - 1);
  for (let y = Tp + 2 + 11; y < cy - 3; y += 11) ys.push(y); ys.push(cy - 2, cy + 2); for (let y = cy + 2 + 11; y < Bt - 3; y += 11) ys.push(y); ys.push(Bt - 1);
  xs.forEach(x => { if (x > L + 2 && x < Rt - 1 && Math.abs(x - cx) > 2) m.rect(x, Tp + 3, 1, Bt - Tp - 4, ','); });
  ys.forEach(y => { if (y > Tp + 2 && y < Bt - 1 && Math.abs(y - cy) > 2) m.rect(L + 2, y, Rt - L - 3, 1, ','); });
  const blocks = [];
  for (let i = 0; i < xs.length - 1; i++) for (let j = 0; j < ys.length - 1; j++) {
    const x0 = xs[i] + 1, x1 = xs[i + 1] - 1, y0 = ys[j] + 1, y1 = ys[j + 1] - 1; if (x1 - x0 < 5 || y1 - y0 < 4) continue;
    const plaza = !(x1 < px0 - 1 || x0 > px0 + 19 || y1 < py0 - 1 || y0 > py0 + 15);
    blocks.push({ x0, x1, y0, y1, cx: (x0 + x1) / 2, cy: (y0 + y1) / 2, type: plaza ? 'plaza' : null });
  }
  const pick = (tx, ty, type) => { let best = null, bd = 1e9; blocks.forEach(b => { if (b.type) return; const d = Math.hypot(b.cx - tx, b.cy - ty); if (d < bd) { bd = d; best = b; } }); if (best) best.type = type; };
  cfg.blocks(cx, cy).forEach(([tx, ty, type]) => pick(tx, ty, type));
  blocks.forEach(b => TOWN_BLOCK[b.type || 'house'](m, b, r, cfg));
  (cfg.gateNpcs || []).forEach(([id, side]) => { if (side === 'N') m.npc(id, cx - 2, Tp + 3); if (side === 'E') m.npc(id, Rt - 1, cy - 2, 1); if (side === 'S') m.npc(id, cx + 2, Bt - 1, 3); if (side === 'W') m.npc(id, L + 1, cy + 2, 2); });
  m.start = { x: cx, y: cy + 3, dir: 0 };
  m.zones = [{ y0: 0, y1: 999, name: m.name }];
  m.blocks = blocks;
  return m;
}
function placeHouses(m, b, r) {
  const rows = [b.y1 - 2]; if (b.y1 - b.y0 >= 7) rows.unshift(b.y0);
  rows.forEach(y => { let x = b.x0 + (r() < .5 ? 0 : 1); while (x <= b.x1 - 2) { let key, w; if (r() < .12) { w = r() < .5 ? 4 : 5; key = 'gw' + w; } else { [key, w] = CH_KEYS[Math.floor(r() * CH_KEYS.length)]; } if (x + w - 1 > b.x1) { x++; continue; } if (m.areaFree(x, y, w, 3)) m.bld(key, x, y, w, 3); x += w + 1 + (r() < .4 ? 1 : 0); } });
}
function yardDecor(m, b, r, p = .1) { const kinds = ['jars', 'haystack', 'chicken', 'firewood', 'bush', 'stones', '*', '*', 'g', 'tree']; for (let y = b.y0; y <= b.y1; y++) for (let x = b.x0; x <= b.x1; x++) { if (m.get(x, y) !== '.' || !m.free(x, y) || r() > p) continue; const k = kinds[Math.floor(r() * kinds.length)]; if (k === '*' || k === 'g') m.set(x, y, k); else if (k === 'tree') m.tree(x, y, r); else m.obj(k, x, y); } }
const VILLAGERS = ['v_child', 'v_farmer', 'v_woman', 'v_elder', 'v_merchant'];
function addVillager(m, b, r, id) { for (let k = 0; k < 30; k++) { const x = b.x0 + Math.floor(r() * (b.x1 - b.x0 + 1)), y = b.y0 + Math.floor(r() * (b.y1 - b.y0 + 1)); if (m.free(x, y)) { m.npc(id || VILLAGERS[Math.floor(r() * VILLAGERS.length)], x, y); return; } } }
function shopBuilding(m, b, key, w, npc) { const x = Math.round(b.cx - w / 2), y = b.y0 + 1; m.bld(key, x, y, w, 3); if (npc) m.npc(npc, x + (w >> 1), y + 3); return { x, y, w }; }
function walled(m, b) { m.rect(b.x0, b.y0, b.x1 - b.x0 + 1, b.y1 - b.y0 + 1, 'p'); m.frame(b.x0, b.y0, b.x1 - b.x0 + 1, b.y1 - b.y0 + 1, 'D'); const gx = Math.round(b.cx); m.rect(gx - 1, b.y1, 3, 1, 'p'); return gx; }
function guildBlock(m, b, key, npc, flag) { const gx = walled(m, b); m.bld(key, gx - 2, b.y0 + 1, 5, 3); m.npc(npc, gx, b.y0 + 5); m.obj(flag, b.x0 + 1, b.y0 + 1); m.obj(flag, b.x1 - 1, b.y0 + 1); }

const TOWN_BLOCK = {
  plaza(m, b, r) { for (let y = b.y0; y <= b.y1; y++) for (let x = b.x0; x <= b.x1; x++) if (m.get(x, y) === '.') { const v = r(); if (v < .08) m.tree(x, y, r, 'oak'); else if (v < .2) m.set(x, y, '*'); } },
  house(m, b, r) { placeHouses(m, b, r); if (r() < .3 && m.areaFree(b.x0, b.y0 + 4, 2, 1)) m.obj('laundry', b.x0, b.y0 + 4); yardDecor(m, b, r, .09); if (r() < .45) addVillager(m, b, r); },
  gov(m, b, r, cfg) { const gx = walled(m, b); const big = b.x1 - b.x0 >= 10; m.bld(big ? 'hallbig' : 'hall', gx - (big ? 4 : 3), b.y0 + 1, big ? 8 : 6, 3); m.npc(cfg.chief || 'chief', gx, b.y0 + 5); m.obj('banner_r', b.x0 + 1, b.y0 + 1); m.obj('banner_r', b.x1 - 1, b.y0 + 1); m.obj('pagoda', b.x0 + 2, b.y1 - 2); m.obj('pagoda', b.x1 - 2, b.y1 - 2); m.npc('v_guard', gx + 2, b.y1 - 1); },
  market(m, b, r) { const st = ['stall_r', 'stall_b', 'stall_g']; [b.y0 + 1, b.y1].forEach(y => { for (let x = b.x0; x <= b.x1 - 1; x += 3) if (m.areaFree(x, y, 2, 1)) m.obj(st[Math.floor(r() * 3)], x, y); }); for (let x = b.x0; x <= b.x1; x++) for (let y = b.y0 + 2; y <= b.y1 - 1; y++) if (m.get(x, y) === '.') m.set(x, y, ','); addVillager(m, b, r, 'v_merchant'); addVillager(m, b, r, 'v_merchant'); addVillager(m, b, r); },
  tavern(m, b, r, cfg) { shopBuilding(m, b, 'inn', 6, cfg.jumo || 'jumo'); m.obj('jars', b.x0, b.y0 + 2); m.obj('jars', b.x1, b.y0 + 2); m.obj('firewood', b.x1, b.y1); yardDecor(m, b, r, .06); addVillager(m, b, r); },
  smith(m, b, r) { shopBuilding(m, b, 'smith', 5, 'smith'); m.obj('cart', b.x0, b.y1); m.obj('firewood', b.x1, b.y0 + 2); m.obj('firewood', b.x1, b.y1); yardDecor(m, b, r, .05); },
  tailor(m, b, r) { const s = shopBuilding(m, b, 'tailor', 4, 'tailor'); if (m.areaFree(s.x + 5, s.y + 2, 2, 1)) m.obj('laundry', s.x + 5, s.y + 2); yardDecor(m, b, r, .06); },
  storage(m, b, r) { shopBuilding(m, b, 'storage', 4, 'storage'); m.obj('haystack', b.x0, b.y0 + 1); m.obj('haystack', b.x0 + 1, b.y0 + 2); m.obj('cart', b.x1 - 1, b.y1); yardDecor(m, b, r, .06); },
  shrine(m, b, r) { m.bld('shrine', b.x0 + 1, b.y0 + 1, 3, 3); m.npc('shrine', b.x0 + 2, b.y0 + 4); m.obj('bigtree', Math.round(b.cx) + 1, b.y0 + 4); m.obj('pagoda', b.x0 + 1, b.y1); m.obj('pagoda', b.x1, b.y1); m.obj('sotdae', b.x1, b.y0 + 1); m.obj('stones', Math.round(b.cx), b.y1); for (let y = b.y0; y <= b.y1; y++) for (let x = b.x0; x <= b.x1; x++) if (m.get(x, y) === '.' && r() < .15) m.set(x, y, '*'); },
  park(m, b, r) { m.blob(b.cx + 1, b.cy - .5, (b.x1 - b.x0) / 2 - 2, (b.y1 - b.y0) / 2 - 1.5, '~', r); for (let k = 0; k < 5; k++) { const x = b.x0 + 2 + Math.floor(r() * (b.x1 - b.x0 - 3)), y = b.y0 + 2 + Math.floor(r() * (b.y1 - b.y0 - 3)); if (m.get(x, y) === '~') m.obj('lily', x, y); }
    if (m.areaFree(b.x0, b.y1 - 1, 3, 2)) m.obj('pavilion', b.x0, b.y1); for (let y = b.y0; y <= b.y1; y++) for (let x = b.x0; x <= b.x1; x++) { if (m.get(x, y) !== '.' || !m.free(x, y)) continue; if (m.nearKind(x, y, 1, '~') && r() < .2) m.obj('reeds', x, y); else if (r() < .08) m.tree(x, y, r, 'oak'); else if (r() < .2) m.set(x, y, '*'); } addVillager(m, b, r, 'v_elder'); },
  field(m, b, r) { m.rect(b.x0 + 1, b.y0 + 1, b.x1 - b.x0 - 1, b.y1 - b.y0 - 1, r() < .5 ? 'h' : 'r'); if (m.get(Math.round(b.cx), Math.round(b.cy)) === 'h') m.obj('scarecrow', Math.round(b.cx), Math.round(b.cy)); m.obj('haystack', b.x0, b.y0); m.obj('haystack', b.x1, b.y1); addVillager(m, b, r, 'v_farmer'); },
  grove(m, b, r) { for (let y = b.y0; y <= b.y1; y++) for (let x = b.x0; x <= b.x1; x++) { if (m.get(x, y) !== '.') continue; const v = r(); if (v < .3) m.tree(x, y, r); else if (v < .45) m.set(x, y, 'g'); else if (v < .55) m.set(x, y, '*'); } },
  guild_warrior(m, b) { guildBlock(m, b, 'guild_warrior', 'm_warrior', 'banner_r'); m.obj('scarecrow', b.x0 + 1, b.y1 - 1); m.obj('scarecrow', b.x1 - 1, b.y1 - 1); },
  guild_rogue(m, b) { guildBlock(m, b, 'guild_rogue', 'm_rogue', 'banner_b'); m.obj('jars', b.x0 + 1, b.y1 - 1); m.obj('jars', b.x1 - 1, b.y1 - 1); },
  guild_mage(m, b) { guildBlock(m, b, 'guild_mage', 'm_mage', 'banner_r'); m.obj('torch', b.x0 + 1, b.y1 - 1); m.obj('torch', b.x1 - 1, b.y1 - 1); },
  guild_priest(m, b) { guildBlock(m, b, 'guild_priest', 'm_priest', 'banner_b'); m.obj('pagoda', b.x0 + 1, b.y1 - 1); m.obj('pagoda', b.x1 - 1, b.y1 - 1); },
};

// ═════════════ 부여 성읍 — 원작 부여성 배치를 따라 그림 (146×156) ═════════════
function makeBuyeo() {
  const W = 146, H = 156, m = new MapB('buyeo', W, H), r = rng(111); m.fx = 'petals';
  const nz = noise2(121, 7), nz2 = noise2(131, 3);
  // ── 남쪽 강과 선착장
  m.path(wiggle([[0, 149], [40, 148], [76, 150], [110, 148], [145, 149]], r, 1, 6), 3, '~');
  for (let y = 140; y < H; y++) for (let x = 0; x < W; x++) if (m.get(x, y) === '.' && m.nearKind(x, y, 1, '~') && nz2(x, y) > .4) m.set(x, y, 's');
  // ── 큰길: 북 진입로 → 왕궁 둘레 → 광장 → 남쪽 선착장 / 서쪽 통로 ↔ 동쪽 출구
  m.rect(72, 0, 3, 20, ','); m.path([[52, 19], [94, 19]], 3, ','); m.path([[52, 19], [52, 60]], 3, ','); m.path([[92, 19], [92, 60]], 3, ',');
  m.path([[52, 59], [94, 59]], 3, ','); m.rect(72, 60, 3, 86, ','); m.rect(0, 86, W, 3, ',');
  m.rect(62, 58, 23, 14, 'p'); // 왕궁 앞 광장
  // ── 왕궁 (돌 성벽 + 큰 기와 전각)
  m.rect(56, 24, 33, 2, 'W'); m.rect(56, 55, 33, 2, 'W'); m.rect(56, 24, 1, 33, 'W'); m.rect(88, 24, 1, 33, 'W');
  m.rect(57, 26, 31, 29, 'p'); m.rect(72, 55, 3, 2, 'p');
  m.obj('gatetower3', 70, 56); m.obj('cornertower', 56, 25); m.obj('cornertower', 87, 25); m.obj('cornertower', 56, 56); m.obj('cornertower', 87, 56);
  m.bld('palace', 67, 46, 12, 4, '부여 왕궁'); m.lock(73, 50, '왕궁 안 — 아직 들어갈 수 없어요 (나중 빌드)'); m.lock(72, 50, '왕궁 안 — 아직 들어갈 수 없어요 (나중 빌드)'); m.lock(74, 50, '왕궁 안 — 아직 들어갈 수 없어요 (나중 빌드)');
  m.bld('hallside', 59, 40, 4, 3); m.bld('hallside', 83, 40, 4, 3); m.bld('gw5', 60, 28, 5, 3); m.bld('gw5', 81, 28, 5, 3);
  m.bld('hallside', 59, 33, 4, 3); m.bld('hallside', 83, 33, 4, 3); m.bld('gw4', 66, 26, 4, 3); m.bld('gw4', 77, 26, 4, 3);
  for (let x = 58; x <= 87; x += 3) { m.tree(x, 44, r, 'oak'); } m.rect(57, 44, 31, 1, '.', ['p']); for (let x = 58; x <= 87; x += 3) m.tree(x, 44, r, 'oak'); m.rect(71, 44, 5, 1, 'p');
  m.blob(73, 37, 5, 2.5, '~', r); m.obj('lily', 71, 37); m.obj('lily', 75, 36); m.obj('pavilion', 78, 41);
  [[63, 51], [83, 51], [66, 37], [80, 44]].forEach(([x, y]) => m.obj('pagoda', x, y)); [[58, 27], [86, 27], [58, 53], [86, 53]].forEach(([x, y]) => m.tree(x, y, r, 'oak'));
  [[65, 53], [81, 53], [70, 45], [76, 45]].forEach(([x, y], i) => m.obj(i % 2 ? 'banner_b' : 'banner_r', x, y));
  m.npc('chief', 73, 52); m.npc('v_guard', 70, 54); m.npc('v_guard', 76, 54);
  // 광장 장식
  m.obj('well', 66, 66); m.obj('well', 80, 66); m.obj('pagoda', 64, 61); m.obj('pagoda', 82, 61); [[62, 58], [84, 58], [62, 71], [84, 71]].forEach(([x, y], i) => m.obj(i % 2 ? 'banner_b' : 'banner_r', x, y));
  // ── 골목 (건물마다 이어지는 구불구불한 길)
  const lanes = [
    [[52, 30], [38, 28], [28, 30]],                // 전사의 길
    [[38, 28], [42, 30]], [[28, 30], [31, 42]],    // 사슴굴·초보 사냥터
    [[52, 58], [40, 58], [31, 59]], [[31, 59], [20, 54], [11, 51]],   // 좌성황 → 감옥
    [[31, 59], [33, 48]],                          // 돼지굴
    [[92, 32], [110, 36], [126, 38]], [[126, 38], [132, 25]],        // 술사의 길 → 경마장
    [[92, 58], [110, 59], [125, 60]], [[125, 60], [129, 49]], [[125, 60], [127, 76], [127, 86]], // 우성황·전갈굴·무한장
    [[73, 10], [86, 14], [88, 26]], [[86, 14], [103, 13], [103, 23]], // 유령굴·흑령굴
    [[16, 86], [15, 79]],                          // 쥐굴
    // 남서 장거리
    [[30, 88], [29, 106], [28, 140]], [[12, 106], [50, 106]], [[12, 128], [48, 129]], [[29, 140], [20, 141]], [[29, 141], [41, 146]],
    [[33, 106], [34, 122]],
    // 남쪽 가운데
    [[73, 103], [62, 103]], [[73, 122], [54, 123]], [[56, 123], [58, 136], [64, 137]], [[73, 131], [83, 131]], [[83, 131], [88, 143]],
    [[69, 93], [73, 93]],
    // 남동 주택가
    [[74, 102], [96, 103], [110, 107], [122, 108]], [[96, 103], [99, 113], [96, 122], [96, 131]], [[99, 113], [112, 127]], [[112, 127], [124, 140]],
    [[110, 107], [118, 120], [130, 128], [140, 128]], [[118, 120], [135, 115], [140, 104]], [[122, 108], [138, 96], [140, 89]],
  ];
  lanes.forEach(p => m.road(wiggle(p, r, 1, 5), 2));
  // ── 동굴 입구 (작은 바위 언덕)
  const cave = (x, y, name) => { m.blob(x + .5, y - 2.5, 5.5, 3.2, 'K', r, ['.', '*', 'g', 's']); m.rect(x - 3, y - 3, 7, 4, 'K'); [[-6, -3], [6, -2], [-5, 0], [5, 0], [0, -6], [-3, -6], [3, -6]].forEach(([dx, dy]) => m.tree(x + dx, y + dy, r, 'dark')); m.set(x, y, 'C'); m.lock(x, y, `${name} — 아직 들어갈 수 없어요 (나중 빌드)`); m.rect(x - 1, y + 1, 3, 1, 's'); m.obj('torch', x - 1, y + 1); m.obj('torch', x + 1, y + 1); m.clearObj(x, y + 1); m.set(x, y + 1, ','); m.set(x, y + 2, ','); };
  [[16, 77, '쥐굴'], [33, 45, '돼지굴'], [43, 27, '사슴굴'], [88, 24, '유령굴'], [103, 21, '흑령굴'], [129, 46, '전갈굴'], [111, 125, '자호굴'], [99, 111, '물망동'], [124, 142, '여우굴'], [41, 143, '곰굴'], [19, 140, '인형굴']].forEach(([x, y, n]) => cave(x, y, n));
  // 사냥터 입구 (울타리 문)
  const huntGate = (x, y, name) => { m.set(x - 1, y, 'F'); m.set(x + 1, y, 'F'); m.set(x - 2, y, 'F'); m.set(x + 2, y, 'F'); m.lock(x, y, `${name} — 아직 열리지 않았어요 (나중 빌드)`); m.obj('sign', x - 3, y + 1); };
  // ── 이름 있는 건물 (원작 위치를 따라감)
  const B = (key, x, y, w, label, npc, h = 3) => { if (!m.areaFree(x, y, w, h)) { for (let j = y; j < y + h; j++) for (let i = x; i < x + w; i++) { if (!',p=~WKC'.includes(m.get(i, j))) m.set(i, j, '.'); m.objs = m.objs.filter(o => !(o.x === i && o.y === j)); m.objSolid[j][i] = 0; } } m.bld(key, x, y, w, h, label); if (npc) m.npc(npc, x + (w >> 1), y + h); };
  B('guild_warrior', 24, 22, 5, '전사의 길', 'm_warrior'); m.obj('banner_r', 23, 25); m.obj('banner_r', 29, 25); m.obj('scarecrow', 21, 27); m.obj('scarecrow', 32, 27);
  B('guild_mage', 124, 30, 5, '술사의 길', 'm_mage'); m.obj('torch', 123, 33); m.obj('torch', 129, 33);
  B('guild_rogue', 19, 81, 5, '도적의 길', 'm_rogue'); m.obj('banner_b', 18, 84); m.obj('banner_b', 24, 84);
  B('guild_priest', 94, 96, 5, '도사의 길', 'm_priest'); m.obj('pagoda', 93, 99); m.obj('pagoda', 99, 99);
  B('shrine', 28, 52, 3, '좌성황', 'shrine'); m.obj('bigtree', 32, 55); m.obj('sotdae', 27, 55);
  B('shrine', 124, 53, 3, '우성황'); m.obj('bigtree', 120, 56); m.obj('sotdae', 127, 56); m.npc('v_elder', 125, 57);
  B('jail', 6, 44, 6, '감옥'); m.npc('v_guard', 9, 48);
  B('smith', 16, 99, 5, '쇠돌네 대장간', 'smith');
  B('ch4_1', 34, 101, 4, '연화네 주막', 'jumo'); B('ch4_2', 39, 101, 4, '연화 언니네'); B('ch4_3', 44, 101, 4, '연화 이모네');
  m.obj('jars', 48, 103); m.obj('jars', 33, 103);
  B('tailor', 17, 115, 4, '고운이네 포목점', 'tailor'); B('armory', 16, 123, 5, '돌쇠네 갑옷점'); B('ch4_0', 36, 125, 4, '복이네 푸줏간');
  B('storage', 22, 99, 4, '창고', 'storage');
  B('theater', 26, 138, 6, '소극장');
  B('gw5', 64, 99, 5, '혼례청'); B('haunted', 67, 118, 5, '흉가'); m.obj('deadtree', 66, 121); m.obj('deadtree', 72, 121);
  B('ch5_1', 53, 119, 5, '장인의 집'); B('ch3_2', 56, 132, 3, '방물장수 집'); B('ch3_3', 61, 132, 3, '재봉사 집');
  B('hallside', 80, 127, 4, '영혼사'); B('gw5', 94, 118, 5, '기원'); B('ch5_0', 94, 127, 5, '놀이방'); B('ch4_3', 86, 139, 4, '비밀 세작의 집');
  B('gw5', 119, 103, 5, '궁사 수련원'); m.obj('scarecrow', 117, 106); m.obj('scarecrow', 125, 106);
  B('hallside', 124, 71, 4, '무한장'); B('stable', 129, 18, 6, '경마장');
  // 원작에서 각각 문(포탈)인 자리는 잠금 메시지
  [['guild_warrior', 26, 25], ['guild_mage', 126, 33], ['guild_rogue', 21, 84], ['guild_priest', 96, 99]].forEach(() => { });
  huntGate(31, 40, '초보 사냥터'); huntGate(68, 94, '초급 사냥터'); huntGate(33, 121, '왕초보 사냥터');
  // ── 선착장 (남쪽 강) + 다리
  m.rect(74, 146, 3, 10, '='); for (let y = 140; y < H; y++) for (let x = 74; x <= 76; x++) if (m.get(x, y) !== '~' && m.get(x, y) !== '=') m.set(x, y, ',');
  for (let y = 138; y < H; y++) for (let x = 74; x <= 76; x++) if (m.get(x, y) === '~') m.set(x, y, '=');
  m.rect(77, 147, 6, 2, '=', ['~']); m.obj('cart', 70, 145); m.obj('jars', 79, 145); m.obj('haystack', 68, 145);
  // ── 출입구
  m.gate('N', 73); m.gate('W', 87); m.gate('E', 87); m.gate('S', 75);
  m.npc('gate', 70, 3); m.npc('gate2', 142, 84, 1); m.obj('jangseung', 70, 1); m.obj('jangseung', 76, 1); m.obj('jangseung', 1, 84); m.obj('jangseung', 1, 90); m.obj('jangseung', 144, 84); m.obj('jangseung', 144, 90);
  // ── 집: 동네마다 길을 따라 줄지어, 뒤로 돌담
  const zones = [[8, 92, 52, 140, .95], [50, 92, 71, 140, .8], [76, 92, 90, 140, .8], [78, 92, 142, 142, .95], [4, 62, 61, 86, .75], [86, 62, 141, 86, .75], [6, 22, 52, 61, .5], [94, 22, 140, 61, .5], [6, 5, 140, 22, .3]];
  const zoneOf = (x, y) => zones.find(z => x >= z[0] && x <= z[2] && y >= z[1] && y <= z[3]);
  const isRoad = (x, y) => m.get(x, y) === ',';
  for (let y = 6; y < 142; y++) {
    let x = 3;
    while (x < W - 4) {
      const z = zoneOf(x, y); if (!z || !isRoad(x, y) || !isRoad(x + 1, y) || m.get(x, y - 1) !== '.') { x++; continue; }
      // 이 길을 따라 집 한 줄
      const row = []; let cx2 = x;
      while (cx2 < W - 4 && isRoad(cx2, y) && zoneOf(cx2, y) === z) {
        const gw = r() < .12, w = gw ? 4 + (r() < .5 ? 1 : 0) : 3 + Math.floor(r() * 3), key = gw ? 'gw' + w : CH_KEYS.filter(k => k[1] === w)[Math.floor(r() * 4)][0];
        let ok = true; for (let i = 0; i < w; i++) if (!isRoad(cx2 + i, y)) ok = false;
        if (ok && r() < z[4] && m.areaFree(cx2, y - 4, w, 4) && m.areaFree(cx2 - 1, y - 5, w + 2, 1)) { m.bld(key, cx2, y - 4, w, 3); row.push([cx2, w]); cx2 += w + 1; }
        else { if (row.length) break; cx2++; }
      }
      if (row.length >= 2) { // 돌담: 뒤쪽 + 양옆
        const x0 = row[0][0] - 1, x1 = row[row.length - 1][0] + row[row.length - 1][1];
        for (let i = x0; i <= x1; i++) if (m.areaFree(i, y - 5, 1, 1)) m.set(i, y - 5, 'D');
        [x0, x1].forEach(i => { for (let j = y - 4; j <= y - 2; j++) if (m.areaFree(i, j, 1, 1)) m.set(i, j, 'D'); });
        // 집 사이 빈칸에 장독·장작
        row.slice(1).forEach(([hx]) => { if (r() < .5 && m.areaFree(hx - 1, y - 2, 1, 1)) m.obj(r() < .5 ? 'jars' : 'firewood', hx - 1, y - 2); });
        if (r() < .4) addVillager(m, { x0: row[0][0], x1: x1 - 1, y0: y - 1, y1: y - 1 }, r);
      }
      x = Math.max(x + 1, cx2);
    }
  }
  // 굽은 골목가에도 집 (한두 채씩, 길을 바라보게)
  for (let y = 6; y < 142; y++) for (let x = 4; x < W - 4; x++) {
    const z = zoneOf(x, y); if (!z || !isRoad(x, y) || r() > z[4] * .55) continue;
    const gw = r() < .1, w = gw ? 4 : 3 + Math.floor(r() * 3), key = gw ? 'gw4' : CH_KEYS.filter(k => k[1] === w)[Math.floor(r() * 4)][0], hx = x - (w >> 1);
    if (m.get(x, y - 1) === '.' && m.areaFree(hx - 1, y - 5, w + 2, 5)) { m.bld(key, hx, y - 4, w, 3); if (r() < .5 && m.areaFree(hx + w + 1, y - 2, 1, 1)) m.obj(['jars', 'haystack', 'firewood'][Math.floor(r() * 3)], hx + w + 1, y - 2); }
    else if (m.get(x, y + 1) === '.' && m.areaFree(hx - 1, y + 1, w + 2, 6)) { m.bld(key, hx, y + 2, w, 3); }
    else if (m.get(x - 1, y) === '.' && m.areaFree(x - w - 2, y - 2, w + 2, 5)) { m.bld(key, x - w - 1, y - 2, w, 3); }
    else if (m.get(x + 1, y) === '.' && m.areaFree(x + 1, y - 2, w + 2, 5)) { m.bld(key, x + 2, y - 2, w, 3); }
  }
  // 텃밭: 동네 뒤편에 몇 군데
  for (let k = 0; k < 18; k++) { const x = 6 + Math.floor(r() * (W - 14)), y = 6 + Math.floor(r() * 130), w = 5 + Math.floor(r() * 4), h = 3 + Math.floor(r() * 2); if (m.areaFree(x - 1, y - 1, w + 2, h + 2) && m.nearKind(x + (w >> 1), y + (h >> 1), 6, 'D') && !(x > 52 && x < 96 && y < 74)) { m.rect(x, y, w, h, r() < .7 ? 'h' : 'r'); if (r() < .5) m.obj('scarecrow', x + (w >> 1), y + (h >> 1)); m.obj('haystack', x + w, y); } }
  // ── 나무: 가장자리 숲, 숲 덩어리, 큰길 가로수 (외톨이 나무는 없앰)
  const roadside = new Set();
  const lineTrees = (pts) => pts.forEach(([x, y]) => { if (m.areaFree(x, y, 1, 1)) { m.tree(x, y, r, 'oak'); roadside.add(x + ',' + y); } });
  const av = []; for (let y = 74; y < 140; y += 3) { av.push([70, y], [76, y]); } for (let x = 4; x < W - 4; x += 3) { if (x > 60 && x < 86) continue; av.push([x, 84], [x, 90]); }
  for (let y = 22; y < 58; y += 3) { av.push([49, y], [96, y]); } for (let x = 52; x < 95; x += 3) av.push([x, 17]); lineTrees(av);
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
    if (!'.'.includes(m.g[y][x]) || !m.free(x, y)) continue; const f = nz(x, y), e = Math.min(x, y, W - 1 - x) < 3 + f * 6;
    if (m.nearKind(x, y, 1, ',p=CD')) continue;
    if (e) m.tree(x, y, r, f > .5 ? 'dark' : null);
    else if (f > .66 && r() < .75) m.tree(x, y, r, f > .78 ? 'dark' : null);
    else if (f > .6 && r() < .2) m.obj('bush', x, y);
  }
  const isTree = (x, y) => m.objs.some(o => o.x === x && o.y === y && ['pine', 'pine2', 'oak'].includes(o.kind));
  const lonely = m.objs.filter(o => ['pine', 'pine2', 'oak'].includes(o.kind) && !roadside.has(o.x + ',' + o.y) && Math.min(o.x, o.y, W - 1 - o.x) > 8 && ![[1, 0], [-1, 0], [0, 1], [0, -1], [1, 1], [-1, -1], [1, -1], [-1, 1]].some(([dx, dy]) => isTree(o.x + dx, o.y + dy)));
  lonely.forEach(o => { m.objs.splice(m.objs.indexOf(o), 1); m.objSolid[o.y][o.x] = 0; });
  // 꽃밭·풀숲은 덩어리로
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) { if (m.g[y][x] !== '.' || !m.free(x, y)) continue; const q = nz2(x, y); if (q > .74) m.set(x, y, '*'); else if (q < .17) m.set(x, y, 'g'); }
  for (let y = 136; y < H; y++) for (let x = 0; x < W; x++) if (m.g[y][x] === '~' && r() < .03) m.obj('lily', x, y); else if ('.s'.includes(m.get(x, y)) && m.free(x, y) && m.nearKind(x, y, 1, '~') && r() < .08) m.obj('reeds', x, y);
  // 마을 사람
  [[70, 64, 'v_child'], [77, 68, 'v_merchant'], [40, 107, 'v_merchant'], [25, 110, 'v_woman'], [60, 90, 'v_farmer'], [100, 108, 'v_woman'], [115, 130, 'v_child'], [130, 120, 'v_elder'], [45, 70, 'v_farmer'], [110, 75, 'v_child'], [80, 110, 'v_merchant']].forEach(([x, y, id]) => { for (let k = 0; k < 12; k++) { const xx = x + (k % 4) - 1, yy = y + (k >> 2) - 1; if (m.free(xx, yy)) { m.npc(id, xx, yy); break; } } });
  m.fixReach(73, 1, r);
  m.start = { x: 73, y: 74, dir: 3 };
  m.zones = [{ y0: 0, y1: 22, name: '부여 성읍 · 북쪽 진입로' }, { y0: 23, y1: 57, name: '부여 성읍 · 왕궁' }, { y0: 58, y1: 91, name: '부여 성읍' }, { y0: 92, y1: 137, name: '부여 성읍 · 남쪽 마을' }, { y0: 138, y1: 999, name: '부여 성읍 · 선착장' }];
  return m;
}

function makeGungnae() {
  const m = makeTown('gungnae', 96, 96, 404, {
    blocks: (cx, cy) => [[cx - 16, cy - 16, 'guild_warrior'], [cx + 16, cy - 16, 'guild_rogue'], [cx - 16, cy + 16, 'guild_mage'], [cx + 16, cy + 16, 'guild_priest'],
      [cx - 9, cy - 38, 'gov'], [cx + 9, cy + 27, 'tavern'], [cx - 9, cy + 27, 'market'], [cx + 30, cy - 5, 'market'], [cx - 30, cy + 5, 'park'], [cx + 30, cy + 38, 'field'], [cx - 37, cy - 38, 'grove'], [cx + 37, cy - 38, 'grove']],
    jumo: 'g_jumo', chief: 'v_guard', gateNpcs: [['v_guard', 'W']],
  });
  // 북문 = 왕궁 문 (닫힘)
  const cx = m.w >> 1; m.objs = m.objs.filter(o => !(o.kind === 'gatetower3' && o.y < 10)); m.obj('palacegate', cx - 4, 5);
  [-1, 0, 1].forEach(i => { for (let y = 0; y < 4; y++) m.set(cx + i, y, 'p'); m.set(cx + i, 4, 'W'); m.set(cx + i, 5, 'W'); m.lock(cx + i, 5, '왕궁 문 — 아직 닫혀 있어요 (나중 빌드)'); });
  m.rect(cx - 7, 0, 15, 4, 'p'); delete m.gates.N;
  return m;
}

// ═════════════ 사냥터 ═════════════
function makeField(id, W, H, seed, cfg) {
  const m = new MapB(id, W, H), r = rng(seed); m.fx = cfg.fx || 'leaves';
  const forest = noise2(seed + 7, cfg.forestScale || 9), deco = noise2(seed + 9, 4);
  (cfg.rivers || []).forEach(rv => m.path(wiggle(rv.pts, r, rv.amp || 2, 5), rv.w || 3, '~'));
  (cfg.lakes || []).forEach(([x, y, rx, ry]) => m.blob(x, y, rx, ry, '~', r));
  (cfg.marsh || []).forEach(([x, y, rx, ry]) => { for (let k = 0; k < rx * ry / 3; k++) m.blob(x + (r() - .5) * rx * 2, y + (r() - .5) * ry * 2, 1 + r() * 2, 1 + r() * 1.5, '~', r); });
  for (let y = 1; y < H - 1; y++) for (let x = 1; x < W - 1; x++) if (m.g[y][x] === '.' && m.nearKind(x, y, 1, '~') && deco(x, y) > .45) m.set(x, y, 's');
  (cfg.cliffs || []).forEach(cl => m.path(wiggle(cl.pts, r, cl.amp || 1, 4), cl.w || 3, 'K'));
  (cfg.fields || []).forEach(([x, y, w, h, c]) => m.rect(x, y, w, h, c || 'h', ['.', 's']));
  Object.entries(cfg.gates).forEach(([side, pos]) => m.gate(side, pos));
  const hub = cfg.hub;
  Object.values(m.gates).forEach(g => { const [ax, ay] = g.arrive[0]; m.road(wiggle([[ax, ay], hub], r, 3, 7), 2); m.rect(g.arrive[0][0], g.arrive[0][1], g.dir < 1 || g.dir > 2 ? 3 : 1, g.dir < 1 || g.dir > 2 ? 1 : 3, ','); });
  (cfg.roads || []).forEach(p => m.road(wiggle(p, r, 2, 6), 2));
  (cfg.caves || []).forEach(cv => { const [x, y] = cv.at; m.rect(x - 3, y - 2, 7, 3, 'K'); m.set(x, y, 'C'); m.lock(x, y, cv.msg); m.rect(x - 1, y + 1, 3, 2, 's'); m.obj('torch', x - 1, y + 1); m.obj('torch', x + 1, y + 1); m.road([[x, y + 2], [x, y + 3]], 1); if (cv.to) m.road(wiggle([[x, y + 3], cv.to], r, 1, 6), 1); });
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) { const e = Math.min(x, y, W - 1 - x, H - 1 - y); if (e < 3 && m.g[y][x] === '.') m.tree(x, y, r, cfg.dark ? 'dark' : null); }
  (cfg.landmarks || []).forEach(f => f(m, r));
  for (let y = 3; y < H - 3; y++) for (let x = 3; x < W - 3; x++) {
    if (m.g[y][x] !== '.' || !m.free(x, y) || m.nearKind(x, y, 1, ',=C')) continue;
    const f = forest(x, y), d = deco(x, y), v = r(), dens = Math.max(0, (f - (cfg.clear || .45)) * (cfg.dens || 1.6));
    if (v < dens) m.tree(x, y, r, cfg.treeKind ? cfg.treeKind(x, y) : null);
    else if (v < dens + .015) m.obj('bush', x, y); else if (v < dens + .022) m.obj('stump', x, y); else if (v < dens + .03) m.obj('mushroom', x, y);
    else if (v < dens + .036) m.set(x, y, 'o'); else if (d > .62) m.set(x, y, 'g'); else if (d < .25 && v < .5) m.set(x, y, '*');
  }
  for (let k = 0; k < W * H / 600; k++) { const x = 4 + Math.floor(r() * (W - 8)), y = 4 + Math.floor(r() * (H - 8)); if (m.areaFree(x, y, 2, 1) && !m.nearKind(x, y, 1, ',')) m.obj(r() < .5 ? 'log' : 'boulder', x, y); }
  for (let y = 1; y < H - 1; y++) for (let x = 1; x < W - 1; x++) { if (m.g[y][x] === '~' && r() < .025) m.obj('lily', x, y); else if ('.s'.includes(m.g[y][x]) && m.free(x, y) && m.nearKind(x, y, 1, '~') && r() < .08) m.obj('reeds', x, y); }
  const a = Object.values(m.gates)[0].arrive[1]; m.fixReach(a[0], a[1], r);
  m.spawns = cfg.spawns; m.zones = cfg.zones;
  return m;
}
function hamlet(x, y, npc) { return (m, r) => { for (let j = y - 1; j <= y + 10; j++) for (let i = x - 1; i <= x + 15; i++) if (!',=~K'.includes(m.get(i, j))) m.set(i, j, '.'); m.rect(x - 2, y + 4, 18, 2, ','); placeHouses(m, { x0: x, x1: x + 14, y0: y + 1, y1: y + 3 }, r); placeHouses(m, { x0: x, x1: x + 14, y0: y + 6, y1: y + 8 }, r); yardDecor(m, { x0: x - 1, x1: x + 15, y0: y - 1, y1: y + 10 }, r, .08); if (npc) m.npc(npc, x + 7, y + 4); m.npc('v_farmer', x + 2, y + 5); m.npc('v_child', x + 11, y + 5); }; }

function makeSolsup() {
  return makeField('solsup', 100, 90, 202, {
    gates: { S: 48 }, hub: [48, 52], dark: true, forestScale: 8, clear: .4, treeKind: (x, y) => y < 45 ? 'dark' : null,
    rivers: [{ pts: [[0, 46], [25, 40], [50, 47], [75, 41], [99, 47]], w: 3, amp: 2 }],
    cliffs: [{ pts: [[4, 17], [30, 14], [46, 17]], w: 3 }, { pts: [[53, 17], [72, 13], [96, 16]], w: 3 }],
    lakes: [[80, 70, 6, 4], [16, 26, 5, 3]],
    roads: [[[48, 52], [30, 32], [49, 24], [49, 8]], [[48, 52], [70, 32], [49, 24]], [[48, 52], [78, 64]]],
    caves: [{ at: [20, 66], msg: '토끼굴 — 아직 들어갈 수 없어요 (나중 빌드)', to: [40, 74] }],
    landmarks: [(m, r) => { m.blob(49, 8, 16, 5, 'g', r, ['.']); [[38, 6], [60, 7], [44, 4], [55, 10]].forEach(([x, y]) => m.obj('pagoda', x, y)); m.obj('sotdae', 46, 20); m.obj('sotdae', 52, 20); m.obj('sign', 51, 84); }],
    spawns: [{ mon: 'rabbit', n: 26, x: 4, y: 52, w: 92, h: 33 }, { mon: 'squirrel', n: 20, x: 4, y: 52, w: 92, h: 33 }, { mon: 'fox', n: 16, x: 4, y: 20, w: 92, h: 20 }, { mon: 'deer', n: 12, x: 4, y: 20, w: 92, h: 20 }, { mon: 'boar', n: 2, x: 30, y: 3, w: 40, h: 10 }],
    zones: [{ y0: 50, y1: 999, name: '솔숲 남쪽' }, { y0: 18, y1: 49, name: '개울 건너 북숲' }, { y0: 0, y1: 17, name: '멧돼지 언덕' }],
  });
}
function makeNamfield() {
  return makeField('namfield', 100, 80, 505, {
    gates: { N: 48 }, hub: [48, 34], fx: 'petals', forestScale: 11, clear: .58, dens: 1.2,
    rivers: [{ pts: [[99, 20], [70, 30], [64, 55], [72, 79]], w: 3, amp: 2 }],
    marsh: [[82, 62, 11, 8]], lakes: [[24, 58, 8, 5]],
    fields: [[30, 8, 14, 6, 'r'], [52, 8, 12, 6, 'r'], [30, 16, 10, 5, 'h'], [8, 30, 12, 8, 'r']],
    cliffs: [{ pts: [[4, 72], [22, 70], [34, 72]], w: 3 }],
    roads: [[[48, 34], [80, 50]], [[48, 34], [20, 45]], [[48, 34], [48, 62]]],
    caves: [{ at: [24, 72], msg: '여우굴 — 아직 들어갈 수 없어요 (나중 빌드)', to: [48, 76] }],
    landmarks: [hamlet(4, 40, 'v_elder'), (m, r) => { m.obj('scarecrow', 36, 12); m.obj('scarecrow', 58, 11); m.obj('jangseung', 45, 3); m.obj('jangseung', 52, 3); [[12, 20], [74, 72], [88, 30]].forEach(([x, y]) => m.areaFree(x, y, 2, 1) && m.obj('tomb', x, y)); }],
    spawns: [{ mon: 'rat', n: 20, x: 4, y: 4, w: 92, h: 30 }, { mon: 'rabbit', n: 14, x: 4, y: 20, w: 50, h: 45 }, { mon: 'snake', n: 14, x: 66, y: 45, w: 30, h: 30 }, { mon: 'wild_dog', n: 8, x: 4, y: 50, w: 50, h: 25 }],
    zones: [{ y0: 0, y1: 36, name: '남쪽 들판' }, { y0: 37, y1: 999, name: '남쪽 들판 · 늪지' }],
  });
}
function makeWesthill() {
  return makeField('westhill', 90, 100, 606, {
    gates: { E: 50 }, hub: [55, 50], forestScale: 7, clear: .35, dens: 1.9, dark: true, treeKind: () => 'dark',
    cliffs: [{ pts: [[4, 30], [30, 26], [50, 32], [72, 28]], w: 4 }, { pts: [[20, 70], [45, 66], [70, 72], [86, 68]], w: 4 }, { pts: [[10, 48], [28, 52]], w: 3 }],
    rivers: [{ pts: [[30, 0], [26, 20], [34, 45], [24, 70], [30, 99]], w: 2, amp: 2 }],
    roads: [[[55, 50], [40, 30], [30, 10]], [[55, 50], [50, 85], [20, 90]], [[55, 50], [12, 40]]],
    caves: [{ at: [64, 32], msg: '다람쥐굴 — 아직 들어갈 수 없어요 (나중 빌드)', to: [55, 42] }],
    landmarks: [(m, r) => {
      const hx = 14, hy = 84; for (let j = hy - 2; j <= hy + 5; j++) for (let i = hx - 2; i <= hx + 9; i++) if (!'~K'.includes(m.get(i, j))) m.set(i, j, 's');
      m.bld('haunted', hx, hy, 5, 3); m.lock(hx + 2, hy + 3, '흉가 — 문이 굳게 닫혀 있어요 (나중 빌드)'); m.obj('deadtree', hx - 1, hy + 4); m.obj('deadtree', hx + 6, hy + 4); m.obj('ruin', hx + 7, hy + 1);
      m.npc('hermit', 52, 52); m.obj('sign', 58, 48); m.obj('sotdae', 59, 53);
      for (let k = 0; k < 8; k++) { const x = 6 + Math.floor(r() * 30), y = 87 + Math.floor(r() * 8); if (m.free(x, y) && m.get(x, y) === '.') m.obj('deadtree', x, y); } }],
    spawns: [{ mon: 'squirrel', n: 18, x: 40, y: 34, w: 46, h: 30 }, { mon: 'deer', n: 8, x: 40, y: 34, w: 46, h: 30 }, { mon: 'wolf', n: 16, x: 4, y: 4, w: 82, h: 22 }, { mon: 'wolf', n: 8, x: 4, y: 34, w: 30, h: 30 }, { mon: 'bear', n: 1, x: 30, y: 78, w: 40, h: 16 }],
    zones: [{ y0: 31, y1: 66, name: '서쪽 산길' }, { y0: 0, y1: 30, name: '늑대 고개' }, { y0: 67, y1: 999, name: '반달곰 골짜기' }],
  });
}
function makeEastroad() {
  return makeField('eastroad', 150, 56, 303, {
    gates: { W: 28, E: 28 }, hub: [75, 28], forestScale: 10, clear: .5, dens: 1.4,
    rivers: [{ pts: [[100, 0], [96, 20], [103, 40], [98, 55]], w: 3, amp: 1 }],
    fields: [[8, 6, 12, 7, 'r'], [22, 6, 10, 7, 'r'], [8, 38, 12, 8, 'h'], [24, 40, 8, 6, 'r']],
    cliffs: [{ pts: [[45, 46], [65, 44], [80, 48]], w: 3 }],
    caves: [{ at: [62, 47], msg: '옛 무덤 동굴 — 아직 봉인되어 있어요 (나중 빌드)', to: [86, 50] }],
    landmarks: [(m, r) => {
      const x = 120, y = 18; for (let j = y - 1; j <= y + 5; j++) for (let i = x - 2; i <= x + 9; i++) if (!',=~'.includes(m.get(i, j))) m.set(i, j, '.');
      m.bld('inn', x, y, 6, 3); m.npc('r_jumo', x + 3, y + 3); m.obj('jars', x - 1, y + 2); m.obj('haystack', x + 7, y + 2); m.obj('cart', x + 7, y + 4); m.road([[x + 3, y + 4], [x + 3, 30]], 1);
      [[4, 25], [4, 31], [145, 25], [145, 31]].forEach(([x2, y2]) => m.obj('jangseung', x2, y2)); m.obj('scarecrow', 18, 10); [[50, 15], [140, 45], [85, 8]].forEach(([x2, y2]) => m.areaFree(x2, y2, 2, 1) && m.obj('tomb', x2, y2)); }],
    spawns: [{ mon: 'wild_dog', n: 22, x: 60, y: 3, w: 85, h: 50 }, { mon: 'rabbit', n: 12, x: 4, y: 3, w: 55, h: 50 }, { mon: 'rat', n: 8, x: 4, y: 3, w: 55, h: 50 }],
    zones: [{ y0: 0, y1: 999, name: '국내 가는 길' }],
  });
}

// 출입구끼리 잇기
function link(M, a, sa, b, sb) { const A = M[a].gates[sa], B = M[b].gates[sb]; A.tiles.forEach(([x, y], i) => M[a].exit(x, y, b, B.arrive[i][0], B.arrive[i][1], B.dir)); B.tiles.forEach(([x, y], i) => M[b].exit(x, y, a, A.arrive[i][0], A.arrive[i][1], A.dir)); }
function buildMaps() {
  const M = { buyeo: makeBuyeo(), solsup: makeSolsup(), namfield: makeNamfield(), westhill: makeWesthill(), eastroad: makeEastroad(), gungnae: makeGungnae() };
  link(M, 'buyeo', 'N', 'solsup', 'S'); link(M, 'buyeo', 'S', 'namfield', 'N'); link(M, 'buyeo', 'W', 'westhill', 'E'); link(M, 'buyeo', 'E', 'eastroad', 'W'); link(M, 'eastroad', 'E', 'gungnae', 'W');
  [['gungnae', 'S'], ['gungnae', 'E']].forEach(([id, s]) => M[id].gates[s].tiles.forEach(([x, y]) => M[id].lock(x, y, '이 문 밖은 아직 길이 없어요 (나중 빌드)')));
  Object.values(M).forEach(m => m.finish());
  return M;
}
