"""pipeline.py - render scenes, composite transitions, overlay, encode"""
import os, sys, math, subprocess, json
import numpy as np
from PIL import Image, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from worldio import render_frames
import overlays as OV

OUT = "recon/out"
FINAL = "recon/out/final"
NFRAMES = 1807

# scene render windows (include transition overlaps)
SCENE_WINDOWS = {
    "s01": (0, 350), "s02": (351, 476), "s03": (477, 528), "s04": (513, 562),
    "s05": (563, 606), "s06": (594, 749), "s07": (750, 786), "s08": (779, 916),
    "s09": (896, 1003), "s10": (1004, 1144), "s11": (1136, 1325),
    "s12": (1326, 1557), "s13": (1558, 1769), "s14": (1770, 1806),
}


def _load(name, idx):
    p = f"{OUT}/{name}/f{idx:05d}.png"
    return np.asarray(Image.open(p).convert("RGB"))


def _blur(img, r):
    if r <= 0.1:
        return img
    pil = Image.fromarray(img).filter(ImageFilter.GaussianBlur(r))
    return np.asarray(pil)


def _hstreak(img, amount):
    """horizontal motion blur"""
    if amount <= 0.5:
        return img
    k = int(amount) | 1
    pil = Image.fromarray(img)
    acc = np.asarray(pil, dtype=np.float32)
    w = acc.shape[1]
    out = np.zeros_like(acc)
    total = 0
    for off in range(-(k // 2), k // 2 + 1):
        sh = np.roll(acc, off, axis=1)
        if off < 0:
            sh[:, :abs(off)] = 0
        elif off > 0:
            sh[:, w - off:] = 0
        out += sh
        total += 1
    return np.clip(out / total, 0, 255).astype(np.uint8)


def _peel(warp, base, prog):
    """page peel: base revealed from bottom-left corner as warp peels away"""
    h, w = warp.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w]
    # diagonal coordinate: corner (0, h) peels toward (w, 0)
    d = (xx / w) + ((h - 1 - yy) / h)      # 0 at bottom-left, 2 at top-right
    edge = prog * 2.15
    peeled = d < edge
    out = warp.copy()
    out[peeled] = base[peeled]
    # curl highlight along the peel edge
    band = np.abs(d - edge) < 0.035
    out[band] = np.clip(out[band].astype(int) + 70, 0, 255).astype(np.uint8)
    band2 = (d >= edge) & (d < edge + 0.03)
    out[band2] = np.clip(out[band2].astype(int) - 40, 0, 255).astype(np.uint8)
    return out


def hud_state(idx):
    """gameplay HUD state per frame"""
    st = dict(hotbar=False)
    if 1145 <= idx <= 1325:
        st["hotbar"] = True
        if 1255 <= idx < 1305:
            st["difficulty"] = "Easy"
        elif idx >= 1305:
            st["difficulty"] = "Hardcore"
        st["chat"] = ["[+] Conexion joined the game"] if idx < 1210 else []
    elif 1326 <= idx <= 1557:
        st["hotbar"] = True
        st["chat"] = ["[S] Go to your positions!"] if 1326 <= idx < 1400 else []
        if 1405 <= idx < 1435:
            st["countdown"] = "3"
        elif 1435 <= idx < 1465:
            st["countdown"] = "2"
        elif 1465 <= idx < 1495:
            st["countdown"] = "1"
        elif 1495 <= idx <= 1610:
            st["go"] = True
    elif 1558 <= idx <= 1769:
        st["hotbar"] = True
        if 1558 <= idx < 1640 or 1650 <= idx < 1720:
            st["chat"] = ["[S] 3", "[S] 2", "[S] 1",
                          "[S] The 3rd Annual Hunger Games have officially begun!",
                          "[S] PvP will be enabled in 60 seconds"]
        else:
            st["chat"] = []
    elif 1770 <= idx <= 1806:
        st["hotbar"] = False
        st["chest"] = True
    return st


def compose(idx):
    # returns RGB uint8 (1920,1080) BEFORE overlays
    if idx <= 512:
        if idx <= 350: return _load("s01", idx)
        if idx <= 476: return _load("s02", idx)
        return _load("s03", idx)
    if idx <= 528:
        a = _load("s03", idx)
        b = _load("s04", idx)
        t = (idx - 513) / 15.0
        return np.clip(a * (1 - t) + b * t, 0, 255).astype(np.uint8)
    if idx <= 562:
        return _load("s04", idx)
    if idx <= 593:
        return _load("s05", idx)
    if idx <= 606:
        a = _load("s05", idx)
        b = _load("s06", idx)
        t = (idx - 594) / 12.0
        # blur dissolve: blur peaks mid
        bl = math.sin(t * math.pi) * 9
        a2 = _blur(a, bl)
        b2 = _blur(b, bl)
        return np.clip(a2 * (1 - t) + b2 * t, 0, 255).astype(np.uint8)
    if idx <= 749:
        return _load("s06", idx)
    if idx <= 778:
        return _load("s07", idx)
    if idx <= 786:
        warp = _load("s07", idx)
        base = _load("s08", idx)
        t = (idx - 779) / 7.0
        return _peel(warp, base, t)
    if idx <= 895:
        return _load("s08", idx)
    if idx <= 916:
        a = _load("s08", idx)
        b = _load("s09", idx)
        t = (idx - 896) / 20.0
        bl = math.sin(t * math.pi) * 14
        return np.clip(_blur(a, bl) * (1 - t) + _blur(b, bl) * t, 0, 255).astype(np.uint8)
    if idx <= 1003:
        return _load("s09", idx)
    if idx <= 1135:
        return _load("s10", idx)
    if idx <= 1144:
        a = _load("s10", idx)
        b = _load("s11", idx)
        t = (idx - 1136) / 8.0
        st = math.sin(t * math.pi) * 46
        return np.clip(_hstreak(a, st) * (1 - t) + _hstreak(b, st) * t, 0, 255).astype(np.uint8)
    if idx <= 1325:
        return _load("s11", idx)
    if idx <= 1557:
        return _load("s12", idx)
    if idx <= 1769:
        return _load("s13", idx)
    return _load("s14", idx)


def _registry():
    import scenes, scenes2
    reg = dict(scenes2.SCENES)
    from scenes import scene01, frame01
    reg["s01"] = (scene01, frame01, 0, 350)
    return reg


def render_scene(name, workers=2):
    """render all frames of one scene"""
    reg = _registry()
    build, frame_fn, a, b = reg[name]
    os.makedirs(f"{OUT}/{name}", exist_ok=True)
    ctx = build()
    w = ctx[0]
    wpath = f"{OUT}/{name}/world.bin"
    w.write(wpath)
    frames = [frame_fn(i, ctx) for i in range(a, b + 1)]
    rc = render_frames(wpath, frames, f"{OUT}/{name}", workers=workers)
    return rc


def render_sample_frames(names=None):
    reg = _registry()
    samples = {"s01": 5, "s02": 400, "s03": 500, "s04": 540, "s05": 575, "s06": 660,
               "s07": 760, "s08": 840, "s09": 950, "s10": 1060, "s11": 1180,
               "s12": 1450, "s13": 1650, "s14": 1785}
    if names:
        samples = {k: v for k, v in samples.items() if k in names}
    for name, idx in samples.items():
        build, frame_fn, a, b = reg[name]
        os.makedirs(f"{OUT}/{name}", exist_ok=True)
        ctx = build()
        wpath = f"{OUT}/{name}/world.bin"
        ctx[0].write(wpath)
        fr = frame_fn(idx, ctx)
        rc = render_frames(wpath, [fr], f"{OUT}/{name}", workers=2)
        print("rendered", name, idx, "rc=", rc, flush=True)


def make_final(idxs, out_dir=FINAL):
    os.makedirs(out_dir, exist_ok=True)
    for i in idxs:
        img = compose(i)
        st = hud_state(i)
        img = OV.apply_overlays(img, i, st if (st.get("hotbar") or st.get("countdown")
                                               or st.get("go") or st.get("chest")
                                               or st.get("difficulty") or st.get("players_left")
                                               or st.get("sb")) else None)
        Image.fromarray(img).save(f"{out_dir}/f{i:05d}.png")
    print("wrote", len(idxs), "final frames")


def encode(pattern=f"{FINAL}/f%05d.png", out="benchmark_reconstructed.mp4",
           first=0, count=NFRAMES):
    import imageio_ffmpeg
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    cmd = [ff, "-y", "-framerate", "30", "-start_number", str(first),
           "-i", pattern, "-frames:v", str(count),
           "-c:v", "libx264", "-crf", "15", "-preset", "medium",
           "-pix_fmt", "yuv420p", "-movflags", "+faststart", out]
    r = subprocess.run(cmd, capture_output=True, text=True)
    print(r.returncode, r.stderr[-500:] if r.stderr else "")
    return r.returncode


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "sample"
    if cmd == "sample":
        names = sys.argv[2:] or None
        render_sample_frames(names)
    elif cmd == "scene":
        n = int(sys.argv[2])
        render_scene(sys.argv[3], workers=n)
    elif cmd == "final":
        if len(sys.argv) > 3:
            a, b = int(sys.argv[2]), int(sys.argv[3])
            make_final(range(a, b + 1))
        else:
            make_final(range(NFRAMES))
    elif cmd == "encode":
        encode()
