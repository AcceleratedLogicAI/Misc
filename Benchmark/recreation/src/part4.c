/* ================================================================== */
/* label sprites                                                      */
/* ================================================================== */
#define MAXLAB 64
static unsigned char *labData[MAXLAB];
static int labW[MAXLAB], labH[MAXLAB], nlabels = 0;
static char labName[MAXLAB][32];

static void load_labels(const char *path){
    FILE *f = fopen(path, "rb");
    if (!f){ return; }
    char magic[4];
    if (fread(magic, 1, 4, f) != 4 || memcmp(magic, "LBL1", 4)){ fclose(f); return; }
    int n = 0;
    if (fread(&n, 4, 1, f) != 1){ fclose(f); return; }
    nlabels = 0;
    for (int i = 0; i < n && i < MAXLAB; i++){
        char nm[32];
        int w = 0, h = 0;
        if (fread(nm, 1, 32, f) != 32) break;
        if (fread(&w, 4, 1, f) != 1) break;
        if (fread(&h, 4, 1, f) != 1) break;
        memcpy(labName[i], nm, 32);
        labW[i] = w; labH[i] = h;
        labData[i] = malloc((size_t)w * h * 4);
        if (fread(labData[i], 1, (size_t)w * h * 4, f) != (size_t)w * h * 4) break;
        nlabels++;
    }
    fclose(f);
    fprintf(stderr, "labels: %d\n", nlabels);
}
static int find_label(const char *name){
    for (int i = 0; i < nlabels; i++) if (!strcmp(labName[i], name)) return i;
    return -1;
}
static void blit_label(int idx, float cx, float cy, float scale, float alpha){
    if (idx < 0 || idx >= nlabels || alpha <= 0.003f) return;
    int w = labW[idx], h = labH[idx];
    float dw = w * scale, dh = h * scale;
    if (dw < 2 || dh < 2) return;
    int x0 = (int)floorf(cx - dw * 0.5f), y0 = (int)floorf(cy - dh * 0.5f);
    int x1 = (int)ceilf(cx + dw * 0.5f), y1 = (int)ceilf(cy + dh * 0.5f);
    if (x1 < 0 || y1 < 0 || x0 >= FBW || y0 >= FBH) return;
    float stepx = (float)w / dw, stepy = (float)h / dh;
    for (int y = y0; y < y1; y++){
        if (y < 0 || y >= FBH) continue;
        int sy = (int)((y - y0) * stepy);
        if (sy < 0 || sy >= h) continue;
        for (int x = x0; x < x1; x++){
            if (x < 0 || x >= FBW) continue;
            int sx = (int)((x - x0) * stepx);
            if (sx < 0 || sx >= w) continue;
            const unsigned char *p = &labData[idx][(sy * w + sx) * 4];
            float a = p[3] * (1.0f / 255.0f) * alpha;
            if (a < 0.004f) continue;
            unsigned char *o = &cbuf[(y * FBW + x) * 3];
            o[0] = (unsigned char)(o[0] * (1 - a) + p[0] * a);
            o[1] = (unsigned char)(o[1] * (1 - a) + p[1] * a);
            o[2] = (unsigned char)(o[2] * (1 - a) + p[2] * a);
        }
    }
}
static int project_point(Vec3 p, float *sx, float *sy, float *zz){
    Vec3 d = vsub(p, curCam.pos);
    float z = vdot(d, camF);
    if (z < 0.12f) return 0;
    float x = vdot(d, camR) / z, y = vdot(d, camU) / z;
    *sx = (x / camTanX * 0.5f + 0.5f) * FBW;
    *sy = (0.5f - y / camTanY * 0.5f) * FBH;
    *zz = z;
    return 1;
}
static void draw_name_tag(Vec3 headPos, const char *name){
    int idx = find_label(name);
    if (idx < 0) return;
    float sx, sy, z;
    if (!project_point(headPos, &sx, &sy, &z)) return;
    float worldH = 0.17f;
    float pxH = worldH / (2.0f * camTanY * z) * FBH;
    float scale = pxH / (float)labH[idx];
    blit_label(idx, sx, sy - pxH * 0.9f, scale, 1.0f);
}
static void draw_world_text(Vec3 pos, const char *name, float worldH, float alpha){
    int idx = find_label(name);
    if (idx < 0) return;
    float sx, sy, z;
    if (!project_point(pos, &sx, &sy, &z)) return;
    float pxH = worldH / (2.0f * camTanY * z) * FBH;
    blit_label(idx, sx, sy, pxH / (float)labH[idx], alpha);
}
static void draw_screen_text(const char *name, float nx, float ny, float pxH, float alpha){
    int idx = find_label(name);
    if (idx < 0) return;
    blit_label(idx, nx * FBW, ny * FBH, pxH / (float)labH[idx], alpha);
}

