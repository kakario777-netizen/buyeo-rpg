// 부여전기 — 그림 파일 목록과 불러오기
const ASSET_LIST = (() => {
  const L = [];
  ['grass', 'road', 'pave', 'yard', 'sand', 'field', 'paddy', 'water'].forEach(n => L.push(['ground', n, 'ground/' + n]));
  const tiles = ['flower_0', 'flower_1', 'flower_2', 'tallgrass_0', 'tallgrass_1', 'rock_0', 'rock_1', 'fence', 'bridge_h', 'bridge_v', 'cave', 'portal_0', 'portal_1', 'portal_2', 'portal_3'];
  for (let i = 0; i < 32; i++) tiles.push('wall_' + i.toString(2).padStart(5, '0'));
  for (let i = 0; i < 32; i++) for (let v = 0; v < 3; v++) tiles.push('cliff_' + i.toString(2).padStart(5, '0') + v);
  for (let i = 0; i < 16; i++) tiles.push('dwall_' + i.toString(2).padStart(4, '0'));
  tiles.forEach(n => L.push(['tiles', n, 'tile/' + n]));
  const blds = ['house', 'house2', 'tavern', 'smith', 'tailor', 'storage', 'inn', 'jail', 'armory', 'stable', 'gw4', 'gw5', 'hall', 'hallside', 'hallbig', 'shrine',
    'guild_warrior', 'guild_rogue', 'guild_mage', 'guild_priest', 'haunted', 'theater', 'gatehouse', 'palace', 'palwing', 'palwing2', 'palacebig'];
  [3, 4, 5].forEach(w => [0, 1, 2, 3].forEach(i => blds.push('ch' + w + '_' + i)));
  blds.forEach(n => L.push(['bld', n, 'bld/' + n]));
  ['pine', 'pine2', 'oak', 'bigtree', 'deadtree', 'bush', 'stump', 'log', 'boulder', 'stones', 'mushroom', 'reeds', 'lily', 'jars', 'haystack', 'firewood', 'cart', 'chicken',
    'pagoda', 'jangseung', 'sotdae', 'banner_r', 'banner_b', 'torch', 'sign', 'scarecrow', 'laundry', 'waterfall_0', 'waterfall_1',
    'gatetower3', 'gatetower', 'palacegate', 'cornertower', 'sidetower', 'pavilion', 'stall_r', 'stall_b', 'stall_g', 'well', 'ruin', 'tomb', 'arch'].forEach(n => L.push(['obj', n, 'obj/' + n]));
  ['m', 'f'].forEach(g => [0, 1, 2, 3].forEach(i => L.push(['chr', 'player_' + g + '_' + i, 'chr/player_' + g + '_' + i])));
  Object.keys(NPCS).forEach(k => L.push(['chr', 'npc_' + k, 'chr/npc_' + k]));
  ['rabbit', 'squirrel', 'fox', 'dog', 'deer', 'boar', 'rat', 'snake', 'wolf', 'bear'].forEach(n => L.push(['mon', n, 'mon/' + n]));
  return L;
})();
const IMG = {};
const NA_SET = new Set(typeof NA_LIST !== 'undefined' ? NA_LIST : []);
// 오픈소스에서 가공한 얼굴(대화창 초상화)
ASSET_LIST.push(...[...NA_SET].filter(p => p.startsWith('face/')).map(p => ['face', p.slice(5), p]));
const MISSING = [];
function loadAssets(onProgress) {
  let done = 0;
  return Promise.all(ASSET_LIST.map(([cat, name, path]) => new Promise(res => {
    const im = new Image();
    im.onload = () => { IMG[path] = im; done++; onProgress && onProgress(done, ASSET_LIST.length); res(); };
    im.onerror = () => { MISSING.push(path); const c = mk(T, T, g => { g.fillStyle = '#f0f'; g.fillRect(0, 0, T, T); g.fillStyle = '#000'; g.fillRect(0, 0, T / 2, T / 2); g.fillRect(T / 2, T / 2, T / 2, T / 2); }); IMG[path] = c; done++; onProgress && onProgress(done, ASSET_LIST.length); res(); };
    im.src = (NA_SET.has(path) ? 'img/na/' : 'img/') + path + '.png';
  }))).then(() => {
    if (MISSING.length) console.warn('없는 그림', MISSING);
    for (const [cat, name, path] of ASSET_LIST) {
      const im = IMG[path];
      if (cat === 'ground') { SPR.ground[name] = im; }
      else if (cat === 'tiles') SPR.tiles[name] = im;
      else if (cat === 'bld') SPR.bld[name] = im;
      else if (cat === 'obj') SPR.obj[name] = im;
      else if (cat === 'chr') SPR.chars[name] = im.width >= 144 ? charSheet(im) : charSheet(mk(144, 288));
      else if (cat === 'mon') SPR.mons[name] = monSheet(im);
      else if (cat === 'face') (SPR.faces = SPR.faces || {})[name] = im;
    }
    SPR.obj.portal = [0, 1, 2, 3].map(i => SPR.tiles['portal_' + i]);
    SPR.obj.waterfall = [SPR.obj.waterfall_0, SPR.obj.waterfall_1];
    SPR.obj.totem = SPR.obj.sotdae;
    SPR.mons.dog = SPR.mons.dog || SPR.mons.wolf;
  });
}
