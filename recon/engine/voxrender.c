/* voxrender v2 - voxel/box/quad raytracer for video reconstruction
 * usage: voxrender world.bin   (frame packets on stdin, PNGs written per PATH)
 * build: gcc -O3 -march=native -fopenmp -lm voxrender.c -o voxrender
 */
#define STB_IMAGE_WRITE_IMPLEMENTATION
#include "stb_image_write.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <stdint.h>
#ifdef _OPENMP
#include <omp.h>
#endif

#define PI 3.14159265358979323846f
#define MAXBOX 768
#define MAXQUAD 512
#define MAXSPR 512
#define MAXSUB 8

typedef struct { float r, g, b; } V3;
static inline V3 v3(float r, float g, float b){ V3 v={r,g,b}; return v; }
static inline V3 vadd(V3 a, V3 b){ return v3(a.r+b.r,a.g+b.g,a.b+b.b); }
static inline V3 vsub(V3 a, V3 b){ return v3(a.r-b.r,a.g-b.g,a.b-b.b); }
static inline V3 vmul(V3 a, float s){ return v3(a.r*s,a.g*s,a.b*s); }
static inline V3 vmulv(V3 a, V3 b){ return v3(a.r*b.r,a.g*b.g,a.b*b.b); }
static inline float vdot(V3 a, V3 b){ return a.r*b.r+a.g*b.g+a.b*b.b; }
static inline V3 vcross(V3 a, V3 b){ return v3(a.g*b.b-a.b*b.g, a.b*b.r-a.r*b.b, a.r*b.g-a.g*b.r); }
static inline float vlen(V3 a){ return sqrtf(vdot(a,a)); }
static inline V3 vnorm(V3 a){ float l=vlen(a); return l>1e-12f?vmul(a,1.0f/l):v3(0,0,0); }
static inline float clampf(float x, float a, float b){ return x<a?a:(x>b?b:x); }
static inline float mixf(float a, float b, float t){ return a+(b-a)*t; }

static inline uint32_t xorshift(uint32_t *s){ uint32_t x=*s; x^=x<<13; x^=x>>17; x^=x<<5; *s=x; return x; }
static inline float rndf(uint32_t *s){ return (xorshift(s)>>8)*(1.0f/16777216.0f); }

/* ---------------- World ---------------- */
typedef struct {
    int W,H,D;
    unsigned char *blocks;
    int ntypes;
    unsigned char *type_flags;
    unsigned char *tex;          /* [ntypes][3][16*16*3] top,side,bottom */
    int nskins; unsigned char *skins;
    int nitems; unsigned char *items;
    int cw, ch; unsigned char *cloud;
} World;
static World Wld;

static inline unsigned char blk(int x,int y,int z){
    if(x<0||y<0||z<0||x>=Wld.W||y>=Wld.H||z>=Wld.D) return 0;
    return Wld.blocks[(y*Wld.D+z)*Wld.W + x];
}
static inline int solid(int x,int y,int z){ return blk(x,y,z)!=0; }

/* ---------------- Entities ---------------- */
typedef struct {
    float pivot[3]; float yaw, pitch;   /* degrees at input; radians stored */
    float lc[3], half[3];
    int skin;
    float flat[3];
    int uv[6][4];
} Box;
typedef struct { float c[3], u[3], v[3]; int item; V3 tint; } Quad;
typedef struct { float c[3]; float hw, hh; int item; V3 tint; } Sprite;

typedef struct {
    char path[512];
    int w, h, K;
    V3 cam[MAXSUB]; float yaw[MAXSUB], pitch[MAXSUB], fov[MAXSUB];
    V3 sun_dir, sun_col; float sun_str;
    V3 sky_top, sky_hor, sky_amb;
    V3 fog_col; float fog_den;
    float ftop, fbot, fx, fz;
    float amb_hemi;
    float cy, cscale, cox, coy; V3 ccol; float calpha;
    float dof_focus, dof_ap, dof_max;
    int shadows, ao, shk; float shsoft, shstr;
    int nbox; Box box[MAXBOX];
    int nquad; Quad quad[MAXQUAD];
    int nspr; Sprite spr[MAXSPR];
    int linear, aa;
} Frame;

static int g_nbox; static const Box *g_box;
static int g_nquad; static const Quad *g_quad;
static int g_nspr; static const Sprite *g_spr;
static V3 g_camf, g_camr, g_camu;

static inline float s2l(float c){ return c<=0.04045f ? c/12.92f : powf((c+0.055f)/1.055f, 2.4f); }
static inline float l2s(float c){ return c<=0.0031308f ? c*12.92f : 1.055f*powf(c, 1.0f/2.4f)-0.055f; }

typedef struct {
    float t;
    V3 p, n;
    int kind;             /* 1 voxel, 2 box, 3 quad, 4 sprite */
    int texface;
    unsigned char *tex;
    int tw, th, is_rgba;
    int item;
    V3 flat;
    float u, v;
} Hit;

/* ---------------- box transform ---------------- */
static void box_to_local(const Box *b, V3 o, V3 d, V3 *lo, V3 *ld){
    float cy=cosf(-b->yaw), sy=sinf(-b->yaw);
    float cp=cosf(-b->pitch), sp=sinf(-b->pitch);
    V3 w = vsub(o, v3(b->pivot[0],b->pivot[1],b->pivot[2]));
    V3 a = v3(cy*w.r + sy*w.b, w.g, -sy*w.r + cy*w.b);
    *lo = v3(a.r, cp*a.g + sp*a.b, -sp*a.g + cp*a.b);
    V3 da = v3(cy*d.r + sy*d.b, d.g, -sy*d.r + cy*d.b);
    *ld = v3(da.r, cp*da.g + sp*da.b, -sp*da.g + cp*da.b);
}
static void box_normal_world(const Box *b, V3 ln, V3 *wn){
    float cp=cosf(b->pitch), sp=sinf(b->pitch);
    V3 a = v3(ln.r, cp*ln.g - sp*ln.b, sp*ln.g + cp*ln.b);
    float cy=cosf(b->yaw), sy=sinf(b->yaw);
    *wn = v3(cy*a.r - sy*a.b, a.g, sy*a.r + cy*a.b);
}

