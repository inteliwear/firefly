// SPDX-License-Identifier: MIT
#pragma once
#include "Stream.h"
#ifdef __cplusplus
class FireFLYUSBSerial : public Stream {
public:
  void begin(unsigned long baud = 115200) { (void)baud; }
  void end() {} // Keep enumeration and the upload channel alive.
  int available() override;
  int read() override;
  int peek() override;
  void flush() override;
  size_t write(uint8_t ch) override;
  size_t write(const uint8_t *buffer, size_t size) override;
  using Print::write;
  operator bool();
};
extern FireFLYUSBSerial SerialUSB;
extern "C" {
#endif
void FireFLYUSB_begin(void);
void FireFLYUSB_task(void);
void FireFLY_enterBootloader(void);
#ifdef __cplusplus
}
#endif
