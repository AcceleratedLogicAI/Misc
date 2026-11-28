/* =====================================================================
   mc.c -- procedural Minecraft-style cinematic renderer (software 3D)
   Recreates the reference recording: "100 Players Simulate Minecraft's
   Deadliest Hunger Games" opening 60 seconds.
   ===================================================================== */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <stdint.h>
#include <time.h>
static double now(void){ struct timespec ts; clock_gettime(CLOCK_MONOTONIC,&ts); return ts.tv_sec + 1e-9*ts.tv_nsec; }

/* ------------------------------------------------------------------ */
/* output resolution                                                   */
/* ------------------------------------------------------------------ */
static int OUT_W = 1920, OUT_H = 1080;
static int SS = 1; /* supersample factor */

/* ------------------------------------------------------------------ */
/* random / noise                                                      */
/* ------------------------------------------------------------------ */
static inline uint32_t hash32(uint32_t x){
    x ^= x >> 16; x *= 0x7feb352dU; x ^= x >> 15; x *= 0x846ca68bU; x ^= x >> 16; return x;
}
static inline float rnd01(uint32_t x){ return (float)((hash32(x) & 0xffffff) / 16777216.0); }
static inline float gridrnd(int x, int y, int s){
    uint32_t a = (uint32_t)x * 374761393u;
    uint32_t b = (uint32_t)y * 668265263u;
    uint32_t c = (uint32_t)s * 982451653u;
    return rnd01(a + b + c);
}
static float vnoise(float x, float y, int seed){
    int xi = (int)floorf(x), yi = (int)floorf(y);
    float xf = x - xi, yf = y - yi;
    xf = xf * xf * (3 - 2 * xf); yf = yf * yf * (3 - 2 * yf);
    float a = gridrnd(xi, yi, seed),   b = gridrnd(xi + 1, yi, seed);
    float c = gridrnd(xi, yi + 1, seed), d = gridrnd(xi + 1, yi + 1, seed);
    return (a * (1 - xf) + b * xf) * (1 - yf) + (c * (1 - xf) + d * xf) * yf;
}
static float fbm(float x, float y, int seed){
    float s = 0, a = 0.5f;
    for (int i = 0; i < 4; i++){ s += a * vnoise(x, y, seed + i * 31); x *= 2.03f; y *= 2.03f; a *= 0.5f; }
    return s;
}

/* ------------------------------------------------------------------ */
/* block texture generation                                            */
/* ------------------------------------------------------------------ */
#define MAXTEX 240
enum {
    T_GRASS_TOP, T_GRASS_SIDE, T_DIRT, T_STONE, T_COBBLE, T_SBRICK, T_SBRICK_MOSS,
    T_PLANKS, T_LOG_SIDE, T_LOG_TOP, T_LEAVES, T_SLOG_SIDE, T_SLOG_TOP, T_SPLEAVES,
    T_SAND, T_WATER, T_PATH, T_SNOW, T_TALLGRASS, T_FLOWER_RED, T_FLOWER_YEL,
    T_GLASS, T_ROOF, T_ROOF_DARK, T_BRICK, T_QUARTZ, T_CHEST_FRONT, T_CHEST_TOP,
    T_CRAFT_TOP, T_CRAFT_SIDE, T_SHELF, T_IRON, T_FERN, T_HAY, T_FARMLAND, T_WHEAT,
    T_LAMP, T_WOOL_WHITE, T_WOOL_RED, T_WOOL_PURPLE, T_DARKWOOD, T_PLASTER,
    T_PODZOL, T_GRASS_SIDE_SNOW, T_HAND, T_NTEX
};
static unsigned char TEX[MAXTEX][16 * 16 * 4];
static unsigned char MIP[MAXTEX][5][256 * 4];
static const int MIPW[5] = {16, 8, 4, 2, 1};

static void setpx(int t, int x, int y, float r, float g, float b, float a){
    unsigned char *p = &TEX[t][(y * 16 + x) * 4];
    p[0] = (unsigned char)(r < 0 ? 0 : r > 1 ? 255 : r * 255.0f);
    p[1] = (unsigned char)(g < 0 ? 0 : g > 1 ? 255 : g * 255.0f);
    p[2] = (unsigned char)(b < 0 ? 0 : b > 1 ? 255 : b * 255.0f);
    p[3] = (unsigned char)(a < 0 ? 0 : a > 1 ? 255 : a * 255.0f);
}

/* deterministic 16x16 per-pixel hash */
static float tpx(int tex, int x, int y){
    return gridrnd(x + tex * 97, y + tex * 31, tex * 7 + 3);
}

static void build_mip(int t);
static void gen_textures(void){
    for (int t = 0; t < T_NTEX; t++){
        for (int y = 0; y < 16; y++){
            for (int x = 0; x < 16; x++){
                float r = 1, g = 1, b = 1, a = 1;
                float n = tpx(t, x, y);
                float n2 = tpx(t + 11, x, y);
                switch (t){
                case T_GRASS_TOP: {
                    float m = 0.88f + 0.24f * n + 0.06f * tpx(t + 5, x, y);
                    r = 0.385f * m; g = 0.505f * m; b = 0.225f * m;
                    if (n2 > 0.93f){ r *= 0.86f; g *= 0.86f; b *= 0.86f; }
                    break; }
                case T_GRASS_SIDE: {
                    int fringe = 4 + (int)(gridrnd(x, 0, 77) * 3);
                    if (y < fringe){
                        float m = 0.88f + 0.24f * n;
                        r = 0.385f * m; g = 0.505f * m; b = 0.225f * m;
                    } else {
                        float m = 0.85f + 0.25f * n;
                        r = 0.478f * m; g = 0.365f * m; b = 0.243f * m;
                        if (n2 > 0.90f){ r *= 0.78f; g *= 0.78f; b *= 0.78f; }
                    }
                    break; }
                case T_DIRT: {
                    float m = 0.85f + 0.25f * n;
                    r = 0.478f * m; g = 0.365f * m; b = 0.243f * m;
                    if (n2 > 0.9f){ r *= 0.75f; g *= 0.75f; b *= 0.75f; }
                    break; }
                case T_PODZOL: {
                    float m = 0.85f + 0.25f * n;
                    r = 0.40f * m; g = 0.30f * m; b = 0.19f * m;
                    break; }
                case T_STONE: {
                    float m = 0.86f + 0.2f * n;
                    r = 0.49f * m; g = 0.49f * m; b = 0.50f * m;
                    if (n2 > 0.93f){ r *= 0.84f; g *= 0.84f; b *= 0.84f; }
                    break; }
                case T_COBBLE: {
                    /* blocky cobble: cells of 4x4 with offset */
                    int cx = x / 4, cy = y / 4;
                    float c = gridrnd(cx, cy, 991);
                    float edge = 0;
                    if (x % 4 == 0 || y % 4 == 0) edge = 1;
                    float m = 0.70f + 0.55f * c + 0.12f * n;
                    if (edge) m *= 0.72f;
                    r = 0.47f * m; g = 0.47f * m; b = 0.48f * m;
                    break; }
                case T_SBRICK: {
                    int row = y / 4;
                    int off = (row % 2) * 4;
                    int bx = (x + off) % 8;
                    float m = 0.90f + 0.16f * n;
                    if (y % 4 == 0 || bx == 0) m *= 0.66f;
                    r = 0.52f * m; g = 0.52f * m; b = 0.53f * m;
                    break; }
                case T_SBRICK_MOSS: {
                    int row = y / 4;
                    int off = (row % 2) * 4;
                    int bx = (x + off) % 8;
                    float m = 0.90f + 0.16f * n;
                    if (y % 4 == 0 || bx == 0) m *= 0.66f;
                    r = 0.52f * m; g = 0.52f * m; b = 0.53f * m;
                    float moss = fbm(x * 0.2f, y * 0.2f, 55);
                    if (moss > 0.55f){
                        float k = (moss - 0.55f) * 2.2f;
                        r = r * (1 - k) + 0.28f * k; g = g * (1 - k) + 0.42f * k; b = b * (1 - k) + 0.18f * k;
                    }
                    break; }
                case T_PLANKS: {
                    int row = y / 4;
                    float m = 0.88f + 0.14f * n + (gridrnd(x, row, 33) - 0.5f) * 0.12f;
                    if (y % 4 == 0) m *= 0.7f;
                    if ((x + row * 5) % 16 == 0) m *= 0.82f;
                    r = 0.62f * m; g = 0.47f * m; b = 0.28f * m;
                    break; }
                case T_DARKWOOD: {
                    int row = y / 4;
                    float m = 0.86f + 0.14f * n;
                    if (y % 4 == 0) m *= 0.66f;
                    if ((x + row * 7) % 16 == 0) m *= 0.8f;
                    r = 0.30f * m; g = 0.22f * m; b = 0.13f * m;
                    break; }
                case T_LOG_SIDE: {
                    float m = 0.82f + 0.3f * gridrnd(x, 0, 21) + 0.1f * n;
                    r = 0.36f * m; g = 0.27f * m; b = 0.16f * m;
                    break; }
                case T_LOG_TOP: {
                    float dx = x - 7.5f, dy = y - 7.5f;
                    float d = sqrtf(dx * dx + dy * dy);
                    float ring = 0.5f + 0.5f * sinf(d * 2.6f);
                    float m = 0.80f + 0.2f * ring;
                    r = 0.62f * m; g = 0.50f * m; b = 0.31f * m;
                    break; }
                case T_LEAVES: {
                    float m = 0.70f + 0.45f * n;
                    r = 0.26f * m; g = 0.48f * m; b = 0.15f * m;
                    a = (n2 > 0.85f) ? 0.0f : 1.0f;
                    if (n > 0.75f){ r *= 0.8f; g *= 0.82f; b *= 0.8f; }
                    break; }
                case T_SLOG_SIDE: {
                    float m = 0.80f + 0.28f * gridrnd(x, 0, 41) + 0.1f * n;
                    r = 0.23f * m; g = 0.17f * m; b = 0.10f * m;
                    break; }
                case T_SLOG_TOP: {
                    float dx = x - 7.5f, dy = y - 7.5f;
                    float d = sqrtf(dx * dx + dy * dy);
                    float ring = 0.5f + 0.5f * sinf(d * 2.6f);
                    float m = 0.78f + 0.22f * ring;
                    r = 0.45f * m; g = 0.36f * m; b = 0.22f * m;
                    break; }
                case T_SPLEAVES: {
                    float m = 0.66f + 0.42f * n;
                    r = 0.115f * m; g = 0.285f * m; b = 0.135f * m;
                    a = (n2 > 0.88f) ? 0.0f : 1.0f;
                    break; }
                case T_SAND: {
                    float m = 0.90f + 0.12f * n;
                    r = 0.84f * m; g = 0.79f * m; b = 0.60f * m;
                    break; }
                case T_WATER: {
                    float m = 0.90f + 0.12f * vnoise(x * 0.35f, y * 0.35f, 3);
                    r = 0.17f * m; g = 0.30f * m; b = 0.62f * m;
                    break; }
                case T_PATH: {
                    float m = 0.86f + 0.20f * n;
                    r = 0.60f * m; g = 0.47f * m; b = 0.31f * m;
                    if (n2 > 0.9f){ r *= 0.85f; g *= 0.85f; b *= 0.85f; }
                    break; }
                case T_SNOW: {
                    float m = 0.95f + 0.06f * n;
                    r = 0.93f * m; g = 0.96f * m; b = 0.98f * m;
                    break; }
                case T_GRASS_SIDE_SNOW: {
                    int fringe = 3 + (int)(gridrnd(x, 0, 91) * 3);
                    if (y < fringe){ r = 0.93f; g = 0.96f; b = 0.98f; }
                    else { float m = 0.85f + 0.2f * n; r = 0.478f * m; g = 0.365f * m; b = 0.243f * m; }
                    break; }
                case T_TALLGRASS: {
                    int h = 8 + (int)(gridrnd(x, 3, 61) * 8);
                    int blade = ((x * 7) % 5 == 0) || ((x * 3) % 7 == 0);
                    if (y > 15 - h && blade){
                        float m = 0.8f + 0.4f * n;
                        r = 0.42f * m; g = 0.62f * m; b = 0.24f * m; a = 1;
                    } else a = 0;
                    break; }
                case T_FERN: {
                    int blade = ((x + 2 * y) % 4 == 0) || ((x * 3 - y) % 7 == 0);
                    int h = 10 + (int)(gridrnd(x, 1, 23) * 6);
                    if (y > 15 - h && blade){
                        float m = 0.75f + 0.4f * n;
                        r = 0.24f * m; g = 0.46f * m; b = 0.17f * m; a = 1;
                    } else a = 0;
                    break; }
                case T_FLOWER_RED:
                case T_FLOWER_YEL: {
                    int cx = 8, cy = 5;
                    int dx = abs(x - cx), dy = abs(y - cy);
                    if ((dx <= 2 && dy <= 2) || (dx + dy <= 3)){
                        if (t == T_FLOWER_RED){ r = 0.85f; g = 0.18f; b = 0.15f; }
                        else { r = 0.95f; g = 0.82f; b = 0.18f; }
                        a = 1;
                        if (dx == 0 && dy == 0){ r = 0.98f; g = 0.92f; b = 0.55f; }
                    } else if (x == 8 && y > 7){ r = 0.25f; g = 0.45f; b = 0.16f; a = 1; }
                    else a = 0;
                    break; }
                case T_GLASS: {
                    if (x == 0 || y == 0 || x == 15 || y == 15){ r = 0.72f; g = 0.78f; b = 0.80f; a = 1; }
                    else { r = 0.60f; g = 0.78f; b = 0.86f; a = 0.25f; }
                    break; }
                case T_ROOF: {
                    int row = y / 4;
                    int off = (row % 2) * 3;
                    float m = 0.85f + 0.20f * n;
                    if (y % 4 == 0) m *= 0.68f;
                    if ((x + off) % 6 == 0) m *= 0.85f;
                    r = 0.25f * m; g = 0.27f * m; b = 0.31f * m;
                    break; }
                case T_ROOF_DARK: {
                    int row = y / 4;
                    int off = (row % 2) * 3;
                    float m = 0.85f + 0.18f * n;
                    if (y % 4 == 0) m *= 0.6f;
                    if ((x + off) % 6 == 0) m *= 0.8f;
                    r = 0.14f * m; g = 0.15f * m; b = 0.17f * m;
                    break; }
                case T_BRICK: {
                    int row = y / 4, off = (row % 2) * 4, bx = (x + off) % 8;
                    float m = 0.88f + 0.16f * n;
                    if (y % 4 == 0 || bx == 0) m *= 0.7f;
                    r = 0.60f * m; g = 0.32f * m; b = 0.26f * m;
                    break; }
                case T_QUARTZ: {
                    float m = 0.94f + 0.07f * n;
                    r = 0.88f * m; g = 0.87f * m; b = 0.83f * m;
                    break; }
                case T_HAND: {
                    float m = 0.95f + 0.08f * n;
                    r = 0.42f * m; g = 0.68f * m; b = 0.86f * m;
                    if (y == 0 || y == 15 || x == 0 || x == 15){ r *= 0.82f; g *= 0.82f; b *= 0.82f; }
                    break; }
                case T_PLASTER: {
                    float m = 0.90f + 0.08f * n;
                    r = 0.86f * m; g = 0.82f * m; b = 0.72f * m;
                    break; }
                case T_CHEST_FRONT: {
                    float m = 0.9f + 0.12f * n;
                    r = 0.52f * m; g = 0.36f * m; b = 0.15f * m;
                    if (y == 6 || y == 7 || x == 7 || x == 8){ r = 0.28f; g = 0.20f; b = 0.10f; }
                    if ((y == 7) && (x == 7 || x == 8)){ r = 0.65f; g = 0.60f; b = 0.30f; }
                    break; }
                case T_CHEST_TOP: {
                    float m = 0.9f + 0.12f * n;
                    r = 0.52f * m; g = 0.36f * m; b = 0.15f * m;
                    if (x == 7 || x == 8){ r = 0.30f; g = 0.21f; b = 0.11f; }
                    break; }
                case T_CRAFT_TOP: {
                    float m = 0.9f + 0.1f * n;
                    r = 0.62f * m; g = 0.47f * m; b = 0.28f * m;
                    if (x % 5 == 0 || y % 5 == 0){ r *= 0.7f; g *= 0.7f; b *= 0.7f; }
                    break; }
                case T_CRAFT_SIDE: {
                    float m = 0.9f + 0.1f * n;
                    r = 0.55f * m; g = 0.41f * m; b = 0.24f * m;
                    if (y < 4){ r = 0.45f; g = 0.33f; b = 0.19f; }
                    break; }
                case T_SHELF: {
                    float m = 0.9f + 0.1f * n;
                    r = 0.60f * m; g = 0.45f * m; b = 0.26f * m;
                    if (y % 8 < 6 && x > 1 && x < 14){
                        int c = (x * 3 + y) % 4;
                        if (c == 0){ r = 0.65f; g = 0.2f; b = 0.2f; }
                        else if (c == 1){ r = 0.2f; g = 0.3f; b = 0.6f; }
                        else if (c == 2){ r = 0.7f; g = 0.6f; b = 0.2f; }
                        else { r = 0.25f; g = 0.45f; b = 0.25f; }
                    }
                    break; }
                case T_IRON: {
                    float m = 0.92f + 0.1f * n;
                    r = 0.78f * m; g = 0.78f * m; b = 0.80f * m;
                    break; }
                case T_HAY: {
                    float m = 0.85f + 0.2f * n;
                    r = 0.78f * m; g = 0.66f * m; b = 0.25f * m;
                    if (y % 6 == 0) m *= 0.8f;
                    break; }
                case T_FARMLAND: {
                    float m = 0.85f + 0.15f * n;
                    r = 0.34f * m; g = 0.24f * m; b = 0.15f * m;
                    break; }
                case T_WHEAT: {
                    if ((x * 3 + y * 5) % 7 < 2){ r = 0.72f; g = 0.62f; b = 0.24f; a = 1; }
                    else a = 0;
                    break; }
                case T_LAMP: {
                    float m = 0.95f + 0.05f * n;
                    r = 0.95f * m; g = 0.84f * m; b = 0.42f * m;
                    break; }
                case T_WOOL_WHITE: { float m = 0.92f + 0.10f * n; r = 0.90f * m; g = 0.90f * m; b = 0.90f * m; break; }
                case T_WOOL_RED:   { float m = 0.90f + 0.12f * n; r = 0.60f * m; g = 0.14f * m; b = 0.14f * m; break; }
                case T_WOOL_PURPLE:{ float m = 0.90f + 0.12f * n; r = 0.42f * m; g = 0.20f * m; b = 0.62f * m; break; }
                }
                setpx(t, x, y, r, g, b, a);
            }
        }
    }
    /* build mip chain */
    for (int t = 0; t < MAXTEX; t++) build_mip(t);
}
static void build_mip(int t){
    {
        memcpy(MIP[t][0], TEX[t], 256 * 4);
        for (int lvl = 1; lvl < 5; lvl++){
            int sw = MIPW[lvl - 1], dw = MIPW[lvl];
            const unsigned char *src = MIP[t][lvl - 1];
            unsigned char *dst = MIP[t][lvl];
            for (int y = 0; y < dw; y++) for (int x = 0; x < dw; x++){
                int acc[4] = {0, 0, 0, 0};
                for (int j = 0; j < 2; j++) for (int i = 0; i < 2; i++){
                    const unsigned char *p = &src[((y * 2 + j) * sw + (x * 2 + i)) * 4];
                    acc[0] += p[0]; acc[1] += p[1]; acc[2] += p[2]; acc[3] += p[3];
                }
                unsigned char *d = &dst[(y * dw + x) * 4];
                d[0] = acc[0] / 4; d[1] = acc[1] / 4; d[2] = acc[2] / 4; d[3] = acc[3] / 4;
            }
        }
    }
}