static int intersect_boxes(V3 o, V3 d, float *tmax, Hit *hit, int shadow_mode){
    int found=0;
    for(int i=0;i<g_nbox;i++){
        const Box *b=&g_box[i];
        V3 lo, ld;
        box_to_local(b, o, d, &lo, &ld);
        float t0=-1e30f, t1=1e30f; int axis=-1; float sgn=1;
        float mn[3]={b->lc[0]-b->half[0], b->lc[1]-b->half[1], b->lc[2]-b->half[2]};
        float mx[3]={b->lc[0]+b->half[0], b->lc[1]+b->half[1], b->lc[2]+b->half[2]};
        float od[3]={lo.r,lo.g,lo.b}, dd[3]={ld.r,ld.g,ld.b};
        int clipped=0, entered=0;
        for(int a=0;a<3;a++){
            if(fabsf(dd[a])<1e-9f){
                if(od[a]<mn[a]||od[a]>mx[a]){ clipped=1; break; }
            } else {
                float inv=1.0f/dd[a];
                float ta=(mn[a]-od[a])*inv, tb=(mx[a]-od[a])*inv;
                float s=-1;
                if(ta>tb){ float tmp=ta; ta=tb; tb=tmp; s=1; }
                if(ta>t0){ t0=ta; axis=a; sgn=s; entered=1; }
                if(tb<t1) t1=tb;
                if(t0>t1){ clipped=1; break; }
            }
        }
        if(clipped) continue;
        float t;
        if(entered && t0>1e-4f) t=t0;
        else if(t1>1e-4f) t=t1;
        else continue;
        if(t>=*tmax) continue;
        V3 lp = v3(od[0]+dd[0]*t, od[1]+dd[1]*t, od[2]+dd[2]*t);
        /* local face normal */
        int face;
        V3 ln;
        if(entered && t0>1e-4f && axis>=0){
            ln=v3(0,0,0);
            (&ln.r)[axis]=sgn;
            face = axis*2 + (sgn>0?0:1);
        } else {
            float dp[3];
            for(int a=0;a<3;a++){
                float pc = ( ((&lp.r)[a]) < b->lc[a]) ? mn[a] : mx[a];
                dp[a]=fabsf((&lp.r)[a]-pc);
            }
            int ax=0; float best=dp[0];
            if(dp[1]<best){best=dp[1];ax=1;}
            if(dp[2]<best){best=dp[2];ax=2;}
            int pos = ((&lp.r)[ax]) > b->lc[ax];
            ln=v3(0,0,0); (&ln.r)[ax]= pos?1.0f:-1.0f;
            face = ax*2 + (pos?0:1);
        }
        V3 wn; box_normal_world(b, ln, &wn);
        if(shadow_mode){ *tmax=t; return 1; }
        float lx=lp.r-b->lc[0], ly=lp.g-b->lc[1], lz=lp.b-b->lc[2];
        float hx=b->half[0], hy=b->half[1], hz=b->half[2];
        float fu, fv;
        if(face<2){ fu=(lz+hz)/(2*hz); fv=(ly+hy)/(2*hy); if(face==1) fu=1-fu; fv=1-fv; }
        else if(face<4){ fu=(lx+hx)/(2*hx); fv=(lz+hz)/(2*hz); if(face==3) fv=1-fv; }
        else { fu=(lx+hx)/(2*hx); fv=(ly+hy)/(2*hy); if(face==4) fu=1-fu; fv=1-fv; }
        int r[4]={b->uv[face][0],b->uv[face][1],b->uv[face][2],b->uv[face][3]};
        if(r[2]<=0){ r[2]=1; r[3]=1; }
        hit->t=t;
        hit->p=vadd(o, vmul(d,t));
        hit->n=wn;
        hit->kind=2; hit->texface=face;
        hit->u = r[0] + fu*r[2];
        hit->v = r[1] + fv*r[3];
        if(b->skin>=0 && b->skin<Wld.nskins && Wld.skins){
            hit->tex = Wld.skins + (long)b->skin*64*64*4;
            hit->tw=64; hit->th=64; hit->is_rgba=1;
        } else {
            hit->tex=NULL; hit->tw=0; hit->th=0; hit->is_rgba=0;
            hit->flat=v3(b->flat[0],b->flat[1],b->flat[2]);
        }
        hit->item=-1;
        *tmax=t; found=1;
    }
    return found;
}

static int intersect_quads(V3 o, V3 d, float *tmax, Hit *hit, int shadow_mode){
    int found=0;
    for(int i=0;i<g_nquad;i++){
        const Quad *q=&g_quad[i];
        V3 u=v3(q->u[0],q->u[1],q->u[2]), v=v3(q->v[0],q->v[1],q->v[2]);
        V3 n=vcross(u,v);
        float nl=vlen(n); if(nl<1e-9f) continue;
        n=vmul(n,1.0f/nl);
        float denom=vdot(n,d);
        if(fabsf(denom)<1e-8f) continue;
        V3 qc=v3(q->c[0],q->c[1],q->c[2]);
        float t=vdot(vsub(qc,o),n)/denom;
        if(t<1e-4f||t>=*tmax) continue;
        V3 p=vadd(o,vmul(d,t));
        V3 rel=vsub(p,qc);
        float uu=vdot(rel,u)/vdot(u,u);
        float vv=vdot(rel,v)/vdot(v,v);
        if(uu<-1||uu>1||vv<-1||vv>1) continue;
        if(shadow_mode){ *tmax=t; return 1; }
        hit->t=t; hit->p=p;
        hit->n = denom<0?n:vmul(n,-1);
        hit->kind=3;
        hit->u=(uu*0.5f+0.5f)*16.0f;
        hit->v=(0.5f-vv*0.5f)*16.0f;
        hit->item=q->item; hit->tw=16; hit->th=16; hit->is_rgba=1;
        hit->tex=NULL; hit->flat=q->tint; hit->texface=0;
        *tmax=t; found=1;
    }
    return found;
}

