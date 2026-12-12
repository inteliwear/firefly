#include <cassert>
#include <cstdint>
#include <cstdio>
#include "../runtime/ws2816.h"
int main() {
    uint8_t frame[8];
    ws2816_frame(frame, 0, 0, 0);
    assert(frame[0] == 255 && frame[1] == 255);
    for (unsigned i = 2; i < 8; ++i) assert(frame[i] == 0);
    ws2816_frame(frame, 0x12, 0x34, 0x56);
    const uint8_t expected[] = {255,255,0x34,0x34,0x12,0x12,0x56,0x56};
    for (unsigned i = 0; i < 8; ++i) assert(frame[i] == expected[i]);
    puts("WS2816 frame: gain prefix and 48-bit GRB color, including true off");
}
