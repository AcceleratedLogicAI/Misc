// Bundles src/*.js + three.min.js + Roboto into ONE self-contained HTML file.
// usage: node build.mjs <path-to-node_modules>
import fs from 'fs'; import path from 'path'; import { fileURLToPath } from 'url';
const here = path.dirname(fileURLToPath(import.meta.url));
const nm = process.argv[2] || path.join(here, 'node_modules');
const three = fs.readFileSync(path.join(nm, 'three/build/three.min.js'), 'utf8');
const roboto = fs.readFileSync(path.join(nm, '@fontsource/roboto/files/roboto-latin-400-normal.woff2')).toString('base64');
const src = fs.readdirSync(path.join(here, 'src')).filter(f => f.endsWith('.js')).sort().map(f => `// ---- ${f} ----\n` + fs.readFileSync(path.join(here, 'src', f), 'utf8')).join('\n');
const html = `<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>100 Players Simulate Minecraft's Deadliest Hunger Games! — HTML remake</title>
<style>
@font-face{font-family:Roboto;src:url(data:font/woff2;base64,${roboto}) format('woff2');font-weight:400}
html,body{margin:0;height:100%;background:#000;color:#fff;font-family:Roboto,Arial,sans-serif;overflow:hidden}
#wrap{display:flex;flex-direction:column;align-items:center;justify-content:center;height:100%}
#out{display:block;background:#000;image-rendering:auto;cursor:pointer}
#bar{height:44px;width:100%;max-width:1920px;display:flex;align-items:center;gap:12px;padding:0 12px;box-sizing:border-box}
#bar button{background:none;border:0;color:#fff;font-size:18px;cursor:pointer;width:32px}
#seek{flex:1;accent-color:#f00}
#time{font-size:14px;opacity:.85;min-width:90px;text-align:right}
#loading{position:fixed;inset:0;display:flex;align-items:center;justify-content:center;font-size:18px;opacity:.7}
body.capture #bar{display:none}
</style></head><body>
<div id="wrap"><canvas id="out" width="1920" height="1080"></canvas>
<div id="bar"><button id="pp">❚❚</button><input id="seek" type="range" min="0" step="0.01" value="0"><span id="time">0:00</span></div></div>
<div id="loading">building voxel worlds…</div>
<script>${three}</script>
<script>
${src}
</script></body></html>`;
const out = path.join(here, 'hunger_games_intro_remake.html'); fs.writeFileSync(out, html); console.log('wrote', out, (html.length / 1024 | 0) + ' KB');