/* ------------------------------------------------------------------ */
/* blocks                                                             */
/* ------------------------------------------------------------------ */
enum {
    B_AIR = 0, B_GRASS, B_DIRT, B_STONE, B_COBBLE, B_SBRICK, B_SBRICK_MOSS, B_PLANKS,
    B_LOG, B_LEAVES, B_SLOG, B_SPLEAVES, B_SAND, B_WATER, B_PATH, B_SNOW, B_TALLGRASS,
    B_FLOWER_RED, B_FLOWER_YEL, B_GLASS, B_ROOF, B_ROOF_DARK, B_BRICK, B_QUARTZ,
    B_CHEST, B_CRAFT, B_SHELF, B_IRON, B_FERN, B_HAY, B_FARMLAND, B_WHEAT, B_LAMP,
    B_WOOL_W, B_WOOL_R, B_WOOL_P, B_DARKWOOD, B_PLASTER, B_PODZOL, B_GRASS_SNOW, B_N
};

/* solid? */
static int bsolid(int b){
    return b != B_AIR && b != B_TALLGRASS && b != B_FERN && b != B_FLOWER_RED &&
           b != B_FLOWER_YEL && b != B_WHEAT;
}
/* cross-shaped plant */
static int bplant(int b){
    return b == B_TALLGRASS || b == B_FERN || b == B_FLOWER_RED || b == B_FLOWER_YEL || b == B_WHEAT;
}
/* transparent to light/faces */
static int btrans(int b){
    return b == B_AIR || bplant(b) || b == B_GLASS || b == B_LEAVES || b == B_SPLEAVES || b == B_WATER;
}

/* face order: 0 +x, 1 -x, 2 +y(top), 3 -y(bottom), 4 +z, 5 -z */
static int btex(int b, int f){
    switch (b){
    case B_GRASS:    return f == 2 ? T_GRASS_TOP : (f == 3 ? T_DIRT : T_GRASS_SIDE);
    case B_GRASS_SNOW: return f == 2 ? T_SNOW : (f == 3 ? T_DIRT : T_GRASS_SIDE_SNOW);
    case B_DIRT:     return T_DIRT;
    case B_PODZOL:   return f == 2 ? T_PODZOL : T_DIRT;
    case B_STONE:    return T_STONE;
    case B_COBBLE:   return T_COBBLE;
    case B_SBRICK:   return T_SBRICK;
    case B_SBRICK_MOSS: return T_SBRICK_MOSS;
    case B_PLANKS:   return T_PLANKS;
    case B_LOG:      return (f == 2 || f == 3) ? T_LOG_TOP : T_LOG_SIDE;
    case B_LEAVES:   return T_LEAVES;
    case B_SLOG:     return (f == 2 || f == 3) ? T_SLOG_TOP : T_SLOG_SIDE;
    case B_SPLEAVES: return T_SPLEAVES;
    case B_SAND:     return T_SAND;
    case B_WATER:    return T_WATER;
    case B_PATH:     return T_PATH;
    case B_SNOW:     return T_SNOW;
    case B_TALLGRASS:return T_TALLGRASS;
    case B_FERN:     return T_FERN;
    case B_FLOWER_RED: return T_FLOWER_RED;
    case B_FLOWER_YEL: return T_FLOWER_YEL;
    case B_GLASS:    return T_GLASS;
    case B_ROOF:     return T_ROOF;
    case B_ROOF_DARK:return T_ROOF_DARK;
    case B_BRICK:    return T_BRICK;
    case B_QUARTZ:   return T_QUARTZ;
    case B_CHEST:    return f == 2 ? T_CHEST_TOP : (f == 3 ? T_PLANKS : T_CHEST_FRONT);
    case B_CRAFT:    return f == 2 ? T_CRAFT_TOP : T_CRAFT_SIDE;
    case B_SHELF:    return f == 2 ? T_PLANKS : T_SHELF;
    case B_IRON:     return T_IRON;
    case B_HAY:      return T_HAY;
    case B_FARMLAND: return f == 2 ? T_FARMLAND : T_DIRT;
    case B_WHEAT:    return T_WHEAT;
    case B_LAMP:     return T_LAMP;
    case B_WOOL_W:   return T_WOOL_WHITE;
    case B_WOOL_R:   return T_WOOL_RED;
    case B_WOOL_P:   return T_WOOL_PURPLE;
    case B_DARKWOOD: return T_DARKWOOD;
    case B_PLASTER:  return T_PLASTER;
    }
    return T_STONE;
}

/* ------------------------------------------------------------------ */
/* world                                                              */
/* ------------------------------------------------------------------ */
#define WX 144
#define WY 96
#define WZ 144
static unsigned char world[WX * WY * WZ];

static inline int inb(int x, int y, int z){ return x >= 0 && x < WX && y >= 0 && y < WY && z >= 0 && z < WZ; }
static inline int wi(int x, int y, int z){ return (y * WZ + z) * WX + x; }
static inline int getb(int x, int y, int z){ return inb(x, y, z) ? world[wi(x, y, z)] : (y < 0 ? B_STONE : B_AIR); }
static inline void setb(int x, int y, int z, int b){ if (inb(x, y, z)) world[wi(x, y, z)] = (unsigned char)b; }

static int height_at(int x, int z){
    float h = 33.0f + 2.2f * fbm(x * 0.045f, z * 0.045f, 7) + 1.2f * fbm(x * 0.15f, z * 0.15f, 13);
    /* castle hill in the north */
    float t = (74.0f - z) / 26.0f;
    if (t < 0) t = 0; if (t > 1) t = 1;
    t = t * t * (3 - 2 * t);
    h += 9.0f * t;
    /* flatten castle plateau */
    if (z < 56 && x > 34 && x < 104){
        float k = 1;
        if (z > 50) k = (56 - z) / 6.0f;
        h = h * (1 - k) + 42.0f * k;
    }
    /* flatten south field */
    if (z > 96 && x > 42 && x < 116){
        float k = (z - 96) / 8.0f; if (k > 1) k = 1;
        h = h * (1 - k) + 34.0f * k;
    }
    /* flatten village strip */
    if (z > 84 && z < 100 && x > 34 && x < 110){
        float k = 1 - fabsf(z - 92) / 8.0f; if (k < 0) k = 0; if (k > 1) k = 1;
        h = h * (1 - k) + 34.5f * k;
    }
    return (int)floorf(h);
}

static void fill_box(int x0, int y0, int z0, int x1, int y1, int z1, int b){
    for (int y = y0; y <= y1; y++) for (int z = z0; z <= z1; z++) for (int x = x0; x <= x1; x++) setb(x, y, z, b);
}
static void hollow_box(int x0, int y0, int z0, int x1, int y1, int z1, int b){
    for (int y = y0; y <= y1; y++) for (int z = z0; z <= z1; z++) for (int x = x0; x <= x1; x++){
        if (x == x0 || x == x1 || z == z0 || z == z1 || y == y0 || y == y1) setb(x, y, z, b);
    }
}

/* tree builders */
static void oak_tree(int x, int y, int z, int h){
    for (int i = 0; i < h; i++) setb(x, y + i, z, B_LOG);
    int ty = y + h;
    for (int dy = -2; dy <= 2; dy++) for (int dz = -3; dz <= 3; dz++) for (int dx = -3; dx <= 3; dx++){
        float d = sqrtf((float)(dx * dx + dz * dz)) + fabsf((float)dy) * 0.9f;
        if (d < 3.4f && !(dx == 0 && dz == 0 && dy < 1)){
            int yy = ty + dy;
            if (getb(x + dx, yy, z + dz) == B_AIR) setb(x + dx, yy, z + dz, B_LEAVES);
        }
    }
}
static void spruce(int x, int y, int z, int h){
    for (int i = 0; i < h; i++) setb(x, y + i, z, B_SLOG);
    for (int i = 1; i < h; i++){
        int yy = y + i;
        float frac = (float)i / (float)h;
        int rad = (int)(2.2f * (1.0f - frac) + 0.3f);
        if (frac > 0.80f) rad = 0;
        int skip = (i % 2 == 0) ? 0 : 1;
        int r2 = rad + skip;
        for (int dz = -r2; dz <= r2; dz++) for (int dx = -r2; dx <= r2; dx++){
            if (dx * dx + dz * dz > r2 * r2 + 1) continue;
            if (skip && (abs(dx) == r2 && abs(dz) == r2)) continue;
            if (getb(x + dx, yy, z + dz) == B_AIR) setb(x + dx, yy, z + dz, B_SPLEAVES);
        }
    }
    for (int i = h; i < h + 3; i++){ setb(x, y + i, z, B_SPLEAVES); }
}

