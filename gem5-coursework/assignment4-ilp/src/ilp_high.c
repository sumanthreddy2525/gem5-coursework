#include <stdio.h>
int main() {
    long a = 0, b = 0, c = 0, d = 0;
    for (int i = 0; i < 2000000; i++) { a += i; b += i * 2; c += i ^ 5; d += i & 7; }
    printf("%ld\n", a + b + c + d);
    return 0;
}