static int intersect_sprites(V3 o, V3 d, float *tmax, Hit *hit, int shadow_mode){
    int found=0;
    for(int i=0;i<g_nspr;i++){
        const Sprite *s=&g_spr[i];
        V3 c=v3(s->c[0],s->c[1],s->c[2]);
        float denom=vdot(g_camf,d);
        if(fabsf(denom)<1e-8f) continue;
        float t=vdot(vsub(c,o),g_camf)/denom;
        if(t<1e-4f||t>=*tmax) continue;
        V3 p=vadd(o,vmul(d,t));
        V3 rel=vsub(p,c);
        float uu=vdot(rel,g_camr)/s->hw;
        float vv=vdot(rel,g_camu)/s->hh;
        if(fabsf(uu)>1||fabsf(vv)>1) continue;
        if(shadow_mode){ *tmax=t; return 1; }
        hit->t=t; hit->p=p; hit->n=vmul(g_camf,-1);
        hit->kind=4;
        hit->u=(uu*0.5f+0.5f)*16.0f;
        hit->v=(0.5f-vv*0.5f)*16.0f;
        hit->item=s->item; hit->tw=16; hit->th=16; hit->is_rgba=1;
        hit->tex=NULL; hit->flat=s->tint; hit->texface=0;
        *tmax=t; found=1;
    }
    return found;
}

/* ---------------- voxel DDA ---------------- */
static int trace_voxels(V3 o, V3 d, float tmax_limit, Hit *hit, int shadow_mode){
    float tmin=0, tmx=tmax_limit;
    for(int a=0;a<3;a++){
        float oo=(&o.r)[a], dd=(&d.r)[a];
        float hi = a==0?(float)Wld.W:(a==1?(float)Wld.H:(float)Wld.D);
        if(fabsf(dd)<1e-9f){ if(oo<0||oo>hi) return 0; }
        else {
            float inv=1.0f/dd;
            float ta=(0-oo)*inv, tb=(hi-oo)*inv;
            if(ta>tb){ float tmp=ta; ta=tb; tb=tmp; }
            if(ta>tmin) tmin=ta;
            if(tb<tmx) tmx=tb;
            if(tmin>tmx) return 0;
        }
    }
    if(tmin<0) tmin=0;
    float base=tmin;
    V3 p = vadd(o, vmul(d, tmin+1e-4f));
    int xs=(int)floorf(p.r), ys=(int)floorf(p.g), zs=(int)floorf(p.b);
    if(xs<0)xs=0; if(ys<0)ys=0; if(zs<0)zs=0;
    if(xs>=Wld.W)xs=Wld.W-1; if(ys>=Wld.H)ys=Wld.H-1; if(zs>=Wld.D)zs=Wld.D-1;
    V3 oo = vadd(o, vmul(d, tmin));

    int stepx = d.r>0?1:-1, stepy = d.g>0?1:-1, stepz = d.b>0?1:-1;
    float tdx = d.r!=0?fabsf(1.0f/d.r):1e30f;
    float tdy = d.g!=0?fabsf(1.0f/d.g):1e30f;
    float tdz = d.b!=0?fabsf(1.0f/d.b):1e30f;
    float tmx_, tmy_, tmz_;
    tmx_ = d.r!=0?((xs + (stepx>0?1:0)) - oo.r)/d.r : 1e30f;
    tmy_ = d.g!=0?((ys + (stepy>0?1:0)) - oo.g)/d.g : 1e30f;
    tmz_ = d.b!=0?((zs + (stepz>0?1:0)) - oo.b)/d.b : 1e30f;

    float tcur=0;
    int face=-1;
    int maxsteps=(Wld.W+Wld.H+Wld.D)*2+64;
    for(int s=0;s<maxsteps;s++){
        unsigned char id=blk(xs,ys,zs);
        if(id!=0){
            float t=tcur+base;
            if(t>tmax_limit) return 0;
            if(shadow_mode){ hit->t=t; return 1; }
            V3 hp=vadd(oo, vmul(d,tcur));
            V3 n;
            if(face<0){ n=v3(0,1,0); }
            else {
                int ax=face>>1;
                int stp = ax==0?stepx:(ax==1?stepy:stepz);
                n=v3(0,0,0);
                (&n.r)[ax] = stp>0?-1.0f:1.0f;
            }
            int type=id-1; if(type>=Wld.ntypes||type<0) type=0;
            int tf = (n.g>0.5f)?0:(n.g<-0.5f?2:1);
            hit->t=t; hit->p=hp; hit->n=n; hit->kind=1; hit->texface=tf;
            hit->tex=Wld.tex+((long)type*3+tf)*16*16*3;
            hit->tw=16; hit->th=16; hit->is_rgba=0; hit->item=-1;
            hit->flat=v3(0,0,0);
            float u,vv;
            if(tf!=1){ u=hp.r-floorf(hp.r); vv=hp.b-floorf(hp.b); }
            else {
                if(n.r>0.5f){ u=1.0f-(hp.b-floorf(hp.b)); vv=1.0f-(hp.g-floorf(hp.g)); }
                else if(n.r<-0.5f){ u=hp.b-floorf(hp.b); vv=1.0f-(hp.g-floorf(hp.g)); }
                else if(n.b>0.5f){ u=hp.r-floorf(hp.r); vv=1.0f-(hp.g-floorf(hp.g)); }
                else { u=1.0f-(hp.r-floorf(hp.r)); vv=1.0f-(hp.g-floorf(hp.g)); }
            }
            hit->u=u*16.0f; hit->v=vv*16.0f;
            return 1;
        }
        if(tmz_<tmy_){
            if(tmz_<tmx_){ zs+=stepz; tcur=tmz_; tmz_+=tdz; face=4+(stepz>0?0:1); }
            else { xs+=stepx; tcur=tmx_; tmx_+=tdx; face=0+(stepx>0?0:1); }
        } else {
            if(tmy_<tmx_){ ys+=stepy; tcur=tmy_; tmy_+=tdy; face=2+(stepy>0?0:1); }
            else { xs+=stepx; tcur=tmx_; tmx_+=tdx; face=0+(stepx>0?0:1); }
        }
        if(tcur+base>tmax_limit) return 0;
        if(xs<0||ys<0||zs<0||xs>=Wld.W||ys>=Wld.H||zs>=Wld.D) return 0;
    }
    return 0;
}

