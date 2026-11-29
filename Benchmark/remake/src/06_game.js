// ===================== gameplay-look shots (24.75 - 60.23s) =====================
function gameLights(scene, o = {}) {
  const amb = new THREE.HemisphereLight(o.sky || 0xffffff, o.ground || 0xb8b8b8, o.amb || 2.2); scene.add(amb);
  const sun = new THREE.DirectionalLight(0xffffff, o.sun || 1.4); sun.position.set(...(o.dir || [3, 10, 6])); scene.add(sun);
  return { amb, sun };
}
function mcSkyTex(top = '#7aa7ff', bottom = '#c3d8ff') { const c = mkCanvas(16, 256), g = c.getContext('2d'); const gr = g.createLinearGradient(0, 0, 0, 256); gr.addColorStop(0, top); gr.addColorStop(.62, bottom); gr.addColorStop(1, '#d8e6ff'); g.fillStyle = gr; g.fillRect(0, 0, 16, 256); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t; }
function skyDome(scene, top, bottom) { const m = new THREE.Mesh(new THREE.SphereGeometry(400, 24, 16), new THREE.MeshBasicMaterial({ map: mcSkyTex(top, bottom), side: THREE.BackSide, fog: false, depthWrite: false }));
  // remap uv so gradient goes by elevation
  const uv = m.geometry.attributes.uv, pos = m.geometry.attributes.position; for (let i = 0; i < uv.count; i++) { const y = pos.getY(i) / 400; uv.setXY(i, .5, clamp(.35 + y * 1.4, 0, 1)); }
  m.renderOrder = -10; scene.add(m); return m; }
function mcClouds(scene, seed = 'clouds', y = 70) { const v = new Vox(false); const R = rng(seed), n = vnoise(seed);
  for (let x = -40; x < 40; x++) for (let z = -40; z < 40; z++) if (n(x * .22, z * .22) > .66) v.b('white_wool', x * 6, y, z * 6, 6, 2, 6);
  const g = v.build(scene, false); g.children.forEach(m => { m.material = new THREE.MeshBasicMaterial({ color: 0xffffff, transparent: true, opacity: .85, fog: false }); }); return g; }
