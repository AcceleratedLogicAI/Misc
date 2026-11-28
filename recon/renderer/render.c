/*
 * recon/renderer/render.c
 * Independent software rasterizer for the benchmark reconstruction.
 *
 * Reads a binary scene description (produced by recon/scene.py) plus a raw RGBA
 * texture atlas, rasterizes textured convex quads with a z-buffer,
 * perspective-correct texture mapping, alpha testing, alpha blending, per-pixel
 * distance fog and a gradient sky, and streams raw RGB24 frames to stdout.
 *
 * Nothing here consumes pixels from the reference video; the atlas is drawn
 * procedurally by recon/atlas.py.
 *
 * Scene layout (little endian):
 *   char   magic[4]   "SCN2"
 *   int32  width, height, nframes, super
 *   then per frame:
 *     int32  nquads
 *     float  cam[8]   : px,py,pz, yawDeg, pitchDeg, rollDeg, fovDeg, znear
 *     float  fog[5]   : r,g,b, start, end
 *     float  sky[6]   : topR,topG,topB, botR,botG,botB
 *     float  exposure
 *     Quad   quads[nquads]   (88 bytes each, packed)
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <stdint.h>

typedef struct __attribute__((packed)) {
    float v[4][3];
    float uv[4][2];
    uint8_t shade[3];
    uint8_t flags;
    uint8_t alpha;
    uint8_t pad[3];
} Quad;

enum { F_ALPHATEST = 1, F_BLEND = 2, F_EMISSIVE = 4, F_TWOSIDED = 8, F_ADD = 16 };

static int W, H, S, SW, SH;
static uint8_t *fb;      /* SW*SH*3 */
static float *zbuf;      /* SW*SH */
static uint8_t *atlas;   /* AW*AH*4 */
static int AW, AH;

static inline void sample_tex(double u, double v, uint8_t out[4]) {
    int x = (int)u, y = (int)v;
    if (x < 0) x = 0; if (y < 0) y = 0;
    if (x >= AW) x = AW - 1; if (y >= AH) y = AH - 1;
    const uint8_t *p = atlas + ((size_t)y * AW + x) * 4;
    out[0] = p[0]; out[1] = p[1]; out[2] = p[2]; out[3] = p[3];
}

/* ---------- camera ---------- */
typedef struct {
    double px, py, pz;
    double fwd[3], right[3], up[3];
    double focal, cx, cy, znear;
} Cam;

static void cam_build(Cam *c, const float *f) {
    double yaw = f[3] * M_PI / 180.0, pitch = f[4] * M_PI / 180.0, roll = f[5] * M_PI / 180.0;
    double fov = f[6] * M_PI / 180.0;
    c->px = f[0]; c->py = f[1]; c->pz = f[2];
    c->znear = f[7] > 1e-4 ? f[7] : 0.05;
    double cy = cos(yaw), sy = sin(yaw), cp = cos(pitch), sp = sin(pitch);
    /* yaw measured so that 0 looks down -Z, increasing yaw turns left */
    double fwd0[3] = { -sy * cp, sp, -cy * cp };
    double right0[3] = { cy, 0, -sy };
    double up0[3] = { sy * sp, cp, cy * sp };
    double cr = cos(roll), sr = sin(roll);
    for (int i = 0; i < 3; i++) {
        c->fwd[i] = fwd0[i];
        c->right[i] = right0[i] * cr + up0[i] * sr;
        c->up[i] = -right0[i] * sr + up0[i] * cr;
    }
    c->focal = 0.5 * SW / tan(fov * 0.5);
    c->cx = 0.5 * SW; c->cy = 0.5 * SH;
}

/* ---------- clip + rasterize ---------- */
typedef struct { double x, y, invw, u, v; } Vtx;