/* ---------------- sky ---------------- */
static V3 sky_grad(V3 d, const Frame *F){
    float t = clampf(d.g*1.6f, 0, 1);
    t = t*t*(3-2*t);
    V3 col = v3(mixf(F->sky_hor.r,F->sky_top.r,t),
                mixf(F->sky_hor.g,F->sky_top.g,t),
                mixf(F->sky_hor.b,F->sky_top.b,t));
    if(d.g<0){
        float g=clampf(-d.g*3.0f,0,1)*0.7f;
        col=v3(mixf(col.r,F->fog_col.r,g),mixf(col.g,F->fog_col.g,g),mixf(col.b,F->fog_col.b,g));
    }
    return col;
}
static V3 sky_color_full(V3 o, V3 d, const Frame *F){
    V3 col=sky_grad(d,F);
    if(F->calpha>0 && d.g>0.004f && Wld.cw>0 && Wld.cloud){
        float tcl=(F->cy-o.g)/d.g;
        if(tcl>0 && tcl<8000.f){
            float u=(o.r+d.r*tcl)*F->cscale + F->cox;
            float v=(o.b+d.b*tcl)*F->cscale + F->coy;
            /* 4-tap bilinear-ish */
            float acc=0;
            for(int k=0;k<4;k++){
                float du=(k&1)?0.5f:-0.5f, dv=(k&2)?0.5f:-0.5f;
                int iu=((int)floorf(u+du))%Wld.cw; if(iu<0)iu+=Wld.cw;
                int iv=((int)floorf(v+dv))%Wld.ch; if(iv<0)iv+=Wld.ch;
                acc+=Wld.cloud[iv*Wld.cw+iu]/255.0f;
            }
            float a=acc*0.25f*F->calpha*expf(-tcl*0.00035f);
            col=v3(mixf(col.r,F->ccol.r,a),mixf(col.g,F->ccol.g,a),mixf(col.b,F->ccol.b,a));
        }
    }
    return col;
}

/* ---------------- shadow & AO ---------------- */
static float sun_visibility(V3 p, const Frame *F){
    if(!F->shadows) return 1.0f;
    V3 sd=F->sun_dir;
    int K=F->shk<1?1:F->shk;
    float vis=0;
    uint32_t seed=(uint32_t)(p.r*7.1f+p.g*13.7f+p.b*3.3f)*2654435761u;
    for(int k=0;k<K;k++){
        V3 sdir=sd;
        V3 o=vadd(p, vmul(sd,0.02f));
        if(F->shsoft>0){
            float a1=rndf(&seed)*2*PI;
            float r1=sqrtf(rndf(&seed))*F->shsoft;
            V3 up = fabsf(sd.g)<0.99f?v3(0,1,0):v3(1,0,0);
            V3 tx=vnorm(vcross(up,sd));
            V3 ty=vcross(sd,tx);
            sdir=vnorm(vadd(sdir, vadd(vmul(tx,cosf(a1)*r1), vmul(ty,sinf(a1)*r1))));
            o=vadd(p,vmul(sdir,0.02f));
        }
        Hit hh; memset(&hh,0,sizeof(hh));
        float tm=500.f;
        int hv=trace_voxels(o,sdir,tm,&hh,1);
        int hb=intersect_boxes(o,sdir,&tm,&hh,1);
        int hq=intersect_quads(o,sdir,&tm,&hh,1);
        (void)hq;
        if(!hv&&!hb) vis+=1.0f;
    }
    vis/=K;
    return mixf(1.0f, vis, F->shstr);
}

static float calc_ao(V3 p, V3 n, const Frame *F){
    if(!F->ao) return 1.0f;
    int nax = fabsf(n.r)>0.5f?0:(fabsf(n.g)>0.5f?1:2);
    int t1=(nax+1)%3, t2=(nax+2)%3;
    float pc[3]={p.r,p.g,p.b};
    int c[3]={(int)floorf(pc[0]),(int)floorf(pc[1]),(int)floorf(pc[2])};
    int ns = ((&n.r)[nax])>0?-1:1;
    /* solid voxel behind face */
    int vc[3]={c[0],c[1],c[2]};
    {
        float f=pc[nax];
        float fr=f-floorf(f);
        int boundary = fr<1e-3f || fr>1.0f-1e-3f;
        if(!solid(c[0],c[1],c[2]) || boundary){
            int tmp[3]={c[0],c[1],c[2]};
            tmp[nax]+=ns;
            if(solid(tmp[0],tmp[1],tmp[2])) { vc[0]=tmp[0];vc[1]=tmp[1];vc[2]=tmp[2]; }
            else {
                int t3[3]={c[0],c[1],c[2]}; t3[nax]-=ns;
                if(solid(t3[0],t3[1],t3[2])) { vc[0]=t3[0];vc[1]=t3[1];vc[2]=t3[2]; }
            }
        }
    }
    float l1=pc[t1]-floorf(pc[t1]);
    float l2=pc[t2]-floorf(pc[t2]);
    int e1=l1>0.5f?1:0, e2=l2>0.5f?1:0;
    int s1p[3]={vc[0],vc[1],vc[2]}; s1p[t1]+= e1?1:-1;
    int s2p[3]={vc[0],vc[1],vc[2]}; s2p[t2]+= e2?1:-1;
    int c11[3]={vc[0],vc[1],vc[2]}; c11[t1]+= e1?1:-1; c11[t2]+= e2?1:-1;
    int s1=solid(s1p[0],s1p[1],s1p[2]);
    int s2=solid(s2p[0],s2p[1],s2p[2]);
    int sc=solid(c11[0],c11[1],c11[2]);
    int occ=(s1&&s2)?3:(s1+s2+sc);
    float ao=1.0f-occ*0.20f;
    return clampf(ao,0.30f,1.0f);
}

