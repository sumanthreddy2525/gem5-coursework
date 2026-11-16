#include <stdio.h>
#define N 1000
static double a[N], b[N];
int main() {
    for (int i = 0; i < N; i++) { a[i] = i * 0.5; b[i] = i * 0.25; }
    double s = 0;
    for (int r = 0; r < 500; r++)
        for (int i = 0; i < N; i++) s += a[i] * b[i];
    printf("%f\n", s);
    return 0;
}
