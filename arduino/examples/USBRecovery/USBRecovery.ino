// USB serial + recovery test. No external pins, LEDs or touch hardware used.
// Send a line ending in newline; it is returned with an "echo: " prefix.
// Commands: info, time, end, boot. "boot" enters the factory USB loader.
// Normal Arduino uploads use the separate 1200-baud open/close reset.
#include <Arduino.h>

static char line[160];
static size_t used;
static bool overflowed;
static bool wasConnected;

static void info() {
  Serial.println("FireFLY USBRecovery v1");
  Serial.println("Commands: info, time, end, boot; otherwise echo a line");
  Serial.println("No GPIO configured; USB remains available between loops");
}

static void command() {
  line[used] = 0;
  if (overflowed) {
    Serial.println("error: line too long (159 bytes maximum)");
  } else if (!strcmp(line, "info")) {
    info();
  } else if (!strcmp(line, "time")) {
    const uint32_t start = micros();
    delay(20);  // Also services USB while waiting.
    Serial.print("elapsed_us: "); Serial.println((uint32_t)(micros() - start));
  } else if (!strcmp(line, "end")) {
    Serial.end();  // FireFLY deliberately keeps the USB upload channel alive.
    Serial.println("USB still available");
  } else if (!strcmp(line, "boot")) {
    Serial.println("Entering factory USB bootloader");
    Serial.flush();
    FireFLY_enterBootloader();
  } else {
    Serial.print("echo: "); Serial.println(line);
  }
  used = 0;
  overflowed = false;
}

void setup() { Serial.begin(115200); }
void loop() {
  const bool connected = bool(Serial);
  if (connected && !wasConnected) { used = 0; overflowed = false; info(); }
  wasConnected = connected;
  // Bound work per loop; USB task runs again as soon as loop returns.
  for (unsigned n = 0; n < 64 && Serial.available(); ++n) {
    const int c = Serial.read();
    if (c < 0 || c == '\r') continue;
    if (c == '\n') command();
    else if (used < sizeof(line) - 1) line[used++] = (char)c;
    else overflowed = true;
  }
}
