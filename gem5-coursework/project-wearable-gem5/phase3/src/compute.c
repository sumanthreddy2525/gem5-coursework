#include <stdio.h>
#define N 256
#define TAPS 16
static int x[N + TAPS], h[TAPS], y[N];
int main(void) {
    unsigned s = 3;
    for (int i = 0; i < N + TAPS; i++) { s = s * 1103515245u + 12345u; x[i] = (int)((s >> 16) & 255) - 128; }
    for (int k = 0; k < TAPS; k++) h[k] = (k * 7) % 13 - 6;
    long chk = 0;
    for (int r = 0; r < 300; r++) {
        for (int i = 0; i < N; i++) {
            int acc = 0;
            for (int k = 0; k < TAPS; k++) acc += h[k] * x[i + k];
            y[i] = acc >> 4;
        }
        for (int i = 0; i < N; i++) chk += y[i];
        x[r % N] += 1;
    }
    printf("chk=%ld\n", chk);
    return 0;
}
