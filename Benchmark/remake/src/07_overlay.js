// ===================== 2D overlays =====================
// ---- roll-up captions (YouTube style) ----
const CAPS = [
  [0, 'For years, people have joined Minecraft'], [0, 'servers claiming to be the deadliest'],
  [2.0, 'players. But what would happen if 100 of'], [2.0, 'the real deadliest Minecraft players'],
  [7.0, 'were all invited to the same server with'], [7.0, 'the goal to be the last player standing?'],
  [12.0, "Where to survive, they'll have to create"], [12.0, 'some of the best traps ever seen in'],
  [15.5, 'Minecraft, build secure bases with their'], [16.0, 'trustworthy teammates, and race to craft'],
  [20.5, 'legendary weapons to help prove'], [21.0, 'themselves as the best players in the'],
  [24.5, 'world. Well, today I dropped 100 players'], [24.5, 'into this map for the deadliest'],
  [28.5, 'Minecraft Hunger Games of all time. This'], [28.5, 'was by far my hardest challenge yet and'],
  [34.0, 'turned out to be one of the craziest'], [34.0, 'stories I have ever been a part of. But'],
  [37.8, 'will I be the last one standing in my'], [37.8, 'third annual Hunger Games? Well, with'],
  [42.5, 'only one life, 3 years of preparation'], [43.0, 'was about to be put to the test.'],
  [48.0, ">> Wait, wait. I'm ruining it."], [48.0, ">> Let's go."],
  [51.0, ">> Oh, this is what I've been waiting all"], [51.0, "year for. stuff. Let's get stuff."],
  [54.0, ">> This is what we've all been waiting for."], [54.0, '>> What is this?'],
  [57.8, '>> Dead spawn.'], [57.8, '>> Where is the chest?'],
  [59.75, ">> Where are the chest? Oh, they're in the"],
];
function capPos(t) { let n = 0, prevN = 0, tEv = -1; const times = [...new Set(CAPS.map(c => c[0]))];
  for (const tt of times) { if (tt <= t) { prevN = n; n = CAPS.filter(c => c[0] <= tt).length; tEv = tt; } }
  if (tEv <= 0) return n; return lerp(prevN, n, easeOut(clamp((t - tEv) / .22))); }
