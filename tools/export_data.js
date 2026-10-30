// 웹 버전 데이터를 고도용 JSON으로 내보냄: node tools/export_data.js
const fs = require('fs'), path = require('path');
const W = path.join(__dirname, '..', 'web');
const fakeCanvas = () => ({ width: 0, height: 0, getContext: () => new Proxy({}, { get: () => () => ({ data: [] }) }) });
global.document = { createElement: fakeCanvas };
let src = '';
for (const f of ['data.js', 'sprites.js', 'tiles.js', 'maps.js']) src += fs.readFileSync(path.join(W, f), 'utf8') + '\n';
src += '\nmodule.exports = { JOBS, ITEMS, MONSTERS, NPCS, SHOPS, WORLD, WORLD_LINKS, OBJ_DEF, SOLID_TILES, buildMaps };';
const m = new module.constructor(); m.paths = module.paths; m._compile(src, 'game_src.js');
const G = m.exports;
const out = path.join(__dirname, '..', 'godot', 'data');
fs.mkdirSync(out, { recursive: true });
fs.writeFileSync(path.join(out, 'game.json'), JSON.stringify({ JOBS: G.JOBS, ITEMS: G.ITEMS, MONSTERS: G.MONSTERS, NPCS: G.NPCS, SHOPS: G.SHOPS, WORLD: G.WORLD, WORLD_LINKS: G.WORLD_LINKS, OBJ_DEF: G.OBJ_DEF, SOLID_TILES: G.SOLID_TILES }, null, 1));
const maps = G.buildMaps(); const ids = [];
for (const [id, mp] of Object.entries(maps)) {
  ids.push(id);
  const solid = []; for (let y = 0; y < mp.h; y++) { let row = ''; for (let x = 0; x < mp.w; x++) row += mp.solid(x, y) ? '1' : '0'; solid.push(row); }
  const d = { id, name: mp.name, w: mp.w, h: mp.h, fx: mp.fx, g: mp.g.map(r => r.join('')), solid,
    objs: mp.objs.map(o => [o.kind, o.x, o.y, o.w]), blds: mp.blds.map(b => [b.key, b.x, b.y, b.w, b.h, b.label || '']),
    npcs: mp.npcs.map(n => [n.id, n.x, n.y, n.dir]), exits: mp.exits.map(e => [e.x, e.y, e.to, e.tx, e.ty, e.dir]),
    locks: mp.locks.map(l => [l.x, l.y, l.msg]), shade: mp.shade.map(r => r.map(v => v ? 1 : 0).join('')), bdir: mp.bdir ? Object.fromEntries(Object.entries(mp.bdir).map(([k, v]) => [k, v ? 1 : 0])) : {}, zones: mp.zones, spawns: mp.spawns, start: mp.start || null };
  fs.writeFileSync(path.join(out, 'map_' + id + '.json'), JSON.stringify(d));
}
console.log('maps', ids.join(','));
