"""Base class for a shot (a continuous camera take)."""
import numpy as np
from .character import EntityBank, Boxes, player_boxes
from .world import World, render_view
from . import post as P


class ShotBase:
    start = 0          # first frame (inclusive)
    end = 0            # last frame (exclusive)
    render_w = 960
    render_h = 540

    def __init__(self):
        self.bank = EntityBank()
        self.world = None
        self.env = None
        self._arrays = None

    # to implement
    def build(self):
        raise NotImplementedError

    def entities(self, t, fi):
        return Boxes()

    def camera(self, t, fi):
        raise NotImplementedError

    def postfx(self, img, dep, t, fi):
        return img

    # framework
    def prepare(self):
        self.build()
        KIND, FACETEX, TEX, TINT = self.world.lib.arrays()
        self._arrays = (self.world.W, KIND, FACETEX, TEX, TINT)
        self.env['etex'] = self.bank.arrays()

    def render_frame(self, fi):
        """Returns uint8 RGB image (1920x1080) of the 3D layer."""
        t = (fi - self.start) / 30.0
        pos, tgt, fov, *rest = self.camera(t, fi)
        roll = rest[0] if rest else 0.0
        ents = self.entities(t, fi)
        img, dep = render_view(self._arrays, ents, pos, tgt, fov, self.render_w, self.render_h, self.env, roll=roll)
        img = self.postfx(img, dep, t, fi)
        if img.dtype != np.uint8:
            img = P.to_u8(img)
        if img.shape[1] != 1920:
            img = P.upscale(img)
        return img


def screen_to_ground(pos, tgt, fov_deg, sx, sy, ground_y, aspect=16 / 9, roll=0.0):
    """World point on plane y=ground_y seen at normalised screen coords (sx, sy) (0..1, top-left origin)."""
    import math
    from .raytracer import look_basis
    b = look_basis(pos, tgt, roll=roll)
    tf = math.tan(math.radians(fov_deg) / 2)
    x = (sx * 2 - 1) * tf * aspect
    y = (1 - sy * 2) * tf
    d = b[0] * x + b[1] * y + b[2]
    pos = np.asarray(pos, float)
    if abs(d[1]) < 1e-6:
        d[1] = -1e-6
    t = (ground_y - pos[1]) / d[1]
    if t < 0:
        t = 200.0
    return pos + d * t


def screen_dir_yaw(pos, tgt, fov_deg, sx, aspect=16 / 9):
    """Yaw (model faces +z rotated by yaw) that makes a character face the camera at screen x."""
    import math
    from .raytracer import look_basis
    b = look_basis(pos, tgt)
    tf = math.tan(math.radians(fov_deg) / 2)
    d = b[0] * (sx * 2 - 1) * tf * aspect + b[2]
    # facing back towards camera -> direction -d
    return math.atan2(-d[0], -d[2])