function drawCaptions(ctx, t, raise) {
  const LH = 58, x0 = 408, fs = 43; const winTop = 942 - raise; const pos = capPos(t);
  ctx.save(); ctx.beginPath(); ctx.rect(0, winTop - 2, W, LH * 2 + 4); ctx.clip(); ctx.font = `${fs}px Roboto, Arial, sans-serif`; ctx.textBaseline = 'alphabetic';
  for (let i = Math.max(0, Math.floor(pos) - 3); i < Math.min(CAPS.length, Math.ceil(pos)); i++) { if (CAPS[i][0] > t) continue; const y = winTop + (i - (pos - 2)) * LH; const txt = CAPS[i][1]; const w = ctx.measureText(txt).width;
    ctx.fillStyle = 'rgba(8,8,8,.75)'; ctx.fillRect(x0, y, w + 20, LH); ctx.fillStyle = '#fff'; ctx.fillText(txt, x0 + 10, y + 44); }
  ctx.restore();
}
// ---- YouTube player chrome ----
function ytAlpha(t) { return Math.max(1 - smooth(1.35, 1.75, t), smooth(58.35, 58.6, t)); }
function drawYouTube(ctx, t) {
  // persistent top-right icons
  ctx.save(); ctx.globalAlpha = .9; ctx.strokeStyle = '#fff'; ctx.fillStyle = '#fff'; ctx.lineWidth = 3;
  ctx.beginPath(); ctx.arc(1853, 26, 10, 0, Math.PI * 2); ctx.fill(); ctx.strokeStyle = '#333'; ctx.lineWidth = 2.5; ctx.beginPath(); ctx.moveTo(1853, 19); ctx.lineTo(1853, 27); ctx.lineTo(1859, 30); ctx.stroke();
  ctx.fillStyle = '#fff'; ctx.beginPath(); ctx.moveTo(1880, 33); ctx.quadraticCurveTo(1883, 20, 1893, 20); ctx.lineTo(1893, 14); ctx.lineTo(1903, 24); ctx.lineTo(1893, 33); ctx.lineTo(1893, 27); ctx.quadraticCurveTo(1885, 26, 1880, 33); ctx.fill(); ctx.restore();
  const a = ytAlpha(t); if (a <= 0) return;
  ctx.save(); ctx.globalAlpha = a;
  let g = ctx.createLinearGradient(0, 0, 0, 160); g.addColorStop(0, 'rgba(0,0,0,.55)'); g.addColorStop(1, 'rgba(0,0,0,0)'); ctx.fillStyle = g; ctx.fillRect(0, 0, W, 160);
  g = ctx.createLinearGradient(0, H - 220, 0, H); g.addColorStop(0, 'rgba(0,0,0,0)'); g.addColorStop(1, 'rgba(0,0,0,.7)'); ctx.fillStyle = g; ctx.fillRect(0, H - 220, W, 220);
  ctx.font = '20px Roboto, Arial'; ctx.fillStyle = '#fff'; ctx.fillText("100 Players Simulate Minecraft's Deadliest Hunger Games!", 16, 30);
  // progress bar
  ctx.fillStyle = 'rgba(255,255,255,.3)'; ctx.fillRect(18, 1018, W - 36, 5); const prog = t < 30 ? .0002 : .0065; ctx.fillStyle = '#f00'; ctx.fillRect(18, 1018, Math.max(4, (W - 36) * prog), 5); ctx.beginPath(); ctx.arc(18 + Math.max(4, (W - 36) * prog), 1020, 6, 0, Math.PI * 2); ctx.fill();
  // pause
  ctx.fillStyle = '#fff'; ctx.fillRect(24, 1040, 6, 20); ctx.fillRect(36, 1040, 6, 20);
  // muted speaker
  ctx.beginPath(); ctx.moveTo(72, 1045); ctx.lineTo(78, 1045); ctx.lineTo(86, 1038); ctx.lineTo(86, 1062); ctx.lineTo(78, 1055); ctx.lineTo(72, 1055); ctx.closePath(); ctx.fill();
  ctx.strokeStyle = '#fff'; ctx.lineWidth = 2.5; ctx.beginPath(); ctx.moveTo(91, 1044); ctx.lineTo(101, 1056); ctx.moveTo(101, 1044); ctx.lineTo(91, 1056); ctx.stroke();
  ctx.font = '19px Roboto, Arial'; ctx.fillText(t < 30 ? '0:02 / 2:36:10' : '1:01 / 2:36:10', 126, 1057);
  // CC, settings, exit-fullscreen
  ctx.strokeRect(1771, 1040, 26, 20); ctx.font = 'bold 12px Arial'; ctx.fillText('CC', 1775, 1055);
  ctx.beginPath(); ctx.arc(1831, 1050, 9, 0, Math.PI * 2); ctx.lineWidth = 4; ctx.setLineDash([4, 3]); ctx.stroke(); ctx.setLineDash([]); ctx.beginPath(); ctx.arc(1831, 1050, 4, 0, Math.PI * 2); ctx.lineWidth = 2.5; ctx.stroke();
  ctx.beginPath(); for (const [x, y, dx, dy] of [[1870, 1041, 1, 1], [1888, 1041, -1, 1], [1870, 1059, 1, -1], [1888, 1059, -1, -1]]) { ctx.moveTo(x + dx * 7, y); ctx.lineTo(x + dx * 7, y + dy * 7); ctx.lineTo(x, y + dy * 7); } ctx.stroke();
  if (t > 50) { ctx.fillStyle = 'rgba(40,40,40,.7)'; ctx.beginPath(); ctx.arc(960, 68, 22, 0, Math.PI * 2); ctx.fill(); ctx.strokeStyle = '#fff'; ctx.lineWidth = 2.5; ctx.beginPath(); ctx.moveTo(952, 60); ctx.lineTo(968, 76); ctx.moveTo(968, 60); ctx.lineTo(952, 76); ctx.stroke(); }
  ctx.restore();
}
function drawCursor(ctx, x, y, a = 1) { if (a <= 0) return; ctx.save(); ctx.globalAlpha = a; ctx.translate(x, y); ctx.beginPath(); ctx.moveTo(0, 0); ctx.lineTo(0, 26); ctx.lineTo(6, 20); ctx.lineTo(11, 31); ctx.lineTo(15, 29); ctx.lineTo(10, 19); ctx.lineTo(18, 19); ctx.closePath(); ctx.fillStyle = '#fff'; ctx.fill(); ctx.strokeStyle = '#000'; ctx.lineWidth = 1.6; ctx.stroke(); ctx.restore(); }
// ---- Minecraft GUI bits ----
function mcButton(ctx, x, y, w, h, hover) { ctx.fillStyle = '#000'; ctx.fillRect(x - 6, y - 6, w + 12, h + 12); if (hover) { ctx.fillStyle = '#fff'; ctx.fillRect(x - 6, y - 6, w + 12, h + 12); ctx.fillStyle = '#000'; ctx.fillRect(x - 2, y - 2, w + 4, h + 4); }
  const R = rng('btn'); for (let j = 0; j < h; j += 9) for (let i = 0; i < w; i += 9) { ctx.fillStyle = shade('#7a7a7a', 1 + (R() - .5) * .12); ctx.fillRect(x + i, y + j, Math.min(9, w - i), Math.min(9, h - j)); }
  ctx.fillStyle = 'rgba(255,255,255,.35)'; ctx.fillRect(x, y, w, 9); ctx.fillRect(x, y, 6, h); ctx.fillStyle = 'rgba(0,0,0,.35)'; ctx.fillRect(x, y + h - 14, w, 14); ctx.fillRect(x + w - 6, y, 6, h); }
