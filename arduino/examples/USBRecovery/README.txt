USBRecovery — a simple Serial echo example
==========================================
The sketch only uses Serial.begin(), Serial.available(), Serial.read() and
Serial.write(). It echoes whatever you type, with no commands or line limits.
It configures no external GPIOs.

USING IT
1. Select FireFLY and your board's MCU supply in the Tools menu. For the current
   regulated reference board choose Other board / regulated 3.3 V.
2. Select USB automatic and the FireFLY USB Serial port, then Upload.
3. Open Serial Monitor at 115200 baud. Send text; the same text comes back.

Leave BOOT released for normal uploads. If Arduino cannot reset FireFLY over
USB, select Tools > Upload mode > USB recovery. Unplug USB and disconnect
any battery. Press and hold BOOT before plugging USB back in. Keep holding
it while you plug in, then release it and click Upload. Return to USB
automatic and reselect the FireFLY serial port once the sketch starts.

USB IS PART OF THE BOARD SUPPORT
The board package initializes USB before setup(), services it between loop()
calls and during Serial operations/delay(), and implements Arduino's 1200-baud
upload reset. Nothing USB-specific belongs in this sketch. Even EmptyUSB can
be uploaded again through USB. Text such as "boot" is ordinary application data.
A sketch that disables interrupts or never yields may need physical BOOT.

HOST CHECK
With Serial Monitor closed and pyserial installed:
  python3 tools/check_usb.py --port /dev/cu.usbmodemYOURPORT
The check sends exact byte sequences and tests normal close/reopen. It does not
flash the board or request a reset. Test automatic recovery by uploading this
example again, or uploading EmptyUSB followed by this example.

Developer diagnostics live under tests/sketches/USBDiagnostics and use
  python3 tests/check_diagnostics.py --port /dev/cu.usbmodemYOURPORT
These are test fixtures, not code required in an Arduino application.
