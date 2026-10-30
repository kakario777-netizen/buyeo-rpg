// 부여전기 — 그림 공용 도구 (실제 그림은 web/img 의 PNG, assets.js 가 불러옴)
const T = 48; // 타일 1칸 = 48px

function mk(w, h, fn) { const c = document.createElement('canvas'); c.width = w; c.height = h; const g = c.getContext('2d'); if (fn) fn(g); return c; }
function rng(seed) { let a = seed >>> 0; return () => { a |= 0; a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }

const SPR = { ground: {}, tiles: {}, chars: {}, mons: {}, obj: {}, bld: {} };

// 이미지 일부를 잘라 새 캔버스로
function cut(img, sx, sy, w, h, flip) { return mk(w, h, g => { g.imageSmoothingEnabled = false; if (flip) { g.translate(w, 0); g.scale(-1, 1); } g.drawImage(img, sx, sy, w, h, 0, 0, w, h); }); }
// 캐릭터 시트(3프레임×4방향) → spr[방향][프레임]
function charSheet(img) { const fw = img.width / 3, fh = img.height / 4, s = []; for (let d = 0; d < 4; d++) { s[d] = []; for (let f = 0; f < 3; f++) s[d][f] = cut(img, f * fw, d * fh, fw, fh); } return s; }
// 몬스터 시트(2프레임, 오른쪽 보기) → [{r, l}, {r, l}]
function monSheet(img) { const fw = img.width / 2, fh = img.height; return [0, 1].map(f => ({ r: cut(img, f * fw, 0, fw, fh), l: cut(img, f * fw, 0, fw, fh, true) })); }
