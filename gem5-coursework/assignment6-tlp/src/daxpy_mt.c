#include <stdio.h>
#include <stdlib.h>
#include <pthread.h>
#define MAXT 8
#define MAXN 262144
static double x[MAXN], y[MAXN];
static double part[MAXT * 8];          /* one partial sum per thread, padded to avoid false sharing */
static long N, REPS;
static int T;
static pthread_barrier_t bar;

static void *work(void *arg) {
    long t = (long)arg;
    long chunk = N / T, lo = t * chunk, hi = lo + chunk;
    for (long i = lo; i < hi; i++) { x[i] = (double)(i % 7); y[i] = (double)(i % 5); }
    pthread_barrier_wait(&bar);
    const double a = 3.0;
    for (long r = 0; r < REPS; r++) {
        for (long i = lo; i < hi; i += 4) {          /* daxpy: y = a*x + y, unrolled by 4 */
            y[i]     += a * x[i];
            y[i + 1] += a * x[i + 1];
            y[i + 2] += a * x[i + 2];
            y[i + 3] += a * x[i + 3];
        }
        pthread_barrier_wait(&bar);
    }
    double s = 0;
    for (long i = lo; i < hi; i++) s += y[i];
    part[t * 8] = s;
    return 0;
}

int main(int argc, char **argv) {
    if (argc < 4) { printf("usage: %s threads n reps\n", argv[0]); return 1; }
    T = atoi(argv[1]); N = atol(argv[2]); REPS = atol(argv[3]);
    if (T < 1 || T > MAXT || N > MAXN || N % (4 * T) != 0) { printf("bad arguments\n"); return 1; }
    pthread_barrier_init(&bar, 0, T);
    pthread_t th[MAXT];
    for (long t = 1; t < T; t++) pthread_create(&th[t], 0, work, (void *)t);
    work(0);
    for (int t = 1; t < T; t++) pthread_join(th[t], 0);
    double sum = 0;
    for (int t = 0; t < T; t++) sum += part[t * 8];
    printf("T=%d N=%ld REPS=%ld sum=%.0f\n", T, N, REPS, sum);
    return 0;
}
