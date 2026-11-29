# Benchmark remake: "100 Players Simulate Minecraft's Deadliest Hunger Games!" (first 60 s)

The source is `Benchmark/Recording 2026-11-28 072710.mp4`, a 60.23 s, 1920×1080, 30 fps screen recording of the YouTube intro.

## Deliverables
| File | What it is |
|---|---|
| `hunger_games_intro_remake.html` | **One self-contained HTML file** with three.js r159, the Roboto font and all code inlined. It has no external requests. Open it in a browser and it plays. Click or press Space to pause. ←/→ seeks. |
| `hunger_games_intro_remake.mp4` | 1920×1080, 30 fps, 60.23 s, H.264, **no audio track**. It was rendered frame by frame from the HTML. |

Every texture, skin, map and GUI element is drawn procedurally at load time. Nothing is copied from the source video.

## Shot breakdown (matched to the original's cut times)
| Time | Original | Remake |
|---|---|---|
| 0.00–11.70 | Cinematic brawl in a village: a tower, a blue timber facade, stylised trees | Voxel village with depth of field (DOF). 9 skinned players fight and die (poof), and the purple player wears a crown |
| 11.70–15.90 | A runner on a sand path toward a castle, an axe in a tree, a light beam | Same layout. A beam with a flash appears at 14.9 s |
| 15.90–17.10 | Sword4000 walks through a white door | Interior with an open door and quartz panels |
| 17.10–18.77 | A large manor with a wheat farm and farmers | Manor with stepped roof, gable, wheat field and farmers |
| 18.77–20.23 | A blue-haired player leaps onto a block, sword raised | Same, with a girl walking in the background |
| 20.23–24.75 | The king fights the slime-head; the king dies and the crown is taken | Same choreography: the crown arcs into the slime-head's hand and is put on |
| 24.75–30.35 | Wood planks, the map unfolds, labels Tower/Home/Cornucopia/Castle appear | Procedural map with torn paper and a curl-in. Labels pop in, then a whip-tilt down |
| 30.35–33.47 | Sword4000 on a pedestal with a nametag | Gameplay-style spawn: pedestal, wall, colonnade, keep |
| 33.47–38.00 | Wide shot of the spawn | Keep with spires, a tree ring, 24 pedestals and campfire smoke |
| 38.00–41.45 | PvP against "conexion" (diamond armour), golden apple, crits | Dark forest, shaky first-person view, sword, then golden apple, crit particles, HUD |
| 41.45–44.35 | "Difficulty: Easy" button is clicked and becomes "Hardcore" | Minecraft button with hover and cursor click over the blurred background |
| 44.35–51.0 | First-person on the pedestal, chat, countdown 3‑2‑1 and "Go" | Same, with timed chat broadcasts that fade like Minecraft chat |
| 51.0–59.0 | Sprint into the cornucopia: stairs, colonnade, plaza, "Dead spawn" | Keyframed first-person run with head-bob, other tributes sprinting, "InProper" |
| 59.0–60.23 | Chest GUI opens, YouTube controls appear | Chest/Inventory GUI (cobweb ×2, iron sword, leggings, sweet berries) |

The overlays match the source: YouTube roll-up captions with the original wording and timings, the player chrome at the start and end, the top-right icons, and the mouse cursor.

## Rebuilding / re-rendering
```bash
npm i three@0.159.0 @fontsource/roboto puppeteer-core @sparticuz/chromium
node build.mjs ./node_modules            # -> hunger_games_intro_remake.html
```
For the MP4, the page is opened headlessly with `?capture`. `window.renderAt(t)` is called for each frame `t = n/30`, the canvas is grabbed as JPEG, and the frames are piped to `ffmpeg -an -c:v libx264 -crf 18 -pix_fmt yuv420p`.
