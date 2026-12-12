// SPDX-License-Identifier: MIT
// Synthesized 4 MiB FAT12 disk; no backing filesystem or external storage.
#include "ff.h"
static int factory_write_pending;
static int app_reboot_pending;
static uint32_t app_reboot_at;
void ff_disk_reboot_reset(void) { app_reboot_pending = 0; }
int ff_disk_reboot_due(uint32_t now) {
    return app_reboot_pending && ff_up.state == FF_COMPLETE &&
           (int32_t)(now - app_reboot_at) >= 0;
}
static const char factory_token[] = "FireFLY factory ISP request v1\r\n";
static int is_factory_command(const uint8_t b[512]) {
    // Canonical single-block UF2, marked NOT_MAIN_FLASH. Validate every byte
    // so unrelated UF2/FAT/metadata writes cannot become a reset command.
    static const uint32_t header[8] = {
        0x0A324655u, 0x9E5D5157u, 0x2001u, 0, 32, 0, 1, FF_FAMILY_ID};
    static const uint8_t end[4] = {0x30, 0x6F, 0xB1, 0x0A};
    for (unsigned i = 0; i < 512; i++) {
        uint8_t expected = 0;
        if (i < 32) expected = ((const uint8_t *)header)[i];
        else if (i < 32 + sizeof(factory_token) - 1) expected = factory_token[i - 32];
        else if (i >= 508) expected = end[i - 508];
        if (b[i] != expected) return 0;
    }
    return 1;
}
void ff_disk_command_reset(void) { factory_write_pending = 0; }
int ff_disk_write(const uint8_t b[512]) {
    if (!is_factory_command(b)) return ff_uf2_write(b);
    if (!ff_usb_power()) return FF_NOT_USB;
    factory_write_pending = 1;
    return FF_FACTORY_REQUEST;
}
void ff_disk_write_complete(int success) {
    int requested = factory_write_pending;
    factory_write_pending = 0;
    if (requested) {
        if (success && ff_usb_power()) ff_request_factory();
        return;
    }
    // Called after the successful WRITE10 status handshake. Defer reset while
    // the host finishes FAT/directory writes and flushes its file handle.
    if (success && ff_up.state == FF_COMPLETE) {
        app_reboot_pending = 1;
        app_reboot_at = ff_now() + 750;
    }
}
static void u16(uint8_t *p, uint16_t v) {
    p[0] = v;
    p[1] = v >> 8;
}
static void u32(uint8_t *p, uint32_t v) {
    u16(p, v);
    u16(p + 2, v >> 16);
}
static const char info[] = "UF2 Bootloader FireFLY Runtime 0.2.0\r\nModel: FireFLY "
                           "CH32X035F8U6\r\nBoard-ID: CH32X035-FireFLY-castellated-v1\r\n";
static const char index_html[] =
    "<!doctype html><meta charset=utf-8><title>FireFLY</title><a "
    "href=https://firefly.inteliwear.xyz>FireFLY board and firmware</a>";
static const char readme[] =
    "FireFLY resident USB runtime\r\nCopy a FireFLY Runtime .uf2 here to replace the "
    "application.\r\nUSB Serial and this drive belong to the runtime.\r\nThis is an update drive, "
    "not general file storage.\r\nInterrupted update: reconnect and copy the complete file "
    "again.\r\nLegacy Arduino images are incompatible; use the Runtime SDK.\r\n"
    "Copy FACTORY.UF2 from the Runtime download to enter WCH factory USB ISP.\r\n"
    "The drive disconnects; your installed application is preserved.\r\n";
_Static_assert(sizeof(readme) - 1 <= 512, "README must fit its disk sector");
static void dir(uint8_t *p, const char *name, uint16_t cluster, uint32_t size) {
    ff_copy(p, name, 11);
    p[11] = 0x21;
    u16(p + 26, cluster);
    u32(p + 28, size);
    u16(p + 24, 0x5C52);
}
void ff_disk_read(uint32_t lba, uint8_t b[512]) {
    ff_zero(b, 512);
    // 8192 sectors, 4 sectors/cluster -> <4085 clusters, FAT12, 7 sectors/FAT.
    if (lba == 0) {
        b[0] = 0xEB;
        b[1] = 0x3C;
        b[2] = 0x90;
        ff_copy(b + 3, "FIREFLY ", 8);
        u16(b + 11, 512);
        b[13] = 4;
        u16(b + 14, 1);
        b[16] = 2;
        u16(b + 17, 32);
        u16(b + 19, FF_DISK_BLOCKS);
        b[21] = 0xF8;
        u16(b + 22, 7);
        u16(b + 24, 1);
        u16(b + 26, 1);
        b[36] = 0x80;
        b[38] = 0x29;
        u32(b + 39, 0x464C5932);
        ff_copy(b + 43, "FIREFLY    ", 11);
        ff_copy(b + 54, "FAT12   ", 8);
        b[510] = 0x55;
        b[511] = 0xAA;
    } else if (lba == 1 || lba == 8) {
        b[0] = 0xF8;
        b[1] = b[2] = 255;
        for (int i = 3; i < 7; i++) b[i] = 255;
        b[7] = 15;
    } else if (lba == 15) {
        ff_copy(b, "FIREFLY    ", 11);
        b[11] = 0x08;
        dir(b + 32, "INFO_UF2TXT", 2, sizeof(info) - 1);
        dir(b + 64, "INDEX   HTM", 3, sizeof(index_html) - 1);
        dir(b + 96, "README  TXT", 4, sizeof(readme) - 1);
    } else if (lba == 17)
        ff_copy(b, info, sizeof(info) - 1);
    else if (lba == 21)
        ff_copy(b, index_html, sizeof(index_html) - 1);
    else if (lba == 25)
        ff_copy(b, readme, sizeof(readme) - 1);
}
