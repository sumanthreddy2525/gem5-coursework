#include <stdio.h>
#include <stdlib.h>
#include <time.h>
#include <immintrin.h>
#define N 4096
static int x[N] __attribute__((aligned(32)));
static int y[N] __attribute__((aligned(32)));

static void init(void) { for (int i = 0; i < N; i++) { x[i] = i % 97; y[i] = i % 89; } }

__attribute__((noinline))
void saxpy_scalar(int a, const int *restrict px, int *restrict py) {
    for (int i = 0; i < N; i++) py[i] = a * px[i] + py[i];
}

__attribute__((noinline, target("sse4.1")))
void saxpy_sse(int a, const int *restrict px, int *restrict py) {
    __m128i va = _mm_set1_epi32(a);
    for (int i = 0; i < N; i += 4) {
        __m128i vx = _mm_load_si128((const __m128i *)(px + i));
        __m128i vy = _mm_load_si128((const __m128i *)(py + i));
        vy = _mm_add_epi32(_mm_mullo_epi32(va, vx), vy);
        _mm_store_si128((__m128i *)(py + i), vy);
    }
}

__attribute__((noinline, target("avx2")))
void saxpy_avx2(int a, const int *restrict px, int *restrict py) {
    __m256i va = _mm256_set1_epi32(a);
    for (int i = 0; i < N; i += 8) {
        __m256i vx = _mm256_load_si256((const __m256i *)(px + i));
        __m256i vy = _mm256_load_si256((const __m256i *)(py + i));
        vy = _mm256_add_epi32(_mm256_mullo_epi32(va, vx), vy);
        _mm256_store_si256((__m256i *)(py + i), vy);
    }
}

typedef void (*fn)(int, const int *, int *);

static double run(fn f, int reps, long *sum) {
    init();
    struct timespec t0, t1;
    clock_gettime(CLOCK_MONOTONIC, &t0);
    for (int r = 0; r < reps; r++) f(3, x, y);
    clock_gettime(CLOCK_MONOTONIC, &t1);
    long s = 0;
    for (int i = 0; i < N; i++) s += y[i];
    *sum = s;
    return (t1.tv_sec - t0.tv_sec) * 1e3 + (t1.tv_nsec - t0.tv_nsec) / 1e6;
}

int main(int argc, char **argv) {
    int reps = argc > 1 ? atoi(argv[1]) : 20000;
    long s;
    double t0 = run(saxpy_scalar, reps, &s);
    printf("scalar : %9.3f ms  checksum=%ld\n", t0, s);
    if (__builtin_cpu_supports("sse4.1")) {
        double t = run(saxpy_sse, reps, &s);
        printf("SSE4.1 : %9.3f ms  checksum=%ld  speedup=%.2fx\n", t, s, t0 / t);
    }
    if (__builtin_cpu_supports("avx2")) {
        double t = run(saxpy_avx2, reps, &s);
        printf("AVX2   : %9.3f ms  checksum=%ld  speedup=%.2fx\n", t, s, t0 / t);
    }
    return 0;
}
