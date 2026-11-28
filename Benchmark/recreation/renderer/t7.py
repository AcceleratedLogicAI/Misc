import numpy as np
from PIL import Image
import overlay as ov

W,H = 1920,1080
img = np.zeros((H,W,3)); img[...,0]=0.35; img[...,1]=0.45; img[...,2]=0.30
img[...,0] += np.linspace(0,0.4,W)[None,:]
pil = Image.fromarray(ov.to_display(img))
pil = ov.draw_caption(pil, "For years, people have joined Minecraft servers claiming to be the deadliest", W, H)
pil = ov.draw_title(pil, "100 Players Simulate Minecraft's Deadliest Hunger Games!", W, H)
pil = ov.draw_crosshair(pil, W, H)
pil = ov.draw_status(pil, W, H, hearts=8, hunger=9, xp=0.4, level=3)
pil = ov.draw_hotbar(pil, W, H, selected=0, items=[('sword_big',None),('apple',None),('block',None),('pickaxe',None)])
pil = ov.draw_timer(pil, W, H, 137)
pil = ov.draw_chat(pil, W, H, [("Rusher joined in the pocket", (255,255,255)),
                               ("[Gudzcraft11]: The 3rd Annual Hunger Games have", (60,255,60)),
                               (">> Dead spawn.", (235,235,235)),
                               (">> Where is the chest?", (235,235,235))])
pil = ov.draw_actionbar(pil, W, H, "Go")
pil.save('/tmp/hud_test.png')
# chest gui test
pil2 = Image.fromarray(ov.to_display(img*0.4))
pil2 = ov.draw_chest_gui(pil2, W, H, s=1.0)
pil2.save('/tmp/chest_test.png')
print('ok')
