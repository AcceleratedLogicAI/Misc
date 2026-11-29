// ===================== voxel world builder =====================
const BLOCKS = {
  grass: ['grass_side', 'grass_side', 'grass_top', 'dirt', 'grass_side', 'grass_side'],
  grass_flat: 'grass_top', dirt: 'dirt', stone: 'stone', stone_bricks: 'stone_bricks', stone_bricks_light: 'stone_bricks_light', polished: 'polished',
  smooth_stone: 'smooth_stone', cobble: 'cobble', mossy_cobble: 'mossy_cobble', granite_blk: 'granite_blk', oak_planks: 'oak_planks', spruce_planks: 'spruce_planks', dark_planks: 'dark_planks',
  oak_log: ['oak_log', 'oak_log', 'oak_log_top', 'oak_log_top', 'oak_log', 'oak_log'], spruce_log: ['spruce_log', 'spruce_log', 'oak_log_top', 'oak_log_top', 'spruce_log', 'spruce_log'],
  stripped_log: 'stripped_log', leaves: 'leaves', leaves_solid: 'leaves_solid', leaves_cine: ['leaves_cine', 'leaves_cine_dark', 'leaves_cine_top', 'leaves_cine_dark', 'leaves_cine', 'leaves_cine_dark'], leaves_cine2: 'leaves_cine2', spruce_leaves: 'spruce_leaves', glass: 'glass', window_lit: 'window_lit',
  white_wool: 'white_wool', quartz: 'quartz', terracotta: 'terracotta', terracotta_red: 'terracotta_red', path_sand: 'path_sand', sandstone: 'sandstone', cut_sandstone: 'cut_sandstone', bricks: 'bricks',
  blue_bricks: 'blue_bricks', blue_stone: 'blue_stone', roof: 'roof', roof_dark: 'roof_dark', gravel: 'gravel', coarse_dirt: 'coarse_dirt', red_path: 'red_path', chiseled: 'chiseled',
  chest: ['chest_top', 'chest_top', 'chest_top', 'chest_top', 'chest_front', 'chest_top'], bush: 'bush', hedge: 'hedge', lapis: 'lapis', farmland: 'farmland', snow: 'snow', wood_wall: 'wood_wall_cine', fence: 'fence',
};
const TRANSPARENT = { leaves: 1, spruce_leaves: 1, glass: 2 };
const _matCache = {};
function worldUvPatch(m) {
  m.onBeforeCompile = sh => {
    sh.vertexShader = 'varying vec2 vWuv;\n' + sh.vertexShader.replace('#include <begin_vertex>', `#include <begin_vertex>
      vec4 _op = vec4(transformed, 1.0);
      #ifdef USE_INSTANCING
        _op = instanceMatrix * _op;
      #endif
      vec3 _n = normal;
      vWuv = abs(_n.y) > 0.5 ? vec2(_op.x, -_op.z * sign(_n.y)) : (abs(_n.x) > 0.5 ? vec2(-_op.z * sign(_n.x), _op.y) : vec2(_op.x * sign(_n.z), _op.y));`);
    sh.fragmentShader = 'varying vec2 vWuv;\n' + sh.fragmentShader.replace('#include <map_fragment>', `vec4 sampledDiffuseColor = texture2D(map, vWuv); diffuseColor *= sampledDiffuseColor;`);
  };
  m.customProgramCacheKey = () => 'wuv';
}
function texMat(texName, cine, opts = {}) {
  const k = texName + (cine ? 'c' : 'g') + JSON.stringify(opts);
  if (_matCache[k]) return _matCache[k];
  const t = T(texName, cine); t.wrapS = t.wrapT = THREE.RepeatWrapping;
  const P = { map: t, ...opts };
  const m = cine ? new THREE.MeshStandardMaterial({ roughness: .88, metalness: 0, ...P }) : new THREE.MeshLambertMaterial(P);
  if (!opts.plainUv) worldUvPatch(m);
  delete m.plainUv;
  _matCache[k] = m; return m;
}
function blockMats(type, cine) {
  const def = BLOCKS[type] || type; const tr = TRANSPARENT[type];
  const o = tr === 1 ? { alphaTest: .5 } : tr === 2 ? { transparent: true, depthWrite: false } : {};
  if (Array.isArray(def)) return def.map(n => texMat(n, cine, o));
  return texMat(def, cine, o);
}
const _box = new THREE.BoxGeometry(1, 1, 1); _box.translate(.5, .5, .5);
const _cross = (() => { const g = new THREE.BufferGeometry(); const s = .5, p = [], uv = [], n = [];
  const quad = (ax, az, bx, bz) => { p.push(ax, 0, az, bx, 0, bz, bx, 1, bz, ax, 0, az, bx, 1, bz, ax, 1, az); uv.push(0, 0, 1, 0, 1, 1, 0, 0, 1, 1, 0, 1); for (let i = 0; i < 6; i++) n.push(0, 1, 0); };
  quad(.5 - s * .7, .5 - s * .7, .5 + s * .7, .5 + s * .7); quad(.5 - s * .7, .5 + s * .7, .5 + s * .7, .5 - s * .7);
  g.setAttribute('position', new THREE.Float32BufferAttribute(p, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2)); g.setAttribute('normal', new THREE.Float32BufferAttribute(n, 3)); return g; })();