/* ================================================================== */
/* first person arm                                                   */
/* ================================================================== */
static void emit_cube_cam(Vec3 c, Vec3 h, const int tex[6], Vec3 tintMul, float roll){
    Vec3 base[6][4] = {
        {{ h.x, -h.y,  h.z}, { h.x, -h.y, -h.z}, { h.x,  h.y, -h.z}, { h.x,  h.y,  h.z}},
        {{-h.x, -h.y, -h.z}, {-h.x, -h.y,  h.z}, {-h.x,  h.y,  h.z}, {-h.x,  h.y, -h.z}},
        {{-h.x,  h.y,  h.z}, { h.x,  h.y,  h.z}, { h.x,  h.y, -h.z}, {-h.x,  h.y, -h.z}},
        {{-h.x, -h.y, -h.z}, { h.x, -h.y, -h.z}, { h.x, -h.y,  h.z}, {-h.x, -h.y,  h.z}},
        {{-h.x, -h.y,  h.z}, { h.x, -h.y,  h.z}, { h.x,  h.y,  h.z}, {-h.x,  h.y,  h.z}},
        {{ h.x, -h.y, -h.z}, {-h.x, -h.y, -h.z}, {-h.x,  h.y, -h.z}, { h.x,  h.y, -h.z}}};
    Vec3 norms[6] = {{1,0,0},{-1,0,0},{0,1,0},{0,-1,0},{0,0,1},{0,0,-1}};
    float auv[4][2] = {{0, 1}, {1, 1}, {1, 0}, {0, 0}};
    float tuv[4][2] = {{0, 0}, {1, 0}, {1, 1}, {0, 1}};
    float cr = cosf(roll), sr = sinf(roll);
    for (int f = 0; f < 6; f++){
        Vec3 wp[4];
        for (int i = 0; i < 4; i++){
            Vec3 lp = v3(c.x + base[f][i].x, c.y + base[f][i].y, c.z + base[f][i].z);
            Vec3 rp = v3(lp.x * cr - lp.y * sr, lp.x * sr + lp.y * cr, lp.z);
            wp[i] = vadd(curCam.pos, vadd(vadd(vmul(camF, rp.z), vmul(camR, rp.x)), vmul(camU, rp.y)));
        }
        Vec3 n = norms[f];
        Vec3 rn = v3(n.x * cr - n.y * sr, n.x * sr + n.y * cr, n.z);
        Vec3 wn = vnorm(vadd(vadd(vmul(camF, rn.z), vmul(camR, rn.x)), vmul(camU, rn.y)));
        float ao[4] = {1, 1, 1, 1};
        emit_quad(wp, (f == 2 || f == 3) ? tuv : auv, tex[f], wn, ao, tintMul);
    }
}
static void draw_first_person_arm(float swing, float bob){
    int base = SKINBASE + 6 * 7;
    int texArm[6] = {base + SK_ARM, base + SK_ARM, base + SK_ARM, base + SK_ARM, base + SK_ARM, base + SK_ARM};
    int texHand[6] = {base + SK_LEG, base + SK_LEG, base + SK_LEG, base + SK_LEG, base + SK_LEG, base + SK_LEG};
    Vec3 tint = v3(1.02f, 1.02f, 1.05f);
    emit_cube_cam(v3(0.50f, -0.60f + bob, 0.92f), v3(0.105f, 0.40f, 0.105f), texArm, tint, swing);
    emit_cube_cam(v3(0.44f, -1.02f + bob, 1.02f), v3(0.11f, 0.10f, 0.14f), texHand, tint, swing);
}

