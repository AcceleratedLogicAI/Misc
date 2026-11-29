// ===================== utilities =====================
const W = 1920, H = 1080, FPS = 30, DURATION = 60.23;
const clamp = (v, a = 0, b = 1) => Math.max(a, Math.min(b, v));
const lerp = (a, b, t) => a + (b - a) * t;
const inv = (a, b, v) => clamp((v - a) / (b - a));
const ease = t => t < .5 ? 2 * t * t : 1 - Math.pow(-2 * t + 2, 2) / 2;
const easeOut = t => 1 - Math.pow(1 - t, 3);
const easeIn = t => t * t * t;
const smooth = (a, b, v) => { const t = inv(a, b, v); return t * t * (3 - 2 * t); };
function hashStr(s) { let h = 2166136261; for (let i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = Math.imul(h, 16777619); } return h >>> 0; }
function rng(seed) { let s = (typeof seed === 'string' ? hashStr(seed) : seed) >>> 0 || 1; return () => { s ^= s << 13; s >>>= 0; s ^= s >>> 17; s ^= s << 5; s >>>= 0; return s / 4294967296; }; }
// deterministic value noise 2D
function vnoise(seed) {
  const R = rng(seed), P = new Float32Array(512); for (let i = 0; i < 512; i++) P[i] = R();
  const h = (x, y) => P[((x * 73856093) ^ (y * 19349663)) & 511];
  return (x, y) => { const xi = Math.floor(x), yi = Math.floor(y), xf = x - xi, yf = y - yi; const u = xf * xf * (3 - 2 * xf), v = yf * yf * (3 - 2 * yf);
    return lerp(lerp(h(xi, yi), h(xi + 1, yi), u), lerp(h(xi, yi + 1), h(xi + 1, yi + 1), u), v); };
}
function fbm(n, x, y, o = 4) { let a = 0, f = 1, amp = .5; for (let i = 0; i < o; i++) { a += n(x * f, y * f) * amp; f *= 2; amp *= .5; } return a; }
function hex2rgb(h) { const n = parseInt(h.slice(1), 16); return [(n >> 16) & 255, (n >> 8) & 255, n & 255]; }
function shade(h, k) { const [r, g, b] = hex2rgb(h); const f = c => clamp(Math.round(c * k), 0, 255); return `rgb(${f(r)},${f(g)},${f(b)})`; }
function mkCanvas(w, h) { const c = document.createElement('canvas'); c.width = w; c.height = h; return c; }
// wobble used by handheld cameras (deterministic)
const _wn = vnoise('wobble');
function wob(t, f = 1, seed = 0) { return (_wn(t * f + seed * 17.3, seed * 3.1) - .5) * 2; }