/* ---------------- shade ---------------- */
static V3 shade_hit(const Hit *h, V3 d, const Frame *F, V3 campos){
    V3 base;
    if(h->kind==1 && h->tex){
        int iu=((int)floorf(h->u))&15, iv=((int)floorf(h->v))&15;
        const unsigned char *t=h->tex+(iv*16+iu)*3;
        base=v3(t[0]/255.0f,t[1]/255.0f,t[2]/255.0f);
    } else if(h->kind==2 && h->tex){
        int iu=(int)floorf(h->u), iv=(int)floorf(h->v);
        if(iu<0)iu=0; if(iu>63)iu=63; if(iv<0)iv=0; if(iv>63)iv=63;
        const unsigned char *t=h->tex+(iv*64+iu)*4;
        if(t[3]<8) return sky_color_full(campos,d,F);
        base=v3(t[0]/255.0f,t[1]/255.0f,t[2]/255.0f);
    } else if((h->kind==3||h->kind==4) && h->item>=0 && h->item<Wld.nitems && Wld.items){
        int iu=(int)floorf(h->u), iv=(int)floorf(h->v);
        if(iu<0)iu=0; if(iu>15)iu=15; if(iv<0)iv=0; if(iv>15)iv=15;
        const unsigned char *t=Wld.items+((long)h->item*256+iv*16+iu)*4;
        if(t[3]<8) return sky_color_full(campos,d,F);
        base=v3(t[0]/255.0f,t[1]/255.0f,t[2]/255.0f);
        if(h->flat.r!=0||h->flat.g!=0||h->flat.b!=0) base=vmulv(base,h->flat);
    } else {
        base=h->flat;
    }
    if(F->linear) base=v3(s2l(base.r),s2l(base.g),s2l(base.b));

    float fs;
    {
        float an=fabsf(h->n.r), ay=fabsf(h->n.g), az=fabsf(h->n.b);
        if(ay>=an&&ay>=az) fs = h->n.g>0?F->ftop:F->fbot;
        else if(an>=az) fs=F->fx;
        else fs=F->fz;
    }
    float ao = (h->kind==1)? calc_ao(h->p,h->n,F) : 1.0f;
    float ndl=vdot(h->n,F->sun_dir);
    if(ndl<0) ndl=-ndl*0.15f;
    float vis=1.0f;
    if(h->kind==1||h->kind==2) vis=sun_visibility(h->p,F);
    float sun=F->sun_str*ndl*vis;
    float hemi=0.5f+0.5f*h->n.g;
    V3 amb=vmul(F->sky_amb, F->amb_hemi*(0.35f+0.65f*hemi));
    V3 light;
    if(h->kind==1){
        light=v3((F->sun_col.r*sun+amb.r*ao)*fs,
                 (F->sun_col.g*sun+amb.g*ao)*fs,
                 (F->sun_col.b*sun+amb.b*ao)*fs);
    } else {
        light=v3((F->sun_col.r*sun+amb.r)*fs,
                 (F->sun_col.g*sun+amb.g)*fs,
                 (F->sun_col.b*sun+amb.b)*fs);
    }
    V3 col=vmulv(base,light);
    float dist=h->t*vlen(d);
    if(F->fog_den>0){
        float f=1.0f-expf(-F->fog_den*dist);
        col=v3(mixf(col.r,F->fog_col.r,f),mixf(col.g,F->fog_col.g,f),mixf(col.b,F->fog_col.b,f));
    }
    return col;
}

static V3 trace_ray(V3 o, V3 d, const Frame *F){
    Hit h; memset(&h,0,sizeof(h));
    float tmax=1e30f; int found=0;
    if(trace_voxels(o,d,8000.f,&h,0)){ found=1; tmax=h.t; }
    Hit h2; memset(&h2,0,sizeof(h2)); float tm2=tmax;
    if(intersect_boxes(o,d,&tm2,&h2,0)){ h=h2; tmax=tm2; found=1; }
    Hit h3; memset(&h3,0,sizeof(h3)); float tm3=tmax;
    if(intersect_quads(o,d,&tm3,&h3,0)){ h=h3; tmax=tm3; found=1; }
    if(g_nspr>0){
        Hit h4; memset(&h4,0,sizeof(h4)); float tm4=tmax;
        if(intersect_sprites(o,d,&tm4,&h4,0)){ h=h4; tmax=tm4; found=1; }
    }
    if(!found) return sky_color_full(o,d,F);
    return shade_hit(&h,d,F,o);
}