/* ================================================================== */
/* actors + timeline                                                  */
/* ================================================================== */
static Actor actors[64];
static int nactors = 0;

static void add_actor(float x, float y, float z, float yaw, int skin, float phase, int pose, int item, int crown, int cape){
    if (nactors >= 64) return;
    Actor *a = &actors[nactors++];
    memset(a, 0, sizeof(*a));
    a->x = x; a->y = y; a->z = z; a->yaw = yaw; a->scale = 1.0f; a->skin = skin;
    a->phase = phase; a->pose = pose; a->item = item; a->crown = crown; a->cape = cape;
}
static float ease_io(float t){ return t * t * (3 - 2 * t); }
static float ease_out(float t){ return 1 - (1 - t) * (1 - t); }

static void lighting_day(void){
    sunDir = vnorm(v3(0.34f, 0.62f, 0.32f));
    sunColor = v3(1.00f, 0.95f, 0.84f);
    ambColor = v3(0.46f, 0.53f, 0.64f);
    fogColor = v3(0.72f, 0.82f, 0.93f);
    fogDensity = 0.0040f;
    skyTop = v3(0.32f, 0.55f, 0.88f);
    skyHorizon = v3(0.73f, 0.85f, 0.96f);
    exposure = 1.02f; satBoost = 1.16f; vignetteAmt = 0.28f; skyCloudAmt = 1.0f;
}
static void lighting_golden(void){
    sunDir = vnorm(v3(-0.42f, 0.42f, 0.44f));
    sunColor = v3(1.00f, 0.82f, 0.58f);
    ambColor = v3(0.40f, 0.46f, 0.58f);
    fogColor = v3(0.80f, 0.78f, 0.78f);
    fogDensity = 0.0045f;
    skyTop = v3(0.36f, 0.52f, 0.80f);
    skyHorizon = v3(0.86f, 0.83f, 0.80f);
    exposure = 1.05f; satBoost = 1.20f; vignetteAmt = 0.32f; skyCloudAmt = 1.0f;
}
static void lighting_dusk(void){
    sunDir = vnorm(v3(-0.55f, 0.22f, 0.30f));
    sunColor = v3(1.00f, 0.62f, 0.38f);
    ambColor = v3(0.30f, 0.36f, 0.52f);
    fogColor = v3(0.52f, 0.56f, 0.70f);
    fogDensity = 0.006f;
    skyTop = v3(0.20f, 0.28f, 0.52f);
    skyHorizon = v3(0.62f, 0.58f, 0.66f);
    exposure = 0.95f; satBoost = 1.15f; vignetteAmt = 0.38f; skyCloudAmt = 0.85f;
}
static void lighting_night(void){
    sunDir = vnorm(v3(-0.4f, 0.5f, 0.3f));
    sunColor = v3(0.55f, 0.62f, 0.85f);
    ambColor = v3(0.16f, 0.20f, 0.32f);
    fogColor = v3(0.20f, 0.24f, 0.36f);
    fogDensity = 0.008f;
    skyTop = v3(0.05f, 0.07f, 0.16f);
    skyHorizon = v3(0.16f, 0.20f, 0.32f);
    exposure = 0.9f; satBoost = 1.05f; vignetteAmt = 0.45f; skyCloudAmt = 0.4f;
}
static void lighting_map(void){
    sunDir = vnorm(v3(0.1f, 0.95f, 0.15f));
    sunColor = v3(1.0f, 0.98f, 0.92f);
    ambColor = v3(0.55f, 0.58f, 0.60f);
    fogColor = v3(0.70f, 0.78f, 0.88f);
    fogDensity = 0.0f;
    skyTop = v3(0.55f, 0.70f, 0.88f);
    skyHorizon = v3(0.75f, 0.82f, 0.90f);
    exposure = 1.0f; satBoost = 1.0f; vignetteAmt = 0.20f; skyCloudAmt = 0.0f;
}

