FireFLY resident runtime 0.2.0-dev
================================
Target: the ordered 10 x 10 mm castellated FireFLY, CH32X035F8U6,
unregulated VSYS: approximately 4.7 V from USB, approximately 3 V from a primary cell.

STATUS
PG.4 assembled-board USB bring-up now passes factory flash/readback, FIREFLY
mounting, Arduino-built UF2 copying, automatic reboot/remount and serial echo.
The separate Arduino target is FireFLY UF2 (resident USB runtime).
The older regulated reference-board tests and earlier macOS mount blocker are
recorded historically in VALIDATION.txt. Battery power-switch behavior, current
and LED waveform measurements remain separate hardware validation work.
Keep factory ISP and debug recovery accessible during bring-up.

WHAT IT DOES
The resident owns startup, interrupts, USB CDC, a UF2 mass-storage interface,
application validation, watchdog recovery and low-power scheduling. The
application is a separately linked module calling a fixed C ABI at address 0x400.
Applications never supply their own USB stack or reset vector.

The FIREFLY drive is synthesized FAT12, 4 MiB logical capacity, exposing
INFO_UF2.TXT, INDEX.HTM and README.TXT. It is an update interface, not a 4 MiB
general-purpose filesystem. Ordinary FAT writes are acknowledged and ignored.
After a validated, acknowledged application update, the board reboots and USB
re-enumerates with a fresh drive. Readback of arbitrary copied files is not
supported. Other host operating systems still need hardware acceptance tests.

USB upload: check family, address, block index, size, flags and image CRC;
stop the application; erase the old commit before touching application pages;
accept shuffled blocks and duplicates; write the commit last after readback;
initialize the replacement application in place, retaining USB enumeration.
There is one application slot. Interrupted updates lose the old application,
but leave the resident capable of accepting a full replacement. No A/B rollback.
CRC detects accidental corruption; it is not an authentication/signature scheme.

TRY THE SIMULATOR
From the repository root:
  python3 firmware/tools/serve.py
Open http://127.0.0.1:8774

Choose Load demo sketch. Toggle USB, host sleep, raw input levels and TOUCH;
edit the source and use Compile & run; send text through simulated USB Serial;
or drop a Runtime UF2. Test app hang executes an infinite RV32 loop in the
interpreter, then demonstrates recovery. Large files allow interruption during
upload. Download disk image exports the disk sectors produced by the real C code.

The runtime.wasm module compiles runtime/update.c and runtime/disk.c unchanged.
The RV32IM interpreter executes the actual compiled application, including
static data and C++ constructors; ABI calls model GPIO, LEDs, serial and sleep.
It does NOT execute the resident's machine code, USB transactions, analog/touch
physics, timing-sensitive LED waveforms, or an electrical battery model.
The voltage slider displays the supplied battery voltage; it does not predict
current, runtime, brownout, or LED behavior below their rated voltage.
No browser USB permission or physical device is involved.

The static simulator also runs with any ordinary HTTP server. Only serve.py
provides the local compiler endpoint. It binds to loopback and rejects foreign
browser origins. Treat source entered into the local compiler as trusted code.

BUILD
Python 3.10+, Node.js 18+ (tests), WCH RISC-V GCC 8.2.0, LLVM clang + wasm-ld
(only needed to rebuild the simulator). No Python packages or npm install needed.
Existing WCH compiler installations in FireFLY's .build or macOS Arduino15 are
detected. Otherwise set WCH_GCC=/absolute/path/to/riscv-none-embed-gcc.
The original arduino/install.py can install the WCH compiler dependency; it
also installs the separate legacy Arduino board package.

  python3 firmware/tools/build.py
  node firmware/tests/runtime.mjs

Regulated 3.3 V reference-board bring-up (USB-only; PB12 test LED, no battery
detection, GPIO-free serial sketch):
  python3 firmware/tools/build.py --profile reference-3v3 \
      --sketch firmware/examples/USBSerial/USBSerial.ino \
      --output .build/firefly-runtime/reference-3v3 --no-assets --no-simulator
Do not use the 5 V/PVD profile on the regulated reference board.

Outputs: .build/firefly-runtime/resident.elf, resident.bin, FACTORY.UF2,
factory-combined.bin, Firefly.elf, Firefly.bin, Firefly.uf2, build-report.json.
The app binary is sealed with its checksum after objcopy; use the .bin/.uf2,
not the unsealed application .elf, for deployment.

Build a custom sketch without rebuilding the resident or modifying demo assets:
  python3 firmware/tools/build.py --app-only --sketch /path/to/MySketch.ino \
      --output /path/to/build-directory

The file is compiled as C++; include Arduino.h and declare functions before use.
Arduino IDE support for this SDK is now available through arduino/install_uf2.py
and the separate FireFLY UF2 (resident USB runtime) target. It uses Arduino
preprocessing and the same limited cooperative API. See arduino/UF2-README.txt.
The legacy FireFLY USB Serial target produces incompatible full-flash firmware.

