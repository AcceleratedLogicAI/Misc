"""worldio.py - world.bin writer + frame packet writer for voxrender"""
import struct
import numpy as np


class World:
    def __init__(self, w, h, d):
        self.W, self.H, self.D = w, h, d
        self.blocks = np.zeros((d, h, w), dtype=np.uint8)  # index [z,y,x] -> (y*D+z)*W+x
        self.types = []       # list of dict(flags, top, side, bottom) each (16,16,3) uint8
        self.skins = []       # list of (64,64,4) uint8
        self.items = []       # list of (16,16,4) uint8
        self.cloud = None     # (h,w) uint8

    def add_type(self, top, side=None, bottom=None, flags=0):
        side = top if side is None else side
        bottom = side if bottom is None else bottom
        self.types.append(dict(flags=flags,
                               top=np.asarray(top, np.uint8),
                               side=np.asarray(side, np.uint8),
                               bottom=np.asarray(bottom, np.uint8)))
        return len(self.types)  # id = index+1

    def add_skin(self, skin):
        self.skins.append(np.asarray(skin, np.uint8))
        return len(self.skins) - 1

    def add_item(self, item):
        self.items.append(np.asarray(item, np.uint8))
        return len(self.items) - 1

    def set_cloud(self, arr):
        self.cloud = np.asarray(arr, np.uint8)

    def fill(self, x0, y0, z0, x1, y1, z1, bid):
        x0, x1 = min(x0, x1), max(x0, x1)
        y0, y1 = min(y0, y1), max(y0, y1)
        z0, z1 = min(z0, z1), max(z0, z1)
        x0 = max(x0, 0); y0 = max(y0, 0); z0 = max(z0, 0)
        x1 = min(x1, self.W - 1); y1 = min(y1, self.H - 1); z1 = min(z1, self.D - 1)
        if x1 < x0 or y1 < y0 or z1 < z0:
            return
        self.blocks[z0:z1 + 1, y0:y1 + 1, x0:x1 + 1] = bid

    def box(self, x, y, z, sx, sy, sz, bid):
        """place solid box with min corner (x,y,z), size (sx,sy,sz)"""
        self.fill(x, y, z, x + sx - 1, y + sy - 1, z + sz - 1, bid)

    def write(self, path):
        with open(path, "wb") as f:
            f.write(b"VWLD")
            f.write(struct.pack("<i", 1))
            f.write(struct.pack("<iii", self.W, self.H, self.D))
            f.write(struct.pack("<i", len(self.types)))
            f.write(np.ascontiguousarray(self.blocks.transpose(1, 0, 2)).tobytes())  # [z,y,x] -> write as [y,z,x] to match C (y*D+z)*W+x
            flags = bytes(t["flags"] for t in self.types)
            f.write(flags)
            for t in self.types:
                for k in ("top", "side", "bottom"):
                    arr = t[k]
                    assert arr.shape == (16, 16, 3), arr.shape
                    f.write(np.ascontiguousarray(arr).tobytes())
            f.write(struct.pack("<i", len(self.skins)))
            for s in self.skins:
                assert s.shape == (64, 64, 4)
                f.write(np.ascontiguousarray(s).tobytes())
            f.write(struct.pack("<i", len(self.items)))
            for it in self.items:
                assert it.shape == (16, 16, 4)
                f.write(np.ascontiguousarray(it).tobytes())
            if self.cloud is not None:
                ch, cw = self.cloud.shape
                f.write(struct.pack("<ii", cw, ch))
                f.write(np.ascontiguousarray(self.cloud).tobytes())
            else:
                f.write(struct.pack("<ii", 0, 0))