/* ------------------------------------------------------------------ */
/* shot definitions: each returns camera. Actors are pushed into the   */
/* global actor list.                                                 */
/* ------------------------------------------------------------------ */
typedef struct { Camera cam; int showArm; float armSwing; } FrameSpec;

static Vec3 vlerp(Vec3 a, Vec3 b, float t){ return vadd(a, vmul(vsub(b, a), t)); }
static Camera cam_of(Vec3 p, Vec3 t, float fov){ Camera c; c.pos = p; c.target = t; c.fov = fov; c.roll = 0; return c; }

/* micro handheld shake */
static float shake(double t, int seed){
    return 0.0016f * (sinf((float)t * 2.7f + seed) + 0.6f * sinf((float)t * 5.3f + seed * 2.1f));
}

static FrameSpec shot_A(double t){
    /* plaza: six legendary players stand on the grass, camera pushes in */
    float p = (float)(t / 11.6);
    lighting_day();
    Camera c;
    Vec3 a = v3(69.0f, 36.9f, 93.6f), b = v3(70.6f, 36.4f, 96.6f);
    Vec3 ta = v3(70.0f, 36.35f, 103.0f), tb = v3(71.4f, 36.05f, 105.0f);
    c = cam_of(vlerp(a, b, ease_io(p)), vlerp(ta, tb, ease_io(p)), 60.0f - 4.0f * p);
    c.pos.x += shake(t, 1); c.pos.y += shake(t, 2);
    c.target.x += shake(t, 3) * 2;
    add_actor(63.0f, 34, 102.0f, 3.30f, 0, (float)t * 1.2f, 0, 0, 0, 0);
    add_actor(77.6f, 34, 101.0f, 2.95f, 1, (float)t * 1.0f + 1.0f, 0, 0, 0, 0);
    add_actor(55.0f, 34, 98.0f, 3.45f, 2, (float)t * 0.9f + 2.0f, 0, 1, 0, 0);
    add_actor(84.5f, 34, 99.0f, 3.05f, 3, (float)t * 1.1f + 3.0f, 0, 0, 0, 0);
    add_actor(68.6f, 34, 96.5f, 3.20f, 4, (float)t * 1.3f + 0.4f, 0, 1, 0, 0);
    add_actor(89.0f, 34, 103.0f, 3.60f, 5, (float)t * 0.8f, 0, 0, 1, 1);
    add_actor(60.5f, 34, 108.0f, 3.6f, 9, (float)t, 1, 0, 0, 0);
    add_actor(81.0f, 34, 109.0f, 3.9f, 10, (float)t + 2, 1, 0, 0, 0);
    FrameSpec fs = {c, 0, 0};
    return fs;
}

static FrameSpec shot_B(double t){
    /* forest path: hero sprints away up the path */
    float p = (float)(t / 4.4);
    lighting_day();
    Camera c = cam_of(v3(70.2f, 37.3f, 100.5f - 3.4f * ease_io(p)),
                      v3(70.0f, 36.9f, 92.0f - 3.0f * ease_io(p)), 58.0f);
    c.pos.x += shake(t, 5); c.pos.y += shake(t, 6);
    float walkZ = 92.0f - 6.5f * p;
    add_actor(70.0f, 34.5f, walkZ, 3.14159f, 6, (float)t * 7.0f, 1, 0, 0, 0);
    add_actor(74.6f, 34.5f, 88.0f, 2.2f, 8, (float)t * 0.9f, 0, 0, 0, 0);
    add_actor(65.0f, 34.5f, 86.5f, 4.0f, 11, (float)t * 1.1f, 0, 0, 0, 0);
    FrameSpec fs = {c, 0, 0};
    return fs;
}

