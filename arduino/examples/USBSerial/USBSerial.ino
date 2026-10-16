// USB starts automatically; Serial.begin does not change the USB speed.
void setup() { Serial.begin(115200); }
void loop() {
  if (Serial.available()) Serial.write(Serial.read());
  static unsigned long last;
  if (millis() - last >= 1000) {
    last = millis();
    Serial.print("FireFLY alive: "); Serial.println(last);
  }
}