class Frame:
    def __init__(self, path, w=1920, h=1080):
        self.path = path
        self.w, self.h = w, h
        self.cams = []          # list of (x,y,z,yaw_deg,pitch_deg,fov_deg)
        self.sun = (0.4, 0.8, 0.3, 1.0, 0.97, 0.92, 1.0)
        self.sky = (0.3, 0.6, 0.85, 0.7, 0.85, 0.95, 0.5, 0.55, 0.6)
        self.fog = (0.75, 0.87, 0.95, 0.0)
        self.shade = (1.0, 0.55, 0.72, 0.86)
        self.hemi = 1.0
        self.cloud = (100.0, 0.01, 0.0, 0.0, 1.0, 1.0, 1.0, 0.0)
        self.dof = (0.0, 0.0, 0.0)
        self.shadow = (0, 1, 1, 0.0, 1.0)
        self.flags = (1, 1)     # linear, aa
        self.boxes = []         # dicts
        self.quads = []
        self.sprites = []

    def add_cam(self, x, y, z, yaw, pitch, fov):
        self.cams.append((x, y, z, yaw, pitch, fov))

    def write(self, f):
        def w(s):
            f.write(s.encode() if isinstance(s, str) else s)
        w(b"FRAME\n")
        w(f"PATH {self.path}\n")
        w(f"SIZE {self.w} {self.h}\n")
        w(f"SUB {max(1, len(self.cams))}\n")
        for i, c in enumerate(self.cams):
            w(f"CAM {i} {c[0]:.4f} {c[1]:.4f} {c[2]:.4f} {c[3]:.4f} {c[4]:.4f} {c[5]:.4f}\n")
        s = self.sun
        w(f"SUN {s[0]:.4f} {s[1]:.4f} {s[2]:.4f} {s[3]:.4f} {s[4]:.4f} {s[5]:.4f} {s[6]:.4f}\n")
        k = self.sky
        w("SKY " + " ".join(f"{v:.4f}" for v in k) + "\n")
        g = self.fog
        w(f"FOG {g[0]:.4f} {g[1]:.4f} {g[2]:.4f} {g[3]:.5f}\n")
        w("SHADE " + " ".join(f"{v:.4f}" for v in self.shade) + "\n")
        w(f"HEMI {self.hemi:.4f}\n")
        c = self.cloud
        w("CLOUD " + " ".join(f"{v:.4f}" for v in c) + "\n")
        w("DOF " + " ".join(f"{v:.4f}" for v in self.dof) + "\n")
        w(f"SHADOW {self.shadow[0]} {self.shadow[1]} {self.shadow[2]} {self.shadow[3]:.4f} {self.shadow[4]:.4f}\n")
        w(f"FLAGS {self.flags[0]} {self.flags[1]}\n")
        w(f"BOX {len(self.boxes)}\n")
        for b in self.boxes:
            p = b["pivot"]; lc = b["lc"]; hf = b["half"]
            fl = b.get("flat", (1, 1, 1))
            w(f"{p[0]:.4f} {p[1]:.4f} {p[2]:.4f} {b.get('yaw',0):.3f} {b.get('pitch',0):.3f} "
              f"{lc[0]:.4f} {lc[1]:.4f} {lc[2]:.4f} {hf[0]:.4f} {hf[1]:.4f} {hf[2]:.4f} "
              f"{b.get('skin',-1)} {fl[0]:.4f} {fl[1]:.4f} {fl[2]:.4f}\n")
            uv = b.get("uv", [(0, 0, 0, 0)] * 6)
            w(" ".join(f"{a} {bb} {c2} {d2}" for a, bb, c2, d2 in uv) + "\n")
        w(f"QUAD {len(self.quads)}\n")
        for q in self.quads:
            w(f"{q['c'][0]:.4f} {q['c'][1]:.4f} {q['c'][2]:.4f} "
              f"{q['u'][0]:.4f} {q['u'][1]:.4f} {q['u'][2]:.4f} "
              f"{q['v'][0]:.4f} {q['v'][1]:.4f} {q['v'][2]:.4f} "
              f"{q.get('item',0)} {q.get('additive',0)} "
              f"{q.get('tint',(1,1,1))[0]:.3f} {q.get('tint',(1,1,1))[1]:.3f} {q.get('tint',(1,1,1))[2]:.3f}\n")
        w(f"SPRITE {len(self.sprites)}\n")
        for s in self.sprites:
            w(f"{s['c'][0]:.4f} {s['c'][1]:.4f} {s['c'][2]:.4f} {s['hw']:.4f} {s['hh']:.4f} "
              f"{s.get('item',0)} {s.get('additive',0)} "
              f"{s.get('tint',(1,1,1))[0]:.3f} {s.get('tint',(1,1,1))[1]:.3f} {s.get('tint',(1,1,1))[2]:.3f}\n")
        w("END\n")


def render_frames(world_path, frames, out_dir, workers=2, engine="recon/engine/voxrender"):
    """Render a list of Frame objects using the C engine (batched per worker)."""
    import subprocess, os, math, tempfile
    os.makedirs(out_dir, exist_ok=True)
    if not frames:
        return
    n = len(frames)
    chunks = [[] for _ in range(min(workers, n))]
    for i, fr in enumerate(frames):
        chunks[i % len(chunks)].append(fr)
    procs = []
    tmps = []
    for ch in chunks:
        if not ch:
            continue
        tf = tempfile.NamedTemporaryFile("wb", suffix=".txt", delete=False, dir=out_dir)
        for fr in ch:
            fr.write(tf)
        tf.close()
        tmps.append(tf.name)
        p = subprocess.Popen([engine, world_path],
                             stdin=open(tf.name, "rb"),
                             stdout=subprocess.DEVNULL,
                             stderr=subprocess.DEVNULL)
        procs.append(p)
    rc = 0
    for p in procs:
        rc = max(rc, p.wait())
    return rc