// ---------- the Hunger Games spawn ----------
let SPAWN = null;
const PED_R = 32, PED_N = 24; const pedPos = i => { const a = i / PED_N * Math.PI * 2 + Math.PI / 2; return [Math.cos(a) * PED_R, Math.sin(a) * PED_R]; };
function timberHouse(v, x0, z0, w, d, floors, R, roofT = 'roof_dark') {
  const x1 = x0 + w, z1 = z0 + d, y0 = 1; const fh = 3.5;
  v.box('cobble', x0, y0, z0, x1, y0 + 1, z1);
  for (let f = 0; f < floors; f++) { const yb = y0 + 1 + f * fh; v.box(f ? 'white_wool' : 'stone_bricks', x0 + .1, yb, z0 + .1, x1 - .1, yb + fh, z1 - .1);
    for (let x = x0; x <= x1; x += 3) { v.box('spruce_log', x - .1 - (x === x1 ? .4 : 0), yb, z1 - .2, x + .4 - (x === x1 ? .4 : 0), yb + fh, z1 + .05); v.box('spruce_log', x - .1 - (x === x1 ? .4 : 0), yb, z0 - .05, x + .4 - (x === x1 ? .4 : 0), yb + fh, z0 + .2); }
    v.box('spruce_log', x0 - .05, yb + fh - .4, z0 - .05, x1 + .05, yb + fh, z1 + .05);
    for (let x = x0 + 1; x < x1 - 1; x += 3) { v.box('glass', x + .3, yb + 1, z1 - .05, x + 1.7, yb + 2.5, z1 + .02); v.box('glass', x + .3, yb + 1, z0 - .02, x + 1.7, yb + 2.5, z0 + .05); } }
  const top = y0 + 1 + floors * fh; const steps = Math.ceil(d / 2) + 1;
  for (let i = 0; i < steps; i++) { v.box(roofT, x0 - .6, top + i * .7, z0 - .6 + i * .7, x1 + .6, top + i * .7 + .7, z1 + .6 - i * .7); }
  v.box('spruce_planks', x0, top, z0 + .5, x0 + .2, top + steps * .6, z1 - .5); v.box('spruce_planks', x1 - .2, top, z0 + .5, x1, top + steps * .6, z1 - .5);
  return top + steps * .7;
}
function spire(v, x, z, y, r, h, hr) { v.box('stone_bricks', x - r, y, z - r, x + r, y + h, z + r); for (let i = 0; i < hr; i++) { const k = r + .4 - i * (r + .4) / hr; v.box('roof_dark', x - k, y + h + i * .9, z - k, x + k, y + h + i * .9 + .9, z + k); } v.box('spruce_log', x - .1, y + h + hr * .9, z - .1, x + .1, y + h + hr * .9 + 1.4, z + .1); }
function buildSpawn() {
  if (SPAWN) return SPAWN;
  const scene = new THREE.Scene(); scene.fog = new THREE.Fog(0xc6dafc, 60, 190);
  skyDome(scene, '#78a6ff', '#bcd4ff'); mcClouds(scene, 'spawnclouds', 75); gameLights(scene, { dir: [4, 10, 7], amb: 2.6, sun: 1.5 });
  const v = new Vox(false), R = rng('spawn'), n = vnoise('spawnn');
  v.box('grass_flat', -150, -1, -150, 150, 0, 150);
  // coarse dirt / red path patches around the ring
  for (let i = 0; i < 160; i++) { const a = R() * Math.PI * 2, r = 18 + R() * 16; const x = Math.round(Math.cos(a) * r), z = Math.round(Math.sin(a) * r); v.box(R() < .5 ? 'red_path' : 'coarse_dirt', x, -.98, z, x + 1 + Math.floor(R() * 3), .015, z + 1 + Math.floor(R() * 2)); }
  for (let i = 0; i < 1600; i++) { const a = R() * Math.PI * 2, r = 19 + R() * 30; v.plant('tallgrass', Math.cos(a) * r, 0, Math.sin(a) * r, .8 + R() * .5); }
  // raised plaza + retaining wall + stairs (openings every 90deg)
  for (let x = -18; x <= 18; x++) for (let z = -18; z <= 18; z++) { const r = Math.hypot(x + .5, z + .5); if (r < 17.4) v.b(r > 15.5 || (Math.abs(x) + Math.abs(z)) % 7 === 0 ? 'stone_bricks_light' : 'smooth_stone', x, 0, z); }
  for (let a = 0; a < 140; a++) { const ang = a / 140 * Math.PI * 2; const deg = ((ang * 180 / Math.PI) % 90 + 90) % 90; const open = deg > 84 || deg < 6; const x = Math.cos(ang) * 17.9, z = Math.sin(ang) * 17.9;
    if (open) { for (let s = 0; s < 3; s++) { const rr = 18.2 + s * .8; v.b('smooth_stone', Math.cos(ang) * rr - .5, 0, Math.sin(ang) * rr - .5, 1, .75 - s * .25, 1); } }
    else { v.b('stone_bricks', x - .5, 0, z - .5, 1, 1.6, 1); v.b('stone_bricks_light', x - .55, 1.6, z - .55, 1.1, .3, 1.1); } }
  // colonnade ring
  for (let a = 0; a < 30; a++) { const ang = a / 30 * Math.PI * 2; const x = Math.cos(ang) * 13, z = Math.sin(ang) * 13; v.b('stone_bricks', x - .5, 1, z - .5, 1, 4, 1); v.b('polished', x - .65, 1, z - .65, 1.3, .6, 1.3); v.b('polished', x - .7, 4.6, z - .7, 1.4, .5, 1.4);
    const a2 = (a + .5) / 30 * Math.PI * 2; v.b('stone_bricks', Math.cos(a2) * 13 - 1.4, 5.1, Math.sin(a2) * 13 - 1.4, 2.8, .7, 2.8); v.b('stone_bricks', Math.cos(a2) * 13 - .8, 4.6, Math.sin(a2) * 13 - .8, 1.6, .5, 1.6);
    if (a % 2) for (let k = 0; k < 2; k++) v.b('hedge', Math.cos(a2) * (12.2 + k) - .5, 1, Math.sin(a2) * (12.2 + k) - .5, 1, .9, 1); }
  // trees inside & outside the wall
  for (let a = 0; a < 18; a++) { const ang = (a + .5) / 18 * Math.PI * 2; const deg = ang * 180 / Math.PI; if (deg > 76 && deg < 112) continue; tallSpruce(v, Math.round(Math.cos(ang) * 15.3), 1, Math.round(Math.sin(ang) * 15.3), 10 + Math.floor(R() * 4), R); }
  for (let a = 0; a < 30; a++) { const ang = a / 30 * Math.PI * 2 + R() * .2; const r = 21 + R() * 5; const deg = (ang * 180 / Math.PI) % 360; if (deg > 70 && deg < 128) continue; tallSpruce(v, Math.round(Math.cos(ang) * r), 0, Math.round(Math.sin(ang) * r), 11 + Math.floor(R() * 7), R); }
  for (let a = 0; a < 70; a++) { const ang = R() * Math.PI * 2; const r = 50 + R() * 40; (R() < .5 ? oakTree : spruceTree)(v, Math.round(Math.cos(ang) * r), 0, Math.round(Math.sin(ang) * r), 4 + Math.floor(R() * 4), R); }
  // central keep + surrounding houses + spires
  const top = timberHouse(v, -7, -6, 14, 12, 2, R);
  spire(v, -7, -6, 1, 1.6, 17, 8); spire(v, 7, -6, 1, 1.6, 17, 8); spire(v, 0, -2, 9, 1.8, 14, 10); spire(v, -7, 6, 1, 1.3, 13, 6);
  // porch with cobblestone pillars (where the first chest is)
  v.box('spruce_planks', -6, 4.6, 6, 6, 5.0, 9.2); v.box('roof', -6.4, 5.0, 6, 6.4, 5.4, 9.6);
  for (const x of [-5.5, -1.5, 2.5, 5.0]) v.box('cobble', x, 1, 8.4, x + .9, 4.6, 9.3);
  v.box('oak_planks', -1.0, 1, 5.95, .8, 3.2, 6.0); v.b('chest', 3.2, 1, 6.8, .9, .9, .9); v.box('oak_planks', -5, 1, 6.6, -3.5, 1.8, 7.2);
  timberHouse(v, -14, -2, 5, 6, 1, R); timberHouse(v, 9, -2, 5, 6, 1, R, 'roof'); timberHouse(v, -5, -14, 10, 5, 1, R);
  // pedestals
  for (let i = 0; i < PED_N; i++) { const [x, z] = pedPos(i); v.b('polished', x - .5, 0, z - .5, 1, 1, 1); v.b('chiseled', x - .45, .95, z - .45, .9, .1, .9);
    for (const [dx, dz] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) v.b('stone_bricks', x - .5 + dx, 0, z - .5 + dz, 1, .5, 1); for (const [dx, dz] of [[1, 1], [-1, 1], [1, -1], [-1, -1]]) v.b('stone', x - .5 + dx, 0, z - .5 + dz, 1, .5, 1); }
  v.build(scene, false);
  // players on pedestals (index 0 = ours, at +z)
  const players = []; for (let i = 0; i < PED_N; i++) { if (i === 0) { players.push(null); continue; } const [x, z] = pedPos(i); const skin = i === 1 ? SK.sword : (i === 23 ? SK.diamond : SK.rand[i % 10]);
    const p = makePlayer(skin, false, { tag: i === 1 ? 'Sword4000' : null }); p.root.position.set(x, 1, z); p.root.rotation.y = Math.atan2(-x, -z); if (p.tag) p.tag.visible = false; scene.add(p.root); players.push(p); }
  // campfire smoke above the keep
  const smoke = new THREE.Group(); const sm = new THREE.MeshBasicMaterial({ color: 0x9a9a9a, transparent: true, opacity: .5 }); for (let i = 0; i < 18; i++) { const b = new THREE.Mesh(new THREE.BoxGeometry(.5, .5, .5), sm); smoke.add(b); } smoke.position.set(2, top, -1); scene.add(smoke);
  const others = [makePlayer(SK.dark, false), makePlayer(SK.rand[6], false, { tag: 'InProper' })]; others.forEach(p => scene.add(p.root));
  SPAWN = { scene, players, smoke, others }; return SPAWN;
}
function spawnUpdate(S, t) {
  S.smoke.children.forEach((b, i) => { const k = ((t * .4 + i / 18) % 1); b.position.set(Math.sin(i * 2.3 + t) * .3 * k, k * 9, Math.cos(i * 1.7) * .3 * k); b.scale.setScalar(.6 + k * 1.2); });
  S.players.forEach((p, i) => { if (!p) return; const [x, z] = pedPos(i); p.root.position.set(x, 1, z); p.root.rotation.y = Math.atan2(-x, -z) + Math.sin(t * .7 + i) * .25; p.pose({ idle: t + i, yaw: Math.sin(t * .5 + i * 2) * .5, pitch: Math.sin(t * .3 + i) * .15 }); });
  S.others.forEach(p => p.root.visible = false);
}
// ---------- the map (shot 7) ----------
let MAPC = null;
function drawMapCanvas() {
  const w = 1000, h = 580, c = mkCanvas(w, h), g = c.getContext('2d'), R = rng('map'), n = vnoise('mapn'), n2 = vnoise('snow');
  const img = g.createImageData(w, h); const d = img.data;
  const snowAt = (x, y) => { let s = 0; for (const [cx, cy, rx, ry] of [[150, 70, 110, 60], [480, 30, 60, 35], [720, 10, 40, 25], [930, 60, 80, 50], [860, 330, 150, 110], [950, 470, 80, 120], [130, 480, 110, 70], [420, 470, 170, 80], [50, 330, 60, 80]]) s = Math.max(s, 1 - Math.hypot((x - cx) / rx, (y - cy) / ry)); return s + (fbm(n2, x * .02, y * .02) - .5) * .7; };
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) { const i = (y * w + x) * 4; let r, gg, b; const tree = n(x * .45, y * .45);
    const s = snowAt(x, y); const cl = Math.hypot((x - 480) / 165, (y - 315) / 80);
    if (s > .1) { const k = tree > .72 ? .62 : (tree > .6 ? .86 : 1); r = 235 * k; gg = 240 * k; b = 242 * k; if (s > .35 && fbm(n, x * .01 + 7, y * .01) > .58) { r = 120; gg = 160; b = 225; } }
    else if (cl < 1) { r = 98; gg = 150; b = 70; if (cl < .55) { r = 120; gg = 115; b = 110; } }
    else { const k = .65 + tree * .5; r = 45 * k; gg = 95 * k; b = 30 * k; if (fbm(n, x * .03, y * .03) < .3) { r = 70; gg = 110; b = 45; } }
    d[i] = r; d[i + 1] = gg; d[i + 2] = b; d[i + 3] = 255; }
  g.putImageData(img, 0, 0);
  // cornucopia town (center)
  for (let i = 0; i < 40; i++) { const a = R() * Math.PI * 2, r = R() * 70; g.fillStyle = ['#5a4636', '#6b5444', '#3d3a3a', '#7a6a5a'][i % 4]; g.fillRect(480 + Math.cos(a) * r - 8, 315 + Math.sin(a) * r * .55 - 6, 14 + R() * 10, 10 + R() * 8); }
  for (let i = 0; i < 24; i++) { const a = i / 24 * Math.PI * 2; g.fillStyle = '#244a1e'; g.fillRect(480 + Math.cos(a) * 95 - 3, 315 + Math.sin(a) * 52 - 6, 6, 10); }
  g.fillStyle = '#2a4fd0'; g.fillRect(500, 300, 8, 6);
  // structures
  g.fillStyle = '#6f6f6f'; g.fillRect(270, 300, 80, 16); g.fillStyle = '#505050'; for (let i = 0; i < 4; i++) g.fillRect(278 + i * 18, 316, 8, 38); g.fillStyle = '#e06a20'; g.fillRect(310, 340, 6, 14);
  g.fillStyle = '#3c3c44'; g.fillRect(28, 260, 30, 50); g.fillStyle = '#55555e'; g.fillRect(32, 250, 22, 14);
  g.fillStyle = '#4c4c52'; g.fillRect(430, 465, 34, 40); g.fillStyle = '#6a6a72'; g.fillRect(800, 150, 30, 18);
  g.fillStyle = '#3a6ad0'; g.fillRect(620, 420, 4, 30);
  MAPC = c; return c;
}
function paperPath(g, x, y, w, h, R, j = 14) { const pts = []; const step = 18;
  for (let i = 0; i <= w; i += step) pts.push([x + i, y + (R() * j - j / 2) - 4]); for (let i = 0; i <= h; i += step) pts.push([x + w + (R() * j - j / 2) + 4, y + i]);
  for (let i = w; i >= 0; i -= step) pts.push([x + i, y + h + (R() * j - j / 2) + 4]); for (let i = h; i >= 0; i -= step) pts.push([x + (R() * j - j / 2) - 4, y + i]);
  g.beginPath(); pts.forEach(([a, b], i) => { const qa = Math.round(a / 6) * 6, qb = Math.round(b / 6) * 6; i ? g.lineTo(qa, qb) : g.moveTo(qa, qb); }); g.closePath(); }
