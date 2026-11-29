#include <stdio.h>
#define N 512
static int sig[N], out[N];
int main() {
    unsigned s = 1;
    for (int i = 0; i < N; i++) {
        s = s * 1103515245u + 12345u;
        sig[i] = (int)((s >> 16) & 255) + ((i % 64) < 8 ? 200 : 0);
    }
    int beats = 0;
    for (int r = 0; r < 200; r++) {
        int sum = 0;
        for (int i = 0; i < N; i++) {
            sum += sig[i];
            if (i >= 8) sum -= sig[i - 8];
            out[i] = sum / 8;
        }
        for (int i = 1; i < N; i++)
            if (out[i] > 180 && out[i - 1] <= 180) beats++;
    }
    printf("beats=%d\n", beats);
    return 0;
}
