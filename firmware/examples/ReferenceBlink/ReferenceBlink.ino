// Regulated reference board: user-confirmed LED on physical PB12.
// Use with --profile reference-3v3. Full blink period is one second.
#include <Arduino.h>
static uint32_t nextToggle;
static bool high;
void setup() {
    pinMode(REFERENCE_LED_PB12, OUTPUT);
    digitalWrite(REFERENCE_LED_PB12, LOW);
    nextToggle = millis() + 500;
    Serial.begin(115200);
}
void loop() {
    if ((int32_t)(millis() - nextToggle) >= 0) {
        high = !high;
        digitalWrite(REFERENCE_LED_PB12, high ? HIGH : LOW);
        nextToggle += 500;
    }
    for (unsigned i = 0; i < 64; ++i) {
        int value = Serial.read();
        if (value < 0) break;
        Serial.write((uint8_t)value);
    }
    FireFLY.sleepFor(1);
}
