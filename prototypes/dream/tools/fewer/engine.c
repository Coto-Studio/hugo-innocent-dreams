#include <math.h>
#include <pthread.h>
#include <stdatomic.h>
#include <stdlib.h>
#include <string.h>
#define TS 64
#define NP 11
#define MAXT 16
typedef struct {
  int n, W, H, threads, mode, kind;
  const float *P, *pos, *op_extra;
  float pixel;
  const float *target, *weight, *cw, *base;
  float *image;
  double loss[MAXT];
  float *grad[MAXT];
  int tx, ty; int *start; int *list;
  atomic_int next;
} Job;
typedef struct { float ca, sa, h, br, b, r, op, dop, fe, dfe, c[4], fade; int x0, x1, y0, y1; float mx, my; } S;
static inline void setup(const Job *J, int i, S *s) {
  const float *p = J->P + i*NP; float a = p[2];
  s->mx = J->pos[2*i]; s->my = J->pos[2*i+1]; s->ca = cosf(a); s->sa = sinf(a); s->h = p[3]; s->br = p[4]; s->b = p[4]*p[3]; s->r = p[5];
  s->op = p[5] < 24.f ? .62f+.38f*p[5]/24.f : 1.f; s->dop = p[5] < 24.f ? .38f/24.f : 0.f;
  if (J->op_extra) { s->op *= J->op_extra[i]; s->dop *= J->op_extra[i]; }
  s->fe = fmaxf(.7f*p[5], J->pixel); s->dfe = .7f*p[5] > J->pixel ? .7f : 0.f;
  if (J->kind == 0) { s->c[0] = p[6]; s->c[1] = p[7]; s->c[2] = p[8]; s->c[3] = 1.f; }
  else if (J->kind == 1) { s->c[0] = s->c[1] = s->c[2] = 0.f; s->c[3] = p[7]; }
  else { s->c[0] = s->c[1] = s->c[2] = s->c[3] = p[7]; }
  s->fade = J->kind == 0 ? p[10] : 0.f;
  float R = s->r+J->pixel+.5f, lo = -R-fmaxf(s->b, 0), hi = R-fminf(s->b, 0);
  float hx = fabsf(s->ca)*s->h, hy = fabsf(s->sa)*s->h;
  float ax = -s->sa*lo, bx = -s->sa*hi, ay = s->ca*lo, by = s->ca*hi;
  s->x0 = (int)floorf(s->mx-hx+fminf(ax, bx)-.5f); s->x1 = (int)ceilf(s->mx+hx+fmaxf(ax, bx)+.5f);
  s->y0 = (int)floorf(s->my-hy+fminf(ay, by)-.5f); s->y1 = (int)ceilf(s->my+hy+fmaxf(ay, by)+.5f);
}
static inline int span(const S *s, float R, int y, int xa, int xb, int *a, int *b) {
  float dy = y+.5f-s->my, lo = -1e9f, hi = 1e9f;
  if (fabsf(s->ca) > 1e-4f) { float p = (-s->h-dy*s->sa)/s->ca, q = (s->h-dy*s->sa)/s->ca; lo = fmaxf(lo, fminf(p, q)); hi = fminf(hi, fmaxf(p, q)); }
  else if (fabsf(dy) > s->h+1) return 0;
  float l = -R-fmaxf(s->b, 0), g = R-fminf(s->b, 0);
  if (fabsf(s->sa) > 1e-4f) { float p = (dy*s->ca-l)/s->sa, q = (dy*s->ca-g)/s->sa; lo = fmaxf(lo, fminf(p, q)); hi = fminf(hi, fmaxf(p, q)); }
  else if (dy*s->ca < l || dy*s->ca > g) return 0;
  int u = (int)ceilf(fmaxf(lo+s->mx-.5f, -1e6f)), v = (int)floorf(fminf(hi+s->mx-.5f, 1e6f));
  *a = u > xa ? u : xa; *b = v < xb-1 ? v : xb-1;
  return *a <= *b;
}
static inline void alphas(const S *s, int y, int a, int n, float *restrict out) {
  float dy = y+.5f-s->my, dx0 = a+.5f-s->mx, ca = s->ca, sa = s->sa, ih = 1/s->h, b = s->b, br2 = 2*s->br, r = s->r, ife = 1/s->fe, op = s->op, k = .5f-.35f*r*ife;
#pragma clang loop vectorize(enable) interleave(enable)
  for (int i = 0; i < n; i++) {
    float dx = dx0+i, u = (dx*ca+dy*sa)*ih, u2 = u*u, v = dy*ca-dx*sa+b*u2, sl = br2*u;
    float d = fabsf(v)/sqrtf(1+sl*sl), w = r*(1-u2)*(1+.6f*u2), e = (w-d)*ife+k;
    e = e < 0 ? 0 : e; e = e > 1 ? 1 : e; e = u2 < 1 ? e : 0;
    out[i] = e*e*(3-2*e)*op;
  }
}
static void *run(void *arg) {
  void **A = arg; Job *J = A[0]; int me = (int)(long)A[1];
  size_t cap = 1 << 20; float *st = malloc(cap*5*sizeof(float)); int scap = 1 << 16; int *seg = malloc(scap*5*sizeof(int));
  float C[4][TS*TS], G[4][TS*TS], Tr[TS*TS]; double loss = 0; float *grad = J->grad[me];
  for (;;) {
    int t = atomic_fetch_add(&J->next, 1); if (t >= J->tx*J->ty) break;
    int X0 = (t % J->tx)*TS, Y0 = (t/J->tx)*TS, X1 = X0+TS < J->W ? X0+TS : J->W, Y1 = Y0+TS < J->H ? Y0+TS : J->H;
    memset(C, 0, sizeof C);
    if (J->base) for (int y = Y0; y < Y1; y++) for (int x = X0; x < X1; x++) for (int c = 0; c < 4; c++) C[c][(y-Y0)*TS+x-X0] = J->base[((size_t)y*J->W+x)*4+c];
    size_t used = 0; int ns = 0;
    for (int q = J->start[t]; q < J->start[t+1]; q++) {
      int i = J->list[q]; S s; setup(J, i, &s); float R = s.r+J->pixel;
      int ya = s.y0 > Y0 ? s.y0 : Y0, yb = s.y1 < Y1-1 ? s.y1 : Y1-1;
      for (int y = ya; y <= yb; y++) {
        int a, b; if (!span(&s, R, y, X0, X1, &a, &b)) continue;
        int n = b-a+1, o = (y-Y0)*TS+a-X0;
        if (used+n > cap) { cap *= 2; st = realloc(st, cap*5*sizeof(float)); }
        if (ns == scap) { scap *= 2; seg = realloc(seg, scap*5*sizeof(int)); }
        float *restrict al = st+used; float *restrict save = st+cap;
        alphas(&s, y, a, n, al);
        if (J->mode) { seg[ns*5] = i; seg[ns*5+1] = y; seg[ns*5+2] = a; seg[ns*5+3] = n; seg[ns*5+4] = (int)used; ns++; }
        float u0 = ((a+.5f-s.mx)*s.ca+(y+.5f-s.my)*s.sa)/s.h, us = s.ca/s.h;
        for (int c = 0; c < 4; c++) {
          float *restrict Cc = C[c]+o; float k = s.c[c], ka = s.c[3], fd = c < 3 ? s.fade : 0.f;
          if (J->mode) { float *restrict sv = save; (void)sv; }
#pragma clang loop vectorize(enable)
          for (int j = 0; j < n; j++) Cc[j] = Cc[j]*(1-al[j]*ka)+al[j]*(k+fd*(u0+us*j));
        }
        if (J->mode) used += n;
      }
    }
    if (J->image) for (int y = Y0; y < Y1; y++) for (int x = X0; x < X1; x++) for (int c = 0; c < 4; c++) J->image[((size_t)y*J->W+x)*4+c] = C[c][(y-Y0)*TS+x-X0];
    if (!J->mode) continue;
    for (int y = Y0; y < Y1; y++) for (int x = X0; x < X1; x++) {
      int o = (y-Y0)*TS+x-X0; size_t f = (size_t)y*J->W+x; float w = J->weight[f];
      for (int c = 0; c < 4; c++) { float e = C[c][o]-J->target[f*4+c]; loss += w*J->cw[c]*e*e; G[c][o] = 2*w*J->cw[c]*e; }
      Tr[o] = 1;
    }
    static __thread float *undo = 0; static __thread size_t ucap = 0; (void)undo; (void)ucap;
    for (int k = ns-1; k >= 0; k--) {
      int i = seg[k*5], y = seg[k*5+1], a = seg[k*5+2], n = seg[k*5+3]; const float *restrict al = st+seg[k*5+4]; S s;
      setup(J, i, &s); int o = (y-Y0)*TS+a-X0;
      float *restrict g = grad+(size_t)i*NP; float ka = s.c[3];
      float ga[TS], gu[TS], u0 = ((a+.5f-s.mx)*s.ca+(y+.5f-s.my)*s.sa)/s.h, us = s.ca/s.h;
      for (int j = 0; j < n; j++) ga[j] = gu[j] = 0;
      float dl = 0;
      if (J->mode == 1) {
        for (int c = 0; c < 4; c++) {
          float *restrict Cc = C[c]+o, *restrict Gc = G[c]+o; float kc = s.c[c], gc = 0, gf = 0, fd = c < 3 ? s.fade : 0.f, on = J->kind == 0 && c < 3 ? 1.f : 0.f;
#pragma clang loop vectorize(enable)
          for (int j = 0; j < n; j++) {
            float keep = 1-al[j]*ka; keep = keep < 1e-3f ? 1e-3f : keep;
            float uu = u0+us*j, kk = kc+fd*uu, under = (Cc[j]-al[j]*kk)/keep; under = under < 0 ? 0 : under; under = under > 1 ? 1 : under;
            ga[j] += Gc[j]*(kk-under*ka); gu[j] += Gc[j]*al[j]*fd; gf += on*Gc[j]*al[j]*uu; gc += Gc[j]*al[j]*(J->kind == 1 ? (c == 3 ? 1-under : -under) : J->kind == 2 ? 1-under : 1); Gc[j] *= 1-al[j]*ka; Cc[j] = under;
          }
          if (J->kind == 0) { if (c < 3) { g[6+c] += gc; g[10] += gf; } } else g[7] += gc;
        }
        float dy = y+.5f-s.my, dx0 = a+.5f-s.mx, ca = s.ca, sa = s.sa, ih = 1/s.h, b = s.b, br = s.br, h = s.h, r = s.r, ife = 1/s.fe, op = s.op, kk = .5f-.35f*r*ife;
        float gx = 0, gy = 0, gt = 0, gh = 0, gb = 0, gr = 0, kdf = s.dfe*ife, dop = s.dop/s.op;
#pragma clang loop vectorize(enable)
        for (int j = 0; j < n; j++) {
          float dx = dx0+j, lx = dx*ca+dy*sa, ly = dy*ca-dx*sa, u = lx*ih, u2 = u*u, v = ly+b*u2, sl = 2*br*u, q2 = 1+sl*sl, iq = 1/sqrtf(q2);
          float av = fabsf(v), d = av*iq, shp = (1-u2)*(1+.6f*u2), w = r*shp, e = (w-d)*ife+kk;
          float in = (e > 0 && e < 1 && u2 < 1) ? 1.f : 0.f;
          float G0 = ga[j]*op*6*e*(1-e)*in*ife;
          float sg = v < 0 ? -1.f : 1.f, dv = -G0*sg*iq, ds = G0*av*sl*iq/q2, dw = G0;
          float du = dw*r*u*(-.8f-2.4f*u2)+dv*2*b*u+ds*2*br+gu[j];
          float dlx = du*ih;
          gx += -dlx*ca+dv*sa; gy += -dlx*sa-dv*ca; gt += dlx*ly-dv*lx;
          gh += -du*u*ih+dv*br*u2; gb += dv*h*u2+ds*2*u;
          gr += dw*(shp-.35f)-G0*(e-.5f)*kdf*s.fe+ga[j]*al[j]*dop;
        }
        g[0] += gx; g[1] += gy; g[2] += gt; g[3] += gh; g[4] += gb; g[5] += gr;
      } else {
        for (int c = 0; c < 4; c++) {
          float *restrict Cc = C[c]+o, *restrict Gc = G[c]+o; float kc = s.c[c], cwc = J->cw[c], fd = c < 3 ? s.fade : 0.f;
          const float *restrict wt = J->weight+(size_t)y*J->W+a; float *restrict T = Tr+o; float acc = 0;
#pragma clang loop vectorize(enable)
          for (int j = 0; j < n; j++) {
            float keep = 1-al[j]*ka; keep = keep < 1e-3f ? 1e-3f : keep;
            float uu = u0+us*j, kk = kc+fd*uu, under = (Cc[j]-al[j]*kk)/keep; under = under < 0 ? 0 : under; under = under > 1 ? 1 : under;
            float d = al[j]*(under*ka-kk); acc += Gc[j]*d+wt[j]*cwc*T[j]*T[j]*d*d; Gc[j] *= 1-al[j]*ka; Cc[j] = under;
          }
          dl += acc;
        }
        for (int j = 0; j < n; j++) Tr[o+j] *= 1-al[j]*ka;
        g[0] += dl; for (int j = 0; j < n; j++) g[1] += al[j]*Tr[o+j]/(1-al[j]*ka+1e-3f);
      }
    }
  }
  J->loss[me] = loss; free(st); free(seg); return 0;
}
double engine(int n, const float *P, const float *pos, const float *op_extra, int kind, int W, int H, float pixel, const float *target, const float *weight, const float *cw, const float *base, float *image, float *grad, int mode, int threads) {
  Job J = {.n = n, .W = W, .H = H, .threads = threads, .mode = mode, .kind = kind, .P = P, .pos = pos, .op_extra = op_extra, .pixel = pixel, .target = target, .weight = weight, .cw = cw, .base = base, .image = image};
  J.tx = (W+TS-1)/TS; J.ty = (H+TS-1)/TS; int nt = J.tx*J.ty; J.start = calloc(nt+2, sizeof(int));
  int *box = malloc(sizeof(int)*4*(n+1));
  for (int i = 0; i < n; i++) { S s; setup(&J, i, &s); int *b = box+4*i;
    b[0] = s.x0 < 0 ? 0 : s.x0/TS; b[1] = s.x1 < 0 ? -1 : s.x1/TS; b[2] = s.y0 < 0 ? 0 : s.y0/TS; b[3] = s.y1 < 0 ? -1 : s.y1/TS;
    if (b[1] >= J.tx) b[1] = J.tx-1; if (b[3] >= J.ty) b[3] = J.ty-1;
    for (int y = b[2]; y <= b[3]; y++) for (int x = b[0]; x <= b[1]; x++) J.start[y*J.tx+x+2]++; }
  for (int t = 0; t < nt; t++) J.start[t+2] += J.start[t+1];
  J.list = malloc(sizeof(int)*(J.start[nt+1]+1));
  for (int i = 0; i < n; i++) { int *b = box+4*i; for (int y = b[2]; y <= b[3]; y++) for (int x = b[0]; x <= b[1]; x++) J.list[J.start[y*J.tx+x+1]++] = i; }
  pthread_t T[MAXT]; void *A[MAXT][2]; atomic_store(&J.next, 0);
  for (int t = 0; t < threads; t++) { J.grad[t] = mode ? calloc((size_t)(n+1)*NP, sizeof(float)) : 0; A[t][0] = &J; A[t][1] = (void *)(long)t; pthread_create(&T[t], 0, run, A[t]); }
  double loss = 0;
  for (int t = 0; t < threads; t++) { pthread_join(T[t], 0); loss += J.loss[t]; if (mode) { for (size_t k = 0; k < (size_t)n*NP; k++) grad[k] += J.grad[t][k]; free(J.grad[t]); } }
  free(box); free(J.start); free(J.list); return loss;
}