/* tudor house: base y is ground level, w,d in blocks, facing +z (door side) */
static void house(int x, int y, int z, int w, int d, int wall_h, int roof_b){
    int x1 = x + w - 1, z1 = z + d - 1;
    /* stone foundation */
    fill_box(x, y, z, x1, y + 1, z1, B_STONE);
    /* walls: plaster with dark oak framing */
    for (int yy = y + 2; yy <= y + wall_h; yy++){
        for (int xx = x; xx <= x1; xx++){
            for (int zz = z; zz <= z1; zz++){
                int edge = (xx == x || xx == x1 || zz == z || zz == z1);
                if (!edge) continue;
                int post = (xx == x || xx == x1) && (zz == z || zz == z1);
                int beam = ((yy == y + 2) || (yy == y + wall_h) || post ||
                            ((xx == x || xx == x1) && (zz - z) % 4 == 0) ||
                            ((zz == z || zz == z1) && (xx - x) % 4 == 0));
                setb(xx, yy, zz, beam ? B_DARKWOOD : B_PLASTER);
            }
        }
    }
    /* windows on the four sides */
    int wy = y + 4;
    for (int xx = x + 2; xx <= x1 - 2; xx += 4){
        if (wy + 1 <= y + wall_h){
            setb(xx, wy, z, B_GLASS); setb(xx + 1, wy, z, B_GLASS);
            setb(xx, wy + 1, z, B_GLASS); setb(xx + 1, wy + 1, z, B_GLASS);
            setb(xx, wy, z1 - 1, B_GLASS); setb(xx + 1, wy, z1 - 1, B_GLASS);
            setb(xx, wy + 1, z1 - 1, B_GLASS); setb(xx + 1, wy + 1, z1 - 1, B_GLASS);
        }
    }
    /* door on +z face */
    int dx = x + w / 2;
    fill_box(dx - 1, y + 2, z1, dx, y + 4, z1, B_AIR);
    setb(dx - 1, y + 2, z1, B_DARKWOOD); setb(dx, y + 2, z1, B_DARKWOOD);
    setb(dx - 1, y + 4, z1, B_DARKWOOD); setb(dx, y + 4, z1, B_DARKWOOD);
    /* interior floor */
    fill_box(x + 1, y + 2, z + 1, x1 - 1, y + 2, z1 - 1, B_PLANKS);
    /* gabled roof (ridge along z) */
    int ry = y + wall_h + 1;
    int half = (w + 1) / 2;
    for (int i = 0; i <= half; i++){
        int xa = x + i, xb = x1 - i;
        if (xa > xb) break;
        fill_box(xa, ry + i, z - 1, xb, ry + i, z1 + 1, i == half ? B_ROOF_DARK : B_ROOF);
        /* close gable ends */
        for (int yy = ry; yy < ry + i; yy++){
            if (yy <= y + wall_h) continue;
        }
    }
    /* gable wall fill */
    for (int i = 1; i <= half; i++){
        for (int xx = x + i; xx <= x1 - i; xx++){
            setb(xx, ry + i - 1, z, B_PLASTER);
            setb(xx, ry + i - 1, z1, B_PLASTER);
        }
    }
    /* solid up to wall height interior jamb so no light leaks at gable */
    for (int i = 0; i <= half; i++){
        int xa = x + i, xb = x1 - i;
        if (xa > xb) break;
        setb(xa - 0, ry + i - 1, z, B_PLASTER);
        setb(xb, ry + i - 1, z, B_PLASTER);
        setb(xa, ry + i - 1, z1, B_PLASTER);
        setb(xb, ry + i - 1, z1, B_PLASTER);
    }
}

/* stone terrace with balustrade */
static void balustrade(int x0, int z0, int x1, int z1, int y){
    for (int x = x0; x <= x1; x++){
        for (int z = z0; z <= z1; z++){
            int edge = (x == x0 || x == x1 || z == z0 || z == z1);
            if (!edge) continue;
            if ((x + z) % 3 == 0){
                setb(x, y, z, B_QUARTZ);
                setb(x, y + 1, z, B_QUARTZ);
            } else {
                setb(x, y, z, B_SBRICK);
                setb(x, y + 1, z, B_SBRICK);
            }
        }
    }
}

static void lamp_post(int x, int y, int z){
    setb(x, y, z, B_DARKWOOD); setb(x, y + 1, z, B_DARKWOOD);
    setb(x, y + 2, z, B_LAMP);
}

/* big tudor manor / castle on the plateau */
static void gable_roof_x(int x0, int x1, int z0, int z1, int ybase, int mat, int matEdge){
    int depth = (z1 - z0) / 2 + 1;
    for (int i = 0; i < depth; i++){
        int za = z0 + i, zb = z1 - i;
        if (za > zb) break;
        fill_box(x0, ybase + i, za, x1, ybase + i, zb, (i == depth - 1) ? matEdge : mat);
    }
}
static void gable_roof_z(int x0, int x1, int z0, int z1, int ybase, int mat){
    int depth = (x1 - x0) / 2 + 1;
    for (int i = 0; i < depth; i++){
        int xa = x0 + i, xb = x1 - i;
        if (xa > xb) break;
        fill_box(xa, ybase + i, z0, xb, ybase + i, z1, mat);
    }
}

static void timber_wall(int x0, int y0, int z0, int x1, int y1, int z1, int axis){
    /* plaster panels with dark oak structural beams */
    for (int y = y0; y <= y1; y++) for (int z = z0; z <= z1; z++) for (int x = x0; x <= x1; x++){
        int edge = (x == x0 || x == x1 || z == z0 || z == z1);
        if (!edge) continue;
        int post = (x == x0 || x == x1) && (z == z0 || z == z1);
        int beam = post || (y == y0) || (y == y1) || (y == y0 + 5);
        if (axis == 0 && (x == x0 || x == x1)) beam |= ((z - z0) % 4 == 0);
        else if (axis == 1 && (z == z0 || z == z1)) beam |= ((x - x0) % 4 == 0);
        else { beam |= ((x - x0) % 4 == 0) || ((z - z0) % 4 == 0); }
        setb(x, y, z, beam ? B_DARKWOOD : B_PLASTER);
    }
}

static void castle(void){
    int gy = 42;
    /* plateau paving, clear anything above */
    for (int z = 10; z < 60; z++) for (int x = 34; x < 106; x++){
        if (getb(x, gy - 1, z) != B_AIR){
            int r = (int)(fbm(x * 0.2f, z * 0.2f, 9) * 3);
            setb(x, gy - 1, z, (r == 0) ? B_COBBLE : B_STONE);
            for (int yy = gy; yy < gy + 8; yy++) if (getb(x, yy, z) != B_AIR) setb(x, yy, z, B_AIR);
        }
    }
    /* terrace + balustrade in front of the manor */
    fill_box(38, gy - 1, 50, 102, gy - 1, 62, B_SBRICK);
    for (int i = 0; i < 5; i++) fill_box(56 + i, gy - 1 - i, 62 + i, 84 - i, gy - 1 - i, 62 + i, B_SBRICK);
    balustrade(38, 50, 102, 62, gy);
    fill_box(56, gy, 62, 84, gy + 2, 62, B_AIR);   /* opening for the stairs */

    int x0 = 46, x1 = 94, z0 = 20, z1 = 42;
    /* stone ground storey */
    hollow_box(x0, gy, z0, x1, gy + 5, z1, B_SBRICK);
    fill_box(x0 + 1, gy, z0 + 1, x1 - 1, gy + 5, z1 - 1, B_AIR);
    fill_box(x0 + 1, gy, z0 + 1, x1 - 1, gy, z1 - 1, B_STONE);
    /* arcade openings on the south face */
    for (int x = x0 + 4; x < x1 - 3; x += 8){
        fill_box(x, gy + 1, z1, x + 3, gy + 4, z1, B_AIR);
        setb(x + 1, gy + 4, z1 - 0, B_SBRICK); setb(x + 2, gy + 4, z1, B_SBRICK);
    }
    /* tudor upper storeys (two floors) */
    int uy0 = gy + 6, uy1 = gy + 16;
    timber_wall(x0 + 1, uy0, z0 - 1, x1 - 1, gy + 10, z1 + 1, 2);
    timber_wall(x0 + 1, gy + 11, z0 - 1, x1 - 1, uy1, z1 + 1, 2);
    /* jettied overhang edges */
    fill_box(x0, uy0, z0 - 1, x0, uy1, z1 + 1, B_DARKWOOD);
    fill_box(x1, uy0, z0 - 1, x1, uy1, z1 + 1, B_DARKWOOD);
    /* windows on the south facade */
    for (int x = x0 + 3; x < x1 - 2; x += 5){
        for (int yy = uy0 + 2; yy <= uy1 - 2; yy += 5){
            setb(x, yy, z1 + 1, B_GLASS); setb(x + 1, yy, z1 + 1, B_GLASS);
            setb(x, yy + 1, z1 + 1, B_GLASS); setb(x + 1, yy + 1, z1 + 1, B_GLASS);
            setb(x, yy, z1, B_AIR); setb(x + 1, yy, z1, B_AIR);
            setb(x, yy + 1, z1, B_AIR); setb(x + 1, yy + 1, z1, B_AIR);
        }
    }
    for (int z = z0 + 3; z < z1 - 2; z += 6){
        for (int yy = uy0 + 2; yy <= uy1 - 2; yy += 5){
            setb(x0, yy, z, B_GLASS); setb(x0, yy + 1, z, B_GLASS);
            setb(x0 - 1, yy, z, B_GLASS); setb(x0 - 1, yy + 1, z, B_GLASS);
        }
    }
    /* steep main roof */
    gable_roof_x(x0 - 1, x1 + 1, z0 - 2, z1 + 2, uy1 + 1, B_ROOF, B_ROOF_DARK);
    /* fill gable triangles */
    for (int i = 0; i <= (z1 + 2 - (z0 - 2)) / 2; i++){
        for (int x = x0 - 1; x <= x1 + 1; x++){
            int zz = z0 - 2 + i;
            setb(x, uy1 + i, zz, (x % 4 == 0) ? B_DARKWOOD : B_PLASTER);
            setb(x, uy1 + i, z1 + 2 - i, (x % 4 == 0) ? B_DARKWOOD : B_PLASTER);
        }
    }
    /* three south-facing cross gables */
    for (int g = 0; g < 3; g++){
        int gx = 54 + g * 14, gw = 5, gz = z1 + 1;
        for (int y = uy0; y <= uy1; y++) for (int x = gx - gw; x <= gx + gw; x++){
            int edge = (x == gx - gw || x == gx + gw);
            if (!edge && y != uy0 && y != uy1) continue;
            int beam = edge || y == uy0 || y == uy1 || y == uy0 + 5;
            setb(x, y, gz + 1, beam ? B_DARKWOOD : B_PLASTER);
        }
        setb(gx - 1, uy0 + 2, gz + 1, B_GLASS); setb(gx + 1, uy0 + 2, gz + 1, B_GLASS);
        setb(gx - 1, uy0 + 3, gz + 1, B_GLASS); setb(gx + 1, uy0 + 3, gz + 1, B_GLASS);
        gable_roof_z(gx - gw - 1, gx + gw + 1, gz, gz + 4, uy1 + 1, B_ROOF);
        for (int i = 0; i <= gw + 1; i++){
            for (int x = gx - gw - 1; x <= gx + gw + 1; x++){
                int yy = uy1 + i;
                if (yy > uy1 && abs(x - gx) <= gw + 1 - i) setb(x, yy, gz + 4, (x % 4 == 0) ? B_DARKWOOD : B_PLASTER);
            }
        }
    }
    /* central tower + tall spire */
    int tx = 70, tz = 34;
    for (int y = gy; y <= gy + 38; y++){
        for (int z = tz - 3; z <= tz + 3; z++) for (int x = tx - 3; x <= tx + 3; x++){
            int edge = (x == tx - 3 || x == tx + 3 || z == tz - 3 || z == tz + 3);
            if (!edge) continue;
            int beam = (y == gy + 38 || y == gy + 30 || y == gy + 20 || y == gy + 10 ||
                        (y > gy + 30 && y % 3 == 0) || (y > gy + 12 && y < gy + 20 && y % 3 == 0));
            setb(x, y, z, beam ? B_DARKWOOD : B_PLASTER);
        }
    }
    /* tower windows */
    for (int y = gy + 32; y <= gy + 36; y++){
        setb(tx, y, tz + 3, B_GLASS); setb(tx + 1, y, tz + 3, B_GLASS);
        setb(tx, y, tz - 3, B_GLASS); setb(tx - 1, y, tz - 3, B_GLASS);
        setb(tx + 3, y, tz, B_GLASS); setb(tx + 3, y, tz + 1, B_GLASS);
        setb(tx - 3, y, tz, B_GLASS); setb(tx - 3, y, tz - 1, B_GLASS);
    }
    for (int y = gy + 22; y <= gy + 26; y++){
        setb(tx, y, tz + 3, B_GLASS); setb(tx + 1, y, tz + 3, B_GLASS);
        setb(tx + 3, y, tz, B_GLASS); setb(tx - 3, y, tz, B_GLASS);
    }
    /* tower cornice + spire */
    fill_box(tx - 4, gy + 39, tz - 4, tx + 4, gy + 39, tz + 4, B_ROOF_DARK);
    for (int i = 0; i <= 26; i++){
        int rad = (int)(3.6f * (1.0f - i / 27.0f) + 0.2f);
        for (int dz = -rad; dz <= rad; dz++) for (int dx = -rad; dx <= rad; dx++){
            if (dx * dx + dz * dz <= rad * rad + 1){ setb(tx + dx, gy + 40 + i, tz + dz, B_ROOF_DARK); }
        }
    }
    setb(tx, gy + 67, tz, B_DARKWOOD); setb(tx, gy + 68, tz, B_DARKWOOD);
    setb(tx, gy + 69, tz, B_DARKWOOD);
    /* small secondary spire left of the tower */
    for (int i = 0; i <= 14; i++){
        int rad = (int)(2.6f * (1.0f - i / 15.0f) + 0.2f);
        for (int dz = -rad; dz <= rad; dz++) for (int dx = -rad; dx <= rad; dx++){
            if (dx * dx + dz * dz <= rad * rad + 1){ setb(88 + dx, uy1 + 2 + i, 30 + dz, B_ROOF_DARK); }
        }
    }
    /* corner turrets */
    for (int s = 0; s < 2; s++){
        int sx = s ? 96 : 44, sz = 44;
        for (int y = gy; y <= gy + 16; y++) for (int z = sz - 2; z <= sz + 2; z++) for (int x = sx - 2; x <= sx + 2; x++){
            int edge = (x == sx - 2 || x == sx + 2 || z == sz - 2 || z == sz + 2);
            if (edge) setb(x, y, z, (y > gy + 12) ? B_PLASTER : B_SBRICK);
        }
        for (int i = 0; i <= 12; i++){
            int rad = (int)(3.0f * (1.0f - i / 13.0f) + 0.2f);
            for (int dz = -rad; dz <= rad; dz++) for (int dx = -rad; dx <= rad; dx++)
                if (dx * dx + dz * dz <= rad * rad + 1) setb(sx + dx, gy + 17 + i, sz + dz, B_ROOF_DARK);
        }
    }
    /* curtain wall along the north with crenellations */
    for (int x = 34; x <= 106; x++){
        if (x > 44 && x < 96) continue;
        int h = 7 + (int)(2 * fbm(x * 0.3f, 0, 4));
        for (int y = gy; y < gy + h; y++) setb(x, y, 11, B_SBRICK);
        if (x % 2 == 0) setb(x, gy + h, 11, B_SBRICK);
    }
    /* spruces on the terrace (like the reference) */
    spruce(40, gy, 50, 18); spruce(102, gy, 50, 19);
    spruce(46, gy, 58, 16); spruce(96, gy, 58, 17);
    spruce(58, gy, 60, 13); spruce(84, gy, 60, 14);
}