static void raster_tri(const Vtx *a, const Vtx *b, const Vtx *c,
                       const Quad *q, int blend_mode) {
    double minxf = fmin(a->x, fmin(b->x, c->x));
    double maxxf = fmax(a->x, fmax(b->x, c->x));
    double minyf = fmin(a->y, fmin(b->y, c->y));
    double maxyf = fmax(a->y, fmax(b->y, c->y));
    if (maxxf < 0 || maxyf < 0 || minxf > SW - 1 || minyf > SH - 1) return;
    int x0 = (int)floor(minxf), x1 = (int)ceil(maxxf);
    int y0 = (int)floor(minyf), y1 = (int)ceil(maxyf);
    if (x0 < 0) x0 = 0; if (y0 < 0) y0 = 0;
    if (x1 > SW - 1) x1 = SW - 1; if (y1 > SH - 1) y1 = SH - 1;
    if (x1 < x0 || y1 < y0) return;

    double area = (b->x - a->x) * (c->y - a->y) - (c->x - a->x) * (b->y - a->y);
    if (fabs(area) < 1e-12) return;
    double inv_area = 1.0 / area;
    int backface = area < 0;

    uint8_t sr = q->shade[0], sg = q->shade[1], sb = q->shade[2];
    int flags = q->flags;
    int alphatest = flags & F_ALPHATEST;
    int emissive = flags & F_EMISSIVE;
    int qalpha = q->alpha;

    for (int y = y0; y <= y1; y++) {
        double py = y + 0.5;
        for (int x = x0; x <= x1; x++) {
            double px = x + 0.5;
            double w0 = ((b->x - px) * (c->y - py) - (c->x - px) * (b->y - py)) * inv_area;
            double w1 = ((c->x - px) * (a->y - py) - (a->x - px) * (c->y - py)) * inv_area;
            double w2 = 1.0 - w0 - w1;
            if (w0 < 0 || w1 < 0 || w2 < 0) continue;
            double invw = w0 * a->invw + w1 * b->invw + w2 * c->invw;
            if (invw <= 0) continue;
            size_t idx = (size_t)y * SW + x;
            if (invw <= zbuf[idx]) continue;
            double u = (w0 * a->u + w1 * b->u + w2 * c->u) / invw;
            double v = (w0 * a->v + w1 * b->v + w2 * c->v) / invw;
            uint8_t tex[4];
            sample_tex(u, v, tex);
            if (alphatest && tex[3] < 128) continue;
            double tr = tex[0] * sr / 255.0;
            double tg = tex[1] * sg / 255.0;
            double tb = tex[2] * sb / 255.0;
            uint8_t *dst = fb + idx * 3;
            double al = 1.0;
            if (flags & F_BLEND) al = (qalpha / 255.0) * (tex[3] / 255.0);
            if (al < 0.004) continue;
            if (blend_mode == 1) { /* additive */
                dst[0] = (uint8_t)fmin(255.0, dst[0] + tr * al);
                dst[1] = (uint8_t)fmin(255.0, dst[1] + tg * al);
                dst[2] = (uint8_t)fmin(255.0, dst[2] + tb * al);
            } else if (flags & F_BLEND) {
                dst[0] = (uint8_t)(tr * al + dst[0] * (1 - al));
                dst[1] = (uint8_t)(tg * al + dst[1] * (1 - al));
                dst[2] = (uint8_t)(tb * al + dst[2] * (1 - al));
            } else {
                dst[0] = (uint8_t)tr; dst[1] = (uint8_t)tg; dst[2] = (uint8_t)tb;
            }
            zbuf[idx] = (float)invw;
        }
    }
    (void)backface;
}