/* ---------------- DOF blur ---------------- */
static void boxblur_run(float *img, float *tmp, int w, int h, int r){
    for(int y=0;y<h;y++){
        float *row=img+(long)y*w*3;
        float *out=tmp+(long)y*w*3;
        for(int c=0;c<3;c++){
            double sum=0; int n=0;
            for(int x=0;x<r&&x<w;x++){ sum+=row[x*3+c]; n++; }
            for(int x=0;x<w;x++){
                out[x*3+c]=(float)(sum/n);
                int add=x+r+1, rem=x-r;
                if(add<w){ sum+=row[add*3+c]; n++; }
                if(rem>=0){ sum-=row[rem*3+c]; n--; }
            }
        }
    }
    for(int x=0;x<w;x++){
        for(int c=0;c<3;c++){
            double sum=0; int n=0;
            for(int y=0;y<r&&y<h;y++){ sum+=tmp[(long)y*w*3+x*3+c]; n++; }
            for(int y=0;y<h;y++){
                img[((long)y*w+x)*3+c]=(float)(sum/n);
                int add=y+r+1, rem=y-r;
                if(add<h){ sum+=tmp[(long)add*w*3+x*3+c]; n++; }
                if(rem>=0){ sum-=tmp[(long)rem*w*3+x*3+c]; n--; }
            }
        }
    }
}

/* ---------------- depth trace ---------------- */
static float depth_at(const Frame *F, int px, int py, V3 fwd, V3 rgt, V3 upv, float thf){
    float sx=((px+0.5f)/F->w*2.0f-1.0f)*thf*((float)F->w/F->h);
    float sy=(1.0f-(py+0.5f)/F->h*2.0f)*thf;
    V3 dir=vnorm(vadd(fwd, vadd(vmul(rgt,sx), vmul(upv,sy))));
    Hit hh; memset(&hh,0,sizeof(hh));
    float tmax=1e30f; int found=trace_voxels(F->cam[0],dir,8000.f,&hh,0);
    if(found) tmax=hh.t;
    Hit h2; memset(&h2,0,sizeof(h2)); float tm2=tmax;
    if(intersect_boxes(F->cam[0],dir,&tm2,&h2,0)){ tmax=tm2; found=1; }
    Hit h3; memset(&h3,0,sizeof(h3)); float tm3=tmax;
    if(intersect_quads(F->cam[0],dir,&tm3,&h3,0)){ tmax=tm3; found=1; }
    return found? tmax*vlen(dir) : 1e6f;
}

/* ---------------- frame render ---------------- */
static void render_frame(const Frame *F){
    int w=F->w, h=F->h;
    long npix=(long)w*h;
    float *acc=(float*)malloc(sizeof(float)*npix*3);
    float *depth=(float*)malloc(sizeof(float)*npix);
    if(!acc||!depth){ fprintf(stderr,"oom\n"); exit(1); }

    int K=F->K<1?1:F->K;
    V3 fwd[MAXSUB], rgt[MAXSUB], upv[MAXSUB];
    float thf[MAXSUB];
    for(int k=0;k<K;k++){
        float yr=F->yaw[k], pr=F->pitch[k];
        fwd[k]=v3(cosf(pr)*sinf(yr), sinf(pr), cosf(pr)*cosf(yr));
        rgt[k]=vnorm(vcross(v3(0,1,0), fwd[k]));
        upv[k]=vcross(fwd[k], rgt[k]);
        thf[k]=tanf(F->fov[k]*0.5f*PI/180.0f);
    }
    g_camf=fwd[0]; g_camr=rgt[0]; g_camu=upv[0];

    #pragma omp parallel for schedule(dynamic,4)
    for(int py=0; py<h; py++){
        for(int px=0; px<w; px++){
            float rr=0,gg=0,bb=0;
            uint32_t seed=(uint32_t)((long)py*w+px)*2654435761u ^ 0x9e3779b9u;
            for(int k=0;k<K;k++){
                float jx=0, jy=0;
                if(F->aa>0){ jx=rndf(&seed)-0.5f; jy=rndf(&seed)-0.5f; }
                float sx=((px+0.5f+jx)/w*2.0f-1.0f)*thf[k]*((float)w/h);
                float sy=(1.0f-(py+0.5f+jy)/h*2.0f)*thf[k];
                V3 dir=vnorm(vadd(fwd[k], vadd(vmul(rgt[k],sx), vmul(upv[k],sy))));
                g_camf=fwd[k]; g_camr=rgt[k]; g_camu=upv[k];
                V3 c=trace_ray(F->cam[k], dir, F);
                rr+=c.r; gg+=c.g; bb+=c.b;
            }
            float inv=1.0f/K;
            long i=(long)py*w+px;
            acc[i*3]=rr*inv; acc[i*3+1]=gg*inv; acc[i*3+2]=bb*inv;
        }
    }

    if(F->dof_ap>0 && F->dof_focus>0){
        #pragma omp parallel for schedule(dynamic,8)
        for(int py=0;py<h;py++){
            for(int px=0;px<w;px++){
                depth[(long)py*w+px]=depth_at(F,px,py,fwd[0],rgt[0],upv[0],thf[0]);
            }
        }
        int L=6;
        float *levels[6];
        levels[0]=acc;
        float *tmpbuf=(float*)malloc(sizeof(float)*npix*3);
        for(int l=1;l<L;l++){
            levels[l]=(float*)malloc(sizeof(float)*npix*3);
            memcpy(levels[l],acc,sizeof(float)*npix*3);
            boxblur_run(levels[l],tmpbuf,w,h,1<<l);
        }
        float *out=(float*)malloc(sizeof(float)*npix*3);
        #pragma omp parallel for schedule(dynamic,8)
        for(long i=0;i<npix;i++){
            float dist=depth[i];
            float coc=F->dof_ap*fabsf(dist-F->dof_focus)/(dist+1e-3f)*60.0f;
            if(coc<0.4f){ out[i*3]=acc[i*3]; out[i*3+1]=acc[i*3+1]; out[i*3+2]=acc[i*3+2]; continue; }
            if(coc>F->dof_max) coc=F->dof_max;
            float lc=log2f(coc+1e-3f);
            int l0=(int)floorf(lc); if(l0<0)l0=0; if(l0>L-1)l0=L-1;
            int l1=l0+1; if(l1>L-1)l1=L-1;
            float ft=lc-l0; if(ft<0)ft=0; if(ft>1)ft=1;
            for(int c=0;c<3;c++) out[i*3+c]=mixf(levels[l0][i*3+c],levels[l1][i*3+c],ft);
        }
        memcpy(acc,out,sizeof(float)*npix*3);
        free(out);
        for(int l=1;l<L;l++) free(levels[l]);
        free(tmpbuf);
    }

    unsigned char *png=(unsigned char*)malloc(npix*3);
    for(long i=0;i<npix;i++){
        for(int c=0;c<3;c++){
            float v=acc[i*3+c];
            if(F->linear) v=l2s(v);
            if(v<0)v=0; if(v>1)v=1;
            png[i*3+c]=(unsigned char)(v*255.0f+0.5f);
        }
    }
    if(!stbi_write_png(F->path, w, h, 3, png, w*3)) fprintf(stderr,"png fail %s\n", F->path);
    free(png); free(acc); free(depth);
}