/* village + plaza + forest */
static void build_world(void){
    memset(world, 0, sizeof(world));
    for (int z = 0; z < WZ; z++) for (int x = 0; x < WX; x++){
        int h = height_at(x, z);
        for (int y = 0; y < h; y++){
            int b = B_STONE;
            if (y >= h - 4){
                float n = fbm(x * 0.1f, z * 0.1f, 21);
                b = n > 0.62f ? B_STONE : B_DIRT;
            }
            setb(x, y, z, b);
        }
        int surf = B_GRASS;
        if (h >= 40) surf = B_GRASS;
        setb(x, h - 1, z, surf);
        setb(x, h, z, B_AIR);
    }
    /* path from the south edge to the castle stairs */
    for (int z = 58; z < WZ; z++){
        int cx = 70;
        int halfw = 2;
        for (int x = cx - halfw; x <= cx + halfw; x++){
            int h = height_at(x, z);
            if (h > 0 && getb(x, h - 1, z) != B_AIR){
                setb(x, h - 1, z, B_PATH);
                setb(x, h, z, B_AIR);
            }
        }
    }
    /* east-west path through the village */
    for (int x = 40; x < 120; x++){
        for (int z = 90; z <= 94; z++){
            int h = height_at(x, z);
            setb(x, h - 1, z, B_PATH);
            setb(x, h, z, B_AIR);
            setb(x, h + 1, z, B_AIR);
        }
    }
    /* stone courtyard at the castle foot */
    for (int z = 56; z < 74; z++) for (int x = 58; x < 84; x++){
        int h = height_at(x, z);
        int b = ((x / 3 + z / 3) % 5 == 0) ? B_COBBLE : B_SBRICK;
        setb(x, h - 1, z, b);
        for (int y = h; y < h + 5; y++) setb(x, y, z, B_AIR);
    }
    /* courtyard props: chests, crafting tables, barrels */
    for (int i = 0; i < 3; i++){
        int cx = 66 + i * 5, cz = 66, hh = height_at(cx, cz);
        setb(cx, hh, cz, B_CHEST); setb(cx + 1, hh, cz, B_CHEST);
        setb(cx, hh, cz + 1, B_CRAFT);
    }
    setb(72, height_at(72, 63), 63, B_CHEST);
    setb(73, height_at(73, 63), 63, B_CHEST);
    setb(71, height_at(71, 63), 63, B_SHELF);
    setb(80, height_at(80, 106), 106, B_CHEST);
    setb(81, height_at(81, 106), 106, B_CHEST);
    setb(79, height_at(79, 106), 106, B_CRAFT);
    /* courtyard pillars */
    for (int i = 0; i < 4; i++){
        int px = 60 + i * 7, pz = 62;
        int h = height_at(px, pz);
        for (int y = h; y < h + 6; y++) setb(px, y, pz, B_QUARTZ);
        setb(px, h + 6, pz, B_SBRICK);
    }
    castle();
    /* village houses */
    house(46, height_at(46, 104), 104, 9, 8, 5, 0);
    house(82, height_at(82, 102), 102, 10, 8, 5, 0);
    house(96, height_at(96, 88), 88, 8, 7, 4, 0);
    house(52, height_at(52, 86), 86, 8, 7, 4, 0);
    house(38, height_at(38, 116), 116, 9, 8, 5, 0);
    /* bridge / gate near the forest */
    {
        int gx = 44, gz = 96, gy = height_at(gx, gz);
        for (int x = gx; x <= gx + 6; x++){
            setb(x, gy, gz, B_DARKWOOD);
            if (x == gx || x == gx + 6){ setb(x, gy + 1, gz, B_DARKWOOD); setb(x, gy + 2, gz, B_DARKWOOD); }
        }
        setb(gx, gy + 3, gz, B_PLANKS); setb(gx + 6, gy + 3, gz, B_PLANKS);
    }
    /* retaining wall + railing along the terrace edge */
    for (int x = 44; x <= 96; x++){
        int h = height_at(x, 59);
        if (x % 2 == 0) setb(x, h, 59, B_SBRICK);
        setb(x, h - 1, 59, B_COBBLE);
    }
    /* forest: spruces + oaks */
    for (int i = 0; i < 260; i++){
        int x = 4 + (int)(gridrnd(i, 1, 3) * (WX - 8));
        int z = 4 + (int)(gridrnd(i, 2, 5) * (WZ - 8));
        if (x > 40 && x < 116 && z > 80 && z < 130) continue;      /* village clearing */
        if (x > 30 && x < 110 && z < 62) continue;                 /* castle */
        if (abs(x - 70) < 8) continue;                             /* path */
        if (abs(z - 92) < 4) continue;                             /* village road */
        int h = height_at(x, z);
        if (h < 2) continue;
        int kind = (int)(gridrnd(i, 3, 9) * 10);
        if (z > 70 || (x > 60 && z > 40)){
            if (kind < 5) oak_tree(x, h, z, 5 + (int)(gridrnd(i, 4, 1) * 3));
            else spruce(x, h, z, 9 + (int)(gridrnd(i, 5, 2) * 7));
        } else {
            spruce(x, h, z, 10 + (int)(gridrnd(i, 6, 2) * 8));
        }
    }
    /* village oaks */
    oak_tree(64, height_at(64, 100), 100, 6);
    oak_tree(76, height_at(76, 112), 112, 7);
    oak_tree(58, height_at(58, 118), 118, 6);
    oak_tree(104, height_at(104, 100), 100, 6);
    oak_tree(44, height_at(44, 108), 108, 5);
    /* grass tufts, ferns and flowers near the plaza */
    for (int i = 0; i < 2600; i++){
        int x = 20 + (int)(gridrnd(i, 7, 11) * 104);
        int z = 60 + (int)(gridrnd(i, 8, 13) * 76);
        int h = height_at(x, z);
        int below = getb(x, h - 1, z);
        if (below != B_GRASS) continue;
        if (getb(x, h, z) != B_AIR) continue;
        float r = gridrnd(i, 9, 17);
        if (r < 0.62f) setb(x, h, z, B_TALLGRASS);
        else if (r < 0.74f) setb(x, h, z, B_FERN);
        else if (r < 0.83f) setb(x, h, z, B_FLOWER_RED);
        else if (r < 0.92f) setb(x, h, z, B_FLOWER_YEL);
        else setb(x, h, z, B_TALLGRASS);
    }
    /* hay bales + lamps + low walls in the plaza */
    for (int i = 0; i < 4; i++) fill_box(98 + i * 2, height_at(98 + i * 2, 99), 99, 99 + i * 2, height_at(98 + i * 2, 99) + 1, 99, B_HAY);
    lamp_post(66, height_at(66, 106), 106);
    lamp_post(78, height_at(78, 96), 96);
    lamp_post(104, height_at(104, 96), 96);
    /* small stone wall segment in the plaza (like the reference foreground) */
    for (int x = 46; x <= 62; x++){
        int h = height_at(x, 112);
        setb(x, h, 112, B_COBBLE); setb(x, h + 1, 112, B_COBBLE);
        setb(x, h, 111, B_COBBLE);
    }
    /* pedestals for the "100 players" line-up */
    for (int i = 0; i < 9; i++){
        int px = 84 + i * 2, pz = 118 - (i % 2) * 3;
        int h = height_at(px, pz);
        setb(px, h, pz, B_SBRICK);
        setb(px, h - 1, pz, B_COBBLE);
    }
}

