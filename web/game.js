// 부여전기 — 본체 (뼈대 빌드: 이동·맵 이동·NPC 대화·UI 틀)
const cv = document.getElementById('cv'), ctx = cv.getContext('2d');
let S = 3, VW = 0, VH = 0; // 확대 배율, 화면에 보이는 도트 크기
const $ = id => document.getElementById(id);

const STEP_MS = 170;
let MAPS, map, mons = [], npcEnts = [];
let state = 'title';
let cam = { x: 0, y: 0 }, now = 0, lastT = 0, titlePan = 0;
const floats = [];
const input = { dir: -1, act: false };

const DIRS = [[0, 1], [-1, 0], [1, 0], [0, -1]]; // 아래 왼 오른 위

// ───────── 플레이어 ─────────
const P0 = () => ({
  name: '나그네', gender: 'm', color: 0, job: 'peasant', lv: 1, exp: 0,
  hp: 50, maxHp: 50, mp: 20, maxMp: 20, str: 5, dex: 5, int: 5, con: 5, money: 100,
  inv: [{ id: 'acorn', n: 5 }, { id: 'herb', n: 3 }, { id: 'return_bell', n: 1 }],
  eq: { weapon: 'wood_sword', helm: null, armor: 'hemp_cloth', shield: null, boots: 'straw_shoes', acc: null },
  map: 'buyeo', x: 11, y: 22, dir: 0, visited: ['buyeo'],
});
let pl = P0();
const pe = { x: 0, y: 0, fx: 0, fy: 0, t: 1, dir: 0, fr: 0, swing: 0 }; // 화면용 이동 상태

const CLOTH_COLORS = ['#4a7ab0', '#b5523b', '#3f8a5a', '#8a5aa8'];
function playerLook() { return { cloth: CLOTH_COLORS[pl.color], cloth2: '#e8d8a0', pants: '#e8e0d0', hair: '#2a1c14', hat: pl.gender === 'f' ? 'bun' : 'topknot' }; }
function refreshPlayerSprite() { SPR.chars.player = SPR.chars['player_' + (pl.gender === 'f' ? 'f' : 'm') + '_' + pl.color]; }

// ───────── 화면 크기 ─────────
function resize() {
  const dpr = Math.min(window.devicePixelRatio || 1, 3);
  cv.width = Math.round(innerWidth * dpr); cv.height = Math.round(innerHeight * dpr);
  cv.style.width = innerWidth + 'px'; cv.style.height = innerHeight + 'px';
  // 가로 화면: 최소 가로 16칸·세로 8.5칸이 보이게 (폴드 펼친 화면도 맞춤), 세로 화면이면 가로 11.5칸
  S = Math.max(1, innerWidth > innerHeight ? Math.min(cv.width / (16 * T), cv.height / (8.5 * T)) : cv.width / (11.5 * T));
  VW = cv.width / S; VH = cv.height / S; ctx.imageSmoothingEnabled = false;
}
addEventListener('resize', resize);

// ───────── 맵 진입 ─────────
function enterMap(id, x, y, dir) {
  map = MAPS[id]; pl.map = id; pl.x = x; pl.y = y; if (dir != null) pl.dir = dir;
  pe.x = pe.fx = x; pe.y = pe.fy = y; pe.t = 1; pe.dir = pl.dir;
  npcEnts = map.npcs.map(n => ({ ...n, def: NPCS[n.id], spr: SPR.chars['npc_' + n.id], fx: n.x, fy: n.y, t: 1, home: { x: n.x, y: n.y }, next: now + Math.random() * 3000, fr: 0 }));
  initAtmos();
  mons = [];
  map.spawns.forEach(sp => { for (let i = 0; i < sp.n; i++) spawnMon(sp); });
  if (!pl.visited.includes(id)) pl.visited.push(id);
  $('zone').textContent = zoneName();
  lastZone = zoneName();
  cam.x = x * T + T / 2 - VW / 2; cam.y = y * T + T / 2 - VH / 2; clampCam();
  if (state === 'play') { log(`〈${map.name}〉에 들어섰습니다.`, '#ffd166'); showBanner(map.name); }
}
function spawnMon(sp) {
  for (let k = 0; k < 40; k++) {
    const x = sp.x + Math.floor(Math.random() * sp.w), y = sp.y + Math.floor(Math.random() * sp.h);
    if (!blocked(x, y)) { const d = MONSTERS[sp.mon]; mons.push({ id: sp.mon, def: d, x, y, fx: x, fy: y, t: 1, face: Math.random() < .5 ? 'l' : 'r', next: now + Math.random() * 2000, home: { x, y }, hp: d.hp }); return; }
  }
}
let lastZone = '';
function zoneName() { const z = map.zones.find(z => pl.y >= z.y0 && pl.y <= z.y1); return z ? z.name : map.name; }

function blocked(x, y, self) {
  if (map.solid(x, y)) return true;
  if (state === 'play' && pl.x === x && pl.y === y && self !== 'pl') return true;
  if (npcEnts.some(n => n.x === x && n.y === y)) return true;
  if (mons.some(m => m !== self && m.x === x && m.y === y)) return true;
  return false;
}