static FrameSpec shot_C(double t){
    /* interior: a player at the window of a village house */
    lighting_golden();
    Camera c = cam_of(v3(50.8f, 38.3f, 108.2f), v3(50.6f, 37.7f, 104.4f), 68.0f);
    c.pos.y += shake(t, 7) * 0.6f;
    add_actor(51.4f, 36.0f, 105.6f, 0.9f, 1, (float)t * 1.1f, 0, 0, 0, 0);
    FrameSpec fs = {c, 0, 0};
    return fs;
}

static FrameSpec shot_D(double t){
    /* village house exterior, late golden light */
    lighting_golden();
    float p = (float)(t / 1.45);
    Camera c = cam_of(v3(69.0f - 1.0f * p, 38.4f, 96.0f), v3(52.0f, 38.8f, 105.0f), 56.0f);
    c.pos.y += shake(t, 8) * 0.7f;
    add_actor(59.0f, 34, 103.0f, 3.6f, 9, (float)t * 1.2f, 1, 0, 0, 0);
    add_actor(64.0f, 34, 106.0f, 3.2f, 12, (float)t, 0, 0, 0, 0);
    FrameSpec fs = {c, 0, 0};
    return fs;
}

static FrameSpec shot_E(double t){
    /* castle terrace: king vs purple villain */
    lighting_day();
    float p = (float)(t / 1.55);
    Camera c = cam_of(v3(63.5f + 0.9f * p, 44.7f, 67.0f - 0.7f * p),
                      v3(71.0f, 43.0f, 57.6f), 60.0f);
    c.pos.x += shake(t, 9); c.pos.y += shake(t, 10);
    float ph = (float)t * 8.0f;
    Actor *k = &actors[nactors];
    add_actor(68.0f, 42, 57.5f, 1.9f, 5, ph, 0, 3, 1, 1); k->lean = 0.15f;
    add_actor(73.4f, 42, 57.0f, -0.9f, 4, ph + 1.3f, 0, 3, 0, 0);
    add_actor(80.0f, 42, 59.0f, -1.6f, 6, (float)t * 1.4f, 1, 0, 0, 0);
    add_actor(56.0f, 42, 59.0f, 1.3f, 13, (float)t * 1.1f, 0, 0, 0, 0);
    FrameSpec fs = {c, 0, 0};
    return fs;
}

static FrameSpec shot_F(double t){
    /* the brawl continues, camera slides past */
    lighting_day();
    float p = (float)(t / 4.8);
    Camera c = cam_of(v3(66.6f + 1.4f * p, 44.2f, 63.6f - 0.6f * p),
                      v3(71.6f, 43.2f, 58.0f), 58.0f);
    c.pos.x += shake(t, 11); c.pos.y += shake(t, 12);
    float ph = (float)t * 7.5f;
    Actor *k = &actors[nactors];
    add_actor(69.0f, 42, 58.6f, 2.1f, 5, ph, 2, 1, 1, 1); k->lean = 0.2f;
    add_actor(72.8f, 42, 57.4f, -0.7f, 4, ph + 1.1f, 2, 1, 0, 0);
    add_actor(62.0f, 42, 60.5f, 1.2f, 1, (float)t * 5.0f, 1, 0, 0, 0);
    FrameSpec fs = {c, 0, 0};
    return fs;
}

static FrameSpec shot_G(double t){
    /* fast crane past the terrace balustrade */
    lighting_day();
    float p = (float)(t / 1.4);
    Camera c = cam_of(v3(48.0f + 44.0f * p, 43.4f, 60.5f), v3(60.0f + 20.0f * p, 46.0f, 36.0f), 62.0f);
    c.pos.y += sinf((float)t * 9.0f) * 0.03f;
    FrameSpec fs = {c, 0, 0};
    return fs;
}

static int mapMode = 0;
static FrameSpec shot_H(double t){
    /* the map: top-down over the whole arena */
    lighting_map();
    mapMode = 1;
    float p = (float)(t / 4.1);
    Camera c = cam_of(v3(72.0f, 150.0f + 6.0f * p, 74.0f), v3(72.0f, 0.0f, 74.0f), 30.0f);
    c.roll = 0.0f;
    FrameSpec fs = {c, 0, 0};
    return fs;
}

