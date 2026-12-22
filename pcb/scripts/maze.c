/* Two-layer PathFinder (negotiated congestion) maze router. Driven by route_nets.py; see there.
 * stdin: binary problem, stdout: text paths. Grid cells, 8 directions, 2 layers, 2 track widths.
 * Hard rule  = static maps (pads, holes, edges, locked copper): own[] == 0 free, == net only that net, 255 nobody.
 * Soft rule  = other routed nets: overlap allowed early, priced up every iteration until none is left. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include <math.h>

static int W, H, N, NN, ITERS;
enum { T1, T2, V, MAPS };
static uint8_t *stat_[MAPS][2];       /* static owner per map and layer */
static uint8_t *occ[MAPS][2];         /* number of nets whose copper forbids this cell */
static float *hist[2], *dist;
static uint8_t *mark;                 /* scratch for union stamps */
static float BCOST, VIACOST;

typedef struct { int n; int *c; } Cells;            /* cell index incl. layer: l*N + y*W + x */
typedef struct { int wide, nisl; Cells *isl; Cells path; int bad, cx, cy; } Net;
static Net *net;
static int rad[2][MAPS], vrad[MAPS];                /* stamp radius^2 (cells^2 * 100), [own width][map], via */

static void push(Cells *a, int v) { if ((a->n & (a->n - 1)) == 0) a->c = realloc(a->c, sizeof(int) * (a->n ? a->n * 2 : 1)); a->c[a->n++] = v; }

static void stamp(Net *t, int sign) {
    for (int m = 0; m < MAPS; m++) for (int l = 0; l < 2; l++) {
        Cells done = {0, 0};
        for (int i = 0; i < t->path.n; i++) {
            int c = t->path.c[i], cl = c / N, p = c % N, x = p % W, y = p / W;
            int via = i + 1 < t->path.n && t->path.c[i + 1] % N == p && t->path.c[i + 1] != c;
            via |= i > 0 && t->path.c[i - 1] % N == p && t->path.c[i - 1] != c;
            if (cl != l && !via) continue;
            int r2 = via ? vrad[m] : rad[t->wide][m], r = (int)sqrt(r2 / 100.0) + 1;
            for (int dy = -r; dy <= r; dy++) for (int dx = -r; dx <= r; dx++) {
                if ((dx * dx + dy * dy) * 100 >= r2) continue;
                int X = x + dx, Y = y + dy;
                if (X < 0 || Y < 0 || X >= W || Y >= H) continue;
                int q = Y * W + X;
                if (!mark[q]) { mark[q] = 1; push(&done, q); occ[m][l][q] += sign; }
            }
        }
        for (int i = 0; i < done.n; i++) mark[done.c[i]] = 0;
        free(done.c);
    }
}

/* binary heap */
typedef struct { float f; int c; } Hn;
static Hn *hp; static int hn, hcap;
static void hpush(float f, int c) {
    if (hn == hcap) hp = realloc(hp, sizeof(Hn) * (hcap = hcap ? hcap * 2 : 1 << 16));
    int i = hn++;
    while (i && hp[(i - 1) / 2].f > f) { hp[i] = hp[(i - 1) / 2]; i = (i - 1) / 2; }
    hp[i] = (Hn){f, c};
}
static Hn hpop(void) {
    Hn top = hp[0], x = hp[--hn]; int i = 0;
    for (;;) { int k = 2 * i + 1; if (k >= hn) break; if (k + 1 < hn && hp[k + 1].f < hp[k].f) k++; if (hp[k].f >= x.f) break; hp[i] = hp[k]; i = k; }
    if (hn) hp[i] = x;
    return top;
}

static const int DX[8] = {1, 1, 0, -1, -1, -1, 0, 1}, DY[8] = {0, 1, 1, 1, 0, -1, -1, -1};
static float pres;

static int allowed(int id, int m, int l, int p) { uint8_t s = stat_[m][l][p]; return s == 0 || s == id; }
static int viaok(int id, int p) { return allowed(id, V, 0, p) && allowed(id, V, 1, p); }
static float cellcost(int m, int l, int p) { return (l ? BCOST : 1.0f) * (1 + hist[l][p]) * (1 + pres * occ[m][l][p]); }
static float viacost(int p) { return VIACOST * (1 + hist[0][p] + hist[1][p]) * (1 + pres * (occ[V][0][p] + occ[V][1][p])); }