// ───────── 이동 ─────────
function tryStep(d) {
  pl.dir = pe.dir = d;
  const nx = pl.x + DIRS[d][0], ny = pl.y + DIRS[d][1];
  const lock = map.locks.find(l => l.x === nx && l.y === ny);
  if (lock) { if (!tryStep.lockMsg || now - tryStep.lockMsg > 1500) { log(lock.msg, '#aaa'); tryStep.lockMsg = now; } return; }
  if (blocked(nx, ny, 'pl')) return;
  pe.fx = pl.x; pe.fy = pl.y; pl.x = nx; pl.y = ny; pe.t = 0;
}
function arrive() {
  const ex = map.exits.find(e => e.x === pl.x && e.y === pl.y);
  if (ex) { fadeTo(() => enterMap(ex.to, ex.tx, ex.ty, ex.dir)); return; }
  const z = zoneName(); if (z !== lastZone) { lastZone = z; $('zone').textContent = z; showBanner(z); }
}

// ───────── 행동 버튼 ─────────
let actCd = 0, combatNoticeShown = false;
function doAction() {
  if (now < actCd) return; actCd = now + 380;
  const fx = pl.x + DIRS[pl.dir][0], fy = pl.y + DIRS[pl.dir][1];
  const n = npcEnts.find(n => n.x === fx && n.y === fy);
  if (n) { talk(n); return; }
  pe.swing = now;
  const m = mons.find(m => m.x === fx && m.y === fy);
  if (m) { addFloat(m.x, m.y, 'Lv' + m.def.lv + ' ' + m.def.name, '#fff'); if (!combatNoticeShown) { log('전투는 다음 빌드에서 열려요. 지금은 둘러보기만!', '#aaa'); combatNoticeShown = true; } }
}

// ───────── 몬스터 (돌아다니기) ─────────
function updateMons(dt) {
  mons.forEach(m => {
    if (m.t < 1) { m.t = Math.min(1, m.t + dt / 320); return; }
    if (now < m.next) return;
    m.next = now + 700 + Math.random() * 1800;
    if (Math.random() < .35) return;
    const d = Math.floor(Math.random() * 4), nx = m.x + DIRS[d][0], ny = m.y + DIRS[d][1];
    if (Math.abs(nx - m.home.x) > 6 || Math.abs(ny - m.home.y) > 6) return;
    if (d === 1) m.face = 'l'; if (d === 2) m.face = 'r';
    if (map.exits.some(e => e.x === nx && e.y === ny)) return;
    if (!blocked(nx, ny, m)) { m.fx = m.x; m.fy = m.y; m.x = nx; m.y = ny; m.t = 0; }
  });
}

// ───────── 마을 사람 돌아다니기 ─────────
function updateNpcs(dt) {
  npcEnts.forEach(n => {
    if (n.t < 1) { n.t = Math.min(1, n.t + dt / 420); return; }
    if (!n.def.wander || now < n.next || n.talking > now) return;
    n.next = now + 1500 + Math.random() * 3500; if (Math.random() < .3) return;
    const d = Math.floor(Math.random() * 4), nx = n.x + DIRS[d][0], ny = n.y + DIRS[d][1]; n.dir = d;
    if (Math.abs(nx - n.home.x) > n.def.wander || Math.abs(ny - n.home.y) > n.def.wander) return;
    if (map.exits.some(e => e.x === nx && e.y === ny) || map.solid(nx, ny) || (pl.x === nx && pl.y === ny) || npcEnts.some(o => o !== n && o.x === nx && o.y === ny) || mons.some(m => m.x === nx && m.y === ny)) return;
    n.fx = n.x; n.fy = n.y; n.x = nx; n.y = ny; n.t = 0;
  });
}

// ───────── 분위기 (구름 그림자·낙엽·꽃잎) ─────────
let clouds = [], parts = [];
function initAtmos() {
  const r = Math.random; clouds = []; for (let i = 0; i < 4; i++) clouds.push({ x: r() * map.w * T, y: r() * map.h * T, rx: 150 + r() * 150, ry: 78 + r() * 60, v: 12 + r() * 12 });
  parts = [];
}
function updateAtmos(dt) {
  clouds.forEach(c => { c.x += c.v * dt / 1000; c.y += c.v * .3 * dt / 1000; if (c.x - c.rx > map.w * T) { c.x = -c.rx; c.y = Math.random() * map.h * T; } });
  if (map.fx !== 'none' && parts.length < 26 && Math.random() < dt / 160) {
    const leaf = map.fx === 'leaves'; parts.push({ x: cam.x + Math.random() * VW, y: cam.y - 18, vy: 24 + Math.random() * 30, ph: Math.random() * 6, c: leaf ? ['#d98b2b', '#c0582a', '#8fbf4a', '#e0b040'][Math.floor(Math.random() * 4)] : ['#f8c8d8', '#ffffff', '#f4a0c0'][Math.floor(Math.random() * 3)], life: 0 });
  }
  for (let i = parts.length - 1; i >= 0; i--) { const p = parts[i]; p.life += dt; p.y += p.vy * dt / 1000; p.x += Math.sin(now / 600 + p.ph) * .75; if (p.y > cam.y + VH + 30 || p.life > 14000) parts.splice(i, 1); }
}

