// ===================== cinematic shots (0 - 24.75s) =====================
const SHOTS = [];
function cineSky(top = '#3f9be6', bottom = '#cfe9f7', seed = 'sky', clouds = 14) {
  const c = mkCanvas(960, 540), g = c.getContext('2d'); const gr = g.createLinearGradient(0, 0, 0, 540); gr.addColorStop(0, top); gr.addColorStop(1, bottom); g.fillStyle = gr; g.fillRect(0, 0, 960, 540);
  const R = rng(seed); for (let i = 0; i < clouds; i++) { const x = R() * 960, y = R() * 220, w = 60 + R() * 140, h = 14 + R() * 18; g.fillStyle = 'rgba(255,255,255,.95)';
    for (let k = 0; k < 4; k++) { const ww = w * (.4 + R() * .6), hh = h * (.6 + R() * .5); g.fillRect(Math.round(x + (R() - .5) * w * .6), Math.round(y + (R() - .5) * h), Math.round(ww), Math.round(hh)); }
    g.fillStyle = 'rgba(214,228,240,.9)'; g.fillRect(Math.round(x - w * .2), Math.round(y + h * .6), Math.round(w * .8), 5); }
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t;
}
function cineLights(scene, o = {}) {
  const hemi = new THREE.HemisphereLight(o.sky || 0xcfe6ff, o.ground || 0x9a7a50, o.hemi || 1.6); hemi.layers.enableAll(); scene.add(hemi);
  const sun = new THREE.DirectionalLight(o.sun || 0xfff1d6, o.sunI || 3.2); sun.position.set(...(o.dir || [-12, 18, 10])); sun.target.position.set(...(o.target || [0, 0, 0])); scene.add(sun.target);
  sun.castShadow = true; sun.shadow.mapSize.set(2048, 2048); const sc = sun.shadow.camera; const e = o.ext || 18; sc.left = -e; sc.right = e; sc.top = e; sc.bottom = -e; sc.near = 1; sc.far = 80; sun.shadow.bias = -.0006; sun.shadow.normalBias = .03; sun.shadow.radius = 4;
  sun.layers.enableAll(); scene.add(sun); return { hemi, sun };
}
function addPlayer(scene, skin, o = {}) { const p = makePlayer(skin, o.cine !== false, o); scene.add(p.root); p.root.position.set(o.x || 0, o.y || 0, o.z || 0); p.root.rotation.y = o.ry || 0; return p; }
const face = (dx, dz) => Math.atan2(dx, dz);
// death "poof" particles (minecraft style) - simple white cubes
function poof(scene, cine) { const g = new THREE.Group(); const m = new THREE.MeshStandardMaterial({ color: 0xf0f0f0, roughness: 1, transparent: true }); const R = rng('poof');
  for (let i = 0; i < 14; i++) { const b = new THREE.Mesh(new THREE.BoxGeometry(.12, .12, .12), m); b.userData.v = [(R() - .5) * 1.2, R() * 1.4 + .3, (R() - .5) * 1.2]; g.add(b); }
  g.visible = false; scene.add(g); g.set = (pos, k) => { g.visible = k > 0 && k < 1; g.position.copy(pos); m.opacity = 1 - k; g.children.forEach(b => { b.position.set(b.userData.v[0] * k, b.userData.v[1] * k + .6, b.userData.v[2] * k); b.scale.setScalar(1 + k); }); }; return g; }
function lerpPath(keys, t) { // keys [[t,x,z],...]
  if (t <= keys[0][0]) return keys[0].slice(1); for (let i = 1; i < keys.length; i++) if (t < keys[i][0]) { const a = keys[i - 1], b = keys[i], k = (t - a[0]) / (b[0] - a[0]); return a.slice(1).map((v, j) => lerp(v, b[j + 1], k)); }
  return keys[keys.length - 1].slice(1); }
function act(p, keys, t, extra = {}) { // move along path, auto-face, walk anim
  const [x, z] = lerpPath(keys, t); const [x2, z2] = lerpPath(keys, t + .05); const dx = x2 - x, dz = z2 - z; const sp = Math.hypot(dx, dz) / .05;
  p.root.position.x = x; p.root.position.z = z; if (sp > .05 && !extra.noFace) p.root.rotation.y = face(dx, dz); else if (extra.ry != null) p.root.rotation.y = extra.ry;
  return sp; }