static int route(int id) {
    Net *t = &net[id]; int m = t->wide ? T2 : T1;
    t->path.n = 0; t->bad = 0;
    int left = t->nisl; char *in = calloc(t->nisl, 1); in[0] = 1; left--;
    static uint8_t *goal = 0; if (!goal) goal = calloc(2 * N, 1);
    Cells tree = {0, 0};
    for (int i = 0; i < t->isl[0].n; i++) push(&tree, t->isl[0].c[i]);
    while (left) {
        for (int i = 0; i < 2 * N; i++) dist[i] = 1e30f;
        hn = 0;
        int gx0 = W, gx1 = 0, gy0 = H, gy1 = 0, ng = 0;
        for (int k = 0; k < t->nisl; k++) if (!in[k]) for (int i = 0; i < t->isl[k].n; i++) {
            int c = t->isl[k].c[i], p = c % N;
            if (!allowed(id, m, c / N, p)) continue;
            goal[c] = k + 1; ng++;
            int x = p % W, y = p / W;
            if (x < gx0) gx0 = x; if (x > gx1) gx1 = x; if (y < gy0) gy0 = y; if (y > gy1) gy1 = y;
        }
#define HEUR(p) ({ int x_ = (p) % W, y_ = (p) / W; float a_ = x_ < gx0 ? gx0 - x_ : x_ > gx1 ? x_ - gx1 : 0, b_ = y_ < gy0 ? gy0 - y_ : y_ > gy1 ? y_ - gy1 : 0; (a_ > b_ ? a_ + .414f * b_ : b_ + .414f * a_); })
        for (int i = 0; i < tree.n; i++) { int c = tree.c[i]; if (allowed(id, m, c / N, c % N) && dist[c] > 0) { dist[c] = 0; hpush(HEUR(c % N), c); } }
        int hit = -1;
        while (hn) {
            Hn h = hpop(); int c = h.c, l = c / N, p = c % N, x = p % W, y = p / W; float d = dist[c];
            if (h.f > d + HEUR(p) + 1e-3f * (1 + d)) continue;
            if (goal[c]) { hit = c; break; }
            for (int k = 0; k < 8; k++) {
                int X = x + DX[k], Y = y + DY[k]; if (X < 0 || Y < 0 || X >= W || Y >= H) continue;
                int q = Y * W + X; if (!allowed(id, m, l, q)) continue;
                float nd = d + ((k & 1) ? 1.4142f : 1.0f) * cellcost(m, l, q);
                if (nd < dist[l * N + q]) { dist[l * N + q] = nd; hpush(nd + HEUR(q), l * N + q); }
            }
            int o = (1 - l) * N + p;
            if (dist[o] > d && viaok(id, p) && allowed(id, m, 1 - l, p)) {
                float nd = d + viacost(p);
                if (nd < dist[o]) { dist[o] = nd; hpush(nd + HEUR(p), o); }
            }
        }
        int k = hit < 0 ? -1 : goal[hit] - 1;
        for (int i = 0; i < t->nisl; i++) for (int j = 0; j < t->isl[i].n; j++) goal[t->isl[i].c[j]] = 0;
        if (hit < 0) { t->bad = 1; break; }
        /* backtrace on dist, keeping direction when it is as good */
        int c = hit, dir = -1; push(&t->path, -1);
        push(&t->path, c); push(&tree, c);
        while (dist[c] > 0) {
            int l = c / N, p = c % N, x = p % W, y = p / W, best = -1, bd = -1; float bv = 1e30f;
            float cc = cellcost(m, l, p);
            for (int j = 0; j < 8; j++) {
                int X = x + DX[j], Y = y + DY[j]; if (X < 0 || Y < 0 || X >= W || Y >= H) continue;
                int q = l * N + Y * W + X; if (dist[q] >= dist[c]) continue;
                float v = dist[q] + ((j & 1) ? 1.4142f : 1.0f) * cc - (j == dir ? 0.02f : 0);
                if (v < bv) { bv = v; best = q; bd = j; }
            }
            int o = (1 - l) * N + p;
            if (dist[o] < dist[c] && viaok(id, p) && dist[o] + viacost(p) < bv - 0.03f) { best = o; bd = -1; }
            c = best; dir = bd; push(&t->path, c); push(&tree, c);
        }
        in[k] = 1; left--;
        for (int i = 0; i < t->isl[k].n; i++) push(&tree, t->isl[k].c[i]);
    }
    free(tree.c); free(in);
    return t->bad;
}