class Vox {
  constructor(cine) { this.cine = cine; this.items = {}; this.plants = {}; }
  b(type, x, y, z, sx = 1, sy = 1, sz = 1, layer = 0) { const k = type + '|' + layer; (this.items[k] = this.items[k] || []).push([x, y, z, sx, sy, sz]); return this; }
  fill(type, x0, y0, z0, x1, y1, z1, layer = 0) { for (let x = Math.min(x0, x1); x <= Math.max(x0, x1); x++) for (let y = Math.min(y0, y1); y <= Math.max(y0, y1); y++) for (let z = Math.min(z0, z1); z <= Math.max(z0, z1); z++) this.b(type, x, y, z, 1, 1, 1, layer); return this; }
  box(type, x0, y0, z0, x1, y1, z1, layer = 0) { return this.b(type, x0, y0, z0, x1 - x0, y1 - y0, z1 - z0, layer); }
  plant(type, x, y, z, s = 1, layer = 0) { const k = type + '|' + layer; (this.plants[k] = this.plants[k] || []).push([x, y, z, s]); return this; }
  build(scene, shadows = this.cine) {
    const m4 = new THREE.Matrix4(), q = new THREE.Quaternion(), group = new THREE.Group();
    for (const k in this.items) { const [type, layer] = k.split('|'); const arr = this.items[k];
      const mesh = new THREE.InstancedMesh(_box, blockMats(type, this.cine), arr.length);
      arr.forEach((a, i) => { m4.compose(new THREE.Vector3(a[0], a[1], a[2]), q, new THREE.Vector3(a[3], a[4], a[5])); mesh.setMatrixAt(i, m4); });
      mesh.castShadow = shadows && layer === '0' && !TRANSPARENT[type]; mesh.receiveShadow = shadows; mesh.layers.set(+layer); mesh.frustumCulled = false;
      if (TRANSPARENT[type] === 2) mesh.renderOrder = 5;
      group.add(mesh); }
    for (const k in this.plants) { const [type, layer] = k.split('|'); const arr = this.plants[k];
      const mat = texMat(type, this.cine, { alphaTest: .5, side: THREE.DoubleSide, plainUv: true });
      const mesh = new THREE.InstancedMesh(_cross, mat, arr.length);
      arr.forEach((a, i) => { m4.compose(new THREE.Vector3(a[0], a[1], a[2]), q, new THREE.Vector3(a[3], a[3], a[3])); mesh.setMatrixAt(i, m4); });
      mesh.receiveShadow = shadows; mesh.layers.set(+layer); mesh.frustumCulled = false; group.add(mesh); }
    scene.add(group); return group;
  }
}
// ---------- tree helpers ----------
function spruceTree(v, x, y, z, h, R, layer = 0) {
  for (let i = 0; i < h; i++) v.b('spruce_log', x, y + i, z, 1, 1, 1, layer);
  const top = y + h + 1; const pattern = [];
  let r = 0; for (let yy = top; yy >= y + 2; yy--) { pattern.push([yy, r]); r = r >= (yy % 2 ? 2 : 3) || r >= 1 + Math.floor((top - yy) / 2.2) ? Math.max(0, r - 1 - (R() < .4 ? 1 : 0)) : r + 1; }
  for (const [yy, rr] of pattern) for (let dx = -rr; dx <= rr; dx++) for (let dz = -rr; dz <= rr; dz++) {
    if (Math.abs(dx) + Math.abs(dz) > rr + (rr > 1 ? 1 : 0)) continue; if (dx === 0 && dz === 0 && yy < y + h) continue; v.b('spruce_leaves', x + dx, yy, z + dz, 1, 1, 1, layer); }
  v.b('spruce_leaves', x, top + 1, z, 1, 1, 1, layer);
}
// tall pointed spruce like the Hunger Games spawn trees
function tallSpruce(v, x, y, z, h, R, layer = 0) {
  for (let i = 0; i < h - 2; i++) v.b('spruce_log', x, y + i, z, 1, 1, 1, layer);
  for (let yy = y + 3; yy <= y + h; yy++) { const k = (y + h - yy); let rr = Math.min(3, Math.floor(k / 3) + ((yy % 3) === 0 ? 1 : 0)); if (yy > y + h - 2) rr = 0;
    for (let dx = -rr; dx <= rr; dx++) for (let dz = -rr; dz <= rr; dz++) { if (dx * dx + dz * dz > rr * rr + 1) continue; if (!dx && !dz && yy < y + h - 2) continue; if (rr > 1 && R() < .12) continue; v.b('spruce_leaves', x + dx, yy, z + dz, 1, 1, 1, layer); } }
}
function oakTree(v, x, y, z, h, R, layer = 0) {
  for (let i = 0; i < h; i++) v.b('oak_log', x, y + i, z, 1, 1, 1, layer);
  for (let yy = y + h - 2; yy <= y + h + 1; yy++) { const rr = yy >= y + h ? 1 : 2; for (let dx = -rr; dx <= rr; dx++) for (let dz = -rr; dz <= rr; dz++) { if (Math.abs(dx) === rr && Math.abs(dz) === rr && R() < .6) continue; if (!dx && !dz && yy < y + h) continue; v.b('leaves', x + dx, yy, z + dz, 1, 1, 1, layer); } }
}
// stylised cinematic tree: trunk + stacked flat canopy slabs
function cineTree(v, x, y, z, h, R, leaf = 'leaves_cine', layer = 0, wide = 1) {
  v.b('oak_log', x - .5, y, z - .5, 1, h, 1, layer);
  const tiers = 2 + Math.floor(R() * 2);
  for (let i = 0; i < tiers; i++) { const ty = y + h - 1.5 + i * 1.3; const s = (3.6 - i * 1.0) * wide; const ox = (R() - .5) * .8, oz = (R() - .5) * .8;
    v.b(leaf, x - s / 2 + ox, ty, z - s / 2 + oz, s, 1.3, s, layer);
    if (R() < .8) { const s2 = s * .6; v.b(leaf, x + ox + (R() - .5) * s * .5 - s2 / 2, ty - .7, z + oz - s2 / 2 + (R() - .5), s2, .8, s2, layer); } }
}
// big blocky canopy tree (shots 2/4/5)
function blockyTree(v, x, y, z, h, R, leaf = 'leaves_cine', layer = 0, size = 4) {
  v.b('oak_log', x - .6, y, z - .6, 1.2, h, 1.2, layer);
  const cy = y + h - 1;
  v.b(leaf, x - size / 2, cy, z - size / 2, size, size * .55, size, layer);
  for (let i = 0; i < 5; i++) { const s = size * (.45 + R() * .3); v.b(leaf, x + (R() - .5) * size * .9 - s / 2, cy + (R() - .3) * size * .5, z + (R() - .5) * size * .9 - s / 2, s, s * .7, s, layer); }
  const s = size * .55; v.b(leaf, x - s / 2, cy + size * .5, z - s / 2, s, s * .6, s, layer);
}
// pixel sprite -> merged voxel geometry with vertex colours (swords, items)
function pixelSprite(cells, pixel = 1 / 16, depth = 1 / 16) {
  const pos = [], nor = [], col = [];
  const set = new Set(cells.map(c => c[0] + ',' + c[1]));
  const faces = [[1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1]];
  for (const [cx, cy, hex] of cells) { const c = new THREE.Color(hex); c.convertSRGBToLinear();
    const x0 = cx * pixel, y0 = -cy * pixel, x1 = x0 + pixel, y1 = y0 - pixel, z0 = -depth / 2, z1 = depth / 2;
    for (const f of faces) {
      if (f[0] === 1 && set.has((cx + 1) + ',' + cy)) continue; if (f[0] === -1 && set.has((cx - 1) + ',' + cy)) continue;
      if (f[1] === 1 && set.has(cx + ',' + (cy - 1))) continue; if (f[1] === -1 && set.has(cx + ',' + (cy + 1))) continue;
      let q;
      if (f[0] === 1) q = [[x1, y1, z0], [x1, y0, z0], [x1, y0, z1], [x1, y1, z1]]; else if (f[0] === -1) q = [[x0, y1, z1], [x0, y0, z1], [x0, y0, z0], [x0, y1, z0]];
      else if (f[1] === 1) q = [[x0, y0, z0], [x0, y0, z1], [x1, y0, z1], [x1, y0, z0]]; else if (f[1] === -1) q = [[x0, y1, z1], [x0, y1, z0], [x1, y1, z0], [x1, y1, z1]];
      else if (f[2] === 1) q = [[x0, y1, z1], [x1, y1, z1], [x1, y0, z1], [x0, y0, z1]]; else q = [[x1, y1, z0], [x0, y1, z0], [x0, y0, z0], [x1, y0, z0]];
      for (const i of [0, 1, 2, 0, 2, 3]) { pos.push(...q[i]); nor.push(...f); col.push(c.r, c.g, c.b); }
    } }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(nor, 3)); g.setAttribute('color', new THREE.Float32BufferAttribute(col, 3));
  return g;
}
function outlineCells(cells, outline) { const set = new Set(cells.map(c => c[0] + ',' + c[1])); const extra = new Map();
  for (const [x, y] of cells) for (const [dx, dy] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) { const k = (x + dx) + ',' + (y + dy); if (!set.has(k)) extra.set(k, [x + dx, y + dy, outline]); }
  return cells.concat([...extra.values()]); }
