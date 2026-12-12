// Two independent fireflies: soft yellow-green flashes with irregular pauses.
// Return from loop() so the resident USB updater stays available.
#include <Arduino.h>

struct Glow {
  uint32_t randomState;
  uint32_t next;
  uint32_t started;
  uint16_t rise;
  uint16_t fall;
  uint8_t peak;
  bool active;
};
Glow flies[2];

uint32_t randomWord(Glow &fly) {
  uint32_t x = fly.randomState;
  x ^= x << 13;
  x ^= x >> 17;
  x ^= x << 5;
  return fly.randomState = x;
}

void setup() {
  uint32_t now = millis();
  flies[0].randomState = 0x91e10da5u ^ now;
  flies[1].randomState = 0x6d2b79f5u ^ now;
  for (uint32_t i = 0; i < 2; ++i) {
    if (!flies[i].randomState) flies[i].randomState = i + 1;
    flies[i].active = false;
    flies[i].next = now + 150 + i * 530;
    FireFLY.rgb(i, 0, 0, 0);
  }
}

void loop() {
  uint32_t now = millis();
  for (uint32_t i = 0; i < 2; ++i) {
    Glow &fly = flies[i];
    if (!fly.active) {
      if ((int32_t)(now - fly.next) < 0) continue;
      fly.active = true;
      fly.started = now;
      fly.rise = 450 + randomWord(fly) % 351;
      fly.fall = 800 + randomWord(fly) % 701;
      fly.peak = 18 + randomWord(fly) % 23;
    }
    uint32_t age = now - fly.started;
    uint32_t duration = fly.rise + fly.fall;
    if (age >= duration) {
      FireFLY.rgb(i, 0, 0, 0);
      fly.active = false;
      fly.next = now + 900 + randomWord(fly) % 2901;
      continue;
    }
    uint32_t envelope = age < fly.rise ? age * 1024 / fly.rise
                                        : (duration - age) * 1024 / fly.fall;
    // Smoothstep eases both ends of the fade; no abrupt random brightness jumps.
    uint32_t eased = (envelope * envelope / 1024) * (3072 - 2 * envelope) / 1024;
    uint32_t level = eased * fly.peak / 1024;
    if (!FireFLY.usbConnected()) level = (level + 3) / 4;
    FireFLY.rgb(i, level / 2, level, 0);
  }
  FireFLY.sleepFor(10);
}
