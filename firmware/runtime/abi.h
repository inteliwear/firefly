// SPDX-License-Identifier: MIT
#pragma once
#include <stdint.h>
typedef struct {
    uint32_t magic, version, size;
    uint32_t (*millis)(void);
    void (*pin_mode)(uint32_t, uint32_t);
    void (*digital_write)(uint32_t, uint32_t);
    int32_t (*digital_read)(uint32_t);
    void (*rgb)(uint32_t, uint32_t, uint32_t, uint32_t);
    void (*sleep_ms)(uint32_t);
    uint32_t (*usb_connected)(void);
    int32_t (*serial_read)(void);
    uint32_t (*serial_write)(const uint8_t *, uint32_t);
    void (*service)(void);
    void (*wake_on_pin)(uint32_t, uint32_t);
} ff_abi;
#define FF_API ((const ff_abi *)0x400u)
