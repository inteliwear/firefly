// SPDX-License-Identifier: MIT
// The simulator compiles the real update/disk C code, not a JS reimplementation.
#include "ff.h"
static uint8_t flash[FF_FLASH_SIZE], input[512], output[512];
static uint32_t clock_ms, paused, usb_present = 1, fail_next, factory_mode;
const uint8_t *ff_flash_ptr(uint32_t a) { return flash + a; }
int ff_flash_page(uint32_t a, const uint8_t p[256]) {
    if (fail_next) {
        fail_next = 0;
        return 0;
    }
    if (!usb_present || a < FF_APP_BASE || a > FF_META_BASE || (a & 255))
        return 0;
    ff_copy(flash + a, p, 256);
    return 1;
}
int ff_usb_power(void) { return usb_present && !factory_mode; }
void ff_request_factory(void) { factory_mode = 1; }
void ff_app_pause(void) { paused = 1; }
uint32_t ff_now(void) { return clock_ms; }
uint8_t *sim_input(void) { return input; }
uint8_t *sim_output(void) { return output; }
uint8_t *sim_flash(void) { return flash; }
void sim_init(void) {
    ff_disk_reboot_reset();
    for (uint32_t i = 0; i < FF_FLASH_SIZE; i++)
        flash[i] = 255;
    ff_update_reset();
    clock_ms = 0;
    paused = 0;
    usb_present = 1;
    fail_next = 0;
    factory_mode = 0;
    ff_disk_command_reset();
}
void sim_reset(void) {
    ff_disk_reboot_reset();
    factory_mode = 0;
    ff_disk_command_reset();
    ff_update_reset();
    paused = 0;
}
void sim_power(uint32_t usb) {
    usb_present = !!usb;
    if (!usb) {
        factory_mode = 0;
        ff_disk_command_reset();
        ff_update_abort();
    } else
        ff_update_reset();
}
int sim_disk_data(void) { return ff_disk_write(input); }
void sim_disk_begin(void) { ff_disk_command_reset(); }
void sim_disk_complete(int success) { ff_disk_write_complete(success); }
uint32_t sim_factory(void) { return factory_mode; }
int sim_write(void) {
    ff_disk_command_reset();
    int result = ff_disk_write(input);
    ff_disk_write_complete(result >= 0);
    return result;
}
void sim_read(uint32_t lba) { ff_disk_read(lba, output); }
void sim_tick(uint32_t ms) {
    clock_ms += ms;
    ff_update_poll(clock_ms);
}
int sim_reboot_due(void) { return ff_disk_reboot_due(clock_ms); }
uint32_t sim_state(void) { return ff_up.state; }
uint32_t sim_received(void) { return ff_up.received; }
uint32_t sim_total(void) { return ff_up.total; }
uint32_t sim_valid(void) { return ff_app_valid(); }
uint32_t sim_paused(void) { return paused; }
void sim_clear_pause(void) { paused = 0; }
uint32_t sim_error(void) { return ff_up.last_error; }
void sim_flash_fail(void) { fail_next = 1; }
// Freestanding compiler-generated operations.
void *memcpy(void *d, const void *s, size_t n) {
    ff_copy(d, s, n);
    return d;
}
void *memset(void *d, int v, size_t n) {
    uint8_t *p = d;
    while (n--)
        *p++ = (uint8_t)v;
    return d;
}