// ---------------------------------------------------------------- SHOT 1: village brawl
SHOTS.push({ name: 'village', start: 0, end: 11.7, cine: true, dof: 3.2,
  init() {
    const scene = new THREE.Scene(); scene.background = cineSky('#3c98e2', '#d8ecf5', 'v1', 16); scene.fog = new THREE.Fog(0xd9e6ea, 30, 90);
    cineLights(scene, { dir: [-14, 16, 12], sunI: 3.4, hemi: 1.5, ext: 20 });
    const v = new Vox(true), R = rng('village'), n = vnoise('vg');
    for (let x = -22; x < 22; x++) for (let z = -26; z < 13; z++) { const g = fbm(n, x * .18, z * .18) > .53; const far = z < -9 ? 1 : 0; v.b(g ? 'grass_flat' : (n(x * .5, z * .5) > .62 ? 'terracotta_red' : 'terracotta'), x, -1, z, 1, 1, 1, far); }
    // low wall + hedges behind the action
    for (let x = -16; x < 4; x++) { const t = R() < .3 ? 'blue_stone' : (R() < .5 ? 'granite_blk' : 'cobble'); v.b(t, x, 0, -3, 1, R() < .5 ? 1 : 1.25, 1); }
    for (const [x, z, sz] of [[-7, -2.2, 1.1], [-5.8, -2.0, 1.0], [-10, -2.3, 1.2], [-2.6, -2.1, .9], [.4, -2.4, 1.3], [-.9, -4.4, 1.6], [2.2, -4.0, 1.2]]) v.b(R() < .5 ? 'hedge' : 'bush', x, 0, z, sz, sz, sz);
    v.b('bush', -4.2, 0, -4.4, 1.2, 1.3, 1.2);
    // foreground granite blocks right + left leafy cubes
    v.b('granite_blk', 4.6, 0, 4.3, 1.4, 1.4, 1.4); v.b('granite_blk', 5.4, 0, 2.9, 1.4, 2.3, 1.4); v.b('granite_blk', 4.8, 1.4, 4.4, 1.0, .7, 1.0);
    v.b('bush', -7.6, 0, 1.6, 1.1, 1.0, 1.1); v.b('leaves_cine2', -6.6, 0, 2.0, 1.0, .9, 1.0); v.b('bush', -8.4, 0, 3.0, 1.0, 1.1, 1.0); v.b('hedge', 3.2, 0, .3, 1.0, .9, 1.0);
    for (let i = 0; i < 60; i++) { const x = (R() - .5) * 24, z = -4 + R() * 7.5; if (Math.abs(x) < 3.5 && z > -1.5) continue; v.plant('tallgrass_cine', x, 0, z, .55 + R() * .45); }
    for (let i = 0; i < 14; i++) v.plant('tallgrass_cine', 3.2 + R() * 2.5, 0, 1 + R() * 3.5, .6 + R() * .3);
    // building on the right: round tower + blue timber facade with balcony planter
    const TX = 3.6, TZ = -7.5, TR = 2.1;
    for (let y = 0; y < 17; y++) for (let a = 0; a < 18; a++) { const ang = a / 18 * Math.PI * 2; const x = TX + Math.cos(ang) * TR, z = TZ + Math.sin(ang) * TR; v.b(y % 5 === 4 ? 'cut_sandstone' : (y < 2 ? 'granite_blk' : (y % 3 ? 'terracotta' : 'sandstone')), x - .5, y, z - .5, 1.05, 1, 1.05, 1); }
    for (let a = 0; a < 22; a++) { const ang = a / 22 * Math.PI * 2, r = TR + .8; v.b('spruce_planks', TX + Math.cos(ang) * r - .5, 7.2, TZ + Math.sin(ang) * r - .5, 1, .35, 1, 1); v.b('dark_planks', TX + Math.cos(ang) * r - .25, 7.55, TZ + Math.sin(ang) * r - .25, .5, .5, .5, 1); }
    v.box('blue_bricks', 4.6, 0, -4.2, 16, 13, -3.2); v.box('dark_planks', 4.4, 0, -3.3, 5.0, 13, -2.8); v.box('dark_planks', 9.4, 0, -3.3, 10.0, 13, -2.8); v.box('dark_planks', 4.4, 5.4, -3.3, 16, 5.9, -2.8); v.box('dark_planks', 4.4, 9.6, -3.3, 16, 10.1, -2.8);
    v.box('dark_planks', 6.2, 0, -3.3, 8.6, 3.8, -3.15); v.box('spruce_planks', 6.5, 0, -3.35, 8.3, 3.4, -3.25); v.box('terracotta', 6.6, 0, -3.4, 8.2, .6, -3.3);
    v.box('bricks', 5.6, 6.0, -3.0, 9.4, 6.8, -1.8); for (let i = 0; i < 6; i++) v.plant('tallgrass', 5.9 + i * .6, 6.8, -2.4, 1.0);
    v.box('dark_planks', 5.2, 5.9, -2.9, 9.8, 6.05, -1.6); v.box('stripped_log', 10.6, 0, -3.0, 11.2, 5.4, -2.4);
    v.box('granite_blk', 10.2, 0, -2.6, 16, 1.2, -1.4);
    // stylised trees (blurred background layer)
    cineTree(v, -1.4, 0, -8, 8.5, R, 'leaves_cine', 1, .9); cineTree(v, -7, 0, -9.5, 5.5, R, 'leaves_cine2', 1, .85); cineTree(v, -12, 0, -11, 6, R, 'leaves_cine2', 1);
    cineTree(v, 1.6, 0, -14, 6.5, R, 'leaves_cine', 1, .85); cineTree(v, -4.5, 0, -16, 7, R, 'leaves_cine2', 1); cineTree(v, -16, 0, -17, 6, R, 'leaves_cine2', 1); cineTree(v, -9, 0, -21, 6, R, 'leaves_cine', 1); cineTree(v, -1, 0, -23, 5, R, 'leaves_cine2', 1);
    // distant hill + white towers
    v.box('grass_flat', -40, -1, -60, 10, 3, -30, 1); v.box('quartz', -24, 3, -46, -10, 6, -40, 1);
    for (const [x, h] of [[-21, 15], [-15, 12], [-26, 9]]) { v.box('quartz', x, 3, -45, x + 3, 3 + h, -42, 1); v.box('quartz', x - .4, 3 + h, -45.4, x + 3.4, 4 + h, -41.6, 1); for (let y = 6; y < h; y += 3) v.box('terracotta', x + 1, 3 + y, -41.9, x + 2, 4.2 + y, -41.8, 1); }
    v.build(scene);
    const S = SK, P = {};
    P.A = addPlayer(scene, S.suit, { x: -1.6, z: 2.5 }); P.B = addPlayer(scene, S.sword, { x: 2.4, z: 3 });
    P.C = addPlayer(scene, S.purple, { sword: 'diamond', crown: true }); P.D = addPlayer(scene, S.knight, { sword: 'iron' });
    P.E = addPlayer(scene, S.hood, { sword: 'netherite' }); P.F = addPlayer(scene, S.skull, { sword: 'iron' }); P.Br = addPlayer(scene, S.brown, { sword: 'iron' });
    P.G = addPlayer(scene, S.bandit); P.Hp = addPlayer(scene, S.pink, { sword: 'stone' });
    P.C.crown.scale.setScalar(.8);
    const cam = new THREE.PerspectiveCamera(38, W / H, .1, 200);
    return { scene, cam, P, poofA: poof(scene, true) };
  },
  update(s, t) {
    const P = s.P;
    // A: walks in, gets slashed by purple, dies & poofs
    if (t < 2.1) { P.A.root.visible = true; act(P.A, [[0, -1.7, 2.2], [1.5, -1.6, 3.1]], Math.min(t, 1.5), { ry: 0 }); const d = smooth(1.45, 1.85, t); P.A.pose({ walk: t * 5, amp: t < 1.4 ? .5 : 0, hurt: t > 1.4 ? 1 : 0, die: d, dieDir: -1 }); }
    else P.A.root.visible = false; s.poofA.set(new THREE.Vector3(-1.6, 0, 3.1), inv(1.9, 2.6, t));
    // B: Mario walks toward cam then runs away behind building
    { act(P.B, [[0, 2.5, 2.6], [1.3, 2.35, 3.2], [1.6, 2.4, 3.1], [3.2, 4.2, -2.6]], t); const run = t > 1.5; P.B.pose({ walk: t * (run ? 11 : 5), amp: run ? .9 : .5, idle: t }); P.B.root.visible = t < 3.3; }
    // C: purple leaps in from the left, fights all shot
    { const k = [[0.9, -5.6, 2.0], [1.5, -1.0, 2.7], [2.4, .6, 1.6], [6, .7, 1.5], [9, .9, 1.2], [11.7, 1.4, 0.8]]; act(P.C, k, t);
      const jump = t > .9 && t < 1.6 ? Math.sin(inv(.9, 1.6, t) * Math.PI) * .9 : 0; P.C.root.visible = t > .9;
      let ry = face(-1, 1); if (t > 2.4) ry = t < 5.5 ? face(-.6, 1) : (t < 8.8 ? face(1, .8) : face(1, .2)); if (t > 2.4) P.C.root.rotation.y = ry;
      const atk = [1.25, 3.4, 6.7, 8.9, 10.3].map(a => inv(a, a + .45, t)).find(a => a > 0 && a < 1); P.C.pose({ walk: t * 7, amp: t < 2.4 ? .8 : 0, jump, attack: atk, idle: t, hold: true }); }
    // D: white knight
    { act(P.D, [[1.5, -5.5, 1.0], [2.4, -1.3, 1.9], [8, -1.2, 1.9]], t); P.D.root.visible = t > 1.5; if (t > 2.4) P.D.root.rotation.y = t < 7.6 ? face(.7, 1) : face(-.8, .6);
      const d = smooth(8.25, 8.75, t); const atk = [2.0, 4.4].map(a => inv(a, a + .5, t)).find(a => a > 0 && a < 1);
      P.D.pose({ walk: t * 8, amp: t < 2.4 ? .9 : 0, attack: atk, crouch: t > 4.3 && t < 5.4, hurt: (t > 8.1 && t < 8.5) || t > 8.6 ? .8 : 0, die: d, dieDir: 1, idle: t, hold: true });
      if (t > 8.25) { P.D.root.position.y = .0; } }
    // E: red hood enters foreground left (seen from behind)
    { act(P.E, [[4.8, -4.4, 6.6], [6.1, -2.05, 6.3], [12, -1.95, 6.25]], t); P.E.root.visible = t > 4.8; if (t > 6.1) P.E.root.rotation.y = Math.PI + .35;
      P.E.pose({ walk: t * 6, amp: t < 6.1 ? .7 : 0, idle: t, armL: t > 7.2 && t < 9.5 ? -1.45 : null, armLz: t > 7.2 && t < 9.5 ? -.4 : null, armR: t > 9.5 ? .2 : null, armRz: t > 9.5 ? .5 : null, hold: t < 9.5 }); }
    // F skull: arrives from the right, fights purple
    { act(P.F, [[5.4, 5.6, .4], [7.0, 2.6, .9], [9.2, 2.1, .6], [11.7, 2.5, .3]], t); P.F.root.visible = t > 5.4; if (t > 7) P.F.root.rotation.y = face(-1, .4);
      const atk = [8.6, 10.0, 11.2].map(a => inv(a, a + .5, t)).find(a => a > 0 && a < 1); P.F.pose({ walk: t * 7, amp: t < 7 ? .8 : 0, attack: atk, idle: t, hold: true }); }
    // brown box-head behind the granite block
    { P.Br.root.visible = t > 5.9; P.Br.root.position.set(3.7, 0, 2.2); P.Br.root.rotation.y = face(-1, .5); P.Br.pose({ idle: t, armR: -1.2, armRz: .2, attack: inv(9.6, 10.1, t) }); }
    // G bandit in the background
    { act(P.G, [[6.2, -6, -3.4], [7.6, -2.6, -3.2], [12, -2.4, -3.0]], t); P.G.root.visible = t > 6.2; if (t > 7.6) P.G.root.rotation.y = face(.4, 1); P.G.pose({ walk: t * 7, amp: t < 7.6 ? .8 : 0, idle: t, armR: t > 8 ? -.9 : null, armL: t > 8 ? -.7 : null }); }
    // pink: runs in, hits the knight, leaves
    { act(P.Hp, [[7.6, -4.5, 3.3], [8.1, -2.0, 2.6], [8.8, -1.8, 2.4], [9.6, -3.8, -1.2]], t); P.Hp.root.visible = t > 7.6 && t < 9.6; P.Hp.pose({ walk: t * 9, amp: .9, attack: inv(8.0, 8.45, t), hold: true }); }
    const c = s.cam; const k = t / 11.7; c.position.set(lerp(-.1, .25, k), 1.25 + k * .05, lerp(10.2, 9.3, k)); c.lookAt(lerp(.3, .6, k), 1.75, 0);
  }
});

