#include <stdio.h>
#include <stdlib.h>
#include <omp.h>
#define BS 64

static int N;
static int *A, *B, *C;

static void init(void) {
    for (int i = 0; i < N; i++)
        for (int j = 0; j < N; j++) { A[i*N + j] = (i + j) % 7; B[i*N + j] = (i * j) % 5; }
}
static void zero(void) { for (long i = 0; i < (long)N * N; i++) C[i] = 0; }
static long checksum(void) { long s = 0; for (long i = 0; i < (long)N * N; i++) s += C[i]; return s; }

static void mm_ijk(void) {
    for (int i = 0; i < N; i++)
        for (int j = 0; j < N; j++) {
            int s = 0;
            for (int k = 0; k < N; k++) s += A[i*N + k] * B[k*N + j];
            C[i*N + j] = s;
        }
}
static void mm_ikj(void) {
    for (int i = 0; i < N; i++)
        for (int k = 0; k < N; k++) {
            int a = A[i*N + k];
            for (int j = 0; j < N; j++) C[i*N + j] += a * B[k*N + j];
        }
}
static void mm_tiled(void) {
    for (int ii = 0; ii < N; ii += BS)
        for (int kk = 0; kk < N; kk += BS)
            for (int jj = 0; jj < N; jj += BS)
                for (int i = ii; i < ii + BS; i++)
                    for (int k = kk; k < kk + BS; k++) {
                        int a = A[i*N + k];
                        for (int j = jj; j < jj + BS; j++) C[i*N + j] += a * B[k*N + j];
                    }
}
static void mm_tiled_omp(void) {
    #pragma omp parallel for schedule(static)
    for (int ii = 0; ii < N; ii += BS)
        for (int kk = 0; kk < N; kk += BS)
            for (int jj = 0; jj < N; jj += BS)
                for (int i = ii; i < ii + BS; i++)
                    for (int k = kk; k < kk + BS; k++) {
                        int a = A[i*N + k];
                        for (int j = jj; j < jj + BS; j++) C[i*N + j] += a * B[k*N + j];
                    }
}

typedef void (*fn)(void);
static double run(const char *name, fn f, double base) {
    zero();
    double t0 = omp_get_wtime();
    f();
    double t = omp_get_wtime() - t0;
    printf("%-20s %8.3f s  checksum=%ld", name, t, checksum());
    if (base > 0) printf("  speedup=%.2fx", base / t);
    printf("\n");
    return t;
}

int main(int argc, char **argv) {
    N = argc > 1 ? atoi(argv[1]) : 1024;
    if (N % BS != 0) { printf("N must be a multiple of %d\n", BS); return 1; }
    A = malloc(sizeof(int) * N * N); B = malloc(sizeof(int) * N * N); C = malloc(sizeof(int) * N * N);
    init();
    printf("N=%d, block=%d, threads=%d\n", N, BS, omp_get_max_threads());
    double base = run("ijk (naive)", mm_ijk, 0);
    run("ikj (interchange)", mm_ikj, base);
    run("ikj tiled", mm_tiled, base);
    run("tiled + OpenMP", mm_tiled_omp, base);
    return 0;
}