// ───────── 그리기 ─────────
function clampCam() { cam.x = Math.max(0, Math.min(map.w * T - VW, cam.x)); cam.y = Math.max(0, Math.min(map.h * T - VH, cam.y)); if (map.w * T < VW) cam.x = (map.w * T - VW) / 2; if (map.h * T < VH) cam.y = (map.h * T - VH) / 2; }
function lerp(a, b, t) { return a + (b - a) * t; }
let tags = [];
function render(smooth) {
  ctx.setTransform(S, 0, 0, S, 0, 0); ctx.imageSmoothingEnabled = !!smooth;
  ctx.fillStyle = '#1b2a1b'; ctx.fillRect(0, 0, VW, VH);
  const cx = Math.round(cam.x), cy = Math.round(cam.y), wf = Math.floor(now / 500) % 2;
  const x0 = Math.max(0, Math.floor(cx / T)), y0 = Math.max(0, Math.floor(cy / T)), x1 = Math.min(map.w - 1, Math.ceil((cx + VW) / T)), y1 = Math.min(map.h - 1, Math.ceil((cy + VH) / T) + 1);
  for (let gy = Math.floor(y0 / CHUNK); gy <= Math.floor(y1 / CHUNK); gy++) for (let gx = Math.floor(x0 / CHUNK); gx <= Math.floor(x1 / CHUNK); gx++) ctx.drawImage(groundChunk(map, gx, gy), gx * CHUNK * T - cx, gy * CHUNK * T - cy);
  // 물 반짝임
  ctx.fillStyle = 'rgba(255,255,255,.55)';
  for (let y = y0; y <= y1; y++) for (let x = x0; x <= x1; x++) if (map.g[y][x] === '~') { const ph = (x * 37 + y * 91) % 100, t2 = (now / 1600 + ph / 100) % 1; if (t2 < .5) { const a2 = Math.sin(t2 * Math.PI * 2); ctx.globalAlpha = a2 * .8; ctx.fillRect(x * T + (ph % 30) + 8 - cx + t2 * 10, y * T + ((ph * 7) % 32) + 8 - cy, 6, 2); } }
  ctx.globalAlpha = 1;
  map.exits.forEach(e => { if (e.x >= x0 - 1 && e.x <= x1 + 1 && e.y >= y0 - 1 && e.y <= y1 + 1) ctx.drawImage(SPR.obj.portal[Math.floor(now / 150) % 4], e.x * T - cx, e.y * T - cy); });
  // 바닥에 붙는 물체 먼저
  const list = []; tags = [];
  for (let oy = Math.max(0, y0 - 1); oy <= Math.min(map.h - 1, y1 + 5); oy++) for (const o of map.objRows[oy]) {
    if (o.x + o.w < x0 - 4 || o.x > x1 + 4) continue; const d = OBJ_DEF[o.kind] || {}; let im = SPR.obj[o.kind]; if (Array.isArray(im)) im = im[Math.floor(now / 200) % im.length];
    const dx = (o.x + o.w / 2) * T - im.width / 2 - cx, dy = (o.y + 1) * T - im.height - cy;
    if (d.flat) ctx.drawImage(im, dx, dy); else list.push({ y: o.y * T + T - 1 + (d.dy || 0), draw: () => ctx.drawImage(im, dx, dy) });
  }
  map.blds.forEach(b => { if (b.x + b.w < x0 - 2 || b.x > x1 + 2 || b.y > y1 + 2 || b.y + b.h < y0 - 2) return; const im = SPR.bld[b.key]; list.push({ y: (b.y + b.h) * T - 1, draw: () => { ctx.drawImage(im, b.x * T - cx, (b.y + b.h) * T - im.height - cy); if (b.label) tags.push([b.label, (b.x + b.w / 2) * T - cx, (b.y + b.h) * T - im.height - cy + 30, '#ffd166']); } }); });
  npcEnts.forEach(n => { const px = lerp(n.fx, n.x, n.t) * T, py = lerp(n.fy, n.y, n.t) * T; list.push({ y: py + T - 1, draw: () => drawPerson(n.spr, n.dir, n.t < 1 ? [1, 0, 2, 0][Math.floor(now / 140) % 4] : 0, px - cx, py - cy, n.def.name, n.def.wander ? '#e8e0c8' : '#9fe0ff') }); });
  mons.forEach(m => { const px = lerp(m.fx, m.x, m.t) * T, py = lerp(m.fy, m.y, m.t) * T; if (px < cx - 96 || px > cx + VW + 96 || py < cy - 96 || py > cy + VH + 96) return; list.push({ y: py + T - 1, draw: () => { const fr = SPR.mons[m.def.sprite][(m.t < 1 || Math.floor(now / 400 + m.home.x) % 3 === 0) ? 1 : 0][m.face]; ctx.drawImage(fr, Math.round(px + T / 2 - fr.width / 2 - cx), Math.round(py + T - fr.height - cy)); if (m.def.boss) tags.push([m.def.name, px + T / 2 - cx, py + T - fr.height - cy - 6, '#ff8a6a']); } }); });
  if (state === 'play') { const px = lerp(pe.fx, pl.x, pe.t) * T, py = lerp(pe.fy, pl.y, pe.t) * T; list.push({ y: py + T - .5, draw: () => drawPlayer(px - cx, py - cy) }); }
  list.sort((a, b) => a.y - b.y).forEach(o => o.draw());
  // 횃불 빛
  for (let oy = Math.max(0, y0 - 2); oy <= Math.min(map.h - 1, y1 + 2); oy++) map.objRows[oy].forEach(o => { if (o.kind !== 'torch' || o.x < x0 - 2 || o.x > x1 + 2) return; const gx = o.x * T + T / 2 - cx, gy = (o.y + 1) * T - 62 - cy, rr = 54 + Math.sin(now / 90 + o.x) * 5; const gr = ctx.createRadialGradient(gx, gy, 1, gx, gy, rr); gr.addColorStop(0, 'rgba(255,190,90,.35)'); gr.addColorStop(1, 'rgba(255,190,90,0)'); ctx.fillStyle = gr; ctx.fillRect(gx - rr, gy - rr, rr * 2, rr * 2); });
  // 구름 그림자
  ctx.fillStyle = 'rgba(10,20,30,.10)'; clouds.forEach(c => { ctx.beginPath(); ctx.ellipse(c.x - cx, c.y - cy, c.rx, c.ry, 0, 0, 7); ctx.ellipse(c.x - cx + c.rx * .55, c.y - cy - c.ry * .3, c.rx * .6, c.ry * .7, 0, 0, 7); ctx.fill(); });
  // 낙엽·꽃잎
  parts.forEach(p => { ctx.fillStyle = p.c; const w = Math.sin(now / 200 + p.ph) > 0 ? 6 : 3; ctx.fillRect(Math.round(p.x - cx), Math.round(p.y - cy), w, 3); });
  tags.forEach(t => nameTag(...t));
  for (let i = floats.length - 1; i >= 0; i--) { const f = floats[i], a = (now - f.t) / 1200; if (a >= 1) { floats.splice(i, 1); continue; } nameTag(f.s, f.x * T + T / 2 - cx, f.y * T - 24 - a * 30 - cy, f.c, 1 - a); }
}
function drawPerson(spr, dir, fr, x, y, name, nc) { const im = spr[dir][fr]; ctx.drawImage(im, Math.round(x + T / 2 - im.width / 2), Math.round(y + T - im.height)); if (name) tags.push([name, x + T / 2, y + T - im.height - 2, nc]); }
function drawPlayer(x, y) {
  const walking = pe.t < 1 || input.dir >= 0; const fr = walking ? [1, 0, 2, 0][Math.floor(now / 110) % 4] : 0;
  drawPerson(SPR.chars.player, pl.dir, fr, x, y, pl.name, '#fff');
  // 칼 휘두르기 (잠깐)
  const sw = (now - pe.swing) / 200; if (sw >= 0 && sw < 1) { const [dx, dy] = DIRS[pl.dir]; ctx.strokeStyle = 'rgba(255,255,255,' + (1 - sw) + ')'; ctx.lineWidth = 4.5; ctx.beginPath(); const a0 = Math.atan2(dy, dx); ctx.arc(x + 24 + dx * 18, y + 18 + dy * 18, 27, a0 - 1.2 + sw * 1.4, a0 - .2 + sw * 1.4); ctx.stroke(); }
}
function nameTag(s, x, y, c, alpha = 1) {
  ctx.save(); ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.globalAlpha = alpha;
  const fs = Math.max(11, Math.round(S * 10.5)); ctx.font = `600 ${fs}px "Noto Sans KR",sans-serif`; ctx.textAlign = 'center'; ctx.textBaseline = 'bottom';
  ctx.lineWidth = Math.max(2, fs * .22); ctx.strokeStyle = 'rgba(0,0,0,.85)'; ctx.strokeText(s, x * S, y * S); ctx.fillStyle = c; ctx.fillText(s, x * S, y * S); ctx.restore();
}
function addFloat(x, y, s, c) { floats.push({ x, y, s, c, t: now }); }

