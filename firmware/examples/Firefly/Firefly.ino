#include <Arduino.h>
void setup() {
  pinMode(TOUCH, INPUT_PULLDOWN);
  Serial.println("FireFLY resident runtime ready");
}
void loop() {
  // LEDs default off on battery; application sleeps until USB insertion.
  if (!FireFLY.usbConnected()) {
    FireFLY.rgb(0, 0, 0, 0);
    FireFLY.rgb(1, 0, 0, 0);
    FireFLY.sleep();
    return;
  }
  bool phase = (millis() / 700) & 1;
  bool touched = digitalRead(TOUCH);
  FireFLY.rgb(0, touched ? 100 : 0, phase ? 35 : 3, 3);
  FireFLY.rgb(1, 0, phase ? 3 : 35, touched ? 100 : 8);
  int c = Serial.read();
  if (c >= 0) Serial.write((uint8_t)c);
  FireFLY.sleepFor(20);
}