function drawDifficulty(ctx, t) {
  if (t < 41.45 || t > 44.35) return; const a = 1 - smooth(43.95, 44.35, t); const pop = easeOut(inv(41.45, 41.65, t)); const grow = smooth(42.15, 42.45, t);
  const w = lerp(1030, 1124, grow) * lerp(.85, 1, pop), h = lerp(216, 246, grow) * lerp(.85, 1, pop); const cx = 960, cy = 540;
  ctx.save(); ctx.globalAlpha = a * clamp(pop * 2); mcButton(ctx, cx - w / 2, cy - h / 2, w, h, t > 42.3 && t < 42.95);
  const hard = t >= 42.88; const s = 9 * lerp(.92, 1, grow); const segs = [['Difficulty: ', '#ffffff'], [hard ? 'Hardcore' : 'Easy', hard ? '#ff3a3a' : '#55ff55']];
  const tw = mcWidth('Difficulty: ' + (hard ? 'Hardcore' : 'Easy'), s); mcRich(ctx, segs, cx - tw / 2, cy - 3.5 * s - s, s);
  ctx.restore();
  // cursor clicks the button
  if (t > 42.05) { const k = ease(inv(42.05, 42.45, t)); drawCursor(ctx, lerp(1420, 1250, k) - (t > 42.9 ? (t - 42.9) * 80 : 0), lerp(700, 630, k), a); }
}
const HEART = ['.##.##.', '#rr#rw#', '#rrrrr#', '#rrrrr#', '.#rrr#.', '..#r#..', '...#...'];
const HEART9 = ['.##...##.', '#rr#.#wr#', '#rrr#rrw#', '#rrrrrrr#', '.#rrrrr#.', '..#rrr#..', '...#r#...', '....#....'];
const FOOD = ['....###..', '...#rrr#.', '..#rrwr#.', '..#rrrr#.', '.#brrr#..', '#ww##.#..', '#w#......', '.#.......'];
const ARMOR = ['.##.##.', '#ww#ww#', '#wwwww#', '#wwwww#', '.#www#.', '.#www#.', '..###..'];
function pix(ctx, rows, x, y, s, pal) { for (let r = 0; r < rows.length; r++) for (let c = 0; c < rows[r].length; c++) { const ch = rows[r][c]; if (ch === '.' || !pal[ch]) continue; ctx.fillStyle = pal[ch]; ctx.fillRect(x + c * s, y + r * s, s, s); } }
function drawHotbar(ctx, sel = 8, o = {}) {
  const s = 3, x = 687, y = 1014; ctx.save(); ctx.globalAlpha = o.alpha || 1;
  ctx.fillStyle = 'rgba(0,0,0,.6)'; ctx.fillRect(x, y, 182 * s, 22 * s);
  for (let i = 0; i < 9; i++) { const sx = x + s + i * 20 * s; ctx.strokeStyle = 'rgba(150,150,150,.9)'; ctx.lineWidth = s; ctx.strokeRect(sx + s / 2, y + s * 1.5, 20 * s - s, 20 * s - s); ctx.fillStyle = 'rgba(120,120,120,.35)'; ctx.fillRect(sx + s, y + 2 * s, 18 * s, 18 * s); }
  if (o.items) o.items.forEach((it, i) => { if (it) it(ctx, x + s + i * 20 * s + 3 * s, y + 4 * s, s); });
  const selx = x + sel * 20 * s - s; ctx.strokeStyle = '#000'; ctx.lineWidth = s; ctx.strokeRect(selx + s / 2, y - s / 2, 24 * s - s, 24 * s - s); ctx.strokeStyle = '#e8e8e8'; ctx.lineWidth = 2 * s; ctx.strokeRect(selx + 2 * s, y + s, 24 * s - 4 * s, 24 * s - 4 * s);
  const hy = y - 13 * s; const hearts = o.hearts == null ? 10 : o.hearts;
  for (let i = 0; i < 10; i++) pix(ctx, HEART9, x + i * 8 * s, hy, s, { '#': '#1a0000', r: i < hearts ? '#e01818' : '#3a1010', w: i < hearts ? '#ffb0b0' : '#3a1010' });
  for (let i = 0; i < 10; i++) pix(ctx, FOOD, x + 182 * s - (i + 1) * 8 * s - s, hy, s, { '#': '#2a1a0a', r: '#b8622e', w: '#e8e0d0', b: '#8a4a20' });
  if (o.armor) for (let i = 0; i < 10; i++) pix(ctx, ARMOR, x + i * 8 * s, hy - 10 * s, s, { '#': '#202020', w: '#d0d0d0' });
  ctx.restore();
}
function drawGoldenApple(ctx, x, y, s) { const rows = ['.....#....', '....#g....', '...##.....', '.##yyy##..', '#yyywyyy#.', '#yywyyyy#.', '#yyyyyyy#.', '#yyyyyoy#.', '.#yyyoy#..', '..##o##...'];
  pix(ctx, rows, x, y, s, { '#': '#5a3a00', g: '#3a8a2a', y: '#f2c22a', w: '#fff6b0', o: '#c88a10' }); }
