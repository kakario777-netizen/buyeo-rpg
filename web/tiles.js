// 부여전기 — 바닥 그리기 (이미지 텍스처 + 자연스러운 경계 마스크) 와 물체 정의
// 바닥 글자
//  .  풀        *  꽃       g  긴풀      ,  흙길      p  박석      h  밭     r  논     y  마당
//  s  모래      ~  물       =  나무다리   W  성벽      K  절벽      C  동굴입구
//  o  바위      F  울타리   D  돌담

const SOLID_TILES = { '~': 1, 'W': 1, 'K': 1, 'C': 1, 'o': 1, 'F': 1, 'r': 1, 'D': 1 };
const KIND = { 'y': 'yard', ',': 'road', '=': 'bridge', '~': 'water', 'p': 'pave', 'h': 'field', 'r': 'paddy', 's': 'sand' };
const JOIN = { yard: ['yard'], road: ['road', 'bridge', 'pave'], pave: ['pave', 'road'], water: ['water', 'bridge'], field: ['field'], paddy: ['paddy'], sand: ['sand', 'water', 'bridge'] };
const MARGIN = { yard: 0, road: 8, pave: 3, water: 6, field: 5, paddy: 5, sand: 9 };
// 경계선 색 (안쪽 d칸 / 바깥쪽 d칸) — [r,g,b,a]
const RIM = {
  road:  { in: [[70, 48, 20, .35], [70, 48, 20, .15]], out: [[30, 50, 15, .35], [30, 50, 15, .15]] },
  pave:  { in: [[40, 36, 30, .55], [255, 255, 240, .12]], out: [[30, 50, 15, .35]] },
  yard:  { in: [], out: [] },
  sand:  { in: [[150, 120, 70, .25]], out: [[30, 50, 15, .25]] },
  field: { in: [[60, 38, 20, .7], [60, 38, 20, .3]], out: [[30, 50, 15, .35]] },
  paddy: { in: [[110, 90, 60, 1], [140, 118, 80, 1], [110, 90, 60, .6]], out: [[30, 50, 15, .35]] },
  water: { in: [[235, 245, 255, .85], [190, 220, 245, .55], [120, 170, 220, .35], [0, 20, 60, .1]], out: [[210, 190, 140, 1], [196, 173, 116, 1], [170, 150, 100, 1], [60, 80, 40, .35]] },
};
const OBJ_DEF = {
  pine: { solid: 1 }, oak: { solid: 1 }, pine2: { solid: 1 }, bush: { solid: 1 }, stump: { solid: 1 }, log: { w: 2, solid: 1 },
  bigtree: { w: 2, solid: 1 }, mushroom: { flat: 1 }, reeds: {}, lily: { flat: 1 }, stones: { flat: 1 },
  jars: { solid: 1 }, haystack: { solid: 1 }, cart: { solid: 1 }, firewood: { solid: 1 }, chicken: {},
  stall_r: { w: 2, solid: 1 }, stall_b: { w: 2, solid: 1 }, stall_g: { w: 2, solid: 1 },
  pagoda: { solid: 1 }, jangseung: { solid: 1 }, sotdae: { solid: 1 }, banner_r: { solid: 1 }, banner_b: { solid: 1 },
  torch: { solid: 1 }, sign: { solid: 1 }, well: { solid: 1 }, totem: { solid: 1 }, scarecrow: { solid: 1 }, laundry: { w: 2, solid: 1 },
  gatetower: { w: 6, dy: 24 }, cornertower: { w: 2, dy: 24 }, pavilion: { w: 3, h: 2, solid: 1 }, boulder: { w: 2, solid: 1 },
  palacegate: { w: 8, dy: 24 }, gatetower3: { w: 7, dy: 24 }, arch: { w: 3, solid: 1 }, sidetower: { dy: 24 }, ruin: { w: 2, solid: 1 }, tomb: { w: 2, solid: 1 }, deadtree: { solid: 1 }, waterfall: { w: 2, flat: 1 },
};

function kindAt(map, x, y) { if (!map.in(x, y)) return map.edgeKind || 'grass'; return KIND[map.g[y][x]] || 'grass'; }