/* Sutherland-Hodgman against near plane in camera space then project */
static void draw_quad(const Quad *q, const Cam *cam) {
    double cv[4][3];
    for (int i = 0; i < 4; i++) {
        double dx = q->v[i][0] - cam->px, dy = q->v[i][1] - cam->py, dz = q->v[i][2] - cam->pz;
        cv[i][0] = dx * cam->right[0] + dy * cam->right[1] + dz * cam->right[2];
        cv[i][1] = dx * cam->up[0] + dy * cam->up[1] + dz * cam->up[2];
        cv[i][2] = dx * cam->fwd[0] + dy * cam->fwd[1] + dz * cam->fwd[2];
    }
    double poly[8][3];
    double polyuv[8][2];
    int n = 0;
    for (int i = 0; i < 4; i++) {
        int j = (i + 1) & 3;
        double zi = cv[i][2], zj = cv[j][2];
        int ini = zi >= cam->znear, inj = zj >= cam->znear;
        if (ini) {
            poly[n][0] = cv[i][0]; poly[n][1] = cv[i][1]; poly[n][2] = cv[i][2];
            polyuv[n][0] = q->uv[i][0]; polyuv[n][1] = q->uv[i][1];
            n++;
        }
        if (ini != inj) {
            double t = (cam->znear - zi) / (zj - zi);
            poly[n][0] = cv[i][0] + (cv[j][0] - cv[i][0]) * t;
            poly[n][1] = cv[i][1] + (cv[j][1] - cv[i][1]) * t;
            poly[n][2] = cam->znear;
            polyuv[n][0] = q->uv[i][0] + (q->uv[j][0] - q->uv[i][0]) * t;
            polyuv[n][1] = q->uv[i][1] + (q->uv[j][1] - q->uv[i][1]) * t;
            n++;
        }
    }
    if (n < 3) return;

    Vtx vtx[8];
    for (int i = 0; i < n; i++) {
        double iz = 1.0 / poly[i][2];
        vtx[i].x = cam->cx + cam->focal * poly[i][0] * iz;
        vtx[i].y = cam->cy - cam->focal * poly[i][1] * iz;
        vtx[i].invw = iz;
        vtx[i].u = polyuv[i][0] * iz;
        vtx[i].v = polyuv[i][1] * iz;
    }
    for (int i = 1; i + 1 < n; i++)
        raster_tri(&vtx[0], &vtx[i], &vtx[i + 1], q, (q->flags & F_ADD) ? 1 : 0);
}

/* ---------- main ---------- */
static void read_exact(void *buf, size_t sz, FILE *f, const char *what) {
    if (fread(buf, 1, sz, f) != sz) {
        fprintf(stderr, "short read on %s\n", what);
        exit(3);
    }
}

