#include <Arduino.h>
static volatile int counter = 7;
static volatile int cleared;
struct Init { Init() { counter = 9; } } init;
void setup() { pinMode(D0, OUTPUT); }
void loop() {
  digitalWrite(D0, counter == 9 && cleared == 0);
  FireFLY.rgb(0, 3, 4, 5);
  FireFLY.sleepFor(75);
}
