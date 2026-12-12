// SPDX-License-Identifier: MIT
#include "ff.h"
#include "usb_recovery.h"

bool ff_usb_factory_control(uint8_t rhport, uint8_t stage,
                            const tusb_control_request_t *request) {
    // Device-recipient vendor OUT, no parameters or data. Finish the USB
    // status handshake before scheduling a disconnect and ROM boot reset.
    if (request->bmRequestType != 0x40 || request->bRequest != FF_USB_FACTORY_REQUEST ||
        request->wValue || request->wIndex || request->wLength)
        return false;
    if (stage == CONTROL_STAGE_SETUP)
        return tud_control_status(rhport, request);
    if (stage == CONTROL_STAGE_ACK) {
        ff_request_factory();
        return true;
    }
    return false;
}
