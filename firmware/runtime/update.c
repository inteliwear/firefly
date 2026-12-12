// SPDX-License-Identifier: MIT
#include "ff.h"
ff_update ff_up;
void ff_copy(void *d, const void *s, size_t n) {
    uint8_t *a = d;
    const uint8_t *b = s;
    while (n--)
        *a++ = *b++;
}
void ff_zero(void *d, size_t n) {
    uint8_t *a = d;
    while (n--)
        *a++ = 0;
}
static uint32_t word(const uint8_t *p) {
    return (uint32_t)p[0] | (uint32_t)p[1] << 8 | (uint32_t)p[2] << 16 | (uint32_t)p[3] << 24;
}
uint32_t ff_crc32(const uint8_t *p, uint32_t n) {
    uint32_t c = ~0u;
    while (n--) {
        c ^= *p++;
        for (int i = 0; i < 8; i++)
            c = (c >> 1) ^ (0xEDB88320u & -(c & 1u));
    }
    return ~c;
}
uint32_t ff_image_crc(const uint8_t *p, uint32_t n) {
    uint32_t c = ~0u;
    for (uint32_t j = 0; j < n; j++) {
        c ^= (j >= 48 && j < 52) ? 0 : p[j];
        for (int i = 0; i < 8; i++)
            c = (c >> 1) ^ (0xEDB88320u & -(c & 1u));
    }
    return ~c;
}
static int span(uint32_t p, uint32_t n, uint32_t lo, uint32_t hi) {
    return p >= lo && p <= hi && n <= hi - p;
}
static int entry(uint32_t p, uint32_t size) {
    return !(p & 3u) && p >= FF_APP_BASE + sizeof(ff_app_header) && p < FF_APP_BASE + size;
}
int ff_header_valid(const ff_app_header *h, uint32_t size) {
    if (size < sizeof(*h) || size > FF_APP_LIMIT - FF_APP_BASE || h->magic != FF_APP_MAGIC ||
        h->abi != FF_ABI_VERSION || h->image_size != size)
        return 0;
    if (!entry(h->setup, size) || !entry(h->loop, size))
        return 0;
    if ((h->data_src | h->data_dst | h->data_size | h->bss_dst | h->bss_size | h->init_start |
         h->init_end) &
        3u)
        return 0;
    if (!span(h->data_src, h->data_size, FF_APP_BASE, FF_APP_BASE + size) ||
        !span(h->data_dst, h->data_size, FF_APP_RAM_BASE, FF_APP_RAM_END))
        return 0;
    if (!span(h->bss_dst, h->bss_size, FF_APP_RAM_BASE, FF_APP_RAM_END))
        return 0;
    if (h->data_size && h->bss_size && h->data_dst < h->bss_dst + h->bss_size &&
        h->bss_dst < h->data_dst + h->data_size)
        return 0;
    if (h->init_end < h->init_start ||
        !span(h->init_start, h->init_end - h->init_start, FF_APP_BASE, FF_APP_BASE + size))
        return 0;
    for (uint32_t p = h->init_start; p < h->init_end; p += 4)
        if (!entry(word(ff_flash_ptr(p)), size))
            return 0;
    return 1;
}
int ff_app_valid(void) {
    ff_commit c;
    ff_copy(&c, ff_flash_ptr(FF_META_BASE), sizeof(c));
    if (c.magic != FF_COMMIT_MAGIC || c.inverse_crc != ~c.crc ||
        c.size > FF_APP_LIMIT - FF_APP_BASE)
        return 0;
    ff_app_header h;
    ff_copy(&h, ff_flash_ptr(FF_APP_BASE), sizeof(h));
    return ff_header_valid(&h, c.size) && ff_crc32(ff_flash_ptr(FF_APP_BASE), c.size) == c.crc;
}
void ff_update_reset(void) { ff_zero(&ff_up, sizeof(ff_up)); }
static int fail(int code) {
    ff_up.state = FF_FAILED;
    ff_up.last_error = (uint32_t)code;
    return code;
}
void ff_update_abort(void) {
    if (ff_up.state == FF_RECEIVING)
        fail(FF_SEQUENCE);
}
int ff_uf2_write(const uint8_t b[512]) {
    if (word(b) != 0x0A324655u || word(b + 4) != 0x9E5D5157u || word(b + 508) != 0x0AB16F30u)
        return FF_IGNORED;
    // Accept only the exact supported family/payload/flag contract. Ordinary FAT writes are
    // ignored.
    if (word(b + 28) != FF_FAMILY_ID)
        return FF_IGNORED;
    if (word(b + 8) != 0x2000u || word(b + 16) != 256)
        return FF_BAD_UF2;
    uint32_t addr = word(b + 12), no = word(b + 20), total = word(b + 24);
    if (!total || total > FF_APP_PAGES || no >= total || addr != FF_APP_BASE + no * 256u)
        return FF_RANGE;
    if (!ff_usb_power())
        return FF_NOT_USB;
    uint32_t transfer_id = word(b + 288); // FireFLY transport CRC tag in UF2's unused payload area
    if (ff_up.state == FF_FAILED ||
        (ff_up.state == FF_COMPLETE && transfer_id != ff_up.transfer_id))
        ff_update_reset();
    if (ff_up.state == FF_FAILED)
        return (int32_t)ff_up.last_error;
    if (ff_up.state == FF_COMPLETE) {
        // A duplicate completion block must not restart erasing the newly committed image.
        if (total == ff_up.total && ff_crc32(ff_flash_ptr(addr), 256) == ff_crc32(b + 32, 256))
            return FF_OK;
        return FF_SEQUENCE; // start a new session after application restart/reset
    }
    if (ff_up.state == FF_IDLE) {
        ff_app_pause();
        uint8_t blank[256];
        for (unsigned i = 0; i < 256; i++)
            blank[i] = 255;
        if (!ff_flash_page(FF_META_BASE, blank))
            return fail(FF_FLASH_ERROR);
        ff_up.state = FF_RECEIVING;
        ff_up.total = total;
        ff_up.transfer_id = transfer_id;
    }
    if (ff_up.total != total || ff_up.transfer_id != transfer_id)
        return fail(FF_SEQUENCE);
    if (ff_up.seen[no / 8] & (1u << (no % 8))) {
        for (unsigned i = 0; i < 256; i++)
            if (ff_flash_ptr(addr)[i] != b[32 + i])
                return fail(FF_DUPLICATE);
    } else {
        if (!ff_flash_page(addr, b + 32))
            return fail(FF_FLASH_ERROR);
        ff_up.seen[no / 8] |= (uint8_t)(1u << (no % 8));
        ff_up.received++;
    }
    ff_up.last_ms = ff_now();
    if (ff_up.received == ff_up.total) {
        ff_app_header h;
        ff_copy(&h, ff_flash_ptr(FF_APP_BASE), sizeof(h));
        if ((h.image_size + 255) / 256 != total || !ff_header_valid(&h, h.image_size) ||
            h.reserved[0] != ff_up.transfer_id ||
            h.reserved[0] != ff_image_crc(ff_flash_ptr(FF_APP_BASE), h.image_size))
            return fail(FF_BAD_APP);
        uint8_t page[256];
        for (unsigned i = 0; i < 256; i++)
            page[i] = 255;
        ff_commit c = {FF_COMMIT_MAGIC, h.image_size,
                       ff_crc32(ff_flash_ptr(FF_APP_BASE), h.image_size), 0};
        c.inverse_crc = ~c.crc;
        ff_copy(page, &c, sizeof(c));
        if (!ff_flash_page(FF_META_BASE, page) || !ff_app_valid())
            return fail(FF_FLASH_ERROR);
        ff_up.state = FF_COMPLETE;
    }
    return FF_OK;
}
void ff_update_poll(uint32_t now) {
    if (ff_up.state == FF_RECEIVING && (uint32_t)(now - ff_up.last_ms) > 15000u)
        fail(FF_SEQUENCE);
}
