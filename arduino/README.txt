UF2 WORKFLOW (2026-10-28)
For the resident runtime / FIREFLY drive workflow, see UF2-README.txt and run
python3 install_uf2.py. Select the separate FireFLY UF2 board in Arduino IDE.
The original USB-ISP board support described below replaces the resident.

FireFLY Arduino support 0.1.2 — development preview
=================================================
CH32X035F8U6 • 48 MHz • 62 KiB sketch flash • 20 KiB RAM

USB CDC starts automatically, including in an empty sketch. Serial is the USB
serial port. A 1200-baud open/close asks the MCU to restart into the existing WCH
factory USB ISP loader; no replacement bootloader is installed.

STATUS
Compiles on macOS arm64 with Arduino CLI 1.4.1 and WCH toolchain 8.2.0.
USB serial and automatic bootloader recovery have now passed on a CH32X035F8U6
reference board powered at 3.3 V. This includes exact serial echoes, normal port
reopening, 1200-baud automatic uploads, and uploading out of an empty sketch.
See VALIDATION.txt for the measured results and limits. FireFLY's own PCB,
5 V USB mode, GPIO, LEDs, touch and battery operation still need hardware tests.
Other host platforms have download definitions but have not been run.

INSTALL
1. Install Arduino IDE 2.x and Python 3. Arduino CLI is bundled with the IDE on
   macOS and Windows. On Linux install Arduino CLI and put it on PATH.
2. Extract this whole ZIP. Open a terminal in the extracted directory and run:
      macOS/Linux: python3 install.py
      Windows:     py -3 install.py
   If CLI detection fails, add --cli "/full/path/to/arduino-cli".
   The installer uses Arduino IDE's saved configuration when present.
   For another CLI configuration, add --config-file /path/to/config.yaml.
3. The installer installs the official WCH:ch32v 1.0.4 compiler dependency,
   copies FireFLY into your configured sketchbook hardware directory, and
   downloads SHA-256-verified wchisp 0.3.0 from its official GitHub release.
   Previous FireFLY installations are preserved in sketchbook/firefly-backups.
4. Restart Arduino IDE. Tools > Board > FireFLY Boards > FireFLY.
   The default PCB is now 10 mm castellated. Choose the legacy layout only for
   the original solder-pad board. Select MCU supply for USB: 5 V for FireFLY,
   or regulated 3.3 V for a reference board with that MCU supply.

NORMAL UPLOADS
Choose Tools > Upload mode > USB automatic and select the FireFLY USB Serial
port. Close Serial Monitor, open examples/USBSerial/USBSerial.ino and click
Upload. Leave BOOT released. Arduino requests a reset over USB at 1200 baud.
The firmware disconnects and resets into the WCH factory loader. The uploader
waits up to 12 seconds for the loader and retries only the no-device error.

RECOVERY IF ARDUINO CANNOT RESET THE BOARD OVER USB
Use this if the sketch no longer responds or the board has no USB firmware.
1. Choose Tools > Upload mode > USB recovery. Disconnect USB and any battery
   so the board powers off. Disconnect other WCH ISP devices too, since
   wchisp selects the first compatible device.
2. Press and hold BOOT before plugging in USB. Keep holding it while you
   plug in the board, then release it once connected. Pressing BOOT after
   power-up is too late.
3. Click Upload. Recovery skips the serial reset. The WCH factory loader
   appears as a USB device and does not need a serial port.
4. When the sketch starts, select its FireFLY USB Serial port and switch
   Tools > Upload mode back to USB automatic.

On Windows the ROM loader requires a libusb-compatible driver (WinUSB), while
sketch CDC uses the standard USB serial driver. Install the ROM driver only
for 4348:55e0 / 1a86:55e0, not the sketch's serial interface. On Linux USB ISP
may require a udev permission rule; CDC may require dialout group membership.
See wchisp's official platform instructions: https://github.com/ch32-rs/wchisp