// ───────── 루프 ─────────
function loop(t) {
  const dt = Math.min(50, t - (lastT || t)); lastT = t; now = t;
  if (state === 'play' && map) {
    if (pe.t < 1) { pe.t = Math.min(1, pe.t + dt / STEP_MS); if (pe.t >= 1) arrive(); }
    if (pe.t >= 1 && input.dir >= 0 && !fading && panelOpen() === false) tryStep(input.dir);
    if (input.act && !panelOpen()) doAction();
    updateMons(dt); updateNpcs(dt); updateAtmos(dt);
    const tx = lerp(pe.fx, pl.x, pe.t) * T + T / 2 - VW / 2, ty = lerp(pe.fy, pl.y, pe.t) * T + T / 2 - VH / 2 + (VH > VW ? VH * .08 : 0);
    cam.x += (tx - cam.x) * Math.min(1, dt / 90); cam.y += (ty - cam.y) * Math.min(1, dt / 90); clampCam();
    render(); hud();
  } else if (state === 'title' && map) {
    titlePan += dt * .012; updateMons(dt); updateNpcs(dt); updateAtmos(dt);
    cam.x = (map.w * T - VW) / 2 + Math.sin(titlePan / 40) * 180; cam.y = (map.h * T - VH) / 2 + Math.cos(titlePan / 55) * 240; clampCam(); render();
  }
  requestAnimationFrame(loop);
}

