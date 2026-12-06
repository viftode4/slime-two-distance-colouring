/* fls.c - focused local search k-colouring (min-conflicts walk with tabu) for large sparse graphs.
 * usage: fls edges.txt k seconds seed out.txt [noise=0] [tenure=10] [up=0.01] [hits.txt]
 *   up = probability of accepting a move that increases the conflict count (all other moves are always accepted)
 *   hits.txt (optional) = after the run, one line per vertex: how often it was in a conflicting edge in samples taken every
 *   2^22 steps after the first 2^22 (to find the persistently hard region); the last line is "# samples S".
 *   edges.txt: first line "n m", then m lines "u v" (0-based), as written by npy2txt.py (same format as tabucol.c).
 * Each step picks a random conflicting vertex, moves it to the colour with the fewest same-coloured neighbours
 * (not tabu unless it improves the best), with probability `noise` to a random colour. O(k + degree) per step, so it
 * scales to 30k+ vertices where full-neighbourhood TabuCol (tabucol.c) does only ~4k steps/s.
 * exit 0 = proper colouring found (written to out.txt, one colour per line), 1 = not found (best conflicting-edge
 * count printed), 2 = input error. The caller must re-verify a colouring independently (check_col.py).
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <stdint.h>

static uint64_t rs;
static inline uint64_t rnd(void) { rs ^= rs << 13; rs ^= rs >> 7; rs ^= rs << 17; return rs; }
static double now(void) { struct timespec t; clock_gettime(CLOCK_MONOTONIC, &t); return t.tv_sec + 1e-9 * t.tv_nsec; }

int main(int argc, char **argv) {
    if (argc < 6) { fprintf(stderr, "usage: fls edges.txt k seconds seed out.txt [noise] [tenure]\n"); return 2; }
    int k = atoi(argv[2]); double secs = atof(argv[3]);
    rs = (uint64_t)atoll(argv[4]) * 0x9E3779B97F4A7C15ULL + 88172645463325252ULL; for (int i = 0; i < 8; i++) rnd();
    double noise = argc > 6 ? atof(argv[6]) : 0.0; int ten = argc > 7 ? atoi(argv[7]) : 10;
    uint64_t noise_thr = (uint64_t)(noise * 4294967296.0);
    double up = argc > 8 ? atof(argv[8]) : 0.01; uint64_t up_thr = (uint64_t)(up * 4294967296.0);
    const char *hits_path = argc > 9 ? argv[9] : NULL; long nsamp = 0;
    FILE *f = fopen(argv[1], "r"); if (!f) { perror("edges"); return 2; }
    int n; long m; if (fscanf(f, "%d %ld", &n, &m) != 2) return 2;
    int *eu = malloc(sizeof(int) * m), *ev = malloc(sizeof(int) * m); long *deg = calloc(n + 1, sizeof(long));
    for (long i = 0; i < m; i++) { if (fscanf(f, "%d %d", &eu[i], &ev[i]) != 2) return 2; deg[eu[i]]++; deg[ev[i]]++; }
    fclose(f);
    long *off = malloc(sizeof(long) * (n + 1)); off[0] = 0; for (int i = 0; i < n; i++) off[i + 1] = off[i] + deg[i];
    int *adj = malloc(sizeof(int) * 2 * m); long *fill = calloc(n, sizeof(long));
    for (long i = 0; i < m; i++) { adj[off[eu[i]] + fill[eu[i]]++] = ev[i]; adj[off[ev[i]] + fill[ev[i]]++] = eu[i]; }
    int *col = malloc(sizeof(int) * n); uint16_t *gam = calloc((size_t)n * k, sizeof(uint16_t)); long *tabu = calloc((size_t)n * k, sizeof(long));
    int *cl = malloc(sizeof(int) * n), *pos = malloc(sizeof(int) * n); int ncl = 0;
    int *ord = malloc(sizeof(int) * n); for (int i = 0; i < n; i++) ord[i] = i;
    for (int i = n - 1; i > 0; i--) { int j = rnd() % (i + 1); int t = ord[i]; ord[i] = ord[j]; ord[j] = t; }
    for (int i = 0; i < n; i++) col[i] = -1;
    for (int ii = 0; ii < n; ii++) {                       /* greedy start in random order */
        int v = ord[ii]; int best = 1 << 30, bc = 0, cnt = 0;
        for (int c = 0; c < k; c++) {
            int g = gam[(size_t)v * k + c];
            if (g < best) { best = g; bc = c; cnt = 1; } else if (g == best && rnd() % (++cnt) == 0) bc = c;
        }
        col[v] = bc;
        for (long e = off[v]; e < off[v + 1]; e++) gam[(size_t)adj[e] * k + bc]++;
    }
    long total = 0;
    for (int v = 0; v < n; v++) { pos[v] = -1; int g = gam[(size_t)v * k + col[v]]; total += g; if (g > 0) { pos[v] = ncl; cl[ncl++] = v; } }
    total /= 2; long best_total = total; double t0 = now(), last = t0; long it = 0;
    uint32_t *hits = hits_path ? calloc(n, sizeof(uint32_t)) : NULL;
    while (total > 0) {
        if ((it & 0xFFFFF) == 0) {
            double t = now();
            if (t - t0 > secs) break;
            if (t - last > 20) { fprintf(stderr, "it %ld conf %ld best %ld ncl %d t %.0fs\n", it, total, best_total, ncl, t - t0); last = t; }
        }
        if (hits && it > 0 && (it & 0x3FFFFF) == 0) { for (int i = 0; i < ncl; i++) hits[cl[i]]++; nsamp++; }
        it++;
        int v = cl[rnd() % ncl]; int old = col[v]; int c = -1;
        uint16_t *gv = gam + (size_t)v * k;
        if ((rnd() & 0xFFFFFFFFULL) < noise_thr) { c = rnd() % (k - 1); if (c >= old) c++; }
        else {
            int best = 1 << 30, cnt = 0;
            for (int cc = 0; cc < k; cc++) {
                if (cc == old) continue;
                int g = gv[cc];
                if (tabu[(size_t)v * k + cc] > it && total + g - gv[old] >= best_total) continue;   /* tabu unless it beats the best */
                if (g < best) { best = g; c = cc; cnt = 1; } else if (g == best && rnd() % (++cnt) == 0) c = cc;
            }
            if (c < 0) { c = rnd() % (k - 1); if (c >= old) c++; }
        }
        if (gv[c] > gv[old] && (rnd() & 0xFFFFFFFFULL) >= up_thr) continue;   /* uphill moves only with probability `up` (Metropolis-like) */
        total += (long)gv[c] - (long)gv[old];
        col[v] = c; tabu[(size_t)v * k + old] = it + ten + rnd() % ten;
        for (long e = off[v]; e < off[v + 1]; e++) {
            int u = adj[e]; uint16_t *gu = gam + (size_t)u * k;
            gu[old]--; gu[c]++;
            if (col[u] == old && gu[old] == 0) { int p = pos[u]; int w = cl[--ncl]; cl[p] = w; pos[w] = p; pos[u] = -1; }
            else if (col[u] == c && gu[c] == 1) { pos[u] = ncl; cl[ncl++] = u; }
        }
        { int g = gv[c]; if (g > 0 && pos[v] < 0) { pos[v] = ncl; cl[ncl++] = v; } else if (g == 0 && pos[v] >= 0) { int p = pos[v]; int w = cl[--ncl]; cl[p] = w; pos[w] = p; pos[v] = -1; } }
        if (total < best_total) best_total = total;
    }
    double t = now() - t0;
    if (hits) { FILE *h = fopen(hits_path, "w"); for (int v = 0; v < n; v++) fprintf(h, "%u\n", hits[v]); fprintf(h, "# samples %ld\n", nsamp); fclose(h); }
    if (total == 0) {
        FILE *o = fopen(argv[5], "w"); for (int v = 0; v < n; v++) fprintf(o, "%d\n", col[v]); fclose(o);
        printf("FOUND k=%d n=%d m=%ld iters=%ld time=%.1fs\n", k, n, m, it, t); return 0;
    }
    printf("NOT FOUND k=%d n=%d m=%ld iters=%ld time=%.1fs best_conflicts=%ld final=%ld\n", k, n, m, it, t, best_total, total);
    return 1;
}
