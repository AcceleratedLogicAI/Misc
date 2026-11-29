// ===================== engine / timeline / playback =====================
let renderer, OUT, SCR, SCR2, SK, SMALL, HALF; const SHOT_BY = {};
// blur via a half-resolution buffer (4x cheaper than a full-res canvas blur)
function blurDraw(ctx, src, px) { HALF.g.clearRect(0, 0, 960, 540); HALF.g.filter = `blur(${px / 2}px)`; HALF.g.drawImage(src, 0, 0, 960, 540); HALF.g.filter = 'none'; ctx.drawImage(HALF.c, 0, 0, W, H); }
function canvasPair(w, h) { const c = mkCanvas(w, h); return { c, g: c.getContext('2d') }; }
function cineGrade(ctx) {
  // cheap bloom + warm grade + vignette for the "cinematic render" look
  SMALL.g.filter = 'blur(6px)'; SMALL.g.drawImage(ctx.canvas, 0, 0, 480, 270); SMALL.g.filter = 'none';
  ctx.save(); ctx.globalCompositeOperation = 'screen'; ctx.globalAlpha = .22; ctx.drawImage(SMALL.c, 0, 0, W, H); ctx.restore();
  ctx.save(); const v = ctx.createRadialGradient(W / 2, H / 2, H * .45, W / 2, H / 2, H * 1.05); v.addColorStop(0, 'rgba(0,0,0,0)'); v.addColorStop(1, 'rgba(10,5,0,.35)'); ctx.fillStyle = v; ctx.fillRect(0, 0, W, H);
  ctx.restore();
}
function drawShot(sh, t, ctx) {
  const lt = Math.max(0, t - sh.start);
  if (sh.flat) { sh.draw(ctx, lt, t); return; }
  const st = sh.state; sh.update(st, lt, t);
  renderer.toneMapping = sh.cine ? THREE.ACESFilmicToneMapping : THREE.NoToneMapping; renderer.toneMappingExposure = sh.cine ? 1.05 : 1;
  renderer.shadowMap.enabled = !!sh.cine; renderer.shadowMap.needsUpdate = true;
  const gl = renderer.domElement;
  ctx.save();
  if (sh.dof) {
    st.cam.layers.set(1); renderer.setClearColor(0x000000, 1); renderer.render(st.scene, st.cam); ctx.drawImage(gl, 0, 0); blurDraw(ctx, gl, sh.dof);
    const bg = st.scene.background; st.scene.background = null; st.cam.layers.set(0); renderer.setClearColor(0x000000, 0); renderer.shadowMap.needsUpdate = false;
    renderer.render(st.scene, st.cam); st.scene.background = bg; ctx.drawImage(gl, 0, 0);
  } else {
    renderer.setClearColor(0x000000, 1); st.cam.layers.set(0); renderer.render(st.scene, st.cam); ctx.drawImage(gl, 0, 0);
    if (st.blur > .2) blurDraw(ctx, gl, st.blur);
  }
  if (st.dark) { ctx.fillStyle = `rgba(0,10,0,${st.dark})`; ctx.fillRect(0, 0, W, H); }
  if (sh.cine) cineGrade(ctx);
  if (sh.post) sh.post(ctx, st, lt, t);
  ctx.restore();
}
function renderFrame(t) {
  const g = OUT.g; g.setTransform(1, 0, 0, 1, 0, 0); g.globalAlpha = 1; g.filter = 'none'; g.fillStyle = '#000'; g.fillRect(0, 0, W, H);
  const sh = SHOTS.find(s => t >= s.start && t < s.end) || SHOTS[SHOTS.length - 1];
  drawShot(sh, t, g);
  drawDifficulty(g, t);
  drawCaptions(g, t, 69 * ytAlpha(t));
  drawYouTube(g, t);
  drawCursor(g, 1805, 445, 1 - smooth(1.3, 1.6, t));
}
async function init() {
  await document.fonts.load('43px Roboto'); await document.fonts.load('20px Roboto');
  buildTextures(); SK = skinLib(); drawMapCanvas(); planksCanvas();
  OUT = { c: document.getElementById('out') }; OUT.g = OUT.c.getContext('2d'); SCR = canvasPair(W, H); SCR2 = canvasPair(W, H); SMALL = canvasPair(480, 270); HALF = canvasPair(960, 540);
  renderer = new THREE.WebGLRenderer({ antialias: !params.has('noaa'), alpha: true, preserveDrawingBuffer: true }); renderer.setPixelRatio(1); renderer.setSize(W, H, false);
  renderer.outputColorSpace = THREE.SRGBColorSpace; renderer.shadowMap.type = THREE.PCFSoftShadowMap; renderer.shadowMap.autoUpdate = false;
  for (const s of SHOTS) { SHOT_BY[s.name] = s; if (s.init) s.state = s.init(); }
  for (const s of SHOTS) if (s.state) { renderer.compile(s.state.scene, s.state.cam); }
}
// ---------- playback UI ----------
const params = new URLSearchParams(location.search); const CAPTURE = params.has('capture');
let playing = !CAPTURE, curT = +(params.get('t') || 0), lastNow = 0;
function fit() { const c = OUT.c, ar = W / H, vw = innerWidth, vh = innerHeight - (CAPTURE ? 0 : 44); const w = Math.min(vw, vh * ar); c.style.width = w + 'px'; c.style.height = (w / ar) + 'px'; }
function fmt(t) { const s = Math.floor(t); return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`; }
function loop(now) { if (playing) { const dt = lastNow ? (now - lastNow) / 1000 : 0; curT += Math.min(dt, .1); if (curT >= DURATION) curT = 0; } lastNow = now; renderFrame(curT); ui(); requestAnimationFrame(loop); }
function ui() { const r = document.getElementById('seek'); if (r && document.activeElement !== r) r.value = curT; const l = document.getElementById('time'); if (l) l.textContent = fmt(curT) + ' / ' + fmt(DURATION); const b = document.getElementById('pp'); if (b) b.textContent = playing ? '❚❚' : '►'; }
window.renderAt = t => { renderFrame(t); };
window.addEventListener('load', async () => {
  await init(); fit(); addEventListener('resize', fit);
  if (CAPTURE) { document.body.classList.add('capture'); window.__ready = true; return; }
  document.getElementById('pp').onclick = () => { playing = !playing; };
  OUT.c.onclick = () => { playing = !playing; };
  const r = document.getElementById('seek'); r.max = DURATION; r.oninput = () => { curT = +r.value; };
  addEventListener('keydown', e => { if (e.code === 'Space') { playing = !playing; e.preventDefault(); } if (e.code === 'ArrowRight') curT = Math.min(DURATION - .01, curT + 2); if (e.code === 'ArrowLeft') curT = Math.max(0, curT - 2); });
  document.getElementById('loading').remove(); requestAnimationFrame(loop);
});
