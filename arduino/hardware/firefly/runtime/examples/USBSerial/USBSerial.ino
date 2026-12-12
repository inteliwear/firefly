#include <Arduino.h>
// GPIO-free serial echo for reference-board USB and UF2 bring-up.
void setup() { Serial.begin(115200); }
void loop() {
  for (unsigned i = 0; i < 64; ++i) {
    int value = Serial.read();
    if (value < 0) break;
    Serial.write((uint8_t)value);
  }
  FireFLY.sleepFor(1);
}
