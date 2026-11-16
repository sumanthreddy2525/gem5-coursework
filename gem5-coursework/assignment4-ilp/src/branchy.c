#include <stdio.h>
int main() {
    unsigned s = 1; long c = 0;
    for (int i = 0; i < 2000000; i++) {
        s = s * 1103515245u + 12345u;
        if ((s >> 16) & 1) c += 3; else c -= 1;
    }
    printf("%ld\n", c);
    return 0;
}
