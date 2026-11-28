#!/usr/bin/env python3
"""Post-processing: sky repaint, DOF, bloom, grade, glare, grain."""
import numpy as np
from scipy.ndimage import gaussian_filter
import vox

def camera_matrix(cam, w, h):
    """Return function world->screen (px,py[,visible]). Mirrors C renderer math."""
    import math
    px, py, pz, tx, ty, tz, fov_deg, roll = cam
    fx, fy, fz = tx-px, ty-py, tz-pz
    fl = np.linalg.norm([fx, fy, fz]); fx, fy, fz = fx/fl, fy/fl, fz/fl
    rx, ry, rz = fy*0 - fz*1, fz*0 - fx*0, fx*1 - fy*0
    rl = np.linalg.norm([rx, ry, rz]); rx, ry, rz = rx/rl, ry/rl, rz/rl
    ux, uy, uz = ry*fz - rz*fy, rz*fx - rx*fz, rx*fy - ry*fx
    if roll:
        c, s = math.cos(roll), math.sin(roll)
        rx, ry, rz, ux, uy, uz = rx*c+ux*s, ry*c+uy*s, rz*c+uz*s, ux*c-rx*s, uy*c-ry*s, uz*c-rz*s
    tanHalf = math.tan(math.radians(fov_deg)*0.5)
    aspect = w/h
    def project(p):
        vx = rx*(p[0]-px) + ry*(p[1]-py) + rz*(p[2]-pz)
        vy = ux*(p[0]-px) + uy*(p[1]-py) + uz*(p[2]-pz)
        vz = fx*(p[0]-px) + fy*(p[1]-py) + fz*(p[2]-pz)
        if vz <= 0.05: return None
        sx = (vx/vz)/(tanHalf*aspect)*0.5*w + w*0.5
        sy = -(vy/vz)/tanHalf*0.5*h + h*0.5
        return (sx, sy, vz)
    return project

def paint_sky(h, w, style, seed=0, t=0.0):
    """Return sky RGB float array (h,w,3)."""
    rng = np.random.default_rng(seed)
    ygrid = np.linspace(0, 1, h)[:, None]
    xgrid = np.linspace(0, 1, w)[None, :]
    if style == 'rtx':
        # deep teal-blue top -> warm pale horizon (sunset-ish, like reference)
        top = np.array([0.15, 0.44, 0.62])
        mid = np.array([0.34, 0.65, 0.76])
        bot = np.array([0.93, 0.88, 0.72])
        img = np.empty((h, w, 3))
        for i in range(3):
            a = np.where(ygrid < 0.55,
                         top[i] + (mid[i]-top[i])*(ygrid/0.55),
                         mid[i] + (bot[i]-mid[i])*((ygrid-0.55)/0.45))
            img[:,:,i] = a
        img = np.broadcast_to(img, (h, w, 3)).copy()
        # flat-bottomed voxel clouds
        for attempt in range(14):
            cx = rng.uniform(0.02, 0.98)*w
            cy = rng.uniform(0.04, 0.34)*h
            cw = rng.uniform(0.06, 0.22)*w
            ch = rng.uniform(0.012, 0.05)*h
            # blockiness: draw rows of rects
            rows = max(1, int(ch//6))
            for r in range(rows):
                rw = cw*(1 - 0.35*abs(r-rows/2)/(rows/2+0.5)*rng.uniform(0.6,1.2))
                ry = cy + r*6
                x0 = int(cx - rw/2 + rng.uniform(-8,8)); x1 = int(cx + rw/2)
                img[int(ry):int(ry)+6, max(0,x0):min(w,x1)] = (0.97, 0.97, 0.96)
        img = gaussian_filter(img, sigma=(6.0, 6.0, 0))
        return np.clip(img, 0, 1)
    else:  # vanilla
        top = np.array([0.42, 0.66, 0.94])
        bot = np.array([0.72, 0.83, 0.98])
        img = np.empty((h, w, 3))
        for i in range(3):
            img[:,:,i] = top[i] + (bot[i]-top[i])*ygrid
        img = np.broadcast_to(img, (h, w, 3)).copy()
        # rectangular white clouds with alpha variation
        for attempt in range(9):
            cx = rng.uniform(0.0, 1.0)*w
            cy = rng.uniform(0.02, 0.28)*h
            cw = rng.uniform(0.05, 0.16)*w
            ch = rng.uniform(0.015, 0.035)*h
            # cross/plus shape typical of MC clouds
            img[int(cy):int(cy+ch*0.5), int(cx):int(cx+cw)] = (1,1,1)
            img[int(cy+ch*0.25):int(cy+ch), int(cx+cw*0.2):int(cx+cw*0.8)] = (1,1,1)
        img = np.clip(img, 0, 1)
        img = gaussian_filter(img, sigma=(1.0, 1.0, 0))
        return img

def sun_glare(img, sun_xy, strength=0.85):
    h, w = img.shape[:2]
    sx, sy = sun_xy
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    d = np.sqrt((x-sx)**2 + (y-sy)**2)
    glow = np.exp(-d/ (w*0.055)) * strength
    streak = np.exp(-np.abs(y-sy)/(h*0.012)) * np.exp(-np.abs(x-sx)/(w*0.5)) * 0.45
    img = img + (glow[:,:,None]*np.array([1.0,0.93,0.78]) + streak[:,:,None]*np.array([1.0,0.97,0.85]))
    return np.clip(img, 0, 1)

def dof(img, depth, focal_world, cam, style):
    if style != 'rtx':
        return img
    z_world = depth * 4000.0
    far = np.clip((z_world - 7.0) / 30.0, 0, 1) ** 1.4
    blur = np.stack([gaussian_filter(img[:,:,i], 4.2) for i in range(3)], axis=2)
    a = far[:,:,None]*0.9
    return img*(1-a) + blur*a

def post_frame(raw_path, depth_path, w, h, style='rtx', cam=None, sun_world=None, seed=0):
    img = vox.load_raw(raw_path, w, h)
    depth = np.fromfile(depth_path, dtype=np.uint16).reshape(h, w).astype(np.float32)/65535.0
    sky = paint_sky(h, w, style, seed=seed)
    sky_mask = depth >= 0.999
    img[sky_mask] = sky[sky_mask]
    if style == 'rtx':
        img = dof(img, depth, None, cam, style)
        if sun_world is not None:
            proj = camera_matrix(cam, w, h)
            sp = proj(sun_world)
            if sp is not None:
                img = sun_glare(img, (sp[0], sp[1]), 0.7)
        img = vox.bloom(img, thresh=0.62, radius=16, strength=0.55)
        img = vox.grade(img, sat=1.18, con=1.08, lift=0.025, gamma=1.04)
        img = vox.vignette(img, 0.28)
        img = vox.grain(img, 0.014, seed)
    else:
        img = vox.grade(img, sat=1.08, con=1.06)
        img = vox.grain(img, 0.008, seed)
    return np.clip(img, 0, 1)
