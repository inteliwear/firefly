// SPDX-License-Identifier: MIT
#pragma once
#include "tusb.h"
#define FF_USB_FACTORY_REQUEST 0x44
bool ff_usb_factory_control(uint8_t rhport, uint8_t stage,
                            const tusb_control_request_t *request);
