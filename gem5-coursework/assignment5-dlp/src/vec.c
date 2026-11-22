#include <stdio.h>
#define N 4096
#define REPS 200
static int x[N], y[N];

__attribute__((noinline))
void saxpy(int a, const int *restrict px, int *restrict py) {
    for (int i = 0; i < N; i++)
        py[i] = a * px[i] + py[i];
}

int main(void) {
    for (int i = 0; i < N; i++) { x[i] = i % 97; y[i] = i % 89; }
    for (int r = 0; r < REPS; r++)
        saxpy(3, x, y);
    long sum = 0;
    for (int i = 0; i < N; i++) sum += y[i];
    printf("checksum=%ld\n", sum);
    return 0;
}