// ---------------------------------------------------------------- SHOT 2: forest path toward the castle
SHOTS.push({ name: 'path', start: 11.7, end: 15.9, cine: true, dof: 3.5,
  init() {
    const scene = new THREE.Scene(); scene.background = cineSky('#2f95d8', '#b9def2', 'v2', 10); scene.fog = new THREE.Fog(0xbfd6e6, 35, 110);
    const L = cineLights(scene, { dir: [10, 14, 14], sunI: 3.6, hemi: 1.4, ext: 22, sun: 0xfff0cc });
    const v = new Vox(true), R = rng('path'), n = vnoise('pp');
    for (let x = -24; x < 24; x++) for (let z = -36; z < 12; z++) { const onPath = Math.abs(x + Math.sin(z * .08) * .6) < 2.2; v.b(onPath ? 'path_sand' : 'grass_flat', x, onPath ? -1.06 : -1, z, 1, 1, 1, z < -8 ? 1 : 0); }
    // castle in the distance
    v.box('blue_stone', -34, 0, -34, 34, 11, -30, 1); for (let x = -34; x < 34; x += 2) v.box('blue_stone', x, 11, -34, x + 1, 12, -30, 1);
    v.box('stone_bricks', -7, 0, -40, 7, 19, -35, 1); for (let x = -7; x < 7; x += 2) v.box('stone_bricks', x, 19, -40, x + 1, 20, -35, 1); v.box('roof_dark', -4, 19, -39, 4, 24, -36, 1);
    v.box('stone_bricks', -19, 0, -33, -14, 15, -28, 1); v.box('stone_bricks', 14, 0, -33, 19, 15, -28, 1); for (const xx of [-19, -17, -15, 14, 16, 18]) v.box('stone_bricks', xx, 15, -33, xx + 1, 16, -28, 1);
    v.box('mossy_cobble', -34, 0, -29, 34, 3, -27, 1); for (let x = -14; x < 14; x += 2.3) v.b('leaves_cine', x, 3, -28.6, 1.4, .8, 1.2, 1);
    v.box('dark_planks', -2, 0, -30.2, 2, 4, -29.9, 1);
    // big trees framing the path
    blockyTree(v, -8, 0, -5, 6.5, R, 'leaves_cine', 0, 5.5); blockyTree(v, -10, 0, -15, 6, R, 'leaves_cine', 1, 4.2); blockyTree(v, 10, 0, -12, 7, R, 'leaves_cine', 1, 5); blockyTree(v, -13, 0, -11, 5.5, R, 'leaves_cine', 1, 5.5); blockyTree(v, 12, 0, -17, 5.5, R, 'leaves_cine', 1, 5);
    blockyTree(v, -9, 0, -21, 5, R, 'leaves_cine', 1, 4.5); blockyTree(v, 8, 0, -22, 5, R, 'leaves_cine', 1, 4.5);
    // huge foreground trunk with axe (right)
    v.box('oak_log', 2.0, 0, 3.0, 4.6, 16, 5.6);
    v.b('oak_log', -3.3, 0, -3.5, 1.1, 1.1, 1.1); v.box('leaves_cine', 3.0, 0, -6, 4.8, 1.4, -4.2);
    for (let i = 0; i < 220; i++) { const x = (R() - .5) * 30, z = -18 + R() * 26; if (Math.abs(x) < 2.6) continue; v.plant('tallgrass_cine', x, 0, z, 1 + R() * .8, z < -8 ? 1 : 0); }
    for (const [x, z, f] of [[-5.5, 1.5, 'poppy'], [-5.1, 1.9, 'poppy'], [-2.9, -2.8, 'dandelion'], [3.0, 1.6, 'dandelion'], [3.3, 2.0, 'dandelion'], [-6, -1, 'poppy']]) v.plant(f, x, 0, z, 1);
    v.build(scene);
    const axe = new THREE.Mesh(pixelSprite(axeCells()), new THREE.MeshStandardMaterial({ vertexColors: true, roughness: .5, metalness: .2, emissive: 0x2a2018 })); axe.scale.setScalar(2.4); axe.position.set(.9, 3.2, 4.3); axe.rotation.set(0, -.25, -.1); axe.castShadow = true; scene.add(axe);
    const P = { I: addPlayer(scene, SK.bonnie), J: addPlayer(scene, SK.dark, { sword: 'stone' }), K: addPlayer(scene, SK.whitehair) };
    const beam = new THREE.Mesh(new THREE.CylinderGeometry(.35, .35, 40, 16, 1, true), new THREE.MeshBasicMaterial({ color: 0xe8fbff, transparent: true, opacity: .9, blending: THREE.AdditiveBlending, depthWrite: false }));
    const glow = new THREE.Mesh(new THREE.CylinderGeometry(1.1, 1.1, 40, 16, 1, true), new THREE.MeshBasicMaterial({ color: 0x7fd6ff, transparent: true, opacity: .25, blending: THREE.AdditiveBlending, depthWrite: false })); beam.add(glow); beam.layers.set(0); scene.add(beam);
    const cam = new THREE.PerspectiveCamera(40, W / H, .1, 250); return { scene, cam, P, beam };
  },
  update(s, t) {
    const P = s.P; const run = (p, keys, f) => { act(p, keys, t); p.pose({ walk: t * f, amp: .95, lean: .12 }); };
    run(P.I, [[0, .4, -10.5], [3.5, .5, 1.6], [4.2, .55, 2.6]], 10.5); P.I.pose({ walk: t * 10.5, amp: .95, lean: .12, armR: -.2 - Math.sin(t * 10.5) * .9 });
    run(P.J, [[0, -.7, -13.5], [4.2, -.9, -5.5]], 9.5); run(P.K, [[0, .2, -15], [4.2, .1, -7.0]], 9.8);
    const bt = inv(3.2, 3.45, t); s.beam.visible = t > 3.2; s.beam.position.set(.9, 20, P.I.root.position.z - 1.6); s.beam.material.opacity = .95 * bt; s.beam.scale.set(lerp(.2, 1, bt), 1, lerp(.2, 1, bt));
    const c = s.cam; const k = t / 4.2; c.position.set(.15, 1.0, 9.6 - k * .7); c.lookAt(.2, 3.2, -20);
    s.flash = clamp((t - 3.2) / .25) * .35;
  },
  post(ctx, s) { if (s.flash > 0) { const g = ctx.createRadialGradient(W * .55, H * .45, 10, W * .55, H * .45, 600); g.addColorStop(0, `rgba(220,250,255,${s.flash})`); g.addColorStop(1, 'rgba(220,250,255,0)'); ctx.fillStyle = g; ctx.fillRect(0, 0, W, H); } }
});