// ───────── 경계 마스크 (자연스러운 둥근·울퉁불퉁한 가장자리) ─────────
const MASK_CACHE = new Map();
function edgeMask(kind, m, v) {
  const key = kind + m + '_' + v; let c = MASK_CACHE.get(key); if (c) return c;
  const [N, E2, S2, Wd, NE, SE, SW, NW] = [1, 2, 4, 8, 16, 32, 64, 128].map(b => !!(m & b));
  const M = MARGIN[kind], P = 8, SZ = T + P * 2, r = rng(m * 131 + v * 977 + kind.charCodeAt(0) * 31 + kind.length * 7);
  const jit = []; for (let s = 0; s < 4; s++) { jit[s] = []; let cur = 0; for (let i = 0; i < SZ; i++) { if (i % 3 === 0 && r() < .5) cur = Math.max(-3, Math.min(3, cur + (r() < .5 ? -1 : 1))); jit[s][i] = cur; } }
  const J = (s, i) => jit[s][Math.max(0, Math.min(SZ - 1, i + P))] * (M > 2 ? 1 : .34);
  const L = T - 1, rr = 12, ic = M + 5;
  const ins = (px, py) => {
    if (py < 0 && !N) return false; if (py > L && !S2) return false; if (px < 0 && !Wd) return false; if (px > L && !E2) return false;
    if (px < 0 && py < 0) return NW; if (px > L && py < 0) return NE; if (px < 0 && py > L) return SW; if (px > L && py > L) return SE;
    if (!N && py < M + J(0, px)) return false; if (!S2 && py > L - M - J(2, px)) return false;
    if (!Wd && px < M + J(3, py)) return false; if (!E2 && px > L - M - J(1, py)) return false;
    const out = (cx, cy) => Math.hypot(px - cx, py - cy) > rr + .3;
    if (!N && !Wd && px < M + rr && py < M + rr && out(M + rr, M + rr)) return false;
    if (!N && !E2 && px > L - M - rr && py < M + rr && out(L - M - rr, M + rr)) return false;
    if (!S2 && !Wd && px < M + rr && py > L - M - rr && out(M + rr, L - M - rr)) return false;
    if (!S2 && !E2 && px > L - M - rr && py > L - M - rr && out(L - M - rr, L - M - rr)) return false;
    if (N && Wd && !NW && Math.hypot(px + .5, py + .5) < ic) return false;
    if (N && E2 && !NE && Math.hypot(T - px - .5, py + .5) < ic) return false;
    if (S2 && Wd && !SW && Math.hypot(px + .5, T - py - .5) < ic) return false;
    if (S2 && E2 && !SE && Math.hypot(T - px - .5, T - py - .5) < ic) return false;
    return true;
  };
  // 안/밖 판정 격자 + 경계까지 거리 (체스판 거리, 최대 5)
  const inn = new Uint8Array(SZ * SZ); for (let y = 0; y < SZ; y++) for (let x = 0; x < SZ; x++) inn[y * SZ + x] = ins(x - P, y - P) ? 1 : 0;
  const dist = new Uint8Array(SZ * SZ).fill(9);
  for (let y = 0; y < SZ; y++) for (let x = 0; x < SZ; x++) { const me = inn[y * SZ + x]; for (let d = 1; d <= 5; d++) { let hit = false; for (let j = -d; j <= d && !hit; j++) for (let i = -d; i <= d; i++) { if (Math.max(Math.abs(i), Math.abs(j)) !== d) continue; const xx = x + i, yy = y + j; if (xx < 0 || yy < 0 || xx >= SZ || yy >= SZ) continue; if (inn[yy * SZ + xx] !== me) { hit = true; break; } } if (hit) { dist[y * SZ + x] = d; break; } } }
  const mask = document.createElement('canvas'); mask.width = mask.height = T; const mg = mask.getContext('2d'); const md = mg.createImageData(T, T);
  const rim = document.createElement('canvas'); rim.width = rim.height = T; const rg = rim.getContext('2d'); const rd = rg.createImageData(T, T);
  const RC = RIM[kind];
  for (let y = 0; y < T; y++) for (let x = 0; x < T; x++) {
    const k = (y + P) * SZ + x + P, o = (y * T + x) * 4, i = inn[k], d = dist[k];
    if (i) md.data[o + 3] = 255;
    const list = i ? RC.in : RC.out, col = list[d - 1];
    if (col) { rd.data[o] = col[0]; rd.data[o + 1] = col[1]; rd.data[o + 2] = col[2]; rd.data[o + 3] = Math.round(col[3] * 255); }
  }
  mg.putImageData(md, 0, 0); rg.putImageData(rd, 0, 0);
  c = { mask, rim }; MASK_CACHE.set(key, c); return c;
}

