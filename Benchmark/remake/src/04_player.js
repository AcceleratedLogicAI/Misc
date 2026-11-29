// ===================== Minecraft player model + procedural skins =====================
const PARTS = { head: [0, 0, 8, 8, 8], body: [16, 16, 8, 12, 4], armR: [40, 16, 4, 12, 4], legR: [0, 16, 4, 12, 4], armL: [32, 48, 4, 12, 4], legL: [16, 48, 4, 12, 4] };
function faceRect(part, face) { const [u, v, w, h, d] = PARTS[part];
  return { top: [u + d, v, w, d], bottom: [u + d + w, v, w, d], right: [u, v + d, d, h], front: [u + d, v + d, w, h], left: [u + d + w, v + d, d, h], back: [u + 2 * d + w, v + d, w, h] }[face]; }
// Skin painter: spec = { head:{base, front:fn, ...}, body:..., ... } ; helpers on a 64x64 canvas
class Skin {
  constructor(seed) { this.c = mkCanvas(64, 64); this.g = this.c.getContext('2d'); this.R = rng(seed); }
  part(p, col, noise = .08) { for (const f of ['top', 'bottom', 'right', 'front', 'left', 'back']) this.face(p, f, col, noise); return this; }
  face(p, f, col, noise = .08) { const [x, y, w, h] = faceRect(p, f); for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) { this.g.fillStyle = typeof col === 'function' ? col(i, j, w, h, this.R) : shade(col, 1 + (this.R() - .5) * noise); this.g.fillRect(x + i, y + j, 1, 1); } return this; }
  // paint rect relative to face
  at(p, f, i, j, w, h, col, noise = .06) { const [x, y] = faceRect(p, f); for (let b = 0; b < h; b++) for (let a = 0; a < w; a++) { this.g.fillStyle = shade(col, 1 + (this.R() - .5) * noise); this.g.fillRect(x + i + a, y + j + b, 1, 1); } return this; }
  // vertical band on all 4 sides of a limb/body (rows j..j+h)
  band(p, j, h, col, noise = .08) { for (const f of ['right', 'front', 'left', 'back']) { const [, , w] = faceRect(p, f); this.at(p, f, 0, j, w, h, col, noise); } return this; }
  pattern(p, fn) { for (const f of ['top', 'bottom', 'right', 'front', 'left', 'back']) this.face(p, f, fn); return this; }
}
const CHECK = (a, b, s = 1) => (i, j, w, h, R) => shade(((Math.floor(i / s) + Math.floor(j / s)) % 2) ? a : b, 1 + (R() - .5) * .06);
// --- skin library (inspired by the characters in the clip) ---
function skinLib() {
  const S = {};
  // blue-faced guy in a black suit
  S.suit = (() => { const s = new Skin('suit'); s.part('head', '#2c3e57').face('head', 'front', '#6fb7c9').at('head', 'front', 0, 0, 8, 2, '#32465f').at('head', 'front', 0, 2, 1, 2, '#32465f').at('head', 'front', 7, 2, 1, 2, '#32465f')
    .at('head', 'front', 1, 4, 2, 1, '#1d2433').at('head', 'front', 5, 4, 2, 1, '#1d2433').at('head', 'front', 3, 6, 2, 1, '#3d7f90');
    s.part('body', '#1b1b1f').at('body', 'front', 3, 0, 2, 12, '#ececec').at('body', 'front', 3, 1, 2, 6, '#141414').at('body', 'front', 4, 1, 1, 1, '#b01e2a');
    s.part('armR', '#1b1b1f').band('armR', 10, 2, '#e8c7a0').part('armL', '#1b1b1f').band('armL', 10, 2, '#e8c7a0');
    s.part('legR', '#18181b').band('legR', 10, 2, '#0b0b0b').part('legL', '#18181b').band('legL', 10, 2, '#0b0b0b'); return s.c; })();
  // Sword4000 - red cap, white face with checker mask, checkered grey shirt, blue sleeves, red checkered pants
  S.sword = (() => { const s = new Skin('sword4000'); s.part('head', '#efefef').face('head', 'top', '#c21d1d').band('head', 0, 2, '#c21d1d').face('head', 'front', CHECK('#f2d21b', '#1a1a1a'))
    .at('head', 'front', 0, 0, 8, 2, '#c21d1d').at('head', 'front', 0, 2, 8, 2, '#f4f4f4').at('head', 'front', 1, 2, 2, 2, '#ffffff').at('head', 'front', 2, 3, 1, 1, '#111').at('head', 'front', 5, 3, 1, 1, '#111').at('head', 'front', 5, 2, 2, 1, '#fff');
    s.pattern('body', CHECK('#4a4a4a', '#6c6c6c')); s.part('armR', '#1f3bb5').band('armR', 10, 2, '#e8d3b5').part('armL', '#1f3bb5').band('armL', 10, 2, '#e8d3b5');
    s.pattern('legR', CHECK('#c71818', '#8f0e0e')).pattern('legL', CHECK('#c71818', '#8f0e0e')); return s.c; })();
  // purple guy
  S.purple = (() => { const s = new Skin('purple'); for (const p of ['head', 'body', 'armR', 'armL', 'legR', 'legL']) s.part(p, '#7a2fd6', .12);
    s.at('head', 'front', 1, 3, 2, 2, '#e9d8ff').at('head', 'front', 5, 3, 2, 2, '#e9d8ff').at('head', 'front', 2, 4, 1, 1, '#2a0a50').at('head', 'front', 5, 4, 1, 1, '#2a0a50').at('head', 'front', 2, 6, 4, 1, '#4b178f');
    s.at('body', 'front', 0, 0, 8, 2, '#9d5af0'); return s.c; })();
  // white knight w/ dark visor
  S.knight = (() => { const s = new Skin('knight'); for (const p of ['head', 'body', 'armR', 'armL', 'legR', 'legL']) s.part(p, '#e9eaee', .06);
    s.at('head', 'front', 1, 3, 6, 2, '#2a2d33').at('head', 'front', 2, 3, 1, 1, '#9ad8ff').at('head', 'front', 5, 3, 1, 1, '#9ad8ff').band('body', 6, 1, '#b8bcc4').at('body', 'front', 2, 2, 4, 3, '#cfd2d8'); return s.c; })();
  // red-hooded assassin
  S.hood = (() => { const s = new Skin('hood'); s.part('head', '#141214').at('head', 'front', 2, 3, 1, 2, '#b3121c').at('head', 'front', 5, 3, 1, 2, '#b3121c').at('head', 'back', 2, 2, 4, 4, '#2b0d10');
    s.part('body', '#18141a').at('body', 'back', 1, 1, 6, 9, '#b8141e').at('body', 'back', 2, 9, 4, 2, '#7f0d14').at('body', 'front', 2, 1, 4, 8, '#5a0b12');
    s.part('armR', '#1b161b').band('armR', 4, 1, '#8b1018').band('armR', 7, 1, '#8b1018').part('armL', '#1b161b').band('armL', 4, 1, '#8b1018').band('armL', 7, 1, '#8b1018');
    s.part('legR', '#121012').band('legR', 3, 1, '#c8c8c8').band('legR', 0, 3, '#5a0b12').part('legL', '#121012').band('legL', 3, 1, '#c8c8c8').band('legL', 0, 3, '#5a0b12'); return s.c; })();
  // skull-mask black hoodie
  S.skull = (() => { const s = new Skin('skull'); s.part('head', '#1c1c20').face('head', 'front', '#e7e2da').at('head', 'front', 0, 0, 8, 1, '#1c1c20').at('head', 'front', 1, 3, 2, 2, '#111').at('head', 'front', 5, 3, 2, 2, '#111').at('head', 'front', 2, 6, 4, 1, '#333');
    for (const p of ['body', 'armR', 'armL', 'legR', 'legL']) s.part(p, '#1e1e24'); s.band('armR', 10, 2, '#e7e2da').band('armL', 10, 2, '#e7e2da'); return s.c; })();
  // brown-haired pale guy (box head)
  S.brown = (() => { const s = new Skin('brown'); s.part('head', '#6b3f22').face('head', 'front', '#c88a62').at('head', 'front', 0, 0, 8, 2, '#6b3f22').at('head', 'front', 1, 4, 2, 1, '#2a1a10').at('head', 'front', 5, 4, 2, 1, '#2a1a10');
    for (const p of ['body', 'armR', 'armL']) s.part(p, '#26262c'); s.part('legR', '#202024').part('legL', '#202024'); return s.c; })();
  // pink guy
  S.pink = (() => { const s = new Skin('pink'); for (const p of ['head', 'body', 'armR', 'armL', 'legR', 'legL']) s.part(p, '#f3b8c4', .08);
    s.at('head', 'front', 1, 3, 2, 1, '#5a2030').at('head', 'front', 5, 3, 2, 1, '#5a2030').face('head', 'top', '#ffd1da'); return s.c; })();
  // bandit striped shirt
  S.bandit = (() => { const s = new Skin('bandit'); s.part('head', '#d9b48c').at('head', 'front', 0, 3, 8, 2, '#111').at('head', 'front', 1, 3, 2, 1, '#eee').at('head', 'front', 5, 3, 2, 1, '#eee').face('head', 'top', '#222').band('head', 0, 2, '#222').at('head', 'front', 0, 0, 8, 2, '#d4b64a');
    s.pattern('body', (i, j) => j % 2 ? '#141414' : '#f2f2f2').pattern('armR', (i, j) => j % 2 ? '#141414' : '#f2f2f2').pattern('armL', (i, j) => j % 2 ? '#141414' : '#f2f2f2');
    s.part('legR', '#2c3d4f').part('legL', '#2c3d4f'); return s.c; })();
  // purple animatronic w/ red bow tie (shot 2)
  S.bonnie = (() => { const s = new Skin('bonnie'); for (const p of ['head', 'body', 'armR', 'armL', 'legR', 'legL']) s.part(p, '#6a5bd8', .1);
    s.at('head', 'front', 1, 3, 2, 2, '#fff').at('head', 'front', 5, 3, 2, 2, '#fff').at('head', 'front', 2, 4, 1, 1, '#c0187a').at('head', 'front', 5, 4, 1, 1, '#c0187a').at('head', 'front', 2, 6, 4, 2, '#b7a8f0').at('head', 'front', 3, 6, 2, 1, '#d6247a');
    s.at('body', 'front', 2, 0, 4, 2, '#c4161c').at('body', 'front', 1, 3, 6, 6, '#a597ee'); return s.c; })();
  // dark suit follower
  S.dark = (() => { const s = new Skin('dark'); s.part('head', '#0f0f12').at('head', 'front', 1, 4, 2, 1, '#7f3fd0').at('head', 'front', 5, 4, 2, 1, '#7f3fd0'); for (const p of ['body', 'armR', 'armL', 'legR', 'legL']) s.part(p, '#151518'); return s.c; })();
  S.whitehair = (() => { const s = new Skin('whitehair'); s.part('head', '#dfe6ee').face('head', 'front', '#e0b694').at('head', 'front', 0, 0, 8, 2, '#dfe6ee').at('head', 'front', 1, 4, 2, 1, '#3a7bd5').at('head', 'front', 5, 4, 2, 1, '#3a7bd5');
    for (const p of ['body', 'armR', 'armL']) s.part(p, '#2a2f3a'); s.part('legR', '#1e2129').part('legL', '#1e2129'); return s.c; })();
  // blue-haired swordsman (shot 5)
  S.bluehair = (() => { const s = new Skin('bluehair'); s.part('head', '#3aa7e0').face('head', 'front', '#e8c09a').at('head', 'front', 0, 0, 8, 3, '#3aa7e0').at('head', 'front', 0, 3, 1, 3, '#3aa7e0').at('head', 'front', 1, 4, 2, 1, '#1a4a8a').at('head', 'front', 5, 4, 2, 1, '#1a4a8a');
    for (const p of ['body', 'armR', 'armL']) s.part(p, '#1d1f2b'); s.at('body', 'front', 2, 0, 4, 12, '#3b2b6b'); s.part('legR', '#14161f').part('legL', '#14161f'); return s.c; })();
  S.girl = (() => { const s = new Skin('girl'); s.part('head', '#5a2f1c').face('head', 'front', '#ecc3a3').at('head', 'front', 0, 0, 8, 2, '#5a2f1c').at('head', 'front', 0, 2, 1, 6, '#5a2f1c').at('head', 'front', 7, 2, 1, 6, '#5a2f1c').at('head', 'front', 2, 4, 1, 1, '#2a6a2a').at('head', 'front', 5, 4, 1, 1, '#2a6a2a');
    s.part('body', '#7a1c24').band('body', 0, 12, '#7a1c24').at('body', 'back', 0, 0, 8, 7, '#5a2f1c'); s.part('armR', '#7a1c24').band('armR', 8, 4, '#ecc3a3').part('armL', '#7a1c24').band('armL', 8, 4, '#ecc3a3'); s.part('legR', '#2a1a1a').part('legL', '#2a1a1a'); return s.c; })();
  // king (white) with beard
  S.king = (() => { const s = new Skin('king'); s.part('head', '#f0f0f0').face('head', 'front', '#d39a6a').at('head', 'front', 0, 0, 8, 2, '#f4f4f4').at('head', 'front', 0, 5, 8, 3, '#7a4a22').at('head', 'front', 1, 3, 2, 1, '#1d1d1d').at('head', 'front', 5, 3, 2, 1, '#1d1d1d').at('head', 'front', 3, 5, 2, 1, '#d39a6a');
    for (const p of ['body', 'armR', 'armL', 'legR', 'legL']) s.part(p, '#f1f1f1', .05); s.at('body', 'front', 3, 0, 2, 2, '#222'); return s.c; })();
  // purple slime head w/ headphones, navy suit
  S.slime = (() => { const s = new Skin('slime'); s.part('head', '#7b3df0', .1).at('head', 'front', 1, 2, 2, 2, '#2a0f5c').at('head', 'front', 5, 2, 2, 2, '#2a0f5c').at('head', 'front', 3, 5, 2, 1, '#2a0f5c').at('head', 'front', 1, 1, 6, 1, '#a477ff');
    s.at('head', 'right', 2, 2, 4, 4, '#151515').at('head', 'left', 2, 2, 4, 4, '#151515').at('head', 'top', 0, 3, 8, 1, '#151515');
    for (const p of ['body', 'armR', 'armL', 'legR', 'legL']) s.part(p, '#1f2252'); s.at('body', 'front', 3, 0, 2, 3, '#e8e8e8').at('body', 'front', 3, 1, 2, 5, '#c41a2a').band('armR', 10, 2, '#7b3df0').band('armL', 10, 2, '#7b3df0').band('legR', 10, 2, '#e8e8e8').band('legL', 10, 2, '#e8e8e8'); return s.c; })();
  // diamond armour (conexion)
  S.diamond = (() => { const s = new Skin('diamond'); const dia = (i, j, w, h, R) => shade(['#5ce1e6', '#45c9d8', '#7ef0ef', '#2fb2c4'][Math.floor(R() * 4)], 1);
    for (const p of ['head', 'body', 'armR', 'armL', 'legR', 'legL']) s.pattern(p, dia); s.at('head', 'front', 1, 3, 6, 2, '#1d6f7c').at('head', 'front', 2, 3, 1, 1, '#f08a6a').at('head', 'front', 5, 3, 1, 1, '#f08a6a'); return s.c; })();
  // generic random players for pedestals
  const gcols = ['#2b5fae', '#3a8a3a', '#a33a2a', '#d0a020', '#6a3aa0', '#202020', '#e0e0e0', '#c0602a', '#2a9aa0', '#7a5a3a'];
  S.rand = []; for (let i = 0; i < 10; i++) { const s = new Skin('rand' + i); const R = s.R; const shirt = gcols[i], pants = gcols[(i * 3 + 4) % 10], skinc = ['#e0b08a', '#c58a5a', '#8a5a3a', '#f0c8a8'][i % 4];
    s.part('head', ['#3a2a1a', '#e0c070', '#1a1a1a', '#8a3a1a'][i % 4]).face('head', 'front', skinc).at('head', 'front', 0, 0, 8, 2 + (i % 2), ['#3a2a1a', '#e0c070', '#1a1a1a', '#8a3a1a'][i % 4]).at('head', 'front', 1, 4, 2, 1, '#fff').at('head', 'front', 5, 4, 2, 1, '#fff').at('head', 'front', 2, 4, 1, 1, '#2a2a6a').at('head', 'front', 5, 4, 1, 1, '#2a2a6a');
    s.part('body', shirt).part('armR', shirt).band('armR', 8, 4, skinc).part('armL', shirt).band('armL', 8, 4, skinc).part('legR', pants).part('legL', pants); S.rand.push(s.c); }
  return S;
}
function skinBox(part, w, h, d) {
  const g = new THREE.BoxGeometry(w / 16, h / 16, d / 16); const uv = g.attributes.uv;
  const order = ['left', 'right', 'top', 'bottom', 'front', 'back']; // +x,-x,+y,-y,+z,-z
  for (let f = 0; f < 6; f++) { const [x, y, rw, rh] = faceRect(part, order[f]); const u0 = x / 64, u1 = (x + rw) / 64, vt = 1 - y / 64, vb = 1 - (y + rh) / 64;
    for (let k = 0; k < 4; k++) { const i = f * 4 + k; uv.setXY(i, u0 + uv.getX(i) * (u1 - u0), vb + uv.getY(i) * (vt - vb)); } }
  return g;
}
const _skinTexCache = new Map();
function makePlayer(skinCanvas, cine, opts = {}) {
  let tex = _skinTexCache.get(skinCanvas); if (!tex) { tex = new THREE.CanvasTexture(skinCanvas); tex.magFilter = THREE.NearestFilter; tex.minFilter = THREE.NearestFilter; tex.colorSpace = THREE.SRGBColorSpace; _skinTexCache.set(skinCanvas, tex); }
  const mat = cine ? new THREE.MeshStandardMaterial({ map: tex, roughness: .8 }) : new THREE.MeshLambertMaterial({ map: tex });
  const root = new THREE.Group(); const hips = new THREE.Group(); root.add(hips);
  const mk = (part, w, h, d, px, py, pz, ox, oy, oz) => { const piv = new THREE.Group(); piv.position.set(px / 16, py / 16, pz / 16); const m = new THREE.Mesh(skinBox(part, w, h, d), mat); m.position.set(ox / 16, oy / 16, oz / 16); m.castShadow = cine; m.receiveShadow = cine; piv.add(m); hips.add(piv); return piv; };
  const P = { root, hips, mat };
  P.body = mk('body', 8, 12, 4, 0, 12, 0, 0, 6, 0);
  P.head = mk('head', 8, 8, 8, 0, 24, 0, 0, 4, 0);
  P.armR = mk('armR', 4, 12, 4, -6, 22, 0, 0, -4, 0);
  P.armL = mk('armL', 4, 12, 4, 6, 22, 0, 0, -4, 0);
  P.legR = mk('legR', 4, 12, 4, -2, 12, 0, 0, -6, 0);
  P.legL = mk('legL', 4, 12, 4, 2, 12, 0, 0, -6, 0);
  if (opts.sword) { const sm = swordMesh(opts.sword, cine); sm.rotation.order = 'YXZ'; sm.rotation.set(0, -Math.PI / 2, -Math.PI / 4); sm.scale.setScalar(opts.swordScale || 1.1); const hold = new THREE.Group(); hold.position.set(0, -9 / 16, .5 / 16); hold.add(sm); P.armR.add(hold); P.sword = hold; P.swordMesh = sm; }
  if (opts.crown) P.crown = addCrown(P.head, cine);
  if (opts.tag) { P.tag = nameTag(opts.tag, opts.tagIcon); P.tag.position.set(0, 2.35, 0); root.add(P.tag); }
  P.pose = (o = {}) => poseFn(P, o);
  return P;
}
function addCrown(parent, cine) { const g = new THREE.Group(); const m = cine ? new THREE.MeshStandardMaterial({ color: 0xf2c230, metalness: .7, roughness: .3, emissive: 0x3a2a00 }) : new THREE.MeshLambertMaterial({ color: 0xf2c230 });
  const ring = (w, h, d, x, y, z) => { const b = new THREE.Mesh(new THREE.BoxGeometry(w / 16, h / 16, d / 16), m); b.position.set(x / 16, y / 16, z / 16); b.castShadow = cine; g.add(b); };
  ring(9, 2, 1, 0, 0, 4.5); ring(9, 2, 1, 0, 0, -4.5); ring(1, 2, 9, 4.5, 0, 0); ring(1, 2, 9, -4.5, 0, 0);
  for (const [x, z] of [[-4, 4.5], [0, 4.5], [4, 4.5], [-4, -4.5], [0, -4.5], [4, -4.5], [4.5, 0], [-4.5, 0]]) ring(1.4, 2, 1.4, x, 2, z);
  const gem = new THREE.Mesh(new THREE.BoxGeometry(1.4 / 16, 1.4 / 16, .6 / 16), new THREE.MeshStandardMaterial({ color: 0xd0203a, emissive: 0x400010 })); gem.position.set(0, 0, 5.1 / 16); g.add(gem);
  g.position.set(0, 9 / 16, 0); parent.add(g); return g; }
