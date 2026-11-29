#include <stdio.h>
#define N 6144
static volatile int a[N];
int main(void) {
    unsigned s = 7;
    for (int i = 0; i < N; i++) { s = s * 1103515245u + 12345u; a[i] = (int)((s >> 16) & 1023); }
    long sum = 0; int mx = 0;
    for (int r = 0; r < 40; r++)
        for (int i = 0; i < N; i++) { int v = a[i]; sum += v; if (v > mx) mx = v; }
    printf("sum=%ld max=%d\n", sum, mx);
    return 0;
}