/* ================================================================== */
/* math                                                               */
/* ================================================================== */
typedef struct { float x, y, z; } Vec3;
static inline Vec3 v3(float x, float y, float z){ Vec3 v = {x, y, z}; return v; }
static inline Vec3 vadd(Vec3 a, Vec3 b){ return v3(a.x + b.x, a.y + b.y, a.z + b.z); }
static inline Vec3 vsub(Vec3 a, Vec3 b){ return v3(a.x - b.x, a.y - b.y, a.z - b.z); }
static inline Vec3 vmul(Vec3 a, float s){ return v3(a.x * s, a.y * s, a.z * s); }
static inline float vdot(Vec3 a, Vec3 b){ return a.x * b.x + a.y * b.y + a.z * b.z; }
static inline Vec3 vcross(Vec3 a, Vec3 b){ return v3(a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x); }
static inline Vec3 vnorm(Vec3 a){ float l = sqrtf(vdot(a, a)); if (l < 1e-8f) l = 1e-8f; return vmul(a, 1.0f / l); }
static inline float clampf(float v, float a, float b){ return v < a ? a : v > b ? b : v; }
static inline float mixf(float a, float b, float t){ return a + (b - a) * t; }
static inline float smoothstepf(float a, float b, float x){ float t = clampf((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); }

/* ================================================================== */
/* static geometry: block faces                                       */
/* ================================================================== */
typedef struct {
    float p[4][3];
    float u[4], v[4];
    float ao[4];
    int tex;
    float nx, ny, nz;
} Face;

#define MAXFACES 600000
static Face *faces = NULL;
static int nfaces = 0;

static void add_face(const float p[4][3], const float u[4], const float v[4], int tex,
                     float nx, float ny, float nz, const float ao[4]){
    if (nfaces >= MAXFACES) return;
    Face *f = &faces[nfaces++];
    for (int i = 0; i < 4; i++){
        f->p[i][0] = p[i][0]; f->p[i][1] = p[i][1]; f->p[i][2] = p[i][2];
        f->u[i] = u[i]; f->v[i] = v[i]; f->ao[i] = ao[i];
    }
    f->tex = tex; f->nx = nx; f->ny = ny; f->nz = nz;
}

/* ambient occlusion for a face vertex: three neighbours in the face's plane */
static float vertex_ao(int x, int y, int z, int dx, int dy, int dz, int axis, int su, int sv){
    /* neighbours offset in the two tangent directions u and v */
    int ux = axis == 0 ? 0 : (axis == 1 ? (su ? 1 : -1) : (su ? 1 : -1));
    (void)dx; (void)dy; (void)dz;
    int vx = axis == 2 ? 0 : (axis == 0 ? (sv ? 0 : 0) : 0);
    (void)ux; (void)vx;
    return 0.55f; /* replaced below by direct implementation */
}

static void build_faces(void){
    double bs = now();
    static float uvs[4] = {0, 1, 1, 0};
    for (int y = 0; y < WY; y++){ if(y%4==0){fprintf(stderr,"y=%d faces=%d %.2f\n",y,nfaces,now()-bs);fflush(stderr);} for (int z = 0; z < WZ; z++) for (int x = 0; x < WX; x++){
        int b = getb(x, y, z);
        if (b == B_AIR) continue;
        if (bplant(b)){
            /* two crossed quads */
            float s = 0.14f, t = 0.86f;
            float q1[4][3] = {
                {x + s, y, z + s}, {x + t, y, z + t}, {x + t, y + 1, z + t}, {x + s, y + 1, z + s}};
            float q2[4][3] = {
                {x + t, y, z + s}, {x + s, y, z + t}, {x + s, y + 1, z + t}, {x + t, y + 1, z + s}};
            float u[4] = {0, 1, 1, 0}, v[4] = {1, 1, 0, 0};
            float ao[4] = {1, 1, 1, 1};
            int tex = btex(b, 0);
            add_face(q1, u, v, tex, 0, 0, 1, ao);
            add_face(q2, u, v, tex, 0, 0, 1, ao);
            continue;
        }
        for (int f = 0; f < 6; f++){
            int nx = x + (f == 0) - (f == 1);
            int ny = y + (f == 2) - (f == 3);
            int nz = z + (f == 4) - (f == 5);
            int nb = getb(nx, ny, nz);
            if (!btrans(nb)) continue;
            if (nb == b) continue; /* same material: no internal face */
            float p[4][3];
            float u[4], v[4], ao[4];
            int tex = btex(b, f);
            float t0 = 0.0f, t1 = 1.0f;
            if (f == 0){ /* +x */
                float q[4][3] = {{x+1,y,z+1},{x+1,y,z},{x+1,y+1,z},{x+1,y+1,z+1}};
                memcpy(p, q, sizeof(q)); u[0]=0;u[1]=1;u[2]=1;u[3]=0; v[0]=1;v[1]=1;v[2]=0;v[3]=0;
            } else if (f == 1){ /* -x */
                float q[4][3] = {{x,y,z},{x,y,z+1},{x,y+1,z+1},{x,y+1,z}};
                memcpy(p, q, sizeof(q)); u[0]=0;u[1]=1;u[2]=1;u[3]=0; v[0]=1;v[1]=1;v[2]=0;v[3]=0;
            } else if (f == 2){ /* +y */
                float q[4][3] = {{x,y+1,z+1},{x+1,y+1,z+1},{x+1,y+1,z},{x,y+1,z}};
                memcpy(p, q, sizeof(q)); u[0]=0;u[1]=1;u[2]=1;u[3]=0; v[0]=0;v[1]=0;v[2]=1;v[3]=1;
            } else if (f == 3){ /* -y */
                float q[4][3] = {{x,y,z},{x+1,y,z},{x+1,y,z+1},{x,y,z+1}};
                memcpy(p, q, sizeof(q)); u[0]=0;u[1]=1;u[2]=1;u[3]=0; v[0]=1;v[1]=1;v[2]=0;v[3]=0;
            } else if (f == 4){ /* +z */
                float q[4][3] = {{x,y,z+1},{x+1,y,z+1},{x+1,y+1,z+1},{x,y+1,z+1}};
                memcpy(p, q, sizeof(q)); u[0]=0;u[1]=1;u[2]=1;u[3]=0; v[0]=1;v[1]=1;v[2]=0;v[3]=0;
            } else { /* -z */
                float q[4][3] = {{x+1,y,z},{x,y,z},{x,y+1,z},{x+1,y+1,z}};
                memcpy(p, q, sizeof(q)); u[0]=0;u[1]=1;u[2]=1;u[3]=0; v[0]=1;v[1]=1;v[2]=0;v[3]=0;
            }
            (void)t0; (void)t1;
            /* smooth-ish lighting: sample the 8 blocks around each corner */
            for (int i = 0; i < 4; i++){
                int px = (int)floorf(p[i][0] + (f == 0 ? 0.5f : f == 1 ? -0.5f : 0));
                int py = (int)floorf(p[i][1] + (f == 2 ? 0.5f : f == 3 ? -0.5f : 0));
                int pz = (int)floorf(p[i][2] + (f == 4 ? 0.5f : f == 5 ? -0.5f : 0));
                int occ = 0, tot = 0;
                for (int dy = -1; dy <= 1; dy++) for (int dz = -1; dz <= 1; dz++) for (int dx = -1; dx <= 1; dx++){
                    if (fabsf(dx) + fabsf(dy) + fabsf(dz) > 1) continue;
                    if (dx == 0 && dy == 0 && dz == 0) continue;
                    int bb = getb(px + dx, py + dy, pz + dz);
                    if (bsolid(bb) && bb != b){ occ++; }
                    tot++;
                }
                ao[i] = 1.0f - 0.055f * occ;
            }
            float fnx = (f == 0) - (f == 1);
            float fny = (f == 2) - (f == 3);
            float fnz = (f == 4) - (f == 5);
            add_face(p, u, v, tex, fnx, fny, fnz, ao);
        }
    }}
    fprintf(stderr, "faces: %d\n", nfaces);
}

/* ================================================================== */
/* camera / lighting globals                                          */
/* ================================================================== */
typedef struct {
    Vec3 pos, target;
    float fov, roll;
} Camera;

static Vec3 sunDir = {0.35f, 0.62f, 0.30f};
static Vec3 sunColor = {1.00f, 0.94f, 0.82f};
static Vec3 skyColor = {0.42f, 0.56f, 0.80f};
static Vec3 ambColor = {0.34f, 0.40f, 0.52f};
static Vec3 fogColor = {0.66f, 0.78f, 0.92f};
static float fogDensity = 0.0055f;
static float exposure = 1.0f;
static float satBoost = 1.12f;
static float vignetteAmt = 0.30f;
static float skyCloudAmt = 1.0f;
static Vec3 skyTop = {0.36f, 0.55f, 0.85f};
static Vec3 skyHorizon = {0.72f, 0.84f, 0.95f};

/* ================================================================== */
/* framebuffer + rasterizer                                           */
/* ================================================================== */
static unsigned char *cbuf = NULL;   /* rgb */
static float *zbuf = NULL;
static int FBW, FBH;
static float *depthOut = NULL;
static Camera curCam;
static Vec3 camF, camR, camU;
static float camTanX, camTanY;
static float camNowX = 0, camNowZ = 0;

typedef struct { float x, y, iw, u, v, light, z; } SVtx;

static void sky_pixel(int px, int py, float *out){
    float sx = ((px + 0.5f) / FBW) * 2 - 1;
    float sy = 1 - ((py + 0.5f) / FBH) * 2;
    Vec3 d = vnorm(vadd(vadd(camF, vmul(camR, sx * camTanX)), vmul(camU, sy * camTanY)));
    float h = d.y;
    float t = clampf(h * 1.35f + 0.08f, 0, 1);
    Vec3 c = v3(mixf(skyHorizon.x, skyTop.x, t), mixf(skyHorizon.y, skyTop.y, t), mixf(skyHorizon.z, skyTop.z, t));
    if (h > 0.035f && skyCloudAmt > 0.01f){
        float dist = 120.0f / h;
        float cx = camNowX + d.x * dist;
        float cz = camNowZ + d.z * dist;
        float qx = floorf(cx / 7.0f) * 7.0f, qz = floorf(cz / 7.0f) * 7.0f;
        float n = fbm(qx * 0.018f, qz * 0.018f, 71);
        float n2 = fbm(qx * 0.045f + 11, qz * 0.045f + 5, 91);
        float cloud = (n * 0.8f + n2 * 0.2f > 0.50f) ? 1.0f : 0.0f;
        float fade = smoothstepf(0.035f, 0.20f, h);
        float k = cloud * fade * skyCloudAmt;
        float shade = 0.95f + 0.05f * n2;
        c.x = mixf(c.x, 0.985f * shade, k);
        c.y = mixf(c.y, 0.985f * shade, k);
        c.z = mixf(c.z, 0.995f * shade, k);
    }
    /* distant hazy mountains (matte layer) */
    {
        float az = atan2f(d.x, d.z);
        float p1 = 0.030f + 0.052f * fbm(az * 2.1f, 0.5f, 123) + 0.020f * fbm(az * 6.5f, 3.0f, 55);
        float p0 = 0.010f + 0.034f * fbm(az * 3.3f + 4, 1.0f, 31) + 0.014f * fbm(az * 9.0f, 2.0f, 77);
        float hz = 0.035f;
        float m1 = smoothstepf(-hz, hz, p1 - h);
        float m0 = smoothstepf(-hz, hz, p0 - h);
        Vec3 farC = v3(0.60f, 0.70f, 0.83f);
        Vec3 nearC = v3(0.47f, 0.60f, 0.72f);
        c.x = mixf(c.x, farC.x, m1 * 0.85f); c.y = mixf(c.y, farC.y, m1 * 0.85f); c.z = mixf(c.z, farC.z, m1 * 0.85f);
        c.x = mixf(c.x, nearC.x, m0 * 0.9f); c.y = mixf(c.y, nearC.y, m0 * 0.9f); c.z = mixf(c.z, nearC.z, m0 * 0.9f);
    }
    float sd = vdot(d, vnorm(sunDir));
    if (sd > 0.90f){
        float g = powf((sd - 0.90f) / 0.10f, 3.0f);
        c.x += g * 0.20f * sunColor.x; c.y += g * 0.18f * sunColor.y; c.z += g * 0.14f * sunColor.z;
    }
    out[0] = c.x; out[1] = c.y; out[2] = c.z;
}

static float fogTable[1024];
static unsigned char lodTable[4096];
static void build_fog_table(void){
    for (int i = 0; i < 1024; i++){
        float z = i / 6.4f;
        fogTable[i] = 1.0f - expf(-(z * z) * fogDensity * fogDensity);
    }
}
static void build_lod_table(void){
    for (int i = 0; i < 4096; i++){
        float z = i / 8.0f;
        int lod = (int)(log2f(fmaxf(1e-4f, z * 0.052f)) + 0.35f);
        if (lod < 0) lod = 0; if (lod > 4) lod = 4;
        lodTable[i] = (unsigned char)lod;
    }
}
static inline float fog_lookup(float z){
    int i = (int)(z * 6.4f);
    if (i < 0) i = 0; if (i > 1023) i = 1023;
    return fogTable[i];
}
static inline int lod_lookup(float z){
    int i = (int)(z * 8.0f);
    if (i < 0) i = 0; if (i > 4095) i = 4095;
    return lodTable[i];
}

static void raster_tri(SVtx a, SVtx b, SVtx c, int tex, Vec3 tint){
    float minx = fminf(a.x, fminf(b.x, c.x));
    float maxx = fmaxf(a.x, fmaxf(b.x, c.x));
    float miny = fminf(a.y, fminf(b.y, c.y));
    float maxy = fmaxf(a.y, fmaxf(b.y, c.y));
    int x0 = (int)floorf(minx), x1 = (int)ceilf(maxx);
    int y0 = (int)floorf(miny), y1 = (int)ceilf(maxy);
    if (x1 < 0 || y1 < 0 || x0 >= FBW || y0 >= FBH) return;
    if (x0 < 0) x0 = 0; if (y0 < 0) y0 = 0;
    if (x1 > FBW - 1) x1 = FBW - 1;
    if (y1 > FBH - 1) y1 = FBH - 1;
    float area = (b.x - a.x) * (c.y - a.y) - (b.y - a.y) * (c.x - a.x);
    if (area > -1e-6f) return;
    float inv = 1.0f / area;
    for (int y = y0; y <= y1; y++){
        float py = y + 0.5f;
        int idx = y * FBW + x0;
        for (int x = x0; x <= x1; x++, idx++){
            float px = x + 0.5f;
            float l0 = ((b.x - px) * (c.y - py) - (b.y - py) * (c.x - px)) * inv;
            float l1 = ((c.x - px) * (a.y - py) - (c.y - py) * (a.x - px)) * inv;
            float l2 = 1.0f - l0 - l1;
            if (l0 < 0 || l1 < 0 || l2 < 0) continue;
            float iw = l0 * a.iw + l1 * b.iw + l2 * c.iw;
            if (iw <= 0) continue;
            float z = 1.0f / iw;
            if (z >= zbuf[idx]) continue;
            float u = (l0 * a.u + l1 * b.u + l2 * c.u) / iw;
            float v = (l0 * a.v + l1 * b.v + l2 * c.v) / iw;
            u -= floorf(u); v -= floorf(v);
            float light = (l0 * a.light + l1 * b.light + l2 * c.light);
            int lod = lod_lookup(z);
            int w = MIPW[lod];
            int tu = (int)(u * w); if (tu >= w) tu = w - 1;
            int tv = (int)(v * w); if (tv >= w) tv = w - 1;
            const unsigned char *t = &MIP[tex][lod][(tv * w + tu) * 4];
            if (t[3] < 100) continue;
            float a8 = t[3] * (1.0f / 255.0f);
            float r = t[0] * (1.0f / 255.0f) * tint.x * light;
            float g = t[1] * (1.0f / 255.0f) * tint.y * light;
            float bl = t[2] * (1.0f / 255.0f) * tint.z * light;
            (void)a8;
            float fog = fog_lookup(z);
            r = mixf(r, fogColor.x, fog); g = mixf(g, fogColor.y, fog); bl = mixf(bl, fogColor.z, fog);
            unsigned char *o = &cbuf[idx * 3];
            o[0] = (unsigned char)(clampf(r, 0, 1) * 255);
            o[1] = (unsigned char)(clampf(g, 0, 1) * 255);
            o[2] = (unsigned char)(clampf(bl, 0, 1) * 255);
            zbuf[idx] = z;
            if (depthOut) depthOut[idx] = z;
        }
    }
}

static void emit_quad(Vec3 wp[4], float uv[4][2], int tex, Vec3 n, float ao[4], Vec3 tintMul){
    Vec3 cam[4];
    for (int i = 0; i < 4; i++){
        Vec3 d = vsub(wp[i], curCam.pos);
        cam[i] = v3(vdot(d, camR), vdot(d, camU), vdot(d, camF));
    }
    float ndl = fmaxf(0.0f, vdot(n, vnorm(sunDir)));
    float skyf = 0.50f + 0.50f * fmaxf(0.0f, n.y);
    Vec3 tint;
    tint.x = (ambColor.x * (0.55f + 0.75f * skyf) + sunColor.x * (0.18f + 0.82f * ndl)) * tintMul.x;
    tint.y = (ambColor.y * (0.55f + 0.75f * skyf) + sunColor.y * (0.18f + 0.82f * ndl)) * tintMul.y;
    tint.z = (ambColor.z * (0.55f + 0.75f * skyf) + sunColor.z * (0.18f + 0.82f * ndl)) * tintMul.z;
    tint.x = clampf(tint.x, 0.05f, 3.0f);
    tint.y = clampf(tint.y, 0.05f, 3.0f);
    tint.z = clampf(tint.z, 0.05f, 3.0f);

    float nearz = 0.06f;
    int behind = 0;
    for (int i = 0; i < 4; i++) if (cam[i].z < nearz) behind++;
    if (behind == 4) return;
    Vec3 poly[8]; float pu[8], pv[8], pl[8];
    int np = 0;
    for (int i = 0; i < 4; i++){
        Vec3 A = cam[i], B = cam[(i + 1) & 3];
        float aa = A.z - nearz, bb = B.z - nearz;
        if (aa >= 0){ poly[np] = A; pu[np] = uv[i][0]; pv[np] = uv[i][1]; pl[np] = ao[i]; np++; }
        if ((aa >= 0) != (bb >= 0)){
            float tt = aa / (aa - bb);
            poly[np] = vadd(A, vmul(vsub(B, A), tt));
            pu[np] = mixf(uv[i][0], uv[(i + 1) & 3][0], tt);
            pv[np] = mixf(uv[i][1], uv[(i + 1) & 3][1], tt);
            pl[np] = mixf(ao[i], ao[(i + 1) & 3], tt);
            np++;
        }
        if (np >= 8) break;
    }
    if (np < 3) return;
    SVtx sv[8];
    for (int i = 0; i < np; i++){
        float iw = 1.0f / poly[i].z;
        float sx = (poly[i].x * iw) / camTanX;
        float sy = (poly[i].y * iw) / camTanY;
        sv[i].x = (sx * 0.5f + 0.5f) * FBW;
        sv[i].y = (0.5f - sy * 0.5f) * FBH;
        sv[i].iw = iw;
        sv[i].u = pu[i] * iw;
        sv[i].v = pv[i] * iw;
        sv[i].light = pl[i];
        sv[i].z = poly[i].z;
    }
    for (int i = 1; i + 1 < np; i++) raster_tri(sv[0], sv[i], sv[i + 1], tex, tint);
}

/* ================================================================== */
/* character skins                                                    */
/* ================================================================== */
#define NSKIN 14
#define SK_HEAD_FRONT 0
#define SK_HEAD_SIDE  1
#define SK_HEAD_TOP   2
#define SK_BODY_FRONT 3
#define SK_BODY_SIDE  4
#define SK_ARM        5
#define SK_LEG        6
static int SKINBASE = T_NTEX;      /* first texture index for skins */

typedef struct {
    float c1[3], c2[3], c3[3];     /* primary / secondary / accent */
    int face;                      /* face style */
    int pattern;                   /* body pattern */
    int hat;                       /* hat colour index or -1 */
} SkinDef;

static SkinDef skins[NSKIN];

static void sk_set(int tex, int x, int y, float r, float g, float b){
    unsigned char *p = &TEX[tex][(y * 16 + x) * 4];
    p[0] = (unsigned char)(clampf(r, 0, 1) * 255);
    p[1] = (unsigned char)(clampf(g, 0, 1) * 255);
    p[2] = (unsigned char)(clampf(b, 0, 1) * 255);
    p[3] = 255;
}

static void gen_skins(void){
    /* 0 ninja: black with white mask */
    skins[0] = (SkinDef){{0.10f, 0.10f, 0.12f}, {0.87f, 0.87f, 0.88f}, {0.55f, 0.10f, 0.12f}, 0, 1, -1};
    /* 1 checker guy: white head w/ red cap, checkered shirt, blue sleeves, red trousers */
    skins[1] = (SkinDef){{0.92f, 0.90f, 0.86f}, {0.14f, 0.20f, 0.62f}, {0.75f, 0.13f, 0.13f}, 1, 2, 0};
    /* 2 demon: black body, red emblem, glowing eyes */
    skins[2] = (SkinDef){{0.07f, 0.07f, 0.08f}, {0.68f, 0.10f, 0.10f}, {0.16f, 0.16f, 0.18f}, 2, 3, -1};
    /* 3 white hood / monk */
    skins[3] = (SkinDef){{0.90f, 0.90f, 0.88f}, {0.78f, 0.78f, 0.75f}, {0.10f, 0.10f, 0.10f}, 3, 0, -1};
    /* 4 purple hoodie villain */
    skins[4] = (SkinDef){{0.32f, 0.16f, 0.52f}, {0.24f, 0.12f, 0.40f}, {0.55f, 0.35f, 0.75f}, 4, 0, -1};
    /* 5 king: white robe with gold */
    skins[5] = (SkinDef){{0.93f, 0.91f, 0.85f}, {0.85f, 0.68f, 0.18f}, {0.55f, 0.45f, 0.30f}, 3, 4, -1};
    /* 6 diamond armour blue */
    skins[6] = (SkinDef){{0.24f, 0.45f, 0.78f}, {0.18f, 0.32f, 0.62f}, {0.55f, 0.80f, 0.95f}, 5, 5, -1};
    /* 7 red/blue skin (Suor-Huo) */
    skins[7] = (SkinDef){{0.62f, 0.12f, 0.12f}, {0.15f, 0.22f, 0.55f}, {0.85f, 0.72f, 0.55f}, 6, 2, -1};
    /* 8 aqua player */
    skins[8] = (SkinDef){{0.35f, 0.72f, 0.78f}, {0.20f, 0.45f, 0.55f}, {0.90f, 0.90f, 0.92f}, 6, 0, -1};
    /* 9-13 background players */
    skins[9]  = (SkinDef){{0.55f, 0.20f, 0.10f}, {0.20f, 0.20f, 0.22f}, {0.85f, 0.70f, 0.50f}, 6, 0, -1};
    skins[10] = (SkinDef){{0.20f, 0.45f, 0.20f}, {0.12f, 0.28f, 0.12f}, {0.85f, 0.70f, 0.50f}, 6, 0, -1};
    skins[11] = (SkinDef){{0.85f, 0.65f, 0.15f}, {0.45f, 0.30f, 0.10f}, {0.85f, 0.70f, 0.50f}, 6, 0, -1};
    skins[12] = (SkinDef){{0.30f, 0.30f, 0.35f}, {0.15f, 0.15f, 0.18f}, {0.80f, 0.62f, 0.45f}, 6, 0, -1};
    skins[13] = (SkinDef){{0.75f, 0.35f, 0.55f}, {0.40f, 0.15f, 0.30f}, {0.88f, 0.72f, 0.55f}, 6, 0, -1};

    for (int s = 0; s < NSKIN; s++){
        SkinDef *d = &skins[s];
        int b = SKINBASE + s * 7;
        for (int part = 0; part < 7; part++){
            int tex = b + part;
            for (int y = 0; y < 16; y++) for (int x = 0; x < 16; x++){
                float n = gridrnd(x + s * 13, y + part * 7, s * 5 + part);
                float r = d->c1[0], g = d->c1[1], bl = d->c1[2];
                float shade = 0.94f + 0.10f * n;
                if (part == SK_HEAD_FRONT){
                    r = d->c3[0]; g = d->c3[1]; bl = d->c3[2];   /* skin tone face */
                    if (d->face == 0){ /* ninja mask */
                        r = d->c2[0]; g = d->c2[1]; bl = d->c2[2];
                        if (y > 3 && y < 8){ /* mask band with visor */
                            r = 0.18f; g = 0.20f; bl = 0.24f;
                            if ((y == 4 || y == 6) && (x == 3 || x == 4 || x == 11 || x == 12)){ r = 0.75f; g = 0.88f; bl = 0.95f; }
                        }
                        if (y < 3){ r = 0.10f; g = 0.10f; bl = 0.12f; }
                        if (y > 11){ r = d->c1[0]; g = d->c1[1]; bl = d->c1[2]; }
                    } else if (d->face == 1){ /* human */
                        if (y < 4){ r = d->c2[0]; g = d->c2[1]; bl = d->c2[2]; } /* cap */
                        if (y >= 4 && y < 6 && (x == 3 || x == 4 || x == 11 || x == 12)){ r = 0.15f; g = 0.15f; bl = 0.18f; }
                        if (y == 7 && x > 2 && x < 13){ r = 0.72f; g = 0.55f; bl = 0.42f; }
                        if (y > 5 && y < 8 && (x == 2 || x == 13)){ r = 0.86f; g = 0.86f; bl = 0.86f; }
                    } else if (d->face == 2 || d->face == 4){ /* hood shadow, glowing eyes */
                        if (y < 5){ r = d->c2[0]; g = d->c2[1]; bl = d->c2[2]; }
                        if (y >= 5 && y <= 11){ r = 0.03f; g = 0.03f; bl = 0.03f; }
                        if ((y == 7 || y == 8) && (x == 3 || x == 4 || x == 11 || x == 12)){
                            r = 0.95f; g = d->face == 2 ? 0.25f : 0.95f; bl = d->face == 2 ? 0.20f : 0.55f;
                        }
                        if (y > 11){ r = d->c1[0]; g = d->c1[1]; bl = d->c1[2]; }
                    } else if (d->face == 3){ /* hooded monk */
                        if (y < 6 || x < 3 || x > 12){ r = d->c1[0] * 0.96f; g = d->c1[1] * 0.96f; bl = d->c1[2] * 0.96f; }
                        else { r = 0.18f; g = 0.16f; bl = 0.15f; }
                        if (y > 12){ r = d->c1[0]; g = d->c1[1]; bl = d->c1[2]; }
                    } else if (d->face == 5){ /* helmet visor */
                        if (y < 6){ r = d->c3[0]; g = d->c3[1]; bl = d->c3[2]; }
                        else if (y < 10){ r = 0.06f; g = 0.10f; bl = 0.18f; }
                        else { r = d->c1[0]; g = d->c1[1]; bl = d->c1[2]; }
                    } else { /* plain human */
                        if (y == 5 && (x == 4 || x == 11)){ r = 0.12f; g = 0.12f; bl = 0.14f; }
                        if (y == 9 && x > 4 && x < 11){ r = 0.55f; g = 0.35f; bl = 0.30f; }
                    }
                } else if (part == SK_HEAD_SIDE || part == SK_HEAD_TOP){
                    r = (d->face == 0 ? d->c2[0] : d->c1[0]);
                    g = (d->face == 0 ? d->c2[1] : d->c1[1]);
                    bl = (d->face == 0 ? d->c2[2] : d->c1[2]);
                    if (d->face == 0 && part == SK_HEAD_SIDE){ r *= 0.9f; g *= 0.9f; bl *= 0.9f; }
                    if (d->face == 1 && part == SK_HEAD_TOP){ r = d->c3[0]; g = d->c3[1]; bl = d->c3[2]; }
                } else if (part == SK_BODY_FRONT || part == SK_BODY_SIDE){
                    if (d->pattern == 1){ /* checker (red/white) */
                        int chk = ((x / 4) + (y / 4)) & 1;
                        if (chk){ r = 0.72f; g = 0.12f; bl = 0.12f; } else { r = 0.10f; g = 0.10f; bl = 0.10f; }
                    } else if (d->pattern == 2){ /* jacket with sleeves */
                        if (x < 2 || x > 13){ r = d->c2[0]; g = d->c2[1]; bl = d->c2[2]; }
                        else { r = d->c1[0] * 0.9f; g = d->c1[1] * 0.9f; bl = d->c1[2] * 0.9f; }
                        if (part == SK_BODY_FRONT && y > 4 && y < 8 && x > 6 && x < 9){ r = d->c3[0]; g = d->c3[1]; bl = d->c3[2]; }
                    } else if (d->pattern == 3){ /* black with red emblem */
                        r = 0.06f; g = 0.06f; bl = 0.07f;
                        if (part == SK_BODY_FRONT){
                            int dx = abs(x - 8), dy = abs(y - 6);
                            if (dx < 2 && dy < 5){ r = 0.62f; g = 0.08f; bl = 0.08f; }
                            if (dx < 5 && dy < 2){ r = 0.62f; g = 0.08f; bl = 0.08f; }
                        }
                    } else if (d->pattern == 4 && part == SK_BODY_FRONT){ /* robe w/ gold trim */
                        if (y < 3 || x < 3 || x > 12){ r = d->c2[0]; g = d->c2[1]; bl = d->c2[2]; }
                    } else if (d->pattern == 5){ /* armour plates */
                        if (y % 5 == 0 || x < 2 || x > 13){ r = d->c2[0]; g = d->c2[1]; bl = d->c2[2]; }
                    }
                } else if (part == SK_ARM){
                    if (d->pattern == 2){ /* blue sleeves then skin forearm */
                        if (y < 4){ r = d->c3[0] * 0.9f; g = d->c3[1] * 0.9f; bl = d->c3[2] * 0.9f; }
                        else if (y < 10){ r = d->c2[0]; g = d->c2[1]; bl = d->c2[2]; }
                        else { r = 0.80f; g = 0.62f; bl = 0.45f; }
                    } else if (d->pattern == 1 || d->pattern == 3){ r = d->c1[0] * 0.7f; g = d->c1[1] * 0.7f; bl = d->c1[2] * 0.7f; }
                } else if (part == SK_LEG){
                    if (d->pattern == 1){ /* red trousers, checker */
                        int chk = ((x / 5) + (y / 6)) & 1;
                        r = chk ? 0.66f : 0.55f; g = 0.10f; bl = 0.10f;
                    } else if (d->pattern == 3){ r = 0.08f; g = 0.08f; bl = 0.09f; }
                    else { r = d->c2[0] * 0.85f; g = d->c2[1] * 0.85f; bl = d->c2[2] * 0.85f; }
                }
                sk_set(tex, x, y, r * shade, g * shade, bl * shade);
            }
            build_mip(tex);
        }
    }
}

/* ================================================================== */
/* transform helpers                                                  */
/* ================================================================== */
typedef struct { float m[3][3]; Vec3 o; } Xform;

static Xform xf_make(Vec3 origin, float yaw, float pitch, float roll, float scale){
    float cy = cosf(yaw), sy = sinf(yaw);
    float cp = cosf(pitch), sp = sinf(pitch);
    float cr = cosf(roll), sr = sinf(roll);
    Xform t;
    /* yaw around Y, pitch around X, roll around Z; scale applied first */
    float R[3][3] = {
        {cy, 0, sy},
        {0, 1, 0},
        {-sy, 0, cy}};
    float P[3][3] = {
        {1, 0, 0},
        {0, cp, -sp},
        {0, sp, cp}};
    float L[3][3] = {
        {cr, -sr, 0},
        {sr, cr, 0},
        {0, 0, 1}};
    for (int i = 0; i < 3; i++) for (int j = 0; j < 3; j++){
        float s = 0;
        for (int k = 0; k < 3; k++) s += R[i][k] * P[k][j];
        t.m[i][j] = s * scale;
    }
    float tmp[3][3];
    for (int i = 0; i < 3; i++) for (int j = 0; j < 3; j++){
        float s = 0;
        for (int k = 0; k < 3; k++) s += L[i][k] * t.m[k][j];
        tmp[i][j] = s;
    }
    memcpy(t.m, tmp, sizeof(tmp));
    t.o = origin;
    return t;
}
static inline Vec3 xf_pt(Xform t, Vec3 p){
    return v3(t.o.x + t.m[0][0] * p.x + t.m[0][1] * p.y + t.m[0][2] * p.z,
              t.o.y + t.m[1][0] * p.x + t.m[1][1] * p.y + t.m[1][2] * p.z,
              t.o.z + t.m[2][0] * p.x + t.m[2][1] * p.y + t.m[2][2] * p.z);
}
static inline Vec3 xf_normal(Xform t, Vec3 n){
    return vnorm(v3(t.m[0][0] * n.x + t.m[0][1] * n.y + t.m[0][2] * n.z,
                    t.m[1][0] * n.x + t.m[1][1] * n.y + t.m[1][2] * n.z,
                    t.m[2][0] * n.x + t.m[2][1] * n.y + t.m[2][2] * n.z));
}

/* emit an axis-aligned cuboid in model space, transformed by xf */
static void emit_cube(Xform xf, Vec3 c, Vec3 h, const int tex[6], Vec3 tintMul){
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
    for (int f = 0; f < 6; f++){
        Vec3 wp[4];
        for (int i = 0; i < 4; i++) wp[i] = xf_pt(xf, v3(c.x + base[f][i].x, c.y + base[f][i].y, c.z + base[f][i].z));
        float ao[4] = {1, 1, 1, 1};
        Vec3 n = xf_normal(xf, norms[f]);
        emit_quad(wp, (f == 2 || f == 3) ? tuv : auv, tex[f], n, ao, tintMul);
    }
}

/* ================================================================== */
/* actors                                                             */
/* ================================================================== */
typedef struct {
    float x, y, z;
    float yaw;
    float scale;
    int skin;
    float phase;
    int pose;        /* 0 idle, 1 walk, 2 fight, 3 arms out */
    float headYaw;
    int item;        /* 0 none, 1 sword, 2 shield, 3 sword raised */
    int crown;
    int cape;
    float lean;
} Actor;

static Vec3 actorTint = {1, 1, 1};

static void draw_actor(const Actor *a){
    float s = (1.0f / 16.0f) * 1.75f * a->scale / 2.0f;  /* half-block units: 32 model px -> 1.75 blocks */
    float s2 = s * 2.0f;
    Vec3 rootPos = v3(a->x, a->y, a->z);
    Xform root = xf_make(rootPos, a->yaw, 0, 0, 1.0f);
    int base = SKINBASE + a->skin * 7;
    int texBody[6] = {base + SK_BODY_SIDE, base + SK_BODY_SIDE, base + SK_BODY_SIDE,
                      base + SK_BODY_SIDE, base + SK_BODY_FRONT, base + SK_BODY_SIDE};
    int texHead[6] = {base + SK_HEAD_SIDE, base + SK_HEAD_SIDE, base + SK_HEAD_TOP,
                      base + SK_HEAD_SIDE, base + SK_HEAD_FRONT, base + SK_HEAD_SIDE};
    int texArm[6] = {base + SK_ARM, base + SK_ARM, base + SK_ARM, base + SK_ARM, base + SK_ARM, base + SK_ARM};
    int texLeg[6] = {base + SK_LEG, base + SK_LEG, base + SK_LEG, base + SK_LEG, base + SK_LEG, base + SK_LEG};

    float t = a->phase;
    float swing = 0, armSwing = 0;
    if (a->pose == 1){ swing = sinf(t) * 0.62f; armSwing = -sinf(t) * 0.55f; }
    else if (a->pose == 2){ swing = 0.14f; armSwing = 0.0f; }
    float bob = (a->pose == 1) ? fabsf(sinf(t)) * 0.025f : sinf(t * 0.55f) * 0.006f;

    /* legs */
    for (int i = 0; i < 2; i++){
        float sx = (i == 0) ? -2.0f : 2.0f;
        float ang = (i == 0) ? swing : -swing;
        Vec3 hip = xf_pt(root, v3(sx * s, 12 * s + bob, 0));
        Xform lx = xf_make(hip, a->yaw, ang, 0, 1.0f);
        Vec3 c = xf_pt(lx, v3(0, -6 * s, 0));
        Xform lc = xf_make(c, a->yaw, ang, 0, 1.0f);
        emit_cube(lc, v3(0, 0, 0), v3(2 * s, 6 * s, 2 * s), texLeg, actorTint);
    }
    /* torso */
    Vec3 bodyC = xf_pt(root, v3(0, 18 * s + bob, 0));
    Xform bx = xf_make(bodyC, a->yaw, a->lean, 0, 1.0f);
    emit_cube(bx, v3(0, 0, 0), v3(4 * s, 6 * s, 2 * s), texBody, actorTint);
    /* head */
    Vec3 headC = xf_pt(root, v3(0, 29 * s + bob, 0));
    Xform hx = xf_make(headC, a->yaw + a->headYaw, 0, 0, 1.0f);
    emit_cube(hx, v3(0, 0, 0), v3(4 * s, 4 * s, 4 * s), texHead, actorTint);
    if (a->crown){
        int gold[6] = {T_LAMP, T_LAMP, T_LAMP, T_LAMP, T_LAMP, T_LAMP};
        Vec3 cc = xf_pt(root, v3(0, 33.4f * s + bob, 0));
        Xform cx = xf_make(cc, a->yaw, 0, 0, 1.0f);
        emit_cube(cx, v3(0, 0, 0), v3(4.3f * s, 0.7f * s, 4.3f * s), gold, v3(1.35f, 1.2f, 0.65f));
        for (int i = 0; i < 4; i++){
            float px = (i == 0 ? -4.2f : i == 1 ? 4.2f : 0) * s;
            float pz = (i == 2 ? -4.2f : i == 3 ? 4.2f : 0) * s;
            Vec3 pp = xf_pt(root, v3(px, 34.8f * s + bob, pz));
            Xform sp = xf_make(pp, a->yaw, 0, 0, 1.0f);
            emit_cube(sp, v3(0, 0, 0), v3(0.9f * s, 1.5f * s, 0.9f * s), gold, v3(1.35f, 1.2f, 0.65f));
        }
    }
    if (a->cape){
        int capeTex[6] = {T_WOOL_RED, T_WOOL_RED, T_WOOL_RED, T_WOOL_RED, T_WOOL_RED, T_WOOL_RED};
        Vec3 cp = xf_pt(root, v3(0, 18 * s + bob, -2.4f * s));
        Xform cx = xf_make(cp, a->yaw, 0.10f, 0, 1.0f);
        emit_cube(cx, v3(0, 0, 0), v3(4.0f * s, 8 * s, 0.4f * s), capeTex, actorTint);
    }
    /* arms */
    for (int i = 0; i < 2; i++){
        float sx = (i == 0) ? -6.0f : 6.0f;
        float ang = (i == 0) ? -armSwing : armSwing;
        if (a->pose == 2) ang = (i == 0) ? -0.60f : 0.60f;
        if (a->pose == 3) ang = (i == 0) ? -1.35f : 1.35f;
        if (i == 1 && a->item >= 1) ang = (a->item == 3) ? -2.45f : -1.05f;
        Vec3 sh = xf_pt(root, v3(sx * s, 22 * s + bob, 0));
        Xform ax = xf_make(sh, a->yaw, ang, 0, 1.0f);
        Vec3 ac = xf_pt(ax, v3(0, -6 * s, 0));
        Xform acx = xf_make(ac, a->yaw, ang, 0, 1.0f);
        emit_cube(acx, v3(0, 0, 0), v3(2 * s, 6 * s, 2 * s), texArm, actorTint);
        if (i == 1 && a->item >= 1){
            Vec3 hand = xf_pt(ax, v3(0, -12 * s, 0));
            Xform sxo = xf_make(hand, a->yaw, ang + 1.30f, 0, 1.0f);
            int swd[6] = {T_IRON, T_IRON, T_IRON, T_IRON, T_IRON, T_IRON};
            int guard[6] = {T_DARKWOOD, T_DARKWOOD, T_DARKWOOD, T_DARKWOOD, T_DARKWOOD, T_DARKWOOD};
            Vec3 bladeC = xf_pt(sxo, v3(0, 7 * s2 * 0.5f, 0));
            Xform bxf = xf_make(bladeC, a->yaw, ang + 1.30f, 0, 1.0f);
            emit_cube(bxf, v3(0, 0, 0), v3(0.8f * s, 7 * s, 0.35f * s), swd, v3(1.02f, 1.04f, 1.10f));
            Vec3 guardC = xf_pt(sxo, v3(0, -0.4f * s, 0));
            Xform gxf = xf_make(guardC, a->yaw, ang + 1.30f, 0, 1.0f);
            emit_cube(gxf, v3(0, 0, 0), v3(2.6f * s, 0.6f * s, 0.8f * s), guard, actorTint);
            Vec3 gripC = xf_pt(sxo, v3(0, -2 * s, 0));
            Xform grx = xf_make(gripC, a->yaw, ang + 1.30f, 0, 1.0f);
            emit_cube(grx, v3(0, 0, 0), v3(0.7f * s, 1.4f * s, 0.7f * s), guard, actorTint);
        }
    }
}

/* ================================================================== */
/* post processing                                                    */
/* ================================================================== */
static void post_process(unsigned char *img, int w, int h, float blurAmt){
    static float *tmp = NULL;
    static int tw = 0, th = 0;
    if (blurAmt > 0.01f){
        if (tw != w || th != h){ tmp = realloc(tmp, sizeof(float) * w * h * 3); tw = w; th = h; }
        for (int i = 0; i < w * h * 3; i++) tmp[i] = img[i] * (1.0f / 255.0f);
        int rad = (int)(blurAmt * 18.0f);
        if (rad < 1) rad = 1;
        /* two-pass box blur, 3 iterations => gaussian-ish */
        static float *line = NULL;
        line = realloc(line, sizeof(float) * (w > h ? w : h) * 3);
        for (int it = 0; it < 3; it++){
            /* horizontal */
            for (int y = 0; y < h; y++){
                for (int x = 0; x < w; x++){
                    float acc[3] = {0, 0, 0};
                    int cnt = 0;
                    for (int k = -rad; k <= rad; k++){
                        int xx = x + k; if (xx < 0) xx = 0; if (xx >= w) xx = w - 1;
                        const float *p = &tmp[(y * w + xx) * 3];
                        acc[0] += p[0]; acc[1] += p[1]; acc[2] += p[2]; cnt++;
                    }
                    float *o = &line[x * 3];
                    o[0] = acc[0] / cnt; o[1] = acc[1] / cnt; o[2] = acc[2] / cnt;
                }
                memcpy(&tmp[y * w * 3], line, sizeof(float) * w * 3);
            }
            /* vertical */
            for (int x = 0; x < w; x++){
                for (int y = 0; y < h; y++){
                    float acc[3] = {0, 0, 0};
                    int cnt = 0;
                    for (int k = -rad; k <= rad; k++){
                        int yy = y + k; if (yy < 0) yy = 0; if (yy >= h) yy = h - 1;
                        const float *p = &tmp[(yy * w + x) * 3];
                        acc[0] += p[0]; acc[1] += p[1]; acc[2] += p[2]; cnt++;
                    }
                    float *o = &line[y * 3];
                    o[0] = acc[0] / cnt; o[1] = acc[1] / cnt; o[2] = acc[2] / cnt;
                }
                for (int y = 0; y < h; y++){
                    tmp[(y * w + x) * 3 + 0] = line[y * 3 + 0];
                    tmp[(y * w + x) * 3 + 1] = line[y * 3 + 1];
                    tmp[(y * w + x) * 3 + 2] = line[y * 3 + 2];
                }
            }
        }
        for (int i = 0; i < w * h * 3; i++) img[i] = (unsigned char)(clampf(tmp[i], 0, 1) * 255);
    }
    float cx = w * 0.5f, cy = h * 0.5f;
    float invr = 1.0f / (0.5f * w);
    for (int y = 0; y < h; y++){
        for (int x = 0; x < w; x++){
            int idx = (y * w + x) * 3;
            float r = img[idx + 0] / 255.0f, g = img[idx + 1] / 255.0f, b = img[idx + 2] / 255.0f;
            r *= exposure; g *= exposure; b *= exposure;
            /* gentle S-curve contrast */
            r = r + 0.14f * (r - 0.45f) * (1.0f - r) * 2.0f;
            g = g + 0.14f * (g - 0.45f) * (1.0f - g) * 2.0f;
            b = b + 0.14f * (b - 0.45f) * (1.0f - b) * 2.0f;
            float l = 0.2126f * r + 0.7152f * g + 0.0722f * b;
            r = l + (r - l) * satBoost;
            g = l + (g - l) * satBoost;
            b = l + (b - l) * satBoost;
            /* warm highlights, cool shadows */
            float wgt = smoothstepf(0.35f, 1.0f, l);
            r += 0.045f * wgt; g += 0.020f * wgt; b -= 0.020f * wgt;
            float cw = 1.0f - smoothstepf(0.0f, 0.45f, l);
            b += 0.030f * cw; r -= 0.012f * cw;
            /* vignette */
            float dx = (x - cx) * invr, dy = (y - cy) * invr * (h / (float)w) * (w / (float)h);
            float d = sqrtf(dx * dx + dy * dy * 0.85f);
            float vig = 1.0f - vignetteAmt * smoothstepf(0.55f, 1.45f, d);
            r *= vig; g *= vig; b *= vig;
            img[idx + 0] = (unsigned char)(clampf(r, 0, 1) * 255);
            img[idx + 1] = (unsigned char)(clampf(g, 0, 1) * 255);
            img[idx + 2] = (unsigned char)(clampf(b, 0, 1) * 255);
        }
    }
}

/* ================================================================== */
/* frame render                                                       */
/* ================================================================== */
static void setup_camera(Camera c){
    curCam = c;
    camF = vnorm(vsub(c.target, c.pos));
    Vec3 worldUp = v3(0, 1, 0);
    if (fabsf(camF.y) > 0.995f) worldUp = v3(0, 0, -1);
    camR = vnorm(vcross(camF, worldUp));
    camU = vcross(camR, camF);
    if (fabsf(c.roll) > 1e-5f){
        float cr = cosf(c.roll), sr = sinf(c.roll);
        Vec3 r2 = vadd(vmul(camR, cr), vmul(camU, sr));
        Vec3 u2 = vadd(vmul(camU, cr), vmul(camR, -sr));
        camR = r2; camU = u2;
    }
    camTanY = tanf(c.fov * 0.5f * (float)M_PI / 180.0f);
    camTanX = camTanY * (float)FBW / (float)FBH;
    camNowX = c.pos.x; camNowZ = c.pos.z;
    build_fog_table();
}

static void clear_frame(void){
    for (int y = 0; y < FBH; y += 2){
        for (int x = 0; x < FBW; x += 2){
            float c[3];
            int idx = y * FBW + x;
            {
                /* checkerboard sampling keeps cloud edges crisp */
                sky_pixel(x, y, c);
                unsigned char r8 = (unsigned char)(clampf(c[0], 0, 1) * 255);
                unsigned char g8 = (unsigned char)(clampf(c[1], 0, 1) * 255);
                unsigned char b8 = (unsigned char)(clampf(c[2], 0, 1) * 255);
                for (int dy = 0; dy < 2; dy++) for (int dx = 0; dx < 2; dx++){
                    int i2 = idx + dy * FBW + dx;
                    if (y + dy >= FBH || x + dx >= FBW) continue;
                    cbuf[i2 * 3 + 0] = r8; cbuf[i2 * 3 + 1] = g8; cbuf[i2 * 3 + 2] = b8;
                    zbuf[i2] = 1e9f;
                }
            }
        }
    }
    /* fill the odd rows/cols edges (last row/col if odd size) */
    if (FBW & 1){
        for (int y = 0; y < FBH; y++){
            int i0 = (y * FBW + FBW - 2), i1 = (y * FBW + FBW - 1);
            for (int k = 0; k < 3; k++) cbuf[i1 * 3 + k] = cbuf[i0 * 3 + k];
            zbuf[i1] = 1e9f;
        }
    }
    if (FBH & 1){
        for (int x = 0; x < FBW; x++){
            int i0 = ((FBH - 2) * FBW + x), i1 = ((FBH - 1) * FBW + x);
            for (int k = 0; k < 3; k++) cbuf[i1 * 3 + k] = cbuf[i0 * 3 + k];
            zbuf[i1] = 1e9f;
        }
    }
}

static int faces_drawn = 0;

static void draw_static_faces(void){
    Vec3 white = v3(1, 1, 1);
    faces_drawn = 0;
    for (int i = 0; i < nfaces; i++){
        Face *f = &faces[i];
        Vec3 wp[4];
        float uv[4][2];
        float minx = 1e9f, maxx = -1e9f, minz = 1e9f, maxz = -1e9f;
        for (int k = 0; k < 4; k++){
            wp[k] = v3(f->p[k][0], f->p[k][1], f->p[k][2]);
            uv[k][0] = f->u[k]; uv[k][1] = f->v[k];
        }
        /* cheap distance / behind test */
        Vec3 c = vmul(vadd(vadd(wp[0], wp[1]), vadd(wp[2], wp[3])), 0.25f);
        Vec3 d = vsub(c, curCam.pos);
        if (vdot(d, camF) < -3.0f) continue;
        if (vdot(d, d) > 260.0f * 260.0f) continue;
        for (int k = 0; k < 4; k++){
            Vec3 dd = vsub(wp[k], curCam.pos);
            float z = vdot(dd, camF);
            if (z < minz) minz = z;
            if (z > maxz) maxz = z;
            float sx = vdot(dd, camR) / (z > 0.1f ? z : 0.1f);
            if (sx < minx) minx = sx;
            if (sx > maxx) maxx = sx;
        }
        if (maxz < 0.15f) continue;
        float lim = camTanX + 0.6f;
        if (minx > lim || maxx < -lim) continue;
        (void)minz;
        emit_quad(wp, uv, f->tex, v3(f->nx, f->ny, f->nz), f->ao, white);
        faces_drawn++;
    }
}

/* dynamic face collection is done straight through emit_quad */

static void render_frame_to(unsigned char *img, Camera cam, float blurAmt){
    setup_camera(cam);
    clear_frame();
    draw_static_faces();
    post_process(cbuf, FBW, FBH, blurAmt);
    memcpy(img, cbuf, (size_t)FBW * FBH * 3);
}

/* ================================================================== */
/* timeline                                                           */
/* ================================================================== */
static void lerp_cam(Camera *c, Camera a, Camera b, float t){
    c->pos = vadd(a.pos, vmul(vsub(b.pos, a.pos), t));
    c->target = vadd(a.target, vmul(vsub(b.target, a.target), t));
    c->fov = mixf(a.fov, b.fov, t);
    c->roll = mixf(a.roll, b.roll, t);
}

static void set_day_light(void){
    sunDir = vnorm(v3(0.42f, 0.66f, 0.24f));
    sunColor = v3(1.00f, 0.95f, 0.84f);
    ambColor = v3(0.42f, 0.50f, 0.62f);
    fogColor = v3(0.70f, 0.80f, 0.93f);
    fogDensity = 0.0042f;
    skyTop = v3(0.33f, 0.55f, 0.88f);
    skyHorizon = v3(0.70f, 0.84f, 0.96f);
    exposure = 1.0f; satBoost = 1.15f; vignetteAmt = 0.30f; skyCloudAmt = 1.0f;
}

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
    float worldH = 0.23f;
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
    int texHand[6] = {T_HAND, T_HAND, T_HAND, T_HAND, T_HAND, T_HAND};
    Vec3 tint = v3(1.02f, 1.02f, 1.05f);
    float roll = 0.42f + swing;
    emit_cube_cam(v3(0.58f, -0.66f + bob, 1.02f), v3(0.062f, 0.24f, 0.062f), texArm, tint, roll);
    emit_cube_cam(v3(0.475f, -0.425f + bob, 1.02f), v3(0.072f, 0.070f, 0.095f), texHand, tint, roll);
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
    exposure = 1.02f; satBoost = 1.07f; vignetteAmt = 0.28f; skyCloudAmt = 1.0f;
}
static void lighting_golden(void){
    sunDir = vnorm(v3(-0.42f, 0.42f, 0.44f));
    sunColor = v3(1.00f, 0.82f, 0.58f);
    ambColor = v3(0.40f, 0.46f, 0.58f);
    fogColor = v3(0.80f, 0.78f, 0.78f);
    fogDensity = 0.0045f;
    skyTop = v3(0.36f, 0.52f, 0.80f);
    skyHorizon = v3(0.86f, 0.83f, 0.80f);
    exposure = 1.04f; satBoost = 1.10f; vignetteAmt = 0.32f; skyCloudAmt = 1.0f;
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
    Vec3 a = v3(69.9f, 36.05f, 100.4f), b = v3(71.0f, 35.95f, 99.3f);
    Vec3 ta = v3(70.7f, 36.10f, 96.6f), tb = v3(71.6f, 36.05f, 95.6f);
    c = cam_of(vlerp(a, b, ease_io(p)), vlerp(ta, tb, ease_io(p)), 60.0f - 3.0f * p);
    c.pos.x += shake(t, 1); c.pos.y += shake(t, 2);
    c.target.x += shake(t, 3) * 2;
    add_actor(68.0f, 34, 97.2f, 0.26f, 0, (float)t * 1.2f, 0, 0, 0, 0);
    add_actor(72.6f, 34, 96.6f, -0.22f, 1, (float)t * 1.0f + 1.0f, 0, 0, 0, 0);
    add_actor(65.0f, 34, 94.6f, 0.44f, 2, (float)t * 0.9f + 2.0f, 0, 1, 0, 0);
    add_actor(75.8f, 34, 94.2f, -0.36f, 3, (float)t * 1.1f + 3.0f, 0, 0, 0, 0);
    add_actor(70.2f, 34, 91.6f, 0.10f, 4, (float)t * 1.3f + 0.4f, 0, 1, 0, 0);
    add_actor(79.0f, 34, 92.2f, -0.50f, 5, (float)t * 0.8f, 0, 0, 1, 1);
    add_actor(61.0f, 34, 97.6f, 1.0f, 9, (float)t, 1, 0, 0, 0);
    add_actor(79.5f, 34, 98.2f, -1.0f, 10, (float)t + 2, 1, 0, 0, 0);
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
    Camera c = cam_of(v3(66.2f, 36.05f, 99.4f), v3(67.2f, 35.85f, 96.2f), 54.0f);
    c.pos.y += shake(t, 7) * 0.6f;
    add_actor(67.4f, 34, 96.0f, 3.35f, 2, (float)t * 0.9f, 0, 1, 0, 0);
    add_actor(64.6f, 34, 98.4f, 2.4f, 1, (float)t * 1.3f, 0, 0, 0, 0);
    FrameSpec fs = {c, 0, 0};
    return fs;
}

