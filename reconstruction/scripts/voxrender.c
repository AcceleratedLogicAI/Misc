// Minimal but capable textured-box voxel renderer.
// Usage: voxrender scene.txt out.rgb width height depth.raw(optional)
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <float.h>

#define MAXT 256
#define TS 16   // texture size
#define MAXBOX 26000

typedef struct { unsigned char p[TS*TS*3]; } Tex;
Tex texes[MAXT];
int ntex = 0;

typedef struct {
    // model: rotate (rx,ry,rz degrees) then translate (x,y,z center), size (sx,sy,sz)
    float x,y,z, sx,sy,sz, rx,ry,rz;
    int t0,t1,t2,t3,t4,t5; // +x,-x,+y,-y,+z,-z texture indices
    float tint;            // brightness multiplier
} Box;
Box boxes[MAXBOX];
int nbox = 0;

float cam_pos[3], cam_tgt[3], cam_fov, cam_roll, near_p = 0.1f, far_p = 4000.f;
float sun_dir[3] = {0.5f, 0.8f, 0.35f};
float amb = 0.55f, sun_i = 0.75f;
float fog_color[3] = {0.75f, 0.87f, 0.95f};
float sky_top[3] = {0.42f, 0.72f, 0.92f}, sky_bot[3] = {0.72f, 0.92f, 0.97f};
float fog_density = 0.008f;   // exp fog
float hemi_sky[3] = {0.85f, 0.92f, 1.0f}, hemi_gnd[3] = {0.55f, 0.45f, 0.35f};

// view matrix (row-major: v = M * p)
float V[16];
void build_view() {
    float fx = cam_tgt[0]-cam_pos[0], fy = cam_tgt[1]-cam_pos[1], fz = cam_tgt[2]-cam_pos[2];
    float fl = sqrtf(fx*fx+fy*fy+fz*fz); fx/=fl; fy/=fl; fz/=fl;
    // right = fwd x up0
    float rx = fy*0.f - fz*1.f, ry = fz*0.f - fx*0.f, rz = fx*1.f - fy*0.f; // cross(fwd, (0,1,0))
    float rl = sqrtf(rx*rx+ry*ry+rz*rz); rx/=rl; ry/=rl; rz/=rl;
    // up' = right x fwd
    float ux = ry*fz - rz*fy, uy = rz*fx - rx*fz, uz = rx*fy - ry*fx;
    // roll around fwd
    if (cam_roll != 0.f) {
        float c = cosf(cam_roll), s = sinf(cam_roll);
        float rx2 = rx*c + ux*s, ry2 = ry*c + uy*s, rz2 = rz*c + uz*s;
        float ux2 = ux*c - rx*s, uy2 = uy*c - ry*s, uz2 = uz*c - rz*s;
        rx=rx2; ry=ry2; rz=rz2; ux=ux2; uy=uy2; uz=uz2;
    }
    V[0]=rx;  V[1]=ux;  V[2]=fx;  V[3]=-(rx*cam_pos[0]+ux*cam_pos[1]+fx*cam_pos[2]);
    // store rows as column-major? keep row-major convention used by callers:
    V[0]=rx; V[1]=ry; V[2]=rz; V[3]=-(rx*cam_pos[0]+ry*cam_pos[1]+rz*cam_pos[2]);
    V[4]=ux; V[5]=uy; V[6]=uz; V[7]=-(ux*cam_pos[0]+uy*cam_pos[1]+uz*cam_pos[2]);
    V[8]=fx; V[9]=fy; V[10]=fz; V[11]=-(fx*cam_pos[0]+fy*cam_pos[1]+fz*cam_pos[2]);
    V[12]=0;  V[13]=0;  V[14]=0;  V[15]=1;
}

static inline float dot3(float a[3], float b[3]){ return a[0]*b[0]+a[1]*b[1]+a[2]*b[2]; }

