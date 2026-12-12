// SPDX-License-Identifier: MIT
#include "ff.h"
#include "ch32x035.h"
#include "tusb.h"
#include "usb_recovery.h"
#ifdef FF_REFERENCE_3V3
static uint32_t msc_diagnostic[12];
#endif
// Shared pid.codes development identity. Allocate a production VID/PID before distribution.
static const tusb_desc_device_t device = {.bLength = sizeof(tusb_desc_device_t),
                                          .bDescriptorType = TUSB_DESC_DEVICE,
                                          .bcdUSB = 0x0200,
                                          .bDeviceClass = TUSB_CLASS_MISC,
                                          .bDeviceSubClass = MISC_SUBCLASS_COMMON,
                                          .bDeviceProtocol = MISC_PROTOCOL_IAD,
                                          .bMaxPacketSize0 = 64,
                                          .idVendor = 0x1209,
                                          .idProduct = 0x0001,
                                          .bcdDevice = 0x0200,
                                          .iManufacturer = 1,
                                          .iProduct = 2,
                                          .iSerialNumber = 3,
                                          .bNumConfigurations = 1};
static const uint8_t config[] = {
    TUD_CONFIG_DESCRIPTOR(1, 3, 0, TUD_CONFIG_DESC_LEN + TUD_CDC_DESC_LEN + TUD_MSC_DESC_LEN,
                          TUSB_DESC_CONFIG_ATT_SELF_POWERED, 100),
    TUD_CDC_DESCRIPTOR(0, 4, 0x81, 8, 0x02, 0x82, 64), TUD_MSC_DESCRIPTOR(2, 5, 0x03, 0x83, 64)};