// ───────── 화면 전환 ─────────
let fading = false;
function fadeTo(fn) { fading = true; const f = $('fade'); f.classList.add('on'); setTimeout(() => { fn(); f.classList.remove('on'); setTimeout(() => fading = false, 250); }, 260); }
let bannerT;
function showBanner(s) { const b = $('banner'); b.textContent = s; b.classList.add('on'); clearTimeout(bannerT); bannerT = setTimeout(() => b.classList.remove('on'), 1800); }

// ───────── HUD / 로그 ─────────
function hud() {
  if (hud.k === pl.hp + '/' + pl.mp + '/' + pl.lv + '/' + pl.money + '/' + pl.exp) return; hud.k = pl.hp + '/' + pl.mp + '/' + pl.lv + '/' + pl.money + '/' + pl.exp;
  $('hName').textContent = pl.name; $('hJob').textContent = JOBS[pl.job].name; $('hLv').textContent = 'Lv ' + pl.lv;
  $('hpI').style.width = (pl.hp / pl.maxHp * 100) + '%'; $('hpB').textContent = `체력 ${pl.hp}/${pl.maxHp}`;
  $('mpI').style.width = (pl.mp / pl.maxMp * 100) + '%'; $('mpB').textContent = `마력 ${pl.mp}/${pl.maxMp}`;
  $('money').textContent = pl.money.toLocaleString() + ' 전';
  $('expbar').style.width = (pl.exp / EXP_NEED(pl.lv) * 100) + '%';
  const it = pl.inv.find(i => ITEMS[i.id].heal); $('potN').textContent = it ? it.n : 0;
}
function log(s, c = '#eee') { const d = document.createElement('div'); d.textContent = s; d.style.color = c; const L = $('log'); L.appendChild(d); while (L.children.length > 5) L.firstChild.remove(); setTimeout(() => d.classList.add('fade'), 6000); }

// ───────── 패널 공통 ─────────
function panelOpen() { return !$('panel').classList.contains('hide') || !$('dlg').classList.contains('hide'); }
function openPanel(title, html) { $('panelTitle').textContent = title; $('panelBody').innerHTML = html; $('panel').classList.remove('hide'); $('dlg').classList.add('hide'); }
function closePanel() { $('panel').classList.add('hide'); $('dlg').classList.add('hide'); }
window.closePanel = closePanel;

// 대화
function talk(n) {
  n.dir = [3, 2, 1, 0][pl.dir]; n.talking = now + 8000; // 플레이어 쪽 보기
  const d = n.def; let i = 0;
  const show = () => {
    $('dlgName').textContent = d.name; $('dlgText').textContent = d.lines[i];
    const face = $('dlgFace'), g = face.getContext('2d'); g.imageSmoothingEnabled = false; g.clearRect(0, 0, 64, 64); const fc = SPR.faces && SPR.faces['npc_' + n.id]; if (fc) g.drawImage(fc, 0, 0, fc.width, fc.height, 0, 0, 64, 64); else g.drawImage(n.spr[0][0], 4, 0, 40, 40, 0, 0, 64, 64);
    const btns = []; if (i < d.lines.length - 1) btns.push(['다음 ▶', () => { i++; show(); }]);
    if (d.shop) btns.push(['사기', () => openShop(d.shop, 'buy')], ['팔기', () => openShop(d.shop, 'sell')]);
    if (d.job) btns.push(['수련 안내', () => openJob(d.job)]);
    btns.push(['닫기', closePanel]);
    const B = $('dlgBtns'); B.innerHTML = ''; btns.forEach(([t, f]) => { const b = document.createElement('button'); b.textContent = t; b.onclick = f; B.appendChild(b); });
  };
  $('panel').classList.add('hide'); $('dlg').classList.remove('hide'); show();
}

// 상점 (틀만)
function openShop(id, mode) {
  const sh = SHOPS[id]; let html = `<div class="tabs"><button class="${mode === 'buy' ? 'on' : ''}" onclick="openShop('${id}','buy')">사기</button><button class="${mode === 'sell' ? 'on' : ''}" onclick="openShop('${id}','sell')">팔기</button></div><div class="list">`;
  if (mode === 'buy') sh.sells.forEach(k => { const it = ITEMS[k]; html += `<div class="row"><span class="ic">${it.icon}</span><span class="nm">${it.name}${it.lv ? `<small> Lv${it.lv}</small>` : ''}<small>${itemInfo(it)}</small></span><span class="pr">${it.price} 전</span><button disabled>사기</button></div>`; });
  else { const sellable = pl.inv.filter(i => ITEMS[i.id].sell); if (!sellable.length) html += '<p class="dim">팔 물건이 없어요.</p>'; sellable.forEach(i => { const it = ITEMS[i.id]; html += `<div class="row"><span class="ic">${it.icon}</span><span class="nm">${it.name} ×${i.n}</span><span class="pr">${it.sell} 전</span><button disabled>팔기</button></div>`; }); }
  html += '</div><p class="dim">사고팔기는 다음 빌드에서 열려요.</p>';
  openPanel(sh.title, html);
}
window.openShop = openShop;
function itemInfo(it) { if (it.atk) return ` 공격 ${it.atk[0]}~${it.atk[1]}`; if (it.def) return ` 방어 ${it.def}`; if (it.heal) return ` 체력 +${it.heal}`; if (it.mana) return ` 마력 +${it.mana}`; return it.desc ? ' ' + it.desc : ''; }