// rotate point by box euler (deg) around center
static inline void model_transform(Box* b, float in[3], float out[3]) {
    float x = in[0]*b->sx*0.5f, y = in[1]*b->sy*0.5f, z = in[2]*b->sz*0.5f;
    float cx = cosf(b->rx*0.0174533f), sx = sinf(b->rx*0.0174533f);
    float cy = cosf(b->ry*0.0174533f), sy = sinf(b->ry*0.0174533f);
    float cz = cosf(b->rz*0.0174533f), sz = sinf(b->rz*0.0174533f);
    // apply rx
    float y1 = y*cx - z*sx, z1 = y*sx + z*cx, x1 = x;
    // apply ry
    float x2 = x1*cy + z1*sy, z2 = -x1*sy + z1*cy, y2 = y1;
    // apply rz
    float x3 = x2*cz - y2*sz, y3 = x2*sz + y2*cz, z3 = z2;
    out[0] = x3 + b->x; out[1] = y3 + b->y; out[2] = z3 + b->z;
}

typedef struct { float x,y,z, w; float u,v; } Vtx;

static int g_width, g_height;
static float* zbuf;
static unsigned char* img;

static inline float edge(float ax,float ay,float bx,float by,float px,float py){
    return (px-ax)*(by-ay) - (py-ay)*(bx-ax);
}

void draw_tri(Vtx v0, Vtx v1, Vtx v2, int tex, float shade, float tint, int transparent) {
    float  W = g_width, H = g_height;
    float tanHalf = tanf(cam_fov*0.00872664625972f);
    float aspect = W/H;
    // perspective divide
    float z0 = v0.z, z1 = v1.z, z2 = v2.z;
    if (z0 < near_p) z0 = near_p;
    if (z1 < near_p) z1 = near_p;
    if (z2 < near_p) z2 = near_p;
    float s0x = (v0.x/z0)/(tanHalf*aspect)*0.5f*W + W*0.5f;
    float s0y = -(v0.y/z0)/tanHalf*0.5f*H + H*0.5f;
    float s1x = (v1.x/z1)/(tanHalf*aspect)*0.5f*W + W*0.5f;
    float s1y = -(v1.y/z1)/tanHalf*0.5f*H + H*0.5f;
    float s2x = (v2.x/z2)/(tanHalf*aspect)*0.5f*W + W*0.5f;
    float s2y = -(v2.y/z2)/tanHalf*0.5f*H + H*0.5f;
    int minX = (int)floorf(fminf(s0x,fminf(s1x,s2x)));
    int maxX = (int)ceilf(fmaxf(s0x,fmaxf(s1x,s2x)));
    int minY = (int)floorf(fminf(s0y,fminf(s1y,s2y)));
    int maxY = (int)ceilf(fmaxf(s0y,fmaxf(s1y,s2y)));
    if (minX<0) minX=0; if (minY<0) minY=0;
    if (maxX>g_width-1) maxX=g_width-1; if (maxY>g_height-1) maxY=g_height-1;
    float area = edge(s0x,s0y,s1x,s1y,s2x,s2y);
    if (fabsf(area) < 1e-8f) return;
    float inv_area = 1.f/area;
    float iw0=1.f/z0, iw1=1.f/z1, iw2=1.f/z2;
    // fog factor per vertex
    float f0 = expf(-fog_density*1.4f*z0), f1 = expf(-fog_density*1.4f*z1), f2 = expf(-fog_density*1.4f*z2);
    Tex* T = (tex>=0 && tex<ntex) ? &texes[tex] : NULL;
    for (int py=minY; py<=maxY; py++) {
        float rowOff = py*g_width;
        for (int px=minX; px<=maxX; px++) {
            float w0 = edge(s1x,s1y,s2x,s2y,px+0.5f,py+0.5f)*inv_area;
            float w1 = edge(s2x,s2y,s0x,s0y,px+0.5f,py+0.5f)*inv_area;
            float w2 = edge(s0x,s0y,s1x,s1y,px+0.5f,py+0.5f)*inv_area;
            if (w0 < 0 || w1 < 0 || w2 < 0) continue;
            float iw = w0*iw0 + w1*iw1 + w2*iw2;
            float z  = 1.f/iw;
            int idx = py*g_width+px;
            if (z >= zbuf[idx]) continue;
            float u = (w0*v0.u*iw0 + w1*v1.u*iw1 + w2*v2.u*iw2)*z;
            float v = (w0*v0.v*iw0 + w1*v1.v*iw1 + w2*v2.v*iw2)*z;
            int tx = (int)(u*TS) , ty = (int)(v*TS);
            if (tx<0) tx=0; if (tx>TS-1) tx=TS-1;
            if (ty<0) ty=0; if (ty>TS-1) ty=TS-1;
            zbuf[idx] = z;
            float fog = w0*f0 + w1*f1 + w2*f2; if (fog>1.f) fog=1.f; if (fog<0.f) fog=0.f;
            float cr, cg, cb;
            if (T) {
                int ti = (ty*TS+tx)*3;
                cr = T->p[ti]; cg = T->p[ti+1]; cb = T->p[ti+2];
            } else { cr=255; cg=0; cb=255; }
            float m = shade*tint;
            cr = cr*m; cg = cg*m; cb = cb*m;
            // fog blend
            cr = cr*fog + fog_color[0]*255*(1-fog);
            cg = cg*fog + fog_color[1]*255*(1-fog);
            cb = cb*fog + fog_color[2]*255*(1-fog);
            img[idx*3]   = (unsigned char)fminf(255.f, fmaxf(0.f, cr));
            img[idx*3+1] = (unsigned char)fminf(255.f, fmaxf(0.f, cg));
            img[idx*3+2] = (unsigned char)fminf(255.f, fmaxf(0.f, cb));
        }
    }
}