int main(int argc, char **argv) {
    if (argc < 4) {
        fprintf(stderr, "usage: %s scene.bin atlas.raw S  [start end]\n", argv[0]);
        return 2;
    }
    const char *scenepath = argv[1], *atlaspath = argv[2];
    S = atoi(argv[3]);
    int startf = argc > 4 ? atoi(argv[4]) : 0;
    int endf = argc > 5 ? atoi(argv[5]) : -1;

    FILE *fa = fopen(atlaspath, "rb");
    if (!fa) { perror("atlas"); return 3; }
    int32_t aw, ah;
    read_exact(&aw, 4, fa, "atlas w"); read_exact(&ah, 4, fa, "atlas h");
    AW = aw; AH = ah;
    atlas = malloc((size_t)AW * AH * 4);
    read_exact(atlas, (size_t)AW * AH * 4, fa, "atlas data");
    fclose(fa);

    FILE *f = fopen(scenepath, "rb");
    if (!f) { perror("scene"); return 3; }
    char magic[4];
    read_exact(magic, 4, f, "magic");
    if (memcmp(magic, "SCN2", 4)) { fprintf(stderr, "bad magic\n"); return 3; }
    int32_t w, h, nframes, ssuper;
    read_exact(&w, 4, f, "w"); read_exact(&h, 4, f, "h");
    read_exact(&nframes, 4, f, "nframes"); read_exact(&ssuper, 4, f, "super");
    W = w; H = h;
    if (S < 1) S = 1;
    SW = W * S; SH = H * S;
    fb = malloc((size_t)SW * SH * 3);
    zbuf = malloc((size_t)SW * SH * sizeof(float));
    if (endf < 0 || endf > nframes) endf = nframes;

    int maxquad = 0;
    Quad *quads = NULL;
    uint8_t *row = malloc((size_t)W * 3);

    for (int fi = 0; fi < nframes; fi++) {
        int32_t nq;
        read_exact(&nq, 4, f, "nq");
        float camf[8], fog[5], sky[6], exposure;
        read_exact(camf, 32, f, "cam");
        read_exact(fog, 20, f, "fog");
        read_exact(sky, 24, f, "sky");
        read_exact(&exposure, 4, f, "exposure");
        if (nq > maxquad) { maxquad = nq; quads = realloc(quads, (size_t)maxquad * sizeof(Quad)); }
        read_exact(quads, (size_t)nq * sizeof(Quad), f, "quads");
        if (fi < startf) continue;
        if (fi >= endf) break;

        /* clear */
        for (size_t i = 0; i < (size_t)SW * SH; i++) zbuf[i] = 0.0f;
        /* sky gradient */
        for (int y = 0; y < SH; y++) {
            double t = (double)y / (SH - 1);
            double r = sky[0] + (sky[3] - sky[0]) * t;
            double g = sky[1] + (sky[4] - sky[1]) * t;
            double b = sky[2] + (sky[5] - sky[2]) * t;
            uint8_t *rowp = fb + (size_t)y * SW * 3;
            for (int x = 0; x < SW; x++) {
                rowp[x * 3 + 0] = (uint8_t)(r * 255);
                rowp[x * 3 + 1] = (uint8_t)(g * 255);
                rowp[x * 3 + 2] = (uint8_t)(b * 255);
            }
        }
        Cam cam; cam_build(&cam, camf);
        for (int i = 0; i < nq; i++) draw_quad(&quads[i], &cam);

        /* fog pass (per pixel by depth) + exposure + downsample */
        double fs = fog[3], fe = fog[4], fr = fog[0], fgc = fog[1], fbb = fog[2];
        for (int y = 0; y < SH; y++) {
            for (int x = 0; x < SW; x++) {
                size_t idx = (size_t)y * SW + x;
                float iz = zbuf[idx];
                if (iz <= 0) continue;
                double z = 1.0 / iz;
                if (fe > fs && z > fs) {
                    double t = (z - fs) / (fe - fs);
                    if (t > 1) t = 1;
                    t = t * t * (3 - 2 * t);
                    uint8_t *p = fb + idx * 3;
                    p[0] = (uint8_t)(p[0] + (fr * 255 - p[0]) * t);
                    p[1] = (uint8_t)(p[1] + (fgc * 255 - p[1]) * t);
                    p[2] = (uint8_t)(p[2] + (fbb * 255 - p[2]) * t);
                }
            }
        }
        if (exposure != 1.0f) {
            for (size_t i = 0; i < (size_t)SW * SH * 3; i++) {
                double v = fb[i] * exposure;
                fb[i] = (uint8_t)(v > 255 ? 255 : v);
            }
        }
        /* downsample & emit */
        for (int y = 0; y < H; y++) {
            uint8_t *out = row;
            if (S == 1) {
                memcpy(out, fb + (size_t)y * SW * 3, (size_t)W * 3);
            } else {
                for (int x = 0; x < W; x++) {
                    int r = 0, g = 0, b = 0;
                    for (int sy = 0; sy < S; sy++)
                        for (int sx = 0; sx < S; sx++) {
                            uint8_t *p = fb + (((size_t)(y * S + sy)) * SW + (x * S + sx)) * 3;
                            r += p[0]; g += p[1]; b += p[2];
                        }
                    int n = S * S;
                    out[x * 3 + 0] = r / n; out[x * 3 + 1] = g / n; out[x * 3 + 2] = b / n;
                }
            }
            fwrite(out, 1, (size_t)W * 3, stdout);
        }
        fflush(stdout);
        if (fi % 60 == 0) fprintf(stderr, "frame %d/%d quads=%d\n", fi, nframes, nq);
    }
    return 0;
}