SDK
Supported interfaces in sdk/Arduino.h:
  setup(), loop(), millis()
  pinMode(pin, INPUT / OUTPUT / INPUT_PULLUP / INPUT_PULLDOWN)
  digitalRead(pin), digitalWrite(pin, LOW / HIGH)
  FireFLY.rgb(0 or 1, r, g, b)       8-bit channels, expanded to WS2816's 16 bits
  FireFLY.usbConnected()            true after enumeration, remains true in suspend
  FireFLY.sleepFor(ms)              schedule next loop without blocking USB
  FireFLY.sleep()                   wait for USB or a configured GPIO wake
  FireFLY.wakeOnPin(pin, CHANGE / FALLING / RISING), edge 0 disables
  Serial.begin(), read(), write(), print(const char*), println(const char*)

sleepFor/sleep schedule the next invocation. Return from loop() immediately
after calling them. setup() and loop() must return promptly. yield() is a
compatibility no-op; it cannot make a non-returning application safe to overwrite.
Application code never handles USB/flash while an application frame is active.
No delay(), analog/PWM, hardware I2C/SPI, heap API, full Arduino Print/Stream,
arbitrary interrupt handlers, USB host mode, or general Arduino library support
is claimed. An unsupported operation produces a compiler/linker error.

D0=PB3, D1=PB0, D2=PA6, D3=PA3, D4=PA2; TOUCH=PB1.
LED_LEFT=PB11; LED_RIGHT=PA4; use rgb() to drive addressable LEDs.
USB PC16/PC17 and the BOOT button on D+ are reserved.
GPIO wake uses EXTI: D0/PB3 and D3/PA3 share line 3, so only one can be armed
on that line at a time. TOUCH is raw GPIO; capacitive touch sensing is not added.
Application sleep may be up to an AWU slice early after a GPIO/USB interrupt;
millis() during STOP is a coarse oscillator-based estimate, not an RTC.

POWER
The ordered PCB has no separate VBUS sense wire. WCH's PVD supply threshold
and EXTI26 distinguish USB-powered VSYS from a 3 V cell; USB insertion wakes STOP.
On battery the USB PHY/pull-up/clock are disabled, and STOP is used between
scheduled callbacks. AWU slices at most approximately 250 ms keep watchdog
service alive; GPIO wake is available. Actual AWU period and stop current
must be measured. USB host suspend pauses the app and blanks LEDs; the resident
still processes USB events using shallow CPU sleep. This is not a verified
USB suspend-current compliance implementation.

The detector method is specific to this unregulated 5 V / 3 V board. A later
3.3 V-regulated revision needs a real VBUS sense connection and a changed PHY
configuration. Do not use this image on that revision unchanged.

Both WS2816A chips stay physically powered on the existing PCB. Black frames
cannot eliminate their standby draw. Their specified minimum supply is 3.3 V,
so operation or even reliable blanking at 3 V is not guaranteed. A next revision
should gate LED power for long coin-cell life. No battery lifetime/current claim
is made. The board power path does not charge the primary battery.

FLASH / RAM MAP
0x0000..0x5FFF  24 KiB resident (fixed ABI table at 0x400)
0x6000..0xF6FF  37.75 KiB application, including 64-byte application header
0xF700..0xF7FF  256-byte commit page
Factory system-memory bootloader is not modified.

0x20000000..0x20001FFF resident globals + reserved headroom
0x20002000..0x20002FFF 4 KiB shared call/interrupt stack
0x20003000..0x200047FF 6 KiB application .data/.bss
0x20004800..0x20004FFF reserved (2 KiB)
The linker enforces the image/static RAM limits. Application stack usage must
still be bounded. This is cooperative firmware, not a privilege-isolated OS.
Raw machine-mode user code can still corrupt the resident or disable interrupts.
The UF2 writer protects the resident via address checks, not flash option-byte
write protection. This release does not change any option bytes.

UF2 CONTRACT
Family ID 0x9CB1D728 is an experimental board-specific ID, not an allocation
registered with Microsoft's UF2 family list. Payloads are 256-byte pages.
Every block repeats the expected image CRC at byte 288 in unused payload space.
Header word at offset 48 contains CRC32 of the entire image with that word zero.
All other addresses and ABI fields are validated before committing the image.
Use tools/uf2.py for conversion; generic uf2conv.py alone is insufficient for
this development contract. Family IDs and board revisions must be reconciled
before distribution. The USB VID/PID 1209:0001 is for in-house development only.