// ---------------------------------------------------------------- SHOT 3: walking through the door
SHOTS.push({ name: 'door', start: 15.9, end: 17.1, cine: true, dof: 2,
  init() {
    const scene = new THREE.Scene(); scene.background = new THREE.Color(0xf4f8ff);
    const L = cineLights(scene, { dir: [4, 10, -14], sunI: 2.2, hemi: 1.1, ext: 10, sky: 0xffffff, ground: 0x5a3a20 });
    const v = new Vox(true);
    v.box('spruce_planks', -8, -1, -1, 8, 0, 9); v.box('dark_planks', -8, 5, -1, 8, 5.4, 9);
    // wall with door opening and white panels
    v.box('wood_wall', -8, 0, -.4, -1.1, 5, 0); v.box('wood_wall', 1.1, 0, -.4, 8, 5, 0); v.box('wood_wall', -1.1, 2.6, -.4, 1.1, 5, 0);
    v.box('quartz', -3.8, .8, -.45, -1.8, 3.4, -.4); v.box('quartz', 1.8, .8, -.45, 3.8, 3.4, -.4); v.box('dark_planks', -2.9, .8, -.47, -2.7, 3.4, -.44); v.box('dark_planks', 2.7, .8, -.47, 2.9, 3.4, -.44);
    v.box('dark_planks', -3.9, 2.0, -.48, -1.7, 2.15, -.44); v.box('dark_planks', 1.7, 2.0, -.48, 3.9, 2.15, -.44);
    v.box('stripped_log', -1.4, 0, -.6, -1.0, 2.8, .1); v.box('stripped_log', 1.0, 0, -.6, 1.4, 2.8, .1); v.box('stripped_log', -1.4, 2.6, -.6, 1.4, 3.0, .1);
    v.box('fence', 3.5, 0, 1.2, 4.0, 1.4, 4); v.box('fence', 3.5, 1.0, 1.2, 3.6, 1.2, 4);
    v.b('chest', -4.6, 0, 1.6, 1, 1, 1); v.box('oak_planks', -6, 0, 1.4, -5, 2, 2.6);
    // bright outside
    v.box('grass_flat', -8, -1, -12, 8, 0, -1); v.build(scene);
    const door = new THREE.Mesh(new THREE.BoxGeometry(.18, 2.6, 1.0), new THREE.MeshStandardMaterial({ color: 0xf2f2f2, roughness: .6 })); door.position.set(-.55, 1.3, -.7); door.rotation.y = 1.2; door.castShadow = true; scene.add(door);
    const out = new THREE.PointLight(0xfff6e8, 30, 14); out.position.set(0, 2, -3); scene.add(out);
    const inside = new THREE.PointLight(0xffc890, 12, 12); inside.position.set(0, 3.5, 4); scene.add(inside);
    const P = { M: addPlayer(scene, SK.sword) }; const cam = new THREE.PerspectiveCamera(42, W / H, .1, 100); return { scene, cam, P };
  },
  update(s, t) { const p = s.P.M; act(p, [[0, -.7, 2.4], [1.2, -.15, .1]], t); p.root.rotation.y = Math.PI - .25; p.pose({ walk: t * 7, amp: .7 });
    const c = s.cam; c.position.set(-.9 + t * .25, 1.8, 8.2 - t * .35); c.lookAt(-.2, 1.6, 0); }
});