// 가방
function openBag() {
  let html = '<div class="grid">'; for (let i = 0; i < 24; i++) { const s = pl.inv[i]; html += s ? `<div class="slot" onclick="itemTip('${s.id}')"><span>${ITEMS[s.id].icon}</span><b>${s.n}</b></div>` : '<div class="slot empty"></div>'; }
  html += `</div><div id="tip" class="dim">물건을 누르면 설명이 나와요.</div><div class="moneyRow">소지금 <b>${pl.money.toLocaleString()} 전</b></div>`;
  openPanel('가방', html);
}
window.itemTip = id => { const it = ITEMS[id]; $('tip').innerHTML = `<b>${it.icon} ${it.name}</b> — ${itemInfo(it).trim() || '잡동사니'}${it.sell ? ` · 되팔 값 ${it.sell}전` : ''}<br><span class="dim">쓰기·버리기는 다음 빌드에서</span>`; };

// 장비
const EQ_SLOTS = [['helm', '머리'], ['weapon', '무기'], ['armor', '몸'], ['shield', '방패'], ['boots', '발'], ['acc', '장신구']];
function openEquip() {
  let html = '<div class="equip"><canvas id="eqFig" width="96" height="144"></canvas><div class="eqSlots">';
  EQ_SLOTS.forEach(([k, n]) => { const it = pl.eq[k] && ITEMS[pl.eq[k]]; html += `<div class="eqs"><small>${n}</small>${it ? `${it.icon} ${it.name}<small>${itemInfo(it)}</small>` : '<span class="dim">비어 있음</span>'}</div>`; });
  html += '</div></div>';
  openPanel('장비', html);
  const g = $('eqFig').getContext('2d'); g.imageSmoothingEnabled = false; g.drawImage(SPR.chars.player[0][0], 0, 0, 48, 72, 0, 0, 96, 144);
}
// 능력치
function openStats() {
  const w = ITEMS[pl.eq.weapon], def = EQ_SLOTS.reduce((s, [k]) => s + ((pl.eq[k] && ITEMS[pl.eq[k]].def) || 0), 0);
  const rows = [['이름', pl.name], ['직업', JOBS[pl.job].name], ['레벨', pl.lv], ['경험치', `${pl.exp} / ${EXP_NEED(pl.lv)}`], ['체력', `${pl.hp} / ${pl.maxHp}`], ['마력', `${pl.mp} / ${pl.maxMp}`], ['힘', pl.str], ['민첩', pl.dex], ['지력', pl.int], ['기골', pl.con], ['공격', w ? `${w.atk[0] + Math.floor(pl.str / 2)} ~ ${w.atk[1] + Math.floor(pl.str / 2)}` : '-'], ['방어', def]];
  openPanel('능력치', `<table class="stats">${rows.map(([a, b]) => `<tr><th>${a}</th><td>${b}</td></tr>`).join('')}</table><p class="dim">레벨이 오르면 체력·마력과 능력치가 함께 오릅니다. (다음 빌드)</p>`);
}
// 기술 (직업별)
function openSkills() {
  let html = `<p>지금 직업: <b>${JOBS[pl.job].name}</b></p><p class="dim">${JOBS.peasant.desc}</p>`;
  ['warrior', 'rogue', 'mage', 'priest'].forEach(k => { const j = JOBS[k]; html += `<div class="job" style="border-color:${j.color}"><b style="color:${j.color}">${j.name}</b> <small>· ${j.hall}</small><div class="dim">${j.desc}</div><div class="sk">${j.skills.map(s => `<span>🔒 ${s}</span>`).join('')}</div></div>`; });
  openPanel('기술', html);
}
function openJob(k) { const j = JOBS[k]; openPanel(j.hall, `<div class="job" style="border-color:${j.color}"><b style="color:${j.color}">${j.name}</b><div>${j.desc}</div><div class="sk">${j.skills.map(s => `<span>🔒 ${s}</span>`).join('')}</div></div><p class="dim">5레벨이 되면 여기서 ${j.name}의 길을 택할 수 있어요. (다음 빌드)</p>`); }

