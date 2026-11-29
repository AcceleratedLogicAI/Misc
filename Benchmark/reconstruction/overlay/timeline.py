"""Per-frame 2D overlay timeline: YouTube player chrome + captions, Minecraft HUD, chat, titles, chest GUI.

All timings were measured from the reference video (analysis only) and are encoded here as data.
"""
import math
import numpy as np
from . import youtube as YT
from . import hud as H
from . import mcfont as F

# ------------------------------------------------------------------ captions
# (scroll start frame, lines after the scroll, number of lines scrolled in, scroll duration)
CAPTIONS = [
    (-1, ["For years, people have joined Minecraft", "servers claiming to be the deadliest"], 2, 1),
    (63, ["players. But what would happen if 100 of", "the real deadliest Minecraft players"], 2, 7),
    (212, ["were all invited to the same server with", "the goal to be the last player standing?"], 2, 7),
    (363, ["Where to survive, they'll have to create", "some of the best traps ever seen in"], 2, 7),
    (471, ["Minecraft, build secure bases with their", "trustworthy teammates, and race to craft"], 2, 7),
    (619, ["legendary weapons to help prove", "themselves as the best players in the"], 2, 7),
    (733, ["world. Well, today I dropped 100 players", "into this map for the deadliest"], 2, 7),
    (858, ["Minecraft Hunger Games of all time. This", "was by far my hardest challenge yet and"], 2, 7),
    (1013, ["turned out to be one of the craziest", "stories I have ever been a part of. But"], 2, 7),
    (1137, ["will I be the last one standing in my", "third annual Hunger Games? Well, with"], 2, 7),
    (1280, ["only one life, 3 years of preparation", "was about to be put to the test."], 2, 7),
    (1441, [">> Wait, wait. I'm ruining it.", ">> Let's go."], 2, 7),
    (1529, [">> Oh, this is what I've been waiting all", "year for. stuff. Let's get stuff."], 2, 7),
    (1616, [">> This is what we've all been waiting for.", ">> What is this?"], 2, 7),
    (1727, [">> What is this?", ">> Dead spawn."], 1, 4),
    (1733, [">> Dead spawn.", ">> Where is the chest?"], 1, 4),
    (1785, [">> Where is the chest?", ">> Where are the chest? Oh, they're in the"], 1, 4),
    (1797, [">> Where are the chest? Oh, they're in the", "they're in the very middle."], 1, 4),
    (1806, [">> Dead spawn.", ">> Where is the chest?"], 0, 1),
]


def caption_state(fi):
    k = 0
    for i, c in enumerate(CAPTIONS):
        if fi >= c[0]:
            k = i
    s, lines, n, dur = CAPTIONS[k]
    u = min(1.0, (fi - s + 1) / dur) if n > 0 else 1.0
    prev = CAPTIONS[k - 1][1] if k > 0 else None
    u = u * u * (3 - 2 * u)
    return prev, lines, u, n


# ------------------------------------------------------------------ player chrome
def smooth(x):
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


def controls_alpha(fi):
    if fi < 66:
        return 1.0
    if fi < 76:
        return 1.0 - smooth((fi - 66) / 10)
    if fi < 1757:
        return 0.0
    if fi < 1785:
        return smooth((fi - 1757) / 8)
    return 1.0 - smooth((fi - 1785) / 6)


def caption_bottom(fi):
    a = controls_alpha(fi)
    return YT.CAP['bottom_hidden'] + (YT.CAP['bottom_shown'] - YT.CAP['bottom_hidden']) * a


# ------------------------------------------------------------------ chat
W_, Y_, R_, DR_, G_ = H.WHITE, H.YEL, H.RED, H.DRED, (0.67, 0.67, 0.67)
BC = [("[", DR_), ("Broadcast", R_), ("] ", DR_)]
# (appear frame, fade start frame, runs)
CHAT = [
    (-99, 1330, [("Evbo_: me and sharpness winning", W_)]),
    (-98, 1330, [("JustAlys: GOOD LUCK", W_)]),
    (-97, 1415, [("Evbo_: me and sharpness winning", W_)]),
    (-96, 1405, [("conexion: HUGE", W_)]),
    (-95, 1420, [("Evbo_: me and sharpness winning", W_)]),
    (-94, 1430, [("Evbo_: me and sharpness winning", W_)]),
    (-93, 1460, BC + [("10 Seconds", Y_), (" - Until the Hunger Games begin!", W_)]),
    (-92, 1472, [("tentee_: \"me\"", W_)]),
    (-91, 1540, [("Giuseppecraft no", W_)]),
    (-90, 1605, [("husksss: golem in the pocket", W_)]),
    (1345, 1625, [("GSharkGamer: WOOO", W_)]),
    (1347, 1635, [("DrDukeYT: 30 kills just from me", W_)]),
    (1398, 1675, BC + [("3", Y_)]),
    (1428, 1705, BC + [("2", Y_)]),
    (1458, 1735, BC + [("1", Y_)]),
    (1485, 1762, [("The 3rd Annual Hunger Games have", Y_)]),
    (1485, 1762, [("officially begun!", Y_)]),
    (1486, 1764, [("PvP will be enabled in 60 seconds", R_)]),
]
FADE = 10