// 텍스처를 세계 좌표에 맞춰 잘라 그림
function texBlit(g, name, wx, wy, dx, dy) {
  const tex = SPR.ground[name]; const tw = tex.width, th = tex.height, sx = ((wx * T) % tw + tw) % tw, sy = ((wy * T) % th + th) % th;
  g.drawImage(tex, sx, sy, T, T, dx, dy, T, T);
}
const TMP = (() => { const c = document.createElement('canvas'); c.width = c.height = T; return c; })(), TMPG = TMP.getContext('2d');
function drawGroundTile(g, map, x, y, dx, dy) {
  const c = map.g[y][x], v = (x * 7 + y * 13) % 4, k = KIND[c];
  // 바탕: 풀 (마당 옆 돌담은 마당 바탕)
  texBlit(g, c === 'D' && (kindAt(map, x, y - 1) === 'yard' || kindAt(map, x, y + 1) === 'yard' || kindAt(map, x - 1, y) === 'yard' || kindAt(map, x + 1, y) === 'yard') ? 'yard' : 'grass', x, y, dx, dy);
  if (k && k !== 'bridge') {
    const J = JOIN[k], at = (i, j) => J.includes(kindAt(map, x + i, y + j)) ? 1 : 0;
    const m = at(0, -1) | at(1, 0) << 1 | at(0, 1) << 2 | at(-1, 0) << 3 | at(1, -1) << 4 | at(1, 1) << 5 | at(-1, 1) << 6 | at(-1, -1) << 7;
    if (k === 'yard') { texBlit(g, 'yard', x, y, dx, dy); return; }
    const em = edgeMask(k, m, v);
    TMPG.globalCompositeOperation = 'source-over'; TMPG.clearRect(0, 0, T, T); texBlit(TMPG, k, x, y, 0, 0);
    TMPG.globalCompositeOperation = 'destination-in'; TMPG.drawImage(em.mask, 0, 0); TMPG.globalCompositeOperation = 'source-over';
    g.drawImage(TMP, dx, dy); g.drawImage(em.rim, dx, dy);
    return;
  }
  const t = SPR.tiles;
  const isC = (ch, i, j) => map.in(x + i, y + j) && map.g[y + j][x + i] === ch;
  switch (c) {
    case '=': { const run = (dx, dy) => { let n = 1; for (const sg of [1, -1]) { let i = 1; while (isC('=', dx * i * sg, dy * i * sg)) { n++; i++; } } return n; }; const rh = run(1, 0), rv = run(0, 1); const bd = map.bdir && map.bdir[x + ',' + y]; const vert = bd !== undefined ? bd : (rv > rh || (rv === rh && (isC(',', 0, -1) || isC(',', 0, 1)))); texBlit(g, 'water', x, y, dx, dy); g.drawImage(vert ? t.bridge_v : t.bridge_h, dx, dy); break; }
    case '*': g.drawImage(t['flower_' + (v % 3)], dx, dy); break;
    case 'g': g.drawImage(t['tallgrass_' + (v % 2)], dx, dy); break;
    case 'o': g.drawImage(t['rock_' + (v % 2)], dx, dy); break;
    case 'F': g.drawImage(t.fence, dx, dy); break;
    case 'C': g.drawImage(t.cave, dx, dy); break;
    case 'D': g.drawImage(t[`dwall_${+isC('D', 0, -1)}${+isC('D', 0, 1)}${+isC('D', -1, 0)}${+isC('D', 1, 0)}`], dx, dy); break;
    case 'W': { const isW = (i, j) => !map.in(x + i, y + j) ? j <= 0 : map.g[y + j][x + i] === 'W'; g.drawImage(t[`wall_${+isW(0, 1)}${+isW(0, -1)}${+isW(-1, 0)}${+isW(1, 0)}${(x + y) % 2}`], dx, dy); break; }
    case 'K': { const isK = (i, j) => map.in(x + i, y + j) && 'KC'.includes(map.g[y + j][x + i]); const f1 = !isK(0, 1), f2 = isK(0, 1) && !isK(0, 2), face = f1 || f2, lip = face && !(f1 && isK(0, -1));
      g.drawImage(t[`cliff_${+f1}${+f2}${+lip}${+isK(-1, 0)}${+isK(1, 0)}${x % 3}`], dx, dy); break; }
  }
}

// ───────── 바닥 덩어리 (16×16칸씩 미리 그려 둠) ─────────
const CHUNK = 16, CHUNK_CACHE = new Map(), CHUNK_MAX = 14;
function groundChunk(map, cx, cy) {
  const key = map.id + ':' + cx + ':' + cy; let c = CHUNK_CACHE.get(key);
  if (c) { CHUNK_CACHE.delete(key); CHUNK_CACHE.set(key, c); return c; }
  c = document.createElement('canvas'); c.width = c.height = CHUNK * T; const g = c.getContext('2d'); g.imageSmoothingEnabled = false;
  for (let j = 0; j < CHUNK; j++) for (let i = 0; i < CHUNK; i++) {
    const x = cx * CHUNK + i, y = cy * CHUNK + j; if (!map.in(x, y)) { g.fillStyle = '#1b2a1b'; g.fillRect(i * T, j * T, T, T); continue; }
    drawGroundTile(g, map, x, y, i * T, j * T);
    if (y > 0 && map.shade[y - 1][x] && !map.shade[y][x]) { const gr = g.createLinearGradient(0, j * T, 0, j * T + 20); gr.addColorStop(0, 'rgba(0,0,0,.32)'); gr.addColorStop(1, 'rgba(0,0,0,0)'); g.fillStyle = gr; g.fillRect(i * T, j * T, T, 20); }
  }
  CHUNK_CACHE.set(key, c); while (CHUNK_CACHE.size > CHUNK_MAX) CHUNK_CACHE.delete(CHUNK_CACHE.keys().next().value);
  return c;
}
