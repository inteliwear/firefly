// SPDX-License-Identifier: MIT
#include "tusb.h"
// pid.codes shared test pair. Development only, not a production allocation.
#ifndef FIREFLY_USB_VID
#define FIREFLY_USB_VID 0x1209
#endif
#ifndef FIREFLY_USB_PID
#define FIREFLY_USB_PID 0x0001
#endif
static const tusb_desc_device_t device = {
 .bLength=sizeof(tusb_desc_device_t), .bDescriptorType=TUSB_DESC_DEVICE,
 .bcdUSB=0x0200, .bDeviceClass=TUSB_CLASS_MISC,
 .bDeviceSubClass=MISC_SUBCLASS_COMMON, .bDeviceProtocol=MISC_PROTOCOL_IAD,
 .bMaxPacketSize0=64, .idVendor=FIREFLY_USB_VID, .idProduct=FIREFLY_USB_PID,
 .bcdDevice=0x0100, .iManufacturer=1, .iProduct=2, .iSerialNumber=3,
 .bNumConfigurations=1
};
uint8_t const *tud_descriptor_device_cb(void) { return (uint8_t const *)&device; }
static const uint8_t configuration[] = {
 TUD_CONFIG_DESCRIPTOR(1, 2, 0, TUD_CONFIG_DESC_LEN+TUD_CDC_DESC_LEN, 0, 100),
 TUD_CDC_DESCRIPTOR(0, 4, 0x81, 8, 0x02, 0x82, 64)
};
uint8_t const *tud_descriptor_configuration_cb(uint8_t index) { (void)index; return configuration; }
uint16_t const *tud_descriptor_string_cb(uint8_t index, uint16_t langid) {
 (void)langid; static uint16_t desc[40]; uint8_t n=0;
 if (index==0) { desc[1]=0x0409; n=1; }
 else if (index==3) {
   const volatile uint8_t *uid=(const volatile uint8_t *)0x1FFFF7E8;
   const char hex[]="0123456789ABCDEF";
   for (unsigned i=0;i<12;i++) { desc[1+n++]=hex[uid[i]>>4]; desc[1+n++]=hex[uid[i]&15]; }
 } else {
   const char *s=index==1?"FireFLY":index==2?"FireFLY USB Serial":index==4?"Serial + Upload":0;
   if (!s) return NULL;
   while (*s && n<39) desc[1+n++]=(uint8_t)*s++;
 }
 desc[0]=(TUSB_DESC_STRING<<8)|(2*n+2); return desc;
}