/* ---------------- packet parse ---------------- */
static int read_line(FILE *f,char *buf,int cap){ return fgets(buf,cap,f)?1:0; }

static void parse_frame(FILE *f, Frame *F){
    memset(F,0,sizeof(*F));
    F->w=1920; F->h=1080; F->K=1; F->aa=1;
    F->sun_str=1; F->amb_hemi=1;
    F->ftop=1; F->fbot=0.55f; F->fx=0.72f; F->fz=0.86f;
    F->fog_den=0; F->calpha=0; F->dof_ap=0;
    F->shadows=0; F->ao=1; F->shk=1; F->shsoft=0; F->shstr=1;
    F->linear=1;
    F->sky_top=v3(0.3f,0.6f,0.85f); F->sky_hor=v3(0.7f,0.85f,0.95f); F->sky_amb=v3(0.5f,0.55f,0.6f);
    F->sun_col=v3(1,0.96f,0.9f); F->fog_col=v3(0.75f,0.87f,0.95f);
    F->ccol=v3(1,1,1);
    char line[16384];
    int n;
    while(read_line(f,line,sizeof line)){
        if(line[0]=='#'||line[0]=='\n'||line[0]=='\r') continue;
        char key[64];
        n=0;
        if(sscanf(line,"%63s %n",key,&n)<1) continue;
        const char *p=line+n;
        if(!strcmp(key,"END")) return;
        else if(!strcmp(key,"PATH")) sscanf(p,"%511s",F->path);
        else if(!strcmp(key,"SIZE")) sscanf(p,"%d %d",&F->w,&F->h);
        else if(!strcmp(key,"SUB")){ sscanf(p,"%d",&F->K); if(F->K>MAXSUB)F->K=MAXSUB; if(F->K<1)F->K=1; }
        else if(!strcmp(key,"CAM")){
            int k=0; float x,y,z,ya,pa,fo;
            if(sscanf(p,"%d %f %f %f %f %f %f",&k,&x,&y,&z,&ya,&pa,&fo)==7 && k>=0 && k<F->K){
                F->cam[k]=v3(x,y,z); F->yaw[k]=ya*PI/180.f; F->pitch[k]=pa*PI/180.f; F->fov[k]=fo;
            }
        }
        else if(!strcmp(key,"SUN")){ sscanf(p,"%f %f %f %f %f %f %f",&F->sun_dir.r,&F->sun_dir.g,&F->sun_dir.b,&F->sun_col.r,&F->sun_col.g,&F->sun_col.b,&F->sun_str); F->sun_dir=vnorm(F->sun_dir); }
        else if(!strcmp(key,"SKY")){ sscanf(p,"%f %f %f %f %f %f %f %f %f",&F->sky_top.r,&F->sky_top.g,&F->sky_top.b,&F->sky_hor.r,&F->sky_hor.g,&F->sky_hor.b,&F->sky_amb.r,&F->sky_amb.g,&F->sky_amb.b); }
        else if(!strcmp(key,"FOG")){ sscanf(p,"%f %f %f %f",&F->fog_col.r,&F->fog_col.g,&F->fog_col.b,&F->fog_den); }
        else if(!strcmp(key,"SHADE")){ sscanf(p,"%f %f %f %f",&F->ftop,&F->fbot,&F->fx,&F->fz); }
        else if(!strcmp(key,"HEMI")){ sscanf(p,"%f",&F->amb_hemi); }
        else if(!strcmp(key,"CLOUD")){ sscanf(p,"%f %f %f %f %f %f %f %f",&F->cy,&F->cscale,&F->cox,&F->coy,&F->ccol.r,&F->ccol.g,&F->ccol.b,&F->calpha); }
        else if(!strcmp(key,"DOF")){ sscanf(p,"%f %f %f",&F->dof_focus,&F->dof_ap,&F->dof_max); }
        else if(!strcmp(key,"SHADOW")){ sscanf(p,"%d %d %d %f %f",&F->shadows,&F->ao,&F->shk,&F->shsoft,&F->shstr); }
        else if(!strcmp(key,"FLAGS")){ sscanf(p,"%d %d",&F->linear,&F->aa); }
        else if(!strcmp(key,"BOX")){
            sscanf(p,"%d",&F->nbox);
            if(F->nbox>MAXBOX){ fprintf(stderr,"too many boxes\n"); F->nbox=MAXBOX; }
            for(int i=0;i<F->nbox;i++){
                if(!read_line(f,line,sizeof line)) return;
                Box *b=&F->box[i];
                int sk;
                int m=sscanf(line,"%f %f %f %f %f %f %f %f %f %f %f %d %f %f %f",
                    &b->pivot[0],&b->pivot[1],&b->pivot[2],&b->yaw,&b->pitch,
                    &b->lc[0],&b->lc[1],&b->lc[2],&b->half[0],&b->half[1],&b->half[2],
                    &sk,&b->flat[0],&b->flat[1],&b->flat[2]);
                if(m<12){ fprintf(stderr,"bad box line %d\n",i); exit(2); }
                b->skin=sk;
                if(m<15){ b->flat[0]=b->flat[1]=b->flat[2]=1; }
                b->yaw*=PI/180.f; b->pitch*=PI/180.f;
                if(!read_line(f,line,sizeof line)) return;
                char *s=line;
                for(int u=0;u<6;u++){
                    int a,b2,c2,d2,consumed=0;
                    if(sscanf(s,"%d %d %d %d%n",&a,&b2,&c2,&d2,&consumed)==4){
                        b->uv[u][0]=a;b->uv[u][1]=b2;b->uv[u][2]=c2;b->uv[u][3]=d2;
                        s+=consumed;
                    } else { b->uv[u][0]=b->uv[u][1]=b->uv[u][2]=b->uv[u][3]=0; }
                }
            }
        }
        else if(!strcmp(key,"QUAD")){
            sscanf(p,"%d",&F->nquad);
            if(F->nquad>MAXQUAD){ fprintf(stderr,"too many quads\n"); F->nquad=MAXQUAD; }
            for(int i=0;i<F->nquad;i++){
                if(!read_line(f,line,sizeof line)) return;
                Quad *q=&F->quad[i];
                int it; float ad;
                int m=sscanf(line,"%f %f %f %f %f %f %f %f %f %d %f %f %f %f",
                    &q->c[0],&q->c[1],&q->c[2],&q->u[0],&q->u[1],&q->u[2],
                    &q->v[0],&q->v[1],&q->v[2],&it,&ad,&q->tint.r,&q->tint.g,&q->tint.b);
                if(m<11){ fprintf(stderr,"bad quad\n"); exit(2); }
                q->item=it;
                if(m<14) q->tint=v3(1,1,1);
            }
        }
        else if(!strcmp(key,"SPRITE")){
            sscanf(p,"%d",&F->nspr);
            if(F->nspr>MAXSPR){ fprintf(stderr,"too many sprites\n"); F->nspr=MAXSPR; }
            for(int i=0;i<F->nspr;i++){
                if(!read_line(f,line,sizeof line)) return;
                Sprite *s=&F->spr[i];
                int it; float ad;
                int m=sscanf(line,"%f %f %f %f %f %d %f %f %f %f",
                    &s->c[0],&s->c[1],&s->c[2],&s->hw,&s->hh,&it,&ad,
                    &s->tint.r,&s->tint.g,&s->tint.b);
                if(m<7){ fprintf(stderr,"bad sprite\n"); exit(2); }
                s->item=it;
                if(m<10) s->tint=v3(1,1,1);
            }
        }
    }
}