function drawCrit(ctx, x, y, sz, a) { ctx.save(); ctx.globalAlpha = clamp(a) * .85; ctx.fillStyle = '#e6d3a8'; const p = sz / 5; for (const [i, j] of [[2, 0], [2, 1], [0, 2], [1, 2], [2, 2], [3, 2], [4, 2], [2, 3], [2, 4], [1, 1], [3, 3], [3, 1], [1, 3]]) ctx.fillRect(x + i * p, y + j * p, p, p); ctx.restore(); }
// ---- chat ----
const BC = [['[', '#aa0000'], ['Broadcast', '#ff5555'], [']', '#aa0000']];
const CHAT = [
  [40.0, [['Evbo_: me and sharpness winning', '#fff']]], [40.4, [['conexion: HUGE', '#fff']]], [40.8, [['Evbo_: me and sharpness winning', '#fff']]], [41.1, [['Evbo_: me and sharpness winning', '#fff']]],
  [41.4, [...BC, ['10 Seconds', '#ffff55'], ['- Until the Hunger Games begin!', '#ffaa00']]], [42.0, [['tentee_: "ne"', '#fff']]], [42.6, [['Giuseppecraft: no', '#fff']]], [43.2, [['huskss: golem in the pocket', '#fff']]],
  [43.9, [['GSharkGamer: WOOO', '#fff']]], [44.6, [['DrDukeYT: 30 kills just from me', '#fff']]],
  [46.5, [...BC, ['3', '#ffff55']]], [47.5, [...BC, ['2', '#ffff55']]], [48.5, [...BC, ['1', '#ffff55']]],
  [49.5, [...BC, ['The 3rd Annual Hunger Games have', '#ffff55']]], [49.5, [['officially begun!', '#ffff55']]], [49.7, [...BC, ['PvP will be enabled in 60 seconds', '#ff5555']]],
];
function drawChat(ctx, t) { const s = 2, lh = 18, bottom = 948, x = 8, w = 662; const lines = CHAT.filter(c => c[0] <= t).slice(-10);
  lines.forEach((c, i) => { const age = t - c[0]; const a = clamp(10 - age); if (a <= 0) return; const y = bottom - (lines.length - i) * lh; ctx.save(); ctx.globalAlpha = a;
    ctx.fillStyle = 'rgba(0,0,0,.42)'; ctx.fillRect(x, y, w, lh); mcRich(ctx, c[1], x + 4, y + 2, s); ctx.restore(); }); }
