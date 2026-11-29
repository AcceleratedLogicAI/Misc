// ===================== procedural 16x16 block textures =====================
const TEX = {}; // name -> canvas
function paint(name, fn, w = 16, h = 16) { const c = mkCanvas(w, h); const g = c.getContext('2d'); fn(g, rng(name), w, h); TEX[name] = c; return c; }
function px(g, x, y, col) { g.fillStyle = col; g.fillRect(x, y, 1, 1); }
function noiseFill(g, R, cols, w = 16, h = 16, x0 = 0, y0 = 0) { for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) px(g, x0 + x, y0 + y, cols[Math.floor(R() * cols.length)]); }
function vary(g, R, base, amt, w = 16, h = 16) { for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) px(g, x, y, shade(base, 1 + (R() - .5) * amt)); }
function cellular(g, R, cols, mortar, n = 9) {
  const pts = []; for (let i = 0; i < n; i++) pts.push([R() * 16, R() * 16, cols[Math.floor(R() * cols.length)]]);
  for (let y = 0; y < 16; y++) for (let x = 0; x < 16; x++) {
    let d1 = 1e9, d2 = 1e9, c = null;
    for (const p of pts) for (let ox = -16; ox <= 16; ox += 16) for (let oy = -16; oy <= 16; oy += 16) { const d = Math.hypot(x - p[0] - ox, y - p[1] - oy); if (d < d1) { d2 = d1; d1 = d; c = p[2]; } else if (d < d2) d2 = d; }
    px(g, x, y, d2 - d1 < 1.1 ? mortar : shade(c, 1 + (R() - .5) * .18 - d1 * .02));
  }
}
function bricks(g, R, cols, mortar, bw = 8, bh = 4, offset = true) {
  for (let y = 0; y < 16; y++) for (let x = 0; x < 16; x++) {
    const row = Math.floor(y / bh); const ox = offset && row % 2 ? bw / 2 : 0;
    const bx = Math.floor((x + ox) / bw); const lx = (x + ox) % bw, ly = y % bh;
    const base = cols[(row * 7 + bx * 3) % cols.length];
    let col = shade(base, 1 + (R() - .5) * .16);
    if (ly === bh - 1 || lx === bw - 1) col = mortar; else if (ly === 0 || lx === 0) col = shade(base, 1.12);
    px(g, x, y, col);
  }
}
function buildTextures() {
  paint('grass_top', (g, R) => noiseFill(g, R, ['#5f9c3c', '#6caa45', '#548d34', '#77b54d', '#5a9638']));
  paint('dirt', (g, R) => noiseFill(g, R, ['#866043', '#79553a', '#966c4a', '#5f4330', '#8c6446']));
  paint('grass_side', (g, R) => { noiseFill(g, R, ['#866043', '#79553a', '#966c4a', '#5f4330']); for (let x = 0; x < 16; x++) { const d = 3 + Math.floor(R() * 2.5); for (let y = 0; y < d; y++) px(g, x, y, ['#5f9c3c', '#6caa45', '#548d34'][Math.floor(R() * 3)]); } });
  paint('stone', (g, R) => noiseFill(g, R, ['#7f7f7f', '#747474', '#8a8a8a', '#6d6d6d', '#7a7a7a']));
  paint('stone_bricks', (g, R) => bricks(g, R, ['#7b7b7b', '#757575', '#818181'], '#555555', 8, 4));
  paint('stone_bricks_light', (g, R) => bricks(g, R, ['#9a9a9a', '#919191', '#a3a3a3'], '#6a6a6a', 8, 4));
  paint('polished', (g, R) => { vary(g, R, '#8d8f8f', .1); g.fillStyle = '#6c6e6e'; g.fillRect(0, 15, 16, 1); g.fillRect(15, 0, 1, 16); g.fillStyle = '#a8aaaa'; g.fillRect(0, 0, 16, 1); g.fillRect(0, 0, 1, 16); });
  paint('smooth_stone', (g, R) => { vary(g, R, '#a0a0a0', .06); g.fillStyle = '#8a8a8a'; g.fillRect(0, 0, 16, 1); g.fillRect(0, 15, 16, 1); });
  paint('cobble', (g, R) => cellular(g, R, ['#7a7a7a', '#8e8e8e', '#686868', '#9a9a9a'], '#4f4f4f', 10));
  paint('mossy_cobble', (g, R) => { cellular(g, R, ['#7a7a7a', '#8e8e8e', '#5f7a3a', '#6b8a40'], '#4f4f4f', 10); });
  paint('granite_blk', (g, R) => cellular(g, R, ['#b5a290', '#a89382', '#c2b3a3', '#9e8a78'], '#857262', 8));
  paint('oak_planks', (g, R) => { for (let y = 0; y < 16; y++) for (let x = 0; x < 16; x++) { const b = Math.floor(y / 4); const seam = (x + b * 5) % 16 === 0; let c = shade(['#b8945f', '#ad8a55', '#a07e4d'][b % 3], 1 + (R() - .5) * .12); if (y % 4 === 3) c = '#7a5f39'; else if (seam) c = '#80653d'; px(g, x, y, c); } });
  paint('spruce_planks', (g, R) => { for (let y = 0; y < 16; y++) for (let x = 0; x < 16; x++) { const b = Math.floor(y / 4); let c = shade(['#735433', '#6a4c2e', '#7c5a37'][b % 3], 1 + (R() - .5) * .14); if (y % 4 === 3) c = '#4a3520'; else if ((x + b * 6) % 16 === 0) c = '#523b23'; px(g, x, y, c); } });
  paint('dark_planks', (g, R) => { for (let y = 0; y < 16; y++) for (let x = 0; x < 16; x++) { const b = Math.floor(y / 4); let c = shade(['#4a311b', '#422c18', '#523720'][b % 3], 1 + (R() - .5) * .14); if (y % 4 === 3) c = '#2c1d0f'; px(g, x, y, c); } });
  paint('oak_log', (g, R) => { for (let y = 0; y < 16; y++) for (let x = 0; x < 16; x++) { const s = (x * 7 + Math.floor(y / 3) * 3) % 5; px(g, x, y, shade(['#6b5130', '#5d4527', '#76593a', '#4f3a21', '#6b5130'][s], 1 + (R() - .5) * .15)); } });
  paint('oak_log_top', (g, R) => { for (let y = 0; y < 16; y++) for (let x = 0; x < 16; x++) { const d = Math.max(Math.abs(x - 7.5), Math.abs(y - 7.5)); px(g, x, y, d > 6.5 ? '#5d4527' : shade(Math.floor(d) % 2 ? '#b8945f' : '#9c7a4a', 1 + (R() - .5) * .1)); } });
  paint('spruce_log', (g, R) => { for (let y = 0; y < 16; y++) for (let x = 0; x < 16; x++) { const s = (x * 5 + Math.floor(y / 4) * 2) % 4; px(g, x, y, shade(['#3b2812', '#2f200e', '#46301a', '#3b2812'][s], 1 + (R() - .5) * .2)); } });
  paint('leaves', (g, R) => { for (let y = 0; y < 16; y++) for (let x = 0; x < 16; x++) { const r = R(); if (r < .14) continue; px(g, x, y, shade(['#3f7f25', '#4b8f2c', '#356b1e', '#58a034'][Math.floor(R() * 4)], 1)); } });
  paint('leaves_solid', (g, R) => noiseFill(g, R, ['#4a9a2a', '#57aa33', '#3f8623', '#62b53a', '#4fa02d']));
  paint('leaves_cine', (g, R) => noiseFill(g, R, ['#58b03a', '#62bb40', '#4fa233', '#6cc447', '#5aa838']));
  paint('leaves_cine_dark', (g, R) => noiseFill(g, R, ['#2f7a22', '#37852a', '#296b1d', '#3d8f2c']));
  paint('leaves_cine_top', (g, R) => noiseFill(g, R, ['#6cc447', '#79d050', '#62bb40', '#86da5a', '#5aa838']));
  paint('leaves_cine2', (g, R) => noiseFill(g, R, ['#7d9c4a', '#8aa955', '#6f8e40', '#93b35e']));
  paint('spruce_leaves', (g, R) => { for (let y = 0; y < 16; y++) for (let x = 0; x < 16; x++) { if (R() < .2) continue; px(g, x, y, ['#3d6e3d', '#4a7f47', '#335f33', '#55904f'][Math.floor(R() * 4)]); } });
  paint('glass', (g, R) => { g.fillStyle = 'rgba(200,230,245,0.25)'; g.fillRect(0, 0, 16, 16); g.fillStyle = '#e8f4f8'; g.fillRect(0, 0, 16, 1); g.fillRect(0, 15, 16, 1); g.fillRect(0, 0, 1, 16); g.fillRect(15, 0, 1, 16); g.fillStyle = 'rgba(255,255,255,.7)'; for (let i = 0; i < 4; i++) px(g, 3 + i, 6 - i, '#fff'); px(g, 4, 3, '#fff'); });
  paint('window_lit', (g, R) => { vary(g, R, '#dfe9ee', .06); g.fillStyle = '#6a4c2e'; g.fillRect(0, 0, 16, 1); g.fillRect(0, 15, 16, 1); g.fillRect(0, 0, 1, 16); g.fillRect(15, 0, 1, 16); g.fillRect(7, 0, 2, 16); g.fillRect(0, 7, 16, 1); });
  paint('white_wool', (g, R) => vary(g, R, '#e9ecec', .07));
  paint('quartz', (g, R) => { vary(g, R, '#ece6df', .04); });
  paint('terracotta', (g, R) => noiseFill(g, R, ['#b0582d', '#a24f28', '#bd6534', '#994a26', '#c46e3a']));
  paint('terracotta_red', (g, R) => noiseFill(g, R, ['#8f3d2b', '#9a4530', '#843726', '#a24c35']));
  paint('path_sand', (g, R) => noiseFill(g, R, ['#dcbd7c', '#d4b373', '#e3c587', '#cfae6d']));
  paint('sandstone', (g, R) => { vary(g, R, '#d8c08c', .08); g.fillStyle = '#c2a874'; g.fillRect(0, 12, 16, 1); g.fillRect(0, 4, 16, 1); });
  paint('cut_sandstone', (g, R) => bricks(g, R, ['#d9b98a', '#d2b080', '#dcc095'], '#b8966a', 16, 8, false));
  paint('bricks', (g, R) => bricks(g, R, ['#965c4a', '#8a5242', '#a0644f'], '#b9b0a5', 8, 4));
  paint('blue_bricks', (g, R) => bricks(g, R, ['#3e5c8f', '#36507f', '#46679c', '#3a5585'], '#2a3d5f', 8, 4));
  paint('blue_stone', (g, R) => bricks(g, R, ['#5a6f96', '#526688', '#62789f'], '#3e4d6a', 8, 8));
  paint('roof', (g, R) => bricks(g, R, ['#55463d', '#4c3e36', '#5e4e44'], '#3a2f29', 4, 4));
  paint('roof_dark', (g, R) => bricks(g, R, ['#3a3a40', '#33333a', '#424248'], '#26262b', 4, 4));
  paint('gravel', (g, R) => noiseFill(g, R, ['#857d7b', '#958d8a', '#6f6866', '#a39b98', '#7c7472']));
  paint('coarse_dirt', (g, R) => noiseFill(g, R, ['#77553b', '#8a6446', '#5e4330', '#6d4e36', '#9a7050']));
  paint('red_path', (g, R) => noiseFill(g, R, ['#93573a', '#a0613f', '#86503a', '#9a5a3c']));
  paint('chiseled', (g, R) => { vary(g, R, '#9d9a95', .08); g.strokeStyle = '#6e6b67'; g.lineWidth = 1; g.strokeRect(1.5, 1.5, 13, 13); g.strokeRect(4.5, 4.5, 7, 7); px(g, 7, 7, '#6e6b67'); px(g, 8, 8, '#6e6b67'); });
  paint('chest_front', (g, R) => { vary(g, R, '#a46c2b', .12); g.fillStyle = '#5b3a17'; g.fillRect(0, 0, 16, 1); g.fillRect(0, 15, 16, 1); g.fillRect(0, 0, 1, 16); g.fillRect(15, 0, 1, 16); g.fillRect(0, 6, 16, 1); g.fillStyle = '#c9c9c9'; g.fillRect(7, 5, 2, 4); });
  paint('chest_top', (g, R) => { vary(g, R, '#a46c2b', .12); g.fillStyle = '#5b3a17'; g.strokeStyle = '#5b3a17'; g.strokeRect(.5, .5, 15, 15); });
  paint('tallgrass', (g, R) => { g.clearRect(0, 0, 16, 16); for (let i = 0; i < 9; i++) { const x = Math.floor(R() * 16), hh = 6 + Math.floor(R() * 9); for (let y = 16 - hh; y < 16; y++) px(g, clamp(x + Math.round((y - 16) * (R() - .5) * .25), 0, 15), y, ['#5f9c3c', '#6caa45', '#4f8a32', '#80bb52'][Math.floor(R() * 4)]); } });
  paint('tallgrass_cine', (g, R) => { g.clearRect(0, 0, 16, 16); for (let i = 0; i < 8; i++) { const x = Math.floor(R() * 16), hh = 7 + Math.floor(R() * 9); for (let y = 16 - hh; y < 16; y++) px(g, x, y, y < 16 - hh + 3 ? '#d8d870' : ['#8cc04a', '#a2cf55', '#76ad3d'][Math.floor(R() * 3)]); } });
  paint('wheat', (g, R) => { g.clearRect(0, 0, 16, 16); for (let i = 0; i < 7; i++) { const x = 1 + i * 2; for (let y = 2; y < 16; y++) px(g, x, y, y < 7 ? ['#e0b04a', '#c9952e', '#eac063'][Math.floor(R() * 3)] : ['#b9923a', '#a07f2f', '#c7a24a'][Math.floor(R() * 3)]); } });
  paint('poppy', (g, R) => { g.clearRect(0, 0, 16, 16); for (let y = 8; y < 16; y++) px(g, 7, y, '#3f7f25'); px(g, 6, 11, '#3f7f25'); g.fillStyle = '#c1271a'; g.fillRect(5, 4, 5, 4); g.fillStyle = '#e03b28'; g.fillRect(6, 3, 3, 2); px(g, 7, 6, '#241010'); });
  paint('dandelion', (g, R) => { g.clearRect(0, 0, 16, 16); for (let y = 9; y < 16; y++) px(g, 7, y, '#3f7f25'); g.fillStyle = '#f0d32a'; g.fillRect(5, 5, 5, 4); g.fillStyle = '#fbe75b'; g.fillRect(6, 4, 3, 2); });
  paint('fence', (g, R) => vary(g, R, '#a07e4d', .12));
  paint('bush', (g, R) => noiseFill(g, R, ['#6a8f3a', '#5c7f31', '#789e44', '#4f7029']));
  paint('hedge', (g, R) => noiseFill(g, R, ['#3f7a3a', '#357032', '#4a8a44', '#2f6530']));
  paint('lapis', (g, R) => { for (let y = 0; y < 16; y++) for (let x = 0; x < 16; x++) px(g, x, y, ((x >> 2) + (y >> 2)) % 2 ? shade('#1e3fc8', 1 + (R() - .5) * .2) : shade('#1532a8', 1 + (R() - .5) * .2)); });
  paint('stripped_log', (g, R) => { for (let y = 0; y < 16; y++) for (let x = 0; x < 16; x++) px(g, x, y, shade(x % 4 === 0 ? '#8a6a3d' : '#a8834e', 1 + (R() - .5) * .1)); });
  paint('farmland', (g, R) => { noiseFill(g, R, ['#5a3a22', '#4e321c', '#663f25']); });
  paint('snow', (g, R) => vary(g, R, '#f2f7f8', .05));
  paint('wood_wall_cine', (g, R) => { for (let y = 0; y < 16; y++) for (let x = 0; x < 16; x++) px(g, x, y, shade(x % 8 === 0 ? '#5a3a20' : '#7a5230', 1 + (R() - .5) * .12)); });
}
// THREE texture cache
const TTEX = {};
function T(name, cine) {
  const k = name + (cine ? 'c' : 'g'); if (TTEX[k]) return TTEX[k];
  const t = new THREE.CanvasTexture(TEX[name]); t.magFilter = THREE.NearestFilter; t.minFilter = cine ? THREE.LinearMipmapLinearFilter : THREE.NearestMipmapLinearFilter;
  t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4; TTEX[k] = t; return t;
}
