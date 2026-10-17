// SPDX-License-Identifier: MIT
#include "Arduino.h"
#include "FireFLYUSB.h"
#include "tusb.h"

#ifndef FIREFLY_USB_SUPPLY_MV
#define FIREFLY_USB_SUPPLY_MV 5000
#endif
#if FIREFLY_USB_SUPPLY_MV != 3300 && FIREFLY_USB_SUPPLY_MV != 5000
#error "Select a 3.3 V or 5 V MCU supply for the USB PHY"
#endif

FireFLYUSBSerial SerialUSB;
static bool started = false, servicing = false, reboot_pending = false;
static uint32_t reboot_at;

extern "C" uint32_t tusb_time_millis_api(void) { return millis(); }
extern "C" void USBFS_IRQHandler(void) __attribute__((interrupt("WCH-Interrupt-fast")));
extern "C" void USBFS_IRQHandler(void) { tud_int_handler(0); }
extern "C" void USBFSWakeUp_IRQHandler(void) __attribute__((interrupt("WCH-Interrupt-fast")));
extern "C" void USBFSWakeUp_IRQHandler(void) { tud_int_handler(0); }

extern "C" void FireFLYUSB_begin(void) {
  if (started) return;
  RCC_APB2PeriphClockCmd(RCC_APB2Periph_AFIO | RCC_APB2Periph_GPIOC, ENABLE);
  RCC_AHBPeriphClockCmd(RCC_AHBPeriph_USBFS, ENABLE);
  // Release debug for the legacy PC19 pad. USB PC16/17 stay dedicated.
#ifndef FIREFLY_CASTELLATED
  GPIO_PinRemapConfig(GPIO_Remap_SWJ_Disable, ENABLE);
#endif
  GPIO_InitTypeDef gpio = {};
  gpio.GPIO_Pin = GPIO_Pin_16;
  gpio.GPIO_Mode = GPIO_Mode_IN_FLOATING;
  GPIO_Init(GPIOC, &gpio);
  gpio.GPIO_Pin = GPIO_Pin_17;
  gpio.GPIO_Mode = GPIO_Mode_IPU;
  GPIO_Init(GPIOC, &gpio);
  // The PHY voltage is the MCU supply, not USB VBUS. FireFLY runs near 5 V;
  // regulated 3.3 V test boards need the direct PHY and 1.5k pull-up.
#if FIREFLY_USB_SUPPLY_MV == 3300
  AFIO->CTLR = (AFIO->CTLR & ~0x4FUL) | 0xCCUL;
#else
  AFIO->CTLR = (AFIO->CTLR & ~0x4FUL) | 0x88UL;
#endif
  const tusb_rhport_init_t init = {TUSB_ROLE_DEVICE, TUSB_SPEED_FULL};
  started = tusb_init(0, &init);
}
extern "C" void FireFLY_enterBootloader(void) {
  // Schedule after the CDC control status stage has completed.
  reboot_pending = true;
  reboot_at = millis() + 30;
}
static void reboot_to_factory_isp() {
  tud_disconnect();
  // Give the host a distinct disconnect before the ROM USB device appears.
  const uint32_t until = millis() + 20;
  while ((int32_t)(millis() - until) < 0) {}
  __disable_irq();
  NVIC_DisableIRQ(USBFS_IRQn);
  NVIC_DisableIRQ(USBFSWakeUp_IRQn);
  USBFSD->INT_EN = 0;
  USBFSD->BASE_CTRL = 0;
  AFIO->CTLR &= ~0x8FUL;
  // WCH software boot selection; does not erase or replace the factory loader.
  SystemReset_StartMode(Start_Mode_BOOT);
  RCC->RSTSCKR |= RCC_RMVF;
  NVIC_SystemReset();
  while (1) {}
}
extern "C" void FireFLYUSB_task(void) {
  if (!started || servicing) return;
  servicing = true;
  tud_task();
  if (tud_cdc_connected()) tud_cdc_write_flush();
  if (reboot_pending && (int32_t)(millis() - reboot_at) >= 0) reboot_to_factory_isp();
  servicing = false;
}
extern "C" void yield(void) { FireFLYUSB_task(); }
extern "C" void tud_cdc_line_state_cb(uint8_t instance, bool dtr, bool rts) {
  (void)rts;
  cdc_line_coding_t coding;
  tud_cdc_n_get_line_coding(instance, &coding);
  if (instance == 0 && !dtr && coding.bit_rate == 1200) FireFLY_enterBootloader();
}
int FireFLYUSBSerial::available() { FireFLYUSB_task(); return tud_cdc_available(); }
int FireFLYUSBSerial::read() { FireFLYUSB_task(); return tud_cdc_read_char(); }
int FireFLYUSBSerial::peek() { FireFLYUSB_task(); uint8_t c; return tud_cdc_peek(&c) ? c : -1; }
void FireFLYUSBSerial::flush() {
  const uint32_t start = millis();
  do { FireFLYUSB_task(); tud_cdc_write_flush(); }
  while (tud_cdc_connected() && tud_cdc_write_available() < CFG_TUD_CDC_TX_BUFSIZE && millis()-start < 20);
}
size_t FireFLYUSBSerial::write(uint8_t ch) { return write(&ch, 1); }
size_t FireFLYUSBSerial::write(const uint8_t *buffer, size_t size) {
  const uint32_t start = millis(); size_t sent = 0;
  do {
    FireFLYUSB_task();
    if (!tud_cdc_connected()) break;
    sent += tud_cdc_write(buffer+sent, size-sent);
    tud_cdc_write_flush();
  } while (sent < size && millis()-start < 20);
  return sent;
}
FireFLYUSBSerial::operator bool() { FireFLYUSB_task(); return tud_cdc_connected(); }