function swordCells(kind = 'iron') {
  const P = { iron: ['#ffffff', '#d8d8d8', '#a8a8a8', '#3c3c3c'], diamond: ['#d6fff6', '#4aedd9', '#2cb5a3', '#0f3a37'], netherite: ['#6b6268', '#4d464b', '#3a3438', '#1b1719'], stone: ['#9a9a9a', '#7a7a7a', '#5f5f5f', '#2a2a2a'] }[kind];
  const c = [];
  for (let k = 0; k < 10; k++) { c.push([5 + k, 10 - k, P[0]]); c.push([6 + k, 10 - k, P[2]]); c.push([5 + k, 9 - k, P[1]]); }
  for (const [x, y] of [[2, 9], [3, 10], [4, 11], [5, 12], [6, 13], [3, 9], [6, 12]]) c.push([x, y, '#6b4a2a']);
  c.push([3, 12, '#4a3218']); c.push([2, 13, '#6b4a2a']); c.push([1, 14, '#4a3218']);
  const uniq = new Map(); c.forEach(a => uniq.set(a[0] + ',' + a[1], a));
  return outlineCells([...uniq.values()], P[3]);
}
function swordMesh(kind, cine) {
  const g = pixelSprite(swordCells(kind)); g.translate(-2.5 / 16, 12.5 / 16, 0); // grip at origin
  const m = cine ? new THREE.MeshStandardMaterial({ vertexColors: true, roughness: .5, metalness: .3 }) : new THREE.MeshLambertMaterial({ vertexColors: true });
  const mesh = new THREE.Mesh(g, m); mesh.castShadow = cine; return mesh;
}
function axeCells() { const c = [];
  for (let k = 0; k < 11; k++) c.push([2 + k, 13 - k, k % 2 ? '#6b4a2a' : '#8a6438']);
  const head = [[9, 1], [10, 1], [11, 1], [8, 2], [9, 2], [10, 2], [11, 2], [12, 2], [8, 3], [9, 3], [10, 3], [12, 3], [13, 3], [9, 4], [12, 4], [13, 4], [13, 5], [12, 5]];
  head.forEach(([x, y], i) => c.push([x, y, i % 3 ? '#cfd3d6' : '#9aa0a5']));
  const u = new Map(); c.forEach(a => u.set(a[0] + ',' + a[1], a)); return outlineCells([...u.values()], '#2b2b2b'); }