static FrameSpec shot_I(double t){
    /* a lone player waits on a pedestal, castle in the distance */
    lighting_day();
    float p = (float)(t / 2.9);
    Camera c = cam_of(v3(88.0f, 36.6f, 99.0f - 1.2f * p), v3(89.0f, 35.9f, 91.5f), 54.0f);
    c.pos.y += shake(t, 13) * 0.8f;
    add_actor(89.0f, 35, 92.0f, 3.05f, 7, (float)t * 1.0f, 0, 1, 0, 0);
    add_actor(95.0f, 34, 96.0f, 3.4f, 8, (float)t, 0, 0, 0, 0);
    FrameSpec fs = {c, 0, 0};
    return fs;
}

static FrameSpec shot_J(double t){
    /* establishing crane over the manor */
    lighting_day();
    float p = ease_io((float)(t / 4.5));
    Camera c = cam_of(v3(70.0f, 46.0f + 9.0f * p, 90.0f + 6.0f * p),
                      v3(70.0f, 60.0f - 2.0f * p, 42.0f), 46.0f + 6.0f * p);
    c.pos.x += shake(t, 14) * 2;
    FrameSpec fs = {c, 0, 0};
    return fs;
}

static float ground_at(float x, float z){ return (float)height_at((int)x, (int)z); }

static FrameSpec shot_K(double t){
    /* gameplay POV: running down the forest path */
    lighting_day();
    float p = (float)(t / 11.6);
    float z = 110.0f - 19.0f * p;
    float bob = sinf((float)t * 9.5f) * 0.045f;
    float sway = sinf((float)t * 4.75f) * 0.35f;
    float gy = ground_at(70.0f, z);
    Camera c = cam_of(v3(70.0f + sway, gy + 1.62f + bob, z),
                      v3(70.0f + sway * 1.6f, gy + 1.55f + bob, z - 8.0f), 72.0f);
    c.roll = sinf((float)t * 4.75f) * 0.012f;
    add_actor(74.0f, ground_at(74, 101), 101.0f, 3.4f, 0, (float)t * 1.1f, 0, 0, 0, 0);
    add_actor(66.0f, ground_at(66, 97), 97.0f, 2.6f, 1, (float)t * 1.3f, 1, 0, 0, 0);
    add_actor(72.0f, ground_at(72, 90), 90.0f, 3.2f, 6, (float)t * 1.05f, 0, 1, 0, 0);
    add_actor(64.0f, ground_at(64, 86), 86.0f, 2.9f, 8, (float)t, 0, 0, 0, 0);
    (void)gy;
    FrameSpec fs = {c, 1, sinf((float)t * 9.5f) * 0.05f};
    return fs;
}

static FrameSpec shot_L(double t){
    /* "Go" - the games begin */
    lighting_day();
    float p = (float)(t / 2.4);
    float z = 88.0f - 5.0f * p;
    float gy = ground_at(70.0f, z);
    float bob = sinf((float)t * 9.0f) * 0.03f;
    Camera c = cam_of(v3(70.0f, gy + 1.62f + bob, z), v3(70.0f, gy + 1.4f, z - 9.0f), 72.0f);
    FrameSpec fs = {c, 1, sinf((float)t * 9.0f) * 0.04f};
    return fs;
}

static FrameSpec shot_M(double t){
    /* running through the spawn courtyard at dusk */
    lighting_dusk();
    float p = (float)(t / 7.0);
    float z = 82.0f - 16.0f * p;
    float gy = ground_at(70.0f, z);
    float bob = sinf((float)t * 10.0f) * 0.05f;
    float sway = sinf((float)t * 5.0f) * 0.30f;
    Camera c = cam_of(v3(70.0f + sway, gy + 1.62f + bob, z), v3(70.0f + sway * 1.4f, gy + 1.5f, z - 9.0f), 74.0f);
    c.roll = sinf((float)t * 5.0f) * 0.015f;
    add_actor(76.0f, ground_at(76, 72), 72.0f, 2.0f, 4, (float)t * 1.2f, 1, 0, 0, 0);
    add_actor(66.0f, ground_at(66, 68), 68.0f, 3.9f, 2, (float)t * 1.4f, 0, 1, 0, 0);
    FrameSpec fs = {c, 1, sinf((float)t * 10.0f) * 0.05f};
    return fs;
}