// face corners of unit cube and outward normals
static const float corners[8][3] = {
    {-1,-1,-1},{1,-1,-1},{1,1,-1},{-1,1,-1},{-1,-1,1},{1,-1,1},{1,1,1},{-1,1,1}
};
// faces: 4 corner indices (+x,-x,+y,-y,+z,-z geometry)
static const int faces[6][4] = {
    {1,5,6,2}, {4,0,3,7}, {3,2,6,7}, {0,4,5,1}, {4,7,6,5}, {1,2,3,0}
};
static const float normals[6][3] = {
    {1,0,0},{-1,0,0},{0,1,0},{0,-1,0},{0,0,1},{0,0,-1}
};
// uv per face corner (per-face; u = horizontal axis of that face, v = vertical, v=0 = texture top)
static const float uvs[6][4][2] = {
    {{0,1},{1,1},{1,0},{0,0}},   // +x  corners {1,5,6,2}
    {{0,1},{1,1},{1,0},{0,0}},   // -x  corners {4,0,3,7}
    {{0,0},{1,0},{1,1},{0,1}},   // +y  corners {3,2,6,7}
    {{0,0},{0,1},{1,1},{1,0}},   // -y  corners {0,4,5,1}
    {{0,1},{0,0},{1,0},{1,1}},   // +z  corners {4,7,6,5}
    {{1,1},{1,0},{0,0},{0,1}},   // -z  corners {1,2,3,0}
};

