#include <stdio.h>
#include <omp.h>
#define N (1 << 24)
static unsigned a[N], b[N], c[N];

int main(void) {
    for (int i = 0; i < N; i++) { b[i] = i % 13; c[i] = i % 7; }
    for (int i = 0; i < N; i++) a[i] = 0;
    double t0, t;
    unsigned s;

    t0 = omp_get_wtime();
    for (int i = 0; i < N; i++) a[i] = b[i] * 3 + c[i];
    t = omp_get_wtime() - t0;
    s = 0; for (int i = 0; i < N; i++) s += a[i];
    printf("1 independent, serial     : %8.3f ms  sum=%u\n", t * 1e3, s);

    t0 = omp_get_wtime();
    #pragma omp parallel for
    for (int i = 0; i < N; i++) a[i] = b[i] * 3 + c[i];
    t = omp_get_wtime() - t0;
    s = 0; for (int i = 0; i < N; i++) s += a[i];
    printf("1 independent, OpenMP     : %8.3f ms  sum=%u\n", t * 1e3, s);

    a[0] = c[0];
    t0 = omp_get_wtime();
    for (int i = 1; i < N; i++) a[i] = a[i - 1] + c[i];
    t = omp_get_wtime() - t0;
    unsigned good = 0; for (int i = 0; i < N; i++) good += a[i];
    printf("2 carried dependence, serial: %6.3f ms  sum=%u\n", t * 1e3, good);

    for (int i = 1; i < N; i++) a[i] = 0;
    a[0] = c[0];
    t0 = omp_get_wtime();
    #pragma omp parallel for
    for (int i = 1; i < N; i++) a[i] = a[i - 1] + c[i];
    t = omp_get_wtime() - t0;
    s = 0; for (int i = 0; i < N; i++) s += a[i];
    printf("3 same loop forced parallel: %6.3f ms  sum=%u  %s\n", t * 1e3, s, s == good ? "MATCH" : "WRONG RESULT");

    t0 = omp_get_wtime();
    unsigned r1 = 0; for (int i = 0; i < N; i++) r1 += c[i];
    t = omp_get_wtime() - t0;
    printf("4 reduction, serial       : %8.3f ms  sum=%u\n", t * 1e3, r1);
    t0 = omp_get_wtime();
    unsigned r2 = 0;
    #pragma omp parallel for reduction(+:r2)
    for (int i = 0; i < N; i++) r2 += c[i];
    t = omp_get_wtime() - t0;
    printf("4 reduction, OpenMP       : %8.3f ms  sum=%u  %s\n", t * 1e3, r2, r2 == r1 ? "MATCH" : "WRONG RESULT");
    return 0;
}
