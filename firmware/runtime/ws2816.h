// WS2816A-1313: current gain (5 bits each G/R/B + check), then 16-bit G/R/B.
// The gain word is forwarded through the chain; each pixel consumes 48 color bits.
static void ws2816_frame(uint8_t frame[8], uint32_t r, uint32_t g, uint32_t b) {
    frame[0] = frame[1] = 0xff; // 31/31/31 current gain, check bit 1
    frame[2] = frame[3] = (uint8_t)g;
    frame[4] = frame[5] = (uint8_t)r;
    frame[6] = frame[7] = (uint8_t)b;
}
