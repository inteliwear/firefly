#include <Arduino.h>
// External sensor interrupt on D2/PA6; external LED + resistor on D4/PA2.
void setup() {
  pinMode(D2, INPUT_PULLDOWN);
  pinMode(D4, OUTPUT);
  FireFLY.wakeOnPin(D2, RISING);
}
void loop() {
  digitalWrite(D4, digitalRead(D2));
  // USB keeps its update service; on battery STOP waits for the sensor.
  FireFLY.sleep();
}