FIRST INSTALL / RECOVERY
Do not drag resident.bin or factory-combined.bin onto the runtime drive.
Install once through WCH factory USB ISP or WCH-LinkE. factory-combined.bin
contains the resident plus a committed demo. resident.bin alone boots into the
update drive waiting for its first Runtime UF2. Choose the correct USB device;
no uploader is run automatically by these tools. Back up any existing firmware
before replacing it if required. Build/package tools do not flash a device.

Factory USB ISP example after positively identifying your target and entering
its factory boot mode:
  wchisp flash .build/firefly-runtime/factory-combined.bin
Use the actual installed wchisp path if it is not on PATH. The 62 KiB combined
binary starts at address zero. Do not use chip erase/system-memory replacement.

USB FACTORY BOOTLOADER RECOVERY
In the examples, set CHIP_UID to your board's eight-byte factory UID from
wchisp info and RUNTIME_SERIAL to its full 12-byte USB serial number.

Leave BOOT released for ordinary Arduino uploads. If software cannot reset
the board over USB, unplug USB and disconnect the battery. Press and hold
BOOT before reconnecting USB. Keep it pressed while plugging in the board,
then release it once connected. This enters the WCH factory loader. Use
arduino/UF2-README.txt to restore the resident if needed.
The loader exits by itself after about a minute with no ISP traffic, so have
flash_resident.py already waiting (--wait-seconds) before plugging in.
A board with no working resident does not enumerate at all until then.
AGENTS.md has the short bench sequence, including verification.

Every resident profile supports three USB triggers, independent of the installed
Runtime application (also available when no valid app is installed):
- Disk write: copy the supplied FACTORY.UF2 onto FIREFLY. The installed app
  and all flash contents are preserved. The filename is not inspected; the
  complete command block must match. This is a boot command, not an app image.
  The runtime waits for a successful WRITE10 status acknowledgement before
  scheduling recovery; a failed write or USB/BOT reset cancels the command.
- CDC serial: select 1200 baud and deassert DTR/close the port.
- Vendor device control OUT: bmRequestType=0x40, bRequest=0x44, wValue=0,
  wIndex=0, wLength=0. Other parameters/directions are rejected. The runtime
  finishes the status handshake, waits 50 ms, disconnects USB for 25 ms, shuts
  down the USB controller and resets into the WCH factory bootloader.
The host then sees factory USB ISP (normally 1a86:55e0), rather than the
runtime's CDC/MSC interfaces. Recovery alone does not erase or write flash.
Unplug/reconnect or use the factory ISP tool to return to normal firmware.

FACTORY.UF2 is generated beside every full resident build, included in the
prebuilt package, and available as "Factory boot command" in the simulator.
It is one canonical 512-byte UF2 block: family 0x9CB1D728, flags 0x2001
(family present + NOT_MAIN_FLASH), target 0, payload size 32, block 0 of 1,
payload "FireFLY factory ISP request v1\r\n" padded with zeroes, zero unused
bytes, standard UF2 end magic. It never enters the application flash writer.
Both profiles include the disk command as a resident service for every SDK app.
The drive README also explains the command. A macOS bench helper can identify
the exact board and send the sector through MSC even while mounting is blocked:
  python3 firmware/tools/disk_factory_recovery.py --uid "$CHIP_UID"
This only prints a plan. --write requires administrator access and writes one
command sector to the UID-checked 4 MiB FireFLY device; use ordinary file copy
when FIREFLY is mounted. PG.4 Arduino file copying now passes on this Mac;
physical FACTORY.UF2 recovery still needs its own check.

Use this helper with the exact target UID; it never writes firmware:
  python3 firmware/tools/enter_bootloader.py --uid "$CHIP_UID"
  python3 firmware/tools/enter_bootloader.py --uid "$CHIP_UID" --method cdc
The default vendor method needs PyUSB/libusb, checks USB manufacturer/product
and serial identity, and requires no interface claim or driver detach. The
CDC alternative needs PySerial and matches VID/PID and serial identity. An
8-byte factory UID or full 12-byte runtime serial is accepted. On this Mac,
use /opt/anaconda3/bin/python, which has these dependencies installed.
Both serial/control methods were tested through actual factory ISP entry and verified
reflashing on the regulated reference board, leaving PB12 blinking afterward.
Start the ISP uploader promptly after requesting recovery: unattended factory
entry on this reference board eventually returns to the runtime. For flashing
the reference image, flash_reference.py --recover combines entry and immediate
identity-checked flashing (see the PB12 example below).

A watchdog reset or fault inside an application enters resident recovery.
The runtime keeps its drive available even with no valid application. Recopy
a complete Runtime UF2 after an interrupted update; reconnect/reset also clears
the transaction. If physical BOOT recovery needs a full power cycle, remove
the battery too: unplugging USB alone does not reset a battery-powered board.