function drawMic(ctx) { ctx.save(); ctx.fillStyle = '#d8d8d8'; ctx.fillRect(64, 990, 12, 18); ctx.fillRect(60, 1004, 20, 3); ctx.fillRect(68, 1007, 4, 8); ctx.fillRect(62, 1014, 16, 3); ctx.strokeStyle = '#e02020'; ctx.lineWidth = 4; ctx.beginPath(); ctx.moveTo(56, 1018); ctx.lineTo(84, 988); ctx.stroke(); ctx.restore(); }
function drawTitle(ctx, txt, alpha, s = 12) { if (alpha <= 0) return; ctx.save(); ctx.globalAlpha = alpha; const w = mcWidth(txt, s); mcText(ctx, txt, 958 - w / 2, 420, s, '#ffff55', true, '#3f3f15'); ctx.restore(); }
function drawCrosshair(ctx) { ctx.save(); ctx.globalCompositeOperation = 'difference'; ctx.fillStyle = '#ddd'; ctx.fillRect(957, 524, 4, 30); ctx.fillRect(944, 537, 30, 4); ctx.restore(); }
// item icons for GUI
function iconCobweb(ctx, x, y, s) { ctx.strokeStyle = '#e8e8e8'; ctx.lineWidth = s * .8; ctx.beginPath(); for (let i = 0; i < 4; i++) { const a = i * Math.PI / 4; ctx.moveTo(x + 8 * s - Math.cos(a) * 7 * s, y + 8 * s - Math.sin(a) * 7 * s); ctx.lineTo(x + 8 * s + Math.cos(a) * 7 * s, y + 8 * s + Math.sin(a) * 7 * s); } ctx.stroke(); ctx.strokeRect(x + 4 * s, y + 4 * s, 8 * s, 8 * s); ctx.strokeRect(x + 2 * s, y + 2 * s, 12 * s, 12 * s); }
function iconSword(ctx, x, y, s, kind = 'iron') { const cells = swordCells(kind); for (const [cx, cy, col] of cells) { if (cx < 0 || cy < 0 || cx > 15 || cy > 15) continue; ctx.fillStyle = col; ctx.fillRect(x + cx * s, y + cy * s, s, s); } }
function iconLeggings(ctx, x, y, s) { pix(ctx, ['.#######.', '.#wwwww#.', '.#w###w#.', '.#w#.#w#.', '.#w#.#w#.', '.#w#.#w#.', '.#w#.#w#.', '.###.###.'], x + 3 * s, y + 3 * s, s * 1.1, { '#': '#3a3a3a', w: '#d6d6d6' }); }
function iconBerries(ctx, x, y, s) { pix(ctx, ['...gg....', '..g..g...', '.rr..rr..', 'rrwr.rwrr', 'rrrr.rrrr', '.rr...rr.', '...rrr...', '..rwrr...', '...rr....'], x + 3 * s, y + 3 * s, s * 1.1, { g: '#2a6a2a', r: '#b0142a', w: '#ff8090' }); }
function iconCount(ctx, n, x, y, s) { const str = String(n); mcText(ctx, str, x + 17 * s - mcWidth(str, s), y + 9 * s, s, '#fff'); }
function drawChestGui(ctx, T) {
  ctx.fillStyle = 'rgba(16,16,16,.72)'; ctx.fillRect(0, 0, W, H);
  const s = 3, gw = 176 * s, gh = 168 * s, x = 960 - gw / 2, y = 528 - gh / 2;
  ctx.fillStyle = '#000'; ctx.fillRect(x + s, y, gw - 2 * s, gh); ctx.fillRect(x, y + s, gw, gh - 2 * s); ctx.fillStyle = '#c6c6c6'; ctx.fillRect(x + s, y + s, gw - 2 * s, gh - 2 * s);
  ctx.fillStyle = '#fff'; ctx.fillRect(x + s, y + s, gw - 3 * s, 2 * s); ctx.fillRect(x + s, y + s, 2 * s, gh - 3 * s); ctx.fillStyle = '#555'; ctx.fillRect(x + 3 * s, y + gh - 3 * s, gw - 4 * s, 2 * s); ctx.fillRect(x + gw - 3 * s, y + 3 * s, 2 * s, gh - 4 * s);
  mcText(ctx, 'Chest', x + 8 * s, y + 6 * s, s, '#404040', false); mcText(ctx, 'Inventory', x + 8 * s, y + 74 * s, s, '#404040', false);
  const slot = (sx, sy) => { ctx.fillStyle = '#373737'; ctx.fillRect(sx, sy, 18 * s, 18 * s); ctx.fillStyle = '#fff'; ctx.fillRect(sx + s, sy + s, 17 * s, 17 * s); ctx.fillStyle = '#8b8b8b'; ctx.fillRect(sx + s, sy + s, 16 * s, 16 * s); };
  const P = (c, r, top) => [x + (7 + c * 18) * s, y + (top + r * 18) * s];
  for (let r = 0; r < 3; r++) for (let c = 0; c < 9; c++) slot(...P(c, r, 17));
  for (let r = 0; r < 3; r++) for (let c = 0; c < 9; c++) slot(...P(c, r, 84));
  for (let c = 0; c < 9; c++) slot(...P(c, 0, 142));
  let [a, b] = P(0, 0, 17); iconCobweb(ctx, a + s, b + s, s); iconCount(ctx, 2, a + s, b + s, s);
  [a, b] = P(7, 0, 17); iconSword(ctx, a + s, b + s, s, 'iron');
  [a, b] = P(6, 2, 17); iconLeggings(ctx, a + s, b + s, s);
  [a, b] = P(5, 2, 17); ctx.fillStyle = 'rgba(255,255,255,.5)'; ctx.fillRect(a + s, b + s, 16 * s, 16 * s);
  [a, b] = P(8, 0, 142); iconBerries(ctx, a + s, b + s, s); iconCount(ctx, 6, a + s, b + s, s);
  drawCursor(ctx, 1028, 22, 1);
}
function drawFpHud(ctx, T, s) {
  drawCrosshair(ctx);
  drawHotbar(ctx, 8, { items: [null, null, null, null, null, null, null, null, (c, x, y, sc) => iconBerries(c, x - sc, y - sc, sc)] });
  if (T > 58.2) { const a = 1 - smooth(59.6, 60.2, T); ctx.save(); ctx.globalAlpha = a; const w = mcWidth('Sweet Berries', 3); mcText(ctx, 'Sweet Berries', 958 - w / 2, 895, 3, '#ffffff'); ctx.restore(); }
  drawChat(ctx, T); drawMic(ctx);
  if (T >= 46.5 && T < 49.5) { const n = 3 - Math.floor(T - 46.5); const k = (T - 46.5) % 1; drawTitle(ctx, String(n), clamp(k * 6) * (1 - smooth(.85, 1, k))); }
  if (T >= 49.5) drawTitle(ctx, 'Go', clamp((T - 49.5) * 6) * (1 - smooth(53.6, 53.95, T)));
  if (s.chest) drawChestGui(ctx, T);
}
