// SPDX-License-Identifier: MIT
#pragma once
#include <stdint.h>
#include <stddef.h>
#define FF_FLASH_SIZE 63488u
#define FF_PAGE_SIZE 256u
#define FF_APP_BASE 0x6000u
#define FF_META_BASE 0xF700u
#define FF_APP_LIMIT FF_META_BASE
#define FF_APP_PAGES ((FF_APP_LIMIT - FF_APP_BASE) / FF_PAGE_SIZE)
#define FF_APP_RAM_BASE 0x20003000u
#define FF_APP_RAM_END 0x20004800u
#define FF_ABI_BASE 0x400u
#define FF_ABI_VERSION 1u
#define FF_APP_MAGIC 0x31504146u
#define FF_COMMIT_MAGIC 0x31434D46u
// Board-specific experimental family ID, not an upstream allocation.
#define FF_FAMILY_ID 0x9CB1D728u
#define FF_DISK_BLOCKS 8192u
typedef struct {
    uint32_t magic, abi, image_size, setup, loop;
    uint32_t data_src, data_dst, data_size, bss_dst, bss_size;
    uint32_t init_start, init_end, reserved[4];
} ff_app_header;
typedef struct {
    uint32_t magic, size, crc, inverse_crc;
} ff_commit;
enum { FF_IDLE, FF_RECEIVING, FF_COMPLETE, FF_FAILED };
enum {
    FF_OK = 0,
    FF_IGNORED = 1,
    FF_FACTORY_REQUEST = 2,
    FF_BAD_UF2 = -1,
    FF_RANGE = -2,
    FF_SEQUENCE = -3,
    FF_FLASH_ERROR = -4,
    FF_BAD_APP = -5,
    FF_NOT_USB = -6,
    FF_DUPLICATE = -7
};
enum { FF_BATTERY, FF_USB_ACTIVE, FF_USB_SUSPENDED };
typedef struct {
    uint32_t state, received, total, last_ms, last_error, transfer_id;
    uint8_t seen[(FF_APP_PAGES + 7) / 8];
} ff_update;
extern ff_update ff_up;
// Platform operations: full-page erase/program must verify its result.
const uint8_t *ff_flash_ptr(uint32_t address);
int ff_flash_page(uint32_t address, const uint8_t page[256]);
int ff_usb_power(void);
void ff_app_pause(void);
uint32_t ff_now(void);
void ff_request_factory(void);
uint32_t ff_crc32(const uint8_t *p, uint32_t n);
uint32_t ff_image_crc(const uint8_t *p, uint32_t n);
int ff_header_valid(const ff_app_header *h, uint32_t size);
int ff_app_valid(void);
void ff_update_reset(void);
int ff_uf2_write(const uint8_t block[512]);
void ff_update_poll(uint32_t now);
void ff_update_abort(void);
void ff_disk_read(uint32_t lba, uint8_t block[512]);
void ff_disk_command_reset(void);
int ff_disk_write(const uint8_t block[512]);
void ff_disk_write_complete(int success);
void ff_disk_reboot_reset(void);
int ff_disk_reboot_due(uint32_t now);
void ff_copy(void *dst, const void *src, size_t n);
void ff_zero(void *dst, size_t n);