void draw_box(Box* b) {
    float wc[8][3];
    for (int i=0;i<8;i++){
        float in[3] = {corners[i][0], corners[i][1], corners[i][2]};
        model_transform(b, in, wc[i]);
    }
    // view transform
    float vc[8][3];
    for (int i=0;i<8;i++){
        float* w = wc[i];
        vc[i][0] = V[0]*w[0]+V[1]*w[1]+V[2]*w[2]+V[3];
        vc[i][1] = V[4]*w[0]+V[5]*w[1]+V[6]*w[2]+V[7];
        vc[i][2] = V[8]*w[0]+V[9]*w[1]+V[10]*w[2]+V[11];
    }
    float texidx[6] = { (float)b->t5, (float)b->t5, 0,0,0,0 }; // placeholder not used
    int faceTex[6] = { b->t4 /*+z*/, b->t5 /*-z*/, b->t3 /*+y up? */, 0, 0, 0 };
    // faces order is +x,-x,+y,-y,+z,-z; faceTex[i] = b->t_i (renderer order)
    faceTex[0]=b->t0; faceTex[1]=b->t1; faceTex[2]=b->t2; faceTex[3]=b->t3; faceTex[4]=b->t4; faceTex[5]=b->t5;
    // normals in world space (rotate normals same way as points, w/o translation)
    for (int f=0; f<6; f++) {
        float in[3] = {normals[f][0], normals[f][1], normals[f][2]};
        Box tmp = *b; tmp.x=tmp.y=tmp.z=0; // translation doesn't affect normal
        float nw[3]; model_transform(&tmp, in, nw);
        float nl = sqrtf(nw[0]*nw[0]+nw[1]*nw[1]+nw[2]*nw[2]);
        if (nl > 0) { nw[0]/=nl; nw[1]/=nl; nw[2]/=nl; }
        // backface cull (facing away from camera)? compute view z of face center
        float fcx=0, fcy=0, fcz=0;
        for (int k=0;k<4;k++){ fcx+=vc[faces[f][k]][0]; fcy+=vc[faces[f][k]][1]; fcz+=vc[faces[f][k]][2]; }
        fcx/=4; fcy/=4; fcz/=4;
        // normal in view space
        float vn[3] = { V[0]*nw[0]+V[1]*nw[1]+V[2]*nw[2],
                        V[4]*nw[0]+V[5]*nw[1]+V[6]*nw[2],
                        V[8]*nw[0]+V[9]*nw[1]+V[10]*nw[2] };
        // camera looks down +z in view space; face visible if normal z in view space < 0? Actually if face normal points toward viewer (negative view z), skip culling logic: cull if vn[2] >= 0 AND face is convex box and we render both sides anyway... keep both sides for thin overlays; skip culling for simplicity.
        float ndl = nw[0]*sun_dir[0]+nw[1]*sun_dir[1]+nw[2]*sun_dir[2];
        float hemi = 0.5f + 0.5f*nw[1];
        float amb2 = amb*(hemi_sky[0]*hemi + hemi_gnd[0]*(1-hemi));
        float shade = amb2 + sun_i*fmaxf(0.f, ndl);
        // vertical faces darkened a bit extra for depth
        // build vertices
        Vtx vv[4];
        for (int k=0;k<4;k++){
            int ci = faces[f][k];
            vv[k].x = vc[ci][0]; vv[k].y = vc[ci][1]; vv[k].z = vc[ci][2];
            vv[k].u = uvs[f][k][0]; vv[k].v = uvs[f][k][1];
        }
        draw_tri(vv[0], vv[1], vv[2], faceTex[f], shade, b->tint, 0);
        draw_tri(vv[0], vv[2], vv[3], faceTex[f], shade, b->tint, 0);
    }
}