static FrameSpec shot_N(double t){
    /* night: stare at the chest */
    lighting_night();
    float gy = ground_at(72.5f, 64.0f);
    Camera c = cam_of(v3(72.5f, gy + 1.62f, 65.6f), v3(72.2f, gy + 0.55f, 61.6f), 68.0f);
    c.pos.y += shake(t, 15) * 0.5f;
    FrameSpec fs = {c, 0, 0};
    return fs;
}

static FrameSpec timeline(double t){
    nactors = 0;
    mapMode = 0;
    if (t < 11.60) return shot_A(t);
    if (t < 16.00) return shot_B(t - 11.60);
    if (t < 17.30) return shot_C(t - 16.00);
    if (t < 18.75) return shot_D(t - 17.30);
    if (t < 20.30) return shot_E(t - 18.75);
    if (t < 25.10) return shot_F(t - 20.30);
    if (t < 26.50) return shot_G(t - 25.10);
    if (t < 30.60) return shot_H(t - 26.50);
    if (t < 33.50) return shot_I(t - 30.60);
    if (t < 38.00) return shot_J(t - 33.50);
    if (t < 49.60) return shot_K(t - 38.00);
    if (t < 52.00) return shot_L(t - 49.60);
    if (t < 59.00) return shot_M(t - 52.00);
    return shot_N(t - 59.00);
}

/* extra labels for the current shot */
static void shot_labels(double t, FrameSpec fs){
    if (mapMode){
        Vec3 pts[4] = {{64.0f, 24.0f, 116.0f}, {70.0f, 24.0f, 86.0f}, {70.0f, 24.0f, 66.0f}, {74.0f, 24.0f, 36.0f}};
        const char *names[4] = {"Home", "Cornucopia", "Tower", "Castle"};
        for (int i = 0; i < 4; i++){
            float sx, sy, z;
            if (project_point(pts[i], &sx, &sy, &z)){
                int idx = find_label(names[i]);
                if (idx >= 0) blit_label(idx, sx, sy, 0.085f, 1.0f);
            }
        }
        return;
    }
    /* name tags */
    if (t >= 30.60 && t < 33.50){
        draw_name_tag(v3(89.0f, 37.2f, 92.0f), "Suor-Huo");
    }
    if (t >= 38.00 && t < 49.60){
        draw_name_tag(v3(74.0f, 36.2f, 101.0f), "Ninja");
        draw_name_tag(v3(66.0f, 36.2f, 97.0f), "Quackity");
        draw_name_tag(v3(72.0f, 36.2f, 90.0f), "Skeppy");
        draw_name_tag(v3(64.0f, 36.2f, 86.0f), "BadBoyHalo");
        /* countdown 3 - 2 - 1 hovering over the arena */
        double kt = t - 38.0;
        if (kt > 8.6 && kt < 11.6){
            const char *num = (kt < 9.6) ? "3" : (kt < 10.6) ? "2" : "1";
            draw_world_text(v3(70.0f, ground_at(70, 80) + 4.2f, 80.0f), num, 1.9f, 1.0f);
        }
    }
    if (t >= 49.60 && t < 52.00){
        draw_world_text(v3(70.0f, ground_at(70, 72) + 2.6f, 72.0f), "Go", 3.2f, 1.0f);
        draw_name_tag(v3(68.0f, ground_at(68, 72) + 2.1f, 72.0f), "cornflower");
        draw_name_tag(v3(72.5f, ground_at(72, 70) + 2.1f, 70.0f), "InProper");
    }
    if (t >= 52.00 && t < 59.00){
        draw_name_tag(v3(68.0f, ground_at(68, 70) + 2.1f, 70.0f), "Ninja");
        draw_name_tag(v3(73.0f, ground_at(73, 66) + 2.1f, 66.0f), "Technoblade");
    }
    (void)fs;
}