// ---------------------------------------------------------------- SHOT 4: the big manor with wheat farm
SHOTS.push({ name: 'manor', start: 17.1, end: 18.77, cine: true, dof: 1.2,
  init() {
    const scene = new THREE.Scene(); scene.background = cineSky('#3e9ee6', '#d7eef9', 'v4', 14);
    cineLights(scene, { dir: [-10, 18, 16], sunI: 3.3, hemi: 1.5, ext: 26 });
    const v = new Vox(true), R = rng('manor'), n = vnoise('mn');
    for (let x = -30; x < 30; x++) for (let z = -16; z < 26; z++) { const hill = x < -11 ? Math.floor((-11 - x) * .55 + fbm(n, x * .2, z * .2) * 2) : 0; for (let y = -1; y < hill; y++) v.b(y === hill - 1 ? 'grass' : 'dirt', x, y, z); if (hill > 0) { if (R() < .45) v.plant('tallgrass_cine', x, hill, z, 1.1); } else if (z > 2 && R() < .5 && !(x > -1 && x < 11 && z > 3 && z < 11)) v.plant(R() < .1 ? 'dandelion' : 'tallgrass_cine', x, 0, z, 1.0); }
    // foundation + deck
    v.box('smooth_stone', -10, 0, -6, 10, .5, 2); v.box('spruce_planks', 0, 0, 2, 11, .45, 3.6);
    // ground floor
    v.box('spruce_planks', -9.5, .5, -5.5, 9.5, 4.5, 1.6);
    for (let x = -9.5; x <= 9.5; x += 3.16) v.box('stripped_log', x - .35, .5, 1.5, x + .35, 5, 2.0);
    for (let x = -8; x < 9; x += 3.16) { v.box('window_lit', x - .7, 1.6, 1.62, x + 1.3, 3.8, 1.7); v.box('terracotta', x - .7, .5, 1.62, x + 1.3, 1.5, 1.7); }
    v.box('roof', -11, 4.5, -7, 11, 5, 3.2);
    v.box('spruce_planks', -8.5, 5, -5, 8.5, 7.5, 1.0); for (let x = -7.5; x < 8; x += 2.6) v.box('window_lit', x, 5.6, 1.02, x + 1.8, 6.8, 1.1);
    for (let i = 0; i < 5; i++) v.box('roof', -10 + i * .9, 7.5 + i * .6, -6.5 + i * .6, 10 - i * .9, 8.1 + i * .6, 2.5 - i * .6);
    // right gable
    for (let i = 0; i < 8; i++) v.box('roof', 1.5 + i * .55, 7.3 + i * .55, -4, 10.5 - i * .55, 7.9 + i * .55, 3.2);
    v.box('spruce_planks', 2.6, 7.4, 2.4, 9.4, 8.5, 2.6); v.box('window_lit', 4.3, 8.0, 2.62, 7.7, 10.6, 2.7); v.box('spruce_planks', 4.6, 7.4, 2.4, 7.4, 10.8, 2.6);
    // wheat field
    v.box('cobble', -.5, -.1, 3.6, 11.5, .15, 11.2); v.box('farmland', .3, -.05, 4.2, 10.7, .2, 10.6);
    for (let x = .6; x < 10.5; x += .55) for (let z = 4.4; z < 10.4; z += .55) v.plant('wheat', x + (R() - .5) * .2, .2, z, .9 + R() * .3);
    v.box('coarse_dirt', -6, -.05, 2, -3, .02, 20);
    blockyTree(v, -15, 2, -3, 6, R, 'leaves_cine', 0, 6); blockyTree(v, -19, 4, 4, 5, R, 'leaves_cine', 0, 5); blockyTree(v, -13, 1, 12, 5, R, 'leaves_cine', 0, 5);
    blockyTree(v, 14, 0, -2, 6, R, 'leaves_cine', 0, 6); blockyTree(v, 15, 0, 7, 5, R, 'leaves_cine', 0, 5.5); blockyTree(v, 4, 0, -12, 8, R, 'leaves_cine', 1, 6); blockyTree(v, -6, 0, -12, 7, R, 'leaves_cine', 1, 6);
    v.build(scene);
    const P = { M: addPlayer(scene, SK.sword, { x: -5.8, y: .5, z: 2.6 }), A: addPlayer(scene, SK.rand[3], { x: 3, y: .2, z: 6.2 }), B: addPlayer(scene, SK.girl, { x: 4.8, y: .2, z: 7.4, sword: 'stone' }) };
    const cam = new THREE.PerspectiveCamera(46, W / H, .1, 250); return { scene, cam, P };
  },
  update(s, t) { const P = s.P; P.M.root.rotation.y = .3; P.M.pose({ idle: t }); P.A.root.rotation.y = 2.4; P.A.pose({ attack: (t * 1.3) % 1, crouch: true }); P.B.root.rotation.y = -.8; P.B.pose({ attack: (t * 1.1 + .4) % 1 });
    const c = s.cam; const k = t / 1.67; c.position.set(-1 + k * .5, 5.2 - k * .3, 23 - k * 1.6); c.lookAt(0, 4.6, 0); }
});

