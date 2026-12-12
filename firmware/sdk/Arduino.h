// SPDX-License-Identifier: MIT
// Deliberately small Arduino-style API backed by the resident runtime.
#pragma once
#include <stdint.h>
#include <stddef.h>
#include "../runtime/abi.h"
#define LOW 0
#define HIGH 1
#define INPUT 0
#define OUTPUT 1
#define INPUT_PULLUP 2
#define INPUT_PULLDOWN 3
#define CHANGE 1
#define FALLING 2
#define RISING 3
#define D0 0
#define D1 1
#define D2 2
#define D3 3
#define D4 4
#define TOUCH 5
#define LED_LEFT 6
#define LED_RIGHT 7
// Bench profile only; the FireFLY PCB profile leaves this pin number unmapped.
#define REFERENCE_LED_PB12 8
inline uint32_t millis() { return FF_API->millis(); }
inline void pinMode(uint32_t p, uint32_t m) { FF_API->pin_mode(p, m); }
inline void digitalWrite(uint32_t p, uint32_t v) { FF_API->digital_write(p, v); }
inline int digitalRead(uint32_t p) { return FF_API->digital_read(p); }
inline void yield() { FF_API->service(); }
// Non-blocking sleep: finish this loop() after calling delay/sleepFor.
// This API deliberately uses sleepFor rather than pretending to implement Arduino delay().
struct FireFLYClass {
    void rgb(uint32_t led, uint32_t r, uint32_t g, uint32_t b) { FF_API->rgb(led, r, g, b); }
    void sleepFor(uint32_t ms) { FF_API->sleep_ms(ms); }
    void sleep() { FF_API->sleep_ms(0xFFFFFFFFu); }
    bool usbConnected() { return FF_API->usb_connected() != 0; }
    void wakeOnPin(uint32_t pin, uint32_t edge = CHANGE) { FF_API->wake_on_pin(pin, edge); }
};
struct FireFLYSerial {
    void begin(uint32_t = 115200) {}
    int read() { return FF_API->serial_read(); }
    size_t write(uint8_t v) { return FF_API->serial_write(&v, 1); }
    size_t write(const uint8_t *s, size_t n) { return FF_API->serial_write(s, n); }
    size_t print(const char *s) {
        size_t n = 0;
        while (s[n])
            ++n;
        return write((const uint8_t *)s, n);
    }
    size_t println(const char *s) {
        size_t n = print(s);
        return n + print("\r\n");
    }
};
static FireFLYClass FireFLY;
static FireFLYSerial Serial;
extern void setup();
extern void loop();