let PLANKS = null;
function planksCanvas() { const c = mkCanvas(W, H), g = c.getContext('2d'); g.imageSmoothingEnabled = false; const t = TEX.oak_planks; const s = 30; for (let y = 0; y < H + 60; y += 16 * s) for (let x = 0; x < W + 40; x += 16 * s) g.drawImage(t, x - 40, y - 60, 16 * s, 16 * s);
  g.fillStyle = 'rgba(0,0,0,.08)'; g.fillRect(0, 0, W, H); PLANKS = c; return c; }
function mapLabel(ctx, txt, x, y, k) { if (k <= 0) return; ctx.save(); ctx.globalAlpha = clamp(k * 2); const s = 3; const w = mcWidth(txt, s) + 16; const sc = .6 + .4 * easeOut(clamp(k)); ctx.translate(x, y); ctx.scale(sc, sc);
  ctx.fillStyle = '#0c0c0c'; ctx.fillRect(-w / 2, -40, w, 32); mcText(ctx, txt, -w / 2 + 8, -35, s, '#fff', false); ctx.fillStyle = '#0c0c0c'; ctx.fillRect(-7, -8, 14, 26); ctx.fillStyle = '#fff'; ctx.fillRect(-4, -6, 8, 20); ctx.restore(); }
function drawMapScene(ctx, lt, oy = 0) {
  ctx.save(); ctx.translate(0, oy); ctx.drawImage(PLANKS || planksCanvas(), 0, 0);
  const appear = easeOut(inv(1.05, 1.6, lt)); if (appear > 0) {
    const mx = 200, my = 72, mw = 1520, mh = 880; const R = rng('paper');
    ctx.save(); const sc = lerp(.92, 1, appear); ctx.translate(W / 2, H / 2 + 20); ctx.scale(sc, sc); ctx.translate(-W / 2, -H / 2 - 20); ctx.globalAlpha = clamp(appear * 1.6);
    ctx.shadowColor = 'rgba(0,0,0,.45)'; ctx.shadowBlur = 24; ctx.shadowOffsetY = 10; ctx.fillStyle = '#e8d6ac'; paperPath(ctx, mx - 18, my - 18, mw + 36, mh + 36, R, 16); ctx.fill(); ctx.shadowColor = 'transparent';
    ctx.fillStyle = '#c9b383'; paperPath(ctx, mx - 6, my - 6, mw + 12, mh + 12, rng('paper2'), 10); ctx.fill();
    ctx.save(); paperPath(ctx, mx, my, mw, mh, rng('paper3'), 8); ctx.clip(); ctx.imageSmoothingEnabled = true; ctx.drawImage(MAPC, mx, my, mw, mh); ctx.restore();
    // corner curl while unfolding
    const curl = 1 - easeOut(inv(1.05, 1.7, lt)); if (curl > 0) { const cs = 260 * curl; ctx.fillStyle = '#b39a6a'; ctx.beginPath(); ctx.moveTo(mx + mw + 18, my - 18); ctx.lineTo(mx + mw + 18 - cs, my - 18); ctx.lineTo(mx + mw + 18, my - 18 + cs); ctx.closePath(); ctx.fill();
      ctx.fillStyle = '#efe0bb'; ctx.beginPath(); ctx.moveTo(mx + mw + 18 - cs, my - 18); ctx.lineTo(mx + mw + 18 - cs * .7, my - 18 + cs * .7); ctx.lineTo(mx + mw + 18, my - 18 + cs); ctx.closePath(); ctx.fill(); }
    ctx.restore();
    const L = (txt, fx, fy, t0) => mapLabel(ctx, txt, mx + fx * mw, my + fy * mh, inv(t0, t0 + .3, lt));
    L('Tower', .45, .66, 1.7); L('Home', .19, .3, 2.2); L('Cornucopia', .48, .43, 2.25); L('Castle', .74, .27, 2.75);
  }
  ctx.restore();
}
SHOTS.push({ name: 'map', start: 24.75, end: 30.35, flat: true,
  draw(ctx, lt, t) { const k = easeIn(inv(5.0, 5.6, lt));
    if (k > 0) { // whip-tilt down into the pedestal shot
      const sh = SHOT_BY.pedestal; drawShot(sh, sh.start, SCR.g); const off = k * H, mb = 10 * Math.sin(k * Math.PI);
      // composite unblurred into a scratch buffer, then apply one cheap half-res blur
      const tmp = SCR2.g; tmp.fillStyle = '#000'; tmp.fillRect(0, 0, W, H); tmp.drawImage(SCR.c, 0, H - off); drawMapScene(tmp, lt, -off);
      ctx.drawImage(SCR2.c, 0, 0); if (mb > .5) blurDraw(ctx, SCR2.c, mb); }
    else drawMapScene(ctx, lt, 0); }
});
// ---------- shot 8: Sword4000 on his pedestal ----------
SHOTS.push({ name: 'pedestal', start: 30.35, end: 33.47,
  init() { const S = buildSpawn(); const cam = new THREE.PerspectiveCamera(56, W / H, .1, 500); return { scene: S.scene, cam, S }; },
  update(s, t) { spawnUpdate(s.S, t + 30); const m = s.S.players[1]; m.tag.visible = true; m.root.rotation.y = Math.atan2(-m.root.position.x, -m.root.position.z) + Math.PI + .15; m.pose({ idle: t, yaw: Math.sin(t * 1.4) * .15 });
    const [x, z] = pedPos(1); const dir = new THREE.Vector3(x, 0, z).normalize(); const k = t / 3.1;
    const pos = new THREE.Vector3(x, 0, z).addScaledVector(dir, 4.6 - k * .5); pos.y = 1.55; const side = new THREE.Vector3(-dir.z, 0, dir.x); pos.addScaledVector(side, -.3 + k * .2);
    s.cam.position.copy(pos); s.cam.lookAt(x * .8 + side.x * -.1, 2.15, z * .8 + side.z * -.1); }
});
// ---------- shot 9: wide establishing shot of the spawn ----------
SHOTS.push({ name: 'wide', start: 33.47, end: 38.0,
  init() { const S = buildSpawn(); const cam = new THREE.PerspectiveCamera(50, W / H, .1, 600); return { scene: S.scene, cam, S }; },
  update(s, t) { spawnUpdate(s.S, t + 33); s.S.players[1].tag.visible = false; const k = t / 4.5; const a = Math.PI / 2 + .3 - k * .06; const r = 52 - k * 1.5;
    s.cam.position.set(Math.cos(a) * r, 15 + k * .3, Math.sin(a) * r); s.cam.lookAt(0, 9, 0); }
});
// ---------- shot 10: PvP footage in the dark forest ----------
SHOTS.push({ name: 'pvp', start: 38.0, end: 42.9,
  init() {
    const scene = new THREE.Scene(); scene.fog = new THREE.Fog(0x55705a, 10, 46); skyDome(scene, '#4a6a8c', '#6d8aa0');
    gameLights(scene, { amb: 1.15, sun: .55, sky: 0xc8d8ff, ground: 0x6a7a6a });
    const v = new Vox(false), R = rng('pvp');
    v.box('grass_flat', -60, -1, -60, 60, 0, 60); for (let i = 0; i < 40; i++) { const x = Math.floor((R() - .5) * 40), z = Math.floor((R() - .5) * 40); v.box('coarse_dirt', x, -.98, z, x + 2, .012, z + 1); }
    for (let i = 0; i < 26; i++) { const x = Math.round((R() - .5) * 44), z = Math.round(-4 - R() * 34); if (Math.abs(x) < 3 && z > -12) continue; tallSpruce(v, x, 0, z, 12 + Math.floor(R() * 8), R); }
    for (let i = 0; i < 10; i++) { const x = Math.round((R() - .5) * 30), z = Math.round(4 - R() * 20); if (Math.abs(x) < 3) continue; v.box('dark_planks', x, 0, z, x + 2, 9, z + 2); v.box('leaves', x - 3, 8, z - 3, x + 5, 11, z + 5); }
    v.box('spruce_log', 2.2, 0, -1.5, 3.4, 14, -.3);
    for (let i = 0; i < 500; i++) v.plant('tallgrass', (R() - .5) * 40, 0, (R() - .5) * 40, .9);
    v.build(scene, false);
    const P = { C: makePlayer(SK.diamond, false, { sword: 'diamond', tag: 'conexion', tagIcon: true }) }; scene.add(P.C.root);
    const cam = new THREE.PerspectiveCamera(70, W / H, .05, 400); scene.add(cam);
    const fpSword = swordMesh('diamond', false); fpSword.scale.setScalar(1.3); const hold = new THREE.Group(); hold.add(fpSword); cam.add(hold); hold.position.set(.55, -.55, -.75); fpSword.rotation.set(0, -.6, .3);
    return { scene, cam, P, hold };
  },
  update(s, t) { const C = s.P.C; const lt = t;
    // conexion strafes and attacks; camera is the player fighting him
    const cx = Math.sin(lt * 2.3) * 1.2 + .3, cz = -3.2 + Math.sin(lt * 1.3) * .8 + (lt > 1.6 && lt < 2.4 ? 1.6 : 0);
    C.root.position.set(cx, Math.max(0, Math.sin(lt * 5) * .5), cz); C.root.rotation.y = Math.atan2(-cx, 3 - cz) * .9; C.pose({ walk: lt * 9, amp: .7, attack: (lt * 2.2) % 1, hold: true, hurt: (lt * 3.1) % 1 < .25 ? .8 : 0 });
    const c = s.cam; const shake = lt < 3.5 ? 1 : .5; c.position.set(Math.sin(lt * 1.7) * .8 + wob(lt, 3, 1) * .15 * shake, 1.62 + Math.abs(Math.sin(lt * 9)) * .08, 1.5 + Math.sin(lt * .9) * .5);
    c.lookAt(cx + wob(lt, 4, 2) * .9 * shake, 1.3 + wob(lt, 3.5, 3) * .5, cz); c.rotation.z += wob(lt, 2, 4) * .05;
    s.hold.visible = lt < 2.3; const sw = (lt * 2.6) % 1; s.hold.rotation.set(sw < .3 ? -sw * 3 : -.9 + (sw - .3) * 1.3, 0, 0);
    s.apple = lt >= 2.3; s.blur = lt > 3.5 ? 5 : (lt > 1.9 && lt < 2.5 ? 2 : 0); s.dark = .15;
  },
  post(ctx, s, lt) { // first-person golden apple, crit particles, conexion's HUD shield icon
    if (s.apple) drawGoldenApple(ctx, 820 + wob(lt, 3, 9) * 30, 610 + Math.abs(Math.sin(lt * 9)) * 18, 30);
    const R = rng('crit' + Math.floor(lt * 3)); for (let i = 0; i < 12; i++) { const ph = (lt * 3) % 1; const x = 960 + (R() - .5) * 900 * (.4 + ph), y = 380 + (R() - .5) * 500 * (.4 + ph); drawCrit(ctx, x, y, 14 + R() * 18, 1 - ph); }
    drawHotbar(ctx, 8, { hearts: 9, armor: true, alpha: .9 });
  }
});
// ---------- shots 11-14: first-person countdown, run & chest ----------
const FP_KEYS = [ // t, x, y(eye), z, yaw, pitch
  [42.9, 0, 2.62, 32, 0, -.03], [45.2, 0, 2.62, 32, .05, -.02], [46.0, 0, 2.62, 32, -.04, -.04], [49.6, 0, 2.62, 32, 0, -.03], [50.6, 0, 2.62, 32, 0, -.02],
  [50.95, 0, 2.62, 31.9, -.62, -.03], [51.35, 0, 2.3, 31.2, -.55, -.03], [51.8, -.2, 1.62, 29.4, .12, -.06], [52.6, -.6, 1.62, 25.6, .28, -.1], [53.4, -1.0, 1.62, 21.6, .3, -.14],
  [54.0, -1.2, 2.1, 19.0, .05, -.1], [54.5, -1.4, 2.62, 16.6, -.25, -.12], [55.0, -1.0, 2.62, 14.6, -.05, -.08], [55.5, -.4, 2.62, 13.0, .2, -.1], [56.2, .2, 2.62, 11.6, .35, -.04],
  [57.0, .6, 2.62, 10.9, .05, -.02], [57.6, .9, 2.62, 10.0, -.1, -.05], [58.2, 1.0, 2.62, 8.9, -.35, -.1], [58.7, 1.2, 2.62, 7.9, -.8, -.14], [59.0, 1.4, 2.62, 7.6, -1.2, -.2], [60.3, 1.45, 2.62, 7.6, -1.3, -.18]];