const uint8_t *tud_descriptor_device_cb(void) { return (const uint8_t *)&device; }
const uint8_t *tud_descriptor_configuration_cb(uint8_t i) {
    (void)i;
    return config;
}
const uint16_t *tud_descriptor_string_cb(uint8_t i, uint16_t lang) {
    (void)lang;
    static uint16_t b[40];
    unsigned n = 0;
    if (i == 0) {
        b[1] = 0x0409;
        n = 1;
    } else if (i == 3) {
        const volatile uint8_t *uid = (const volatile uint8_t *)0x1FFFF7E8;
        const char *hex = "0123456789ABCDEF";
        for (int k = 0; k < 12; k++) {
            b[++n] = hex[uid[k] >> 4];
            b[++n] = hex[uid[k] & 15];
        }
    } else {
        const char *s = i == 1   ? "FireFLY"
                        : i == 2 ? "FireFLY Runtime"
                        : i == 4 ? "USB Serial"
                        : i == 5 ? "UF2 Update"
                                 : 0;
        if (!s)
            return 0;
        while (*s && n < 39)
            b[++n] = (uint8_t)*s++;
    }
    b[0] = (TUSB_DESC_STRING << 8) | (2 * n + 2);
    return b;
}
void tud_msc_inquiry_cb(uint8_t lun, uint8_t vendor[8], uint8_t product[16], uint8_t rev[4]) {
    (void)lun;
    ff_copy(vendor, "FireFLY ", 8);
    ff_copy(product, "Resident UF2    ", 16);
    ff_copy(rev, "0200", 4);
}
bool tud_msc_test_unit_ready_cb(uint8_t lun) {
    (void)lun;
    return true;
}
void tud_msc_capacity_cb(uint8_t lun, uint32_t *n, uint16_t *size) {
    (void)lun;
    *n = FF_DISK_BLOCKS;
    *size = 512;
#ifdef FF_REFERENCE_3V3
    msc_diagnostic[11]++;
#endif
}
bool tud_msc_is_writable_cb(uint8_t lun) {
    (void)lun;
    return true;
}
int32_t tud_msc_read10_cb(uint8_t lun, uint32_t lba, uint32_t offset, void *out, uint32_t size) {
    (void)lun;
    if (lba >= FF_DISK_BLOCKS || offset > 512 || size > 512 - offset)
        return -1;
    uint8_t sector[512];
    ff_disk_read(lba, sector);
    ff_copy(out, sector + offset, size);
#ifdef FF_REFERENCE_3V3
    msc_diagnostic[0]++;
    msc_diagnostic[1] = lba;
    msc_diagnostic[2] = offset;
    msc_diagnostic[3] = size;
    msc_diagnostic[4] = ff_crc32(out, size);
#endif
    return size;
}
int32_t tud_msc_write10_cb(uint8_t lun, uint32_t lba, uint32_t offset, uint8_t *data,
                           uint32_t size) {
    (void)lun;
    if (lba >= FF_DISK_BLOCKS || offset || size != 512)
        return -1;
    int result = ff_disk_write(data);
#ifdef FF_REFERENCE_3V3
    msc_diagnostic[5]++;
    msc_diagnostic[6] = lba;
    msc_diagnostic[7] = result;
#endif
    if (result < 0) {
        tud_msc_set_sense(0, SCSI_SENSE_ILLEGAL_REQUEST, 0x26, 0);
        return -1;
    }
    return size;
}
// Runtime-local MSC extensions: reset pending commands at each CBW/reset,
// and schedule recovery only after the host ACKs a successful WRITE10 CSW.
void tud_msc_command_reset_cb(void) { ff_disk_command_reset(); }
void tud_msc_write10_result_cb(uint8_t lun, bool success) {
    (void)lun;
    ff_disk_write_complete(success);
}
int32_t tud_msc_scsi_cb(uint8_t lun, const uint8_t cmd[16], void *buf, uint16_t size) {
    (void)buf;
    (void)size;
#ifdef FF_REFERENCE_3V3
    msc_diagnostic[8] = cmd[0];
    msc_diagnostic[10]++;
#endif
    if (cmd[0] == 0x35)
        return 0;
    tud_msc_set_sense(lun, SCSI_SENSE_ILLEGAL_REQUEST, 0x20, 0);
    return -1;
}
// Eject doesn't remove the drive or USB service.
bool tud_msc_start_stop_cb(uint8_t l, uint8_t p, bool start, bool eject) {
    (void)l;
    (void)p;
    (void)start;
    (void)eject;
    return true;
}
void USBFS_IRQHandler(void) __attribute__((interrupt("WCH-Interrupt-fast")));
void USBFS_IRQHandler(void) { tud_int_handler(0); }
void USBFSWakeUp_IRQHandler(void) __attribute__((interrupt("WCH-Interrupt-fast")));
void USBFSWakeUp_IRQHandler(void) { tud_int_handler(0); }
uint32_t tusb_time_millis_api(void) { return ff_now(); }

