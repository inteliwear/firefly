// SPDX-License-Identifier: MIT
#include <assert.h>
#include <stdio.h>
#include "../runtime/usb_recovery.c"
static unsigned handshakes, resets;
static bool accept_status = true;
bool tud_control_status(uint8_t rhport, const tusb_control_request_t *request) {
    assert(rhport == 0 && request->bRequest == FF_USB_FACTORY_REQUEST);
    handshakes++;
    return accept_status;
}
void ff_request_factory(void) { resets++; }
int main(void) {
    tusb_control_request_t good = {.bmRequestType=0x40, .bRequest=0x44};
    assert(ff_usb_factory_control(0, CONTROL_STAGE_SETUP, &good));
    assert(handshakes == 1 && resets == 0);
    assert(!ff_usb_factory_control(0, CONTROL_STAGE_DATA, &good));
    assert(!resets);
    assert(ff_usb_factory_control(0, CONTROL_STAGE_ACK, &good));
    assert(resets == 1);
    puts("PASS factory reset waits for the completed control status handshake");
    accept_status = false;
    assert(!ff_usb_factory_control(0, CONTROL_STAGE_SETUP, &good));
    assert(resets == 1);
    puts("PASS a rejected status transfer does not schedule recovery");
    tusb_control_request_t bad[] = {good, good, good, good, good, good};
    bad[0].bmRequestType = 0xc0; bad[1].bmRequestType = 0x41;
    bad[2].bRequest = 0x45; bad[3].wValue = 1;
    bad[4].wIndex = 1; bad[5].wLength = 1;
    for (unsigned i=0; i<sizeof(bad)/sizeof(bad[0]); i++) {
        assert(!ff_usb_factory_control(0, CONTROL_STAGE_SETUP, &bad[i]));
        assert(!ff_usb_factory_control(0, CONTROL_STAGE_ACK, &bad[i]));
    }
    assert(resets == 1 && handshakes == 2);
    puts("PASS direction, recipient, request, value, index and length are validated");
}
