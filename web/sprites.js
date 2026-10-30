// 부여전기 — 도트 그림 (모두 코드로 그림, 외부 이미지 없음)
const T = 16; // 타일 크기(도트)

function mk(w, h, fn) { const c = document.createElement('canvas'); c.width = w; c.height = h; const g = c.getContext('2d'); fn(g); return c; }
function R(g, x, y, w, h, c) { g.fillStyle = c; g.fillRect(x, y, w, h); }
function P(g, x, y, c) { g.fillStyle = c; g.fillRect(x, y, 1, 1); }
function E(g, cx, cy, rx, ry, c) { g.fillStyle = c; for (let y = Math.floor(cy - ry); y <= cy + ry; y++) for (let x = Math.floor(cx - rx); x <= cx + rx; x++) { const dx = (x + .5 - cx) / rx, dy = (y + .5 - cy) / ry; if (dx * dx + dy * dy <= 1) g.fillRect(x, y, 1, 1); } }
function rng(seed) { let a = seed >>> 0; return () => { a |= 0; a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
function speck(g, r, n, cols, x0 = 0, y0 = 0, w = T, h = T) { for (let i = 0; i < n; i++) P(g, x0 + Math.floor(r() * w), y0 + Math.floor(r() * h), cols[Math.floor(r() * cols.length)]); }
function shade(hex, f) { const n = parseInt(hex.slice(1), 16); let r = n >> 16, gg = n >> 8 & 255, b = n & 255; const m = v => Math.max(0, Math.min(255, Math.round(f < 0 ? v * (1 + f) : v + (255 - v) * f))); return '#' + ((1 << 24) + (m(r) << 16) + (m(gg) << 8) + m(b)).toString(16).slice(1); }

const SPR = { tiles: {}, chars: {}, mons: {}, obj: {}, bld: {} };

// ───────── 건물 (초가집 / 기와집) ─────────
function chogaHouse(tw, th, opt = {}) {
  const W = tw * T, H = th * T + 8;
  return mk(W, H, g => {
    const wallTop = H - 20;
    // 돌 기단
    R(g, 1, H - 4, W - 2, 4, '#8d877c'); for (let x = 3; x < W; x += 6) R(g, x, H - 3, 1, 3, '#6a655c'); R(g, 1, H - 4, W - 2, 1, '#a7a196');
    // 흙벽 + 기둥
    R(g, 3, wallTop, W - 6, 16, opt.wall || '#e4d6b4'); R(g, 3, wallTop, W - 6, 2, '#6b4423');
    for (let x = 3; x < W - 3; x += 12) R(g, x, wallTop, 2, 16, '#6b4423'); R(g, W - 5, wallTop, 2, 16, '#6b4423');
    // 문
    const dx = Math.floor(W / 2) - 4; R(g, dx, wallTop + 3, 8, 13, '#5a3a1e'); R(g, dx + 1, wallTop + 4, 6, 11, '#7a5030'); for (let y = wallTop + 6; y < wallTop + 15; y += 3) R(g, dx + 1, y, 6, 1, '#5a3a1e'); R(g, dx + 3, wallTop + 4, 1, 11, '#5a3a1e');
    // 창
    if (W >= 48) { R(g, 7, wallTop + 5, 7, 6, '#5a3a1e'); R(g, 8, wallTop + 6, 5, 4, '#f0e6c8'); R(g, 10, wallTop + 6, 1, 4, '#5a3a1e'); R(g, W - 14, wallTop + 5, 7, 6, '#5a3a1e'); R(g, W - 13, wallTop + 6, 5, 4, '#f0e6c8'); R(g, W - 11, wallTop + 6, 1, 4, '#5a3a1e'); }
    // 초가 지붕 (둥근 볏짚)
    const rh = wallTop + 3;
    for (let y = 0; y < rh; y++) { const t2 = y / rh; const inset = Math.round(Math.max(0, (1 - Math.sin(Math.min(1, t2 * 1.6) * Math.PI / 2)) * W * .32)); R(g, inset, y, W - inset * 2, 1, y > rh - 4 ? '#a07e34' : '#c9a24e'); }
    for (let y = 3; y < rh - 3; y += 4) for (let x = (y % 8 ? 0 : 4); x < W; x += 8) { P(g, x, y, '#8a6a2a'); P(g, x + 1, y + 1, '#8a6a2a'); }
    R(g, 0, rh - 2, W, 2, '#8a6a2a'); for (let x = 1; x < W; x += 3) P(g, x, rh, '#a07e34');
    E(g, W / 2, 3, W * .18, 2.5, '#d8b45e');
    if (opt.flag) { R(g, W - 8, 0, 1, 10, '#4a2e17'); R(g, W - 7, 0, 6, 4, opt.flag); }
  });
}
function giwaHouse(tw, th, opt = {}) {
  const W = tw * T, H = th * T + 8;
  return mk(W, H, g => {
    const wallTop = H - 22;
    R(g, 0, H - 5, W, 5, '#8d877c'); R(g, 0, H - 5, W, 1, '#aaa497'); for (let x = 2; x < W; x += 7) R(g, x, H - 4, 1, 4, '#6a655c');
    R(g, 4, wallTop, W - 8, 17, '#f0ead8');
    for (let x = 4; x < W - 4; x += 14) R(g, x, wallTop, 3, 17, opt.pillar || '#a33a2a'); R(g, W - 7, wallTop, 3, 17, opt.pillar || '#a33a2a');
    R(g, 4, wallTop, W - 8, 3, '#3f7a5e'); for (let x = 5; x < W - 5; x += 4) P(g, x, wallTop + 1, '#e0c040');
    const dx = Math.floor(W / 2) - 6; R(g, dx, wallTop + 4, 12, 13, '#7a2a1a'); R(g, dx + 1, wallTop + 5, 4, 12, '#9a3a24'); R(g, dx + 7, wallTop + 5, 4, 12, '#9a3a24'); P(g, dx + 5, wallTop + 10, '#e0c040'); P(g, dx + 6, wallTop + 10, '#e0c040');
    // 기와 지붕 (처마 끝이 위로 들림)
    const rb = wallTop + 4, rh = Math.min(rb, 34), r0 = rb - rh; // 지붕 위쪽 시작
    for (let y = 0; y < rh; y++) {
      const t2 = y / rh, inset = Math.round((1 - t2) * W * .2) + (y < 4 ? 2 : 0), lift = Math.max(0, 3 - Math.round(t2 * 8));
      R(g, inset, r0 + y, W - inset * 2, 1, y < 3 ? '#2e323a' : '#4a505c');
      for (let x = inset + 1; x < W - inset - 1; x += 3) P(g, x, r0 + y, y < 3 ? '#2e323a' : '#3a3f4a');
      if (y % 5 === 4) R(g, inset, r0 + y, W - inset * 2, 1, '#5c6370');
    }
    // 용마루 양끝, 처마 끝 들림
    R(g, Math.round(W * .2) - 1, r0, 3, 2, '#2e323a'); R(g, W - Math.round(W * .2) - 2, r0, 3, 2, '#2e323a'); P(g, Math.round(W * .2) - 2, r0 - 1, '#2e323a'); P(g, W - Math.round(W * .2) + 1, r0 - 1, '#2e323a');
    R(g, 0, rb - 2, W, 2, '#2e323a'); R(g, 0, rb - 4, 2, 2, '#2e323a'); R(g, W - 2, rb - 4, 2, 2, '#2e323a'); P(g, 0, rb - 5, '#2e323a'); P(g, W - 1, rb - 5, '#2e323a');
    for (let x = 2; x < W - 2; x += 3) P(g, x, rb - 1, '#7a8090');
    
    if (opt.sign) { R(g, W / 2 - 10, rb + 1, 20, 6, "#3a2a1a"); R(g, W / 2 - 9, rb + 2, 18, 4, "#e0c040"); }
  });
}
function buildBuildings() {
  const b = SPR.bld;
  b.tavern = chogaHouse(5, 3, { flag: '#c0392b' });
  b.smith = chogaHouse(5, 3, { wall: '#cbb894', flag: '#555' });
  b.tailor = chogaHouse(4, 3, { flag: '#3f7f9e' });
  b.house = chogaHouse(4, 3);
  b.house2 = chogaHouse(3, 3);
  b.hall = giwaHouse(6, 3, { sign: true });
  b.shrine = giwaHouse(3, 3, { pillar: '#c0392b' });
  b.storage = chogaHouse(4, 3, { wall: '#d8c8a0' });
  b.guild_warrior = giwaHouse(5, 3, { pillar: '#c0392b', sign: true });
  b.guild_rogue = giwaHouse(5, 3, { pillar: '#4a4060', sign: true });
  b.guild_mage = giwaHouse(5, 3, { pillar: '#e67e22', sign: true });
  b.guild_priest = giwaHouse(5, 3, { pillar: '#27ae60', sign: true });
  b.gatehouse = giwaHouse(4, 2, { pillar: '#a33a2a' });
  // 민가 여러 모양
  const walls = ['#e4d6b4', '#dccca6', '#e8dcc4', '#d4c49c'];
  [3, 4, 5].forEach(w => walls.forEach((c, i) => { b['ch' + w + '_' + i] = chogaHouse(w, 3, { wall: c }); }));
  b.gw4 = giwaHouse(4, 3, { pillar: '#7a4a2a' }); b.gw5 = giwaHouse(5, 3, { pillar: '#7a4a2a' });
  b.hallbig = giwaHouse(8, 3, { sign: true }); b.hallside = giwaHouse(4, 3, { pillar: '#a33a2a' });
  b.inn = chogaHouse(6, 3, { flag: '#c0392b' });
  b.haunted = giwaHouse(5, 3, { pillar: '#3a2a2a' });
  b.palace = giwaHouse(12, 4, { sign: true }); b.jail = chogaHouse(6, 3, { wall: '#9a948a' }); b.armory = chogaHouse(5, 3, { wall: '#cbb894', flag: '#7a2a1a' });
  b.theater = giwaHouse(6, 3, { pillar: '#c0392b', sign: true });
  b.palwing = giwaHouse(11, 3, { pillar: '#a33a2a' }); b.palwing2 = giwaHouse(12, 3, { pillar: '#a33a2a' });
  { const lo = giwaHouse(20, 3, { pillar: '#a33a2a', sign: true }), hi = giwaHouse(14, 3, { pillar: '#a33a2a' }); b.palacebig = mk(20 * T, 5 * T + 8, g => { g.drawImage(hi, 3 * T, 0); g.drawImage(lo, 0, 5 * T + 8 - lo.height); }); } b.stable = chogaHouse(6, 3, { wall: '#d8c8a0', flag: '#2a5a9a' });
}

// ───────── 사람 (16x24) dir: 0아래 1왼쪽 2오른쪽 3위, fr: 0/1/2 걸음 ─────────
function person(dir, fr, L) {
  const skin = L.skin || '#f0c8a0', hair = L.hair || '#2a1c14', cl = L.cloth || '#4a7ab0', cl2 = L.cloth2 || '#e8d8a0', pa = L.pants || '#e8e0d0';
  const cls = shade(cl, -.3), pas = shade(pa, -.25);
  return mk(16, 24, g => {
    const bob = fr === 1 ? 1 : 0, Y = 2 + bob;
    // 다리 / 신발
    const side = dir === 1 || dir === 2;
    if (!side) {
      const l = fr === 1 ? -1 : 0, r = fr === 2 ? -1 : 0;
      R(g, 5, 18 + l, 2, 4, pa); R(g, 9, 18 + r, 2, 4, pas); R(g, 5, 21 + l, 2, 2, '#4a3a2a'); R(g, 9, 21 + r, 2, 2, '#4a3a2a');
    } else {
      const s = fr === 0 ? 0 : (fr === 1 ? 1 : -1);
      R(g, 6 + s, 18, 2, 4, pa); R(g, 8 - s, 18, 2, 4, pas); R(g, 6 + s, 21, 2, 2, '#4a3a2a'); R(g, 8 - s, 21, 2, 2, '#4a3a2a');
    }
    // 바지 윗부분
    R(g, 5, 16 + bob, 6, 3, pa); R(g, 5, 18 + bob, 6, 1, pas);
    // 저고리 (몸통)
    R(g, 4, 10 + Y - 2, 8, 8, cl); R(g, 4, 15 + Y - 2, 8, 1, cls);
    R(g, 4, 13 + Y - 2, 8, 1, cl2); // 허리띠
    if (dir === 0) { R(g, 7, 8 + Y, 2, 4, cl2); P(g, 6, 8 + Y, cl2); P(g, 9, 8 + Y, cl2); } // 깃
    if (L.apron) R(g, 5, 12 + Y - 2, 6, 6, '#7a5a3a');
    // 팔
    if (!side) { R(g, 3, 9 + Y, 1, 6, cls); R(g, 12, 9 + Y, 1, 6, cls); R(g, 3, 14 + Y, 1, 1, cl2); R(g, 12, 14 + Y, 1, 1, cl2); P(g, 3, 15 + Y, skin); P(g, 12, 15 + Y, skin); }
    else { const ax = dir === 1 ? 7 : 8, sw = fr === 1 ? -1 : (fr === 2 ? 1 : 0); R(g, ax + sw, 9 + Y, 2, 5, cls); P(g, ax + sw, 14 + Y, skin); }
    // 머리
    R(g, 4, Y, 8, 8, skin); R(g, 4, Y + 7, 8, 1, shade(skin, -.15));
    if (dir === 0) { R(g, 4, Y - 1, 8, 3, hair); R(g, 3, Y, 1, 5, hair); R(g, 12, Y, 1, 5, hair); P(g, 6, Y + 4, '#222'); P(g, 9, Y + 4, '#222'); P(g, 5, Y + 5, '#f0a090'); P(g, 10, Y + 5, '#f0a090'); }
    else if (dir === 3) { R(g, 3, Y - 1, 10, 8, hair); R(g, 4, Y + 7, 8, 1, shade(hair, .2)); }
    else { const f = dir === 1; R(g, 4, Y - 1, 8, 3, hair); R(g, f ? 8 : 3, Y, 5, 6, hair); P(g, f ? 5 : 10, Y + 4, '#222'); P(g, f ? 3 : 12, Y + 4, skin); }
    if (L.beard && dir !== 3) { R(g, dir === 0 ? 5 : (dir === 1 ? 4 : 6), Y + 6, 6, 3, '#eee'); }
    // 머리 장식
    const hat = L.hat || 'topknot';
    if (hat === 'topknot') { R(g, 7, Y - 3, 2, 2, hair); R(g, 6, Y - 1, 4, 1, shade(hair, .3)); }
    if (hat === 'bun') { if (dir === 3) E(g, 8, Y + 1, 2.5, 2, shade(hair, .15)); else R(g, 6, Y - 3, 4, 2, hair); P(g, 10, Y - 2, '#e0c040'); }
    if (hat === 'band') { R(g, 3, Y + 1, 10, 1, '#c0392b'); }
    if (hat === 'jeolpung') { for (let k = 0; k < 4; k++) R(g, 5 + k, Y - 4 + k, 6 - k * 2 + k, 1, '#c99a3a'); R(g, 4, Y - 1, 8, 2, '#b0822a'); R(g, 4, Y - 6, 1, 5, '#f4f4f4'); R(g, 11, Y - 6, 1, 5, '#f4f4f4'); P(g, 4, Y - 7, '#c0392b'); P(g, 11, Y - 7, '#c0392b'); }
    if (hat === 'helmet') { R(g, 3, Y - 2, 10, 4, '#7a7a80'); R(g, 3, Y - 2, 10, 1, '#a0a0a8'); R(g, 7, Y - 5, 2, 3, '#c0392b'); }
    if (hat === 'mask' && dir !== 3) { R(g, 4, Y + 4, 8, 4, '#222'); P(g, 6, Y + 3, '#222'); }
    if (L.spear) { const sx = dir === 1 ? 2 : 13; R(g, sx, 0, 1, 22, '#6b4423'); R(g, sx - 1, 0, 3, 3, '#c0c0c8'); P(g, sx, -1 + 1, '#fff'); }
  });
}
function charSet(look) { const s = []; for (let d = 0; d < 4; d++) { s[d] = []; for (let f = 0; f < 3; f++) s[d][f] = person(d, f, look); } return s; }

// ───────── 몬스터 (오른쪽 보는 그림, 왼쪽은 뒤집어 그림) ─────────
function monFrames(w, h, fn) { return [0, 1].map(f => { const r = mk(w, h, g => fn(g, f)); const l = mk(w, h, g => { g.translate(w, 0); g.scale(-1, 1); g.drawImage(r, 0, 0); }); return { r, l }; }); }
function buildMonsters() {
  const m = SPR.mons;
  m.rabbit = monFrames(16, 16, (g, f) => { const y = f ? -1 : 0; E(g, 8, 15, 5, 1.5, 'rgba(0,0,0,.25)'); E(g, 7, 11 + y, 5, 3.5, '#f4f4f4'); E(g, 12, 8 + y, 3, 2.6, '#ffffff'); R(g, 11, 2 + y, 1, 5, '#f4f4f4'); R(g, 13, 2 + y, 1, 5, '#e8e8e8'); P(g, 11, 3 + y, '#f4a0b0'); P(g, 13, 3 + y, '#f4a0b0'); P(g, 13, 8 + y, '#c0304a'); P(g, 15, 9 + y, '#f4a0b0'); E(g, 2.5, 10 + y, 1.5, 1.5, '#fff'); R(g, 5, 14 + y, 2, 1, '#ddd'); R(g, 10, 14 + y, 2, 1, '#ddd'); R(g, 4, 13 + y, 6, 1, '#d8d8d8'); });
  m.squirrel = monFrames(16, 16, (g, f) => { const y = f ? -1 : 0; E(g, 8, 15, 5, 1.5, 'rgba(0,0,0,.25)'); E(g, 3.5, 7 + y, 3, 5, '#c07a38'); E(g, 3.5, 6 + y, 1.5, 3.5, '#d8954e'); E(g, 9, 11 + y, 3.5, 3, '#a0602a'); E(g, 9.5, 12 + y, 2, 2, '#e8c49a'); E(g, 12, 8 + y, 2.5, 2.2, '#a0602a'); P(g, 12, 5 + y, '#7a4518'); P(g, 13, 7 + y, '#111'); P(g, 15, 8 + y, '#333'); R(g, 12, 11 + y, 2, 1, '#7a4518'); R(g, 7, 14 + y, 2, 1, '#7a4518'); R(g, 10, 14 + y, 2, 1, '#7a4518'); });
  m.fox = monFrames(20, 16, (g, f) => { const y = f ? -1 : 0, l = f ? 1 : 0; E(g, 10, 15, 7, 1.5, 'rgba(0,0,0,.25)'); E(g, 3, 9 + y, 3.5, 2.5, '#e07b28'); E(g, 1.5, 9 + y, 1.5, 1.5, '#fff'); E(g, 9.5, 10 + y, 5, 3, '#e07b28'); E(g, 10, 11.5 + y, 3.5, 1.5, '#f8e8d0'); E(g, 15.5, 7 + y, 3, 2.5, '#e07b28'); R(g, 17, 7 + y, 3, 2, '#f0a050'); P(g, 19, 7 + y, '#222'); R(g, 14, 3 + y, 1, 3, '#3a2a1a'); R(g, 16, 3 + y, 1, 3, '#3a2a1a'); P(g, 16, 6 + y, '#222'); R(g, 6 + l, 12, 1, 3, '#3a2a1a'); R(g, 8 - l, 12, 1, 3, '#3a2a1a'); R(g, 11 + l, 12, 1, 3, '#3a2a1a'); R(g, 13 - l, 12, 1, 3, '#3a2a1a'); });
  m.dog = monFrames(18, 16, (g, f) => { const y = f ? -1 : 0, l = f ? 1 : 0; E(g, 9, 15, 7, 1.5, 'rgba(0,0,0,.25)'); R(g, 1, 6 + y, 3, 1, '#7a6040'); E(g, 8.5, 10 + y, 5, 3, '#8a7050'); E(g, 14, 7 + y, 3, 2.5, '#8a7050'); R(g, 15, 7 + y, 3, 2, '#9a8060'); P(g, 17, 7 + y, '#111'); R(g, 12, 4 + y, 2, 2, '#5a4030'); P(g, 15, 6 + y, '#c03030'); R(g, 5 + l, 12, 1, 3, '#5a4030'); R(g, 7 - l, 12, 1, 3, '#5a4030'); R(g, 10 + l, 12, 1, 3, '#5a4030'); R(g, 12 - l, 12, 1, 3, '#5a4030'); });
  m.deer = monFrames(22, 24, (g, f) => { const y = f ? -1 : 0, l = f ? 1 : 0; E(g, 11, 23, 8, 1.5, 'rgba(0,0,0,.25)'); E(g, 10, 14 + y, 6.5, 3.5, '#9c6a3a'); E(g, 9, 15 + y, 4, 1.5, '#e8d0b0'); P(g, 8, 12 + y, '#f4e4cc'); P(g, 11, 13 + y, '#f4e4cc'); P(g, 6, 13 + y, '#f4e4cc'); R(g, 15, 6 + y, 3, 8, '#9c6a3a'); E(g, 18, 6 + y, 3, 2.2, '#9c6a3a'); P(g, 21, 6 + y, '#222'); P(g, 18, 5 + y, '#111'); R(g, 16, 0 + y, 1, 4, '#e0cfa8'); R(g, 14, 1 + y, 2, 1, '#e0cfa8'); R(g, 19, 1 + y, 1, 3, '#e0cfa8'); R(g, 20, 0 + y, 1, 2, '#e0cfa8'); P(g, 3, 12 + y, '#fff'); [5 + l, 7 - l, 12 + l, 14 - l].forEach(x => R(g, x, 17, 1, 6, '#6a4422')); });
  m.boar = monFrames(24, 20, (g, f) => { const y = f ? -1 : 0, l = f ? 1 : 0; E(g, 12, 19, 10, 2, 'rgba(0,0,0,.3)'); E(g, 11, 11 + y, 9, 6, '#5a3a22'); for (let x = 5; x < 18; x += 2) R(g, x, 4 + y, 1, 3, '#3a2414'); E(g, 19, 12 + y, 4, 4, '#5a3a22'); R(g, 21, 12 + y, 3, 3, '#a08070'); P(g, 23, 13 + y, '#3a2414'); P(g, 19, 10 + y, '#ff3030'); R(g, 20, 15 + y, 1, 2, '#f4f0e0'); P(g, 21, 14 + y, '#f4f0e0'); [6 + l, 9 - l, 14 + l, 17 - l].forEach(x => R(g, x, 16, 2, 3, '#3a2414')); });
}

function buildMonsters2() {
  const m = SPR.mons;
  m.rat = monFrames(14, 12, (g, f) => { const y = f ? -1 : 0; E(g, 7, 11, 5, 1, 'rgba(0,0,0,.25)'); R(g, 0, 8 + y, 4, 1, '#c09080'); E(g, 6, 8 + y, 4, 2.6, '#7a7068'); E(g, 10.5, 7 + y, 2.4, 2, '#8a8078'); P(g, 9, 5 + y, '#c09080'); P(g, 12, 7 + y, '#111'); P(g, 13, 8 + y, '#e0a0a0'); R(g, 4, 10, 1, 1, '#5a5048'); R(g, 8, 10, 1, 1, '#5a5048'); });
  m.snake = monFrames(18, 12, (g, f) => { E(g, 9, 11, 8, 1, 'rgba(0,0,0,.25)'); for (let x = 1; x < 14; x++) { const y = 8 + Math.round(Math.sin(x / 2 + f * 1.5) * 1.5); R(g, x, y, 1, 2, x % 3 ? '#4a8a3a' : '#c8b040'); } E(g, 15, 7, 2.5, 1.8, '#4a8a3a'); P(g, 16, 6, '#e0d040'); R(g, 17, 8, 2, 1, '#d02020'); });
  m.wolf = monFrames(20, 17, (g, f) => { const y = f ? -1 : 0, l = f ? 1 : 0; E(g, 10, 16, 8, 1.5, 'rgba(0,0,0,.25)'); R(g, 0, 6 + y, 4, 2, '#6a6a70'); E(g, 9.5, 10 + y, 6, 3.2, '#7a7a82'); E(g, 9.5, 12 + y, 4, 1.4, '#c8c8cc'); E(g, 16, 7 + y, 3.2, 2.6, '#7a7a82'); R(g, 17, 7 + y, 3, 2, '#9a9aa0'); P(g, 19, 7 + y, '#111'); R(g, 14, 3 + y, 2, 3, '#55555a'); R(g, 17, 3 + y, 1, 3, '#55555a'); P(g, 16, 6 + y, '#e0c020'); [5 + l, 7 - l, 12 + l, 14 - l].forEach(x => R(g, x, 13, 1, 3, '#4a4a50')); });
  m.bear = monFrames(26, 22, (g, f) => { const y = f ? -1 : 0, l = f ? 1 : 0; E(g, 13, 21, 11, 2, 'rgba(0,0,0,.3)'); E(g, 12, 12 + y, 10, 7, '#3a2a20'); E(g, 11, 10 + y, 7, 4, '#4a3a2c'); E(g, 21, 10 + y, 4.5, 4, '#3a2a20'); R(g, 23, 10 + y, 3, 3, '#7a6050'); P(g, 25, 10 + y, '#111'); P(g, 21, 8 + y, '#c03030'); R(g, 19, 5 + y, 2, 2, '#3a2a20'); R(g, 22, 5 + y, 2, 2, '#3a2a20'); E(g, 13, 13 + y, 3, 2, '#f0e0c0'); [5 + l, 9 - l, 15 + l, 19 - l].forEach(x => R(g, x, 17, 3, 4, '#2a1a10')); });
}

// ───────── 아이콘용 작은 화면 ─────────
function buildAll() { buildTiles(); buildObjects(); buildBuildings(); buildMonsters(); buildMonsters2(); }  // 바닥·물체는 tiles.js