function fpAt(t) { const k = FP_KEYS; if (t <= k[0][0]) return k[0].slice(1); for (let i = 1; i < k.length; i++) if (t < k[i][0]) { const a = k[i - 1], b = k[i]; const u = ease((t - a[0]) / (b[0] - a[0])); return a.slice(1).map((v, j) => lerp(v, b[j + 1], u)); } return k[k.length - 1].slice(1); }
SHOTS.push({ name: 'fp', start: 42.9, end: 60.3,
  init() { const S = buildSpawn(); const cam = new THREE.PerspectiveCamera(70, W / H, .05, 600); S.scene.add(cam);
    const blk = new THREE.Mesh(new THREE.BoxGeometry(.34, .34, .34), texMat('lapis', false, { plainUv: true })); blk.position.set(.62, -.5, -.78); blk.rotation.set(.05, .8, 0); cam.add(blk); blk.visible = false;
    return { scene: S.scene, cam, S, blk }; },
  update(s, t, T) { const S = s.S; spawnUpdate(S, T); s.blk.visible = true; S.players[1].tag.visible = false;
    // other tributes sprint toward the cornucopia after GO
    if (T > 49.5) S.players.forEach((p, i) => { if (!p) return; const [x, z] = pedPos(i); const k = clamp((T - 49.6 - (i % 5) * .1) * .9 / 7); const sp = 1 - k * .55;
      p.root.position.set(x * sp, k > .05 ? 0 : 1, z * sp); p.root.rotation.y = Math.atan2(-x, -z); if (k > 0) p.pose({ walk: T * 11 + i, amp: .9, lean: .15 }); });
    const io = S.others[1]; if (T > 56) { io.root.visible = true; io.root.position.set(5.6, 1, 5.2); io.root.rotation.y = -1.2; io.pose({ walk: T * 6, amp: .5, attack: (T * 1.5) % 1 }); io.tag.visible = true; }
    const [x, y, z, yaw, pitch] = fpAt(T); const run = T > 51.4 && T < 58.6; const bob = run ? Math.sin(T * 14) * .05 : 0;
    s.cam.position.set(x + (run ? Math.cos(T * 7) * .03 : 0), y + bob, z); s.cam.rotation.set(pitch + wob(T, .6, 5) * .01, yaw + wob(T, .5, 6) * .015, 0, 'YXZ');
    s.blk.position.set(.6 + (run ? Math.cos(T * 7) * .03 : 0), -.46 + (run ? Math.abs(Math.sin(T * 7)) * -.04 : 0), -.8);
    s.blur = T < 44.0 ? 7 : lerp(7, 0, inv(44.0, 44.45, T)); s.chest = T >= 59.0;
  },
  post(ctx, s, lt, T) { drawFpHud(ctx, T, s); }
});