// pose: walk phase/amp, attack (0..1 swing), headYaw/Pitch, armRaise, die (0..1), jump
function poseFn(P, o) {
  const ph = o.walk || 0, amp = o.amp == null ? 0 : o.amp;
  const sw = Math.sin(ph) * amp;
  P.legR.rotation.set(sw, 0, 0); P.legL.rotation.set(-sw, 0, 0);
  P.armR.rotation.set(-sw * .8, 0, .05); P.armL.rotation.set(sw * .8, 0, -.05);
  if (o.idle != null) { P.armR.rotation.z += Math.sin(o.idle * 1.2) * .03 + .03; P.armL.rotation.z -= Math.sin(o.idle * 1.2) * .03 + .03; P.armR.rotation.x += Math.sin(o.idle * .9) * .04; P.armL.rotation.x -= Math.sin(o.idle * .9) * .04; }
  if (o.hold) P.armR.rotation.x += -.35;
  if (o.attack != null && o.attack > 0 && o.attack < 1) { const a = o.attack; const up = a < .35 ? easeOut(a / .35) : 1 - easeIn((a - .35) / .65);
    P.armR.rotation.x = -.4 - up * 2.2 + (a > .35 ? (a - .35) * 1.6 : 0); P.armR.rotation.z = .1 + up * .4; P.body.rotation.y = (a < .35 ? -up * .35 : (a - .35) * 1.0 - .35 * up); }
  else P.body.rotation.y = 0;
  if (o.armL != null) P.armL.rotation.x = o.armL;
  if (o.armR != null) P.armR.rotation.x = o.armR;
  if (o.armRz != null) P.armR.rotation.z = o.armRz;
  if (o.armLz != null) P.armL.rotation.z = o.armLz;
  P.head.rotation.set(o.pitch || 0, o.yaw || 0, 0);
  P.hips.position.y = (o.jump || 0) + (amp > .5 ? Math.abs(Math.cos(ph)) * .06 : 0);
  P.hips.rotation.set(o.lean || 0, 0, 0);
  if (o.crouch) { P.body.rotation.x = .45; P.head.position.z = .12; P.hips.position.y -= .12; } else { P.body.rotation.x = 0; P.head.position.z = 0; }
  const d = o.die || 0; P.root.rotation.z = d * Math.PI / 2 * (o.dieDir || 1);
  P.mat.color.setRGB(1, 1 - (o.hurt || 0) * .55, 1 - (o.hurt || 0) * .55);
}
function nameTag(text, icon) {
  const s = 4, pad = 2 * s, w = mcWidth(text, s) + pad * 2 + (icon ? 10 * s : 0), h = 8 * s + pad * 2 - s;
  const c = mkCanvas(w, h); const g = c.getContext('2d'); g.fillStyle = 'rgba(0,0,0,.25)'; g.fillRect(0, 0, w, h);
  let x = pad; if (icon) { g.fillStyle = '#c0141c'; g.fillRect(x, pad + s, 7 * s, 6 * s); g.fillStyle = '#fff'; g.fillRect(x + s, pad + 2 * s, s, s); x += 10 * s; }
  mcText(g, text, x, pad, s, '#ffffff', false);
  const t = new THREE.CanvasTexture(c); t.magFilter = THREE.NearestFilter; t.minFilter = THREE.LinearFilter; t.colorSpace = THREE.SRGBColorSpace;
  const sp = new THREE.Sprite(new THREE.SpriteMaterial({ map: t, depthTest: false, transparent: true })); const sc = .022 / s * 4; sp.scale.set(w * sc / 4 * .9, h * sc / 4 * .9, 1); sp.renderOrder = 20; return sp;
}