/* path has -1 separators; stamp() must not see them */
static void clean(Net *t, Cells *o) { o->n = 0; o->c = 0; for (int i = 0; i < t->path.n; i++) push(o, t->path.c[i]); }

static int overlaps(int id) {  /* cells of this net that sit in another net's forbidden zone (own stamp removed) */
    Net *t = &net[id]; int m = t->wide ? T2 : T1, n = 0;
    for (int i = 0; i < t->path.n; i++) {
        int c = t->path.c[i]; if (c < 0) continue;
        int l = c / N, p = c % N; int via = i + 1 < t->path.n && t->path.c[i + 1] >= 0 && t->path.c[i + 1] % N == p;
        if (occ[m][l][p]) { n++; hist[l][p] += 0.6f; if (n == 1) { net[id].cx = p % W; net[id].cy = p / W; } }
        if (via && (occ[V][0][p] || occ[V][1][p])) { n++; hist[0][p] += 0.6f; hist[1][p] += 0.6f; }
    }
    return n;
}

static void stampnet(int id, int s) {
    Net *t = &net[id], tmp = *t; Cells seg = {0, 0};
    /* split at separators; union over segments is not needed: counts stay symmetric for add/remove */
    for (int i = 0; i <= t->path.n; i++) {
        if (i == t->path.n || t->path.c[i] < 0) { if (seg.n) { tmp.path = seg; stamp(&tmp, s); } seg.n = 0; free(seg.c); seg.c = 0; }
        else push(&seg, t->path.c[i]);
    }
}

static void rd(void *p, size_t n) { if (fread(p, 1, n, stdin) != n) { fprintf(stderr, "short input\n"); exit(2); } }

int main(void) {
    int hd[4]; float fc[2]; rd(hd, 16); rd(fc, 8);
    W = hd[0]; H = hd[1]; NN = hd[2]; ITERS = hd[3]; N = W * H; BCOST = fc[0]; VIACOST = fc[1];
    rd(rad, sizeof rad); rd(vrad, sizeof vrad);
    for (int m = 0; m < MAPS; m++) for (int l = 0; l < 2; l++) { stat_[m][l] = malloc(N); rd(stat_[m][l], N); occ[m][l] = calloc(N, 1); }
    for (int l = 0; l < 2; l++) hist[l] = calloc(N, sizeof(float));
    dist = malloc(sizeof(float) * 2 * N); mark = calloc(N, 1);
    net = calloc(NN + 1, sizeof(Net));
    for (int i = 1; i <= NN; i++) {
        rd(&net[i].wide, 4); rd(&net[i].nisl, 4); net[i].isl = calloc(net[i].nisl, sizeof(Cells));
        for (int k = 0; k < net[i].nisl; k++) { int n; rd(&n, 4); net[i].isl[k].n = n; net[i].isl[k].c = malloc(4 * n + 4); rd(net[i].isl[k].c, 4 * n); }
    }
    int *dirty = malloc(sizeof(int) * (NN + 1)); for (int i = 1; i <= NN; i++) dirty[i] = 1;
    int tot = -1;
    for (int it = 0; it < ITERS; it++) {
        pres = it == 0 ? 0.3f : 0.5f * powf(1.25f, it); if (pres > 400) pres = 400;
        int bad = 0;
        for (int i = 1; i <= NN; i++) if (dirty[i]) { stampnet(i, -1); bad += route(i); stampnet(i, 1); }
        tot = 0; int nd = 0;
        for (int i = 1; i <= NN; i++) { stampnet(i, -1); int o = overlaps(i); stampnet(i, 1); dirty[i] = o > 0 || net[i].bad; tot += o + net[i].bad; nd += o > 0; }
        fprintf(stderr, "iter %d: %d nets in conflict, %d cells, %d unroutable\n", it, nd, tot, bad);
        if (bad) { for (int i = 1; i <= NN; i++) if (net[i].bad) fprintf(stderr, "  no legal path at all: net #%d\n", i); break; }   /* static obstacles: iterating cannot help */
        if (!tot) break;
        if (it % 20 == 19) { for (int i = 1; i <= NN; i++) if (dirty[i]) fprintf(stderr, " #%d@%d,%d", i, net[i].cx, net[i].cy); fprintf(stderr, "\n"); }
    }
    for (int i = 1; i <= NN; i++) { printf("%d %d", i, net[i].bad); for (int k = 0; k < net[i].path.n; k++) printf(" %d", net[i].path.c[k]); printf("\n"); }
    return tot ? 1 : 0;
}