// ---------------------------------------------------------------- SHOT 5: town square leap
SHOTS.push({ name: 'square', start: 18.77, end: 20.23, cine: true, dof: 3,
  init() {
    const scene = new THREE.Scene(); scene.background = cineSky('#3aa0e0', '#cfe8f2', 'v5', 6);
    cineLights(scene, { dir: [12, 14, 8], sunI: 2.8, hemi: 1.4, ext: 16, sun: 0xfff2dc, sky: 0xbfd9ff });
    const v = new Vox(true), R = rng('sq');
    v.box('polished', -14, -1, -12, 14, 0, 10);
    v.b('chiseled', 1.2, 0, 2.2, 1.3, 1.3, 1.3);
    for (let i = 0; i < 6; i++) v.box('stone_bricks', -8 + i * .8, 0, -6 + i * .1, -2, .5 + i * .5, -3);
    v.box('stone_bricks_light', -9, 0, -9, 9, 8, -6); v.box('dark_planks', -3, 0, -6.05, 0, 4, -5.9); v.box('stone_bricks', -9, 3.5, -6.2, 9, 4, -5.6);
    v.box('roof_dark', -10, 8, -10, 10, 8.6, -5); v.box('roof_dark', -9, 8.6, -9.5, 9, 9.2, -6);
    v.box('stone_bricks', 3, 0, -6.2, 6, 5, -5.8); v.box('bricks', 6, 0, -5, 10, 6, 0);
    blockyTree(v, -9, 3.5, -4, 4, R, 'leaves_cine', 0, 4);
    v.build(scene);
    const P = { J: addPlayer(scene, SK.bluehair, { sword: 'diamond' }), K: addPlayer(scene, SK.girl, { x: -3.5, z: -3.2 }) };
    const cam = new THREE.PerspectiveCamera(42, W / H, .1, 150); return { scene, cam, P };
  },
  update(s, t) { const P = s.P; const k = inv(0, .5, t); P.J.root.position.set(lerp(.6, 1.85, k), 0, lerp(2.0, 2.85, k)); P.J.root.rotation.y = -.9;
    const jump = t < .5 ? Math.sin(k * Math.PI * .5) * 1.4 : 1.3; P.J.pose({ jump, attack: inv(.45, 1.25, t), armL: -1.2, crouch: t > .5, lean: .1 });
    act(P.K, [[0, -4.5, -3.4], [1.5, -3.2, -2.9]], t); P.K.pose({ walk: t * 6, amp: .6 });
    const c = s.cam; c.position.set(-1.2 + t * .15, 1.7, 9.6 - t * .25); c.lookAt(.2, 2.0, 0); }
});

