FireFLY UF2 for Arduino IDE — PG.4 bring-up
=========================================

Installed target: Tools > Board > FireFLY UF2 Boards >
                  FireFLY UF2 (resident USB runtime)
FQBN: firefly:runtime:firefly

NORMAL USE
Open hardware/firefly/runtime/examples/USBSerial/USBSerial.ino or
hardware/firefly/runtime/examples/PixelBlink/PixelBlink.ino.
For independent yellow-green firefly flickering, open
hardware/firefly/runtime/examples/Fireflies/Fireflies.ino.
Its LEDs glow separately with smooth yellow-green fades, irregular pauses and
10 ms updates. On battery the sketch reduces brightness to one quarter.
Select FireFLY UF2 and the board's USB serial port, then click Upload.
Arduino builds an application UF2 and copies it to the identified FIREFLY drive.
After a complete validated write, the board waits for the successful USB write
acknowledgement and 750 ms of write quiet, then reboots into the sketch.
FIREFLY and USB Serial briefly disappear and return. No BOOT press is needed.
Sketch > Export Compiled Binary also exports the application .uf2.

Use this UF2 board target after installing the resident. The older FireFLY
(CH32X035F8U6, USB Serial) target produces full-flash factory-ISP firmware and
will replace the resident; it is a separate workflow.

The app API is the cooperative FireFLY Runtime SDK, not the full Arduino core.
Supported: setup/loop, millis, pinMode/digitalRead/digitalWrite, Serial.read/
write/print/println, FireFLY.rgb, sleepFor/sleep, usbConnected and wakeOnPin.
Use FireFLY.sleepFor(ms), then return from loop(), instead of delay().
Tight loops must return promptly so USB and updates can run. Unsupported
Arduino APIs/libraries may not compile. There is no hardware memory isolation.

PG.4 PIN MAP
D0 PB3, D1 PB0, D2 PA5, D3 PA3, D4 PA1; TOUCH PA0.
Addressable LEDs: PB11 and PA4, via FireFLY.rgb(0/1, r, g, b).
PB12 and PA2 are private power-switch gates; PA6 senses USB VBUS.
Do not use the reference-board PB12 LED example on PG.4.

FIRST RESIDENT INSTALL / RECOVERY
If FIREFLY mounts, use the normal upload above. BOOT is only a fallback
when the board cannot enter the factory loader over USB, including when
the resident is missing. If the drive is missing but USB still responds,
see firmware/README.txt for software recovery. The USB Serial target
overwrites the resident, so keep FireFLY UF2 selected for sketches.

1. Use the PG.4 resident for the TLV71333/HSSK8811 GPIO-power PCB only.
   Test with USB and no battery first. The first factory loader is built into
   the MCU; this installer does not alter it or option bytes.
2. Install board support: python3 install_uf2.py
3. Build the resident from this repository:
   python3 firmware/tools/build.py --profile pg4 --no-assets --no-simulator \
     --sketch arduino/hardware/firefly/runtime/examples/USBSerial/USBSerial.ino \
     --output .build/firefly-runtime/pg4-bringup
4. Read the board's UID using .build/wchisp info. Then run the identity-checked
   firmware/tools/flash_resident.py with --build, --profile pg4, --uid and
   --wait-seconds 120 before reconnecting the board. For manual recovery,
   unplug USB and disconnect the battery. Press and hold BOOT before
   plugging USB back in, keep holding it while plugging in, then release
   it once connected. The script waits for the loader, flashes and verifies.
   Start the script BEFORE plugging in: the factory loader leaves boot mode
   about a minute after connecting if no ISP tool talks to it. A board
   without a working resident shows nothing on USB until BOOT is used.
   If the UID is unknown, use .build/wchisp info in factory mode first.
   A mismatch stops the flasher before it writes. Confirm the target UID
   and retry while the loader is still active.
5. When FIREFLY mounts, upload the first sketch from Arduino IDE.

On 2026-10-28 the assembled CH32X035F8U6 with UID [device ID omitted]
mounted FIREFLY, accepted an Arduino-built UF2 and passed 55 exact serial-echo
checks. A startup privilege fault was fixed by explicitly setting MPP=machine
before mret. The UF2 updater now reboots after the final acknowledged write,
refreshing the synthetic filesystem between uploads. See firmware/VALIDATION.txt
and .build/arduino-uf2/ for hardware evidence. Battery/power switching and LED
waveform/current validation are separate bench checks.

The assembled WS2816A-1313 LEDs initially stayed on: the old runtime omitted
the 16-bit current-gain prefix. The corrected resident sends the gain word
followed by 48-bit GRB, with a fixed pulse sequence in SRAM and reset-low time.
On 2026-10-28 the user confirmed both LEDs work after this driver correction.
Use a freshly built PG.4 resident; an application UF2 cannot replace that driver.
