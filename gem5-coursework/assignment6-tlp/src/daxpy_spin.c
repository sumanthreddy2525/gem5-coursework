#include <stdio.h>
#include <stdlib.h>
#include <pthread.h>
#define MAXT 8
#define MAXN 262144
static double x[MAXN], y[MAXN];
static double part[MAXT * 8];          /* one partial sum per thread, padded to avoid false sharing */
static long N, REPS;
static int T;
/* spin barrier (sense reversing): no futex, so no thread is ever suspended */
static struct { volatile int v; char pad[60]; } cnt, sense, done[MAXT];
static void barrier(int *local) {
    *local = !*local;
    if (__atomic_add_fetch(&cnt.v, 1, __ATOMIC_ACQ_REL) == T) {
        __atomic_store_n(&cnt.v, 0, __ATOMIC_RELAXED);
        __atomic_store_n(&sense.v, *local, __ATOMIC_RELEASE);
    } else {
        while (__atomic_load_n(&sense.v, __ATOMIC_ACQUIRE) != *local) ;
    }
}
static void *work(void *arg) {
    long t = (long)arg;
    int ls = 0;
    long chunk = N / T, lo = t * chunk, hi = lo + chunk;
    for (long i = lo; i < hi; i++) { x[i] = (double)(i % 7); y[i] = (double)(i % 5); }
    barrier(&ls);
    const double a = 3.0;
    for (long r = 0; r < REPS; r++) {
        for (long i = lo; i < hi; i += 4) {          /* daxpy: y = a*x + y, unrolled by 4 */
            y[i]     += a * x[i];
            y[i + 1] += a * x[i + 1];
            y[i + 2] += a * x[i + 2];
            y[i + 3] += a * x[i + 3];
        }
        barrier(&ls);
    }
    double s = 0;
    for (long i = lo; i < hi; i++) s += y[i];
    part[t * 8] = s;
    __atomic_store_n(&done[t].v, 1, __ATOMIC_RELEASE);
    if (t != 0) for (;;) __asm__ volatile("");     /* never return: avoids glibc thread-exit path (madvise + futex) */
    return 0;
}
int main(int argc, char **argv) {
    if (argc < 4) { printf("usage: %s threads n reps\n", argv[0]); return 1; }
    T = atoi(argv[1]); N = atol(argv[2]); REPS = atol(argv[3]);
    if (T < 1 || T > MAXT || N > MAXN || N % (4 * T) != 0) { printf("bad arguments\n"); return 1; }
    pthread_attr_t at; pthread_attr_init(&at); pthread_attr_setdetachstate(&at, PTHREAD_CREATE_DETACHED);
    pthread_t th;
    for (long t = 1; t < T; t++) pthread_create(&th, &at, work, (void *)t);
    work(0);
    for (int t = 1; t < T; t++) while (!__atomic_load_n(&done[t].v, __ATOMIC_ACQUIRE)) ;
    double sum = 0;
    for (int t = 0; t < T; t++) sum += part[t * 8];
    printf("T=%d N=%ld REPS=%ld sum=%.0f\n", T, N, REPS, sum);
    return 0;
}