static FrameSpec shot_D(double t){
    /* village house exterior, late golden light */
    lighting_golden();
    float p = (float)(t / 1.45);
    Camera c = cam_of(v3(63.5f - 1.2f * p, 37.2f, 99.5f), v3(51.0f, 37.6f, 106.5f), 62.0f);
    c.pos.y += shake(t, 8) * 0.7f;
    add_actor(57.5f, 34, 102.5f, 2.4f, 9, (float)t * 1.2f, 1, 0, 0, 0);
    add_actor(61.0f, 34, 105.5f, 2.9f, 12, (float)t, 0, 0, 0, 0);
    FrameSpec fs = {c, 0, 0};
    return fs;
}

static FrameSpec shot_E(double t){
    /* castle terrace: king vs purple villain */
    lighting_day();
    float p = (float)(t / 1.55);
    Camera c = cam_of(v3(67.6f + 0.5f * p, 43.05f, 60.4f - 0.3f * p),
                      v3(70.4f, 42.70f, 58.0f), 54.0f);
    c.pos.x += shake(t, 9); c.pos.y += shake(t, 10);
    float ph = (float)t * 8.0f;
    Actor *k = &actors[nactors];
    add_actor(69.2f, 42, 58.2f, 1.57f, 5, ph, 0, 3, 1, 1); k->lean = 0.10f;
    add_actor(71.5f, 42, 57.7f, -1.57f, 4, ph + 1.3f, 0, 3, 0, 0);
    add_actor(63.5f, 42, 58.6f, 1.9f, 6, (float)t * 1.4f, 1, 0, 0, 0);
    add_actor(75.5f, 42, 58.9f, -1.9f, 13, (float)t * 1.1f, 1, 0, 0, 0);
    FrameSpec fs = {c, 0, 0};
    return fs;
}

