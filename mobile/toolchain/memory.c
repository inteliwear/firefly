// SPDX-License-Identifier: MIT
// Freestanding memory helpers emitted by Clang for aggregate operations.
#include <stddef.h>
void *memcpy(void *destination, const void *source, size_t size) {
    unsigned char *d = destination; const unsigned char *s = source;
    for (size_t i = 0; i < size; ++i) d[i] = s[i];
    return destination;
}
void *memmove(void *destination, const void *source, size_t size) {
    unsigned char *d = destination; const unsigned char *s = source;
    if (d < s) for (size_t i = 0; i < size; ++i) d[i] = s[i];
    else for (size_t i = size; i; --i) d[i - 1] = s[i - 1];
    return destination;
}
void *memset(void *destination, int value, size_t size) {
    unsigned char *d = destination;
    for (size_t i = 0; i < size; ++i) d[i] = (unsigned char)value;
    return destination;
}
int memcmp(const void *left, const void *right, size_t size) {
    const unsigned char *a = left, *b = right;
    for (size_t i = 0; i < size; ++i) if (a[i] != b[i]) return a[i] - b[i];
    return 0;
}
