// SPDX-License-Identifier: MIT
// Exercise the actual runtime driver against a mock register bank.
#include <assert.h>
#include <stdio.h>
#include <string.h>
#include "../vendor/dcd_ch32_usbfs.c"
USBFSD_TypeDef usb_mock;
static dcd_event_t last_event;
static unsigned events;
void dcd_event_handler(const dcd_event_t *event, bool is_isr) {
    assert(is_isr); last_event = *event; events++;
}
static void token(unsigned ep, unsigned pid, unsigned length, bool toggle_ok) {
    usb_mock.INT_ST = ep | pid << 4 | (toggle_ok ? USBFS_INT_ST_TOG_OK : 0);
    usb_mock.RX_LEN = length;
    usb_mock.INT_FG = USBFS_INT_FG_TRANSFER;
    dcd_int_handler(0);
}
int main(void) {
    tusb_rhport_init_t init = {TUSB_ROLE_DEVICE, TUSB_SPEED_FULL};
    assert(dcd_init(0, &init));
    usb_mock.INT_FG = USBFS_INT_FG_BUS_RST; dcd_int_handler(0);
    assert(last_event.event_id == DCD_EVENT_BUS_RESET);
    usb_mock.INT_FG = USBFS_INT_FG_SUSPEND; usb_mock.MIS_ST = USBFS_MIS_ST_SUSPEND;
    dcd_int_handler(0); assert(last_event.event_id == DCD_EVENT_SUSPEND);
    usb_mock.INT_FG = USBFS_INT_FG_SUSPEND; usb_mock.MIS_ST = 0;
    dcd_int_handler(0); assert(last_event.event_id == DCD_EVENT_RESUME);
    puts("PASS real USBFS driver distinguishes suspend and resume");
    tusb_desc_endpoint_t ep = {.bLength=7, .bDescriptorType=TUSB_DESC_ENDPOINT,
        .bEndpointAddress=0x83, .bmAttributes={.xfer=TUSB_XFER_BULK}, .wMaxPacketSize=64};
    assert(dcd_edpt_open(0,&ep));
    uint8_t payload[512], received[512];
    for(unsigned i=0;i<512;i++)payload[i]=(uint8_t)(i*73+19);
    assert(dcd_edpt_xfer(0,0x83,payload,512,false));
    for(unsigned i=0;i<8;i++) {
        assert(EP_TX_LEN(3)==64);
        assert(!memcmp(ep_in_buf(3),payload+64*i,64));
        token(3,PID_IN,0,true);
    }
    assert(last_event.event_id==DCD_EVENT_XFER_COMPLETE);
    assert(last_event.xfer_complete.ep_addr==0x83 && last_event.xfer_complete.len==512);
    puts("PASS 512-byte MSC IN transfer preserves every byte over eight packets");
    ep.bEndpointAddress=3;assert(dcd_edpt_open(0,&ep));memset(received,0,sizeof(received));
    assert(dcd_edpt_xfer(0,3,received,512,false));
    for(unsigned i=0;i<8;i++) {
        memcpy(ep_out_buf(3),payload+64*i,64);
        unsigned before=events;
        token(3,PID_OUT,64,false); // Host retry carrying a stale DATA toggle.
        assert(events==before && data.xfer[3][TUSB_DIR_OUT].processed_len==64*i);
        token(3,PID_OUT,64,true);
    }
    assert(!memcmp(received,payload,512));
    assert(last_event.xfer_complete.ep_addr==3 && last_event.xfer_complete.len==512);
    puts("PASS MSC OUT transfer drops duplicate DATA packets without losing bytes");
    assert(dcd_edpt_xfer(0,3,received,512,false));
    assert(data.xfer[3][TUSB_DIR_OUT].valid);
    assert(dcd_deinit(0));
    assert(!usb_mock.INT_EN && !usb_mock.BASE_CTRL && !usb_mock.UDEV_CTRL);
    assert(!data.xfer[3][TUSB_DIR_OUT].valid);
    assert(dcd_init(0,&init));
    assert(usb_mock.INT_EN && (usb_mock.BASE_CTRL & USBFS_CTRL_DMA_EN));
    puts("PASS USB shutdown stops DMA, clears armed transfers and permits reinitialization");
    return 0;
}