#ifdef FF_REFERENCE_3V3
// Bench-only diagnostics use EP0 and do not claim the MSC interface.
// 0x40: runtime status, 0x41: synthesized disk sector, 0x42: deterministic USB pattern.
// OUT 0x43 toggles CPU idle for an A/B test.
extern volatile uint32_t ff_usb_idle_allowed;
void ff_msc_debug(uint32_t out[12]);
void ff_dcd_debug(unsigned ep, uint32_t out[12]);
#endif
bool tud_vendor_control_xfer_cb(uint8_t rhport, uint8_t stage,
                               const tusb_control_request_t *request) {
    // Resident recovery is available in every profile, with or without an app.
    if (request->bRequest == FF_USB_FACTORY_REQUEST)
        return ff_usb_factory_control(rhport, stage, request);
#ifdef FF_PG4
    if (request->bmRequestType == 0xC0 && request->bRequest == 0x49 &&
        !request->wValue && !request->wIndex && request->wLength <= 40) {
        static uint32_t led_status[10] __attribute__((aligned(4)));
        extern uint32_t ff_pg4_led[10];
        if (stage != CONTROL_STAGE_SETUP) return true;
        ff_copy(led_status, ff_pg4_led, sizeof(led_status));
        return tud_control_xfer(rhport, request, led_status, request->wLength);
    }
    // Read-only bring-up status; no interface claim or flash access is required.
    if (request->bmRequestType == 0xC0 && request->bRequest == 0x40 &&
        request->wValue == 0 && request->wIndex == 0 && request->wLength <= 80) {
        static uint32_t status[20] __attribute__((aligned(4)));
        extern uint32_t ff_pg4_reset_flags, ff_pg4_fault[4];
        if (stage != CONTROL_STAGE_SETUP) return true;
        uint32_t snapshot[] = {0x34475046, ff_now(), ff_up.state, ff_up.received,
            ff_up.total, ff_up.last_error, (uint32_t)ff_app_valid(), SystemCoreClock,
            (uint32_t)ff_usb_power(), GPIOA->INDR, GPIOA->OUTDR, GPIOB->OUTDR,
            ff_pg4_reset_flags, USBFSD->MIS_ST, USBFSD->INT_FG, ff_up.last_ms,
            ff_pg4_fault[0], ff_pg4_fault[1], ff_pg4_fault[2], ff_pg4_fault[3]};
        ff_copy(status, snapshot, sizeof(status));
        return tud_control_xfer(rhport, request, status, request->wLength);
    }
#endif
#ifdef FF_REFERENCE_3V3
    static uint8_t diagnostic[512] __attribute__((aligned(4)));
    if (request->bmRequestType == 0x40 && !request->wLength && !request->wIndex &&
        request->bRequest == 0x43 && request->wValue <= 1) {
        if (stage == CONTROL_STAGE_SETUP)
            return tud_control_status(rhport, request);
        if (stage == CONTROL_STAGE_ACK) {
            ff_usb_idle_allowed = request->wValue;
        }
        return true;
    }
    if (request->bmRequestType != 0xC0 || request->wLength > 512)
        return false;
    if (stage != CONTROL_STAGE_SETUP)
        return true;
    uint16_t length = request->wLength;
    if (request->bRequest == 0x40) {
        uint32_t status[] = {0x31444746, ff_now(), ff_up.state, ff_up.received, ff_up.total,
                             ff_up.last_error, (uint32_t)ff_app_valid(), SystemCoreClock,
                             USBFSD->MIS_ST, USBFSD->INT_FG, SysTick->CTLR,
                             (uint32_t)SysTick->CNT, (uint32_t)SysTick->CMP,
                             RCC->AHBPCENR, PFIC->SCTLR, ff_usb_idle_allowed};
        if (length > sizeof(status)) length = sizeof(status);
        ff_copy(diagnostic, status, length);
    } else if (request->bRequest == 0x49) {
        uint32_t gpio[] = {ff_now(), RCC->APB2PCENR, GPIOB->CFGHR, GPIOB->OUTDR, GPIOB->INDR};
        if (length > sizeof(gpio)) length = sizeof(gpio);
        ff_copy(diagnostic, gpio, length);
    } else if (request->bRequest == 0x46) {
        if (length > 48) length = 48;
        ff_msc_debug((uint32_t *)diagnostic);
    } else if (request->bRequest == 0x47 && request->wValue < 8) {
        if (length > 48) length = 48;
        ff_dcd_debug(request->wValue, (uint32_t *)diagnostic);
    } else if (request->bRequest == 0x45) {
        if (length > sizeof(msc_diagnostic)) length = sizeof(msc_diagnostic);
        ff_copy(diagnostic, msc_diagnostic, length);
    } else if (request->bRequest == 0x41) {
        if (request->wValue >= FF_DISK_BLOCKS || request->wIndex > 512 ||
            length > 512 - request->wIndex)
            return false;
        ff_disk_read(request->wValue, diagnostic);
        return tud_control_xfer(rhport, request, diagnostic + request->wIndex, length);
    } else if (request->bRequest == 0x42) {
        for (unsigned i = 0; i < length; i++)
            diagnostic[i] = (uint8_t)((i + request->wIndex) * 73u + 19u);
    } else return false;
    return tud_control_xfer(rhport, request, diagnostic, length);
#else
    (void)rhport;
    (void)stage;
    return false;
#endif
}