SERIAL / USB BEHAVIOR
Serial.begin(115200) is supported; the baud value does not change USB speed.
Serial.end() deliberately does not detach USB. USB runs before setup(), between
loop() calls, in delay()/yield(), and during Serial operations. Long tight loops
must call yield(). Disabling interrupts or crashing can prevent USB reset; BOOT
recovery remains available. FireFLY_enterBootloader() schedules a reset directly.
USB D- (PC16) and D+ (PC17) never appear in the Arduino pin list.
The PHY defaults to WCH's 5 V mode for FireFLY. The MCU supply menu selects
3.3 V mode for regulated reference boards; this is VDD, not USB VBUS.

PINS — legacy solder-pad PCB (not the default)
Arduino name    MCU pin    Purpose
D0              PA3       Bottom pad D0
D1 / A0         PA6       Bottom pad D1; ADC
D2 / A1         PB0       Bottom pad D2; ADC
D3              PB3       Bottom pad D3
D4              PC19      Bottom pad D4; debug function released at startup
TOUCH / A2      PB1       Central underside electrode; raw GPIO/ADC
LED_LEFT        PB11      First onboard addressable LED data
LED_RIGHT       PA4       Second onboard addressable LED data

CASTELLATED PCB
Default: Tools > PCB version > 10 mm castellated (D4 = PA2).
For the renumbered board, starting at the GND-side corner:
D0 = PB3, D1 = PB0, D2 = PA6, D3 = PA3, D4 = PA2.
A0 = D2 / PA6; A1 = D1 / PB0. TOUCH and both LED pins stay the same.
Reinstall this support package after updating from the earlier castellated pinout.

Touch sensing and the selected addressable LED protocol need separate drivers;
this release exposes their pins but does not claim those drivers are validated.
The onboard LEDs are not ordinary digitalWrite() indicator LEDs. PadBlink uses
an EXTERNAL LED and resistor on D0. No LED_BUILTIN alias is defined.
No complete hardware SPI/I2C bus is exposed by the perimeter pads; those buses
are disabled by default. No UART pins are claimed by default. PA3 is not assigned
an ADC alias because availability differs by chip revision.

VCC is the unregulated VSYS rail, not a 3.3 V output. BAT is battery positive;
GND is shared ground. The board does not charge or protect the battery.
See the hardware guide before wiring external devices.

USB IDENTITY
This preview uses pid.codes' shared development pair 1209:0001, for private
in-house testing only. It must not be used in devices manufactured, redistributed
or sold. Allocate a proper USB identity before distribution. Then update both
firefly_descriptors.c (FIREFLY_USB_VID/PID) and boards.txt port-identification IDs.
https://pid.codes/1209/0001/

USB TEST PROJECT
examples/USBRecovery/USBRecovery.ino is a GPIO-free serial/recovery example.
It simply echoes Serial input. No USB setup, callbacks or bootloader commands
are needed in the sketch: the board support handles them automatically. Its
README explains serial checks and automatic uploads. Developer-only diagnostics
are kept under tests/sketches/USBDiagnostics, separate from the user example.
Host serial check (requires pyserial):
  python3 tools/check_usb.py --port /dev/cu.usbmodemYOURPORT

COMMAND LINE
FQBN: firefly:ch32:firefly:revision=castellated,usb_supply=v5,upload_mode=auto
Recovery: firefly:ch32:firefly:revision=castellated,usb_supply=v5,upload_mode=recovery
3.3 V reference board: use usb_supply=v3 in either FQBN.
Example:
  arduino-cli compile --fqbn firefly:ch32:firefly examples/USBSerial
  arduino-cli upload --fqbn firefly:ch32:firefly:upload_mode=auto \
    --port /dev/cu.usbmodemYOURPORT examples/USBSerial

SOURCES AND LICENSES
UPSTREAM.txt records exact source revisions. Original Arduino/WCH license
headers are retained; the WCH SDK is for WCH microcontrollers only. TinyUSB is
MIT licensed. FireFLY-specific glue, installer and upload wrapper are MIT.
The full modified board/core source is included so sketches can be rebuilt.
Toolchain/uploader binaries are downloaded from their upstream projects and
retain their upstream licenses. wchisp v0.3.0 is GPL-2.0; source: https://github.com/ch32-rs/wchisp/tree/v0.3.0