int main(int argc, char **argv){
    if(argc<2){ fprintf(stderr,"usage: voxrender world.bin\n"); return 1; }
    FILE *wf=fopen(argv[1],"rb");
    if(!wf){ perror("world"); return 1; }
    char magic[4];
    if(fread(magic,1,4,wf)!=4 || memcmp(magic,"VWLD",4)){ fprintf(stderr,"bad magic\n"); return 1; }
    int32_t ver=0; fread(&ver,4,1,wf);
    fread(&Wld.W,4,1,wf); fread(&Wld.H,4,1,wf); fread(&Wld.D,4,1,wf);
    fread(&Wld.ntypes,4,1,wf);
    long ncell=(long)Wld.W*Wld.H*Wld.D;
    Wld.blocks=(unsigned char*)malloc(ncell);
    if(fread(Wld.blocks,1,ncell,wf)!=(size_t)ncell){ fprintf(stderr,"blocks read fail\n"); return 1; }
    Wld.type_flags=(unsigned char*)calloc(Wld.ntypes?Wld.ntypes:1,1);
    fread(Wld.type_flags,1,Wld.ntypes,wf);
    Wld.tex=(unsigned char*)malloc((long)Wld.ntypes*3*16*16*3);
    fread(Wld.tex,1,(long)Wld.ntypes*3*16*16*3,wf);
    fread(&Wld.nskins,4,1,wf);
    if(Wld.nskins>0){ Wld.skins=(unsigned char*)malloc((long)Wld.nskins*64*64*4); fread(Wld.skins,1,(long)Wld.nskins*64*64*4,wf); }
    fread(&Wld.nitems,4,1,wf);
    if(Wld.nitems>0){ Wld.items=(unsigned char*)malloc((long)Wld.nitems*16*16*4); fread(Wld.items,1,(long)Wld.nitems*16*16*4,wf); }
    fread(&Wld.cw,4,1,wf); fread(&Wld.ch,4,1,wf);
    if(Wld.cw>0&&Wld.ch>0){ Wld.cloud=(unsigned char*)malloc((long)Wld.cw*Wld.ch); fread(Wld.cloud,1,(long)Wld.cw*Wld.ch,wf); }
    fclose(wf);
    fprintf(stderr,"world %dx%dx%d types=%d skins=%d items=%d cloud=%dx%d\n",
        Wld.W,Wld.H,Wld.D,Wld.ntypes,Wld.nskins,Wld.nitems,Wld.cw,Wld.ch);

    Frame F;
    char line[16384];
    while(fgets(line,sizeof line,stdin)){
        if(!strncmp(line,"FRAME",5)){
            parse_frame(stdin,&F);
            g_nbox=F.nbox; g_box=F.box;
            g_nquad=F.nquad; g_quad=F.quad;
            g_nspr=F.nspr; g_spr=F.spr;
            if(F.path[0]) render_frame(&F);
            else fprintf(stderr,"no PATH\n");
        }
    }
    return 0;
}