LICENSE / SOURCES
FireFLY-specific runtime, SDK, simulator, build and test sources: MIT (LICENSE.txt).
WCH startup and peripheral SDK retain their original WCH-only license headers.
TinyUSB source reused from the existing Arduino BSP is MIT, pinned in
../arduino/UPSTREAM.txt to 3c6524eb95c0055d3acb18ac37220ff0a48ee326.
vendor/msc_device.c is the previously omitted MSC driver from that exact commit.
The build consumes the existing BSP's SDK and TinyUSB source, without modifying
the legacy Arduino package or the hardware/manufacturing files.

Primary design references:
https://github.com/microsoft/uf2
https://github.com/hathach/tinyusb/tree/3c6524eb95c0055d3acb18ac37220ff0a48ee326
https://github.com/openwch/ch32x035/tree/main/EVT/EXAM/PWR/PVD_VoltageJudger
https://github.com/openwch/ch32x035/tree/main/EVT/EXAM/PWR/PVD_Wakeup
https://github.com/openwch/ch32x035/tree/main/EVT/EXAM/PWR/Standby_Mode

REFERENCE-BOARD USB DIAGNOSTICS
The regulated reference build includes read-only vendor requests on EP0:
0x40 runtime status; 0x41 synthesized sector; 0x42 deterministic USB pattern.
These do not require claiming the mass-storage interface. They are absent
from the FireFLY battery profile. After installing the diagnostic build:
  python3 firmware/tools/probe_usb.py --uid "$RUNTIME_SERIAL" \
      --output .build/firefly-runtime/diagnostic-3v3/usb-probe.json
Use a Python installation with PyUSB and a libusb library. The helper checks
sector contents against .build/firefly-runtime/FIREFLY.img, generated by the
runtime test suite. A passing probe does not verify the MSC bulk path or UF2
programming; those still require a real host copy and application check.

The bench profile also supports OUT request 0x43 (wValue 0/1) to disable or
allow CPU idle during USB testing. Factory request 0x44 is available in both
profiles, as described above. The read-only probe helper issues neither.

Factory-control regression test (no hardware required):
  cc -std=c11 -Ifirmware/runtime \
    -Iarduino/hardware/firefly/ch32/cores/arduino/usb_stack \
    firmware/tests/usb_recovery.c -o .build/firefly-runtime/usb-recovery-test
  .build/firefly-runtime/usb-recovery-test

USBFS driver regression test, using a mock register bank (no hardware timing):
  cc -std=c11 -Wno-pointer-to-int-cast -Ifirmware/tests/mocks \
    -Ifirmware/runtime -Iarduino/hardware/firefly/ch32/cores/arduino/usb_stack \
    -Iarduino/hardware/firefly/ch32/cores/arduino/usb_stack/portable/wch \
    firmware/tests/usbfs.c -o .build/firefly-runtime/usbfs-test
  .build/firefly-runtime/usbfs-test

REFERENCE PB12 BLINK TEST
The reference profile exposes REFERENCE_LED_PB12 (SDK pin 8). It enables the
GPIOB clock and maps this pin to physical PB12; the FireFLY PCB profile ignores
pin 8. ReferenceBlink toggles it every 500 ms and echoes USB Serial data:
  python3 firmware/tools/build.py --profile reference-3v3 \
      --sketch firmware/examples/ReferenceBlink/ReferenceBlink.ino \
      --output .build/firefly-runtime/reference-blink --no-assets --no-simulator
  python3 firmware/tools/flash_reference.py --build .build/firefly-runtime/reference-blink \
      --uid "$CHIP_UID" --recover
The flasher checks profile, image size/hash and factory chip/UID before writing.
It leaves option bytes and the factory bootloader unchanged. Use a Python
installation with PyUSB/libusb; automatic library lookup includes a Homebrew
fallback on macOS.

Additional bench-only IN diagnostics: 0x45 MSC callback counters, 0x46 MSC
transport state, 0x47 endpoint/controller state (wValue = endpoint number),
and 0x49 GPIOB/PB12 state. These do not appear in the FireFLY PCB profile.

PG.4 USB BRING-UP (2026-10-28)
Use --profile pg4 for the TLV71333/HSSK8811 GPIO-power PCB. This selects the
3.3 V PHY, PA6 VBUS sensing, PB12 USB gate and PA2 battery gate, with
break-before-make selection. D2=PA5, D4=PA1, TOUCH=PA0. Keep the battery
disconnected for initial USB tests; power switching is not scope-validated.

After a complete valid UF2 and successful WRITE10 status acknowledgement,
the updater waits for 750 ms of write quiet, disconnects USB and resets in
user-flash boot mode. The resident remounts a fresh FIREFLY drive and starts
the new app. Uploading is no longer an in-place app restart with a continuously
mounted filesystem. Partial/invalid transfers do not trigger this reboot.
The factory recovery command remains separate and enters the WCH loader.