// 세계 지도
function openWorld() {
  const cell = 74, pad = 44; let svg = `<svg viewBox="0 0 ${pad * 2 + cell * 3} ${pad * 2 + cell * 3}" class="world">`;
  const pos = k => [pad + WORLD[k].gx * cell * .95 - 4, pad + WORLD[k].gy * cell];
  WORLD_LINKS.forEach(([a, b]) => { const [x1, y1] = pos(a), [x2, y2] = pos(b); svg += `<line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" stroke="${WORLD[b].locked ? '#555' : '#c9a44a'}" stroke-width="3" stroke-dasharray="${WORLD[b].locked ? '4 4' : ''}"/>`; });
  Object.entries(WORLD).forEach(([k, w]) => { const [x, y] = pos(k); const here = k === pl.map, seen = pl.visited.includes(k); const col = w.locked ? '#444' : w.kind === 'town' ? '#c0392b' : w.kind === 'dungeon' ? '#5a4a6a' : '#3f8a3a';
    svg += `<g onclick="worldTip('${k}')"><rect x="${x - 26}" y="${y - 14}" width="52" height="28" rx="6" fill="${col}" stroke="${here ? '#ffd166' : '#000'}" stroke-width="${here ? 3 : 1}" opacity="${seen || w.locked ? 1 : .55}"/><text x="${x}" y="${y + 4}" text-anchor="middle" font-size="9.5" fill="#fff" font-weight="700">${w.name}</text>${here ? `<text x="${x}" y="${y - 18}" text-anchor="middle" font-size="9" fill="#ffd166">▼ 여기</text>` : ''}</g>`; });
  svg += '</svg>';
  openPanel('세계 지도', svg + `<canvas id="mini" class="minimap"></canvas><div id="wtip" class="dim">장소를 누르면 설명이 나와요.</div>`);
  drawMini();
}
window.worldTip = k => { const w = WORLD[k]; $('wtip').innerHTML = `<b>${w.name}</b>${w.lv ? ` · 권장 Lv ${w.lv}` : ''}<br>${w.desc}`; };
function drawMini() {
  const c = $('mini'); c.width = map.w; c.height = map.h; const g = c.getContext('2d');
  const col = { 'y': '#c4a575', 'D': '#8a867c', '.': '#4f8a30', '*': '#5f9a40', 'g': '#467d2a', ',': '#c9a46b', 'p': '#aaa497', 'h': '#7a5636', 'r': '#6f8f78', 's': '#dfc994', '~': '#2f6db0', '=': '#9a6b3a', 'W': '#777', 'K': '#6e604c', 'F': '#8a5a2e', 'o': '#888', 'C': '#111', 'f': '#b88a52' };
  for (let y = 0; y < map.h; y++) for (let x = 0; x < map.w; x++) { g.fillStyle = map.objSolid[y][x] && !'Wr'.includes(map.g[y][x]) ? '#24532a' : col[map.g[y][x]] || '#000'; g.fillRect(x, y, 1, 1); }
  map.blds.forEach(b => { g.fillStyle = '#c96'; g.fillRect(b.x, b.y, b.w, b.h); });
  map.exits.forEach(e => { g.fillStyle = '#ffd34d'; g.fillRect(e.x, e.y, 1, 1); });
  g.fillStyle = '#ff3b3b'; g.fillRect(pl.x - 1, pl.y - 1, 3, 3);
}
// 설정
function openSettings() {
  openPanel('설정', `<div class="setbtns"><button onclick="save();log('저장했어요.','#9f9')">지금 저장</button><button onclick="if(confirm('처음부터 다시 할까요? 저장이 지워져요.')){localStorage.removeItem(SAVE_KEY);location.reload()}">처음부터 다시</button></div><p class="dim">부여전기 — 뼈대 빌드<br>바람의나라 시스템 구조를 고구려·부여 고대풍으로 새로 만드는 중</p>`);
}

// ───────── 저장 ─────────
const SAVE_KEY = 'buyeo_save_v3';
function save() { if (state !== 'play') return; try { localStorage.setItem(SAVE_KEY, JSON.stringify(pl)); } catch (e) { } }
window.save = save;
function loadSave() { try { const s = JSON.parse(localStorage.getItem(SAVE_KEY)); return s && s.name ? s : null; } catch (e) { return null; } }
setInterval(save, 10000);

// ───────── 조작 ─────────
function setupControls() {
  const pad = $('pad');
  const padDir = e => { const r = pad.getBoundingClientRect(), dx = e.clientX - r.left - r.width / 2, dy = e.clientY - r.top - r.height / 2; if (Math.hypot(dx, dy) < 12) return -1; return Math.abs(dx) > Math.abs(dy) ? (dx < 0 ? 1 : 2) : (dy < 0 ? 3 : 0); };
  const setPad = d => { input.dir = d; pad.dataset.d = d; };
  pad.addEventListener('pointerdown', e => { pad.setPointerCapture(e.pointerId); setPad(padDir(e)); e.preventDefault(); });
  pad.addEventListener('pointermove', e => { if (pad.hasPointerCapture(e.pointerId)) setPad(padDir(e)); });
  ['pointerup', 'pointercancel', 'lostpointercapture'].forEach(ev => pad.addEventListener(ev, () => setPad(-1)));
  const act = $('btnAct'); act.addEventListener('pointerdown', e => { input.act = true; e.preventDefault(); }); ['pointerup', 'pointercancel', 'pointerleave'].forEach(ev => act.addEventListener(ev, () => input.act = false));
  $('btnPot').onclick = () => log('물약 쓰기는 다음 빌드에서 열려요.', '#aaa');
  $('mBag').onclick = openBag; $('mEq').onclick = openEquip; $('mStat').onclick = openStats; $('mSkill').onclick = openSkills; $('mMap').onclick = openWorld; $('mSet').onclick = openSettings;
  $('panelClose').onclick = closePanel;
  // 화면의 NPC를 눌러도 대화
  cv.addEventListener('pointerdown', e => {
    if (state !== 'play' || panelOpen()) return; const wx = (e.clientX * cv.width / innerWidth) / S + cam.x, wy = (e.clientY * cv.height / innerHeight) / S + cam.y;
    const n = npcEnts.find(n => wx >= n.x * T && wx < n.x * T + T && wy >= n.y * T - 30 && wy < n.y * T + T);
    if (n && Math.abs(n.x - pl.x) + Math.abs(n.y - pl.y) <= 4) talk(n);
  });
  const keys = { ArrowDown: 0, ArrowLeft: 1, ArrowRight: 2, ArrowUp: 3, s: 0, a: 1, d: 2, w: 3 };
  addEventListener('keydown', e => { if (state !== 'play') return; if (e.key in keys) input.dir = keys[e.key]; if (e.key === ' ' || e.key === 'z') input.act = true; if (e.key === 'Escape') closePanel(); if (e.key === 'i') openBag(); if (e.key === 'm') openWorld(); });
  addEventListener('keyup', e => { if (e.key in keys && input.dir === keys[e.key]) input.dir = -1; if (e.key === ' ' || e.key === 'z') input.act = false; });
}

