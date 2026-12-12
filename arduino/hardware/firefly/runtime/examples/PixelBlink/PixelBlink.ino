// FireFLY PCB addressable LEDs; keep loop() cooperative for USB updates.
#include <Arduino.h>
uint32_t nextToggle;
bool lit;
void setup() { nextToggle = millis() + 500; }
void loop() {
  if ((int32_t)(millis() - nextToggle) >= 0) {
    lit = !lit;
    FireFLY.rgb(0, lit ? 8 : 0, 0, 0);
    FireFLY.rgb(1, 0, lit ? 8 : 0, 0);
    nextToggle += 500;
  }
  FireFLY.sleepFor(1);
}