int main(int argc, char** argv) {
    if (argc < 4) { fprintf(stderr, "usage: voxrender scene out.rgb W H [depth.raw]\n"); return 1; }
    const char* scene = argv[1];
    const char* out = argv[2];
    g_width = atoi(argv[3]); g_height = atoi(argv[4]);
    zbuf = malloc(sizeof(float)*g_width*g_height);
    img = malloc(3*g_width*g_height);
    FILE* f = fopen(scene, "r");
    if (!f) { fprintf(stderr, "no scene %s\n", scene); return 1; }
    char line[4096];
    while (fgets(line, sizeof line, f)) {
        if (line[0]=='#' || line[0]=='\n') continue;
        char cmd[32];
        if (sscanf(line, "%31s", cmd) != 1) continue;
        if (!strcmp(cmd, "camera")) {
            float fov, roll;
            sscanf(line+6, "%f %f %f %f %f %f %f %f", &cam_pos[0],&cam_pos[1],&cam_pos[2],&cam_tgt[0],&cam_tgt[1],&cam_tgt[2],&fov,&roll);
            cam_fov = fov; cam_roll = roll;
        } else if (!strcmp(cmd, "sun")) {
            sscanf(line+3, "%f %f %f %f %f", &sun_dir[0],&sun_dir[1],&sun_dir[2],&sun_i,&amb);
        } else if (!strcmp(cmd, "sky")) {
            sscanf(line+3, "%f %f %f %f %f %f", &sky_top[0],&sky_top[1],&sky_top[2],&sky_bot[0],&sky_bot[1],&sky_bot[2]);
        } else if (!strcmp(cmd, "fog")) {
            sscanf(line+3, "%f %f %f %f", &fog_color[0],&fog_color[1],&fog_color[2],&fog_density);
        } else if (!strcmp(cmd, "texture")) {
            // texture <idx> <file>
            int idx; char path[512];
            if (sscanf(line+7, "%d %511s", &idx, path) == 2) {
                FILE* tf = fopen(path, "rb");
                if (tf) { fread(texes[idx].p, 1, TS*TS*3, tf); fclose(tf); if (idx+1>ntex) ntex = idx+1; }
                else fprintf(stderr, "missing tex %s\n", path);
            }
        } else if (!strcmp(cmd, "box")) {
            if (nbox >= MAXBOX) continue;
            Box* b = &boxes[nbox];
            sscanf(line+3, "%f %f %f %f %f %f %f %f %f %d %d %d %d %d %d %f",
                &b->x,&b->y,&b->z,&b->sx,&b->sy,&b->sz,&b->rx,&b->ry,&b->rz,
                &b->t0,&b->t1,&b->t2,&b->t3,&b->t4,&b->t5,&b->tint);
            nbox++;
        }
    }
    fclose(f);
    build_view();
    for (int i=0;i<g_width*g_height;i++) zbuf[i] = FLT_MAX;
    memset(img, 0, 3*g_width*g_height);
    // NOTE: sky must be pre-filled by caller via "clear" handled in Python? Here: fill sky gradient simple
    // sky: simple gradient handled by python post; we fill with fog color here
    // Actually fill img with sky gradient here for convenience:
    for (int y=0;y<g_height;y++){
        float t = (float)y/g_height; // 0 top
        float r = sky_top[0]+(sky_bot[0]-sky_top[0])*t;
        float g2 = sky_top[1]+(sky_bot[1]-sky_top[1])*t;
        float b2 = sky_top[2]+(sky_bot[2]-sky_top[2])*t;
        for (int x=0;x<g_width;x++){
            int idx=(y*g_width+x)*3;
            img[idx]=(unsigned char)(r*255); img[idx+1]=(unsigned char)(g2*255); img[idx+2]=(unsigned char)(b2*255);
        }
    }
    for (int i=0;i<nbox;i++) draw_box(&boxes[i]);
    FILE* fo = fopen(out, "wb");
    fwrite(img, 1, 3*g_width*g_height, fo);
    fclose(fo);
    if (argc >= 6) {
        FILE* fd = fopen(argv[5], "wb");
        unsigned short* db = malloc(g_width*g_height*2);
        for (int i=0;i<g_width*g_height;i++) {
            float z = zbuf[i];
            float zn = (z >= FLT_MAX) ? 1.0f : fminf(1.0f, z / far_p);
            db[i] = (unsigned short)(zn*65535.0f);
        }
        fwrite(db, 2, g_width*g_height, fd);
        fclose(fd);
        free(db);
    }
    return 0;
}