// ---------------------------------------------------------------- SHOT 6: the king falls
SHOTS.push({ name: 'king', start: 20.23, end: 24.75, cine: true, dof: 2.2,
  init() {
    const scene = new THREE.Scene(); scene.background = cineSky('#2fa3dc', '#bfe3f3', 'v6', 5);
    cineLights(scene, { dir: [10, 13, 9], sunI: 3.4, hemi: 1.25, ext: 14, sun: 0xffe9c8 });
    const v = new Vox(true);
    v.box('cut_sandstone', -12, -1, -6, 12, 0, 10);
    v.box('stone_bricks', -12, 0, -6, 12, 6, -3.5); v.box('dark_planks', -7.5, 0, -3.6, -3.5, 3.5, -3.4); v.box('oak_planks', -7.8, 3.5, -3.6, -3.2, 3.9, -3.2);
    for (let i = 0; i < 4; i++) v.box('stone_bricks', -6.8 + i * .7, 0, -3.4, -3.6, .5 + i * .5, -3.0 + i * .1);
    v.box('cut_sandstone', -.5, 0, -3.4, 2.2, 3, -1.8); v.box('cut_sandstone', -.2, 3, -3.4, 1.8, 3.6, -2.0);
    v.b('chest', -1, 6, -4.8, .9, .9, .9); v.b('chest', 2.8, 6, -4.8, .9, .9, .9);
    v.box('blue_stone', 2.4, 0, -3.2, 6.4, 3.4, -2.6); v.box('bricks', 6.4, 0, -3, 12, 7, 1); v.box('terracotta', 6.0, 6.6, -3.4, 12, 7.2, 1.6); v.box('cut_sandstone', 6.2, 0, 1, 8, 3, 3);
    v.box('leaves_cine', 8, 3.5, -3, 12, 6, 1); v.box('sandstone', -12, 0, -3.4, -8.5, 4, 3);
    // remains of the previous victim
    v.box('white_wool', -4.2, 0, .6, -3.2, .5, 1.3); v.box('white_wool', -3.1, 0, .9, -2.5, .45, 1.4); v.box('terracotta_red', -3.4, 0, .5, -3.0, .5, .9); v.box('white_wool', -2.8, 0, .2, -2.3, .4, .6);
    v.build(scene);
    const P = { L: addPlayer(scene, SK.king, { sword: 'netherite', crown: true }), M: addPlayer(scene, SK.slime, { sword: 'diamond' }) };
    const crown = P.L.crown; const cam = new THREE.PerspectiveCamera(38, W / H, .1, 120); return { scene, cam, P, crown };
  },
  update(s, t) { const P = s.P;
    const lx = t < 1.2 ? lerp(-1.6, -.9, inv(0, 1.2, t)) : (t < 2.2 ? -.75 : -.75); P.L.root.position.set(lx, 0, 1.4); P.L.root.rotation.y = Math.PI / 2 - .25;
    const dieL = smooth(2.35, 2.85, t); P.L.pose({ attack: [inv(.35, .95, t), inv(1.45, 2.0, t)].find(a => a > 0 && a < 1), walk: t * 7, amp: t < 1.2 ? .6 : 0, hurt: (t > 1.0 && t < 1.25) || t > 2.25 ? .9 : 0, die: dieL, dieDir: -1, lean: t > 1.4 && t < 2 ? .25 : 0 });
    if (t > 2.35) P.L.root.position.x = -1.1;
    P.M.root.position.set(t < 2 ? 1.4 : lerp(1.4, .9, inv(2, 2.3, t)), 0, 1.25); P.M.root.rotation.y = t < 3 ? -Math.PI / 2 + .3 : lerp(-Math.PI / 2 + .3, -.3, inv(3, 3.5, t));
    const atkM = [inv(.75, 1.25, t), inv(1.95, 2.45, t)].find(a => a > 0 && a < 1);
    // crown: falls off the king, grabbed and raised, then worn
    const cr = s.crown; if (t < 2.4) { if (cr.parent !== P.L.head) { P.L.head.add(cr); } cr.position.set(0, 9 / 16, 0); cr.rotation.set(0, 0, 0); }
    else if (t < 3.6) { if (cr.parent !== s.scene) s.scene.add(cr); const k = inv(2.4, 3.3, t); const hand = new THREE.Vector3(); P.M.armL.updateWorldMatrix(true, false); hand.set(0, -.68, 0).applyMatrix4(P.M.armL.matrixWorld);
      const st = new THREE.Vector3(-1.4, .4, 1.4); cr.position.lerpVectors(st, hand, easeOut(k)); cr.position.y += Math.sin(k * Math.PI) * .8; cr.rotation.set(k * 2, k * 5, 0); }
    else { if (cr.parent !== P.M.head) P.M.head.add(cr); const k = easeOut(inv(3.6, 3.95, t)); cr.position.set(0, lerp(1.2, 9 / 16, k), 0); cr.rotation.set(0, (1 - k) * 2, 0); }
    P.M.pose({ attack: atkM, armL: t > 2.6 && t < 3.95 ? -2.9 * smooth(2.6, 3.0, t) * (1 - smooth(3.6, 3.95, t)) : null, idle: t, hold: true, lean: t > 0.3 && t < .8 ? -.25 : 0 });
    const c = s.cam; const k = t / 4.5; c.position.set(.2, 1.55, 7.4 - k * .5); c.lookAt(.1, 1.5, 0); }
});