static FrameSpec shot_F(double t){
    /* the brawl continues, camera slides past */
    lighting_day();
    float p = (float)(t / 4.8);
    Camera c = cam_of(v3(66.6f + 0.8f * p, 43.00f, 60.8f - 0.4f * p),
                      v3(70.4f, 42.65f, 58.2f), 56.0f);
    c.pos.x += shake(t, 11); c.pos.y += shake(t, 12);
    float ph = (float)t * 7.5f;
    Actor *k = &actors[nactors];
    add_actor(69.3f, 42, 58.3f, 1.57f, 5, ph, 2, 1, 1, 1); k->lean = 0.12f;
    add_actor(71.6f, 42, 57.8f, -1.57f, 4, ph + 1.1f, 2, 1, 0, 0);
    add_actor(64.5f, 42, 59.5f, 1.2f, 1, (float)t * 5.0f, 1, 0, 0, 0);
    FrameSpec fs = {c, 0, 0};
    return fs;
}

static FrameSpec shot_G(double t){
    /* fast crane past the terrace balustrade */
    lighting_day();
    float p = (float)(t / 1.4);
    Camera c = cam_of(v3(56.0f + 30.0f * p, 36.2f, 100.6f), v3(59.0f + 30.0f * p, 36.4f, 94.0f), 52.0f);
    add_actor(66.4f, 34, 96.6f, 0.28f, 0, (float)t * 1.2f, 0, 0, 0, 0);
    add_actor(72.6f, 34, 96.2f, -0.20f, 1, (float)t * 1.0f, 0, 0, 0, 0);
    add_actor(63.4f, 34, 94.4f, 0.52f, 2, (float)t * 0.9f, 0, 1, 0, 0);
    add_actor(76.2f, 34, 93.8f, -0.42f, 3, (float)t * 1.1f, 0, 0, 0, 0);
    add_actor(69.4f, 34, 92.2f, 0.12f, 4, (float)t * 1.3f, 0, 1, 0, 0);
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
    Camera c = cam_of(v3(72.0f, 176.0f + 5.0f * p, 74.0f), v3(72.0f, 0.0f, 74.0f), 26.0f);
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
    float z = 96.0f - 15.0f * p;
    float gy = ground_at(70.0f, z);
    float bob = sinf((float)t * 10.0f) * 0.05f;
    float sway = sinf((float)t * 5.0f) * 0.30f;
    Camera c = cam_of(v3(70.0f + sway, gy + 1.62f + bob, z), v3(70.0f + sway * 1.4f, gy + 1.5f, z - 9.0f), 74.0f);
    c.roll = sinf((float)t * 5.0f) * 0.015f;
    add_actor(75.0f, ground_at(75, 88), 88.0f, 2.0f, 4, (float)t * 1.2f, 1, 0, 0, 0);
    add_actor(65.0f, ground_at(65, 84), 84.0f, 3.9f, 2, (float)t * 1.4f, 0, 1, 0, 0);
    FrameSpec fs = {c, 1, sinf((float)t * 10.0f) * 0.05f};
    return fs;
}