def chat_lines(fi):
    vis = [(a, f, r) for (a, f, r) in CHAT if a <= fi]
    vis = vis[-10:]
    out = []
    for a, f, r in vis:
        al = 1.0 if fi < f else max(0.0, 1.0 - (fi - f) / FADE)
        if al > 0:
            out.append((r, al))
    return out


# ------------------------------------------------------------------ titles
def title_state(fi):
    """Large yellow countdown titles."""
    for txt, a, b, fade_out in (("3", 1397, 1423, 0), ("2", 1428, 1453, 0), ("1", 1458, 1481, 0), ("Go", 1489, 1608, 14)):
        if a <= fi < b + fade_out:
            al = smooth((fi - a + 1) / 4)
            if fi >= b:
                al *= 1 - (fi - b) / fade_out
            return txt, al
    return None, 0.0


# ------------------------------------------------------------------ chest GUI contents
def chest_items(fi):
    sword = H.icon_drawer('sword')
    legs = H.icon_drawer('leggings')
    web = H.icon_drawer('cobweb', 2)
    berries = H.icon_drawer('berries', 6)
    if fi < 1803:
        return {('c', 0): web, ('c', 7): sword, ('c', 24): legs, ('h', 8): berries}
    return {('c', 0): web, ('h', 6): legs, ('h', 7): sword, ('h', 8): berries}


# ------------------------------------------------------------------ main compositor
GAMEPLAY_HUD = (1335, 1807)
FOREST_HUD = (1141, 1248)


def compose(fi, base):
    """base: uint8 RGB 1920x1080 3D render.  Returns the final frame (uint8 RGB)."""
    img = base.copy()
    # --- Minecraft GUI (drawn in-game, i.e. under the YouTube chrome)
    if FOREST_HUD[0] <= fi < FOREST_HUD[1]:
        c = H.canvas()
        H.crosshair(c)
        H.hotbar(c, selected=0)
        H.hearts(c)
        H.hunger(c)
        H.xp_bar(c, 0.0)
        H.mic_icon(c)
        if fi >= 1215:
            H.tooltip_name(c, "Golden Apple", (0.33, 1.0, 1.0), 958, 892, scale=3, alpha=1.0)
        img = YT.over(img, H.to_rgba8(c))
    if GAMEPLAY_HUD[0] <= fi < GAMEPLAY_HUD[1]:
        c = H.canvas()
        if fi >= 1770:
            # chest screen darkens the world (vanilla background gradient)
            H.blend_rect_over(c, 0, 0, 1920, 1080, (0.06, 0.06, 0.07), 0.72)
        else:
            H.crosshair(c)
        H.hotbar(c, selected=8, items=({8: H.icon_drawer('berries', 6)} if fi >= 1770 else None))
        H.hearts(c)
        H.hunger(c)
        H.xp_bar(c, 0.0)
        H.mic_icon(c)
        t, al = title_state(fi)
        if t:
            H.title(c, t, alpha=al, scale=12 if t == 'Go' else 9, cy=420 if t == 'Go' else 425)
        if fi < 1770:
            H.chat(c, chat_lines(fi))
        else:
            H.chest_gui(c, items=chest_items(fi), hover_slot=('c', 16) if fi < 1803 else None)
            H.tooltip_name(c, "InProper", (1, 1, 1), 1440, 344, scale=3, alpha=0.45)
            H.tooltip_name(c, "Sweet Berries", (1, 1, 1), 958, 892, scale=3, alpha=0.6)
        img = YT.over(img, H.to_rgba8(c))
    # --- YouTube chrome
    a = controls_alpha(fi)
    if fi >= 1770:
        img = YT.over(img, YT.exit_button_layer(1.0))
        img = YT.over(img, YT.cursor_layer(960, 18))
    if a > 0:
        if fi < 100:
            img = YT.over(img, YT.title_layer(a))
        t = fi / 30.0 + 2
        tt = f"{int(t // 60)}:{int(t % 60):02d} / 2:36:10"
        img = YT.over(img, YT.controls_layer(a, time_text=tt, progress_px=int(round(1896 * (t - 2) / 9370.0))))
    img = YT.over(img, YT.icons_layer())
    prev, lines, u, n = caption_state(fi)
    img = YT.over(img, YT.caption_layer(prev, lines, u, caption_bottom(fi), n_scroll=max(n, 1)))
    return img
