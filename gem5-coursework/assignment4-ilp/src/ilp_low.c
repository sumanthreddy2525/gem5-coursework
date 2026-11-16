#include <stdio.h>
int main() {
    long x = 1;
    for (int i = 0; i < 2000000; i++) x = x * 3 + i;
    printf("%ld\n", x);
    return 0;
}