// ───────── 타이틀 / 캐릭터 만들기 ─────────
function setupTitle() {
  const sv = loadSave();
  $('tCont').style.display = sv ? '' : 'none';
  $('tCont').onclick = () => { pl = Object.assign(P0(), sv); startGame(false); };
  $('tNew').onclick = () => { $('titleMenu').classList.add('hide'); $('create').classList.remove('hide'); pl = P0(); drawPreview(); };
  document.querySelectorAll('[data-g]').forEach(b => b.onclick = () => { pl.gender = b.dataset.g; document.querySelectorAll('[data-g]').forEach(x => x.classList.toggle('on', x === b)); drawPreview(); });
  const cc = $('colors'); CLOTH_COLORS.forEach((c, i) => { const b = document.createElement('button'); b.style.background = c; b.className = i === 0 ? 'on' : ''; b.onclick = () => { pl.color = i; [...cc.children].forEach(x => x.classList.toggle('on', x === b)); drawPreview(); }; cc.appendChild(b); });
  $('cStart').onclick = () => { const n = $('cName').value.trim(); if (!n) { $('cName').focus(); $('cName').placeholder = '이름을 지어 주세요'; return; } pl.name = n.slice(0, 8); startGame(true); };
}
let previewTimer;
function drawPreview() {
  refreshPlayerSprite(); clearInterval(previewTimer); let d = 0, f = 0;
  const g = $('preview').getContext('2d'); g.imageSmoothingEnabled = false;
  const tick = () => { g.clearRect(0, 0, 96, 144); g.drawImage(SPR.chars.player[[0, 1, 3, 2][d]][[0, 1, 0, 2][f % 4]], 0, 0, 48, 72, 0, 0, 96, 144); f++; if (f % 8 === 0) d = (d + 1) % 4; };
  tick(); previewTimer = setInterval(tick, 180);
}
function startGame(isNew) {
  clearInterval(previewTimer); refreshPlayerSprite();
  $('title').classList.add('hide'); $('ui').classList.remove('hide');
  state = 'play';
  const m = MAPS[pl.map] ? pl.map : 'buyeo';
  if (isNew) { const s = MAPS.buyeo.start; enterMap('buyeo', s.x, s.y, s.dir); log(`${pl.name}님, 부여 성읍에 오신 걸 환영합니다.`, '#ffd166'); log('촌장(보라 옷, 절풍)에게 말을 걸어 보세요.', '#ccc'); }
  else { const mm = MAPS[m]; if (!mm.in(pl.x, pl.y) || mm.solid(pl.x, pl.y)) { const s = MAPS.buyeo.start; enterMap('buyeo', s.x, s.y, s.dir); } else enterMap(m, pl.x, pl.y, pl.dir); }
  hud.k = ''; save();
}

// 맵 전체 그림 (확인용)
window.dumpMap = (id, s2 = 2) => { const keep = [S, VW, VH, cam.x, cam.y, map]; const m = MAPS[id]; enterMapQuiet(id); cv.width = Math.round(m.w * T * s2); cv.height = Math.round(m.h * T * s2); S = s2; VW = m.w * T; VH = m.h * T; cam.x = 0; cam.y = 0; render(s2 < 1); const url = cv.toDataURL(); return url; };
function enterMapQuiet(id) { const st = state; state = 'dump'; map = MAPS[id]; npcEnts = map.npcs.map(n => ({ ...n, def: NPCS[n.id], spr: SPR.chars['npc_' + n.id], fx: n.x, fy: n.y, t: 1, home: { x: n.x, y: n.y }, next: 1e12 })); mons = []; map.spawns.forEach(sp => { for (let i = 0; i < sp.n; i++) spawnMon(sp); }); initAtmos(); clouds = []; state = st; }

// ───────── 시작 ─────────
function boot() {
  resize();
  loadAssets((d, n) => { const v = $('tver'); if (v) v.textContent = `그림 불러오는 중… ${Math.round(d / n * 100)}%`; }).then(() => {
    $('tver').textContent = '그래픽 업데이트 · 전투와 성장은 다음 빌드부터';
    refreshPlayerSprite();
    MAPS = buildMaps();
    enterMap('buyeo', MAPS.buyeo.start.x, MAPS.buyeo.start.y, 0);
    setupControls(); setupTitle();
    requestAnimationFrame(loop);
  });
}
boot();