static FrameSpec shot_N(double t){
    /* night: stare at the chest */
    lighting_night();
    float gy = ground_at(80.5f, 108.0f);
    Camera c = cam_of(v3(80.5f, gy + 1.58f, 109.2f), v3(80.2f, gy + 0.62f, 105.4f), 62.0f);
    add_actor(84.0f, 34, 110.0f, 3.9f, 3, (float)t, 0, 0, 0, 0);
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
                if (idx >= 0) blit_label(idx, sx, sy, 0.075f * FBH / (float)labH[idx], 1.0f);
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
        draw_world_text(v3(70.0f, ground_at(70, 72) + 3.0f, 72.0f), "Go", 4.4f, 1.0f);
        draw_name_tag(v3(68.0f, ground_at(68, 72) + 2.1f, 72.0f), "cornflower");
        draw_name_tag(v3(72.5f, ground_at(72, 70) + 2.1f, 70.0f), "InProper");
    }
    if (t >= 52.00 && t < 59.00){
        draw_name_tag(v3(68.0f, ground_at(68, 70) + 2.1f, 70.0f), "Ninja");
        draw_name_tag(v3(73.0f, ground_at(73, 66) + 2.1f, 66.0f), "Technoblade");
    }
    (void)fs;
}

/* ================================================================== */
/* driver                                                             */
/* ================================================================== */
static void render_one(double t, unsigned char *out){
    FrameSpec fs = timeline(t);
    setup_camera(fs.cam);
    clear_frame();
    draw_static_faces();
    for (int i = 0; i < nactors; i++) draw_actor(&actors[i]);
    if (fs.showArm) draw_first_person_arm(fs.armSwing, 0.0f);
    shot_labels(t, fs);
    float blur = (t >= 25.10 && t < 26.50) ? 0.12f : 0.0f;
    post_process(cbuf, FBW, FBH, blur);
    memcpy(out, cbuf, (size_t)FBW * FBH * 3);
}

int main(int argc, char **argv){
    if (argc < 2){
        fprintf(stderr, "usage:\n  %s still <t> <out.ppm>\n  %s stream <startFrame> <count>\n  %s heights\n", argv[0], argv[0], argv[0]);
        return 1;
    }
    const char *mode = argv[1];
    double t0 = now();
    build_lod_table();
    gen_textures();
    gen_skins();
    build_world();
    faces = malloc((size_t)MAXFACES * sizeof(Face));
    build_faces();
    const char *lp = getenv("MC_LABELS");
    load_labels(lp ? lp : "labels.bin");
    fprintf(stderr, "init %.2fs, %d faces\n", now() - t0, nfaces);

    if (!strcmp(mode, "heights")){
        for (int z = 60; z <= 120; z += 4) printf("z=%3d h=%d\n", z, height_at(70, z));
        for (int x = 40; x <= 100; x += 10) printf("x=%3d z=100 h=%d\n", x, height_at(x, 100));
        return 0;
    }

    int W = 1920, H = 1080;
    const char *e = getenv("MC_RES");
    if (e) sscanf(e, "%dx%d", &W, &H);
    FBW = W; FBH = H;
    cbuf = malloc((size_t)W * H * 3);
    zbuf = malloc(sizeof(float) * W * H);

    if (!strcmp(mode, "still")){
        double t = atof(argv[2]);
        unsigned char *img = malloc((size_t)W * H * 3);
        double s = now();
        render_one(t, img);
        fprintf(stderr, "frame %.2fs\n", now() - s);
        FILE *f = fopen(argv[3], "wb");
        fprintf(f, "P6\n%d %d\n255\n", W, H);
        fwrite(img, 1, (size_t)W * H * 3, f);
        fclose(f);
        return 0;
    }
    if (!strcmp(mode, "stream")){
        int start = atoi(argv[2]), count = atoi(argv[3]);
        unsigned char *img = malloc((size_t)W * H * 3);
        for (int i = 0; i < count; i++){
            int fr = start + i;
            double t = fr / 30.0;
            double s = now();
            render_one(t, img);
            fwrite(img, 1, (size_t)W * H * 3, stdout);
            fflush(stdout);
            if ((fr % 30) == 0) fprintf(stderr, "frame %d (%.2fs/frame)\n", fr, now() - s);
        }
        return 0;
    }
    return 0;
}
